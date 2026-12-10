@echo off
REM ==========================================================
REM  construir_exe.bat - Genera VarillaExacta.exe en Windows
REM  Requisito: Python 3 instalado (marcar "Add Python to PATH")
REM  Uso: doble clic en este archivo, dentro de la carpeta del proyecto
REM ==========================================================
cd /d "%~dp0"

echo [1/3] Instalando librerias...
python -m pip install --upgrade customtkinter pyinstaller
if errorlevel 1 goto error

echo [2/3] Corriendo pruebas...
python pruebas.py
if errorlevel 1 goto error

echo [3/3] Construyendo el ejecutable...
python -m PyInstaller --noconfirm --onefile --windowed --name VarillaExacta --collect-data customtkinter app.py
if errorlevel 1 goto error

REM El .exe necesita la carpeta datos_ejemplo a su lado
xcopy /E /I /Y datos_ejemplo dist\datos_ejemplo >nul
echo.
echo LISTO: el ejecutable esta en la carpeta dist\VarillaExacta.exe
pause
exit /b 0

:error
echo.
echo Hubo un problema. Revise el mensaje de arriba.
pause
exit /b 1
