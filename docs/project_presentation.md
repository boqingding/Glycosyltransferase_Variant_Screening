# Project presentation outline

## Background

Glycosyltransferase variant spaces are too large to evaluate exhaustively. This project organizes a structure-guided computational triage workflow before downstream validation.

## Workflow

Predefined candidates are prepared as docking-ready systems, evaluated with rigid or limited-flexible receptor docking, parsed into standardized score tables, filtered using a case-specific catalytic geometry proxy, and ranked transparently.

## Contribution and boundary

My contribution is the workflow engineering: manifests, external-tool wrappers, batch-execution interfaces, score parsing, geometry analysis, and ranking design. AutoDock Vina, AutoDockTools/MGLTools, PyMOL, and MDAnalysis remain external tools.

The output is computational prioritization. It does not claim improved enzyme activity, experimental validation, or a complete MD validation loop.
