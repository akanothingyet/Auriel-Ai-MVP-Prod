@echo off
echo Starting Auriel AI Monorepo (Windows)
echo ====================================

echo Installing dependencies...
call npm install

echo Starting services concurrently...
echo - Frontend: http://localhost:3000
echo - Backend: http://localhost:7777
echo.

start /B npm run dev:frontend
start /B npm run dev:backend

echo Services started! Press Ctrl+C to stop all services.
pause