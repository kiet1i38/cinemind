# CineMind synthetic half-point rating experiment

This derived dataset uses the 35,030 ratings and 1,000 synthetic users in the [original Helio snapshot](../helio-1000/). It preserves each user's titles, event timestamps, and rating count. User and rating keys are the original snapshot-local aliases.

The experiment assigns each user all 21 half-point values from 0 to 10. It assigns additional ratings to successive levels, rotating the starting level across users. Within each user's history, score assignment follows the original rating order, with deterministic tie-breaking. Every score has 1,668 or 1,669 observations. The original cohort map and the empty watch and search inputs are reused.

| Label | Range | Ratings |
| --- | ---: | ---: |
| Disliked | 0–4.5 | 16,682 |
| Neutral | 5–7.5 | 10,008 |
| Liked | 8–10 | 8,340 |

The offline experiment treats its generated zeros as valid disliked ratings. The standard importer retains its original handling of legacy zero values. The Decision Tree test has 968 rows across all three labels, with 34.61% accuracy and 0.309377 macro-F1. These metrics describe the rescaled synthetic labels. The ranking holdout contains 867 eligible users and zero users with prior liked ratings at the cutoff.

## Reproduce

Run from the repository root with the mining Python environment and scikit-learn installed.

```sh
PYTHONPATH=backend/src python mining/evaluate_helio_1000_balanced.py
```

In PowerShell, set `$env:PYTHONPATH = 'backend/src'` before running the Python command. The script writes both CSV files to `tmp/helio-1000-balanced/`.

[Metrics CSV](../../results/helio-1000-balanced/metrics.csv)
