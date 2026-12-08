# GeoSig-SwedishLeaves-localizacion 1.3.0

Fecha: 2026-11-20. Ensayo final de localización oráculo y estimación de escala.

1. Extraer esta carpeta dentro de `aGeoSig-work/experiments`, junto a los ensayos de hojas anteriores.
2. Ejecutar `02_ejecutar.bat`. Reutiliza el entorno Python de los ensayos anteriores. No requiere administrador.
3. Solo si no encuentra un entorno, ejecutar `01_instalar.bat` (crea un entorno local e instala las dependencias declaradas).
4. Enviar `resultados_leaves_localizacion.zip` al finalizar.

Datos esperados: `C:\Users\Jose\Documents\ComputerVision\leaves.zip`, idéntico al ZIP anterior.
Para otra ubicación, desde un entorno con las dependencias: `python localizacion.py --data "RUTA/leaves.zip"`.

No sobrescribe resultados: para otra salida usar `--out otra_carpeta`. No incluye reanudación automática.
Se guardan CSV y JSONL por hoja/condición; la geometría NPZ y el ZIP se consolidan al terminar.
Si se interrumpe, conservar los resultados parciales. No relanzar con la misma carpeta de salida.

Se muestran avance y tiempo restante aproximado por hoja. No se presupone una duración a partir del ranking: esta búsqueda usa una sola referencia por hoja, pero incluye métricas geométricas adicionales.

Salidas principales: `localizacion.csv`, `resumen.csv`, `geometria.npz`, `protocolo.json`, auditoría de entradas y entorno.
Las figuras se generarán después a partir de los contornos guardados, sin repetir GeoSig.
No se actualiza el manuscrito ni se realiza ranking en esta corrida.
