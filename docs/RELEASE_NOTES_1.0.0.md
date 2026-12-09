# GeoSig v1.0.0 — Reproducibility package

First archived release supporting **GeoSig: Training-Free Class Shortlisting and Geometric Hypotheses from Partial Silhouette Contours**, by José Amado Abraham (Independent Researcher, Argentina).

## Included
- Frozen historical GeoSig code and experiment runners.
- Saved MPEG-7 CE-Shape-1 and SwedishLeaves ranking, scale and localization results.
- Dataset manifests, protocols, provenance and file checksums.
- English experiment guides and an English glossary of archived output fields; original Spanish development records retained for traceability.
- Scripts for rebuilding SwedishLeaves tables and figures, a graphical abstract, and statistical summaries from saved results.

Class retrieval uses image-disjoint galleries and queries. Localization is evaluated separately with the originating silhouette as the sole reference. The package does not assert a matched external benchmark.

## Changes from the release candidate
Metadata and publication documentation only. No matching code, numerical result or figure changed; no experiment was rerun. Historical experiment identifiers are preserved for traceability.

## License and datasets
Original GeoSig software and associated documentation: MIT. Original silhouette image archives and third-party papers are not included. Archived numerical measurements and derived geometry do not relicense their source datasets; see RIGHTS.md and docs/DATASETS.md.

## Citation and verification
Citation metadata is supplied in CITATION.cff. After Zenodo finishes processing, use the DOI shown in its record for this version. Journal acceptance is not implied by this software release.

The standard-library command `python scripts/verify_package.py` checks packaged file hashes without running GeoSig. Verify before regenerating outputs. See README.md for the saved-results workflow.
