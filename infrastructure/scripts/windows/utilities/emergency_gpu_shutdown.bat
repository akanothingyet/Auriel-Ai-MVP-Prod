@echo off
setlocal enabledelayedexpansion
title EMERGENCY GPU SHUTDOWN - RTX 3070 Protection

:: Set colors
set GREEN=[92m
set BLUE=[94m
set YELLOW=[93m
set RED=[91m
set CYAN=[96m
set MAGENTA=[95m
set WHITE=[97m
set RESET=[0m

echo %RED%
echo ===============================================================================
echo                    🚨 EMERGENCY GPU SHUTDOWN SYSTEM 🚨
echo                         RTX 3070 Overload Protection
echo ===============================================================================
echo %RESET%

echo %YELLOW%[WARNING]%RESET% This will terminate all GPU-using processes immediately
echo %YELLOW%[WARNING]%RESET% Use only if GPU is overloaded or system is unresponsive
echo %YELLOW%[WARNING]%RESET% Any unsaved work in terminated applications will be lost
echo.

echo %RED%[DANGER]%RESET% This is an EMERGENCY tool - use with caution!
echo.

:: Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo %RED%[ERROR]%RESET% Python not found! Cannot run emergency shutdown
    echo %BLUE%[INFO]%RESET% Manual alternative: Open Task Manager and end GPU processes
    pause
    exit /b 1
)

:: Check for required packages
python -c "import psutil" >nul 2>&1
if errorlevel 1 (
    echo %YELLOW%[INSTALL]%RESET% Installing psutil for process management...
    pip install psutil
)

echo %CYAN%[READY]%RESET% Emergency GPU shutdown system ready
echo.

set /p confirm="❓ Are you sure you want to proceed with emergency shutdown? (type YES): "
if /i not "%confirm%"=="YES" (
    echo %GREEN%[CANCELLED]%RESET% Emergency shutdown cancelled - system safe
    pause
    exit /b 0
)

echo.
echo %RED%[EXECUTING]%RESET% Running emergency GPU shutdown...
echo.

:: Run the emergency shutdown script
python emergency_gpu_shutdown.py

echo.
echo %BLUE%[INFO]%RESET% Emergency shutdown procedure completed
echo %BLUE%[HELP]%RESET% If GPU memory is still high, consider:
echo   1. Restarting your computer
echo   2. Checking for stuck processes in Task Manager
echo   3. Updating GPU drivers
echo.

pause