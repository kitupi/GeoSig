# CAMBIOS · GeoSig44

## 44.0.0 · 2026-11-15

### Antecedente y motivo

GeoSig43 evaluó soporte completo fijo frente al segmento recortado del matcher. Obtuvo 1.890/3.779 aciertos p95 (50,01 %), 3.435/3.779 aciertos Chamfer (90,90 %) y 1.754/3.779 aciertos orientados estrictos (46,41 %). Los 1.517 casos que perdieron acierto p95 respecto de GeoSig41 conservaron escala correcta y aprobaron Chamfer. GeoSig43 cambió conjuntamente referencia, cobertura de extremos y muestreo métrico. GeoSig44 conserva referencia y métricas de GeoSig43 para estudiar la extensión del soporte predicho.

Fuentes recibidas: GeoSig43_codigo.zip, GeoSig43_completo.zip y los antecedentes incluidos en ultimos-ensayos.zip.

### Archivos y funciones

- geosig44_extremos_completos.py deriva de geosig43_referencia_fija.py.
- predict_complete_support es nueva. Reconstruye lag-margin y m+2*margin sobre la referencia orientada a partir de la consulta y la hipótesis estimada. Comprueba identidad exacta del interior. Registra excede_una_vuelta.
- reconstruct_hypothesis genera la consulta con los parámetros del ensayo, llama al predictor y adjunta la verdad solo para evaluación.
- load_fixed_truth carga el NPZ archivado de GeoSig43 con allow_pickle=False.
- run coteja la verdad reconstruida con la archivada, reproduce las métricas recortadas y exporta las nuevas junto a los controles.
- symmetric_geometry conserva los cálculos de GeoSig43. position_errors recibe el lag completo.
- comparison calcula diferencias pareadas GeoSig43/44, recuperados y perdidos por fracción, escala y partición. Bootstrap agrupado por imagen, semilla 44044.
- plot_samples incorpora el Top-1 recortado sobre las mismas figuras con hipótesis completas.
- geosig33_registrar_puntajes.py y geosig34b.py son copias byte a byte de GeoSig43. Conservan la corrección de polaridad de GeoSig40B.
- motor_historico contiene copias byte a byte de los análisis GeoSig41 y GeoSig43.
- datos contiene los CSV históricos, el NPZ de verdad fija y la configuración real de GeoSig43.
- pruebas/verificar_codigo.py contiene once pruebas de integridad, reconstrucción y ejecución sintética.

### Efecto sobre el protocolo

La extensión afecta al soporte geométrico predicho. La verdad, el remuestreo métrico, el umbral y las hipótesis de correlación se mantienen como controles. La inferencia de extremos tiene acceso a la consulta y a la hipótesis estimada. Los campos de generación se usan para reconstrucción y evaluación fuera de la función predictora.

### Validación

Once pruebas aprobadas y CLI --help verificado. Comprobación de sintaxis y del ZIP. Identidad byte a byte de módulos heredados, datos y código histórico. Los fragmentos fijos contienen 1.260 arreglos para 420 imágenes por tres fracciones. Se cotejaron sus extremos con el CSV recibido.

La corrida completa MPEG-7 está pendiente. La entrega contiene exclusivamente código, instrucciones y entradas archivadas.

### Límites conocidos

La reconstrucción deshace el recorte en índices discretos y conserva la discretización del matcher. Las hipótesis que exceden una vuelta se identifican y mantienen en la evaluación. Localización sobre la misma silueta, umbral exploratorio y Top-2 retrospectivo. Las figuras seleccionan casos diagnósticos. Las tasas finales se determinarán al ejecutar.

SHA256_ARCHIVOS.txt identifica todos los archivos del paquete. Los resultados de las versiones previas se preservan en sus archivos originales.
