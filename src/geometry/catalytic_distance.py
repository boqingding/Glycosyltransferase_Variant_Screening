"""Backward-compatible alias for catalytic-geometry proxy evaluation.

New code should import :mod:`src.geometry.catalytic_geometry`. This module is
kept only to preserve the originally planned public interface.
"""

from pathlib import Path
from typing import Mapping

from .catalytic_geometry import evaluate_catalytic_geometry


def calculate_catalytic_distance(
    structure_path: str | Path,
    geometry_config: Mapping[str, object],
    *,
    candidate_id: str = "unlabeled_candidate",
) -> dict[str, object]:
    """Evaluate a case-configured ligand–catalytic-region distance proxy.

    Parameters
    ----------
    structure_path : str or pathlib.Path
        User-authorized complex PDB/PDBQT path.
    geometry_config : mapping
        Ligand/catalytic selector definition accepted by
        :func:`evaluate_catalytic_geometry`.
    candidate_id : str, default="unlabeled_candidate"
        General identifier retained in the result summary.

    Returns
    -------
    dict[str, object]
        Candidate-level geometry proxy record.

    Scientific boundary
    -------------------
    This is a structural prioritization proxy, not a prediction of catalytic
    efficiency, transition-state distance, or experimental activity.
    """
    return evaluate_catalytic_geometry(structure_path, geometry_config, candidate_id=candidate_id)
