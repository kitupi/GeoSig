# 1.1.0 — 2026-11-19

Base: GeoSig-SwedishLeaves-piloto-1.0.0. Nueva corrida, preservando piloto.

- ranking_completo.py: run importa la galería exacta y fases del protocolo del piloto en lugar de sortear nuevas referencias; verifica SHA256 del dataset. Extiende consultas a 915 hojas, 2745 retazos, escala 1.
- Fases nuevas por hash de semilla/nombre, sin usar resultados; 15 fases originales preservadas.
- Auditoría extendida a 1125 imágenes; registro de resolución, perímetro y puntos. Se mantiene umbral y extracción históricos.
- Resultados separados total/nuevo/piloto y por clase. Verificación de reproducción de 90 filas históricas; diferencias quedan registradas, sin alterar ranking.
- BAT reutiliza .venv hermana; instalación opcional. Datos históricos incluidos y documentación actualizada.
- motor/*.py permanece byte a byte intacto y sus hashes se comparan con protocolo del piloto. No se modifica algoritmo, selector, escalas internas, SG, paso ni márgenes.

Efecto: permite evaluar nuevas consultas sin optimizar tras el piloto. No supone mejora. Las nuevas hojas amplían evidencia dentro de un solo split con 14 referencias/clase; no prueba variabilidad entre galerías. Resolución y errores permiten análisis asociativo, no atribución causal.

Validación: sintaxis de todos los Python, integridad de motores y selección sobre inventario nominal sintético acorde a 75 archivos/clase, sin ejecución de clasificación ni experimentos internos. Dataset real está en PC del usuario. No reanudación automática; errores de entrada detienen y se conservan registros. Dependencias sin pin exacto: se recomienda reutilizar entorno del piloto.
