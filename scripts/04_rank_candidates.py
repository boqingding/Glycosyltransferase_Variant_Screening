"""Create a configuration-driven computational candidate-prioritization table."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ranking.rank_candidates import rank_candidates


def build_parser() -> argparse.ArgumentParser:
    """Build CLI arguments for docking/geometry candidate prioritization.

    Returns
    -------
    argparse.ArgumentParser
        Parser requiring docking CSV, geometry CSV, YAML configuration, and an
        output CSV path.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docking-results", required=True, help="Candidate-level docking result CSV")
    parser.add_argument("--geometry-results", required=True, help="Candidate-level geometry result CSV")
    parser.add_argument("--config", required=True, help="YAML ranking strategy and weights")
    parser.add_argument("--output", required=True, help="Output computational-prioritization CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Join screening metrics, preserve failures, and write a ranking table.

    Parameters
    ----------
    argv : list of str, optional
        Command-line arguments excluding program name.

    Returns
    -------
    int
        Zero after writing the ranking table.

    Raises
    ------
    ValueError
        If input CSV schemas or the configuration mapping are invalid.

    Scientific boundary
    -------------------
    The generated table is computational prioritization only. It does not
    predict catalytic activity, experimental outcome, or binding free energy.
    """
    args = build_parser().parse_args(argv)
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Ranking config must be a YAML mapping")
    ranking = rank_candidates(pd.read_csv(args.docking_results), pd.read_csv(args.geometry_results), config)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    ranking.to_csv(output, index=False)
    print(f"Wrote {len(ranking)} candidate prioritization record(s) to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
