# First release and DOI — 2026-12-09

Repository: https://github.com/kitupi/GeoSig
Tag: `v1.0.0`; metadata version: `1.0.0`.

The account owner confirmed the GitHub integration is ON. CITATION.cff supplies title, sole author, affiliation, abstract, version, date, keywords and MIT license. No .zenodo.json is needed; no DOI or ORCID is invented.

1. Commit and push the release metadata and refreshed SHA256SUMS.json.
2. Create a GitHub release from that commit on main with new tag v1.0.0. Title: GeoSig v1.0.0 — Reproducibility package. Copy docs/RELEASE_NOTES_1.0.0.md into its description. This is the stable package release, not a prerelease. No additional ZIP attachment is required for GitHub source archiving.
3. Publish the release and wait for Zenodo ingestion. Check the recorded title, creator, affiliation, version and license, and verify the archived tag.
4. Copy the version-specific DOI for the manuscript and citation metadata. Distinguish it from the concept DOI that groups versions. Do not move or overwrite the published tag; later changes belong in a new commit/version.
5. A DOI added to CITATION.cff afterward changes its hash; update SHA256SUMS.json in the same later commit. It is normal that the frozen first archive cannot contain its as-yet-unassigned DOI.

Official guidance consulted:
- https://help.zenodo.org/docs/vcs/describe-software/citation-file/
- https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/

Release publication and DOI issuance are not asserted by the preparation of these files.
