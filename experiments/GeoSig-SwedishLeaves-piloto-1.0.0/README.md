# SwedishLeaves ranking pilot — 1.0.0

English reader edition of `LEEME.md` and `CAMBIOS.md` (19 November 2026). Those historical Spanish originals are preserved unchanged. Preparation-time statements below are historical; completed outputs are supplied in `resultados_leaves_piloto/`.

## Purpose and protocol

This pilot adapts input handling to SwedishLeaves without changing the GeoSig engines. The ZIP is read directly; image names such as `01_039bw.jpg`, including names in subdirectories, determine the class from their numeric prefix. The adapter requires 15 classes with at least 15 images each.

Seed `20261019` selects 14 references per class (210 total) and one different query per class (15 total). Each query generates 20%, 35% and 55% perimeter fragments at applied scale 1: 45 conditions and 90 ranking records, for FFT-only and selective ranking. The historical internal scale search remains active; the true scale is not supplied to the matcher. Localization is not evaluated. This small pilot is not a comprehensive dataset evaluation or an experimental demonstration of scale invariance.

Both Top-7 and Top-8 are predefined: they remove 53.33% and 46.67% of the 15 classes, respectively. Top-1 is also recorded. A nonfinite true-class score is not counted as success. References with a foreground mask identical to the query are excluded.

## Input handling and frozen parameters

Grayscale values below 128 define the dark leaf. The mask is converted in memory to white foreground on black, without resizing or additional smoothing; an in-memory PNG bridges the historical extractor. The largest external contour is retained. The 225 selected images are audited for components, border contact, threshold sensitivity and hashes; this is not an audit of all dataset images. Input errors stop the run without substituting another leaf.

The five `motor/*.py` files were copied byte-for-byte from the historical comparison engine. Settings remain `step=3`, `sg=11`, `margin=4`, `min_samples=12`, the historical nine-scale bank, pure grouped mode and selector threshold `0.004035600939148953`. The adapter changes class aggregation to 15 classes, not the engine mathematics.

## Independent reproduction

Use Python 3.12. On Windows, `01_instalar.bat` creates the local environment and installs `requirements.txt`; `02_ejecutar.bat` runs the pilot. Administrator privileges are unnecessary. The archived default dataset path is the original researcher's Windows path. For another installation, supply the dataset explicitly:

```powershell
python piloto.py --data "D:\data\leaves.zip" --out results_pilot_new
```

Run from this experiment directory with its dependencies installed. Do not modify the ZIP or edit the frozen source to change paths.

## Outputs and historical validation

Outputs include `resumen.csv`, `ranking.csv`, `puntajes_clases.csv`, incremental `consultas.jsonl`, `auditoria_entradas.csv`, `inventario.json`, `protocolo.json` and `estado.json`. The runner also creates `resultados_leaves_piloto.zip`. Existing result directories are not overwritten; use a new `--out` value. Automatic resumption is not implemented.

Preparation checks covered Python syntax and byte-identical engine copies; no classifier or performance experiment was executed during that packaging step. Dependencies were not pinned to exact historical versions. Recorded times have no warm-up and are descriptive, not a comparative speed benchmark. One query per class limits inference, and the three fragments from one leaf are dependent observations.
