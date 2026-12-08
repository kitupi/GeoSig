@echo off
cd /d "%~dp0"
set "GEOSIG_PY=.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
set "GEOSIG_PY=..\GeoSig-SwedishLeaves-piloto-1.0.0\.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
echo No se encontro el entorno del piloto. Ejecute 01_instalar.bat o use la consola con su Python del piloto.
pause
exit /b 1
:ejecutar
"%GEOSIG_PY%" ranking_completo.py --data "C:\Users\Jose\Documents\ComputerVision\leaves.zip"
pause
