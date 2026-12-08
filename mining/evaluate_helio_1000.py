"""Evaluate the fixed Helio 1,000-user synthetic cohort and emit aggregate results."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from hybrid_ranking import popularity_scores, ranking_metrics
from user_behavior_features import ROOT, build_future_targets, build_snapshot
from week6_baseline_export import COHORT, _csv_rows, _read_json, _seed_source

from cinemind.recommendations.artifacts import ARTIFACT_SCHEMA_VERSION, seal_artifact
from cinemind.recommendations.core import content_similarity_scores, rank_recommendations


def catalog_for_ranking(catalog):
    return [
        {"show_id": row["id"], "title": row["title"], "content_type": row["type"],
         "release_year": row["releaseYear"], "genres": row["listedIn"]}
        for row in _read_json(catalog)
    ]


def owned_ratings(source, user_key, cutoff):
    return [
        {"show_id": event["show_id"], "rating": event["rating_value"], "event_at": event["event_time"]}
        for event in source["ratings_by_user"].get(user_key, [])
        if event["event_time"] < cutoff
    ]


def evaluate_ranking(source, cutoff, snapshot_end, catalog, vectors):
    prior = build_snapshot(source, COHORT, cutoff)
    artifact = {"popularity": popularity_scores(prior) or {}, "content_vectors": vectors}
    titles = set(source["catalog_genres"])
    candidates = {}
    for user_key in source["ratings_by_user"]:
        seen = prior["users"].get(user_key, {}).get("seen", ())
        candidates[user_key] = titles.difference(seen) if seen else titles
    positives = defaultdict(set)
    for row in build_future_targets(source, cutoff, snapshot_end, candidates):
        if row["label"] == "liked":
            positives[row["user_key"]].add(row["show_id"])
    scores = defaultdict(list)
    empty_history_rankings = {}
    for user_key, relevant in sorted(positives.items()):
        ratings = owned_ratings(source, user_key, cutoff)
        seen = titles - candidates[user_key]
        similarity = content_similarity_scores(ratings, vectors, now=cutoff)
        for algorithm in ("popularity", "content", "hybrid"):
            empty_history = not ratings and not seen
            ranking = empty_history_rankings.get(algorithm) if empty_history else None
            if ranking is None:
                result = rank_recommendations(
                    catalog=catalog, ratings=ratings, seen_show_ids=seen, artifact=artifact,
                    algorithm=algorithm, limit=10, content_similarity=similarity, now=cutoff,
                )
                ranking = [item["title"]["show_id"] for item in result["items"]]
                if empty_history:
                    empty_history_rankings[algorithm] = ranking
            for k in (5, 10):
                receipt = ranking_metrics(ranking, relevant, k)
                for metric in ("precision", "recall", "ndcg"):
                    scores[(algorithm, k, metric)].append(receipt[metric])
    warm = sum(bool(prior["users"].get(key, {}).get("liked_ids")) for key in positives)
    return scores, len(positives), warm


def public_metrics(source, cutoff, baseline, ranking):
    results = []

    def add(section, metric, value, *, scope="", support=""):
        results.append((section, scope, metric, value, support))

    counts = Counter(row["label"] for row in source["ratings"])
    each = Counter(row["user_key"] for row in source["ratings"])
    add("dataset", "snapshot_cutoff_utc", cutoff.isoformat())
    add("dataset", "rated_users", len(each))
    add("dataset", "ratings", len(source["ratings"]))
    add("dataset", "watch_events", len(source["watches"]))
    add("dataset", "search_events", len(source["searches"]))
    add("dataset", "min_ratings_per_user", min(each.values()))
    add("dataset", "max_ratings_per_user", max(each.values()))
    add("dataset", "distinct_rated_titles", len({row["show_id"] for row in source["ratings"]}))
    for label in ("disliked", "neutral", "liked"):
        add("dataset", "ratings_by_label", counts[label], scope=label)

    tree = baseline["test_metrics"]
    split_sizes = baseline["splits"]
    for split, size in split_sizes.items():
        add("tree", "feature_rows", size, scope=split)
    add("tree", "validation_macro_f1_fixed_three_labels", baseline["tree"]["validation_macro_f1"], scope="validation")
    add("tree", "accuracy", tree["accuracy"], scope="test", support=split_sizes["test"])
    add("tree", "macro_f1_fixed_three_labels", tree["macro_f1"], scope="test")
    observed_f1 = [row["f1"] for row in tree["per_class"].values() if row["support"]]
    add("tree", "macro_f1_observed_labels", round(mean(observed_f1), 6), scope="test")
    for label, label_scores in tree["per_class"].items():
        for metric in ("precision", "recall", "f1"):
            add("tree", metric, label_scores[metric], scope=label, support=label_scores["support"])

    cluster = baseline["cluster"]
    add("cluster", "selected_k", len(cluster["cluster_counts"]))
    add("cluster", "silhouette", cluster["silhouette"])
    add("cluster", "median_pairwise_ari", cluster["median_pairwise_ari"])
    for index, size in enumerate(cluster["cluster_counts"]):
        add("cluster", "size", size, scope=str(index))

    scores, eligible_users, warm_users = ranking
    add("ranking", "eligible_users_with_unseen_positive", eligible_users)
    add("ranking", "eligible_users_with_positive_history", warm_users)
    for (algorithm, k, metric), values in scores.items():
        add("ranking", f"{metric}@{k}", round(mean(values), 8), scope=algorithm, support=len(values))
    return results


def write_serving_artifact(source, snapshot_end, vectors, artifact_path):
    # The cohort has no disliked targets and its cluster stability is below the
    # baseline gate. The live demo uses popularity and content only.
    snapshot = build_snapshot(source, COHORT, snapshot_end)
    counts = {
        "users_synthetic": len(source["ratings_by_user"]),
        "ratings_synthetic": len(source["ratings"]),
        "watches_synthetic": len(source["watches"]),
        "searches_synthetic": len(source["searches"]),
    }
    artifact = seal_artifact({
        "schema_version": ARTIFACT_SCHEMA_VERSION,
        "model_version": "helio-synthetic-1000-tfidf-popularity-v1",
        "seed_status": "degraded",
        "evidence_status": "demo_only",
        "export_cutoff": snapshot_end.isoformat(),
        "dataset_counts": counts,
        "popularity": popularity_scores(snapshot) or {},
        "content_vectors": vectors,
        "cluster_model": None,
        "tree_model": None,
    })
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text(json.dumps(artifact, separators=(",", ":"), sort_keys=True), encoding="utf-8")


def run(seed_dir, catalog_path, baseline_path, metrics_path, artifact_path):
    source, snapshot_end, vectors = _seed_source(seed_dir, catalog_path)
    roster = _csv_rows(seed_dir / "week6_cohort_map.csv")
    rated = set(source["ratings_by_user"])
    if len(roster) != 1000 or rated != {row["user_key"] for row in roster}:
        raise SystemExit("Expected exactly the 1,000 rated users from the Helio roster")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    if baseline["cutoff"] != snapshot_end.isoformat():
        raise SystemExit("Baseline and seed snapshot cutoffs must match")
    times = sorted({row["event_time"] for row in source["ratings"]})
    ranking_cutoff = times[int(len(times) * 0.8)]
    ranking = evaluate_ranking(source, ranking_cutoff, snapshot_end, catalog_for_ranking(catalog_path), vectors)
    metrics = public_metrics(source, snapshot_end, baseline, ranking)
    metrics.append(("ranking", "", "holdout_cutoff_utc", ranking_cutoff.isoformat(), ""))
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    with metrics_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("section", "scope", "metric", "value", "support"))
        writer.writerows(metrics)

    write_serving_artifact(source, snapshot_end, vectors, artifact_path)
    print(f"Wrote {len(metrics)} aggregate metrics with {ranking[1]} ranking queries")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-dir", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, default=ROOT / "frontend" / "public" / "data" / "catalog.json")
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--serving-artifact", type=Path, required=True)
    args = parser.parse_args()
    run(args.seed_dir, args.catalog, args.baseline, args.metrics, args.serving_artifact)


if __name__ == "__main__":
    main()
