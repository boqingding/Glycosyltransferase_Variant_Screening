"""Interface for flexible-receptor preparation via external AutoDockTools."""

from pathlib import Path
from typing import Sequence

from .external_tools import validate_external_tool


def prepare_flexible_receptor(
    receptor_pdbqt: str | Path,
    output_prefix: str | Path,
    flexible_residues: Sequence[str],
    *,
    mgltools_pythonsh: str | Path,
    prepare_flexible_script: str | Path,
    dry_run: bool = True,
) -> dict[str, object]:
    """Plan preparation of rigid and flexible receptor PDBQT files.

    Parameters
    ----------
    receptor_pdbqt : str or pathlib.Path
        Input receptor PDBQT path.
    output_prefix : str or pathlib.Path
        Prefix for the expected rigid/flexible output files.
    flexible_residues : sequence of str
        Case-specific residue identifiers supplied by the user. The repository
        does not prescribe catalytic residues or use real RHT labels.
    mgltools_pythonsh, prepare_flexible_script : str or pathlib.Path
        Paths to a user-installed MGLTools interpreter and AutoDockTools script.
    dry_run : bool, default=True
        Return a planned manifest record rather than executing external tools.

    Returns
    -------
    dict[str, object]
        Manifest-ready record including the requested flexible-residue list.

    Raises
    ------
    FileNotFoundError
        If input or external tools are unavailable.
    ValueError
        If no flexible residues are supplied.
    NotImplementedError
        If non-dry-run execution is requested in the skeleton stage.

    Third-party dependencies
    ------------------------
    Requires externally installed MGLTools/AutoDockTools. No third-party source
    code is distributed here.
    """
    receptor = Path(receptor_pdbqt)
    if not receptor.is_file():
        raise FileNotFoundError(f"Receptor PDBQT was not found: {receptor}")
    if not flexible_residues:
        raise ValueError("flexible_residues must contain at least one residue identifier")
    pythonsh = validate_external_tool(mgltools_pythonsh, "MGLTools pythonsh")
    script = validate_external_tool(prepare_flexible_script, "prepare_flexreceptor script")
    prefix = Path(output_prefix)
    command = f"{pythonsh} {script} -r {receptor} -s {'_'.join(flexible_residues)} -o {prefix}"
    record: dict[str, object] = {
        "input": str(receptor), "output_prefix": str(prefix), "flexible_residues": list(flexible_residues),
        "status": "planned", "command": command,
    }
    if not dry_run:
        raise NotImplementedError("Flexible receptor execution is not implemented in the skeleton stage.")
    return record
