# GeoSig SwedishLeaves — ranking ampliado 1.1.0

Descomprimir junto a la carpeta GeoSig-SwedishLeaves-piloto-1.0.0 y ejecutar 02_ejecutar.bat. Reutiliza automáticamente la .venv del piloto cuando está en esa carpeta hermana; no instala nada. Si no encuentra el entorno, puede usar el Python de la .venv del piloto desde consola o ejecutar 01_instalar.bat para crear uno local (opcional; mismas dependencias).

Datos: C:\Users\Jose\Documents\ComputerVision\leaves.zip. No descomprimir ni alterar el ZIP: se verifica su SHA256 contra el piloto. Se mantienen exactamente las 210 referencias. Las 915 hojas restantes producen 2745 consultas a escala experimental 1, con fracciones 20/35/55%. Se conservan las fases de las 15 hojas del piloto; las 900 hojas nuevas reciben fases deterministas por SHA256 de semilla y nombre. No se agrega localización ni se ajusta el motor.

El motor mantiene búsqueda interna multiescala: escala experimental 1 no significa que se le informe la escala verdadera. Dos salidas predefinidas: FFT y selectivo. Top7 descarta 53.33% de clases; Top8 descarta 46.67%. Resumen separado para todas las hojas, las 900 nuevas y las 15 del piloto. Tres fragmentos por hoja no son observaciones independientes.

Entrada: gris <128 es hoja; invertida a blanco sobre fondo negro en memoria, sin resize ni suavizado adicional. Auditoría de 1125 imágenes; el extractor histórico usa el contorno externo mayor y se registran componentes secundarios. Errores de entrada detienen, sin sustituir casos. Se registran dimensiones, número de puntos de contorno y perímetro. Máscaras idénticas a cada consulta se excluyen de la galería.

Enviar resultados_leaves_ranking_completo.zip generado al finalizar. Contiene ranking y puntajes por clase, resúmenes total/nuevo/piloto y por clase, auditoría de imágenes, protocolo y hashes, registro incremental consultas.jsonl, estado y reproducción de los casos del piloto. No sobreescribe resultados anteriores; para repetir usar --out con otra carpeta. No dispone de reanudación automática.

Estimación orientativa a partir del piloto: alrededor de 5 minutos, variable según las hojas y PC. Tiempos no son un benchmark comparativo. No se ejecutó el ensayo internamente.

Validación del paquete: sintaxis AST; hashes de motores iguales a los registrados en el piloto; selección y separación verificadas con nombres del conjunto (sin procesar imágenes ni ejecutar GeoSig). Incluye protocolo_piloto.json y ranking_piloto.csv como trazabilidad. No incluye imágenes.
