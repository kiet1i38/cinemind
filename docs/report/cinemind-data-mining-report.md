---
title: "CineMind: a movie recommender combining TF-IDF, a decision tree, and K-means"
subtitle: "Data Mining course project report"
author:
  - "[University] · [Faculty]"
  - "Instructor: [Instructor name]"
  - "Team: [Full name 1 – Student ID] · [Full name 2 – Student ID]"
date: "[Semester, academic year]"
lang: en
toc-title: "Contents"
abstract: |
  CineMind recommends a Top-5 or Top-10 list of movies to each user from a Netflix catalog of 8,807 titles. This report follows the CRISP-DM 1.0 process and uses four techniques: TF-IDF with cosine similarity to measure content similarity, a decision tree to predict whether a user will like, feel neutral about, or dislike a title, K-means to group users by genre taste, and a hybrid ranking function that combines these signals with popularity. The original snapshot of 1,000 synthetic users has no ratings below 5, and most of its ratings share one timestamp. The team therefore generated a "signal" dataset with all three classes and a clear time order. On that dataset, the decision tree reaches a macro-F1 of 0.611 (95% CI 0.599–0.622). This beats every baseline (best 0.335) and reaches 86% of the theoretical ceiling of 0.709. An ablation shows that class weighting and three rating-history features account for most of the gain. In ranking, the hybrid reaches an NDCG@10 of 0.0096 against 0.0030 for popularity, but it falls below content similarity (0.0184) and the decision tree's like probability (0.0890) on their own. K-means does not meet the stability criterion (ARI 0.526 against a threshold of 0.8). All results come from synthetic data and are not yet validated on real users.
---

# Business understanding

The report follows CRISP-DM 1.0 (Chapman et al., 2000; Wirth & Hipp, 2000). Each chapter covers one phase of the process. This chapter defines the problem, the data mining goals, and the success criteria. Chapter 5 evaluates the results against the same criteria.

## Background and problem

CineMind is a web application that recommends movies. Its catalog comes from the Kaggle dataset *Netflix Movies and TV Shows*, with 8,807 titles and 42 genres. The catalog is too large for users to browse by hand, and a single "most popular" list is the same for everyone.

The system recommends a Top-5 or Top-10 list of titles that the user has not watched yet. Each recommendation carries a short reason, such as "Similar to titles you rated highly".

## Data mining goals

Table 1.1 maps the business goal to four data mining tasks. Popularity serves only as a baseline and does not count as a mining technique.

| Task | Technique | Success criterion |
| --- | --- | --- |
| Measure content similarity | TF-IDF and cosine similarity | Usable as the content component of the hybrid |
| Predict preference (disliked, neutral, liked) | Decision tree | Macro-F1 above every baseline, with non-overlapping 95% CIs |
| Group users by taste | K-means | Silhouette > 0 and median ARI ≥ 0.8 |
| Rank recommendations | Weighted hybrid | NDCG@10 above popularity |

: Table 1.1. Tasks, techniques, and success criteria

The team uses macro-F1 instead of accuracy because the classes are imbalanced. A model that always predicts `liked` reaches an accuracy of about 0.5 on the signal dataset, but its macro-F1 is only 0.22.

## Constraints and risks

- The behavior data is synthetic: 1,000 accounts and 35,030 ratings. The results do not generalize to real users.
- New users have no history (the cold-start problem). The hybrid drops missing components and gives their weight to the remaining components.
- A prediction may use only data from before the moment it predicts. The data is therefore split into train, validation, and test sets by time, not at random.

## Tools

Offline training uses Python and scikit-learn. The application uses PostgreSQL, FastAPI, and React. The backend does not depend on scikit-learn: the models are exported to JSON, and the backend walks the tree itself.

# Data understanding

## Data sources

| Source | Content | Location in the repository |
| --- | --- | --- |
| Catalog | Kaggle *Netflix Movies and TV Shows*, cleaned | `frontend/public/data/catalog.json` |
| Behavior | Helio snapshot exported from PostgreSQL, cutoff 2026-12-08 | `mining/data/helio-1000/` |

