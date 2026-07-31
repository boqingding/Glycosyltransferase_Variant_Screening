# Workflow

```text
User-defined mutation candidates
        ↓
Structure preparation
  - optional alignment wrapper
  - PDB → PDBQT receptor preparation wrapper
  - optional rigid / flexible receptor preparation
        ↓
Docking execution
  - shell-free AutoDock Vina command generation
  - batch execution and per-candidate run manifest
        ↓
Result parsing
  - pose-level `REMARK VINA RESULT` parsing
  - candidate-level empirical-affinity summary
        ↓
Geometry filtering
  - ligand–catalytic-region distance calculation
  - case-specific catalytic geometry proxy score and pass/fail
        ↓
Candidate ranking
  - lower-is-better affinity normalization
  - target-window / explicit-threshold geometry scoring
  - configuration-driven weighted prioritization
```

Every stage emits or consumes a manifest with candidate ID, input/output reference, status, and error message. Docking output is followed by geometry filtering and candidate ranking; all are computational prioritization signals. Failed docking/geometry records remain in the final table with a `selection_status` rather than being silently discarded. The geometry module is not a catalytic-efficiency, transition-state, or experimental-activity predictor. AutoDock Vina remains a user-installed external dependency. The initial public version uses synthetic data only.
