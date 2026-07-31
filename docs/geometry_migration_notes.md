# Geometry migration notes

## Historical notebook logic → public module

The RHT geometry notebook performed four workflow steps: it loaded each docking-derived complex, selected a ligand atom, selected Cα atoms from a predefined catalytic-residue region, calculated an Euclidean distance to that region's center of mass, and wrote valid/skipped candidate tables.

| Historical workflow component | Public implementation | Reason for refactoring |
|---|---|---|
| Iterate over candidate complex files | `scripts/03_geometry_filter.py` plus CSV manifest | Candidate/structure references are explicit and errors remain traceable. |
| Ligand atom selection | `AtomSelector` / `GeometryDefinition.ligand` | The ligand residue/atom is config-defined; no real ligand name or atom index is embedded. |
| Catalytic-residue Cα selection over a residue range | `AtomSelector` / `GeometryDefinition.catalytic` | Residue IDs or inclusive ranges are case-specific configuration, not global rules. |
| Center-of-mass-style distance calculation | `evaluate_catalytic_geometry(..., method="atom_to_centroid")` | A transparent centroid proxy replaces hard-coded notebook variables. |
| Valid/skipped CSV tables | `summarize_geometry_results()` | Every candidate carries an evaluated, selection-not-found, or other status for downstream ranking. |

## Personal implementation

The migrated personal workflow engineering is the coordinate-selection contract, candidate-level status preservation, distance/threshold policy, geometry-proxy scoring, manifest-compatible output, and tests using artificial fixtures.

## Third-party boundaries

The historical notebook used **MDAnalysis** for complex parsing, selection syntax, and coordinate handling. The public first implementation uses a small standard-library PDB/PDBQT parser so the synthetic demo is portable; it neither copies MDAnalysis nor depends on it to run. MDAnalysis may later be offered as an optional adapter for richer selection syntax.

This module also does not include AutoDock Vina, AutoDockTools/MGLTools, PyMOL, real RHT complexes, ligand coordinates, residue definitions, or candidate results.

## Scientific boundary

The output distance and `geometry_proxy_score` are a **catalytic geometry proxy** for computational prioritization after docking. They are not catalytic-efficiency predictions, transition-state distances, or experimental activity measurements. Any candidate ranking still requires independent validation.
