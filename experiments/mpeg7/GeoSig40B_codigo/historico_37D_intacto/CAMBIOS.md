# Historial de cambios — GeoSig37-D (26/10/2026)

## Objetivo
Validar sobre las 3780 consultas de MPEG-7 la versión FFT agrupada **pura** observada en GeoSig37-C, incluyendo impacto sobre Procrustes global/selectivo y comparación de tiempos FFT pareada. No adoptar el motor como reemplazo antes de estudiar los resultados.

## Base preservada sin modificaciones
- `geosig35.py` (motor de referencia)
- `geosig37.py` (versión agrupada protegida; se importa y hereda, pero NO se ejecuta protegida)
- `geosig37_audit_engine.py` (`Matcher37Audit` original, usado exclusivamente en modo `pure`)
- `geosig33_registrar_puntajes.py` y `geosig34b.py` (preprocesamiento, partituras, umbral y datos)

## Nuevo: `geosig37d.py`
- Ejecuta exactamente dos FFT por consulta (original y agrupado puro), alternando el orden.
- Evalúa Procrustes global usando las alineaciones propias de cada motor; forma la lista selectiva mediante la misma regla fija de 33-B.
- Registra resultados individualmente en streaming en `comparacion_37d.csv`.
- Mide Top-1/5/10/20/35, cambios de conjuntos Top-K, recuperaciones y pérdidas, cambios de selector y de alineación, errores numéricos y tiempos por consulta y por condición experimental.
- Reporta `resumen_37d.json`, `config_37d.json`, `advertencias_37d.csv`, `cambios_criticos_37d.csv`.
- Implementa `--max-test-images`/`--max-queries` para pruebas pequeñas; por defecto evalúa las 3780 consultas.

## Precauciones metodológicas
- FFT agrupada pura es **experimental**, no equivalente bit a bit al motor GeoSig35. Las diferencias de alineación NO interrumpen la ejecución: se registra su efecto real en la clasificación.
- Los tiempos totales de la estrategia selectiva son estimaciones por suma de tiempos de FFT y Procrustes; se ejecuta Procrustes global aun si gate OFF para el control.
- Las nueve consultas derivadas de una imagen NO son observaciones independientes. Para inferencia estadística usar agrupamiento por imagen.
- No se cambian descriptor, escalas, Procrustes, umbral, particiones, ni `float64`.

## Pruebas previas a entrega
- Compilación de todos los módulos.
- Autoprueba matemática heredada de GeoSig37.
- Prueba real corta sobre MPEG-7; no sustituye evaluación completa del usuario.
