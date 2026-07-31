#!/usr/bin/env bash
# Validate that the synthetic demo fixtures are present. This script does not
# invoke Vina, AlphaFold, PyMOL, MGLTools, or real RHT data.
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for fixture in \
  "data/demo/example_receptor.pdb" \
  "data/demo/example_receptor.pdbqt" \
  "data/demo/example_ligand.pdbqt" \
  "data/demo/example_variants.csv" \
  "data/demo/example_results.csv"; do
  test -f "${project_root}/${fixture}"
done

echo "Synthetic demo fixtures are present. No external docking was run."
