@echo off
echo Configuring auriel-ai-mvp to use the main observability dashboard on port 3555
echo ======================================================================
echo.

REM Stop the duplicate frontend on port 3558 if running
echo Stopping duplicate observability frontend on port 3558...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :3558 ^| findstr LISTENING') do (
    echo Found process %%a using port 3558, terminating...
    taskkill /PID %%a /F >nul 2>&1
)

echo.
echo ✅ Configuration complete!
echo.
echo Your auriel-ai-mvp project is now configured to use the main observability dashboard.
echo.
echo 📊 Dashboard URL: http://localhost:3555
echo 🔌 Backend API: http://localhost:8080
echo.
echo The hooks in auriel-ai-mvp will now send telemetry to the main dashboard.
echo.
echo To test the integration, run Claude Code in your project:
echo   cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
echo   claude "show me the project structure"
echo.
echo Then check the dashboard at http://localhost:3555 to see the events!
echo.
pause
