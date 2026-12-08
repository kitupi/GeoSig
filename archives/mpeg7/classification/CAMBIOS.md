# CAMBIOS — GeoSig40

## Origen y motivo

GeoSig39 reveló que determinados trazados seguían el marco de la imagen. En `geosig33_registrar_puntajes.py` el preprocesamiento histórico construía `mask=(a>127).astype('uint8')` y luego **invertía la máscara si `mask.mean()>.5`**. Esto invierte erróneamente algunas figuras blancas de MPEG-7.

## ÚNICA corrección funcional al código GeoSig37-D

Archivo: `motor_corregido/geosig33_registrar_puntajes.py`, función `contour`.

ANTES: condición `if mask.mean()>.5:mask=1-mask`.

AHORA: esa inversión desaparece; `mask=(a>127).astype('uint8')` permanece y se utiliza como máscara blanca en todos los casos. Se sustituyó la línea por dos comentarios aclaratorios.

**Todos los demás archivos `.py` del motor GeoSig37-D son idénticos byte a byte a `historico_37D_intacto/`.** No se modifica FFT, fasores, escalas, selección de lags, Procrustes, ranking ni umbral.

## Scripts nuevos (ajenos al motor matemático)

- `geosig40_auditoria.py`: máscara correcta, histograma de píxeles blancos, hashes de las máscaras, contornos antiguo/corregido, marcos, componentes, 70 láminas por clase, CSV y JSON. No interviene en clasificación.
- `geosig40_autoprueba.py`: prueba de regresión de 1400 GIF, valida la igualdad de las máscaras no invertidas, diferencia en las invertidas y conservación exacta de los fuentes matemáticos.
- `geosig40_comparar_37d.py`: comparación de la repetición GeoSig37-D contra sus resultados históricos.

## Resultados internos de comprobación (NO representan resultados finales de clasificación)

Sobre una copia disponible de MPEG-7 (70 x 20):

- 1400/1400 GIF con contorno corregido extraíble.
- 271/1400 habrían sido invertidos por la regla histórica del 50 %.
- 457/1400 presentan algún píxel blanco sobre el borde de la imagen; esto puede ser legítimo.
- 72/1400 poseen más de un componente blanco conectado y 15/1400 tienen más del 5 % de píxeles blancos fuera del componente mayor. Su tratamiento no se modifica en GeoSig40.
- Las 70 láminas por clase se generaron correctamente en la prueba completa.
- Se ejecutó una prueba de dos consultas con 980 referencias en ambos motores sin fallo, pero **todavía no se repitió aquí el experimento completo de 3780 consultas con máscaras correctas**.

## Control de reproducibilidad

El ZIP original `GeoSig37D_codigo.zip` es la fuente de los archivos de motor incluidos. La carpeta `historico_37D_intacto` conserva el código anterior completo, y la nueva carpeta `motor_corregido` separa explícitamente el cambio de preprocesamiento. Conservar resultados históricos sin modificación.


## Revisión GeoSig40B — Excepción rat-09.gif (2026-11-13)

La auditoría del usuario encontró que **rat-09.gif es un archivo de polaridad invertida en origen**:
el GIF muestra un ratón negro sobre fondo blanco, mientras los otros 19 rat tienen fondo negro.
Huella SHA256 de los bytes GIF originales: `29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102`. Verificamos las cuatro esquinas blancas.
El tratamiento general de MPEG-7 sigue siendo `mask = luminancia > 127`.
**Solo cuando el hash de los bytes coincide exactamente con rat-09, el motor invierte la máscara.**
No se modifican imágenes del ZIP del dataset; no se infiere polaridad por proporción de blanco.

- `motor_corregido/geosig33_registrar_puntajes.py`: dos líneas funcionales exclusivas de la excepción rat-09.
- `geosig40_autoprueba.py`: actualizada: se esperan 270 inversiones incorrectas del motor histórico y 1 excepción rat-09 que el heurístico histórico corrigió accidentalmente.
- `geosig40B_verificar_excepcion.py`: nueva comprobación previa para asegurar que se utiliza la copia del dataset conocida.
- No se modificaron los módulos matemáticos (FFT, Procrustes, ranking y umbrales) ni `historico_37D_intacto`.
- `geosig40_auditoria.py` se conserva SIN cambios como registro del análisis bruto realizado; por eso su salida para rat-09 permanece sin normalizar.
