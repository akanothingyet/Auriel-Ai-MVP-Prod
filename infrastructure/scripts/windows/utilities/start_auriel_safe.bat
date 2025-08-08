@echo off
setlocal enabledelayedexpansion
title Auriel AI - Safe Startup (RTX 3070 Protected)

:: Set colors
set GREEN=[92m
set BLUE=[94m
set YELLOW=[93m
set RED=[91m
set CYAN=[96m
set MAGENTA=[95m
set WHITE=[97m
set RESET=[0m

echo %CYAN%
echo ===============================================================================
echo                    🛡️  AURIEL AI - SAFE STARTUP SYSTEM  🛡️
echo                         RTX 3070 GPU Protection Enabled
echo ===============================================================================
echo %RESET%

echo %YELLOW%[SAFETY]%RESET% GPU Memory Limit: 70%% (Emergency abort at 75%%)
echo %YELLOW%[SAFETY]%RESET% Temperature Limit: 83°C
echo %YELLOW%[SAFETY]%RESET% Gradual AI initialization (stages, not all 52 at once)
echo %YELLOW%[SAFETY]%RESET% Real-time monitoring with automatic shutdown
echo.

:: Check if nvidia-smi is available
echo %BLUE%[CHECK]%RESET% Checking GPU monitoring capabilities...
nvidia-smi --query-gpu=name --format=csv,noheader,nounits >nul 2>&1
if errorlevel 1 (
    echo %YELLOW%[WARNING]%RESET% nvidia-smi not found - using fallback GPU monitoring
    echo %YELLOW%[INFO]%RESET% GPU monitoring will use process-based estimation
) else (
    for /f "delims=" %%i in ('nvidia-smi --query-gpu=name --format=csv,noheader,nounits') do (
        echo %GREEN%[OK]%RESET% GPU detected: %%i
    )
)
echo.

:: Check Python
echo %BLUE%[CHECK]%RESET% Verifying Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo %RED%[ERROR]%RESET% Python not found! Please install Python 3.8+ and add to PATH
    echo %RED%[ERROR]%RESET% Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "delims=" %%i in ('python --version') do (
    echo %GREEN%[OK]%RESET% %%i found
)

:: Check required packages
echo %BLUE%[CHECK]%RESET% Verifying required packages...
python -c "import psutil" >nul 2>&1
if errorlevel 1 (
    echo %YELLOW%[INSTALL]%RESET% Installing psutil for system monitoring...
    pip install psutil
)

python -c "import fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
    echo %YELLOW%[INSTALL]%RESET% Installing FastAPI and Uvicorn...
    pip install fastapi uvicorn python-multipart
)

echo %GREEN%[OK]%RESET% Required packages available

:: Create directories
echo %BLUE%[SETUP]%RESET% Creating required directories...
if not exist "uploads" mkdir uploads
if not exist "clips" mkdir clips
if not exist "thumbnails" mkdir thumbnails
if not exist "logs" mkdir logs
echo %GREEN%[OK]%RESET% Directories created

echo.
echo %CYAN%===============================================================================%RESET%
echo %WHITE%                        STARTING SAFE GPU MONITORING%RESET%
echo %CYAN%===============================================================================%RESET%
echo.

echo %GREEN%[LAUNCH]%RESET% Starting Auriel AI Safe Startup System...
echo %BLUE%[INFO]%RESET% GPU monitoring will begin immediately
echo %BLUE%[INFO]%RESET% Server will be available at: http://localhost:8000
echo %BLUE%[INFO]%RESET% API documentation: http://localhost:8000/docs
echo.

echo %YELLOW%[STATUS]%RESET% AI Systems will initialize in protected stages:
echo   %CYAN%Stage 1:%RESET% Essential Core Systems (3 max concurrent)
echo   %CYAN%Stage 2:%RESET% Video Processing Systems (2 max concurrent) 
echo   %CYAN%Stage 3:%RESET% AI Analysis Systems (1 max concurrent)
echo   %CYAN%Stage 4:%RESET% Enhancement Systems (2 max concurrent)
echo   %CYAN%Stage 5:%RESET% Intelligence Systems (3 max concurrent)
echo.

echo %YELLOW%[MONITOR]%RESET% GPU Status Indicators:
echo   %GREEN%🟢%RESET% Safe - Memory under 60%%
echo   %YELLOW%🟠%RESET% Caution - Memory 60-70%%
echo   %YELLOW%🟡%RESET% Warning - Memory 70-75%%
echo   %RED%🔴%RESET% Critical - Memory over 75%% (Emergency shutdown)
echo.

echo %MAGENTA%[STARTING]%RESET% Launching safe startup system...
echo %RED%[IMPORTANT]%RESET% Press Ctrl+C at any time for emergency shutdown
echo.

:: Start the safe startup system
python start_auriel_safe.py

:: Check exit code
if errorlevel 1 (
    echo.
    echo %RED%[ERROR]%RESET% Safe startup system encountered an error
    echo %YELLOW%[INFO]%RESET% Check auriel_safe_startup.log for details
    echo %BLUE%[HELP]%RESET% Common issues:
    echo   - GPU memory exceeded safety limits
    echo   - Required packages missing
    echo   - AI systems failed to initialize
) else (
    echo.
    echo %GREEN%[SUCCESS]%RESET% Safe startup completed successfully
)

echo.
echo %YELLOW%[SHUTDOWN]%RESET% Auriel AI Safe Startup System stopped
echo %BLUE%[LOGS]%RESET% Detailed logs saved to: auriel_safe_startup.log
echo %BLUE%[INFO]%RESET% Press any key to restart or close window to exit
pause >nul
goto :eof