"""Candidate-level computational prioritization from docking and geometry tables."""

from __future__ import annotations

from typing import Mapping

import pandas as pd

from .normalization import minmax_normalize
from .scoring import combine_weighted_scores, derive_geometry_score


def _standardize_statuses(
    table: pd.DataFrame,
    *,
    prefix: str,
    status_column: str,
    required_metric: str,
) -> pd.DataFrame:
    """Select, rename and validate one candidate metric/status table."""
    required = {"candidate_id", required_metric, status_column}
    missing = required.difference(table.columns)
    if missing:
        raise ValueError(f"{prefix} table is missing columns: {sorted(missing)}")
    if table["candidate_id"].duplicated().any():
        raise ValueError(f"{prefix} table candidate_id values must be unique")
    renamed = table.copy().rename(columns={status_column: f"{prefix}_status"})
    return renamed


def _success_mask(statuses: pd.Series, allowed: object) -> pd.Series:
    """Return status eligibility using an explicit configuration list."""
    if not isinstance(allowed, (list, tuple, set)) or not allowed:
        raise ValueError("success status configuration must be a non-empty list")
    return statuses.isin(list(allowed))


def rank_candidates(
    docking_results: pd.DataFrame,
    geometry_results: pd.DataFrame,
    config: Mapping[str, object],
) -> pd.DataFrame:
    """Create an auditable computational candidate-prioritization table.

    Parameters
    ----------
    docking_results : pandas.DataFrame
        Must contain ``candidate_id``, an empirical affinity column, and a
        docking-status column. The affinity direction is fixed as lower is
        better because it is an AutoDock Vina-style empirical score.
    geometry_results : pandas.DataFrame
        Must contain ``candidate_id``, a geometry-status column, and the column
        required by the configured geometry-scoring mode.
    config : mapping
        Requires ``weights`` and ``geometry`` mappings. Optional field names and
        allowed successful statuses may be supplied. See ``config.yaml``.

    Returns
    -------
    pandas.DataFrame
        One row per candidate from either input, with raw statuses, normalized
        affinity/geometry, combined score, rank, and ``selection_status``.
        Failed or incomplete candidates remain visible and receive no rank.

    Raises
    ------
    TypeError
        If inputs are not DataFrames.
    ValueError
        If required columns/configuration are invalid or IDs repeat within an
        input table.

    Scientific boundary
    -------------------
    This ranking creates a computational prioritization list. It is not a
    prediction of catalytic activity, experimental outcome, or binding free
    energy.
    """
    if not isinstance(docking_results, pd.DataFrame) or not isinstance(geometry_results, pd.DataFrame):
        raise TypeError("docking_results and geometry_results must be pandas DataFrames")
    docking_config = config.get("docking", {})
    geometry_config = config.get("geometry", {})
    if not isinstance(docking_config, Mapping) or not isinstance(geometry_config, Mapping):
        raise ValueError("config.docking and config.geometry must be mappings")
    affinity_column = str(docking_config.get("affinity_column", "affinity"))
    docking_status_column = str(docking_config.get("status_column", "docking_status"))
    geometry_status_column = str(geometry_config.get("status_column", "geometry_status"))
    docking = _standardize_statuses(docking_results, prefix="docking", status_column=docking_status_column, required_metric=affinity_column)
    geometry_metric = str(geometry_config.get("distance_column", "distance")) if geometry_config.get("mode") in {"target_window", "threshold"} else str(geometry_config.get("score_column", "geometry_score"))
    geometry = _standardize_statuses(geometry_results, prefix="geometry", status_column=geometry_status_column, required_metric=geometry_metric)
    merged = docking.merge(geometry, on="candidate_id", how="outer", suffixes=("", "_geometry"))
    docking_success = _success_mask(merged["docking_status"], docking_config.get("success_statuses", ["success", "parsed", "completed"]))
    geometry_success = _success_mask(merged["geometry_status"], geometry_config.get("success_statuses", ["success", "evaluated"]))
    raw_geometry_score = derive_geometry_score(merged, geometry_config)
    valid_metrics = merged[affinity_column].notna() & raw_geometry_score.notna()
    eligible = docking_success & geometry_success & valid_metrics
    # Failed/incomplete records remain visible but do not alter normalization of
    # candidates that are actually eligible for the configured comparison.
    merged["normalized_affinity"] = pd.Series(pd.NA, index=merged.index, dtype="Float64")
    merged["normalized_geometry"] = pd.Series(pd.NA, index=merged.index, dtype="Float64")
    if eligible.any():
        merged.loc[eligible, "normalized_affinity"] = minmax_normalize(merged.loc[eligible, affinity_column], lower_is_better=True)
        merged.loc[eligible, "normalized_geometry"] = raw_geometry_score.loc[eligible]
    merged["combined_score"] = combine_weighted_scores(merged["normalized_affinity"], merged["normalized_geometry"], config.get("weights", {}))
    merged.loc[~eligible, "combined_score"] = pd.NA
    merged["rank"] = pd.NA
    if eligible.any():
        merged.loc[eligible, "rank"] = merged.loc[eligible, "combined_score"].rank(ascending=False, method="dense").astype("Int64")
    def selection_status(row: pd.Series) -> str:
        failures: list[str] = []
        if not bool(row["_docking_success"]):
            failures.append("docking_failed")
        if not bool(row["_geometry_success"]):
            failures.append("geometry_failed")
        if not bool(row["_valid_metrics"]):
            failures.append("incomplete_metrics")
        return "prioritized" if not failures else ";".join(failures)
    merged["_docking_success"], merged["_geometry_success"], merged["_valid_metrics"] = docking_success, geometry_success, valid_metrics
    merged["selection_status"] = merged.apply(selection_status, axis=1)
    output_columns = [
        "candidate_id", affinity_column, "docking_status", geometry_metric, "geometry_status",
        "normalized_affinity", "normalized_geometry", "combined_score", "rank", "selection_status",
    ]
    return merged[output_columns].sort_values(["rank", "candidate_id"], na_position="last", ignore_index=True)
