# Docking migration notes

## Source notebooks → Github modules

| Historical notebook cell | Migrated Github module | Retained workflow logic |
|---|---|---|
| `step3_docking-RHT.ipynb`, cell 0 | `src/docking/vina_runner.py` | Candidate-level output management, batch scheduling, Vina invocation, return-status capture, and rigid docking mode. |
| `step3_docking-RHT.ipynb`, cell 4 | `src/docking/parse_vina_results.py` | Parsing `REMARK VINA RESULT`, selecting the lowest reported empirical affinity, and CSV-ready summaries. |
| `step3_flex_docking-RHT.ipynb`, cells 2 and 4 | `src/docking/vina_runner.py` | Pairing a rigid receptor with an optional flexible receptor, generating a flexible-mode command, and bounded batch execution. |
| `step3_flex_docking-RHT.ipynb`, cell 8 | `src/docking/parse_vina_results.py` | Shared Vina-output parsing; no duplicate rigid/flexible parser is retained. |

## What was deliberately not migrated

- RHT paths, real receptor/ligand files, candidate names, mutation labels, docking boxes, and output directories.
- File-copying cells that staged real PDBQT inputs and generated large per-candidate result trees.
- Temporary console/log analysis and notebook-only exploratory state.
- The RHM-only cell in the flexible-docking notebook.
- `shell=True`, absolute executable paths, and hard-coded worker counts.

## Personal implementation versus external dependencies

**Migrated personal workflow engineering**: safe command construction, batch-job orchestration, candidate IDs, output layout, structured status records, Vina text parsing, and CSV manifests.

**External tools**: AutoDock Vina produces docking poses/scores. AutoDockTools/MGLTools may prepare receptors upstream, but their scripts and source are not copied into this repository. This migration also does not include Vina binaries or any real RHT data.

## Why the public design differs from the notebooks

The historical notebooks were exploratory and contained hard-coded local paths plus project-specific inputs. The public modules separate configuration from code, use `subprocess.run(command_list)` instead of `shell=True`, retain failures in a manifest, and use a general `candidate_id` schema. This supports reproducibility and data governance without claiming that Vina score predicts catalytic activity.
