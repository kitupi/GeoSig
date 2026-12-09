# Real-contour figure provenance — version 1.0, 16 November 2026

English reader edition of the historical record preserved byte-for-byte as [README.es.md](README.es.md). Statements about figure generation describe that historical work; no matcher was rerun for this documentation update.

The figures show real silhouette contours. Plot background color is an editorial choice, not a segmentation-polarity change. MPEG-7 extraction uses white pixels above 127, with inversion only for the verified original rat-09 hash. Dataset bytes remain unchanged.

## Provenance and selection

- Retrieval example: Bone-18.gif, fraction 0.35, applied factor 1, with the disjoint 980-image gallery. Historically, this single query was reconstructed using the corrected grouped matcher. Bone ranked first and Bone-10.gif was the leading gallery exemplar.
- Class rank, gate activation and FFT gap matched the saved classification row (gap absolute tolerance 1e-12). The full class list was reconstructed because the original archive did not preserve all 70 names. Historical identity of every ranked position is not claimed.
- `shortlist_Bone18.csv` contains the 70 ranked classes and 35 retained ones. Numbered figure cells are ranks, not class identifiers.
- Localization examples: Bone-18.gif and device0-9.gif, fraction 0.35, factor 1. They use archived GeoSig44 lags, traversal directions and complete lengths without repeating search. Truth was checked against the NPZ and p95 recalculated to verify the two examples.
- The deliberate choice of a success and an ambiguity is illustrative, not a representative sample or new performance estimate. Localization uses the source silhouette, not a different exemplar.
- Panels are normalized independently for readability. Export removes only collinear vertices and rounds normalized coordinates to five decimal places. Metrics precede rounding.
- `provenance.json` records historical rows, settings, data and engine hashes.

## Optional historical replay

The vector TikZ files are already included and compile without Python or the source dataset. `scripts/build_real_examples.py` is optional and DOES execute a matcher query, unlike the saved-results-only scripts listed in the root README.

Dependencies: Python, NumPy, SciPy, OpenCV, Pillow and Matplotlib. Supply the corrected GeoSig40B engine copied into GeoSig42, original MPEG-7 ZIP, classification ZIP and extracted complete GeoSig44 outputs. Their hashes are in provenance.json. From the repository root:

```bash
python scripts/build_real_examples.py --data /path/mpeg7.zip --motor /path/GeoSig42_codigo/motor_corregido --classification /path/GeoSig40B_clasificacion.zip --localization /path/GeoSig44_completo --root .
```

The script writes two `*_paths.tex` files, PNG previews, CSV and JSON. It does not download or modify source archives. The historical note about packages not yet being deposited describes its original date: engines and archived results are now included in the release; original dataset images remain external. See docs/ARTIFACT_MAP.md for current locations. Rebuilding can change output hashes; verify the release first and use a disposable working copy.
