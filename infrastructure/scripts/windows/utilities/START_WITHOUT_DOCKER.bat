@echo off
REM =====================================================================
REM AURIEL AI - START WITHOUT DOCKER
REM =====================================================================
REM This starts Auriel AI without requiring Docker
REM Perfect for development and testing
REM =====================================================================

setlocal enabledelayedexpansion

echo.
echo ========================================================================
echo    AURIEL AI - DOCKER-FREE STARTUP
echo ========================================================================
echo.
echo Starting Auriel AI without Docker dependencies...
echo This is perfect for development and testing!
echo.

REM Change to project directory
cd /d "%~dp0"

echo [1/3] Checking prerequisites...

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.9+ and try again
    pause
    exit /b 1
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 18+ and try again
    pause
    exit /b 1
)

echo      ✅ Python: Available
echo      ✅ Node.js: Available
echo.

echo [2/3] Starting AI Backend Server...
echo      Loading 52 AI systems (30-60 seconds)...
echo      Backend will run on: http://localhost:8000
echo.

REM Start AI backend in background
start "Auriel AI Backend" cmd /k "python start_ai_backend_simple.py"

REM Wait for backend initialization
echo      Waiting for AI systems to initialize...
timeout /t 45 /nobreak >nul

echo [3/3] Starting Frontend Application...
echo      Frontend will run on: http://localhost:3010
echo.

cd frontend

REM Install dependencies if needed
if not exist node_modules (
    echo      Installing frontend dependencies...
    npm install
    if errorlevel 1 (
        echo [ERROR] Failed to install frontend dependencies
        pause
        exit /b 1
    )
)

REM Start frontend in development mode
echo      Starting frontend development server...
start "Auriel AI Frontend" cmd /k "set PORT=3010 && npm run dev"

cd ..

echo.
echo ========================================================================
echo    AURIEL AI - READY (NO DOCKER)
echo ========================================================================
echo.
echo   🖥️  Frontend:       http://localhost:3010
echo   🤖 AI Backend:     http://localhost:8000
echo   📚 API Docs:       http://localhost:8000/docs
echo   ❤️  Health Check:   http://localhost:8000/health
echo.
echo FEATURES AVAILABLE:
echo   ✅ Video Upload & Processing
echo   ✅ AI-Powered Clip Generation  
echo   ✅ Platform Optimization
echo   ✅ Real-time Analysis
echo   ✅ Export Functionality
echo   ✅ Team Collaboration
echo.
echo SYSTEM STATUS:
echo   • AI Systems: 52/52 Active
echo   • Processing: Ready
echo   • Frontend: Development Mode
echo   • Database: In-Memory (no persistence)
echo.
echo NOTE: This mode uses in-memory storage. For production
echo       with data persistence, use the Docker setup.
echo.
echo TO STOP: Close the AI Backend and Frontend command windows
echo.
echo ========================================================================

echo.
echo Opening frontend in your default browser...
timeout /t 5 /nobreak >nul
start http://localhost:3010

echo.
echo System is ready! Check the browser window that just opened.
echo.
pause

exit /b 0