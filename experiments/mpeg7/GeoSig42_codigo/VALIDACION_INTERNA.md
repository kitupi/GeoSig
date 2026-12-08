# GeoSig42 — comprobaciones realizadas durante la preparación

Estado: código preparado y validado en un subconjunto, **sin ejecutar aún el piloto de 12 imágenes ni el experimento completo de 420 imágenes**. No se incluyen resultados numéricos para el artículo.

## Motor original

Se copiaron los seis archivos Python de `GeoSig40B_codigo.zip/motor_corregido` byte por byte sin cambios. El programa nuevo es un *orquestador* que modifica solamente la lista de factores aplicados a los fragmentos de consulta y produce mediciones/CSV/gráficos.

## Pruebas de humo

- `--max-images 1 --fractions 0.35 --test-scales 1.3 --mode both`: termina correctamente, escribe CSV y JSON, obtiene 1 consulta válida para el oráculo.
- `--max-images 1` con 3 fracciones × 9 factores: termina correctamente, 27 condiciones, genera PNG desde datos reales y marca PILOTO en sus figuras.
- `--max-images 1 --test-scales 0.5,1,2 --mode oracle` devuelve 9 condiciones y coincide con el archivo independiente **GeoSig38_corregido_resultados.zip** para `Bone-18.gif`: mismas hipótesis de escala, mismos *lags* y diferencia de score FFT máxima 3.34e-16.

## Reproducción histórica independiente en el archivo original

Se verificó que `GeoSig38_corregido_resultados.zip/localizacion_oraculo.csv` contiene 3.779 condiciones válidas y 3.611 selecciones exactas de la hipótesis de escala (95,5544 %), de modo consistente con la cifra 95,55 % utilizada en el manuscrito.

**Advertencia científica:** esa cifra histórica se refiere a tres escalas exactas en el banco de búsqueda y al mismo contorno usado como referencia oráculo. No usarla como pronóstico del resultado GeoSig42 fuera de la malla.

## Limitaciones del test local

Las pruebas de humo se hicieron en el entorno de preparación, no en la computadora del investigador; la coincidencia de resultados matemáticos en 9 casos no sustituye la evaluación completa en 420 imágenes.
