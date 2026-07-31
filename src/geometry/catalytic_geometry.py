"""Case-configured catalytic-geometry proxy analysis for docking outputs.

The module generalizes a ligand-to-catalytic-region distance workflow. It
reports a structural proxy for computational prioritization only: it is not a
prediction of catalytic efficiency, a transition-state distance, or
experimental activity.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from typing import Mapping, Sequence

import pandas as pd


@dataclass(frozen=True)
class AtomRecord:
    """Minimal atom data parsed from a PDB/PDBQT coordinate record."""

    record_type: str
    atom_name: str
    residue_name: str
    residue_id: int
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class AtomSelector:
    """Case-specific atom/residue selector without target-specific defaults."""

    residue_name: str
    atom_name: str | None = None
    residue_ids: tuple[int, ...] | None = None

    @classmethod
    def from_mapping(cls, value: Mapping[str, object], *, label: str) -> "AtomSelector":
        """Build a selector from a validated public configuration mapping.

        Parameters
        ----------
        value : mapping
            Requires ``residue_name`` and optionally accepts ``atom_name``,
            ``residue_id`` or ``residue_range`` (inclusive two-integer range).
        label : str
            Label used only to make configuration errors understandable.

        Returns
        -------
        AtomSelector
            Normalized atom/residue selection.

        Raises
        ------
        ValueError
            If required fields or residue definitions are malformed.
        """
        residue_name = str(value.get("residue_name", "")).strip()
        if not residue_name:
            raise ValueError(f"{label}.residue_name must be non-empty")
        atom_name = value.get("atom_name")
        if atom_name is not None and not str(atom_name).strip():
            raise ValueError(f"{label}.atom_name must be non-empty when supplied")
        ids: tuple[int, ...] | None = None
        if "residue_id" in value:
            try:
                ids = (int(value["residue_id"]),)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{label}.residue_id must be an integer") from exc
        elif "residue_range" in value:
            residue_range = value["residue_range"]
            if not isinstance(residue_range, Sequence) or isinstance(residue_range, (str, bytes)) or len(residue_range) != 2:
                raise ValueError(f"{label}.residue_range must contain start and end residue IDs")
            try:
                start, end = int(residue_range[0]), int(residue_range[1])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{label}.residue_range must contain integers") from exc
            if start > end:
                raise ValueError(f"{label}.residue_range start must not exceed end")
            ids = tuple(range(start, end + 1))
        return cls(residue_name=residue_name, atom_name=str(atom_name).strip() if atom_name else None, residue_ids=ids)


@dataclass(frozen=True)
class GeometryDefinition:
    """Selection, distance and threshold policy for one case-specific proxy."""

    ligand: AtomSelector
    catalytic: AtomSelector
    method: str = "atom_to_centroid"
    max_distance_angstrom: float | None = None

    @classmethod
    def from_mapping(cls, value: Mapping[str, object]) -> "GeometryDefinition":
        """Create a geometry definition from a YAML/JSON-compatible mapping.

        Parameters
        ----------
        value : mapping
            Must contain ``ligand`` and ``catalytic`` selector mappings. Optional
            ``method`` currently supports ``atom_to_centroid`` or
            ``minimum_atom_distance``. ``max_distance_angstrom`` is an optional
            case-specific pass/fail threshold.

        Returns
        -------
        GeometryDefinition
            Validated definition for :func:`evaluate_catalytic_geometry`.

        Raises
        ------
        ValueError
            If selectors, method, or threshold are invalid.
        """
        ligand, catalytic = value.get("ligand"), value.get("catalytic")
        if not isinstance(ligand, Mapping) or not isinstance(catalytic, Mapping):
            raise ValueError("geometry definition requires ligand and catalytic selector mappings")
        method = str(value.get("method", "atom_to_centroid"))
        if method not in {"atom_to_centroid", "minimum_atom_distance"}:
            raise ValueError("method must be atom_to_centroid or minimum_atom_distance")
        threshold = value.get("max_distance_angstrom")
        if threshold is not None:
            try:
                threshold = float(threshold)
            except (TypeError, ValueError) as exc:
                raise ValueError("max_distance_angstrom must be numeric") from exc
            if threshold <= 0:
                raise ValueError("max_distance_angstrom must be positive")
        return cls(
            ligand=AtomSelector.from_mapping(ligand, label="ligand"),
            catalytic=AtomSelector.from_mapping(catalytic, label="catalytic"),
            method=method,
            max_distance_angstrom=threshold,
        )


def parse_structure_atoms(structure_path: str | Path) -> list[AtomRecord]:
    """Parse standard-coordinate ATOM/HETATM records from a PDB-like file.

    Parameters
    ----------
    structure_path : str or pathlib.Path
        Complex structure containing the ligand and catalytic-region atoms. PDB
        and PDBQT records use compatible coordinate columns for this purpose.

    Returns
    -------
    list of AtomRecord
        Parsed coordinate records.

    Raises
    ------
    FileNotFoundError
        If the input structure does not exist.
    ValueError
        If an ATOM/HETATM coordinate record cannot be parsed.

    Third-party dependencies
    ------------------------
    None. The original exploratory workflow used MDAnalysis; this portable
    implementation deliberately uses a minimal standard-library parser for the
    public demo. It can later be replaced by an MDAnalysis adapter if needed.
    """
    path = Path(structure_path)
    if not path.is_file():
        raise FileNotFoundError(f"Structure was not found: {path}")
    atoms: list[AtomRecord] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.startswith(("ATOM", "HETATM")):
            continue
        try:
            atoms.append(AtomRecord(
                record_type=line[0:6].strip(), atom_name=line[12:16].strip(),
                residue_name=line[17:20].strip(), residue_id=int(line[22:26]),
                x=float(line[30:38]), y=float(line[38:46]), z=float(line[46:54]),
            ))
        except (ValueError, IndexError) as exc:
            raise ValueError(f"Invalid coordinate record at {path}:{line_number}") from exc
    return atoms


def select_atoms(atoms: Sequence[AtomRecord], selector: AtomSelector) -> list[AtomRecord]:
    """Return atoms that match a case-specific residue/atom selector.

    Parameters
    ----------
    atoms : sequence of AtomRecord
        Structure records from :func:`parse_structure_atoms`.
    selector : AtomSelector
        Residue name plus optional atom name and residue IDs.

    Returns
    -------
    list of AtomRecord
        Matching coordinates. Empty output is handled as a failed geometry
        evaluation by :func:`evaluate_catalytic_geometry`.
    """
    return [
        atom for atom in atoms
        if atom.residue_name == selector.residue_name
        and (selector.atom_name is None or atom.atom_name == selector.atom_name)
        and (selector.residue_ids is None or atom.residue_id in selector.residue_ids)
    ]


def _centroid(atoms: Sequence[AtomRecord]) -> tuple[float, float, float]:
    """Compute a simple coordinate centroid for selected atoms."""
    if not atoms:
        raise ValueError("Cannot compute a centroid of zero atoms")
    count = len(atoms)
    return (sum(atom.x for atom in atoms) / count, sum(atom.y for atom in atoms) / count, sum(atom.z for atom in atoms) / count)


def _distance(left: tuple[float, float, float], right: tuple[float, float, float]) -> float:
    """Compute Euclidean distance in angstrom from two Cartesian coordinates."""
    return sqrt(sum((a - b) ** 2 for a, b in zip(left, right)))


def evaluate_catalytic_geometry(
    structure_path: str | Path,
    residue_definition: GeometryDefinition | Mapping[str, object],
    *,
    candidate_id: str,
) -> dict[str, object]:
    """Evaluate one ligand-to-catalytic-region catalytic-geometry proxy.

    Parameters
    ----------
    structure_path : str or pathlib.Path
        User-authorized complex PDB/PDBQT containing ligand and catalytic-region
        coordinates.
    residue_definition : GeometryDefinition or mapping
        Case-specific ligand/catalytic selectors, method, and optional maximum
        distance threshold. No target-specific residue values are hard-coded.
    candidate_id : str
        General stable candidate identifier.

    Returns
    -------
    dict[str, object]
        Candidate-level summary containing selected-atom counts, distance in
        angstrom, normalized proxy score (only when a threshold is configured),
        pass/fail, and status.

    Raises
    ------
    FileNotFoundError
        If the input complex is unavailable.
    ValueError
        If candidate ID or geometry definition is invalid.

    Scientific boundary
    -------------------
    The reported distance and ``geometry_proxy_score`` are simplified structural
    prioritization signals. They do not predict catalytic efficiency, a
    transition-state distance, or experimental activity.
    """
    if not candidate_id.strip():
        raise ValueError("candidate_id must be non-empty")
    definition = residue_definition if isinstance(residue_definition, GeometryDefinition) else GeometryDefinition.from_mapping(residue_definition)
    atoms = parse_structure_atoms(structure_path)
    ligand_atoms, catalytic_atoms = select_atoms(atoms, definition.ligand), select_atoms(atoms, definition.catalytic)
    base: dict[str, object] = {
        "candidate_id": candidate_id, "structure_path": str(structure_path), "method": definition.method,
        "ligand_selection": definition.ligand, "catalytic_selection": definition.catalytic,
        "ligand_atom_count": len(ligand_atoms), "catalytic_atom_count": len(catalytic_atoms),
        "max_distance_angstrom": definition.max_distance_angstrom,
    }
    if not ligand_atoms or not catalytic_atoms:
        return {**base, "distance_angstrom": None, "geometry_proxy_score": None, "pass_geometry": False, "status": "selection_not_found"}
    ligand_centroid = _centroid(ligand_atoms)
    if definition.method == "atom_to_centroid":
        distance = _distance(ligand_centroid, _centroid(catalytic_atoms))
    else:
        distance = min(_distance((ligand.x, ligand.y, ligand.z), (catalytic.x, catalytic.y, catalytic.z)) for ligand in ligand_atoms for catalytic in catalytic_atoms)
    passed = None if definition.max_distance_angstrom is None else distance <= definition.max_distance_angstrom
    score = None if definition.max_distance_angstrom is None else max(0.0, 1.0 - distance / definition.max_distance_angstrom)
    return {**base, "distance_angstrom": distance, "geometry_proxy_score": score, "pass_geometry": passed, "status": "evaluated"}


def summarize_geometry_results(results: Sequence[Mapping[str, object]]) -> pd.DataFrame:
    """Convert candidate-level geometry records to a stable results table.

    Parameters
    ----------
    results : sequence of mappings
        Records returned by :func:`evaluate_catalytic_geometry`.

    Returns
    -------
    pandas.DataFrame
        One row per candidate, preserving status and failures for downstream
        ranking rather than silently discarding unsuitable structures.

    Raises
    ------
    ValueError
        If candidate IDs are missing or duplicated.
    """
    frame = pd.DataFrame(results)
    if frame.empty:
        return frame
    if "candidate_id" not in frame.columns or frame["candidate_id"].isna().any() or frame["candidate_id"].duplicated().any():
        raise ValueError("geometry result records require unique candidate_id values")
    return frame.sort_values("candidate_id", ignore_index=True)
