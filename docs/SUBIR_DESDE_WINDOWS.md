# Preparar v1.0.0 desde Windows — 2026-12-09

Destino: C:\Users\Jose\Documents\ComputerVision\GeoSig (repositorio público kitupi/GeoSig).
Esta actualización NO corresponde a aGeoSig-work.

1. Copiar el contenido del ZIP de actualización a GeoSig, respetando carpetas y reemplazando los archivos incluidos.
2. En PowerShell, desde GeoSig, comprobar `git remote get-url origin`: debe identificar kitupi/GeoSig.
3. Ejecutar `py -3.12 scripts/verify_package.py`: solo verifica huellas, sin instalar paquetes ni ejecutar GeoSig.
4. Añadir CITATION.cff, README.md, CHANGELOG.md, SHA256SUMS.json y los tres documentos actualizados/nuevos de docs; revisar `git diff --cached --stat`, hacer commit y push.
5. Crear la release siguiendo docs/ZENODO.md. Su descripción está lista en docs/RELEASE_NOTES_1.0.0.md.

Si la fecha real de publicación cambia, actualizar date-released y las huellas antes de publicar. No generar ni inventar un DOI manualmente.
