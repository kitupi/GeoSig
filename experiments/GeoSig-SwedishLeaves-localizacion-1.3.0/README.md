# SwedishLeaves same-origin localization — 1.3.0

English reader edition of `LEEME.md`, `CAMBIOS.md` and `PROTOCOLO.md` (20 November 2026). The original records remain unchanged. Saved outputs are in `resultados_leaves_localizacion/`.

## Fixed evaluation protocol

This experiment evaluates localization and scale recovery without changing GeoSig or repeating class ranking. It uses the same 915 query leaves and phases as the full ranking, with 61 queries per class, fractions 20%, 35%, 55%, and applied factors 1, 0.5, 2: 8,235 conditions.

Each fragment is matched exclusively to its own complete source silhouette. This is a same-origin oracle-reference audit, not source identification in a gallery, class retrieval, or cross-exemplar localization. The 210 historical gallery references participate only in the input audit. The matcher does not receive true phase, fraction or scale. The desired compensating factors are 2, 1 and 0.5 for applied factors 0.5, 1 and 2.

The frozen pure `Matcher37Audit` uses `step=3`, `sg=11`, `margin=4`, `min_samples=12` and the historical nine-scale bank. Grayscale below 128 defines the leaf, converted to white on black with no resize or additional smoothing. Dataset, mask and geometry hashes are checked against the previous experiment.

Only the official Top-1 FFT hypothesis is used. Ground truth does not select or correct predictions. There is no second-hypothesis search or confidence calibration. Complete support is reconstructed using the unchanged GeoSig44 function. Ground truth is the complete original fragment, independent of the estimated hypothesis.

## Metrics and records

- Symmetric nearest-neighbor p95 and mean Chamfer distances, normalized by the source contour bounding-box diagonal. The acceptance cutoff 0.02 is exploratory.
- Strict acceptance additionally requires cyclic start error at most 0.02 of the source perimeter and the expected traversal direction.
- Relative scale error, exact discrete compensation-factor recovery and relative scale error below 10%.
- Summaries by fraction, applied scale and group: all, 900 additional ranking leaves and 15 pilot leaves. These groups are not new confidence-calibration partitions.
- Rates over all conditions and valid conditions. Nonfinite hypotheses count as failures in total-denominator rates. Unexpected technical errors stop execution rather than being relabeled as method failures.

The nine conditions of a leaf are dependent, not nine independent images. Coordinates are scaled, not raster images. Resolution and noise sweeps are not part of this experiment. `preparacion_hoja_s` repeats in nine rows and must not be summed nine times.

`geometria.npz` stores source contours per leaf, ground truth per fraction and predictions per valid condition, without Python objects. CSV keys link these arrays. Other principal outputs are `localizacion.csv`, `resumen.csv`, incremental JSONL, `protocolo.json`, input audits and environment records. Figures can be generated later from stored geometry without running the matcher.

## Changes and historical validation

`localizacion.py` reuses the audited 1.2.0 input adapter but replaces the ranking loop with one source reference per leaf and the Top-1 output from `fft_stage`. It imports unchanged `predict_complete_support`, `symmetric_geometry` and `position_errors` from `geosig44_extremos_completos.py`; it does not call that module's historical experiment runner. Five original engine files are byte-identical to 1.2.0. New output handling writes predictions/truth, incremental records and summaries with explicit denominators. Dependencies and query phases are unchanged.

Preparation checks covered AST syntax, engine hashes, exact historical metric code, 915 unique queries, 8,235 conditions, ZIP and manifest integrity. No GeoSig run, leaf experiment or installation occurred during that preparation. Static checking did not substitute for the subsequent Windows run.

## Independent reproduction

On Windows, `02_ejecutar.bat` reuses prior Python environments without administrator privileges. Only if no suitable environment is available, use `01_instalar.bat` to create one and install the declared requirements. From this directory with dependencies installed:

```powershell
python localizacion.py --data "D:\data\leaves.zip" --out results_localization_new
```

Preserve the original dataset ZIP. Use a new output directory; there is no overwrite or automatic resume. CSV/JSONL are written incrementally, but final NPZ and `resultados_leaves_localizacion.zip` are consolidated at completion. Preserve interrupted output. Runtime cannot be inferred directly from ranking time: there is one reference per leaf but additional geometric measurements. This run neither changes the manuscript nor performs class ranking.
