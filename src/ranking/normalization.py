"""Metric normalization utilities for computational candidate prioritization."""

from __future__ import annotations

import pandas as pd


def minmax_normalize(values: pd.Series, *, lower_is_better: bool) -> pd.Series:
    """Normalize numeric values to [0, 1] while making the preferred direction high.

    Parameters
    ----------
    values : pandas.Series
        Numeric metric values. Missing values remain missing in the output.
    lower_is_better : bool
        If true, the lowest input value receives 1.0. If false, the highest
        input value receives 1.0.

    Returns
    -------
    pandas.Series
        Normalized values where 1.0 is preferred under the requested direction.
        If all available values are equal, each receives 1.0 because the metric
        does not distinguish candidates.

    Raises
    ------
    TypeError
        If ``values`` is not a pandas Series.
    ValueError
        If a non-missing input value cannot be converted to a number.

    Scientific boundary
    -------------------
    Normalization only rescales computational screening metrics. It does not
    convert docking scores or geometry proxies into activity predictions.
    """
    if not isinstance(values, pd.Series):
        raise TypeError("values must be a pandas Series")
    numeric = pd.to_numeric(values, errors="coerce")
    invalid = values.notna() & numeric.isna()
    if invalid.any():
        raise ValueError("all non-missing metric values must be numeric")
    available = numeric.dropna()
    if available.empty:
        return numeric.astype("Float64")
    minimum, maximum = available.min(), available.max()
    if minimum == maximum:
        normalized = numeric.where(numeric.isna(), 1.0)
    else:
        normalized = (numeric - minimum) / (maximum - minimum)
        if lower_is_better:
            normalized = 1.0 - normalized
    return normalized.astype("Float64")
