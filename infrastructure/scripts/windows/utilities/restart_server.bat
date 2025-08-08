@echo off
echo ========================================
echo Auriel AI Server Restart Script
echo ========================================
echo.

echo Step 1: Stopping existing Python processes...
taskkill /F /IM python.exe 2>nul
taskkill /F /IM python3.exe 2>nul
timeout /t 2 /nobreak >nul

echo Step 2: Clearing Python cache...
for /d /r %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"

echo Step 3: Starting fresh server...
echo.
echo Server will start at: http://localhost:8000
echo Upload page: http://localhost:8000/upload
echo.

cd /d "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
python start_server.py

pause