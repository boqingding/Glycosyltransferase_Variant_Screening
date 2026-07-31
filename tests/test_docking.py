"""Tests for synthetic, general docking-workflow interfaces only."""

from pathlib import Path

import pandas as pd
import pytest

from src.docking.parse_vina_results import parse_vina_output, summarize_vina_results
from src.docking.vina_runner import build_vina_command, run_vina_docking, validate_docking_config


DEMO = Path(__file__).parents[1] / "data" / "demo"


def test_command_generation_uses_argument_list() -> None:
    """A rigid Vina command uses demo paths and has no shell string."""
    command = build_vina_command(
        DEMO / "example_receptor.pdbqt", DEMO / "example_ligand.pdbqt",
        {"center": [1, 2, 3], "size": [20, 20, 20], "num_modes": 3, "seed": 7},
        Path("synthetic_output.pdbqt"), vina_executable="vina",
    )
    assert isinstance(command, list)
    assert command[:3] == ["vina", "--receptor", str(DEMO / "example_receptor.pdbqt")]
    assert "--flex" not in command
    assert "--num_modes" in command


def test_vina_result_parsing_uses_synthetic_fixture() -> None:
    """Two synthetic pose records should produce one general candidate summary."""
    poses = parse_vina_output(DEMO / "example_vina_output.pdbqt", candidate_id="candidate_001", docking_mode="rigid")
    assert poses["candidate_id"].tolist() == ["candidate_001", "candidate_001"]
    assert poses["affinity_kcal_mol"].tolist() == [-7.1, -6.4]
    assert summarize_vina_results(poses)["best_affinity_kcal_mol"] == -7.1


def test_missing_output_returns_status_record() -> None:
    """Missing pose output should not silently remove a candidate."""
    result = parse_vina_output(DEMO / "does_not_exist.pdbqt", candidate_id="candidate_002", docking_mode="flexible")
    assert result.loc[0, "status"] == "missing_output"
    assert pd.isna(result.loc[0, "affinity_kcal_mol"])


def test_invalid_configuration_is_rejected() -> None:
    """Invalid docking box definitions must fail before external execution."""
    with pytest.raises(ValueError, match="three numeric"):
        validate_docking_config({"center": [1, 2], "size": [20, 20, 20]})
    with pytest.raises(ValueError, match="positive"):
        validate_docking_config({"center": [1, 2, 3], "size": [20, 0, 20]})


def test_invalid_receptor_input_is_rejected_before_vina_execution() -> None:
    """A missing receptor must fail before any external executable is invoked."""
    with pytest.raises(FileNotFoundError, match="receptor"):
        run_vina_docking(
            DEMO / "missing_receptor.pdbqt", DEMO / "example_ligand.pdbqt",
            {"center": [1, 2, 3], "size": [20, 20, 20]}, DEMO / "synthetic_runs",
            candidate_id="candidate_003", vina_executable="not-used-because-input-is-invalid",
        )
