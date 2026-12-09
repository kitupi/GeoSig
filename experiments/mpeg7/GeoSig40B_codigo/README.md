# MPEG-7 polarity correction and paired classification — GeoSig40/40B

English reader edition of `LEEME_GeoSig40.md`, `LEEME_GeoSig40B.md` and `CAMBIOS.md`. Original Spanish records and their historical status statements are preserved unchanged. The completed corrected classification evidence is distributed under `archives/mpeg7/classification/` in the release.

## Why preprocessing was corrected

The earlier GeoSig39 analysis showed some extracted paths following the image frame. The historical `contour` function first created a mask from luminance above 127, then inverted it whenever more than half the pixels were white. That area-based inversion was inappropriate for the predominantly white-silhouette-on-black MPEG-7 archive.

GeoSig40 removed the `mask.mean() > .5` inversion in `motor_corregido/geosig33_registrar_puntajes.py`. It did not change tangent descriptors, FFT, scale hypotheses, lags, Procrustes, rankings or thresholds. The original engine remains in `historico_37D_intacto/` for comparison. Other mathematical modules were byte-identical.

The initial raw audit found 1,400 extractable contours, 271 masks affected by the historical inversion rule, 457 images with white pixels on the image boundary, 72 with multiple white connected components, and 15 with more than 5% of white pixels outside the largest component. Border contact alone is not an error. All 70 class sheets were generated. A two-query smoke run with 980 references passed, but did not establish corrected full-run Recall@35. These are historical preparation/audit observations, not newly executed checks for this release.

## GeoSig40B: the rat-09 exception

The subsequent user audit identified `rat-09.gif` as a dark mouse on white background, unlike the other 1,399 images. Its original GIF SHA-256 is:

`29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102`

The common extractor uses luminance above 127, except when the input bytes match that exact hash, in which case the mask is inverted in memory. No image archive is changed and no foreground-area heuristic is used. A re-encoded copy will not match: review the dataset exception before running classification in that case.

The updated self-check distinguishes 270 erroneous historical inversions from the one rat-09 inversion that the old heuristic happened to correct. `geosig40B_verificar_excepcion.py` was added; mathematical modules and the untouched historical directory were preserved. `geosig40_auditoria.py` remains the raw-image audit and does not normalize rat-09 in its output. All 1,400 images and 70 classes remain included. Multiple-component shapes are not repaired: `cv2.RETR_EXTERNAL` and selection of the largest-area contour are retained.

## Historical tools and reproduction commands

Run from this directory in a Python environment with the historical dependencies. The scripts do not install or check packages. Replace the example dataset path and use new output directories.

```powershell
python geosig40_auditoria.py --data "D:\data\mpeg7.zip" --out audit_new
python geosig40B_verificar_excepcion.py --data "D:\data\mpeg7.zip"
python geosig40_autoprueba.py --data "D:\data\mpeg7.zip"
```

The audit writes `resumen_auditoria.json`, per-GIF `auditoria_1400.csv`, inversion and multiple-component lists, class summaries, a visual overview and 70 class sheets comparing original/historical/corrected masks. Inspect these before any independent rerun. The self-check assumes the recorded archive's inversion counts; a different legitimate dataset edition may differ without implying an algorithmic fault.

The corrected full paired comparison is:

```powershell
python motor_corregido\geosig37d.py --data "D:\data\mpeg7.zip" --out classification_new --report-every 50
```

It preserves 14 references and six query images per class, 980 references, 420 query images, three fractions and three factors, with the original seed and settings and both exact-length and pure grouped FFT engines. A full result must contain 3,780 conditions. `--max-queries 2` is only a smoke-test option and must not be used for a full evaluation. Principal outputs include `resumen_37d.json`, `comparacion_37d.csv` and `advertencias_37d.csv`.

To compare independently reproduced corrected results with the historical archive:

```powershell
python geosig40_comparar_37d.py --historico "GeoSig37D_resultados.zip" --corregido classification_new --out comparison_new
```

The comparator requires 3,780 matching conditions and reports paired retention changes, recovered/lost cases and breakdowns by fraction and factor. A query whose own mask was unchanged can still change rank because reference masks changed.

## Interpretation and preservation

Do not overwrite earlier GeoSig37-D/38/39 records or their ZIPs. The correction does not guarantee the earlier reported Recall@35, and it does not automatically rerun localization or confidence experiments. No new training data or partition changes were introduced. Nine conditions from one query silhouette are dependent, and timings from different machines are not directly comparable without qualification.

`SHA256_MOTORES.txt` lists SHA-256 hashes of unchanged mathematical source files; its Spanish header means “mathematical files, historical and corrected copies identical.” Historical filenames are retained to preserve those integrity checks.
