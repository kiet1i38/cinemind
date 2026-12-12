# CineMind Helio signal ratings (1,000 accounts)

This derived dataset reuses every user and title from the [Helio snapshot](../helio-1000/). It rewrites `rating_value` and `rated_at`. Watches, searches, the cohort map and the export context are the original files.

## How ratings are generated

`mining/evaluate_helio_1000_signal.py` gives each user two favourite genres and one avoided genre, drawn from the genres that user actually rated. For every rating it computes:

```
latent = share of favourite genres - share of avoided genres + user bias N(0, 0.15) + noise N(0, 0.2)
```

The ratings are ranked by latent score and cut at fixed shares. Within each label the scores spread evenly over that label's half-point levels. Rating 0 is not used, because the Week 6 importer drops it as a legacy "No rating" row.

| Label | Range | Target share | Ratings |
| --- | ---: | ---: | ---: |
| Disliked | 0.5–4.5 | 22% | 7,707 |
| Neutral | 5–7.5 | 28% | 9,808 |
| Liked | 8–10 | 50% | 17,515 |

The shares follow the positivity bias of real rating data. The rationale is in [rating-label-thresholds.md](../../../docs/rating-label-thresholds.md).

The original seed wrote most users' ratings at a single instant, so no rating had any earlier history and the tree trained on only 4,786 rows. The generator keeps each user's original order and spaces their ratings 6 hours apart. This gives 34,030 usable rows. The first rating of each user has no history.

## Decision Tree result (seed 42, noise 0.2)

The tree uses nine features: the six Week 6 features plus `user_prior_mean`, `genre_prior_mean` and `disliked_genre_affinity`. It is fitted with `class_weight="balanced"`. The test split has 6,806 rows: 1,479 disliked, 1,892 neutral, 3,435 liked. CIs are 95% bootstrap intervals over 1,000 resamples.

| Model | Macro-F1 | 95% CI |
| --- | ---: | --- |
| Decision Tree | 0.611 | 0.599–0.622 |
| Stratified random | 0.335 | 0.324–0.347 |
| Tree trained on shuffled labels | 0.328 | 0.318–0.339 |
| Majority class | 0.224 | 0.220–0.227 |

Per-class F1: disliked 0.635, neutral 0.473, liked 0.725.

**Ceiling.** Labelling every rating with the generator's own noiseless taste score gives macro-F1 0.709 at noise 0.2. No model can beat that. The tree reaches 86% of it. The ceiling is 0.839 at noise 0.1 and 0.917 at noise 0.05.

## What moved the score (ablation, same seed)

| Change | Macro-F1 |
| --- | ---: |
| Original timestamps, six features | 0.410 |
| Spread timestamps | 0.424 |
| + `class_weight="balanced"` | 0.506 |
| + three rating-history features | 0.611 |

The script writes these rows to the `ablation` key and the ceiling to `oracle_ceiling_macro_f1` in `metrics.json`. The ceilings at noise 0.1 and 0.05 come from `--noise 0.1` and `--noise 0.05` runs.

## Limits

- The data is synthetic. These numbers show that the pipeline can recover a known signal. They are not evidence about real users.
- The watch features are always zero because the snapshot has no watch events.

## Reproduce

```sh
cd mining
PYTHONPATH=../backend/src .venv/bin/python evaluate_helio_1000_signal.py
```

This takes about 25 minutes. `./reproduce.sh` at the repository root runs this and every other result in the report. Use `--noise` and `--seed` for other runs. Metrics are written to `mining/results/helio-1000-signal/metrics.json`.
