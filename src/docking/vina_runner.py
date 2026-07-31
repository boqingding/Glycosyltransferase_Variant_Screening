"""Safe, manifest-oriented orchestration for externally installed AutoDock Vina.

This module implements workflow orchestration only. It does not include or
redistribute the AutoDock Vina executable, receptor-preparation tools, ligand
preparation tools, or scientific input data.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
import os
import subprocess
from typing import Any, Mapping, Sequence

import pandas as pd

from src.preparation.external_tools import validate_external_tool


@dataclass(frozen=True)
class DockingJob:
    """One user-authorized Vina docking task.

    Attributes
    ----------
    candidate_id : str
        Stable, user-provided candidate identifier. It need not encode a real
        protein, mutation, or project identifier.
    receptor : pathlib.Path
        Rigid receptor PDBQT path.
    ligand : pathlib.Path
        Ligand PDBQT path.
    flexible_receptor : pathlib.Path or None
        Optional flexible-receptor PDBQT path. ``None`` selects rigid docking.
    """

    candidate_id: str
    receptor: Path
    ligand: Path
    flexible_receptor: Path | None = None


@dataclass(frozen=True)
class DockingRunResult:
    """Structured state returned for each attempted or planned docking task."""

    candidate_id: str
    docking_mode: str
    status: str
    output_path: str
    return_code: int | None
    command: tuple[str, ...]
    error_message: str | None = None


def _validate_triplet(value: object, name: str) -> tuple[float, float, float]:
    """Validate a 3D center/size vector used by Vina command generation."""
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)) or len(value) != 3:
        raise ValueError(f"config.{name} must be a sequence of three numeric values")
    try:
        return tuple(float(item) for item in value)  # type: ignore[return-value]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"config.{name} must contain numeric values") from exc


def validate_docking_config(config: Mapping[str, object]) -> dict[str, object]:
    """Normalize minimal Vina configuration without embedding case-specific values.

    Parameters
    ----------
    config : mapping
        Must contain ``center`` and ``size`` vectors of length three. Optional
        keys are ``num_modes``, ``exhaustiveness``, ``seed`` and ``timeout_s``.

    Returns
    -------
    dict[str, object]
        Normalized configuration suitable for :func:`build_vina_command`.

    Raises
    ------
    ValueError
        If required vectors are absent, malformed, or contain non-positive box
        sizes.

    Notes
    -----
    Docking-box and search settings are case-specific user inputs. This function
    does not provide RHT values or claim that any setting is optimal.
    """
    center = _validate_triplet(config.get("center"), "center")
    size = _validate_triplet(config.get("size"), "size")
    if any(item <= 0 for item in size):
        raise ValueError("config.size values must be positive")
    normalized: dict[str, object] = {"center": center, "size": size}
    for key in ("num_modes", "exhaustiveness", "seed", "timeout_s"):
        if key in config and config[key] is not None:
            try:
                value = int(config[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"config.{key} must be an integer") from exc
            if key != "seed" and value <= 0:
                raise ValueError(f"config.{key} must be positive")
            normalized[key] = value
    return normalized


def build_vina_command(
    receptor: str | Path,
    ligand: str | Path,
    config: Mapping[str, object],
    output_path: str | Path,
    *,
    vina_executable: str | Path,
    flexible_receptor: str | Path | None = None,
) -> list[str]:
    """Build a shell-free AutoDock Vina command list.

    Parameters
    ----------
    receptor, ligand : str or pathlib.Path
        User-authorized receptor and ligand PDBQT paths.
    config : mapping
        Vina box/search settings accepted by :func:`validate_docking_config`.
    output_path : str or pathlib.Path
        Requested output PDBQT path.
    vina_executable : str or pathlib.Path
        Path to a locally installed Vina executable.
    flexible_receptor : str or pathlib.Path, optional
        Flexible receptor PDBQT; omit for rigid docking.

    Returns
    -------
    list[str]
        Argument list intended for ``subprocess.run(command_list, ...)``.

    Raises
    ------
    ValueError
        If configuration is invalid.

    Third-party dependencies
    ------------------------
    The command targets user-installed AutoDock Vina. Vina is not included by
    this repository.
    """
    normalized = validate_docking_config(config)
    center = normalized["center"]
    size = normalized["size"]
    command = [
        str(vina_executable), "--receptor", str(receptor), "--ligand", str(ligand),
        "--center_x", str(center[0]), "--center_y", str(center[1]), "--center_z", str(center[2]),
        "--size_x", str(size[0]), "--size_y", str(size[1]), "--size_z", str(size[2]),
        "--out", str(output_path),
    ]
    if flexible_receptor is not None:
        command.extend(["--flex", str(flexible_receptor)])
    for config_key, flag in (("num_modes", "--num_modes"), ("exhaustiveness", "--exhaustiveness"), ("seed", "--seed")):
        if config_key in normalized:
            command.extend([flag, str(normalized[config_key])])
    return command


def _validate_job(job: DockingJob, vina_executable: str | Path) -> Path:
    """Validate files and external executable required by one docking job."""
    if not job.candidate_id.strip():
        raise ValueError("candidate_id must be non-empty")
    for label, path in (("receptor", job.receptor), ("ligand", job.ligand)):
        if not Path(path).is_file():
            raise FileNotFoundError(f"{label} file was not found: {path}")
    if job.flexible_receptor is not None and not Path(job.flexible_receptor).is_file():
        raise FileNotFoundError(f"flexible receptor file was not found: {job.flexible_receptor}")
    vina = validate_external_tool(vina_executable, "AutoDock Vina")
    if not os.access(vina, os.X_OK):
        raise PermissionError(f"AutoDock Vina is not executable: {vina}")
    return vina


def run_vina_docking(
    receptor: str | Path,
    ligand: str | Path,
    config: Mapping[str, object],
    output_directory: str | Path,
    *,
    candidate_id: str,
    vina_executable: str | Path,
    flexible_receptor: str | Path | None = None,
    dry_run: bool = False,
) -> DockingRunResult:
    """Run one external Vina job and return a structured execution record.

    Parameters
    ----------
    receptor, ligand : str or pathlib.Path
        Paths to receptor and ligand PDBQT files.
    config : mapping
        Case-specific Vina configuration containing ``center`` and ``size``;
        optional search parameters are supported.
    output_directory : str or pathlib.Path
        Directory created for this candidate's output PDBQT.
    candidate_id : str
        Stable candidate identifier recorded in the result manifest.
    vina_executable : str or pathlib.Path
        User-installed AutoDock Vina executable.
    flexible_receptor : str or pathlib.Path, optional
        Optional flexible-receptor PDBQT path.
    dry_run : bool, default=False
        When true, validates inputs and creates no subprocess; status is
        ``planned``.

    Returns
    -------
    DockingRunResult
        Candidate ID, docking mode, output path, command, status, return code,
        and optional error message. A non-zero Vina return code is represented
        as a result instead of silently dropping the candidate.

    Raises
    ------
    FileNotFoundError, PermissionError, ValueError
        For invalid inputs, configuration, or missing external Vina executable.

    Third-party dependencies
    ------------------------
    Executes a user-installed AutoDock Vina binary using
    ``subprocess.run(command_list)``. It does not include Vina itself.
    """
    job = DockingJob(candidate_id, Path(receptor), Path(ligand), Path(flexible_receptor) if flexible_receptor else None)
    vina = _validate_job(job, vina_executable)
    output_dir = Path(output_directory)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{candidate_id}_vina_out.pdbqt"
    command = build_vina_command(job.receptor, job.ligand, config, output_path, vina_executable=vina, flexible_receptor=job.flexible_receptor)
    mode = "flexible" if job.flexible_receptor is not None else "rigid"
    if dry_run:
        return DockingRunResult(candidate_id, mode, "planned", str(output_path), None, tuple(command))
    timeout_s = validate_docking_config(config).get("timeout_s")
    try:
        completed = subprocess.run(
            command,
            cwd=output_dir,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return DockingRunResult(candidate_id, mode, "timeout", str(output_path), None, tuple(command), "Vina execution timed out")
    status = "completed" if completed.returncode == 0 else "failed"
    error = None if status == "completed" else (completed.stderr.strip() or "Vina returned a non-zero exit code")
    if status == "completed" and not output_path.exists():
        status, error = "completed_missing_output", "Vina returned success but no output PDBQT was created"
    return DockingRunResult(candidate_id, mode, status, str(output_path), completed.returncode, tuple(command), error)


def run_batch_docking(
    jobs: Sequence[DockingJob],
    config: Mapping[str, object],
    output_directory: str | Path,
    *,
    vina_executable: str | Path,
    max_workers: int = 1,
    dry_run: bool = False,
) -> list[DockingRunResult]:
    """Run independent rigid/flexible Vina jobs with bounded concurrency.

    Parameters
    ----------
    jobs : sequence of DockingJob
        User-authorized docking tasks with stable candidate IDs.
    config, output_directory, vina_executable :
        Shared configuration and external tool parameters passed to
        :func:`run_vina_docking`.
    max_workers : int, default=1
        Maximum number of concurrent subprocesses. This is a resource-control
        parameter, not a scientific setting.
    dry_run : bool, default=False
        Return planned records without invoking Vina.

    Returns
    -------
    list[DockingRunResult]
        One structured record per input job, including unexpected job errors.

    Raises
    ------
    ValueError
        If worker count is invalid or candidate IDs are duplicated.
    """
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    candidate_ids = [job.candidate_id for job in jobs]
    if len(candidate_ids) != len(set(candidate_ids)):
        raise ValueError("candidate IDs must be unique within a batch")
    root = Path(output_directory)

    def execute(job: DockingJob) -> DockingRunResult:
        try:
            return run_vina_docking(
                job.receptor, job.ligand, config, root / job.candidate_id,
                candidate_id=job.candidate_id, vina_executable=vina_executable,
                flexible_receptor=job.flexible_receptor, dry_run=dry_run,
            )
        except (FileNotFoundError, PermissionError, ValueError) as exc:
            mode = "flexible" if job.flexible_receptor is not None else "rigid"
            return DockingRunResult(job.candidate_id, mode, "invalid_input", "", None, tuple(), str(exc))

    results: list[DockingRunResult] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(execute, job): job.candidate_id for job in jobs}
        for future in as_completed(futures):
            results.append(future.result())
    return sorted(results, key=lambda result: result.candidate_id)


def write_docking_manifest(results: Sequence[DockingRunResult], output_csv: str | Path) -> Path:
    """Write structured docking-run statuses to a CSV manifest.

    Parameters
    ----------
    results : sequence of DockingRunResult
        Records returned by :func:`run_vina_docking` or :func:`run_batch_docking`.
    output_csv : str or pathlib.Path
        Destination CSV path.

    Returns
    -------
    pathlib.Path
        Written CSV path.

    Raises
    ------
    OSError
        If the destination cannot be created or written.
    """
    path = Path(output_csv)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame([{
        "candidate_id": item.candidate_id, "docking_mode": item.docking_mode,
        "status": item.status, "output_path": item.output_path,
        "return_code": item.return_code, "command": " ".join(item.command),
        "error_message": item.error_message,
    } for item in results])
    frame.to_csv(path, index=False)
    return path
