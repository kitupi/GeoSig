# SwedishLeaves scale-dependent ranking — 1.2.0

English reader edition of `LEEME.md`, `CAMBIOS.md` and `PROTOCOLO.md` (20 November 2026). Original files are unchanged. This edition consolidates the fixed protocol and historical development notes. Saved outputs are in `resultados_leaves_escalas/`.

## Objective and fixed protocol

Measure true-class retention under changes to applied fragment scale, without changing GeoSig. This experiment does not measure position, traversal direction or estimated-scale accuracy.

- Dataset: the same 1,125-image SwedishLeaves ZIP, 15 classes of 75. Its hash is in `baseline/protocolo.json`.
- Gallery: the same 210 references, 14 per class. Queries: the same 915 leaves, 61 per class, importing names and phases without a new draw.
- Fractions: 0.20, 0.35 and 0.55. Applied scales: 1, 0.5 and 2, in that order within each fraction. Coordinates are translated to start at the origin and scaled; images and the gallery are not resized. Neither the true applied scale nor the source perimeter is supplied to the matcher.
- Mask: grayscale below 128 is foreground, converted in memory to white on black. No added smoothing. The largest external contour is extracted. Dataset, mask and geometry hashes are checked against the previous audit. Input errors stop processing without replacing images.
- Engine: unchanged `Matcher37Audit`, pure mode, `step=3`, `sg=11`, `margin=4`, `min_samples=12`; scale bank 0.5, 0.625, 0.75, 0.875, 1, 1.25, 1.5, 1.75, 2; gate threshold `0.004035600939148953`.
- Class scores: maximum FFT score per class; minimum Procrustes residual when the historical gate activates. Identical masks are excluded. FFT-only and selective outputs are both retained.
- Primary budgets: Top-7 and Top-8, with Top-1 secondary. A nonfinite true-class score counts as failure, with the condition retained in the denominator. An input error that aborts a run is not a completed evaluation.

The full design contains 8,235 conditions, 16,470 ranking rows and 247,050 class-score rows. The 15 pilot and 900 additional leaves are summarized separately. Conditions from one leaf are dependent; historical pilot results must not be added again as independent observations. Report favorable and unfavorable results with the same denominator.

## Unit-scale control

The 5,490 scale-1 ranking rows are compared with the archived baseline for rank, Top-1/7/8 outcomes, finite-class counts, gate activation and excluded references. Exact timings and bitwise equality of all floating-point scores are not required. Differences are logged, not automatically corrected. `reproduccion_escala1.json` records the check.

## Implementation changes and historical validation

`ranking_escalas.py` adapts the previous runner by importing the complete protocol, iterating applied scales, recording scale in each row and generating stratified summaries. Package hashes are verified before image processing. The runner also records dependency versions and checks input reproduction before ranking. Query and score logs are incremental, with per-leaf state and estimated time remaining.

`baseline/` contains exact prior records with the repository's LF normalization, including the full ranking, full protocol, input audit and pilot protocol. The five engine files were copied byte-for-byte from 1.1.0 and matched its recorded hashes. No FFT, gate, Procrustes or ranking mathematics changed.

Preparation checks covered Python AST syntax, engine hashes, disjoint 210/915 selection, 61 queries per class, all baseline rows and phases, expected row counts, and static scale-loop/output review. No engine was imported or experiment executed during preparation. See `VALIDACION.json` for that historical check.

## Independent reproduction and outputs

`02_ejecutar.bat` searches for its own environment and then prior pilot/ranking environments; it installs nothing and needs no administrator privileges. `01_instalar.bat` optionally creates a Python 3.12 environment and installs the unchanged requirements. Reusing the previous environment best preserves dependency continuity.

```powershell
python ranking_escalas.py --data "D:\data\leaves.zip" --out results_scales_new
```

Run from this directory with dependencies available. Do not edit source files to change paths: package integrity checks intentionally reject altered files.

Outputs include `ranking.csv`, `puntajes_clases.csv`, `resumen.csv`, `resumen_por_clase.csv`, `consultas.jsonl`, `protocolo.json`, `entorno.json`, `auditoria_entradas.csv`, `errores_entrada.json`, `reproduccion_entradas.json`, `reproduccion_escala1.json`, `inventario.json` and `estado.json`. The final archive is `resultados_leaves_escalas.zip`.

Existing output directories are not overwritten. Automatic resume is not implemented; interrupted runs preserve `consultas.jsonl` and `puntajes_parciales.csv`, while per-leaf state can lag behind written rows. Preserve partial results and use a new output directory for any later rerun. Report control discrepancies rather than retuning or discarding cases. Runtime varies with query length and is descriptive, not a paired benchmark against another method. Noise, deformation and localization are outside this experiment.
