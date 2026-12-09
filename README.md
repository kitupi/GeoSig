# GeoSig

Reproducibility package for **GeoSig: Training-Free Class Shortlisting and Geometric Hypotheses from Partial Silhouette Contours**, José Amado Abraham (Independent Researcher, Argentina).

GeoSig ranks candidate classes from an isolated open contour and produces geometric hypotheses. The archived evaluations cover MPEG-7 CE-Shape-1 and Swedish Leaves. Class retrieval uses different gallery and query images; the localization audits supply the originating silhouette as the sole reference. These are different tasks.

**Version 1.0.0** is the first reproducibility-package release, prepared on 9 December 2026 from the frozen release candidate. It does not introduce algorithm changes or new experimental results and does not imply journal acceptance. The original GeoSig code and associated documentation are licensed under MIT (see LICENSE and RIGHTS.md). Version 1.0.0 is archived on Zenodo: [10.5281/zenodo.25025183](https://doi.org/10.5281/zenodo.25025183). Cite this version-specific DOI for the evidence used in the paper. The concept DOI [10.5281/zenodo.25025182](https://doi.org/10.5281/zenodo.25025182) groups all versions. Subsequent documentation commits do not change the frozen v1.0.0 archive.

## Documentation language

Start with the [English documentation guide](docs/ENGLISH_DOCUMENTATION.md). English reader editions cover every archived experiment, and the [output glossary](docs/OUTPUT_GLOSSARY.md) explains historical field names. Original Spanish development records are retained for traceability; frozen code and data interfaces are unchanged.

## Start with saved results

No silhouette dataset is needed to inspect the CSV results or rebuild the Swedish Leaves tables and figures. No matcher is executed by these commands:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
.\.venv\Scripts\python.exe scripts/verify_package.py
.\.venv\Scripts\python.exe scripts/build_swedish_leaves.py
.\.venv\Scripts\python.exe scripts/build_swedish_leaves_extensions.py
.\.venv\Scripts\python.exe scripts/build_graphical_abstract.py
```

On Linux/macOS use `python3` and `.venv/bin/python`. The scripts write generated outputs under `manuscript/` and `results/`; run them in a disposable working copy when preserving the exact packaged checksums matters. Verify the package **before** regenerating outputs.

Optional statistical reanalysis of saved scores (10,000 bootstrap samples; no matching):

```powershell
.\.venv\Scripts\python.exe scripts/audit_saved_rankings.py
```

Source-image clustering respects repeated fragment/scale conditions. The intervals are conditional on the fixed gallery and exploratory, not tests of equivalence.

## Contents

| Location | Purpose |
| --- | --- |
| `experiments/mpeg7/` | Frozen historical code and required archived localization inputs |
| `archives/mpeg7/` | Saved classification, scale and localization results |
| `experiments/GeoSig-SwedishLeaves-*/` | Frozen runners, engines, baseline manifests and saved results |
| `scripts/` | Figure/table generation, saved-result statistics and package integrity check |
| `results/` | Derived summaries and provenance |
| `manuscript/figures/`, `manuscript/tables/` | Publication assets, not the manuscript draft |
| `docs/REPRODUCIBILITY.md` | Protocols, commands and dataset handling |
| `docs/ARTIFACT_MAP.md` | Mapping of evidence to outputs |
| `SHA256SUMS.json` | Checksums of all other package files |

Internal experiment numbers identify the historical files used to obtain the evidence; they are not competing public GeoSig products. Historical Spanish instructions and recorded machine paths are preserved for traceability. Use explicit `--data` and new `--out` paths on your computer.

`scripts/build_real_examples.py` is an **optional historical replay** that executes a matcher query and needs the original MPEG-7 dataset. It is not part of the saved-results-only workflow above. The resulting TikZ coordinates are already included.

## Data, rights and citation

Original silhouette image archives and third-party papers are not included. Archived numerical measurements and derived geometry are provided for auditing the reported results; their inclusion does not relicense the source datasets. See `docs/DATASETS.md` and `RIGHTS.md`.

Citation metadata is in `CITATION.cff`. For archival status and the version DOI, consult the GitHub release page and its linked Zenodo record once available. Contact: jaa@fi.unju.edu.ar.
