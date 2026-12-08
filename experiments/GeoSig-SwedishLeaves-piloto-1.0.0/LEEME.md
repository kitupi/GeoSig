# GeoSig SwedishLeaves: piloto ranking 1.0.0

Descomprimir en una carpeta propia dentro de experiments. Ejecutar 01_instalar.bat y luego 02_ejecutar.bat. Python 3.12. No requiere administrador.

El ZIP de imágenes se lee directamente desde C:\Users\Jose\Documents\ComputerVision\leaves.zip. No se modifica. Reconoce nombres como 01_039bw.jpg incluso dentro de subcarpetas. Prefijo = clase. Exige 15 clases con al menos 15 imágenes por clase.

Piloto: 14 referencias por clase (210) y una consulta distinta por clase (15). Semilla 20261019. Tres fragmentos por hoja: 20/35/55%, escala experimental 1. El motor sigue buscando escala desconocida con su grilla histórica. Total: 45 consultas, dos salidas de ranking (FFT y selectivo), sin localización. No es evaluación exhaustiva ni evidencia de invariancia experimental a escala.

Top7 conserva 7/15 clases (descarta 53.33%); Top8 conserva 8/15 (descarta 46.67%). Se informa ambos, sin elegir después según el resultado. Puntajes no finitos no cuentan como aciertos. Referencias con máscara idéntica a la consulta se excluyen.

Adaptación exclusivamente de entrada: gris <128 es hoja y se transforma a blanco; resto negro. Sin resize, suavizado ni cambios del motor. Conversión PNG en memoria; no genera copia del dataset. Auditoría de las 225 imágenes seleccionadas (no del dataset completo): componentes, borde, sensibilidad a umbrales, hashes. El extractor histórico toma el contorno externo de mayor área; componentes secundarios quedan registrados. Errores de entrada detienen la corrida sin reemplazar las hojas seleccionadas.

Resultados: resumen.csv, ranking.csv, puntajes_clases.csv, consultas.jsonl (progreso), auditoria_entradas.csv, inventario.json, protocolo.json, estado.json. Devuelve automáticamente resultados_leaves_piloto.zip: enviar ese ZIP. No sobreescribe carpetas anteriores. Para repetir usar --out con otro nombre.

Los tiempos son orientativos, sin calentamiento, y no constituyen benchmark de velocidad. El piloto ejecuta los mismos módulos históricos del comparador anterior, con modo pure y selector fijo; las versiones de dependencias instaladas pueden variar.

Validación del paquete: revisión estática, sintaxis AST y comparación byte a byte de motores con copia histórica. No se ejecutó GeoSig ni el ensayo internamente. El ZIP leaves.zip permanece en la PC del usuario y no se ha inspeccionado aquí.
