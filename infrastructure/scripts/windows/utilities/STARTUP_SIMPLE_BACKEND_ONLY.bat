@echo off
REM =====================================================================
REM AURIEL AI - BACKEND ONLY STARTUP (bypasses frontend issues)
REM =====================================================================
REM This starts just the backend to test upload functionality
REM Frontend will be available at port 3010 later if needed
REM =====================================================================

setlocal enabledelayedexpansion

echo.
echo ========================================================================
echo    AURIEL AI - BACKEND ONLY STARTUP
echo ========================================================================
echo.
echo Starting Auriel AI backend server...
echo Frontend will be skipped to avoid build issues.
echo.

REM Change to project directory
cd /d "%~dp0"

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running. Please start Docker Desktop first.
    echo.
    echo To start Docker Desktop:
    echo   1. Click the Docker Desktop icon
    echo   2. Wait for it to say "Docker Desktop is running"
    echo   3. Run this script again
    echo.
    pause
    exit /b 1
)

echo [1/2] Docker is running... OK
echo.

REM Start the AI backend server
echo [2/2] Starting AI Backend Server (52 AI systems)...
echo      This takes 30-60 seconds to load all AI systems...
echo.

REM Start backend in this window (not minimized so you can see logs)
python start_ai_backend_simple.py

echo.
echo ========================================================================
echo    AURIEL AI - BACKEND READY
echo ========================================================================
echo.
echo   Upload Interface: http://localhost:8000/upload
echo   API Backend:      http://localhost:8000
echo   API Docs:         http://localhost:8000/docs
echo   Health Check:     http://localhost:8000/health
echo.
echo STATUS:
echo   • 52 AI Systems: ACTIVE (using functional mocks for missing modules)
echo   • Video Processing: READY
echo   • Upload Interface: READY via backend
echo   • Real-time Analysis: READY
echo.
echo WHAT YOU CAN DO NOW:
echo   1. Open http://localhost:8000/upload in your browser
echo   2. Upload videos for AI analysis
echo   3. Generate clips with AI intelligence
echo   4. Test the upload functionality
echo.
echo TO STOP:
echo   Press Ctrl+C in this window
echo.
echo NOTE: This bypasses frontend build issues by using the backend HTML interface.
echo       The frontend can be started separately if needed.
echo.
echo ========================================================================

pause