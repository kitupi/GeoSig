# Cambios — 1.0.0 — 2026-11-19

Nuevo adaptador piloto.py: lectura de ZIP SwedishLeaves, clase por prefijo NN_, polaridad negra sobre blanco, umbral fijo 128, muestreo reproducible disjunto, auditoría de entrada y exclusión de máscaras idénticas. Generaliza agrupación de ranking a 15 clases sin modificar motores históricos. Métricas top1/top7/top8 y CSV con todos los puntajes. ZIP automático de resultados y protección frente a sobreescritura.

Nuevos requirements.txt, BAT de instalación/ejecución y LEEME.md. Los cinco archivos motor/*.py se copian byte a byte desde review/GeoSig45-audit/motor_geosig. Se conservan parámetros históricos step=3, sg=11, margin=4, min_samples=12, escalas internas y umbral selector .004035600939148953. Sin ajuste a hojas. La selección de referencias y consultas es nueva por tratarse de otro dataset.

Efectos previstos: métricas del nuevo dominio no comparables directamente con porcentajes de 70 clases. No se anticipa mejora. Top7 y Top8 se publican juntos por número impar de clases. Una hoja por clase limita la inferencia; los tres retazos de cada hoja no son observaciones independientes.

Validación: sintaxis de todos los archivos y hashes de copia de motores. Sin ejecución de ensayos, clasificación ni pruebas de rendimiento internas. Limitaciones: archivo de datos no disponible aquí; clases y nombres se comprueban al ejecutar; sin reanudación, con registro incremental; fallo de entrada detiene para revisión; dependencia de resolución nativa conservada.
