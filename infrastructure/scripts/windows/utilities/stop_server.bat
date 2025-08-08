@echo off
title Stop Auriel AI Server
echo.
echo ================================================================
echo                  Stop Auriel AI Server
echo ================================================================
echo.

echo Stopping any servers running on port 8000...

REM Find the process using port 8000
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    echo Stopping process %%a
    taskkill /PID %%a /F >nul 2>&1
)

echo.
echo Checking if port 8000 is now free...
netstat -ano | findstr :8000
if errorlevel 1 (
    echo [SUCCESS] Port 8000 is now free
) else (
    echo [WARNING] Some processes may still be using port 8000
)

echo.
echo Done. Press any key to exit...
pause > nul