: Table 2.1. Data sources

The two sources join on the `show_id` key.

## Data description

| Attribute | Value |
| --- | --- |
| Titles in the catalog | 8,807 (6,131 movies, 2,676 TV shows) |
| Genres | 42 |
| Accounts | 1,000 (synthetic) |
| Ratings | 35,030, with 30–40 ratings per account |
| Rated titles | 855, all of them movies |
| Watch events and search events | 0 |
| Rating scale | 0–10 in steps of 0.5 |

: Table 2.2. Descriptive statistics

Every rated title is a movie. The model has therefore never seen a rating for a TV show, and recommendations for TV shows rely only on content and popularity.

## Data exploration

Figure 2.1 (left) shows that the original snapshot contains only rating levels from 5 to 10, with about 3,100–3,300 ratings at each level. Under the label thresholds in Section 3.3, the snapshot has 0 disliked ratings, 19,113 neutral ratings (55%), and 15,917 liked ratings (45%). Only 855 of the 8,807 titles, about 10% of the catalog, have any rating.

![Figure 2.1. Rating distribution of the original snapshot (left) and the signal dataset (right), colored by label](figures/rating-histogram.png){width=100%}

## Data quality

| Problem | Consequence | Handling |
| --- | --- | --- |
| No ratings below 5 | No `disliked` class, so the tree can learn only 2 of 3 classes | Generate a signal dataset with all 3 classes (Section 3.4) |
| 858 of 1,000 accounts have every rating at one timestamp | Most ratings have no earlier history, so most rows drop out of training | Spread the timestamps and keep the order (Section 3.4) |
| No watch events or search events | The two watch-based features (`watch_event_rows_7d`, `unique_watched_titles_30d`) are always 0 | Reported as a limitation (Section 5.7) |
| Synthetic data | Results do not generalize to real users | Reported as a limitation (Section 5.7) |

: Table 2.3. Data quality problems

The original snapshot is enough to test that the pipeline runs correctly. It is not enough to evaluate the models.

# Data preparation

## Data selection

- Only events before the snapshot cutoff are used.
- Ratings of 0 are removed, because that value is a legacy row that means "not rated".
- During ranking, titles that the user has already rated or watched are removed from the candidate list.

## Catalog cleaning

The `clean_row` function in `mining/data_cleaning.py` flags each catalog row that has one of these problems:

- a duplicate or missing `show_id`;
- a missing title, description, or genre list;
- a content type other than Movie or TV Show;
- a movie duration in minutes, or a TV show season count, in the wrong format.

The output is a cleaned CSV file and a manifest that records the flagged rows.

## Feature construction

### Text for TF-IDF

Each title gets one text built from its title, description, and genres. `TfidfVectorizer` lowercases the text, keeps stop words, and uses unigrams only. The vectors are L2-normalized, so the dot product of two vectors equals their cosine similarity.

### Class labels

Table 3.1 gives the thresholds that turn a rating into a label. The thresholds follow research on rating consistency: users re-rate extreme values more consistently than middle values (Amatriain et al., 2009), and online rating distributions are usually J-shaped (Hu et al., 2009). The `liked` class starts at 8 of 10, which matches the MovieLens convention of 4 of 5 stars.

| Label | Rating range |
| --- | --- |
| disliked | 0.5–4.5 |
| neutral | 5–7.5 |
| liked | 8–10 |

: Table 3.1. Label thresholds

### Decision tree features

The tree uses 9 features in the four groups of Table 3.2. Every feature uses only the history before the rating that the tree predicts, so that the model never sees future data.

| Group | Feature | Meaning |
| --- | --- | --- |
| Content | `content_profile_similarity` | Cosine between the target title and the mean vector of liked titles |
| Genre | `genre_affinity` | Genre overlap with liked titles |
| Activity | `watch_event_rows_7d`, `unique_watched_titles_30d` | Recent watch events |
| | `liked_titles_30d`, `days_since_last_interaction` | Recent ratings |
| Rating history | `user_prior_mean` | The user's mean rating so far |
| | `genre_prior_mean` | The user's mean rating for the genres of the target title |
| | `disliked_genre_affinity` | Overlap with the genres the user has disliked |

