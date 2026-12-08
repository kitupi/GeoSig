# Historial — 1.3.0 — 2026-11-20

## Objetivo
Último ensayo previsto en SwedishLeaves: localización oráculo y recuperación de escala, sin retocar GeoSig ni repetir ranking.

## Archivos y funciones
- Nuevo `localizacion.py`: adapta la entrada auditada de 1.2.0; reemplaza el bucle de ranking por una referencia oráculo por hoja y lectura del Top1 de `fft_stage`.
- Importa `predict_complete_support`, `symmetric_geometry` y `position_errors` del archivo histórico `geosig44_extremos_completos.py`, copiado íntegro. No llama su función run ni sus ensayos históricos.
- Cinco archivos originales del motor se copian byte por byte de 1.2.0.
- Nuevo guardado de predicciones/verdad en NPZ; CSV/JSONL incremental y resúmenes con denominadores explícitos.
- BAT adaptado, reutilizando entornos existentes; dependencias sin cambio.

## Efectos
No cambia algoritmo, parámetros, polaridad ni fases de consulta. Cambia la tarea: origen conocido frente a ranking entre ejemplares. Las cifras resultantes no deben interpretarse como clasificación ni localización sobre otra hoja.

## Validación
Parseo AST de todos los Python, verificación de hashes del motor, copia exacta de métricas GeoSig44, comprobación estática de 915 consultas únicas y 8235 condiciones. Integridad ZIP y manifiesto. No se ejecutaron GeoSig, ensayos con hojas ni instalaciones en el entorno del asistente. La ejecución completa queda para el PC del usuario.

## Limitaciones conocidas
Sin reanudación automática, sin segunda hipótesis y sin calibración de confianza. Geometría final guardada al completar. Conserva casos inválidos en denominadores totales y detiene errores técnicos. La validación estática no sustituye la comprobación de ejecución en Windows.
