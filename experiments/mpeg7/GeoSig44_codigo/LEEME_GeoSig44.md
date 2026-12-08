# GeoSig44 · Reconstrucción de extremos completos

Versión 44.0.0 · 15 de noviembre de 2026

## Pregunta del ensayo

¿Cuánto de la caída de localización observada en GeoSig43 procede del recorte de extremos que utiliza el matcher?

GeoSig43 obtuvo 1.890/3.779 (50,01 %) hipótesis dentro del umbral p95 de 2 % de la diagonal del rectángulo envolvente del contorno. La verdad abarcaba el fragmento completo y la predicción conservaba el recorte interno. Las 1.517 consultas que dejaron de aprobar respecto de GeoSig41 tenían escala correcta y aprobaban Chamfer.

GeoSig44 evalúa, para la misma consulta, una predicción recortada y una reconstrucción completa. Se mantienen la verdad fija archivada y las funciones de medición de GeoSig43. La extensión tiene una definición discreta previa a observar los nuevos resultados.

## Ejecución

Descomprimir y abrir GeoSig44_codigo en VSC. El paquete incluye las hipótesis archivadas, los CSV de GeoSig41 y GeoSig43 y el NPZ con los fragmentos verdaderos de la corrida completa. Usar el mismo mpeg7.zip original de los ensayos anteriores.

Si es necesario instalar dependencias, ejecutar desde la carpeta del ensayo.

```powershell
python -m pip install -r requirements.txt
```

Verificación del código y de los datos incluidos.

```powershell
python pruebas/verificar_codigo.py
```

Prueba piloto.

```powershell
python geosig44_extremos_completos.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig44_piloto --max-images 12
```

Ensayo completo.

```powershell
python geosig44_extremos_completos.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig44_completo
```

El programa informa progreso cada 300 consultas. El ensayo completo procesa 420 siluetas, tres fracciones y tres escalas, con 3.780 condiciones y 3.779 hipótesis históricas válidas.

Usar una carpeta de salida nueva en cada corrida. Las carpetas con archivos se preservan. Ante una interrupción, volver a ejecutar con otro nombre de salida.

## Reconstrucción definida antes del ensayo

El matcher remuestrea la consulta según la escala estimada y descarta cuatro muestras de cada extremo antes de correlacionar. El lag archivado identifica el inicio del segmento interior.

Para una hipótesis con lag l, margen b y m muestras interiores, GeoSig44 reconstruye la secuencia de referencia orientada con índices

`(l - b + k) mod N`, para `k = 0, ..., m + 2b - 1`.

N es la cantidad de muestras de la referencia. El sentido inverso se trata invirtiendo la referencia antes de aplicar esos índices. El mismo procedimiento se aplica a Top-1 y a la alternativa.

La función predict_complete_support recibe únicamente la referencia, las coordenadas de la consulta, la escala estimada, el lag, el sentido y los parámetros del matcher. La fase, fracción y factor real de generación se utilizan fuera de esa función para reproducir el experimento y evaluarlo.

El tramo interior se comprueba idéntico punto por punto al de GeoSig43. El número de muestras completas se obtiene remuestreando la consulta a step/escala_estimada. Esta operación restaura los extremos en la grilla discreta del matcher. Su correspondencia con la longitud física continua conserva el error de discretización original.

Si la extensión abarca más muestras que una vuelta de la referencia, se registra excede_una_vuelta=1 y se conserva la secuencia periódica para evaluar la hipótesis. Estas observaciones siguen incluidas en las tasas.

## Controles y métricas

1. Huella SHA-256 del mpeg7.zip original y parámetros de la corrida archivada.
2. Coincidencia de nombres, partición, condiciones y validez.
3. Reproducción del error directo GeoSig39 corregido y del p95 GeoSig41.
4. Coincidencia del fragmento verdadero reconstruido con el NPZ de GeoSig43, con tolerancia absoluta 1e-9. Se utiliza el arreglo archivado como verdad común.
5. Reproducción de todas las distancias y coberturas del Top-1 recortado de GeoSig43; también del p95 de la alternativa.
6. Comparación pareada de las dos predicciones contra la misma verdad, con el mismo remuestreo espacial nominal de 0,5 píxeles y umbral exploratorio p95 ≤2 %.
7. AUC y curvas de confianza con la misma partición de imágenes y regla de cuantiles. Las brechas FFT son las archivadas.
8. Bootstrap de la diferencia de aciertos, agrupado por imagen, 1.000 iteraciones y semilla 44044.

El error de inicio usa el índice más próximo en el contorno remuestreado. Se actualiza al comienzo extendido. El sentido de recorrido sigue siendo el de la hipótesis histórica.

## Archivos de salida

- localizacion_GeoSig44.csv — métricas completas, métricas recortadas con sufijo GeoSig43, lag original y completo, longitudes discretas, recuperaciones y pérdidas.
- comparacion_GeoSig43_44.csv — comparación global, por fracción, escala y partición; intervalo agrupado de la diferencia en puntos porcentuales.
- fragmentos_verdaderos_fijos.npz — verdad fija utilizada.
- resumen_por_condicion.csv y resumen_device_vs_resto.csv.
- auc_confianza.csv, cobertura_confianza.csv e intervalos_agrupados.csv.
- cobertura_p95 y dispersion_brecha_p95 en PNG y PDF.
- figuras/ — verdad completa, Top-1 recortado, Top-1 extendido y alternativa extendida. Selección diagnóstica documentada en plot_samples.
- configuracion_GeoSig44.json — parámetros, versión, entorno, huellas de los archivos y limitaciones.

## Interpretación prevista

Una recuperación de p95 acompañada de menor error de extremos respaldará la explicación del recorte para esos casos. Las pérdidas y los fallos persistentes también se contabilizan. El ensayo comprueba una reconstrucción geométrica determinista de las hipótesis ya existentes.

La referencia es la misma silueta que originó la consulta. El mejor de dos usa retrospectivamente la verdad para evaluar oportunidad de recuperación. El umbral del 2 % es exploratorio y las nueve condiciones de cada silueta son dependientes. La métrica usa la diagonal del rectángulo envolvente del contorno, no la del lienzo GIF.

Los resultados nuevos de GeoSig44 quedarán determinados por la corrida completa. No se atribuyen efectos sobre Recall@35 a este análisis de localización.

## Polaridad y conservación

Los módulos heredados extraen el objeto blanco sobre fondo negro. rat-09.gif se normaliza en memoria exclusivamente al coincidir su SHA-256

`29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102`.

La proporción de blanco nunca decide la polaridad. Los archivos del dataset se conservan intactos.

## Validación de la entrega

Once pruebas aprobadas, incluidos sentido inverso, cierre circular, margen cero, hipótesis que exceden una vuelta, independencia de la verdad, integridad de los datos recibidos y ejecución sintética del análisis con generación de CSV, NPZ y gráficos. La ejecución real sobre MPEG-7 queda pendiente en el equipo del investigador.
