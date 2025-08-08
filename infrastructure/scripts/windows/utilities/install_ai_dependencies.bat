@echo off
REM AI/ML Dependencies Installation Script for Windows
REM =================================================

echo Starting Auriel AI Dependencies Installation...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python version: %PYTHON_VERSION%

REM Run the Python installation script
echo.
echo Running Python dependency installer...
python install_ai_dependencies.py

if %errorlevel% equ 0 (
    echo.
    echo ===========================================
    echo ✅ AI Dependencies Installation Complete!
    echo ===========================================
    echo.
    echo Next steps:
    echo 1. Activate your AI systems: python activate_all_52_ai_systems.py
    echo 2. Start the AI orchestrator: python start_ai_orchestration.py
    echo 3. Test the installation: python test_ai_systems.py
    echo.
) else (
    echo.
    echo ❌ Installation completed with errors.
    echo Check the log file for details: ai_dependencies_install.log
    echo.
)

pause