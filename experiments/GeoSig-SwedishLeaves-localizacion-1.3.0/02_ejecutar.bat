@echo off
cd /d "%~dp0"
set "GEOSIG_PY=.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
set "GEOSIG_PY=..\GeoSig-SwedishLeaves-piloto-1.0.0\.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
set "GEOSIG_PY=..\GeoSig-SwedishLeaves-ranking-1.1.0\.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
set "GEOSIG_PY=..\GeoSig-SwedishLeaves-escalas-1.2.0\.venv\Scripts\python.exe"
if exist "%GEOSIG_PY%" goto ejecutar
echo No se encontro un entorno. Ejecute 01_instalar.bat o use el Python del ensayo anterior.
pause
exit /b 1
:ejecutar
"%GEOSIG_PY%" localizacion.py --data "C:\Users\Jose\Documents\ComputerVision\leaves.zip"
if errorlevel 1 echo Hubo un error. Conserve la salida de pantalla y la carpeta parcial.
pause
