@echo off
REM Auriel AI - Complete System Startup
REM ===================================
REM Starts both backend and frontend in separate windows

echo.
echo ================================================================================
echo                   AURIEL AI - COMPLETE SYSTEM STARTUP
echo ================================================================================
echo This will start:
echo + Backend Server (port 7777) - Simplified AI orchestrator
echo + Frontend (port 3000) - Next.js interface
echo.
echo Both will open in separate command windows
echo ================================================================================
echo.

REM Change to project directory
cd /d "%~dp0"

REM Check requirements
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    pause
    exit /b 1
)

cd frontend
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    pause
    exit /b 1
)
cd ..

echo [INFO] Prerequisites found - checking ports...

REM Check if ports are available
netstat -an | find "LISTENING" | find ":7777" >nul
if not errorlevel 1 (
    echo [WARNING] Port 7777 is already in use - backend may fail to start
    echo [INFO] You may need to kill existing processes first
    echo [INFO] Use: taskkill /f /im python.exe /im node.exe
    pause
)

netstat -an | find "LISTENING" | find ":3000" >nul
if not errorlevel 1 (
    echo [WARNING] Port 3000 is already in use - frontend may fail to start
    echo [INFO] You may need to kill existing processes first
    pause
)

echo [INFO] Starting system...
echo.

REM Start backend in new window
echo [STARTING] Backend server on port 7777...
start "Auriel AI Backend" cmd /k "python auriel_real_server.py"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM Start frontend in new window
echo [STARTING] Frontend on port 3000...
start "Auriel AI Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ================================================================================
echo                          SYSTEM STARTUP COMPLETE
echo ================================================================================
echo.
echo Backend: http://localhost:7777
echo Frontend: http://localhost:3000
echo.
echo Both services are running in separate windows.
echo Close this window or press any key to continue.
echo ================================================================================

pause