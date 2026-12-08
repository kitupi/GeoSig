# GeoSig SwedishLeaves: ranking ante escala — 1.2.0

Descomprimir esta carpeta dentro de `aGeoSig-work/experiments/`, junto a los ensayos anteriores. Ejecutar `02_ejecutar.bat`. No necesita administrador. Busca primero un entorno propio y después los entornos de los ensayos piloto 1.0.0 y ranking 1.1.0. El BAT de ejecución no instala nada.

Si no encuentra ninguno, `01_instalar.bat` crea un entorno local con Python 3.12 e instala las dependencias de `requirements.txt`; es opcional cuando ya existe el entorno anterior. La versión del entorno se registra en los resultados. Para máxima continuidad use el entorno del ensayo anterior.

Entrada preconfigurada: `C:\Users\Jose\Documents\ComputerVision\leaves.zip`. No descomprimir ni modificar ese archivo. El paquete comprueba el SHA-256 del dataset, del motor y del baseline.

Si usa otro lugar para las imágenes:

```powershell
& "..\GeoSig-SwedishLeaves-piloto-1.0.0\.venv\Scripts\python.exe" ranking_escalas.py --data "D:\datos\leaves.zip"
```

La escala modifica las coordenadas del fragmento, no redimensiona la imagen ni la galería. Misma polaridad negra sobre blanco, umbral <128, mismo motor, mismos parámetros, mismas consultas y fases. Ranking únicamente: este ensayo NO evalúa localización ni precisión de la escala estimada.

Total: 915 hojas × 3 fracciones × 3 escalas = 8235 consultas, con dos salidas (FFT y selectivo): 16470 filas. Habrá 247050 puntuaciones por clase. El avance se imprime hasta 8235/8235 con una estimación de tiempo restante. El tiempo puede variar respecto de tres veces el ensayo anterior, porque el tamaño de la consulta afecta al coste.

Al finalizar, enviar `resultados_leaves_escalas.zip`. La carpeta del mismo nombre también se conserva. Si `reproduccion_escala1.json` registra diferencias, enviar igualmente todo: no ajustar parámetros ni descartar casos para forzar coincidencia.

No sobreescribe una salida existente. Para otra ejecución, use `--out resultados_leaves_escalas_otra`. No hay reanudación automática: si se interrumpe, se conservan `consultas.jsonl` y `puntajes_parciales.csv`; comunique la interrupción antes de repetir. El estado por imagen puede quedar por detrás de las últimas filas guardadas.

El paquete no fue ejecutado sobre las imágenes en el entorno del asistente. Validación estática y de integridad detallada en `VALIDACION.json`. Ver `PROTOCOLO.md` y `CAMBIOS.md`.
