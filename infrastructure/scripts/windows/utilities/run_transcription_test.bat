@echo off
echo ==========================================
echo Auriel AI - Transcription Verification Test
echo ==========================================
echo.
echo This will test if Whisper is actually transcribing
echo real speech from the Jeff Bezos video file.
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and try again.
    pause
    exit /b 1
)

REM Check if video file exists
set VIDEO_PATH="What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
if not exist %VIDEO_PATH% (
    echo ERROR: Video file not found: %VIDEO_PATH%
    echo Please ensure the Jeff Bezos video is in this directory.
    echo.
    pause
    exit /b 1
)

echo Found video file: %VIDEO_PATH%
echo.

REM Run the simple test first
echo Running simple transcription test...
echo.
python test_simple_transcription.py

echo.
echo ==========================================
echo Test completed. Check the output above.
echo ==========================================
echo.

REM Ask if user wants to run the comprehensive test
set /p choice="Would you like to run the comprehensive test? (y/n): "
if /i "%choice%"=="y" (
    echo.
    echo Running comprehensive transcription test...
    echo This will create detailed logs and export subtitle files.
    echo.
    python test_transcription_verification.py
)

echo.
echo Tests finished. Press any key to exit.
pause >nul