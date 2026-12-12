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
from preference_features import LABELS, prepare_events
from week6_baseline_export import TREE_FEATURES, _aware, _backend, _catalog, _content_vectors, _csv_rows, _read_json, _source, _training_rows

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


def tree_predictions(train, validation, test):
    bundle, _ = fit_preference_model(train, validation, feature_order=TREE_FEATURES)
    _, encoded = matrix(test, TREE_FEATURES, bundle["medians"])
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
    signal_ratings(rows, genres, args.noise, args.seed)
    retime(rows, cutoff)
    fields = list(rows[0])
    write_csv(args.output / "ratings.csv", fields, ([row[field] for field in fields] for row in rows))
    print(f"wrote {len(rows)} ratings for {len({r['user_key'] for r in rows})} users to {args.output}", flush=True)

    ratings, watches, searches, _ = prepare_events(
        _csv_rows(args.output / "ratings.csv"), _csv_rows(ORIGINAL / "watches_for_mining.csv"),
        _csv_rows(ORIGINAL / "searches.csv"))
    source = _source(ratings, watches, searches, genres, universe)
    features = _training_rows(source, _content_vectors(catalog), _backend(), cutoff)
    report = {"noise": args.noise, "seed": args.seed, "labels": dict(Counter(r["label"] for r in ratings)),
              "tree_rows": len(features), **evaluate(features, args.seed)}
    args.metrics.parent.mkdir(parents=True, exist_ok=True)
    args.metrics.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
