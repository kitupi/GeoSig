# GeoSig44 — complete-support endpoint reconstruction

English reader edition of `LEEME_GeoSig44.md` and `CAMBIOS.md`, version 44.0.0, 15 November 2026. Originals remain unchanged. Preparation-time statements about pending execution are historical; completed evidence is distributed under `archives/mpeg7/localization/`.

## Motivation

GeoSig43 compared a fixed complete ground-truth fragment with the matcher's endpoint-trimmed prediction. It reported 1,890/3,779 p95 successes (50.01%), 3,435/3,779 Chamfer successes (90.90%) and 1,754/3,779 strict oriented successes (46.41%). The 1,517 cases that lost p95 acceptance relative to GeoSig41 retained the correct scale and passed Chamfer. GeoSig43 changed the truth reference, endpoint coverage and metric sampling together. GeoSig44 keeps its fixed truth and measurement functions while comparing trimmed and reconstructed complete predictions for the same query.

These are historical diagnostic figures, not the final GeoSig44 rates. The reconstruction was specified before observing the new outcomes.

## Reconstruction and implementation changes

The matcher resamples the query according to its estimated scale and removes four samples at each end. For interior lag `l`, margin `b`, interior length `m` and reference length `N`, complete support uses oriented reference indices `(l-b+k) mod N`, for `k=0,...,m+2b-1`. Reverse traversal reverses the reference before indexing. The same procedure applies to Top-1 and the alternative.

`predict_complete_support` receives only the reference, isolated query coordinates, estimated scale, lag, direction and matcher settings. True generation phase, fraction and scale are used outside this predictor for experiment reconstruction and evaluation. The interior must exactly match the earlier prediction. Resampling uses `step/estimated_scale`; extending discrete indices retains the matcher's original discretization error. Predictions spanning more than one reference turn are flagged (`excede_una_vuelta`) and retained rather than dropped.

`geosig44_extremos_completos.py` derives from the prior GeoSig43 runner. Its `reconstruct_hypothesis` builds the query and calls the predictor before attaching ground truth for evaluation; `load_fixed_truth` loads archived NPZ arrays with `allow_pickle=False`. `run` checks reconstructed versus archived truth, reproduces trimmed metrics and writes both definitions. `symmetric_geometry` retains the prior measurements; `position_errors` receives the complete-support start. `comparison` reports paired changes and clustered intervals. `plot_samples` overlays trimmed Top-1 with complete hypotheses.

Inherited `geosig33_registrar_puntajes.py` and `geosig34b.py`, the GeoSig41/43 code under `motor_historico`, and archived inputs under `datos` are byte-identical copies. The GeoSig40B polarity correction remains in place. `pruebas/verificar_codigo.py` contains eleven integrity/reconstruction/synthetic-execution checks. `SHA256_ARCHIVOS.txt` records historical package hashes; added English documentation does not change files listed there.

## Controls and metrics

1. Original dataset hash, archived settings, filenames, partitions, conditions and validity.
2. Reproduction of corrected GeoSig39 direct error and GeoSig41 p95.
3. Reconstructed truth matches the GeoSig43 NPZ within absolute tolerance 1e-9; archived arrays are used as common ground truth.
4. Reproduction of all GeoSig43 trimmed Top-1 distances/coverage and the alternative p95.
5. Paired predictions against identical truth, nominal metric spacing 0.5 pixels and exploratory normalized p95 cutoff 0.02.
6. Confidence AUC and coverage with the same image split and quantile rule; correlation gaps are archived values.
7. Image-clustered bootstrap of the difference in successes, 1,000 iterations, seed 44044.

Start error uses the nearest index on the resampled contour, updated to the extended start. Traversal direction remains the historical hypothesis. Distances use the extracted contour's bounding-box diagonal, not the GIF canvas diagonal. Best-of-two is retrospective and uses truth to measure a selection opportunity, not an automatic decision rule. Conditions from one source image are dependent. This localization analysis does not change Recall@35.

## Independent reproduction

Use the original MPEG-7 ZIP and a new output directory. Archived hypotheses, GeoSig41/43 CSVs and fixed-truth NPZ are supplied. From this directory, with dependencies installed as needed:

```powershell
python -m pip install -r requirements.txt
python pruebas/verificar_codigo.py
python geosig44_extremos_completos.py --data "D:\data\mpeg7.zip" --out localization_pilot_new --max-images 12
python geosig44_extremos_completos.py --data "D:\data\mpeg7.zip" --out localization_full_new
```

The full design contains 420 silhouettes, three fractions and three factors: 3,780 conditions, 3,779 historically valid hypotheses. Progress is printed every 300 conditions. Nonempty output directories are preserved; after interruption use a different output name.

## Outputs and historical validation

Outputs include `localizacion_GeoSig44.csv` (complete and GeoSig43-suffixed trimmed metrics, original/complete lags, sample counts and paired outcomes), `comparacion_GeoSig43_44.csv`, `fragmentos_verdaderos_fijos.npz`, condition and device-group summaries, `auc_confianza.csv`, `cobertura_confianza.csv`, `intervalos_agrupados.csv`, coverage/gap plots, diagnostic sample figures, and `configuracion_GeoSig44.json` with settings, environment and hashes. Diagnostic figures are deliberately selected examples, not representative performance estimates.

Historical preparation passed eleven checks, including reverse traversal, circular wrap, zero margin, more-than-one-turn hypotheses, independence from truth, input integrity and synthetic execution producing CSV/NPZ/figures. CLI help, syntax and ZIP integrity were checked. Fixed truth contained 1,260 arrays (420 images times three fractions) whose endpoints were compared with the received CSV. The real full run was still pending at that stage; none of these tests was repeated while adding the English guide.

White pixels above 127 define MPEG-7 foreground. Only the exact original rat-09 GIF hash `29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102` triggers in-memory inversion. Foreground proportion never determines polarity, and dataset bytes remain unchanged.
