# Subir el paquete desde Windows

El paquete se preparó el 7 de diciembre y se verificó el 8 de diciembre de 2026. La integración de GitHub permitió leer los repositorios, pero rechazó la escritura con error 403. No se publicó ningún archivo ni se creó un DOI.

Este material pertenece al repositorio nuevo **kitupi/GeoSig**, no a la carpeta de trabajo **aGeoSig-work**. No cambies el remoto del repositorio del paper.

1. Descomprime el ZIP recibido. Obtendrás una carpeta llamada `GeoSig-publicacion-1.0.0-rc1`.
2. En PowerShell, desde `C:\Users\Jose\Documents\ComputerVision`, clona el repositorio nuevo si aún no lo tienes:

```powershell
git clone https://github.com/kitupi/GeoSig.git GeoSig-publico
```

3. Copia **el contenido** de `GeoSig-publicacion-1.0.0-rc1` dentro de `GeoSig-publico`, incluidos `.gitignore` y README. Acepta reemplazar el README inicial. No borres la carpeta `.git` creada al clonar.
4. Abre PowerShell en `GeoSig-publico` y ejecuta:

```powershell
git remote get-url origin
py -3.12 scripts/verify_package.py
git add --all
git --no-pager diff --cached --stat
git commit -m "Add GeoSig reproducibility release candidate"
git push origin main
```

El primer comando debe mostrar `https://github.com/kitupi/GeoSig.git`. La verificación debe terminar sin fallos. No hace falta instalar dependencias para `verify_package.py`: usa únicamente Python estándar. No ejecuta ensayos.

El paquete aún deja pendiente tu elección de licencia. Antes de crear la release definitiva y el DOI, debemos incorporar esa licencia y volver a generar las huellas. Puedes subir esta versión candidata, pero no la presentes todavía como la versión final archivada en Zenodo.
