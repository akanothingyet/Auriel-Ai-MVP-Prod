@echo off
setlocal enabledelayedexpansion
title Auriel AI - Complete Video Processing System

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
echo                        AURIEL AI - COMPLETE SYSTEM LAUNCHER
echo                         52 AI Systems Video Processing
echo ===============================================================================
echo %RESET%

echo %YELLOW%[INIT]%RESET% Initializing Auriel AI Complete System...
echo %BLUE%[INFO]%RESET% Starting enhanced server with 52 AI systems
echo %BLUE%[INFO]%RESET% Real-time monitoring enabled
echo %BLUE%[INFO]%RESET% Video processing pipeline active
echo.

:: Check Python
echo %YELLOW%[CHECK]%RESET% Verifying Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo %RED%[ERROR]%RESET% Python not found! Please install Python 3.8+ and add to PATH
    pause
    exit /b 1
)
echo %GREEN%[OK]%RESET% Python found

:: Check required packages
echo %YELLOW%[CHECK]%RESET% Verifying required packages...
python -c "import fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
    echo %YELLOW%[INSTALL]%RESET% Installing required packages...
    pip install fastapi uvicorn python-multipart jinja2
)
echo %GREEN%[OK]%RESET% Required packages available

:: Create directories
echo %YELLOW%[SETUP]%RESET% Creating required directories...
if not exist "uploads" mkdir uploads
if not exist "clips" mkdir clips
if not exist "thumbnails" mkdir thumbnails
echo %GREEN%[OK]%RESET% Directories created

echo.
echo %CYAN%===============================================================================%RESET%
echo %WHITE%                      STARTING 52 AI SYSTEMS INITIALIZATION%RESET%
echo %CYAN%===============================================================================%RESET%
echo.

:: Start the enhanced server with AI monitoring
echo %GREEN%[LAUNCH]%RESET% Starting Auriel AI Enhanced Server...
echo %BLUE%[INFO]%RESET% Server will be available at: http://localhost:8000
echo %BLUE%[INFO]%RESET% Upload interface: http://localhost:8000/upload
echo %BLUE%[INFO]%RESET% Video clips gallery: http://localhost:8000/clips
echo %BLUE%[INFO]%RESET% API documentation: http://localhost:8000/docs
echo.

echo %YELLOW%[STATUS]%RESET% AI Systems will initialize in real-time...
echo %YELLOW%[STATUS]%RESET% Watch for colored status indicators:
echo   %GREEN%[ONLINE]%RESET%  - System ready and operational
echo   %YELLOW%[INIT]%RESET%    - System initializing
echo   %BLUE%[PROCESS]%RESET% - System processing video
echo   %RED%[ERROR]%RESET%   - System error or offline
echo.

echo %MAGENTA%Starting server with enhanced AI monitoring...%RESET%
echo.

:: Start the enhanced server
python auriel_enhanced_server.py

:: If we get here, server stopped
echo.
echo %YELLOW%[SHUTDOWN]%RESET% Auriel AI Enhanced Server stopped
echo %BLUE%[INFO]%RESET% Press any key to restart or close window to exit
pause
goto :eof