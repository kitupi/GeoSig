# GeoSig37-D — Evaluación completa pareada

## Requisitos
Python con NumPy, SciPy, OpenCV (`opencv-python`) y pandas.

## Autoprueba
`python geosig37d.py --selftest`

## Prueba corta (opcional)
`python geosig37d.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out "GeoSig37D_prueba" --max-test-images 2 --report-every 3`

## Ensayo completo: 3780 consultas
`python geosig37d.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out "GeoSig37D_resultados" --report-every 100`

## Qué se compara
- Motor FFT GeoSig35 original vs. FFT agrupada pura sin recálculos.
- FFT ranking, Procrustes global y selector fijo 33-B.
- Recall@1/5/10/20/35 y cambios de conjunto de candidatos.
- Tiempo FFT y tiempo Procrustes; tiempos selectivos sumados como estimación.
- Separación por las 9 condiciones de fracción y factor.

**Atención:** `--max-queries` y `--max-test-images` se reservan para pruebas de humo. El motor puro no se adopta como oficial hasta analizar el ensayo completo. Conservá los ZIP anteriores y este `CAMBIOS.md`.
