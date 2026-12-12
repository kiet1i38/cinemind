"""Run an offline 0–10 sensitivity experiment from the published synthetic cohort."""
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from decision_tree import chronological_split, class_counts
from evaluate_helio_1000 import catalog_for_ranking, evaluate_ranking, public_metrics
from kmeans import fit_clusters
from preference_features import prepare_events
from user_behavior_features import build_snapshot
from week6_baseline_export import (
    COHORT, _aware, _backend, _catalog, _content_vectors, _csv_rows,
    _fit_tree, _read_json, _source, _training_rows,
)

ROOT = Path(__file__).resolve().parents[1]
original = ROOT / "mining/data/helio-1000"
output = ROOT / "tmp/helio-1000-balanced"
catalog_path = ROOT / "frontend/public/data/catalog.json"
levels = [format(Decimal(step) / 2, ".1f") for step in range(21)]


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def stable_hash(value):
    return sha256(("cinemind-balanced-v1:" + value).encode()).hexdigest()


def balanced_ratings(rows):
    by_user = defaultdict(list)
    for row in rows:
        by_user[row["user_key"]].append(row)
    offset = 0
    for user_key in sorted(by_user, key=stable_hash):
        ratings = sorted(by_user[user_key], key=lambda row: (
            Decimal(row["rating_value"]), stable_hash(row["target_key"]),
        ))
        base, extras = divmod(len(ratings), len(levels))
        extra_indices = {(offset + index) % len(levels) for index in range(extras)}
        scores = [
            level for index, level in enumerate(levels)
            for _ in range(base + (index in extra_indices))
        ]
        for row, score in zip(ratings, scores):
            row["rating_value"] = score
        offset += extras
    return by_user


def main():
    ratings_csv = original / "ratings.csv"
    source_hash = sha256(ratings_csv.read_bytes()).hexdigest()
    rows = _csv_rows(ratings_csv)
    unchanged_columns = [field for field in rows[0] if field != "rating_value"]
    fingerprint = [tuple(row[field] for field in unchanged_columns) for row in rows]
    by_user = balanced_ratings(rows)
    counts = Counter(row["rating_value"] for row in rows)
    assert len(by_user) == 1000 and len(rows) == 35030
    assert set(counts) == set(levels) and max(counts.values()) - min(counts.values()) <= 1
    assert all({row["rating_value"] for row in owned} == set(levels) for owned in by_user.values())
    assert fingerprint == [tuple(row[field] for field in unchanged_columns) for row in rows]
    fields = tuple(rows[0])
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "ratings.csv", fields, ([row[field] for field in fields] for row in rows))
    print(f"Verified balanced CSV for {len(by_user)} users with {sum(counts.values())} ratings.", flush=True)

    # These zeros are generated scores. This experiment uses the shared labeler
    # directly so the legacy Week 6 importer's no-rating filter stays intact.
    ratings, watches, searches, _ = prepare_events(
        _csv_rows(output / "ratings.csv"), _csv_rows(original / "watches_for_mining.csv"),
        _csv_rows(original / "searches.csv"),
    )
    assert Counter(row["label"] for row in ratings if Decimal(row["rating_value"]) == 0) == {
        "disliked": counts["0.0"],
    }
    cutoff = _aware(_csv_rows(original / "week6_export_context.csv")[0]["export_cutoff"])
    catalog = _read_json(catalog_path)
    _, genres, universe = _catalog(catalog)
    vectors = _content_vectors(catalog)
    source = _source(ratings, watches, searches, genres, universe)
    assert all(row["event_time"] < cutoff and row["show_id"] in genres for row in ratings)
    features = _training_rows(source, vectors, _backend(), cutoff)
    tree, _, metrics, sizes = _fit_tree(features)
    supports = {
        split: class_counts(split_rows)
        for split, split_rows in zip(("train", "validation", "test"), chronological_split(features))
    }
    assert all(count > 0 for split_counts in supports.values() for count in split_counts.values())
    _, cluster = fit_clusters(build_snapshot(source, COHORT, cutoff))
    baseline = {
        "test_metrics": metrics["test_metrics"],
        "splits": sizes,
        "tree": {"validation_macro_f1": tree["validation_macro_f1"]},
        "cluster": cluster["selection_detail"],
    }
    times = sorted({row["event_time"] for row in ratings})
    ranking_cutoff = times[int(len(times) * 0.8)]
    ranking = evaluate_ranking(source, ranking_cutoff, cutoff, catalog_for_ranking(catalog_path), vectors)
    results = public_metrics(source, cutoff, baseline, ranking)
    results += [("dataset", level, "ratings_by_score", counts[level], "") for level in levels]
    results += [
        ("tree", split, label + "_support", count, "")
        for split, split_counts in supports.items() for label, count in split_counts.items()
    ]
    results.append(("ranking", "", "holdout_cutoff_utc", ranking_cutoff.isoformat(), ""))
    write_csv(output / "metrics.csv", ("section", "scope", "metric", "value", "support"), results)
    assert sha256(ratings_csv.read_bytes()).hexdigest() == source_hash
    print(json.dumps({
        "scores": [min(counts.values()), max(counts.values())],
        "labels": Counter(row["label"] for row in ratings),
        "tree_test_metrics": metrics["test_metrics"],
        "tree_supports": supports,
        "cluster": cluster["selection_detail"],
        "ranking_users": ranking[1],
        "ranking_warm_users": ranking[2],
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
