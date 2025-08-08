@echo off
title Auriel AI Server Launcher
echo.
echo ================================================================
echo                  Auriel AI Server Launcher
echo ================================================================
echo.

REM Change to the correct directory
cd /d "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

echo Current directory: %CD%
echo.

echo Checking if Python is available...
python --version
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

echo.
echo Installing/checking required dependencies...
python -m pip install fastapi uvicorn python-multipart jinja2 --quiet

echo.
echo Starting Auriel AI Server...
echo.
echo Server will be available at:
echo   http://localhost:8000
echo   http://localhost:8000/upload  (Upload page)
echo   http://localhost:8000/docs    (API documentation)
echo.
echo Press Ctrl+C to stop the server
echo ================================================================
echo.

REM Start the simple server directly (most reliable)
python simple_server.py

echo.
echo ================================================================
echo Server has stopped. Press any key to exit...
pause > nul