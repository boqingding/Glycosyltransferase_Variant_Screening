"""CLI placeholder for metadata-level variant-library generation."""

import argparse


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for user-defined variant metadata.

    Returns
    -------
    argparse.ArgumentParser
        Parser exposing future YAML input and CSV output options.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--positions-config", help="YAML mapping of user-defined positions to replacements")
    parser.add_argument("--output", help="Output CSV path for candidate metadata")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and report skeleton-stage availability.

    Returns
    -------
    int
        Zero after displaying the accepted interface.
    """
    build_parser().parse_args(argv)
    print("Variant-library CLI skeleton: provide a config during the implementation stage.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
