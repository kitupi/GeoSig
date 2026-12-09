# GeoSig42 — scale sensitivity with frozen GeoSig40B engines

English reader edition of `LEEME_GeoSig42.md` and `VALIDACION_INTERNA.md`. Historical originals are unchanged. Completed evidence is under `archives/mpeg7/scale/`; preparation-time “pending” statements in the originals refer to their historical date.

## Question and two evaluation tasks

Test factors not used as query conditions in GeoSig40B (0.7, 0.85, 1.3, 1.7), alongside the original 0.5, 1, 2 factors and out-of-range controls 0.3 and 3. The internal hypothesis bank is not expanded: 0.5, 0.625, 0.75, 0.875, 1, 1.25, 1.5, 1.75, 2.

Class shortlisting uses 980 references (14 per class), 420 disjoint query images (six per class), seed 20261019, and the historical FFT/Procrustes selector threshold. It reports FFT and selective Recall@35. This task does not define an unambiguous ground-truth scale between different exemplars of a class.

The separate oracle scale audit matches each fragment only to its own original silhouette. `factor_aplicado` is the applied query factor, `inverso_ideal` is its reciprocal, and `escala_oraculo` is the estimated compensation. Relative error is `abs(escala_oraculo/inverso_ideal - 1)`. Applied factor 1.3 requires compensation about 0.76923, absent from the bank, so relative error is appropriate rather than exact equality. Factors 0.3 and 3 require approximately 3.3333 and 0.3333, outside the bank. This does not test localization across different exemplars.

## Independent reproduction

Use a new directory/output and the original MPEG-7 ZIP (70 classes, 20 GIFs per class). Install requirements only if needed in your own environment. From this directory:

```powershell
python -m pip install -r requirements.txt
python geosig42_escalas.py --data "D:\data\mpeg7.zip" --out scale_smoke_new --max-images 1 --fractions 0.35 --test-scales 1.3 --report-every 1
python geosig42_escalas.py --data "D:\data\mpeg7.zip" --out scale_pilot_new
python geosig42_escalas.py --data "D:\data\mpeg7.zip" --out scale_full_new --max-images 0 --report-every 50
```

The default pilot has 12 query images, three fractions and nine factors: 324 conditions per protocol, still using the full 980-reference gallery. The full design has 11,340 conditions per protocol. `--mode oracle` runs only the faster same-origin scale task. Historical instructions called for inspecting the pilot before a full run; pilot figures are labeled PILOTO and must not be presented as full evaluation evidence.

## Outputs and integrity

- `casos_GeoSig42.csv`: conditions, scale estimates/errors, class ranks, gate, times and validity.
- `resumen_por_condicion.csv`: fraction-by-factor summaries, median scale error and Recall@35.
- `resumen_GeoSig42.json`: totals and pilot status for fewer than 420 images.
- `configuracion_GeoSig42.json`: seed, dataset hash, Python/dependencies and settings.
- `figuras/escala_error_relativo.png` and `figuras/recall35_por_escala.png`: data-derived plots.

The six `motor_corregido/*.py` files are byte-identical copies from the corrected GeoSig40B package. Preprocessing, contour extraction, mathematics and the hash-specific rat-09 exception are unchanged. `SHA256_MOTOR_GeoSig40B.txt` records their hashes; its header means “copied from GeoSig40B_codigo.zip / motor_corregido, without editing.” Earlier archives remain untouched.

## Historical preparation validation

The new runner orchestrated applied factors and CSV/JSON/plots without modifying the engines. Preparation smoke checks completed a single 35%/1.3 condition in both modes and 27 conditions for one image across all fractions/factors. Plots were marked as pilot. A nine-condition oracle check at factors 0.5, 1 and 2 matched independent corrected GeoSig38 records for Bone-18.gif in scale and lag; the maximum FFT-score difference was 3.34e-16.

The independent historical GeoSig38 archive contained 3,779 valid conditions and 3,611 exact scale selections (95.5544%). This figure concerns on-bank factors and the source silhouette, not a prediction of off-bank GeoSig42 performance. At the preparation stage, neither the 12-image pilot nor the 420-image full run had yet been executed. These checks are historical and were not repeated for this release documentation.

## Interpretation

All conditions derived from an image are dependent. The historical threshold was informed by earlier experiments, so this is not an untouched post-selection holdout. Same-origin scale accuracy is not cross-exemplar correspondence accuracy. The bounded bank limits compensation outside its range; results must not be called arbitrary scale invariance. Python/library changes can affect timings and near-tie decisions.
