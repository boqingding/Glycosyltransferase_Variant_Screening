"""Smoke tests for the skeleton's pure-Python public interfaces."""

import pandas as pd
import pytest

from src.docking.parse_vina_results import summarize_vina_results
from src.mutation.generate_variant_library import generate_variant_library
from src.ranking.rank_candidates import rank_candidates


def test_generate_variant_library_creates_stable_demo_ids() -> None:
    """Variant metadata should be generated without sequence-design software."""
    table = generate_variant_library({"site_001": ["A", "V"]})
    assert table["candidate_id"].tolist() == ["candidate_001", "candidate_002"]
    assert table["replacement"].tolist() == ["A", "V"]


def test_vina_summary_uses_lowest_empirical_score() -> None:
    """A summary selects the lowest score without interpreting it as activity."""
    summary = summarize_vina_results([
        {"affinity_kcal_mol": -6.1, "rmsd_lower_bound": 0.0, "rmsd_upper_bound": 0.0},
        {"affinity_kcal_mol": -7.2, "rmsd_lower_bound": 1.0, "rmsd_upper_bound": 2.0},
    ])
    assert summary["best_affinity_kcal_mol"] == -7.2
    assert summary["pose_count"] == 2


def test_ranking_interface_validates_candidate_ids() -> None:
    """The ranking interface rejects duplicate candidate IDs within an input table."""
    docking = pd.DataFrame({"candidate_id": ["candidate_001"], "affinity": [-7.0], "docking_status": ["success"]})
    geometry = pd.DataFrame({"candidate_id": ["candidate_001"], "distance": [3.5], "geometry_status": ["evaluated"]})
    config = {"weights": {"affinity": 0.5, "geometry": 0.5}, "geometry": {"mode": "target_window", "distance_column": "distance", "target_window": [3.0, 4.0]}}
    ranked = rank_candidates(docking, geometry, config)
    assert ranked.loc[0, "selection_status"] == "prioritized"
    with pytest.raises(ValueError, match="unique"):
        rank_candidates(pd.DataFrame({"candidate_id": ["x", "x"], "affinity": [-7.0, -6.0], "docking_status": ["success", "success"]}), geometry, config)
