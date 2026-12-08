# GeoSig40B — Parche documentado para rat-09.gif

La auditoría de GeoSig40 detectó una excepción de polaridad en el archivo `rat-09.gif` del MPEG-7 proporcionado:
es un ratón negro con fondo blanco. Los otros 1399 GIF siguen la interpretación de objeto blanco sobre fondo negro.
Este paquete NO altera `mpeg7.zip`, los módulos matemáticos ni el experimento histórico 37-D.

La rutina común de extracción usa blanco >127, SALVO en el GIF que coincida con el SHA256 específico de `rat-09.gif`.
No hay inversiones automáticas basadas en cantidad de píxeles blancos.

## Pasos (VS Code, Python 3.12.10)

1. Verificar la excepción contra tu ZIP original:

```powershell
python geosig40B_verificar_excepcion.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip"
```

2. Ejecutar la autoprueba del motor sin instalación de paquetes:

```powershell
python geosig40_autoprueba.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip"
```

3. Repetir clasificación GeoSig37-D completa con las 980 referencias, 420 siluetas de prueba y 9 condiciones por silueta:

```powershell
python motor_corregido\geosig37d.py --data "C:\Users\Jose\Documents\ComputerVision\mpeg7.zip" --out GeoSig40B_clasificacion --report-every 50
```

4. Comprimir la carpeta `GeoSig40B_clasificacion` y compartirla para comparar el Recall@35 con el histórico.

## Notas de validez

- Guardar el ZIP y los resultados anteriores; no sobrescribir los experimentos históricos.
- GeoSig40B conserva 1400 imágenes y 70 clases; no elimina a rat-09.
- La corrección rat-09 se identifica por SHA256 de los bytes originales. Si se utiliza un dataset con archivos reencodificados,
  el paso 1 fallará y NO debe ejecutarse la clasificación sin revisar primero esa excepción.
- Se conserva `cv2.RETR_EXTERNAL` y la selección del contorno exterior de mayor área. Las 72 imágenes con múltiples componentes no se reparan.
- El script `geosig40_auditoria.py` incluido permanece como auditoría **de los archivos brutos**; no produce una nueva auditoría normalizada para rat-09.
- El resultado Recall@35 de GeoSig37-D histórico sigue sin revalidar hasta terminar el paso 3.
