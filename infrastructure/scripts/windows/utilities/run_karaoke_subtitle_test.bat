@echo off
echo ================================================================================================
echo                         KARAOKE-STYLE SUBTITLE VALIDATION TEST
echo ================================================================================================
echo.
echo This test will validate the karaoke-style subtitle implementation by:
echo   1. Processing the Jeff Bezos video through the enhanced orchestrator
echo   2. Checking that subtitle entries are limited to 2-3 words
echo   3. Verifying karaoke timing data is present in subtitle metadata
echo   4. Confirming SRT files are generated with proper word-level timing
echo   5. Testing real transcription quality and word splitting
echo.
echo Starting test...
echo.

REM Change to the project directory
cd /d "%~dp0"

REM Set Python encoding for Windows
set PYTHONIOENCODING=utf-8

REM Run the test
python test_karaoke_subtitle_validation.py

echo.
echo ================================================================================================
echo                                    TEST COMPLETED
echo ================================================================================================
echo.
echo Check the generated files:
echo   - karaoke_subtitle_validation_report_*.json (detailed results)
echo   - karaoke_test_output_*.srt (sample SRT file with word timing)
echo.
echo Open karaoke_subtitle_visual_example.html to see interactive highlighting demo
echo.
pause