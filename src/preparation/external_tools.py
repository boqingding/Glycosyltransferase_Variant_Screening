"""Validation helpers for externally installed scientific tools.

This module does not bundle AutoDockTools, MGLTools, AutoDock Vina, or PyMOL.
It only validates user-supplied executable/script paths before a future wrapper
invokes them.
"""

from pathlib import Path


def validate_external_tool(tool_path: str | Path, tool_name: str) -> Path:
    """Validate a user-supplied path to an external tool.

    Parameters
    ----------
    tool_path : str or pathlib.Path
        Path to a locally installed executable or script.
    tool_name : str
        Human-readable tool name used in error messages.

    Returns
    -------
    pathlib.Path
        Resolved path to the external tool.

    Raises
    ------
    ValueError
        If ``tool_name`` is empty.
    FileNotFoundError
        If the specified path does not exist.

    Third-party dependencies
    ------------------------
    The validated tool may be AutoDock Vina, MGLTools/AutoDockTools, or PyMOL.
    None is distributed by this repository.
    """
    if not tool_name.strip():
        raise ValueError("tool_name must be non-empty")
    path = Path(tool_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"{tool_name} was not found: {path}")
    return path.resolve()