: Table 3.2. Decision tree features

The rating-history group was added after an error analysis of the tree (Section 5.2). Missing values are replaced by the median of the training set. Each feature also gets a missing-value indicator column, so that the tree can tell "missing" apart from "equal to the median".

### User vectors for K-means

Each user is a vector of genre shares across the titles they liked, plus two watch counts transformed with `log1p`. `StandardScaler` standardizes the vectors and is fitted only on users with enough data.

## The signal dataset

The original snapshot has the two problems in Section 2.4. The script `mining/evaluate_helio_1000_signal.py` generates the `helio-1000-signal` dataset to fix them, in four steps:

1. Give each user 2 favorite genres and 1 avoided genre, drawn from the genres that the user rated.
2. Give each rating a latent score: favorite-genre share − avoided-genre share + a per-user bias + noise N(0, 0.2).
3. Sort all ratings by latent score, and cut them into 22% disliked, 28% neutral, and 50% liked.
4. Keep each user's rating order, and space the ratings 6 hours apart.

The 22/28/50 split imitates the tendency of real users to rate high. The signal dataset has 7,707 disliked, 9,808 neutral, and 17,515 liked ratings (Figure 2.1, right). After the timestamps are spread, 34,030 rows have history and can be used for training, against 4,786 rows in the original snapshot.

## Data split

The data is split by time into 60% train, 20% validation, and 20% test (the `chronological_split` function). On the signal dataset, the three sets have 20,418, 6,806, and 6,806 rows. The validation set selects the pruning level of the tree. The test set is used once, to report the final result.

# Modeling

## Test design

| Task | Split | Metrics |
| --- | --- | --- |
| Classification | 60/20/20 by time | Macro-F1, per-class F1, 95% CI from 1,000 bootstrap resamples |
| Clustering | All users with enough data at the cutoff | Silhouette, median pairwise ARI across 5 seeds |
| Ranking | Cutoff at the 80th percentile of rating times, later ratings held out | Precision, recall, and NDCG at K = 5 and 10 |

: Table 4.1. Evaluation design for each task

The classification task has three baselines: always predict the most common class (majority), predict at random in proportion to the class shares, and a tree trained on shuffled labels. The last baseline detects data leakage. If the features do not leak the label, that tree performs at chance level. The ranking task is compared against popularity.

## TF-IDF and cosine similarity

Assumption: users like titles with similar descriptions and genres in a similar way. A user's content profile is the mean TF-IDF vector of the titles they liked, L2-normalized. The content score of a candidate title is the cosine between this profile and the title's vector.

| Where | Computation |
| --- | --- |
| Offline evaluation | Equal-weight mean of liked titles |
| Tree feature | As offline, computed for each rating separately |
| Content mode of the API | Weights decay with rating age (`e^(−age/30 days)`) and grow with rating strength, then 0.8 × cosine + 0.2 × genre score |

: Table 4.2. The three uses of cosine similarity

## Decision tree

Assumption: how much a user likes a title depends on genre taste, content similarity, and the user's rating habits.

| Parameter | Value | Reason |
| --- | --- | --- |
| `criterion` | `entropy` | Split on information gain |
| `min_samples_split`, `min_samples_leaf` | 4, 2 | Avoid very small leaves |
| `class_weight` | `balanced` | Liked is 50% of the data; without weights the tree ignores neutral and disliked |
| `random_state` | 42 | Reproducible results |

: Table 4.3. Decision tree parameters

The tree is selected in two steps:

1. Build the candidate trees: a depth-1 tree, a depth-3 tree, and one tree for each `ccp_alpha` value on the cost-complexity pruning path.
2. Keep the tree with the highest validation macro-F1. On a tie, keep the tree with fewer leaves, then the shallower tree.

