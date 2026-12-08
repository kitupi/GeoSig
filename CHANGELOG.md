# Package change log

## 1.0.0-rc1 — 2026-12-07

- Assembled frozen MPEG-7 code from the original GeoSig40B, GeoSig42 and GeoSig44 archives, with saved results and historical auxiliary inputs.
- Copied Swedish Leaves experiments and publication scripts from GeoSig-Paper commit `b19f4dad9aa8165897d52f4f843d97b16bd96e50`; restored result archives uploaded by the author.
- Preserved engine and experiment-runner bytes; no mathematical, polarity, ranking, scale or localization code changed. No matcher or experiment executed in this packaging task.
- Added an English entry point, protocol/output map, citation metadata, analysis requirements, checksum validation and publication instructions.
- Historical instructions record the state at their original creation and can contain then-pending tasks; use the root documentation for current release status.
- Package checks are static and saved-result checks, not a new experiment. See `docs/VALIDATION.json` for the observed checks.
- Final license, repository upload and Zenodo DOI are not implied by this release-candidate archive.
