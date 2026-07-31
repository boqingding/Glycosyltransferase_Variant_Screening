"""Tests for synthetic, configuration-driven candidate prioritization."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from src.ranking.normalization import minmax_normalize
from src.ranking.rank_candidates import rank_candidates
from src.ranking.scoring import score_target_window, score_threshold


DEMO = Path(__file__).parents[1] / "data" / "demo"
CONFIG = yaml.safe_load((Path(__file__).parents[1] / "config.yaml").read_text(encoding="utf-8"))


def test_affinity_normalization_prefers_lower_empirical_score() -> None:
    """Lower Vina-style affinity values should normalize to higher preference."""
    normalized = minmax_normalize(pd.Series([-8.0, -6.0]), lower_is_better=True)
    assert normalized.tolist() == [1.0, 0.0]


def test_geometry_scoring_supports_window_and_explicit_threshold() -> None:
    """Geometry preference must be defined by a window or explicit direction."""
    window = score_target_window(pd.Series([3.5, 6.5]), [3.0, 4.0], tolerance=2.0)
    assert window.tolist() == [1.0, 0.0]
    threshold = score_threshold(pd.Series([3.0, 5.0]), 4.0, operator="greater_equal")
    assert threshold.tolist() == [0.0, 1.0]


def test_weighted_ranking_uses_configured_weights() -> None:
    """Synthetic candidates should rank by configured affinity/geometry weighting."""
    docking = pd.read_csv(DEMO / "example_ranking_docking.csv")
    geometry = pd.read_csv(DEMO / "example_ranking_geometry.csv")
    ranked = rank_candidates(docking, geometry, CONFIG)
    prioritized = ranked[ranked["selection_status"] == "prioritized"]
    assert prioritized["candidate_id"].tolist() == ["candidate_001", "candidate_002"]
    assert prioritized["rank"].tolist() == [1, 2]
    assert prioritized.loc[0, "combined_score"] == pytest.approx(1.0)


def test_failed_candidates_are_preserved_not_dropped() -> None:
    """Failed docking/geometry records should remain visible and unranked."""
    ranked = rank_candidates(
        pd.read_csv(DEMO / "example_ranking_docking.csv"),
        pd.read_csv(DEMO / "example_ranking_geometry.csv"),
        CONFIG,
    ).set_index("candidate_id")
    assert "docking_failed" in ranked.loc["candidate_003", "selection_status"]
    assert "geometry_failed" in ranked.loc["candidate_004", "selection_status"]
    assert pd.isna(ranked.loc["candidate_003", "rank"])