The selected tree has a depth of 8 and 45 leaves. Its first two levels both split on `genre_prior_mean`, the user's mean rating for the genres of the target title. The cut points sit close to the label thresholds of Table 3.1, and every title with a `genre_prior_mean` of 3.27 or less is predicted disliked. The deeper levels split on `genre_affinity`, `disliked_genre_affinity`, and `user_prior_mean`.

```
genre_prior_mean <= 6.66
	genre_prior_mean <= 4.47
	genre_prior_mean >  4.47
genre_prior_mean >  6.66
	genre_prior_mean <= 8.30
	genre_prior_mean >  8.30
```

The tree outputs a predicted class and P(like), the share of liked samples in the leaf. The tree is exported to JSON so that the backend can walk it without scikit-learn.

## K-means

Assumption: users with similar genre shares among their liked titles have similar taste.

| Parameter | Value |
| --- | --- |
| Initialization | `k-means++`, `n_init = 10` |
| Cluster counts tried | K ∈ {2, 3, 4} |
| Seeds for the stability check | 0, 1, 2, 3, 42 |
| Choice of K | Highest silhouette; on a tie, the smaller K |

: Table 4.4. K-means parameters

The hybrid uses the cluster component only when the model passes three gates: silhouette > 0, median pairwise ARI ≥ 0.8, and no single-member cluster. The model output holds the centroids, the fitted scaler, and the popularity of each title within each cluster. A new user is assigned to the nearest centroid.

## Hybrid ranking

The `rank_recommendations` function in `backend/src/cinemind/recommendations/core.py` scores each candidate title as follows:

```
score(title) = Σ wᵢ × componentᵢ / Σ wᵢ
```

The sums run only over the components that the title has. When a component is missing, its weight goes to the remaining components.

| Component | Weight | Computation |
| --- | ---: | --- |
| Popularity | 0.50 | `log1p(liked count) / log1p(max)` |
| Cluster | 0.25 | Popularity of the title within the user's cluster |
| Content | 0.15 | Cosine from Section 4.2 |
| P(like) | 0.10 | Like probability from the decision tree |

: Table 4.5. Hybrid components and weights

Each component is clamped to [0, 1] rather than min-max scaled over the candidates. This keeps the reason thresholds meaningful: content ≥ 0.65 produces "Similar to titles you rated highly", cluster ≥ 0.65 produces "Popular in a similar preference group", and popularity ≥ 0.75 produces "Popular across the demo cohort". The API offers five modes: `popularity`, `content`, `cluster`, `p_like`, and `hybrid`.

# Evaluation

## Classification on the signal dataset

The test set has 6,806 rows: 1,479 disliked, 1,892 neutral, and 3,435 liked.

| Model | Macro-F1 | 95% CI |
| --- | ---: | --- |
| Decision tree | 0.611 | 0.599–0.622 |
| Random, stratified by class share | 0.335 | 0.324–0.347 |
| Tree trained on shuffled labels | 0.328 | 0.318–0.339 |
| Majority | 0.224 | 0.220–0.227 |

: Table 5.1. Macro-F1 on the test set

![Figure 5.1. Macro-F1 of the decision tree and the three baselines. The dashed line is the theoretical ceiling from Section 5.2](figures/macro-f1-baselines.png){width=80%}

The confidence interval of the tree does not overlap the interval of any baseline, so the gap is not a sampling accident. The tree trained on shuffled labels performs at chance level, so the features do not leak the label.

The per-class F1 of the tree is 0.635 for disliked, 0.473 for neutral, and 0.725 for liked. Figure 5.2 shows where the errors go. Neutral is the hardest class because it sits between the other two. The largest single error is liked rows predicted as neutral: 1,094 of 3,435, or 32%. Disliked and liked are rarely confused with each other.

![Figure 5.2. Confusion matrix of the decision tree on the test set. Percentages are per row](figures/confusion-matrix.png){width=55%}

## Theoretical ceiling and ablation

To find the highest reachable macro-F1, the team labeled the test rows with the generator's noise-free latent score. This oracle reaches a macro-F1 of 0.709 at a noise level of 0.2. No model can beat it, because the rest of the variation is random noise. The decision tree reaches 86% of this ceiling.

