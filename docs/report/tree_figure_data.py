"""Confusion matrix, feature importance and top rules of the final signal tree (same split and model as metrics.json).

Run from mining/ (about 10 minutes):
	PYTHONPATH=../backend/src:. .venv/bin/python ../docs/report/tree_figure_data.py /tmp/tree.json
Then pass /tmp/tree.json to make_figures.py.
"""
import json, sys
import numpy
from sklearn.metrics import confusion_matrix
from sklearn.tree import export_text
import evaluate_helio_1000_signal as E
from decision_tree import chronological_split, fit_preference_model, matrix
from preference_features import LABELS, prepare_events
from week6_baseline_export import TREE_FEATURES, _aware, _backend, _catalog, _content_vectors, _csv_rows, _read_json, _source, _training_rows

catalog = _read_json(E.CATALOG); _, genres, universe = _catalog(catalog)
ratings, w, s, _ = prepare_events(_csv_rows(E.ROOT / "mining/data/helio-1000-signal/ratings.csv"),
                                  _csv_rows(E.ORIGINAL / "watches_for_mining.csv"), _csv_rows(E.ORIGINAL / "searches.csv"))
cutoff = _aware(_csv_rows(E.ORIGINAL / "week6_export_context.csv")[0]["export_cutoff"])
features = _training_rows(_source(ratings, w, s, genres, universe), _content_vectors(catalog), _backend(), cutoff)
train, validation, test = chronological_split(features)
bundle, _ = fit_preference_model(train, validation, feature_order=TREE_FEATURES)
names, encoded = matrix(test, TREE_FEATURES, bundle["medians"])
tree = bundle["tree"]
predicted = [str(v) for v in tree.predict(numpy.asarray(encoded, dtype=float))]
actual = [row["label"] for row in test]
out = {"labels": list(LABELS), "confusion": confusion_matrix(actual, predicted, labels=list(LABELS)).tolist(),
       "depth": int(tree.get_depth()), "leaves": int(tree.get_n_leaves()),
       "importances": dict(sorted(zip(names, map(float, tree.feature_importances_)), key=lambda kv: -kv[1])[:9]),
       "rules": export_text(tree, feature_names=list(names), max_depth=3, decimals=2)}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "rules"}))
