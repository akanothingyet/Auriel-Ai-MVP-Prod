@echo off
echo ============================================================
echo AURIEL AI SERVER - STARTING PRODUCTION SERVER
echo ============================================================
cd /d "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
echo Current directory: %cd%
echo Starting server...
echo ============================================================

python infrastructure\scripts\cross-platform\ai\auriel_real_server.py

pause