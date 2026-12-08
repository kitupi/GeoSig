# GeoSig42 — Sensibilidad de escala con motor GeoSig40B congelado

## Pregunta

¿Se mantiene la recuperación de clases y la estimación de escala cuando el retazo se escala por factores **no usados en las condiciones de consulta de GeoSig40B** (por ejemplo, x0.7, x0.85, x1.3 y x1.7) y qué ocurre fuera del intervalo compensable (x0.3, x3)?

**No se aumenta ni modifica** el banco interno de hipótesis de escala del motor: `(0.5, 0.625, 0.75, 0.875, 1, 1.25, 1.5, 1.75, 2)`.

## Método: dos evaluaciones distintas

- **Clasificación / shortlist:** 980 referencias (14 por clase), 420 imágenes de consulta disjuntas (6 por clase), seed 20261019. Reporta Recall@35 de FFT y del selector FFT/Procrustes. El umbral del selector es el histórico, no uno nuevo. **No** se mide aquí el error de escala respecto de una silueta de referencia de distinta forma: la escala geométrica entre ejemplares no está definida de manera unívoca.
- **Estimación de escala / control oráculo:** cada fragmento se busca contra **la misma silueta original** que lo generó. Mide error relativo entre la escala de compensación elegida y la inversa del factor aplicado. Este protocolo **no** prueba generalización de localización a otros ejemplares de la misma clase.

La variable `factor_aplicado` es la escala artificial del retazo; `inverso_ideal` es `1/factor_aplicado`, que debe compararse con `escala_oraculo`. El error reportado es `abs(escala_oraculo/inverso_ideal - 1)`.

Por ejemplo: x1.3 requiere corrección x0.76923. Como esa cifra exacta no está en el banco, no evaluamos "exactitud por igualdad" para ese caso; evaluamos error relativo. x0.3 necesita x3.3333, fuera del banco; x3 necesita x0.3333, también fuera.

## Instalación (Windows / PowerShell, Python 3.12)

Descomprimir este ZIP en una **carpeta nueva**. En esa carpeta:

```powershell
python -m pip install -r requirements.txt
```

El ZIP original de MPEG-7 se conserva intacto (70 clases de 20 GIF). Utilizar una ruta existente al archivo `mpeg7.zip`.

### Prueba rápida (una imagen / una fracción / un factor)

```powershell
python geosig42_escalas.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig42_smoke --max-images 1 --fractions 0.35 --test-scales 1.3 --report-every 1
```

### Piloto recomendado, 12 imágenes distribuidas entre las 70 clases

```powershell
python geosig42_escalas.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig42_piloto
```

Este comando procesa 12 imágenes × 3 fracciones × 9 factores = **324 condiciones** por protocolo. La galería sigue teniendo 980 referencias: no es una prueba con solo 12 referencias.

### Evaluación completa (solo después de revisar el piloto)

```powershell
python geosig42_escalas.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig42_completo --max-images 0 --report-every 50
```

Procesará 420 imágenes × 3 fracciones × 9 factores = **11 340 condiciones** en cada protocolo. La evaluación de clase con 980 referencias puede tardar considerablemente. No la ejecutes hasta que revisemos el piloto. Para ensayar únicamente escala oráculo se puede agregar `--mode oracle` (más rápido).

## Archivos de salida

- `casos_GeoSig42.csv`: fila por condición, incluye escala oráculo, error relativo, rango, ranks de clase, gate, tiempos y validez.
- `resumen_por_condicion.csv`: fracción × factor, con mediana del error y Recall@35.
- `resumen_GeoSig42.json`: totales (marca **piloto** cuando se corren menos de 420 imágenes).
- `configuracion_GeoSig42.json`: seed, dataset SHA256, Python, librerías y parámetros.
- `figuras/escala_error_relativo.png`: curvas reales de error de escala según el factor.
- `figuras/recall35_por_escala.png`: curvas reales de Recall@35 según el factor.

**Los gráficos de un piloto se rotulan PILOTO: no publicarlos como evidencia definitiva.**

## Conservación del motor

Los archivos `motor_corregido/*.py` son copia literal de los seis archivos del motor corregido dentro de `GeoSig40B_codigo.zip`. La matemática, preprocesado, selección de contornos y corrección SHA256 de `rat-09.gif` no se modifican. Se documenta huella SHA256 de cada archivo en `SHA256_MOTOR_GeoSig40B.txt`.

No alterar, sobrescribir ni editar los ZIP de GeoSig37-D, GeoSig38, GeoSig40B o GeoSig41.

## Límites estadísticos

1. Las nueve versiones de una misma imagen son correlacionadas; una proporción de 11340 consultas no representa 11340 imágenes independientes.
2. El umbral Procrustes fue fijado con información de ensayos anteriores; la evaluación no es holdout completamente independiente.
3. Exactitud de escala respecto de **la misma silueta** no es estimación válida de escala para distintas siluetas de la misma clase.
4. El hecho de usar un banco de escalas acotado implica que la estimación se satura al salir del intervalo; es un resultado válido de sensibilidad, no invariancia arbitraria.
5. Si se cambia la versión de Python o bibliotecas podrían variar tiempos y casos de desempate numérico.
