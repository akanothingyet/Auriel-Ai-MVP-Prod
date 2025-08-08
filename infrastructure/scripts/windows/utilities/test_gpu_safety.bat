@echo off
title RTX 3070 GPU Safety Test
color 0A

echo.
echo ================================================
echo            RTX 3070 GPU SAFETY TEST
echo ================================================
echo.
echo This test will verify your GPU memory fixes
echo to prevent monitor blackout during AI startup.
echo.
echo Press any key to start the test...
pause > nul

echo.
echo Starting GPU safety test...
echo.

python test_gpu_safety.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ================================================
    echo            TEST PASSED - GPU IS SAFE
    echo ================================================
    echo Your RTX 3070 is ready for AI system startup!
    color 0A
) else (
    echo.
    echo ================================================
    echo           TEST FAILED - ISSUES FOUND  
    echo ================================================
    echo Please review the issues before starting the system.
    color 0C
)

echo.
echo Press any key to exit...
pause > nul