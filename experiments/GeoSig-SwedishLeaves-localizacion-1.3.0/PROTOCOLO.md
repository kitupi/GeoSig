# Protocolo fijado antes de observar resultados

- 915 hojas y fases exactas del ranking completo; 15 clases, 61 consultas por clase.
- Fracciones 20/35/55%; factores aplicados 1, 0.5, 2. Total: 8235 condiciones.
- Cada consulta se compara exclusivamente con su propia silueta completa (referencia oráculo). No mide recuperación de figura madre en una galería ni clasificación entre ejemplares.
- No se proporciona la fase, fracción ni escala verdadera al matcher. La escala estimada compensa la aplicada: se espera 2 para ×0.5, 1 para ×1 y 0.5 para ×2.
- Motor Matcher37Audit pure congelado, step=3, sg=11, margin=4, min_samples=12 y banco de nueve escalas histórico.
- Máscara: gris <128 es hoja; se convierte a blanco sobre negro para el extractor. Sin redimensionado ni suavizado adicional. Se verifican hash del dataset, máscara y geometría contra el ensayo anterior.
- Las 210 referencias históricas solo participan en la auditoría de entrada. La búsqueda utiliza la hoja de origen, igual que el protocolo oráculo MPEG-7.
- Hipótesis Top1 FFT oficial; no se usa la verdad para escoger o corregir la predicción. No hay búsqueda de segunda hipótesis, calibración de confianza ni selección favorable posterior.
- Reconstrucción de soporte completo mediante la función histórica GeoSig44, sin modificarla. La verdad geométrica es el fragmento original completo y no depende de la hipótesis.
- Métricas GeoSig44: p95 simétrico y Chamfer simétrica, normalizados por la diagonal del contorno original; umbral exploratorio 0.02. Criterio estricto: p95 <=0.02, error cíclico de inicio <=0.02 y sentido correcto.
- Se guarda también error relativo de escala, recuperación exacta del factor discreto y error <10%.
- Resúmenes por fracción, escala y grupo: todos, 900 nuevos del ranking y 15 del piloto. Ese grupo no es una nueva partición de calibración/confianza.
- Se informan tasas sobre todas las condiciones y sobre las válidas. Una hipótesis no finita cuenta como fallo sobre el total. Errores técnicos inesperados detienen la ejecución, no se reinterpretan como fallos del método.
- Las 9 condiciones de una misma hoja están correlacionadas. No presentar 8235 como 8235 imágenes independientes.
- Geometría guardada en NPZ sin objetos Python: contorno original por hoja, verdad por fracción y predicción por condición válida. CSV enlaza las claves.
- Tiempos descriptivos; `preparacion_hoja_s` se repite en las nueve filas y no debe sumarse nueve veces.
- La ausencia de barrido de resolución y ruido permanece como limitación. Esta corrida escala coordenadas, no imágenes.
