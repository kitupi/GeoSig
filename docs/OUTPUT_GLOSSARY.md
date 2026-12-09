# English glossary for archived result fields

Historical CSV/JSON keys and filenames remain unchanged because scripts and recorded hashes depend on them. These mappings explain the principal outputs without renaming fields. Numeric values, missing values, booleans and denominators remain as stored. See each experiment's English README for task definitions.

| Archived name or pattern | English meaning |
| --- | --- |
| `imagen`, `image`, `consulta` | Source-image/query identifier; the row schema determines whether it identifies a file or a condition |
| `imagen_id`, `image_id` | Source-image identifier |
| `numero` | Sequential record number |
| `clase`, `clase_verdadera` | Source class / true class |
| `grupo`, `conjunto` | Reporting group or partition, such as pilot/additional leaves or localization calibration/evaluation |
| `fraccion`, `fraction` | Source-perimeter fraction observed |
| `factor`, `factor_aplicado`, `scale` | Applied fragment scale in the condition tables, not estimated compensation |
| `inicio`, `phase` | Recorded generation start/phase |
| `valido`, `valido_oraculo` | Valid hypothesis / valid same-origin scale hypothesis |
| `estado`, `estado_gap` | Recorded execution or gate-status category |
| `clases_validas` | Classes with finite scores |
| `referencias_excluidas` | Number of excluded references under the recorded protocol |
| `consultas` | Query-condition count, not necessarily independent images |
| `rank`, `rank_fft`, `rank_selectivo` | True-class rank under the indicated rule |
| `top1`, `top7`, `top8`, `recall35_*` | True-class inclusion at the stated rank budget |
| `fft_*`, `pro_*`, `select_*` | FFT-only, global Procrustes, or selective ranking fields |
| `*_original`, `*_puro` | Exact-length reference implementation / pure grouped implementation |
| `*_conjunto_identico`, `*_ranking_identico` | Equality of candidate sets / rankings |
| `*_recuperadaK`, `*_perdidaK` | Retention success gained / lost at budget K in the paired comparison |
| `selector_distinto` | Gate decisions differ |
| `procrustes`, `procrustes_activado`, `*_selector` | Verification activation indicator |
| `gap_fft`, `brecha_fft` | FFT-score gap; distinguish the class gate and localization gap by protocol |
| `diferencias_finitud`, `diferencias_alineacion` | Counts of finiteness / alignment differences |
| `max_delta_fft`, `max_delta_pro` | Maximum score/residual discrepancy in paired implementations |
| `n_errores_pro_mayores_1e12` | Count of Procrustes discrepancies exceeding 1e-12 |
| `*_fft_s`, `tiempo_fft_clases_s`, `time_fft_s` | FFT-stage seconds |
| `*_pro_global_s`, `tiempo_procrustes_selectivo_s` | Global / selectively invoked Procrustes-stage seconds |
| `*_select_estimado_s` | Estimated selective total formed from stage timings |
| `time_s`, `tiempo_oraculo_s` | Recorded task elapsed seconds |
| `preparacion_hoja_s` | Per-leaf preparation time repeated across its rows; do not sum repeated copies |
| `inverso_ideal`, `escala_compensacion_real` | Ideal compensation, reciprocal of applied factor |
| `inverso_en_rango` | Ideal compensation lies within bank range |
| `factor_en_protocolo_historico` | Applied factor belongs to the original three-factor protocol |
| `escala_oraculo`, `escala_hipotesis`, `escala_estimada` | Estimated compensation scale |
| `escala_correcta`, `escala_exacta` | Exact discrete compensation recovery |
| `error_escala_relativo`, `error_relativo_escala` | Absolute relative compensation-scale error |
| `error_escala_log_abs` | Absolute logarithmic scale error |
| `escala_error_menor_10pct` | Relative scale error below 10% |
| `lag`, `lag_oraculo` | Estimated cyclic correlation shift |
| `invertido`, `invertido_oraculo` | Reverse-traversal hypothesis flag, NOT foreground-polarity inversion |
| `lag_completo` | Reconstructed shift after restoring endpoints |
| `muestras`, `muestras_completo`, `muestras_recortado` | Relevant sample counts for complete or trimmed support |
| `excede_una_vuelta` | Prediction spans more than one reference turn |
| `has_alt`, `alt_*` | Presence of / measurements for a second spatially distinct hypothesis |
| `chamfer_simetrica_norm` | Symmetric mean nearest-neighbor distance normalized by source-contour bounding-box diagonal |
| `p95_simetrico_norm` | Maximum of the two directed nearest-neighbor p95 values, with the same normalization |
| `hausdorff_norm` | Normalized maximum nearest-neighbor distance across both directions |
| `cobertura_mutua_1pct`, `cobertura_mutua_2pct` | Mutual spatial coverage at the stated diagonal-normalized tolerance |
| `error_punto_inicial_norm`, `error_punto_final_norm` | Normalized geometric start/end-point errors |
| `error_inicio_perimetro_frac` | Cyclic start error as a source-perimeter fraction |
| `indice_inicio_real`, `indice_inicio_estimado` | Ground-truth / predicted start index |
| `sentido_coincidente` | Traversal direction agrees with the expected direction |
| `acierto_chamfer_2pct`, `acierto_p95_2pct` | Acceptance under the exploratory 2% spatial cutoff |
| `acierto_estricto` | p95 acceptance plus start-position and direction checks |
| `top2_oraculo_p95`, `top2_oraculo_estricto` | Retrospective success of either hypothesis; uses truth, not an automatic selection policy |
| `diferencia_acierto` | Difference in paired success indicators |
| `*_GeoSig41`, `*_GeoSig43` | Historical-definition measurements preserved for controlled comparison |
| `verdad_id`, `verdad_inicio_*`, `verdad_final_*` | Truth identifier and start/end coordinates |
| `archivo_geometria` | Geometry archive filename |
| `clave_prediccion`, `clave_verdad`, `clave_contorno` | NPZ keys for prediction, truth and source contour |

Common filenames: `LEEME` = readme; `CAMBIOS` = changes; `PROTOCOLO` = protocol; `VALIDACION` = validation; `resultados` = results; `resumen` = summary; `puntajes_clases` = class scores; `auditoria_entradas` = input audit; `entorno` = environment; `inventario` = inventory; `configuracion` = configuration; `geometria` = geometry; `verdad` = ground truth. These are explanations, not replacement filenames.
