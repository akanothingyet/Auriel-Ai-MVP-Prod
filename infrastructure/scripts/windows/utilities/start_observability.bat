@echo off
echo Starting Claude Observability Dashboard...
echo =========================================
echo.

REM Start backend server
echo Starting backend server...
start "Observability Backend" cmd /k "cd observability\dashboard\backend && python main.py"

REM Wait a moment for backend to start
timeout /t 3 /nobreak > nul

REM Start frontend
echo Starting frontend dashboard...
start "Observability Frontend" cmd /k "cd observability\dashboard\frontend && npm run dev"

echo.
echo ✅ Observability system starting...
echo.
echo 📊 Access the dashboard at: http://localhost:3555
echo.
echo Press any key to close this window (servers will continue running)...
pause > nul
