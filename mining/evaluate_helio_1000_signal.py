"""Regenerate Helio ratings from a genre-taste signal, then test whether the Decision Tree beats baselines.

Keeps every user and title from mining/data/helio-1000 and rewrites rating_value and rated_at.
The seed wrote most users' ratings at one instant, which leaves no prior history for the tree;
retime() keeps each user's original order and spaces the ratings RETIME_STEP apart.
Each user gets two favourite genres and one avoided genre, drawn from the genres they actually rated.
latent = (share of favourite genres) - (share of avoided genres) + user bias + noise; global ranks of
latent are cut at TARGET_SHARES, so label shares are exact and higher latent always means a higher label.
"""
import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from datetime import timedelta
from hashlib import sha256
from pathlib import Path

import numpy
from sklearn.metrics import f1_score

from decision_tree import chronological_split, fit_preference_model, matrix
from evaluate_helio_1000 import catalog_for_ranking, owned_ratings
from hybrid_ranking import popularity_scores, ranking_metrics
from kmeans import fit_clusters
from user_behavior_features import build_future_targets, build_snapshot
from week6_tree_export import build_tree_model
from preference_features import LABELS, label_for, prepare_events
from week5_artifacts import TREE_FEATURES as WEEK5_TREE_FEATURES
from week6_baseline_export import COHORT, TREE_FEATURES, _aware, _cluster_fragment, _backend, _catalog, _content_vectors, _csv_rows, _read_json, _source, _training_rows

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "mining/data/helio-1000"
CATALOG = ROOT / "frontend/public/data/catalog.json"
TARGET_SHARES = {"disliked": 0.22, "neutral": 0.28, "liked": 0.50}
# 0 is left out: the Week 6 importer drops it as a legacy "No rating" row.
LEVELS = {
    "disliked": ["0.5", "1.0", "1.5", "2.0", "2.5", "3.0", "3.5", "4.0", "4.5"],
    "neutral": ["5.0", "5.5", "6.0", "6.5", "7.0", "7.5"],
    "liked": ["8.0", "8.5", "9.0", "9.5", "10.0"],
}
BOOTSTRAP_ROUNDS = 1000
RETIME_STEP = timedelta(hours=6)
RANKING_MODES = ("popularity", "content", "cluster", "p_like", "hybrid")


def user_rng(user_key, seed):
    return random.Random(int(sha256(f"cinemind-signal-v1:{seed}:{user_key}".encode()).hexdigest(), 16))


def tastes(rows, genres, seed):
    rated = defaultdict(Counter)
    for row in rows:
        rated[row["user_key"]].update(genres[row["show_id"]])
    result = {}
    for user_key, counts in rated.items():
        rng = user_rng(user_key, seed)
        pool = sorted(counts)
        rng.shuffle(pool)
        result[user_key] = {"liked": set(pool[:2]), "avoided": set(pool[2:3]), "bias": rng.gauss(0.0, 0.15)}
    return result


