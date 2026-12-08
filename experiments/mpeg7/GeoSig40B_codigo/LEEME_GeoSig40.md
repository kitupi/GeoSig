# GeoSig40 — Corrección y auditoría de contornos MPEG-7

## Objetivo

Corregir el problema de polaridad detectado al analizar GeoSig39 y repetir posteriormente el protocolo de clasificación de GeoSig37-D, SIN modificar la matemática de GeoSig. Conservamos trazabilidad del histórico.

**Convención verificada:** en este conjunto MPEG-7, fondo **negro** y silueta **blanca**. La máscara correcta se define siempre como píxel de luminancia >127. **No invertir la máscara porque el blanco ocupe más del 50 %**.

Los cambios NO garantizan conservar el Recall@35 previamente informado. Ese valor debe volver a medirse. GeoSig38/39 y su evaluación de confianza NO se reejecutan automáticamente en este paquete.

## Estructura

- `geosig40_auditoria.py` — inspecciona los 1400 GIF, compara extracción histórica y corregida, genera 70 láminas por clase, resumen visual, CSV y JSON.
- `geosig40_autoprueba.py` — controles automáticos de polaridad, identidad en las 1129 imágenes históricamente no invertidas y equivalencia byte a byte de motores matemáticos.
- `motor_corregido/` — GeoSig37-D con un único cambio en el preprocesamiento de `geosig33_registrar_puntajes.py`. El código matemático de 37-D no cambia.
- `historico_37D_intacto/` — copia de los archivos originales para comparación y recuperación.
- `geosig40_comparar_37d.py` — comparación pareada de resultados originales y corregidos una vez finalizada la clasificación completa.
- `CAMBIOS.md` — registro técnico de diferencias y limitaciones.

No hay instalación ni comprobación de paquetes.

## 1. Ejecutar la auditoría PRIMERO

Abrí `GeoSig40_codigo` en VS Code y ejecutá en la terminal, desde esa carpeta:

```powershell
python geosig40_auditoria.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig40_auditoria
```

Salidas:

- `GeoSig40_auditoria/resumen_auditoria.json`
- `GeoSig40_auditoria/auditoria_1400.csv` — métricas por GIF
- `GeoSig40_auditoria/imagenes_invertidas_por_regla_50pct.csv`
- `GeoSig40_auditoria/casos_componentes_multiples.csv` — inspección pendiente; **no implica reparación automática**
- `GeoSig40_auditoria/resumen_por_clase.csv`
- `GeoSig40_auditoria/resumen_visual.png`
- `GeoSig40_auditoria/laminas_por_clase/` — 70 láminas de 20 GIF por clase, comparando original / antiguo / blanco correcto

Se espera 1400 imágenes, 70 clases, 20 GIF por clase. Con el ZIP de referencia usado al desarrollar GeoSig40 resultaron 271 inversiones históricas, 1400 contornos válidos y 457 siluetas cuyo blanco toca el borde de la imagen (esto último NO es un error por sí solo). También hay siluetas de varios componentes; se informan sin aplicar cambios.

**Enviame la carpeta `GeoSig40_auditoria` comprimida en ZIP para revisar la auditoría visual y las advertencias antes de repetir la clasificación.**

Prueba técnica adicional opcional (no revisa paquetes):

```powershell
python geosig40_autoprueba.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip"
```

Esta autoprueba exige que el dataset sea igual al de referencia en el recuento de inversiones (271); si hay una edición legítima del dataset podría marcar diferencia sin implicar fallo del algoritmo.

## 2. Repetir GeoSig37-D — DESPUÉS de revisar la auditoría

Este comando conserva el protocolo 14 referencias + 6 consultas por clase, las 70 clases, fracciones 20/35/55 %, factores x0.5/x1/x2, semilla, parámetros y ambos motores (original y FFT agrupada pura) de GeoSig37-D:

```powershell
python motor_corregido\geosig37d.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig40_clasificacion --report-every 50
```

Para prueba de ejecución muy corta (NO resultados científicos), se puede agregar `--max-queries 2`. **No** agregarlo en la corrida completa.

Salidas: `GeoSig40_clasificacion/resumen_37d.json`, `comparacion_37d.csv`, `advertencias_37d.csv`, etc. El resumen completo debe indicar `consultas=3780` y protocolo completo; si no, no mezclar con el ensayo publicado.

## 3. Comparar con el resultado histórico GeoSig37-D

Si conservás `GeoSig37D_resultados.zip`, y una vez terminada la corrida completa:

```powershell
python geosig40_comparar_37d.py --historico "GeoSig37D_resultados.zip" --corregido "GeoSig40_clasificacion" --out "GeoSig40_comparacion"
```

El comparador exige 3780 consultas coincidentes y calcula cambios de Recall@35 en forma pareada, recuperaciones y pérdidas, por fracción y factor. Que una imagen de consulta no haya sido invertida NO garantiza que su ranking no cambie: algunas imágenes de **referencia** sí se corrigieron.

## Precauciones científicas

1. No borrar ni sobrescribir resultados históricos de GeoSig37-D, GeoSig38 o GeoSig39.
2. La extracción conserva `cv2.RETR_EXTERNAL` y la selección del contorno de mayor área, del motor congelado. Si un objeto blanco contiene componentes separadas, el método puede descartar otras; este hecho queda expuesto en la auditoría y requiere tratamiento científico independiente.
3. Que un objeto blanco toque un marco de imagen no demuestra una inversión. Las láminas muestran exactamente qué contorno se extrae.
4. La auditoría no agrega datos de entrenamiento ni cambia los criterios de partición.
5. Los tiempos de ejecución de esta repetición se miden en el equipo que la corra; no comparar tiempos de máquinas diferentes sin aclararlo.
6. Las 3780 condiciones corresponden a 420 siluetas de consulta con nueve variaciones cada una: no son observaciones estadísticamente independientes.
