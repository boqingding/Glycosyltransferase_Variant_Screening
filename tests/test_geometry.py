"""Tests for the synthetic catalytic-geometry proxy implementation."""

from pathlib import Path

import pytest

from src.geometry.catalytic_geometry import GeometryDefinition, evaluate_catalytic_geometry, summarize_geometry_results


DEMO_COMPLEX = Path(__file__).parents[1] / "data" / "demo" / "example_geometry_complex.pdb"
GEOMETRY_CONFIG = {
    "ligand": {"residue_name": "LIG", "atom_name": "C1", "residue_id": 1},
    "catalytic": {"residue_name": "HIS", "atom_name": "CA", "residue_range": [21, 22]},
    "method": "atom_to_centroid",
    "max_distance_angstrom": 6.0,
}


def test_geometry_proxy_calculates_expected_synthetic_distance() -> None:
    """Synthetic 3-4-5 coordinates should give a five-angstrom proxy distance."""
    result = evaluate_catalytic_geometry(DEMO_COMPLEX, GEOMETRY_CONFIG, candidate_id="candidate_001")
    assert result["status"] == "evaluated"
    assert result["distance_angstrom"] == pytest.approx(5.0)
    assert result["geometry_proxy_score"] == pytest.approx(1.0 - 5.0 / 6.0)
    assert result["pass_geometry"] is True


def test_missing_selection_is_preserved_as_failed_record() -> None:
    """A selection mismatch should remain visible for downstream ranking."""
    missing_ligand = {**GEOMETRY_CONFIG, "ligand": {"residue_name": "XXX", "atom_name": "C1"}}
    result = evaluate_catalytic_geometry(DEMO_COMPLEX, missing_ligand, candidate_id="candidate_002")
    assert result["status"] == "selection_not_found"
    assert result["pass_geometry"] is False
    assert result["distance_angstrom"] is None


def test_invalid_geometry_definition_is_rejected() -> None:
    """Malformed case definitions should fail before coordinate analysis."""
    with pytest.raises(ValueError, match="requires ligand and catalytic"):
        GeometryDefinition.from_mapping({})
    with pytest.raises(ValueError, match="start must not exceed"):
        GeometryDefinition.from_mapping({
            "ligand": {"residue_name": "LIG"},
            "catalytic": {"residue_name": "HIS", "residue_range": [22, 21]},
        })


def test_candidate_level_summary_requires_unique_ids() -> None:
    """Candidate summaries must retain an unambiguous ID for ranking joins."""
    record = evaluate_catalytic_geometry(DEMO_COMPLEX, GEOMETRY_CONFIG, candidate_id="candidate_003")
    table = summarize_geometry_results([record])
    assert table.loc[0, "candidate_id"] == "candidate_003"
    with pytest.raises(ValueError, match="unique"):
        summarize_geometry_results([record, record])