Figure 5.3 shows the ablation: each improvement is added in turn to the initial tree.

![Figure 5.3. Macro-F1 after each improvement](figures/ablation.png){width=80%}

- Spreading the timestamps adds only 0.014 to the macro-F1. However, it raises the training rows from 4,786 to 34,030 and narrows the confidence interval about threefold.
- Class weighting adds 0.082, and the three rating-history features add 0.105. Class weighting changes the training loss of the tree. The rating-history features change its input. Each accounts for a similar share of the gain.

Figure 5.4 shows how much the tree relies on the new features. `genre_prior_mean` alone carries 81% of the tree's total importance. The two watch-based features carry none, because the snapshot has no watch events.

![Figure 5.4. Feature importance in the final tree](figures/feature-importance.png){width=80%}

## Classification on the original snapshot

On the original snapshot, the final tree configuration (9 features, class weighting) reaches a macro-F1 of 0.295 over 3 classes, 0.443 over the 2 classes present, and an accuracy of 0.443. The test set has only 968 rows. The results are low because the snapshot has no disliked class and few rows with history (Section 2.4). This is why the team built the signal dataset.

## Clustering

The team ran K-means twice: on the original snapshot, and on the signal dataset at the ranking cutoff of Section 5.5. The second model is the one the hybrid uses in Section 5.5.

| Metric | Original snapshot | Signal dataset | Criterion |
| --- | ---: | ---: | --- |
| Selected K | 4 | 2 | |
| Silhouette | 0.264 | 0.228 | > 0 (both pass) |
| Median pairwise ARI | 0.526 | 0.633 | ≥ 0.8 (both fail) |
| Cluster sizes | 498, 167, 168, 167 | 811, 162 | No single-member cluster (both pass) |

: Table 5.2. K-means results on both datasets

On both datasets the clusters change considerably between seeds, so the cluster component is not stable enough to use. A likely cause is that the synthetic users do not form distinct taste groups: the generator gives each user favorite genres at random, without any shared group structure.

## Ranking

The team evaluated the five ranking modes on the signal dataset. Popularity, K-means, and the decision tree were trained only on data before the holdout cutoff. 833 users have at least one unwatched liked title in the holdout, and 825 of them already have liked history before the cutoff. Each user is ranked over the whole catalog minus the titles they watched, as the API does for a real request.

| Mode | Precision@10 | Recall@10 | NDCG@10 |
| --- | ---: | ---: | ---: |
| Popularity | 0.0026 | 0.0048 | 0.0030 |
| Cluster | 0.0040 | 0.0071 | 0.0050 |
| Content | 0.0107 | 0.0259 | 0.0184 |
| P(like) | 0.0539 | 0.1245 | 0.0890 |
| Hybrid | 0.0072 | 0.0146 | 0.0096 |

: Table 5.3. Ranking results at K = 10

![Figure 5.5. NDCG@10 of the five ranking modes](figures/ndcg-by-mode.png){width=80%}

The hybrid beats popularity (0.0096 against 0.0030), so the criterion from Chapter 1 is met. The criterion was too weak, though. The hybrid scores below two of its own components: content (0.0184) and P(like) (0.0890), which is about 9 times higher. The hybrid gives popularity a weight of 0.50, and on the signal dataset popularity carries almost no signal: the generator builds ratings from each user's genre taste, not from title popularity. With real users, popularity is usually a strong baseline, so this result does not mean that popularity should be dropped.

The absolute values are low because each user has only a few liked titles in the holdout, among about 8,800 candidates. The cluster component here uses the signal K-means model from Table 5.2, which fails the ARI gate. The evaluation keeps it so that all five modes can be compared.

## Process review

The project produced two lessons. First, the timestamps and the class balance decided what the tree could learn. Spreading the timestamps raised the usable training rows sevenfold, and class weighting stopped the tree from ignoring the minority classes. Second, the ceiling should be measured before a target is set. During the project the team aimed for a macro-F1 of 0.7, beyond the criterion in Table 1.1. The ceiling of 0.709 showed that no model could reach 0.7 at this noise level, so the team kept the baseline criterion and reports the score as a share of the ceiling.

