# CineMind Helio synthetic cohort (1,000 accounts)

This frozen export contains exactly the 1,000 synthetic accounts seeded for CineMind on 2026-11-18. The snapshot cutoff was 2026-12-08T06:27:28.762006+00:00. The same cutoff bounds server receipt time and effective event time.

| File | Data rows |
| --- | ---: |
| ratings.csv | 35,030 |
| watches_for_mining.csv | 0 |
| searches.csv | 0 |
| week6_cohort_map.csv | 1,000 |
| week6_export_context.csv | 1 |

Each account has 30–40 distinct title ratings. The user and event keys are aliases generated only for this snapshot. The files omit account identifiers, credentials, raw search text, and session keys. The cohort map records synthetic membership. The group name records the seed batch.

The rating policy is `disliked` from 0 to 4.5, `neutral` from 5 to 7.5, and `liked` from 8 to 10. This export covers only 5–10, so `disliked` has zero examples. Both watch-activity features have zero variance. The classification and ranking metrics describe this synthetic cohort.

## Reproduce the aggregate report

Run from the repository root with the mining Python environment and scikit-learn installed.

```sh
python mining/week6_baseline_export.py \
  --seed-dir mining/data/helio-1000 \
  --output-dir tmp/helio-1000/baseline

PYTHONPATH=backend/src python mining/evaluate_helio_1000.py \
  --seed-dir mining/data/helio-1000 \
  --baseline tmp/helio-1000/baseline/baseline_metrics.json \
  --metrics tmp/helio-1000/metrics.csv \
  --serving-artifact tmp/helio-1000/recommendation_artifact.json
```

The Decision Tree features use history strictly before each target rating and require at least one earlier event from that user. The tree uses chronological 60/20/20 splits by distinct target timestamps. The report includes macro-F1 over the three prescribed labels and over the two observed labels.

K-means uses the end-of-snapshot user profiles and reports silhouette, seed stability, and cluster sizes. The Helio artifact includes Popularity and TF-IDF content scoring. The cluster median pairwise ARI fell below the existing 0.8 gate. The tree fit uses two observed classes. Both components remain optional in the recommendation API.

The ranking cutoff is the 80th percentile of distinct rating timestamps. Popularity and profiles use history strictly before that cutoff. The evaluation ranks the full catalog after excluding titles already rated or watched by the account. It averages Precision, Recall and NDCG at 5 and 10 over accounts with at least one unseen held-out `liked` title.

[Aggregate CSV](../../results/helio-1000/metrics.csv)
