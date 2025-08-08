@echo off
echo Auriel AI Frontend Startup Script
echo =================================
echo.
echo Killing any existing processes on port 3000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :3000 ^| findstr LISTENING') do (
    echo Found process %%a using port 3000, terminating...
    taskkill /PID %%a /F >nul 2>&1
)
echo.
echo Starting Auriel AI Frontend on port 3000...
echo.
cd /d "%~dp0"
npm run dev