## Limitations

- Synthetic data. The results show only that the pipeline recovers a known signal. They say nothing about real user behavior.
- Circularity. The generator uses genres to create ratings, and the tree also uses genre features. Part of the score comes from this design.
- One seed. The signal results use only seed 42 and a noise level of 0.2.
- The two watch-based features are always 0, because the snapshot has no watch events. The other two activity features come from ratings.

# Conclusion

CineMind combines four data mining techniques in a recommender that runs end to end: data in PostgreSQL, offline training with scikit-learn, and serving through a FastAPI API.

The main results are:

- The decision tree predicts preference with a macro-F1 of 0.611. This is 86% of the theoretical ceiling and above every baseline.
- The largest gains came from class weighting (+0.082) and the three rating-history features (+0.105).
- The hybrid beats popularity, but it scores below content and below the tree's like probability on their own. The hand-set weights give the weakest component, popularity, half of the score.

K-means does not meet the stability criterion, and every result rests on synthetic data. The team proposes three next steps:

1. Choose the hybrid weights on the validation set instead of setting them by hand.
2. Collect ratings from real users and re-validate every result.
3. Try per-user relative labels, based on z-scores of each user's own ratings.

# Appendix: reproducing the results {-}

Every number and figure in this report comes from the repository at the commit that contains this report. Every random step uses a fixed seed (42 for the generator, the tree, and the bootstrap; 0, 1, 2, 3, and 42 for K-means), so a rerun gives the same digits.

1. Clone the repository and check out the report branch.

	```
	git clone https://github.com/kiet1i38/cinemind.git
	cd cinemind
	git checkout tree-signal-features
	```

2. Create the Python environment with the pinned versions (Python 3.14).

	```
	python3 -m venv mining/.venv
	mining/.venv/bin/pip install -r mining/requirements.txt
	```

3. Run every experiment. This takes about 40 minutes.

	```
	./reproduce.sh
	```

4. Compare the new results with the committed ones. An empty diff means the results match this report.

	```
	git diff --stat -- mining/results mining/data/helio-1000-signal docs/report/figures
	```

Table A.1 maps each result to the file that `reproduce.sh` writes.

| Result | File | Key |
| --- | --- | --- |
| Table 5.1 and Figure 5.1 | `mining/results/helio-1000-signal/metrics.json` | `tree`, `majority`, `stratified_random`, `tree_shuffled_labels` |
| Ceiling and Figure 5.3 | `mining/results/helio-1000-signal/metrics.json` | `oracle_ceiling_macro_f1`, `ablation` |
| Table 5.2, signal column | `mining/results/helio-1000-signal/metrics.json` | `ranking.cluster_metrics` |
| Table 5.3 and Figure 5.5 | `mining/results/helio-1000-signal/metrics.json` | `ranking.metrics` |
| Section 5.3 and Table 5.2, original column | `mining/results/helio-1000/metrics.csv` | rows `tree` and `cluster` |
| Figures 5.2 and 5.4 | `docs/report/figures/` | drawn by `docs/report/make_figures.py` |

: Table A.1. Where each result comes from

To rebuild this Word file, install pandoc 3.x and run `docs/report/build_report.sh`.

# References {-}

Amatriain, X., Pujol, J. M., & Oliver, N. (2009). I like it... I like it not: Evaluating user ratings noise in recommender systems. *UMAP 2009*, LNCS 5535, 247–258.

Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS Inc.

Hu, N., Pavlou, P. A., & Zhang, J. (2009). Overcoming the J-shaped distribution of product reviews. *Communications of the ACM*, 52(10), 144–147.

Wirth, R., & Hipp, J. (2000). CRISP-DM: Towards a standard process model for data mining. *Proceedings of the 4th International Conference on the Practical Applications of Knowledge Discovery and Data Mining*, 29–39.
