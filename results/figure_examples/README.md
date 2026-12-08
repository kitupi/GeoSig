# Figuras reales del punto 2 — versión 1.0, 2026-11-16

Se muestran contornos extraídos de siluetas reales. El color de fondo del gráfico es una decisión editorial, no una inversión de máscaras: extracción sobre blanco >127; rat-09.gif se invierte solo por SHA-256 exacto verificado. El ZIP original permanece intacto.

## Procedencia y selección

- Consulta ilustrativa: Bone-18.gif, fracción 0,35, factor 1; galería disjunta de 980 imágenes. Se reconstruye únicamente esta consulta con el motor agrupado corregido. La clase Bone queda primera y el ejemplar de galería elegido es Bone-10.gif.
- Se verifica coincidencia con el registro de clasificación en puesto de clase, activación del selector y brecha FFT (tolerancia absoluta 1e-12). La lista completa se reconstruye ahora porque el archivo histórico no guardó sus 70 nombres; no se afirma identidad histórica de cada posición.
- `shortlist_Bone18.csv`: las 70 clases ordenadas y las 35 retenidas; celdas numeradas de la figura representan puestos, no identificadores de clase.
- Localización: Bone-18.gif y device0-9.gif, fracción 0,35 y factor 1. Se usan los lags, sentido y longitud completa archivados por GeoSig44, sin repetir la búsqueda. La verdad se coteja con el NPZ y se recalcula p95 para confirmar ambos ejemplos.
- Selección deliberada para explicar un acierto y una ambigüedad, no muestra representativa ni nueva estimación de desempeño. La localización usa la silueta de origen; no se presenta como correspondencia entre ejemplares distintos.
- Paneles normalizados por separado para legibilidad. Se suprimen únicamente vértices colineales al exportar y se redondean coordenadas normalizadas a cinco decimales. Las métricas se calculan antes de ese redondeo.
- `provenance.json`: filas históricas, parámetros del caso y huellas de datos y módulos del motor.

## Reproducción

Dependencias: Python, NumPy, SciPy, OpenCV, Pillow y Matplotlib. Usar la carpeta `motor_corregido` de GeoSig42 (motor GeoSig40B), el ZIP original MPEG-7, el ZIP de clasificación y los resultados completos de GeoSig44 extraídos. Sus huellas están en provenance.json. Desde la raíz del repositorio, adaptar las rutas:

```bash
python scripts/build_real_examples.py --data /ruta/mpeg7.zip --motor /ruta/GeoSig42_sensibilidad_de_escala/motor_corregido --classification /ruta/GeoSig40B_clasificacion.zip --localization /ruta/GeoSig44_completo --root .
```

Se generan los dos archivos `*_paths.tex`, previsualizaciones PNG, CSV y JSON. Los archivos TeX vectoriales están versionados y compilan sin volver a ejecutar Python ni disponer del dataset. Los paquetes de datos/motor aún no están depositados en este repositorio; el script no los descarga ni los modifica.
