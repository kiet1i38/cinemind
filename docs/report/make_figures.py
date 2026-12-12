"""Draw the report figures from the committed data and metrics.

Run from the repo root:
	<venv with matplotlib>/bin/python docs/report/make_figures.py [figure_probe.json]
The optional JSON (confusion matrix, feature importances) comes from tree_figure_data.py.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/report/figures"
LABEL_COLORS = {"disliked": "#c4553a", "neutral": "#9a9a9a", "liked": "#2f6db5"}
ACCENT, MUTED = "#2f6db5", "#b8c4d6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def label_of(value):
	return "disliked" if value <= 4.5 else "neutral" if value < 8 else "liked"


def rating_histograms():
	fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=False)
	for ax, name, title in zip(axes, ("helio-1000", "helio-1000-signal"), ("Original snapshot", "Signal dataset")):
		counts = Counter(float(r["rating_value"]) for r in csv.DictReader(open(ROOT / f"mining/data/{name}/ratings.csv")))
		levels = [x / 2 for x in range(1, 21)]
		ax.bar(levels, [counts.get(v, 0) for v in levels], width=0.4, color=[LABEL_COLORS[label_of(v)] for v in levels])
		ax.set_title(title)
		ax.set_xlabel("Rating")
		ax.set_xticks(range(1, 11))
	axes[0].set_ylabel("Ratings")
	handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in LABEL_COLORS.values()]
	fig.legend(handles, LABEL_COLORS, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.04))
	fig.tight_layout()
	fig.savefig(OUT / "rating-histogram.png", bbox_inches="tight")


def classification(metrics):
	names = [("majority", "Majority"), ("tree_shuffled_labels", "Shuffled-label tree"),
	         ("stratified_random", "Stratified random"), ("tree", "Decision Tree")]
	values = [metrics[k]["macro_f1"] for k, _ in names]
	errors = [[v - metrics[k]["ci95"][0] for (k, _), v in zip(names, values)],
	          [metrics[k]["ci95"][1] - v for (k, _), v in zip(names, values)]]
	fig, ax = plt.subplots(figsize=(6, 2.8))
	ax.barh([n for _, n in names], values, xerr=errors, color=[MUTED] * 3 + [ACCENT], capsize=3)
	ax.axvline(0.709, color="#444", linestyle="--", linewidth=1)
	ax.text(0.709, 3.45, "ceiling 0.709", ha="center", fontsize=8)
	for i, v in enumerate(values):
		ax.text(v + errors[1][i] + 0.012, i, f"{v:.3f}", va="center", fontsize=8)
	ax.set_xlim(0, 0.8)
	ax.set_xlabel("Test macro-F1 (95% CI)")
	fig.tight_layout()
	fig.savefig(OUT / "macro-f1-baselines.png", bbox_inches="tight")


def ablation():
	steps = ["Original timestamps,\n6 features", "+ Spread\ntimestamps", "+ class_weight\nbalanced", "+ 3 rating-\nhistory features"]
	values = [0.410, 0.424, 0.506, 0.611]
	fig, ax = plt.subplots(figsize=(6.5, 2.8))
	ax.bar(steps, values, color=[MUTED] * 3 + [ACCENT])
	for i, v in enumerate(values):
		ax.text(i, v + 0.01, f"{v:.3f}", ha="center", fontsize=8)
	ax.set_ylim(0, 0.75)
	ax.set_ylabel("Macro-F1")
	fig.tight_layout()
	fig.savefig(OUT / "ablation.png", bbox_inches="tight")


def ranking(metrics):
	modes = [("popularity", "Popularity"), ("cluster", "Cluster"), ("content", "Content"),
	         ("hybrid", "Hybrid"), ("p_like", "P(like)")]
	values = [metrics["ranking"]["metrics"][f"{k}/ndcg@10"] for k, _ in modes]
	fig, ax = plt.subplots(figsize=(6, 2.6))
	ax.bar([n for _, n in modes], values, color=[MUTED, MUTED, MUTED, "#6d8fbf", ACCENT])
	for i, v in enumerate(values):
		ax.text(i, v + 0.002, f"{v:.4f}", ha="center", fontsize=8)
	ax.set_ylabel("NDCG@10")
	fig.tight_layout()
	fig.savefig(OUT / "ndcg-by-mode.png", bbox_inches="tight")


def tree_figures(probe):
	labels, cm = probe["labels"], probe["confusion"]
	fig, ax = plt.subplots(figsize=(3.8, 3.2))
	ax.imshow([[v / sum(row) for v in row] for row in cm], cmap="Blues", vmin=0, vmax=1)
	for i, row in enumerate(cm):
		for j, v in enumerate(row):
			share = v / sum(row)
			ax.text(j, i, f"{v}\n{share:.0%}", ha="center", va="center", fontsize=8, color="white" if share > 0.5 else "black")
	ax.set_xticks(range(3), labels)
	ax.set_yticks(range(3), labels)
	ax.set_xlabel("Predicted")
	ax.set_ylabel("Actual")
	fig.tight_layout()
	fig.savefig(OUT / "confusion-matrix.png", bbox_inches="tight")

	items = [(k, v) for k, v in probe["importances"].items() if v > 0][::-1]
	fig, ax = plt.subplots(figsize=(6, 2.8))
	ax.barh([k for k, _ in items], [v for _, v in items], color=ACCENT)
	ax.set_xlabel("Importance (entropy reduction)")
	fig.tight_layout()
	fig.savefig(OUT / "feature-importance.png", bbox_inches="tight")


if __name__ == "__main__":
	metrics = json.loads((ROOT / "mining/results/helio-1000-signal/metrics.json").read_text())
	rating_histograms()
	classification(metrics)
	ablation()
	ranking(metrics)
	if len(sys.argv) > 1:
		tree_figures(json.loads(Path(sys.argv[1]).read_text()))
	print(sorted(p.name for p in OUT.glob("*.png")))
