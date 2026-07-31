"""CLI interface for rigid/flexible AutoDock Vina batch-docking orchestration.

The command accepts user-authorized manifests/configuration. It never bundles
or downloads AutoDock Vina, and the public demo does not invoke external Vina.
"""

import argparse
from pathlib import Path
import sys

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.docking.vina_runner import DockingJob, run_batch_docking, write_docking_manifest


def build_parser() -> argparse.ArgumentParser:
    """Build a parser for Vina batch-execution options.

    Returns
    -------
    argparse.ArgumentParser
        Parser accepting a manifest, Vina path, configuration, and dry-run flag.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="CSV with candidate_id,receptor,ligand[,flexible_receptor]")
    parser.add_argument("--vina", required=True, help="Path to a user-installed AutoDock Vina executable")
    parser.add_argument("--config", required=True, help="YAML docking configuration")
    parser.add_argument("--output-directory", required=True, help="Directory for per-candidate Vina outputs")
    parser.add_argument("--output-manifest", required=True, help="CSV path for structured run statuses")
    parser.add_argument("--max-workers", type=int, default=1, help="Maximum concurrent Vina processes")
    parser.add_argument("--dry-run", action="store_true", help="Build planned jobs without invoking Vina")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run or plan a manifest-defined Vina batch without shell execution.

    Parameters
    ----------
    argv : list of str, optional
        Command-line arguments excluding program name.

    Returns
    -------
    int
        Zero when a run manifest is written. Invalid inputs are represented in
        the manifest by the library where possible; missing top-level files
        raise standard Python exceptions.

    Third-party dependencies
    ------------------------
    AutoDock Vina is supplied by the user via ``--vina`` and is never included
    in this repository.
    """
    args = build_parser().parse_args(argv)
    manifest = pd.read_csv(args.manifest)
    required = {"candidate_id", "receptor", "ligand"}
    missing = required.difference(manifest.columns)
    if missing:
        raise ValueError(f"Manifest is missing columns: {sorted(missing)}")
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Docking config must be a YAML mapping")
    jobs = [
        DockingJob(
            candidate_id=str(row.candidate_id), receptor=Path(row.receptor), ligand=Path(row.ligand),
            flexible_receptor=Path(row.flexible_receptor) if "flexible_receptor" in manifest.columns and pd.notna(row.flexible_receptor) else None,
        )
        for row in manifest.itertuples(index=False)
    ]
    results = run_batch_docking(
        jobs, config, args.output_directory, vina_executable=args.vina,
        max_workers=args.max_workers, dry_run=args.dry_run,
    )
    write_docking_manifest(results, args.output_manifest)
    print(f"Wrote {len(results)} docking status record(s) to {args.output_manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
