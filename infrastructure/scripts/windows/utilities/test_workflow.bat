@echo off
echo ========================================
echo  Auriel AI Complete Workflow Test
echo ========================================
echo.
echo Testing: Server startup → Video upload → Whisper transcription → Subtitle burning
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.8+ and add it to PATH.
    pause
    exit /b 1
)

echo ✅ Python found
echo.

REM Run the test with prerequisite checks
echo 🚀 Running workflow test...
python run_workflow_test.py

echo.
echo Test completed. Check the output above for results.
pause