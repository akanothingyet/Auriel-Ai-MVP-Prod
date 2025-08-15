@echo off
title Auriel AI - Iowa Bar Video Processing

echo ================================================================
echo AURIEL AI - IOWA BAR VIDEO PROCESSING
echo ================================================================
echo This script will:
echo 1. Start the Auriel AI server
echo 2. Upload and process the Iowa Bar video
echo 3. Generate clips and save them to the target directory
echo ================================================================
echo.

cd /d "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

echo Starting orchestration...
python orchestrate_iowa_bar_processing.py

echo.
echo ================================================================
echo Processing complete! Check the console output above for results.
echo ================================================================
pause