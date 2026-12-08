# Protocolo fijado antes de la corrida — 2026-11-20

Objetivo: medir la retención de la clase verdadera al cambiar la escala aplicada al retazo, sin modificar GeoSig. No evaluar posición, sentido ni exactitud de la escala estimada en este paquete.

- Colección: la misma copia SwedishLeaves, 1125 imágenes, 15 clases × 75. SHA-256 en baseline/protocolo.json.
- Galería: las mismas 210 referencias, 14 por clase; consultas: las mismas 915 hojas, 61 por clase. Se importan nombres y fases exactas del manifiesto anterior, sin sorteo nuevo.
- Fracciones: 0.20, 0.35 y 0.55. Cada fracción conserva su fase de inicio y produce retazos correlacionados de la misma hoja.
- Escalas aplicadas: 1, 0.5 y 2, en ese orden dentro de cada fracción. El factor se aplica a las coordenadas después de trasladar el primer punto al origen. No se pasa la escala verdadera al matcher ni se modifica la galería. No se entrega el perímetro completo al matcher.
- Entrada: gris <128 define hoja; máscara blanca sobre negro en memoria. Sin resize ni suavizado adicional. Se preserva la extracción histórica del contorno externo mayor; errores de entrada detienen el ensayo sin sustituir imágenes. Compara hashes de imágenes/máscaras y geometría con la auditoría anterior.
- Motor: cinco archivos idénticos al paquete 1.1.0. Matcher37Audit, mode=pure; step=3, sg=11, margin=4, min_samples=12. Banco interno 0.5/0.625/0.75/0.875/1/1.25/1.5/1.75/2. Umbral 0.004035600939148953. No ajustar nada según resultados.
- Ranking de clase: máximo FFT por clase; mínimo residual Procrustes cuando se activa la compuerta histórica. Exclusión de máscaras idénticas. Ambas salidas se guardan por separado.
- Métricas fijadas: Top7 (descarta 53.33 %), Top8 (descarta 46.67 %) y Top1 secundario. Resumen por escala y fracción, además de clase y grupo piloto/nuevo. Consulta con puntuación no finita para su clase cuenta como fallo, sin eliminarla del denominador. No confundir un fallo de entrada que aborta con una corrida completa.
- Control: las 5490 filas de escala 1 se contrastan con ranking.csv histórico: rango, Top1/7/8, clases válidas, activación Procrustes y referencias excluidas. No se comparan tiempos exactos ni se exige igualdad bit a bit de puntuaciones flotantes. Las diferencias se registran; no se corrigen resultados automáticamente.
- 15 hojas piloto ya inspeccionadas y 900 adicionales. No sumar sus resultados históricos como nuevas observaciones independientes. Las escalas y fracciones de cada hoja están correlacionadas; no tratar 8235 como imágenes independientes.
- Publicación: informar resultados favorables y desfavorables con el mismo denominador. Los tiempos son descriptivos de esta corrida, no un benchmark pareado contra otro algoritmo.

Archivos: ranking.csv, puntajes_clases.csv, resumen.csv, resumen_por_clase.csv, consultas.jsonl, protocolo.json, entorno.json, auditoria_entradas.csv, errores_entrada.json, reproduccion_entradas.json, reproduccion_escala1.json, inventario.json, estado.json.
