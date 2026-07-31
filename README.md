# Structure-Guided Glycosyltransferase Variant Screening Pipeline

[中文说明](README_CN.md)

> **Status:** project skeleton and interface design. The repository currently ships only synthetic demo fixtures and does not include RHT structures, sequences, docking poses, candidate libraries, experimental data, or third-party executables.

## Overview

This project engineers the reusable parts of a structure-guided glycosyltransferase variant-screening workflow into a transparent computational prioritization pipeline.

```text
Mutation candidates
        ↓
Protein structure preparation
        ↓
Rigid / flexible receptor preparation
        ↓
Molecular docking
        ↓
Vina score extraction
        ↓
Catalytic geometry proxy analysis
        ↓
Candidate prioritization
```

The intended output is a traceable **computational priority list** for downstream review. It is not a claim of enzyme design, experimental validation, catalytic activity prediction, or a complete molecular-dynamics validation workflow.

## Scope and scientific boundary

- A Vina score is an empirical docking score used here as a prioritization signal; it is not a measured binding free energy or catalytic activity.
- The geometry filter is a case-specific catalytic-geometry proxy, not transition-state modeling or kinetic prediction.
- Structure inputs may be prepared from AlphaFold or other sources, but a predicted structure does not establish function.
- Computational ranking requires experimental validation before functional conclusions can be made.

## My contribution

- Workflow engineering and stage-to-stage manifests.
- Structure-preparation orchestration interfaces.
- Batch docking execution interfaces and Vina-output parsing.
- Configurable geometry analysis and candidate-ranking design.
- Data processing, error tracking, synthetic demo design, and test scaffolding.

## Third-party tools

This repository provides orchestration and analysis logic only. It does **not** include or redistribute third-party software.

- [AutoDock Vina](https://vina.scripps.edu/)
- [AutoDockTools / MGLTools](https://ccsb.scripps.edu/mgltools/)
- [PyMOL](https://www.pymol.org/)
- [MDAnalysis](https://www.mdanalysis.org/)

Users provide paths to locally installed external tools through command-line arguments or a future configuration file.

## Docking module

`src/docking/vina_runner.py` implements the project-owned workflow orchestration: shell-free Vina command generation, per-candidate output directories, bounded batch execution, and a structured run-status manifest. `src/docking/parse_vina_results.py` parses `REMARK VINA RESULT` pose records into general `candidate_id`-based tables and candidate-level empirical-affinity summaries.

AutoDock Vina itself remains a third-party executable supplied by the user. The module reports a Vina score as a docking prioritization signal, not as binding free energy or catalytic activity.

## Geometry filtering module

`src/geometry/catalytic_geometry.py` converts a user-defined ligand/catalytic-residue definition into a candidate-level distance metric, optional threshold-based pass/fail label, and normalized geometry proxy score. It preserves unsuccessful selections for auditing instead of dropping candidates.

The distance is a **catalytic geometry proxy** used after docking. It is not a prediction of catalytic efficiency, a transition-state distance, or experimental activity. The public fixture is synthetic and non-biological.

## Candidate prioritization module

`src/ranking/` joins docking and geometry tables by `candidate_id`, preserves unsuccessful runs, normalizes Vina-style affinity with **lower is better**, and derives geometry preference using either a target window, an explicit directional threshold, or a provided score. `config.yaml` supplies metric weights and policy parameters; weights are transparent prioritization choices, not experimentally optimized parameters.

The output table includes normalized metrics, a combined score, rank, and `selection_status`. It is intended for computational candidate prioritization only and does not claim catalytic activity, binding free energy, or experimental outcome.

## Repository layout

- `src/preparation/`: wrappers around externally installed structure-preparation tools.
- `src/docking/`: Vina job specification, execution interface, and output parsing.
- `src/geometry/`: configurable ligand–catalytic-region distance proxy.
- `src/ranking/`: affinity, geometry, and combined prioritization strategies.
- `src/mutation/`: metadata-level candidate-library generation.
- `data/demo/`: synthetic fixtures only.
- `data/RHT/`: release-policy documentation only; no real RHT data are included.
- `docs/`: workflow, limitations, public-release policy, and interview narrative.

## Quick start (skeleton stage)

Create the environment and inspect the command-line interfaces:

```bash
conda env create -f environment.yml
conda activate glycosyltransferase-screening
python scripts/01_generate_variants.py --help
python scripts/04_rank_candidates.py --help
pytest -q
```

`scripts/run_demo.sh` currently validates the repository layout and documents the future demo path. It does not invoke Vina, AlphaFold, MGLTools, PyMOL, or any real RHT data.

## RHT case-study policy

The project is derived from a real RHT glycosyltransferase screening workflow, but this public repository intentionally excludes real RHT sequences, structures, mutation labels, candidate identifiers, docking outputs, and experimental results until data ownership and redistribution permissions are explicitly confirmed. See [data/RHT/README.md](data/RHT/README.md) and [docs/PUBLIC_RELEASE_CHECKLIST.md](docs/PUBLIC_RELEASE_CHECKLIST.md).

## License

The repository skeleton is released under the MIT License. Third-party tools remain subject to their own licenses.
