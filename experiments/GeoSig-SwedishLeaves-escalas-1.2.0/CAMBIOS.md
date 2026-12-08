# CAMBIOS — GeoSig-SwedishLeaves-escalas-1.2.0

Fecha: 2026-11-20. Base: GeoSig-SwedishLeaves-ranking-1.1.0 y resultados completos versionados en fec16f2 (GeoSig-Paper).

## Archivos y funciones

- Nuevo `ranking_escalas.py`, adaptado de `ranking_completo.py`. `run`: importa galería y consultas/fases del protocolo completo; recorre escalas aplicadas 1/0.5/2; incluye escala en filas y puntuaciones; genera resúmenes estratificados y control de las 5490 filas históricas de escala 1. No cambia la lógica FFT, gate, Procrustes ni ranking.
- `verify_package`: exige hashes de los archivos distribuidos antes de procesar las imágenes. `run`: también verifica hash del dataset y reproducción de máscara/contorno antes del ranking. Registra versiones de dependencias.
- Registro incremental de consultas y puntuaciones, estado por hoja y ETA. Conserva resultados parciales ante interrupción; no reanuda ni sobrescribe.
- BAT de ejecución: reutiliza entornos vecinos o propio. Instalador opcional idéntico al anterior, dependencias iguales. No exige administrador.
- `baseline/`: copia exacta de registros previos (normalización LF del repositorio), incluido ranking completo, protocolo completo, auditoría y protocolo piloto; no depende de que el usuario copie esos archivos manualmente.
- `motor/`: cinco archivos copiados byte a byte del paquete 1.1.0. Sus SHA-256 coinciden con protocolo.json del ensayo completado. No hay cambios de GeoSig.

## Efectos esperados y límites

Aumenta de 2745 a 8235 condiciones al agregar escalas 0.5 y 2 y repetir 1 como control. No supone mejores ni peores tasas. Las 900 hojas nuevas y 15 del piloto se resumen por separado. No hay localización, ruido, deformaciones ni ajuste de parámetros. Las escalas se aplican a coordenadas, no a rasterización.

## Validación

Análisis de sintaxis AST de todos los Python; hashes del motor contra el registro anterior; 210 referencias y 915 consultas sin solapamiento, 61 consultas por clase; cobertura de las 5490 filas baseline y fases; conteo previsto 16470 filas y 247050 puntuaciones. Revisión estática del bucle de escala y de las salidas. No se importó ni ejecutó el motor ni se corrió un ensayo internamente.

## Incidencias conocidas

No hay reanudación automática. El equipo puede tardar distinto en cada escala. Dependencias recién instaladas pueden diferir de las históricas: se recomienda reutilizar el entorno anterior; cualquier discrepancia del control debe revisarse. El manifiesto bloquea archivos editados, por diseño. Para cambiar ruta de datos/salida utilice argumentos de línea de comandos, sin editar el código. Escala 1 comprueba ranking e indicadores, no igualdad exacta de todos los valores flotantes.
