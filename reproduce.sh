#!/bin/sh
# Re-run every result in docs/report/cinemind-data-mining-report.md, then show what changed.
# Setup once:  python3 -m venv mining/.venv && mining/.venv/bin/pip install -r mining/requirements.txt
# Runtime: about 40 minutes. Every random step uses a fixed seed, so an unchanged
# `git diff --stat mining/results docs/report/figures` means the results match the report.
set -eu
cd "$(dirname "$0")"
PY=${PY:-mining/.venv/bin/python}
export PYTHONPATH=backend/src

echo "1/4 Original snapshot: tree, K-means and ranking (Sections 5.3 and 5.4)"
"$PY" mining/week6_baseline_export.py --seed-dir mining/data/helio-1000 --output-dir tmp/helio-1000/baseline
"$PY" mining/evaluate_helio_1000.py --seed-dir mining/data/helio-1000 \
	--baseline tmp/helio-1000/baseline/baseline_metrics.json \
	--metrics mining/results/helio-1000/metrics.csv \
	--serving-artifact tmp/helio-1000/recommendation_artifact.json

echo "2/4 Signal dataset: tree, baselines, ceiling, ablation, K-means and ranking (Sections 5.1, 5.2, 5.4, 5.5)"
"$PY" mining/evaluate_helio_1000_signal.py

echo "3/4 Figures"
(cd mining && PYTHONPATH=../backend/src:. ../"$PY" ../docs/report/tree_figure_data.py ../tmp/tree.json)
"$PY" docs/report/make_figures.py tmp/tree.json

echo "4/4 Changes against the committed results (empty means identical)"
git diff --stat -- mining/results mining/data/helio-1000-signal docs/report/figures
echo "Word file: run docs/report/build_report.sh (needs pandoc 3.x)."
