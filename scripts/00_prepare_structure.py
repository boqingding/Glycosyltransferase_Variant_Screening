"""CLI placeholder for alignment and docking-ready receptor preparation.

The future command will orchestrate optional PyMOL alignment and externally
installed MGLTools/AutoDockTools preparation through manifest records. It does
not include or install any third-party tool.
"""

import argparse


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for the preparation stage.

    Returns
    -------
    argparse.ArgumentParser
        Parser exposing future manifest and external-tool path options.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-manifest", help="CSV manifest of user-provided PDB structures")
    parser.add_argument("--config", help="YAML configuration for alignment/preparation")
    parser.add_argument("--dry-run", action="store_true", help="Validate configuration without external execution")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and report skeleton-stage availability.

    Parameters
    ----------
    argv : list of str, optional
        Command-line arguments excluding program name.

    Returns
    -------
    int
        Zero after displaying the accepted interface.
    """
    build_parser().parse_args(argv)
    print("Preparation CLI skeleton: external-tool execution is not implemented.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
