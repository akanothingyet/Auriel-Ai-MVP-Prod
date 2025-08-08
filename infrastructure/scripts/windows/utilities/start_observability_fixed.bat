@echo off
echo Starting Claude Observability Dashboard...
echo =========================================
echo.

REM Check if frontend dependencies are installed
echo Checking frontend dependencies...
cd observability\dashboard\frontend
if not exist node_modules (
    echo Installing frontend dependencies...
    call npm install
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies. Make sure npm is installed.
        pause
        exit /b 1
    )
) else (
    echo Frontend dependencies already installed.
)
cd ..\..\..

REM Start backend server with proper uvicorn command
echo.
echo Starting backend server...
start "Observability Backend" cmd /k "cd observability\dashboard\backend && python -m uvicorn main:app --host 0.0.0.0 --port 8080 --reload"

REM Wait a moment for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend
echo Starting frontend dashboard...
start "Observability Frontend" cmd /k "cd observability\dashboard\frontend && npm run dev"

echo.
echo ✅ Observability system starting...
echo.
echo 📊 Backend API: http://localhost:8080
echo 📊 Frontend Dashboard: http://localhost:3555
echo.
echo Press any key to close this window (servers will continue running)...
pause > nul
