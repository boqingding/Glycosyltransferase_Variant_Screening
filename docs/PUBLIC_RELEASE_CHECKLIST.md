# Public release checklist

- [ ] Confirm ownership and redistribution permission for every non-demo file.
- [ ] Remove real RHT sequences, structures, mutation labels, candidate IDs, and internal identifiers unless explicitly approved.
- [ ] Remove full PDB/PDBQT collections, poses, complexes, logs, and raw docking runs.
- [ ] Verify that no source code contains `/home/qdby123`, cluster paths, credentials, or private tool paths.
- [ ] Confirm that third-party software is referenced, not copied or redistributed.
- [ ] Use only synthetic or explicitly licensed fixtures in `data/demo/`.
- [ ] State that Vina affinity and geometry filtering are prioritization signals, not activity or experimental evidence.
- [ ] Run tests from a clean environment before public release.
