"""Configurable geometry scoring and weighted-score utilities."""

from __future__ import annotations

from typing import Mapping, Sequence

import pandas as pd

from .normalization import minmax_normalize


def score_target_window(
    distances: pd.Series,
    target_window: Sequence[float],
    *,
    tolerance: float = 0.0,
) -> pd.Series:
    """Score distances against a preferred interval without assuming smaller is better.

    Parameters
    ----------
    distances : pandas.Series
        Distance values in a consistent user-defined unit, typically angstrom.
    target_window : sequence of float
        Inclusive lower and upper bounds. Values inside receive score 1.0.
    tolerance : float, default=0.0
        Linear decay distance outside either window boundary. With zero tolerance,
        values outside the window receive 0.0.

    Returns
    -------
    pandas.Series
        Geometry scores in [0, 1], with missing input preserved as missing.

    Raises
    ------
    ValueError
        If the window/tolerance is malformed or distances are non-numeric.

    Scientific boundary
    -------------------
    A target window is a case-specific structural preference, not an assertion
    that it predicts transition states, catalytic efficiency, or activity.
    """
    if len(target_window) != 2:
        raise ValueError("target_window must contain lower and upper bounds")
    try:
        lower, upper, tolerance = float(target_window[0]), float(target_window[1]), float(tolerance)
    except (TypeError, ValueError) as exc:
        raise ValueError("target_window and tolerance must be numeric") from exc
    if lower > upper or tolerance < 0:
        raise ValueError("target_window must be ordered and tolerance must be non-negative")
    numeric = pd.to_numeric(distances, errors="coerce")
    if (distances.notna() & numeric.isna()).any():
        raise ValueError("all non-missing distances must be numeric")
    scores = pd.Series(pd.NA, index=distances.index, dtype="Float64")
    for index, distance in numeric.items():
        if pd.isna(distance):
            continue
        if lower <= distance <= upper:
            scores.loc[index] = 1.0
        elif tolerance == 0:
            scores.loc[index] = 0.0
        else:
            deviation = lower - distance if distance < lower else distance - upper
            scores.loc[index] = max(0.0, 1.0 - deviation / tolerance)
    return scores


def score_threshold(distances: pd.Series, threshold: float, *, operator: str) -> pd.Series:
    """Apply an explicit directional threshold to a distance metric.

    Parameters
    ----------
    distances : pandas.Series
        Numeric distance values.
    threshold : float
        Case-specific threshold.
    operator : {"less_equal", "greater_equal"}
        Explicit pass direction. No global assumption about whether shorter or
        longer distances are preferred is made.

    Returns
    -------
    pandas.Series
        Binary geometry scores (1.0 pass, 0.0 fail), retaining missing values.

    Raises
    ------
    ValueError
        If the operator/threshold is invalid or values are non-numeric.
    """
    if operator not in {"less_equal", "greater_equal"}:
        raise ValueError("operator must be less_equal or greater_equal")
    try:
        threshold = float(threshold)
    except (TypeError, ValueError) as exc:
        raise ValueError("threshold must be numeric") from exc
    numeric = pd.to_numeric(distances, errors="coerce")
    if (distances.notna() & numeric.isna()).any():
        raise ValueError("all non-missing distances must be numeric")
    passed = numeric <= threshold if operator == "less_equal" else numeric >= threshold
    return passed.where(numeric.notna(), pd.NA).astype("Float64")


def derive_geometry_score(geometry: pd.DataFrame, config: Mapping[str, object]) -> pd.Series:
    """Derive a normalized geometry preference score from a configured policy.

    Parameters
    ----------
    geometry : pandas.DataFrame
        Geometry table with a case-configured distance and/or geometry-score
        column.
    config : mapping
        Requires ``mode``. Supported modes are ``target_window``, ``threshold``,
        and ``provided_score``. Required field names and parameters are validated
        per mode.

    Returns
    -------
    pandas.Series
        Geometry preference score where 1.0 is preferred, before candidate
        eligibility handling.

    Raises
    ------
    ValueError
        If configuration is incomplete or refers to a missing column.
    """
    mode = config.get("mode")
    if mode == "target_window":
        column = str(config.get("distance_column", "distance_angstrom"))
        if column not in geometry.columns:
            raise ValueError(f"geometry table is missing distance column: {column}")
        return score_target_window(geometry[column], config.get("target_window", []), tolerance=float(config.get("tolerance", 0.0)))
    if mode == "threshold":
        column = str(config.get("distance_column", "distance_angstrom"))
        if column not in geometry.columns:
            raise ValueError(f"geometry table is missing distance column: {column}")
        if "threshold" not in config:
            raise ValueError("threshold geometry mode requires threshold")
        return score_threshold(geometry[column], float(config["threshold"]), operator=str(config.get("operator", "")))
    if mode == "provided_score":
        column = str(config.get("score_column", "geometry_score"))
        if column not in geometry.columns:
            raise ValueError(f"geometry table is missing score column: {column}")
        return minmax_normalize(geometry[column], lower_is_better=False)
    raise ValueError("geometry scoring mode must be target_window, threshold, or provided_score")


def combine_weighted_scores(
    normalized_affinity: pd.Series,
    normalized_geometry: pd.Series,
    weights: Mapping[str, object],
) -> pd.Series:
    """Combine normalized affinity and geometry scores using configured weights.

    Parameters
    ----------
    normalized_affinity, normalized_geometry : pandas.Series
        Comparable [0, 1] preference scores, with missing values preserved.
    weights : mapping
        Requires positive numeric ``affinity`` and ``geometry`` weights. Weights
        are normalized by their sum, so they need not sum to one.

    Returns
    -------
    pandas.Series
        Weighted combined score, missing where either required metric is missing.

    Raises
    ------
    ValueError
        If weights are absent, invalid, or non-positive.
    """
    try:
        affinity_weight, geometry_weight = float(weights["affinity"]), float(weights["geometry"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("weights require numeric affinity and geometry entries") from exc
    if affinity_weight <= 0 or geometry_weight <= 0:
        raise ValueError("affinity and geometry weights must be positive")
    total = affinity_weight + geometry_weight
    return ((normalized_affinity * affinity_weight + normalized_geometry * geometry_weight) / total).astype("Float64")
