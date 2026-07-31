# Docking strategy

Rigid receptor docking supports consistent first-pass comparisons. Flexible receptor docking optionally permits a user-defined, limited set of receptor side chains. Both use externally installed AutoDock Vina and require user-authorized PDBQT inputs.

The repository will parse Vina's reported empirical affinity for prioritization. This value is not presented as a measured binding free energy, catalytic efficiency, or experimental activity. Flexible receptor selection, docking box, search parameters, and ranking thresholds must be stored in case-specific configuration, not hard-coded in the pipeline.
