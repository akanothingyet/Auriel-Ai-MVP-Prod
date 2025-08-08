@echo off
REM =====================================================================
REM AURIEL AI - FRONTEND BUILD TEST
REM =====================================================================
REM This tests the frontend build process in isolation
REM =====================================================================

setlocal enabledelayedexpansion

echo.
echo ========================================================================
echo    AURIEL AI - FRONTEND BUILD TEST
echo ========================================================================
echo.

cd /d "%~dp0"

echo Current directory: %CD%
echo.

REM Check if node is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

echo [1/5] Node.js version:
node --version
echo.

REM Check if package.json exists
if not exist package.json (
    echo [ERROR] package.json not found in %CD%
    echo Make sure you're in the frontend directory
    pause
    exit /b 1
)

echo [2/5] package.json found... OK
echo.

REM Check if node_modules exists
if not exist node_modules (
    echo [3/5] Installing dependencies...
    npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed
        pause
        exit /b 1
    )
) else (
    echo [3/5] Dependencies already installed... OK
)
echo.

REM Try to build
echo [4/5] Attempting to build...
echo This is where the build might fail - let's see what happens:
echo.

npm run build
if errorlevel 1 (
    echo.
    echo [ERROR] Build failed!
    echo This is likely the source of the "Building frontend..." hanging issue.
    echo.
    echo Possible solutions:
    echo 1. Check for TypeScript errors
    echo 2. Check for missing dependencies
    echo 3. Check for syntax errors in React components
    echo 4. Clear node_modules and reinstall
    echo.
    echo Let's try a basic dev server instead...
    echo.
    
    echo [5/5] Trying dev server (this might work even if build fails)...
    set PORT=3010
    npm run dev
    
) else (
    echo [4/5] Build successful!
    echo.
    
    echo [5/5] Starting production server...
    set PORT=3010
    npm run start
)

pause