def signal_ratings(rows, genres, noise, seed):
    """Rewrite rating_value in place; returns the latent score per target_key."""
    taste = tastes(rows, genres, seed)
    latent = {}
    for row in rows:
        user = taste[row["user_key"]]
        show_genres = genres[row["show_id"]] or {""}
        rng = user_rng(row["target_key"], seed)
        latent[row["target_key"]] = (
            len(show_genres & user["liked"]) / len(show_genres)
            - len(show_genres & user["avoided"]) / len(show_genres)
            + user["bias"] + rng.gauss(0.0, noise)
        )
    ordered = sorted(rows, key=lambda row: (latent[row["target_key"]], row["target_key"]))
    start = 0
    for index, label in enumerate(LABELS):
        end = len(ordered) if index == len(LABELS) - 1 else start + round(TARGET_SHARES[label] * len(ordered))
        band, levels = ordered[start:end], LEVELS[label]
        for position, row in enumerate(band):
            row["rating_value"] = levels[position * len(levels) // len(band)]
        start = end
    return latent


def retime(rows, cutoff):
    by_user = defaultdict(list)
    for row in rows:
        by_user[row["user_key"]].append(row)
    for owned in by_user.values():
        owned.sort(key=lambda row: (row["rated_at"], row["target_key"]))
        start = _aware(owned[0]["rated_at"])
        for index, row in enumerate(owned):
            moment = start + index * RETIME_STEP
            if moment >= cutoff:
                raise ValueError("retimed rating would fall after the export cutoff")
            row["rated_at"] = moment.isoformat()


def macro_f1(actual, predicted):
    return float(f1_score(actual, predicted, labels=list(LABELS), average="macro", zero_division=0))


def bootstrap_ci(actual, predicted, seed):
    rng, n = numpy.random.default_rng(seed), len(actual)
    actual, predicted = numpy.asarray(actual), numpy.asarray(predicted)
    scores = [macro_f1(actual[idx], predicted[idx]) for idx in (rng.integers(0, n, n) for _ in range(BOOTSTRAP_ROUNDS))]
    return float(numpy.percentile(scores, 2.5)), float(numpy.percentile(scores, 97.5))


def tree_predictions(train, validation, test, feature_order=TREE_FEATURES, class_weight="balanced"):
    bundle, _ = fit_preference_model(train, validation, feature_order=feature_order, class_weight=class_weight)
    _, encoded = matrix(test, feature_order, bundle["medians"])
    return [str(value) for value in bundle["tree"].predict(numpy.asarray(encoded, dtype=float))]


def evaluate(features, seed):
    train, validation, test = chronological_split(features)
    actual = [row["label"] for row in test]
    rng = random.Random(seed)
    train_labels = [row["label"] for row in train]
    majority = Counter(train_labels).most_common(1)[0][0]
    shuffled_labels = [row["label"] for row in train + validation]
    rng.shuffle(shuffled_labels)
    shuffled = [dict(row, label=label) for row, label in zip(train + validation, shuffled_labels)]
    predictions = {
        "tree": tree_predictions(train, validation, test),
        "majority": [majority] * len(test),
        "stratified_random": [rng.choice(train_labels) for _ in test],
        "tree_shuffled_labels": tree_predictions(shuffled[:len(train)], shuffled[len(train):], test),
    }
    results = {"supports": {name: dict(Counter(row["label"] for row in part))
                            for name, part in (("train", train), ("validation", validation), ("test", test))}}
    for name, predicted in predictions.items():
        per_class = f1_score(actual, predicted, labels=list(LABELS), average=None, zero_division=0)
        low, high = bootstrap_ci(actual, predicted, seed)
        results[name] = {"macro_f1": round(macro_f1(actual, predicted), 4), "ci95": [round(low, 4), round(high, 4)],
                         "f1_by_class": {label: round(float(score), 4) for label, score in zip(LABELS, per_class)}}
    return results


def scored(actual, predicted, seed):
    low, high = bootstrap_ci(actual, predicted, seed)
    return {"macro_f1": round(macro_f1(actual, predicted), 4), "ci95": [round(low, 4), round(high, 4)]}


def ablation(original_time_features, features, seed):
    """Add one change at a time: spread timestamps, then class weighting, then the rating-history features."""
    steps = [("original_timestamps_6_features", original_time_features, WEEK5_TREE_FEATURES, None),
             ("retimed_6_features", features, WEEK5_TREE_FEATURES, None),
             ("retimed_6_features_balanced", features, WEEK5_TREE_FEATURES, "balanced"),
             ("retimed_9_features_balanced", features, TREE_FEATURES, "balanced")]
    result = {}
    for name, rows, feature_order, class_weight in steps:
        train, validation, test = chronological_split(rows)
        predicted = tree_predictions(train, validation, test, list(feature_order), class_weight)
        result[name] = {**scored([row["label"] for row in test], predicted, seed), "train_rows": len(train)}
    return result


def oracle_ceiling(rows, genres, noise, seed):
    """Macro-F1 of labelling every rating with the generator's noiseless score: no model can do better."""
    noisy = [dict(row) for row in rows]
    noiseless = [dict(row) for row in rows]
    signal_ratings(noisy, genres, noise, seed)
    signal_ratings(noiseless, genres, 0.0, seed)
    label = lambda row: label_for(row["rating_value"], "oracle ceiling")
    return round(macro_f1([label(row) for row in noisy], [label(row) for row in noiseless]), 4)


def ranking_models(source, features, cutoff):
    """Popularity, cluster and tree fitted only on history before the ranking cutoff."""
    prior = build_snapshot(source, COHORT, cutoff)
    bundle, cluster_report = fit_clusters(prior)
    cluster = _cluster_fragment(prior, bundle, cluster_report)["cluster_model"] if bundle else None
    detail = cluster_report["selection_detail"]
    cluster_metrics = {"k": bundle["k"] if bundle else None, "silhouette": detail.get("silhouette"),
                       "median_pairwise_ari": detail.get("median_pairwise_ari"),
                       "cluster_counts": detail.get("cluster_counts"),
                       "passes_gate": bool(bundle and bundle.get("signal_eligible"))}
    train, validation, _ = chronological_split([row for row in features if row["rated_at"] < cutoff])
    tree_bundle, _ = fit_preference_model(train, validation, feature_order=TREE_FEATURES)
    return {"popularity": popularity_scores(prior) or {}, "cluster_model": cluster,
            "tree_model": build_tree_model(tree_bundle)}, prior, cluster_metrics


def ranking_report(source, features, catalog, vectors, end):
    """Replay service.recommend for every user with a held-out liked title, in all five modes."""
    from cinemind.recommendations.baseline_features import live_cluster_id, live_tree_features
    from cinemind.recommendations.core import content_similarity_scores, rank_recommendations

    times = sorted({row["event_time"] for row in source["ratings"]})
    cutoff = times[int(len(times) * 0.8)]
    models, prior, cluster_metrics = ranking_models(source, features, cutoff)
    artifact = {**models, "content_vectors": vectors}
    genres, titles = source["catalog_genres"], set(source["catalog_genres"])
    candidates = {user: titles.difference(prior["users"].get(user, {}).get("seen", ())) for user in source["ratings_by_user"]}
    positives = defaultdict(set)
    for row in build_future_targets(source, cutoff, end, candidates):
        if row["label"] == "liked":
            positives[row["user_key"]].add(row["show_id"])
    scores = defaultdict(list)
    for index, (user_key, relevant) in enumerate(sorted(positives.items())):
        ratings = owned_ratings(source, user_key, cutoff)
        seen = titles - candidates[user_key]
        tree_rows = live_tree_features(ratings, [], [], genres, vectors, sorted(candidates[user_key]), cutoff)
        context = dict(catalog=catalog, ratings=ratings, seen_show_ids=seen, artifact=artifact, limit=10,
                       content_similarity=content_similarity_scores(ratings, vectors, now=cutoff),
                       tree_features_by_show=tree_rows, now=cutoff,
                       assigned_cluster=live_cluster_id(ratings, [], [], genres, models["cluster_model"], cutoff))
        for mode in RANKING_MODES:
            ranking = [item["title"]["show_id"] for item in rank_recommendations(algorithm=mode, **context)["items"]]
            for k in (5, 10):
                for metric, value in ranking_metrics(ranking, relevant, k).items():
                    if metric in ("precision", "recall", "ndcg"):
                        scores[f"{mode}/{metric}@{k}"].append(value)
        if index % 100 == 0:
            print(f"ranking: {index}/{len(positives)} users", flush=True)
    warm = sum(bool(prior["users"].get(user, {}).get("liked_ids")) for user in positives)
    return {"holdout_cutoff": cutoff.isoformat(), "eligible_users": len(positives), "users_with_liked_history": warm,
            "cluster_model": "ready" if models["cluster_model"] else "none", "cluster_metrics": cluster_metrics,
            "metrics": {name: round(float(numpy.mean(values)), 6) for name, values in sorted(scores.items())}}


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def self_check():
    genres = {"a": {"Action"}, "b": {"Action"}, "c": {"Drama"}, "d": {"Comedy"}}
    rows = [{"target_key": f"t{i}", "user_key": f"u{i % 4}", "show_id": "abcd"[i % 4], "rating_value": "5"}
            for i in range(200)]
    latent = signal_ratings(rows, genres, noise=0.3, seed=1)
    labels = Counter("disliked" if float(r["rating_value"]) <= 4.5 else "neutral" if float(r["rating_value"]) < 8 else "liked"
                     for r in rows)
    assert labels == {"disliked": 44, "neutral": 56, "liked": 100}, labels
    by_latent = sorted(rows, key=lambda r: latent[r["target_key"]])
    values = [float(r["rating_value"]) for r in by_latent]
    assert values == sorted(values), "rating must be monotone in latent score"
    assert all(r["rating_value"] != "0.0" for r in rows)
    timed = [{"user_key": "u", "target_key": f"t{i}", "rated_at": "2026-11-18T00:00:00+00:00"} for i in (2, 1)]
    retime(timed, _aware("2026-12-01T00:00:00+00:00"))
    assert [r["rated_at"][11:13] for r in sorted(timed, key=lambda r: r["target_key"])] == ["00", "06"]
    print("self-check ok: exact label shares, monotone mapping, no zero ratings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--noise", type=float, default=0.2, help="std of per-rating noise on the latent score")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT / "mining/data/helio-1000-signal")
    parser.add_argument("--metrics", type=Path, default=ROOT / "mining/results/helio-1000-signal/metrics.json")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
    if args.self_check:
        return self_check()

    catalog = _read_json(CATALOG)
    _, genres, universe = _catalog(catalog)
    rows = _csv_rows(ORIGINAL / "ratings.csv")
    assert all(row["show_id"] in genres for row in rows)
    cutoff = _aware(_csv_rows(ORIGINAL / "week6_export_context.csv")[0]["export_cutoff"])
    ceiling = oracle_ceiling(rows, genres, args.noise, args.seed)
    signal_ratings(rows, genres, args.noise, args.seed)
    original_times = [dict(row) for row in rows]
    retime(rows, cutoff)
    fields = list(rows[0])
    write_csv(args.output / "ratings.csv", fields, ([row[field] for field in fields] for row in rows))
    print(f"wrote {len(rows)} ratings for {len({r['user_key'] for r in rows})} users to {args.output}", flush=True)

    ratings, watches, searches, _ = prepare_events(
        _csv_rows(args.output / "ratings.csv"), _csv_rows(ORIGINAL / "watches_for_mining.csv"),
        _csv_rows(ORIGINAL / "searches.csv"))
    source = _source(ratings, watches, searches, genres, universe)
    vectors = _content_vectors(catalog)
    features = _training_rows(source, vectors, _backend(), cutoff)
    report = {"noise": args.noise, "seed": args.seed, "labels": dict(Counter(r["label"] for r in ratings)),
              "tree_rows": len(features), "oracle_ceiling_macro_f1": ceiling, **evaluate(features, args.seed)}
    early, early_watches, early_searches, _ = prepare_events(
        original_times, _csv_rows(ORIGINAL / "watches_for_mining.csv"), _csv_rows(ORIGINAL / "searches.csv"))
    early_source = _source(early, early_watches, early_searches, genres, universe)
    report["ablation"] = ablation(_training_rows(early_source, vectors, _backend(), cutoff), features, args.seed)
    print(json.dumps(report, indent=2), flush=True)
    report["ranking"] = ranking_report(source, features, catalog_for_ranking(CATALOG), vectors, cutoff)
    args.metrics.parent.mkdir(parents=True, exist_ok=True)
    args.metrics.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
