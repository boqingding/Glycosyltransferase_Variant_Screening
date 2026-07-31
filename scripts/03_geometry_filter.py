"""Run case-configured catalytic-geometry proxy analysis from a CSV manifest.

This script does not use real RHT data and does not make activity predictions.
It evaluates a user-defined ligand–catalytic-region structural proxy only.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.geometry.catalytic_geometry import GeometryDefinition, evaluate_catalytic_geometry, summarize_geometry_results


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for batch geometry proxy analysis.

    Returns
    -------
    argparse.ArgumentParser
        Parser requiring a candidate/structure manifest, geometry YAML, and
        output CSV path.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="CSV with candidate_id and structure_path columns")
    parser.add_argument("--geometry-config", required=True, help="YAML ligand/catalytic selector definition")
    parser.add_argument("--output", required=True, help="Output candidate-level geometry CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Evaluate geometry proxy records and write a status-preserving CSV.

    Parameters
    ----------
    argv : list of str, optional
        Command-line arguments excluding program name.

    Returns
    -------
    int
        Zero after writing the output table.

    Raises
    ------
    ValueError
        If required manifest columns or YAML mapping are invalid.
    FileNotFoundError
        If a structure referenced by the manifest is missing.

    Third-party dependencies
    ------------------------
    Requires pandas and PyYAML. The current portable geometry parser has no
    external molecular-viewer dependency; a future MDAnalysis adapter is optional.
    """
    args = build_parser().parse_args(argv)
    manifest = pd.read_csv(args.manifest)
    required = {"candidate_id", "structure_path"}
    missing = required.difference(manifest.columns)
    if missing:
        raise ValueError(f"Manifest is missing columns: {sorted(missing)}")
    raw_config = yaml.safe_load(Path(args.geometry_config).read_text(encoding="utf-8"))
    if not isinstance(raw_config, dict):
        raise ValueError("Geometry config must be a YAML mapping")
    definition = GeometryDefinition.from_mapping(raw_config)
    results = [
        evaluate_catalytic_geometry(row.structure_path, definition, candidate_id=str(row.candidate_id))
        for row in manifest.itertuples(index=False)
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    summarize_geometry_results(results).to_csv(output, index=False)
    print(f"Wrote {len(results)} geometry proxy record(s) to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
