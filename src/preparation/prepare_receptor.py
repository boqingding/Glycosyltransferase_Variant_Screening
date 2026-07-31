"""Interface for receptor PDB-to-PDBQT preparation via external tools."""

from pathlib import Path

from .external_tools import validate_external_tool


def prepare_receptor(
    receptor_pdb: str | Path,
    output_pdbqt: str | Path,
    *,
    mgltools_pythonsh: str | Path,
    prepare_receptor_script: str | Path,
    dry_run: bool = True,
) -> dict[str, str]:
    """Plan or run external receptor preparation.

    Parameters
    ----------
    receptor_pdb : str or pathlib.Path
        Input receptor structure in PDB format.
    output_pdbqt : str or pathlib.Path
        Requested docking-ready receptor PDBQT output path.
    mgltools_pythonsh : str or pathlib.Path
        Path to a user-installed MGLTools ``pythonsh`` executable.
    prepare_receptor_script : str or pathlib.Path
        Path to the user-installed AutoDockTools receptor-preparation script.
    dry_run : bool, default=True
        When true, validate inputs and return a planned command without running
        the third-party tool. Full execution is intentionally deferred.

    Returns
    -------
    dict[str, str]
        Manifest-ready metadata with input, output, status, and command.

    Raises
    ------
    FileNotFoundError
        If the PDB input or an external tool path is missing.
    NotImplementedError
        If execution is requested during this skeleton stage.

    Third-party dependencies
    ------------------------
    Requires user-installed MGLTools/AutoDockTools. Their source code is not
    included or redistributed by this project.
    """
    receptor = Path(receptor_pdb)
    if not receptor.is_file():
        raise FileNotFoundError(f"Receptor PDB was not found: {receptor}")
    pythonsh = validate_external_tool(mgltools_pythonsh, "MGLTools pythonsh")
    script = validate_external_tool(prepare_receptor_script, "prepare_receptor script")
    output = Path(output_pdbqt)
    command = f"{pythonsh} {script} -r {receptor} -o {output} -A checkhydrogens"
    record = {"input": str(receptor), "output": str(output), "status": "planned", "command": command}
    if not dry_run:
        raise NotImplementedError("External receptor execution is not implemented in the skeleton stage.")
    return record
