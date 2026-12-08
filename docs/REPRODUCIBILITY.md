# Reproduction levels

## Saved evidence (no experiments)

The README commands check packaged bytes and rebuild Swedish Leaves figures/tables and the graphical abstract from saved numerical outputs or archived coordinates. `audit_saved_rankings.py` uses the reduced MPEG-7 per-query outcome CSV already in `results/posthoc_2026_11_28/`; it does not require the original classification ZIP.

The full classification CSV is also supplied in `archives/mpeg7/classification/`. Scale and localization CSVs are in the neighboring `scale/` and `localization/` folders. MPEG-7 plots are supplied as archived figures/TikZ; not every MPEG-7 publication table has an automated generator. This package does not claim a one-command rebuild of the entire paper.

## Frozen experiment code (optional, separate action)

The following commands actually execute computations on silhouettes. They are provided for external reproducibility, **not** run during packaging. Obtain the original datasets first, use an explicit absolute path and a fresh output folder, and install the corresponding experiment requirements. Python 3.12.10 was recorded for the author's Windows runs. Requirements specify compatible ranges, while the saved `entorno.json` and configuration JSON files record the environments reported by the historical runs. Those records are not a claim that every listed package version is available from every current package index.

From `experiments/mpeg7/GeoSig40B_codigo`:

```text
python motor_corregido/geosig37d.py --data PATH_TO_MPEG7_ZIP --out NEW_CLASSIFICATION_OUTPUT --report-every 50
```

From `experiments/mpeg7/GeoSig42_codigo`:

```text
python geosig42_escalas.py --data PATH_TO_MPEG7_ZIP --out NEW_SCALE_OUTPUT --max-images 0 --report-every 50
```

From `experiments/mpeg7/GeoSig44_codigo`:

```text
python geosig44_extremos_completos.py --data PATH_TO_MPEG7_ZIP --out NEW_LOCALIZATION_OUTPUT
```

The GeoSig44 runner reconstructs and evaluates **archived hypotheses**; it is not a fresh end-to-end gallery search. Its historical input CSVs and fixed truth arrays are intentionally retained under `datos/`.

From the respective Swedish Leaves experiment directory:

```text
python ranking_completo.py --data PATH_TO_LEAVES_ZIP --out NEW_RANKING_OUTPUT
python ranking_escalas.py --data PATH_TO_LEAVES_ZIP --out NEW_SCALE_OUTPUT
python localizacion.py --data PATH_TO_LEAVES_ZIP --out NEW_LOCALIZATION_OUTPUT
```

Each command belongs to its own directory (ranking-1.1.0, escalas-1.2.0, localizacion-1.3.0). The pilot is archived to preserve the original 15 queries and phases; it need not be rerun. Baseline files needed by later runners are included.

## Protocol interpretation

- MPEG-7: 70 classes, 980 gallery images and 420 disjoint query images. Classification uses 20/35/55% fragments and applied coordinate factors 0.5/1/2 (3,780 conditions); retention budget 35 classes.
- Scale sensitivity: nine applied factors and 11,340 conditions; a fixed internal bank of nine scale hypotheses. This is not arbitrary scale invariance.
- MPEG-7 localization: 3,780 conditions, 3,779 valid archived hypotheses; acceptance denominator is explicitly recorded. The source silhouette is the sole reference.
- Swedish Leaves: 15 classes, 210 gallery images and 915 disjoint query images. Unit-scale ranking has 2,745 conditions; scale ranking and localization each have 8,235. Each ranking condition has FFT and selective rows. Budget 7 or 8 classes is reported explicitly.
- Localization acceptance is exploratory normalized symmetric p95 <= 0.02; strict acceptance additionally checks position and direction. This is not open-world localization.
- The selective threshold is frozen at 0.004035600939148953, historically calibrated. No new thresholds, splits or matching trials were introduced while packaging.
- Repeated fragments and scales from one image are dependent. Fixed-gallery intervals do not establish performance over new gallery splits or resolve near-duplicate shapes.
