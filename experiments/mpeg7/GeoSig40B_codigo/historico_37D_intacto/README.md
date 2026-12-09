# Historical GeoSig37-D paired evaluation

English reader edition of `LEEME.md` and `CAMBIOS.md` dated 26 October 2026. The historical source and Spanish documents in this directory are unchanged. This is the pre-correction control, not the recommended preprocessing for the reported corrected results; see the parent directory's English README.

## Design and implementation record

The experiment evaluates the pure grouped FFT implementation observed during GeoSig37-C on all 3,780 MPEG-7 query conditions. It measures its effect on global/selective Procrustes and paired FFT-stage timing before adopting it as a replacement.

Preserved modules are `geosig35.py` (reference matcher), `geosig37.py` (protected grouped implementation, inherited but not run in protected mode), `geosig37_audit_engine.py` (`Matcher37Audit`, used in pure mode), and `geosig33_registrar_puntajes.py`/`geosig34b.py` (preprocessing, scores, threshold and data).

The added `geosig37d.py` runs exactly two FFT stages per query, original and pure grouped, alternating execution order. Each engine's own alignments feed global Procrustes; the fixed 33-B gate forms selective rankings. Streaming records include Top-1/5/10/20/35 outcomes, Top-K set changes, recovered/lost cases, gate and alignment differences, numerical discrepancies and times by query and condition. Output files include `comparacion_37d.csv`, `resumen_37d.json`, `config_37d.json`, `advertencias_37d.csv` and `cambios_criticos_37d.csv`.

Pure grouped FFT is not bitwise identical to GeoSig35. Alignment differences are recorded rather than aborting the run. Selective total times are estimates formed by adding stages: global Procrustes is measured for the control even when the selective gate is off. Descriptor, scales, Procrustes, threshold, split and float64 precision were unchanged. The nine variants of one source image require image-level clustering in statistical analysis.

## Independent historical replay

Dependencies: NumPy, SciPy, OpenCV (`opencv-python`) and pandas. Run from this directory:

```powershell
python geosig37d.py --selftest
python geosig37d.py --data "D:\data\mpeg7.zip" --out historical_smoke_new --max-test-images 2 --report-every 3
python geosig37d.py --data "D:\data\mpeg7.zip" --out historical_full_new --report-every 100
```

`--max-queries` and `--max-test-images` are for smoke tests; the default full design has 3,780 conditions. The original preparation included syntax compilation, an inherited mathematical self-test and a short real-data smoke test. Those historical checks did not replace the later complete evaluation. No such test was repeated while adding this documentation.
