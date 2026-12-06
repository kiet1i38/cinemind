"""Pure recommendation ranking helpers shared by routes and tests."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from cinemind.recommendations.baseline_features import LIKED_MIN_RATING


COMPONENT_WEIGHTS = {
    "popularity": 0.50,
    "content": 0.15,
    "cluster": 0.25,
    "p_like": 0.10,
}
_ASSIGNED_CLUSTER_UNSET = object()
_EVIDENCE_STATUSES = {"demo_only", "baseline_not_holdout"}


def _finite(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _clamped_component(values: dict[str, float]) -> dict[str, float]:
    """Keep each component on its absolute [0, 1] scale; clamp, never rescale.

    Every source is already absolute (popularity is log1p-normalized at build
    time, content is a cosine blend, p_like is a probability, cluster item
    scores follow the same build-time normalization), and the reason
    thresholds in rank_recommendations are stated on that scale. A
    pool-relative min-max would score an all-equal pool as 1.0 and detach the
    reason text from its stated meaning.
    """

    clamped: dict[str, float] = {}
    for key, value in values.items():
        number = _finite(value)
        if number is not None:
            clamped[key] = max(0.0, min(1.0, number))
    return clamped


def content_similarity_scores(
    ratings: list[dict[str, Any]],
    content_vectors: dict[str, dict[str, float]],
    *,
    now: datetime | None = None,
) -> dict[str, float]:
    """Score catalog vectors against a recency-weighted profile of liked titles."""

    if not content_vectors:
        return {}
    current_time = now or datetime.now(timezone.utc)
    profile: dict[str, float] = defaultdict(float)
    for event in ratings:
        rating = _finite(event.get("rating"))
        show_id = str(event.get("show_id") or "")
        if rating is None or rating < LIKED_MIN_RATING:
            continue
        vector = content_vectors.get(show_id)
        if not isinstance(vector, Mapping):
            continue
        event_time = _parse_event_time(event.get("event_at") or event.get("rated_at"))
        age_days = max(0.0, (current_time - event_time).total_seconds() / 86400) if event_time else 0.0
        weight = math.exp(-age_days / 30.0) * ((rating - 5.0) / 5.0)
        for token, value in vector.items():
            number = _finite(value)
            if number is not None and number > 0:
                profile[str(token)] += number * weight

    profile_norm = math.sqrt(math.fsum(value * value for value in profile.values()))
    if profile_norm <= 0.0:
        return {}
    normalized_profile = {token: value / profile_norm for token, value in profile.items()}
    scores: dict[str, float] = {}
    for show_id, vector in content_vectors.items():
        if not isinstance(vector, Mapping):
            continue
        safe_vector = {
            str(token): number
            for token, value in vector.items()
            if (number := _finite(value)) is not None and number > 0
        }
        norm = math.sqrt(math.fsum(value * value for value in safe_vector.values()))
        if norm <= 0.0:
            continue
        dot = math.fsum(
            value * normalized_profile.get(token, 0.0)
            for token, value in safe_vector.items()
        )
        scores[str(show_id)] = max(0.0, min(1.0, dot / norm))
    return scores


def _parse_event_time(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _user_genre_profile(
    ratings: list[dict[str, Any]],
    catalog_by_id: dict[str, dict[str, Any]],
    *,
    now: datetime,
) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    weights: dict[str, float] = defaultdict(float)
    for event in ratings:
        rating = _finite(event.get("rating"))
        show_id = str(event.get("show_id") or "")
        title = catalog_by_id.get(show_id)
        # Legacy clients persisted the UI's "No rating" choice as 0; the
        # prepare stage already drops those rows, so serving must not read
        # them as the strongest possible dislike either.
        if rating is None or rating <= 0.0 or title is None:
            continue
        event_time = _parse_event_time(event.get("event_at") or event.get("rated_at"))
        age_days = max(0.0, (now - event_time).total_seconds() / 86400) if event_time else 0.0
        recency = math.exp(-age_days / 30.0)
        value = (rating - 5.0) / 5.0
        for genre in title.get("genres", ()) or ():
            normalized_genre = str(genre).strip()
            if not normalized_genre:
                continue
            totals[normalized_genre] += value * recency
            weights[normalized_genre] += recency
    return {
        genre: max(-1.0, min(1.0, total / weights[genre]))
        for genre, total in totals.items()
        if weights[genre] > 0
    }


def _cluster_for_profile(profile: dict[str, float], model: dict[str, Any] | None) -> int | None:
    if not profile or not isinstance(model, dict) or model.get("status") != "ready":
        return None
    features = model.get("features")
    centroids = model.get("centroids")
    if not isinstance(features, list) or not isinstance(centroids, list) or not centroids:
        return None
    vector = [profile.get(str(feature), 0.0) for feature in features]
    scored: list[tuple[float, int]] = []
    for index, centroid in enumerate(centroids):
        if not isinstance(centroid, list) or len(centroid) != len(vector):
            continue
        distance = sum((left - float(right)) ** 2 for left, right in zip(vector, centroid))
        scored.append((distance, index))
    return min(scored)[1] if scored else None


def _tree_probability(features: list[float | None], model: dict[str, Any] | None) -> float | None:
    if not isinstance(model, dict) or model.get("status") != "ready":
        return None
    feature_names = model.get("features")
    medians = model.get("medians")
    nodes = model.get("nodes")
    classes = model.get("classes")
    if not all(isinstance(value, list) for value in (feature_names, medians, nodes, classes)):
        return None
    indicator_count = model.get("missing_indicator_count", 0)
    if not isinstance(indicator_count, int) or isinstance(indicator_count, bool) or indicator_count < 0:
        indicator_count = 0
    if len(features) + indicator_count != len(feature_names) or len(medians) != len(feature_names) or not nodes:
        return None
    safe_values = [
        float(value) if _finite(value) is not None else float(medians[index])
        for index, value in enumerate(features)
    ]
    # Week 5's matrix() appends one missing indicator per raw feature, read
    # from the pre-imputation value with the exact imputation predicate.
    safe_values.extend(1.0 if _finite(value) is None else 0.0 for value in features)
    node_index = 0
    for _ in range(len(nodes) + 1):
        node = nodes[node_index]
        feature_index = int(node.get("feature", -1))
        if feature_index < 0:
            break
        branch = "left" if safe_values[feature_index] <= float(node["threshold"]) else "right"
        node_index = int(node[branch])
        if node_index < 0 or node_index >= len(nodes):
            return None
    else:
        return None
    counts = nodes[node_index].get("values")
    if not isinstance(counts, list) or len(counts) != len(classes):
        return None
    total = sum(float(value) for value in counts)
    if total <= 0:
        return None
    liked = sum(float(count) for label, count in zip(classes, counts) if label == "liked")
    return liked / total


def rank_recommendations(
    *,
    catalog: list[dict[str, Any]],
    ratings: list[dict[str, Any]],
    seen_show_ids: set[str],
    artifact: dict[str, Any] | None,
    algorithm: str,
    limit: int,
    content_similarity: dict[str, float] | None = None,
    tree_features_by_show: dict[str, list[float | None]] | None = None,
    now: datetime | None = None,
    assigned_cluster: Any = _ASSIGNED_CLUSTER_UNSET,
) -> dict[str, Any]:
    """Rank unseen catalog records without consulting any client-supplied identity."""

    now = now or datetime.now(timezone.utc)
    catalog_by_id = {str(item.get("show_id") or item.get("id")): item for item in catalog}
    available = [
        item for item in catalog
        if str(item.get("show_id") or item.get("id")) not in seen_show_ids
    ]
    if not available:
        return {
            "items": [],
            "mode": "empty_history",
            "evidence_status": "demo_only",
            "model_version": (artifact or {}).get("model_version"),
            "active_weights": {},
        }

    popularity_source = (artifact or {}).get("popularity", {})
    popularity_raw: dict[str, float] = {}
    if isinstance(popularity_source, Mapping):
        for item in available:
            show_id = str(item.get("show_id") or item.get("id"))
            value = _finite(popularity_source.get(show_id))
            if value is not None:
                popularity_raw[show_id] = value
    popularity = _clamped_component(popularity_raw) if popularity_raw else {}

    profile = _user_genre_profile(ratings, catalog_by_id, now=now)
    liked = [event for event in ratings if (_finite(event.get("rating")) or 0.0) >= LIKED_MIN_RATING]
    content_raw: dict[str, float] = {}
    similarity = content_similarity or {}
    for item in available:
        show_id = str(item.get("show_id") or item.get("id"))
        candidate_genres = {str(value) for value in item.get("genres", ()) or ()}
        genre_score = sum(max(0.0, profile.get(genre, 0.0)) for genre in candidate_genres)
        if candidate_genres:
            genre_score /= len(candidate_genres)
        content_raw[show_id] = 0.8 * max(0.0, float(similarity.get(show_id, 0.0))) + 0.2 * genre_score
    content = _clamped_component(content_raw) if liked else {}

    model = (artifact or {}).get("cluster_model")
    cluster_id = _cluster_for_profile(profile, model) if assigned_cluster is _ASSIGNED_CLUSTER_UNSET else assigned_cluster
    cluster: dict[str, float] = {}
    if cluster_id is not None:
        item_scores = (model or {}).get("item_scores", {})
        per_cluster = item_scores.get(str(cluster_id), {}) if isinstance(item_scores, Mapping) else {}
        if isinstance(per_cluster, Mapping):
            # Only shows the cluster model actually scored; an absent entry
            # must stay absent so per-item renormalization can tell it apart
            # from a genuine score of zero.
            cluster = _clamped_component({
                show_id: per_cluster[show_id]
                for item in available
                if (show_id := str(item.get("show_id") or item.get("id"))) in per_cluster
            })

    tree_model = (artifact or {}).get("tree_model")
    tree_features_by_show = tree_features_by_show or {}
    p_like_raw = {
        show_id: probability
        for show_id, values in tree_features_by_show.items()
        if (probability := _tree_probability(values, tree_model)) is not None
    }
    p_like = _clamped_component(p_like_raw) if liked else {}

    component_maps = {
        "popularity": popularity,
        "content": content,
        "cluster": cluster,
        "p_like": p_like,
    }
    configured = {
        "popularity": {"popularity": 1.0},
        "content": {"content": 1.0},
        "cluster": {"cluster": 1.0},
        "p_like": {"p_like": 1.0},
        "hybrid": COMPONENT_WEIGHTS,
    }.get(algorithm, COMPONENT_WEIGHTS)
    active = {
        name: weight
        for name, weight in configured.items()
        if component_maps[name]
    }
    total_weight = sum(active.values())
    active_weights = {name: weight / total_weight for name, weight in active.items()} if total_weight else {}

    ranked = []
    for item in available:
        show_id = str(item.get("show_id") or item.get("id"))
        scores = {
            name: component_maps[name].get(show_id)
            for name in COMPONENT_WEIGHTS
        }
        values = {name: scores[name] for name in active if scores[name] is not None}
        chosen_weight = sum(active[name] for name in values)
        # A component this item lacks must not read as a score of zero:
        # re-normalize the configured weights over the signals it has.
        score = (
            sum(active[name] * values[name] for name in values) / chosen_weight
            if chosen_weight > 0.0
            else 0.0
        )
        reasons = []
        if scores["content"] is not None and scores["content"] >= 0.65:
            reasons.append("Similar to titles you rated highly")
        if scores["cluster"] is not None and scores["cluster"] >= 0.65:
            reasons.append("Popular in a similar preference group")
        if scores["popularity"] is not None and scores["popularity"] >= 0.75:
            reasons.append("Popular across the demo cohort")
        if scores["p_like"] is not None:
            reasons.append("Estimated likely match from the validated demo model")
        if 0.0 < chosen_weight < total_weight:
            reasons.append("Limited signals for this title")
        if not reasons:
            reasons.append("A catalog pick based on the available demo signals")
        ranked.append({
            "title": item,
            "score": round(max(0.0, min(1.0, score)), 6),
            "component_scores": {
                name: round(value, 6) if value is not None else None
                for name, value in scores.items()
            },
            "reasons": reasons,
        })
    ranked.sort(key=lambda row: (
        -row["score"],
        -(_finite(row["title"].get("release_year")) or 0.0),
        str(row["title"].get("title") or "").casefold(),
        str(row["title"].get("show_id") or row["title"].get("id") or ""),
    ))

    # Only rows carrying a real rating are preference evidence; legacy
    # "No rating" rows must not flip a cold account into "personalized".
    rated_count = sum(1 for event in ratings if (_finite(event.get("rating")) or 0.0) > 0.0)
    mode = "cold_start" if rated_count == 0 else "personalized"
    if not (artifact or {}).get("seed_status") == "ready":
        mode = "degraded_catalog_fallback" if rated_count == 0 else "degraded_personalized"
    evidence_status = (artifact or {}).get("evidence_status")
    return {
        "items": ranked[:limit],
        "mode": mode,
        "evidence_status": evidence_status if evidence_status in _EVIDENCE_STATUSES else "demo_only",
        "model_version": (artifact or {}).get("model_version"),
        "active_weights": active_weights,
    }
