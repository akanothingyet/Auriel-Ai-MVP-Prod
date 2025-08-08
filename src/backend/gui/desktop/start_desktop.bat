@echo off
echo Starting Auriel AI Desktop App with AI Components...
echo.

REM Kill any existing Flask processes
taskkill /F /IM python.exe 2>nul

REM Start Flask in background
start /B python "%~dp0..\..\..\\src\gui\app_integrated.py"

REM Wait for Flask to start
timeout /t 3 /nobreak >nul

REM Start Electron
npm start