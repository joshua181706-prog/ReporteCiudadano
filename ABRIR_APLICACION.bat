@echo off
title REPORTE CIUDADANO - Servidor y Aplicacion Web
color 0B
cd /d "%~dp0"

echo ===================================================================
echo                     REPORTE CIUDADANO
echo             Plataforma Web para PC, Android y Apple
echo ===================================================================
echo.
echo [1/2] Abriendo la aplicacion en tu navegador predeterminado...
start http://127.0.0.1:5000
echo.
echo [2/2] Servidor Flask activo y escuchando peticiones:
echo.
echo   - Para usar en esta PC:       http://127.0.0.1:5000
echo   - Para abrir en tu Celular:   http://192.168.1.138:5000
echo.
echo (Manten esta ventana abierta mientras uses la aplicacion)
echo (Para detener el servidor presiona Ctrl + C o cierra esta ventana)
echo ===================================================================
echo.

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py app.py
) else (
    python app.py
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Ocurrio un problema al iniciar Python.
    pause
)

