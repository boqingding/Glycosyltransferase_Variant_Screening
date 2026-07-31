"""Parse AutoDock Vina PDBQT output into candidate-level result tables."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Sequence

import pandas as pd


RESULT_COLUMNS = [
    "candidate_id", "docking_mode", "pose_rank", "affinity_kcal_mol",
    "rmsd_lower_bound", "rmsd_upper_bound", "output_path", "status",
]


def parse_vina_output(
    output_pdbqt: str | Path,
    *,
    candidate_id: str,
    docking_mode: str,
) -> pd.DataFrame:
    """Parse pose-level ``REMARK VINA RESULT`` records from one PDBQT file.

    Parameters
    ----------
    output_pdbqt : str or pathlib.Path
        Expected Vina output PDBQT path.
    candidate_id : str
        General stable identifier, independent of RHT or any real project name.
    docking_mode : str
        ``"rigid"`` or ``"flexible"`` (or another user-defined label) recorded
        verbatim in the output table.

    Returns
    -------
    pandas.DataFrame
        Pose-level table with candidate ID, docking mode, empirical affinity,
        output path and parsing status. Missing output produces one
        ``missing_output`` row instead of raising or silently dropping a job.

    Raises
    ------
    ValueError
        If candidate ID/mode is empty or a Vina result line is malformed.

    Third-party dependencies
    ------------------------
    Parses text emitted by AutoDock Vina. Vina itself is neither required by
    this parser nor distributed by this repository.
    """
    if not candidate_id.strip() or not docking_mode.strip():
        raise ValueError("candidate_id and docking_mode must be non-empty")
    path = Path(output_pdbqt)
    if not path.is_file():
        return pd.DataFrame([{
            "candidate_id": candidate_id, "docking_mode": docking_mode, "pose_rank": pd.NA,
            "affinity_kcal_mol": pd.NA, "rmsd_lower_bound": pd.NA,
            "rmsd_upper_bound": pd.NA, "output_path": str(path), "status": "missing_output",
        }], columns=RESULT_COLUMNS)
    rows: list[dict[str, object]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("REMARK VINA RESULT"):
            continue
        fields = line.split()
        if len(fields) < 6:
            raise ValueError(f"Malformed Vina result line in {path}: {line}")
        try:
            affinity, rmsd_lower, rmsd_upper = map(float, fields[3:6])
        except ValueError as exc:
            raise ValueError(f"Malformed numeric Vina result line in {path}: {line}") from exc
        rows.append({
            "candidate_id": candidate_id, "docking_mode": docking_mode, "pose_rank": len(rows) + 1,
            "affinity_kcal_mol": affinity, "rmsd_lower_bound": rmsd_lower,
            "rmsd_upper_bound": rmsd_upper, "output_path": str(path), "status": "parsed",
        })
    if not rows:
        rows.append({
            "candidate_id": candidate_id, "docking_mode": docking_mode, "pose_rank": pd.NA,
            "affinity_kcal_mol": pd.NA, "rmsd_lower_bound": pd.NA,
            "rmsd_upper_bound": pd.NA, "output_path": str(path), "status": "no_valid_pose",
        })
    return pd.DataFrame(rows, columns=RESULT_COLUMNS)


def summarize_vina_results(poses: Sequence[Mapping[str, object]] | pd.DataFrame) -> dict[str, object]:
    """Summarize parsed poses using the lowest empirical Vina score.

    Parameters
    ----------
    poses : sequence of mapping or pandas.DataFrame
        Pose records containing ``affinity_kcal_mol``. Values are treated as
        Vina scoring outputs only, not activity or experimental measurements.

    Returns
    -------
    dict[str, object]
        Pose count, lowest parseable affinity, and parsing status.

    Raises
    ------
    ValueError
        If a non-empty mapping record lacks ``affinity_kcal_mol``.
    """
    records = poses.to_dict("records") if isinstance(poses, pd.DataFrame) else list(poses)
    affinities: list[float] = []
    for pose in records:
        if "affinity_kcal_mol" not in pose:
            raise ValueError("Each pose must contain affinity_kcal_mol")
        value = pose["affinity_kcal_mol"]
        if pd.notna(value):
            affinities.append(float(value))
    if not affinities:
        return {"pose_count": 0, "best_affinity_kcal_mol": None, "status": "no_valid_pose"}
    return {"pose_count": len(affinities), "best_affinity_kcal_mol": min(affinities), "status": "parsed"}


def parse_vina_batch(run_manifest: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse a docking manifest into pose-level and candidate-level tables.

    Parameters
    ----------
    run_manifest : pandas.DataFrame
        Must contain ``candidate_id``, ``docking_mode`` and ``output_path``.

    Returns
    -------
    tuple[pandas.DataFrame, pandas.DataFrame]
        Pose-level results and one summary row per candidate/run.

    Raises
    ------
    ValueError
        If required manifest columns are absent.
    """
    required = {"candidate_id", "docking_mode", "output_path"}
    missing = required.difference(run_manifest.columns)
    if missing:
        raise ValueError(f"run_manifest is missing columns: {sorted(missing)}")
    pose_tables = [parse_vina_output(row.output_path, candidate_id=row.candidate_id, docking_mode=row.docking_mode) for row in run_manifest.itertuples(index=False)]
    pose_table = pd.concat(pose_tables, ignore_index=True) if pose_tables else pd.DataFrame(columns=RESULT_COLUMNS)
    summaries: list[dict[str, object]] = []
    for (candidate_id, docking_mode, output_path), group in pose_table.groupby(["candidate_id", "docking_mode", "output_path"], dropna=False):
        summary = summarize_vina_results(group)
        summaries.append({"candidate_id": candidate_id, "docking_mode": docking_mode, "output_path": output_path, **summary})
    return pose_table, pd.DataFrame(summaries)


def write_vina_summary(summary: pd.DataFrame, output_csv: str | Path) -> Path:
    """Write a candidate-level Vina summary CSV.

    Parameters
    ----------
    summary : pandas.DataFrame
        Candidate-level table returned by :func:`parse_vina_batch`.
    output_csv : str or pathlib.Path
        Destination CSV path.

    Returns
    -------
    pathlib.Path
        Written output path.

    Raises
    ------
    OSError
        If the destination cannot be written.
    """
    path = Path(output_csv)
    path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(path, index=False)
    return path
