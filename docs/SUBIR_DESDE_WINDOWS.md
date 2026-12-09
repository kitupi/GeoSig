# Preparing the public release from Windows

The historical filename is retained; the current instructions are in English. Use the local clone of kitupi/GeoSig, not the separate GeoSig-Paper manuscript repository. The original author uses the GeoSig directory inside ComputerVision.

1. Extract the metadata/documentation update into the public clone, preserving paths and replacing included files. Do not delete .git.
2. Run `git remote get-url origin` and verify kitupi/GeoSig.
3. Optional integrity check: `py -3.12 scripts/verify_package.py`. It uses the standard library, installs nothing and does not run GeoSig. Verify before regenerating outputs. Local text line-ending conversion may change byte hashes; the manifest describes packaged file bytes.
4. Stage the documentation and SHA256SUMS.json, review `git --no-pager diff --cached --stat`, commit and push to main.
5. Create the release following docs/ZENODO.md; copy docs/RELEASE_NOTES_1.0.0.md as its description.

The release tag must point to the commit containing the English documentation. If a tag already exists, inspect its target before publishing rather than assuming it follows main. Do not move a published tag. If the publication date changes, update date-released in CITATION.cff and refresh its hash before publication. Never invent a DOI.
