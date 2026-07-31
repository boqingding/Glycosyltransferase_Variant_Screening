# Ranking migration notes

## Historical notebook logic

The historical step-6 workflow read a docking-affinity CSV and a geometry-distance CSV, sorted each metric, took the intersection of the two fixed Top-N lists, and wrote a final candidate table sorted by affinity.

This was useful exploratory logic, but a fixed Top-20 intersection is not a generally valid scientific ranking policy: it hard-codes the candidate count, hides failed records, and does not make metric direction or trade-offs explicit.

## Github module mapping

| Historical concept | Public module | Engineering change |
|---|---|---|
| Read affinity CSV | `rank_candidates.py` | Accept a schema-defined docking table with `candidate_id`, affinity, and docking status. |
| Sort affinity from low to high | `normalization.py` | Explicit `lower_is_better=True` normalization for Vina-style empirical scores. |
| Sort geometry distance | `scoring.py` | Geometry uses an explicit target window or explicit threshold operator; it never assumes shorter distance is always better. |
| Intersect fixed Top-20 lists | `rank_candidates.py` | Replace with configuration-driven eligibility and weighted combined scoring. A future Top-N policy can be configured explicitly, not hidden in code. |
| Save final CSV | `scripts/04_rank_candidates.py` | Preserve raw statuses, normalized metrics, combined score, rank, and `selection_status`. |

## Configuration-driven design

`config.yaml` supplies the affinity/geometry weights, input columns, accepted success statuses, and geometry policy. The default synthetic demo uses `weights.affinity: 0.6` and `weights.geometry: 0.4` only as a transparent example; they are not experimentally optimized values.

Supported geometry policies:

- `target_window`: distance values inside a specified interval receive full preference; values outside may decay with a configured tolerance.
- `threshold`: an explicit `less_equal` or `greater_equal` operator defines pass direction.
- `provided_score`: normalizes an already supplied geometry preference score.

## Scientific boundary

The output is a **candidate prioritization** table. It combines computational docking and structural-geometry signals for transparent triage. It is not a prediction of binding free energy, catalytic activity, or experimental result, and it does not replace experimental validation.
