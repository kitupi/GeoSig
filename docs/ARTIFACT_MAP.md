# Evidence to artifact map

| Evidence | Saved source | Output / reconstruction |
| --- | --- | --- |
| MPEG-7 class retention, gate and timing | `archives/mpeg7/classification/comparacion_37d.csv` and `resumen_37d.json` | Archived numerical evidence; reduced per-query outcomes in `results/posthoc_2026_11_28/` |
| MPEG-7 scale sensitivity | `archives/mpeg7/scale/casos_GeoSig42.csv`, configuration and summary | Archived PNGs plus `manuscript/figures/scale_sensitivity.tex` |
| MPEG-7 same-origin localization and confidence | `archives/mpeg7/localization/` | Archived CSV/PDF/PNG, `manuscript/figures/localization_coverage.tex` |
| MPEG-7 illustrative pipeline/localization | `results/figure_examples/`, archived TikZ coordinates | `manuscript/figures/real_pipeline*.tex`, `real_localization*.tex`; historical replay is optional and executes matching |
| Leaves unit-scale rank retention | `experiments/GeoSig-SwedishLeaves-ranking-1.1.0/resultados_leaves_ranking_completo/` | `scripts/build_swedish_leaves.py` -> table, curves, class heatmap and CSV summaries |
| Leaves scale ranking and localization | Saved folders in `escalas-1.2.0` and `localizacion-1.3.0` | `scripts/build_swedish_leaves_extensions.py` -> tables, scale plot, three outcome-selected examples and audit |
| Statistical uncertainty and finite-class sensitivity | Saved per-query outcomes and class scores | `scripts/audit_saved_rankings.py` -> clustered intervals and fixed-cohort sensitivity CSVs |
| Graphical abstract | `manuscript/figures/real_localization_paths.tex` and recorded counts | `scripts/build_graphical_abstract.py` -> PDF/PNG and provenance |

The related-methods table is qualitative bibliography, not an external numerical benchmark. Archived illustrative examples are not frequency estimates. Historical comparisons retained as inputs to GeoSig44 document how its support reconstruction was checked; they are not new headline comparisons.
