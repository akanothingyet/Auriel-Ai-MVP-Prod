@echo off
REM Auriel AI - Frontend Startup Script
REM ===================================
REM Starts the Next.js frontend on port 3000

echo.
echo ================================================================================
echo                      AURIEL AI - FRONTEND STARTUP
echo ================================================================================
echo + Next.js frontend
echo + Configured for backend on port 7777
echo + Real subtitle data with karaoke highlighting
echo ================================================================================
echo.

REM Change to frontend directory
cd /d "%~dp0\frontend"

REM Check if Node.js is available
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js and try again
    pause
    exit /b 1
)

echo [INFO] Node.js found - starting frontend...
echo.

REM Install dependencies if needed
if not exist "node_modules" (
    echo [SETUP] Installing dependencies...
    npm install
    echo.
)

REM Start the development server
echo [STARTING] Frontend on http://localhost:3000...
echo.
echo Note: Make sure the backend server is running on port 7777
echo.

npm run dev

pause