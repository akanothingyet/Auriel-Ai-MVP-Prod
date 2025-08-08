@echo off
REM =============================================================================
REM Auriel AI Emergency Reset Script
REM =============================================================================
REM This script performs a complete reset of the Auriel AI platform
REM WARNING: This will destroy all data and containers!
REM =============================================================================

setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "BACKUP_DIR=%SCRIPT_DIR%emergency-backup-%date:~-4,4%%date:~-10,2%%date:~-7,2%-%time:~0,2%%time:~3,2%%time:~6,2%"
set "BACKUP_DIR=%BACKUP_DIR: =0%"

echo ============================================================================
echo 🚨 AURIEL AI EMERGENCY RESET
echo ============================================================================
echo.
echo WARNING: This will completely reset the Auriel AI platform!
echo This action will:
echo   - Stop all running containers
echo   - Remove all Auriel containers and volumes
echo   - Delete all uploaded videos and processed content
echo   - Reset all databases
echo   - Clean Docker networks and images
echo.
echo A backup will be created at: %BACKUP_DIR%
echo.
set /p confirm="Are you sure you want to continue? (type 'RESET' to confirm): "

if /i not "%confirm%"=="RESET" (
    echo Emergency reset cancelled.
    pause
    exit /b 0
)

echo.
echo ============================================================================
echo 📦 PHASE 1: Creating Emergency Backup
echo ============================================================================

REM Create backup directory
mkdir "%BACKUP_DIR%" 2>nul

REM Backup environment files
echo [INFO] Backing up environment files...
for %%f in (docker\.env frontend\.env.local "AURIEL AI\.env" .env) do (
    if exist "%%f" (
        copy "%%f" "%BACKUP_DIR%\" >nul 2>&1
        echo   ✓ Backed up %%f
    )
)

REM Backup configuration files
echo [INFO] Backing up configuration files...
if exist "config" (
    xcopy "config" "%BACKUP_DIR%\config" /E /I /Q >nul 2>&1
    echo   ✓ Backed up config directory
)

REM Backup database (if possible)
echo [INFO] Attempting database backup...
docker exec auriel-postgres pg_dump auriel_ai_db > "%BACKUP_DIR%\database_backup.sql" 2>nul
if %errorlevel% equ 0 (
    echo   ✓ Database backup created
) else (
    echo   ⚠ Database backup failed (container may not be running)
)

REM Backup important logs
echo [INFO] Backing up logs...
for %%f in (*.log ai_systems_activation.log auriel_startup.log) do (
    if exist "%%f" (
        copy "%%f" "%BACKUP_DIR%\" >nul 2>&1
        echo   ✓ Backed up %%f
    )
)

echo ✅ Backup completed: %BACKUP_DIR%

echo.
echo ============================================================================
echo 🛑 PHASE 2: Stopping All Services
echo ============================================================================

echo [INFO] Stopping all Auriel services...

REM Stop Docker Compose services
cd /d "%SCRIPT_DIR%docker" 2>nul
if exist "docker-compose.yml" (
    echo [INFO] Stopping Docker Compose services...
    docker-compose -f docker-compose.yml down --remove-orphans >nul 2>&1
    docker-compose -f docker-compose.core.yml down --remove-orphans >nul 2>&1
    docker-compose -f docker-compose.production.yml down --remove-orphans >nul 2>&1
    docker-compose -f docker-compose.monitoring.yml down --remove-orphans >nul 2>&1
    echo   ✓ Docker Compose services stopped
)

cd /d "%SCRIPT_DIR%"

REM Stop all Auriel containers
echo [INFO] Stopping all Auriel containers...
for /f "tokens=*" %%i in ('docker ps -q --filter "name=auriel" 2^>nul') do (
    docker stop %%i >nul 2>&1
    echo   ✓ Stopped container %%i
)

REM Kill processes using Auriel ports
echo [INFO] Killing processes on Auriel ports...
for %%p in (3010 8000 8001 8055 8080 54321 54323 9000 9001) do (
    for /f "tokens=5" %%a in ('netstat -aon ^| findstr :%%p ^| findstr LISTENING 2^>nul') do (
        taskkill /PID %%a /F >nul 2>&1
        echo   ✓ Killed process on port %%p
    )
)

echo ✅ All services stopped

echo.
echo ============================================================================
echo 🗑️ PHASE 3: Removing Containers and Volumes
echo ============================================================================

echo [INFO] Removing all Auriel containers...
for /f "tokens=*" %%i in ('docker ps -aq --filter "name=auriel" 2^>nul') do (
    docker rm -f %%i >nul 2>&1
    echo   ✓ Removed container %%i
)

echo [INFO] Removing all Auriel volumes...
for /f "tokens=*" %%i in ('docker volume ls -q --filter "name=auriel" 2^>nul') do (
    docker volume rm %%i >nul 2>&1
    echo   ✓ Removed volume %%i
)

echo [INFO] Removing Auriel networks...
for %%n in (auriel-network auriel-monitoring mcp-network) do (
    docker network rm %%n >nul 2>&1
    echo   ✓ Removed network %%n
)

echo ✅ Containers and volumes removed

echo.
echo ============================================================================
echo 🧹 PHASE 4: Cleaning Docker System
echo ============================================================================

echo [INFO] Cleaning Docker system...

REM Remove unused containers
docker container prune -f >nul 2>&1
echo   ✓ Removed unused containers

REM Remove unused volumes
docker volume prune -f >nul 2>&1
echo   ✓ Removed unused volumes

REM Remove unused networks
docker network prune -f >nul 2>&1
echo   ✓ Removed unused networks

REM Remove unused images (optional - commented out to preserve base images)
REM docker image prune -f >nul 2>&1
REM echo   ✓ Removed unused images

echo ✅ Docker system cleaned

echo.
echo ============================================================================
echo 📁 PHASE 5: Cleaning Local Data
echo ============================================================================

echo [INFO] Cleaning local data directories...

REM Remove uploaded files
if exist "data\uploads" (
    rmdir /s /q "data\uploads" >nul 2>&1
    echo   ✓ Removed uploads directory
)

REM Remove processed files
if exist "data\processed" (
    rmdir /s /q "data\processed" >nul 2>&1
    echo   ✓ Removed processed directory
)

REM Remove temp files
if exist "data\temp" (
    rmdir /s /q "data\temp" >nul 2>&1
    echo   ✓ Removed temp directory
)

REM Remove logs
for %%f in (*.log) do (
    if exist "%%f" (
        del "%%f" >nul 2>&1
        echo   ✓ Removed log file %%f
    )
)

REM Remove node_modules (optional)
if exist "frontend\node_modules" (
    echo [INFO] Removing frontend node_modules...
    rmdir /s /q "frontend\node_modules" >nul 2>&1
    echo   ✓ Removed frontend node_modules
)

REM Remove Python cache
for /d /r %%d in (__pycache__) do (
    if exist "%%d" (
        rmdir /s /q "%%d" >nul 2>&1
        echo   ✓ Removed Python cache %%d
    )
)

echo ✅ Local data cleaned

echo.
echo ============================================================================
echo 🔄 PHASE 6: Resetting Configuration
echo ============================================================================

echo [INFO] Resetting configuration files...

REM Reset environment files to templates
if exist "docker\.env.template" (
    copy "docker\.env.template" "docker\.env" >nul 2>&1
    echo   ✓ Reset docker/.env from template
)

if exist "frontend\.env.example" (
    copy "frontend\.env.example" "frontend\.env.local" >nul 2>&1
    echo   ✓ Reset frontend/.env.local from example
)

if exist "AURIEL AI\.env.template" (
    copy "AURIEL AI\.env.template" "AURIEL AI\.env" >nul 2>&1
    echo   ✓ Reset AURIEL AI/.env from template
)

echo ✅ Configuration reset

echo.
echo ============================================================================
echo ✅ EMERGENCY RESET COMPLETED
echo ============================================================================
echo.
echo 📦 Backup Location: %BACKUP_DIR%
echo.
echo The Auriel AI platform has been completely reset.
echo To restore the system:
echo.
echo 1. Review and update environment files:
echo    - docker\.env
echo    - frontend\.env.local
echo    - AURIEL AI\.env
echo.
echo 2. Start the system:
echo    .\start-auriel-complete.bat
echo.
echo 3. Or use the clean build option:
echo    .\start-auriel-complete.bat --clean --build --wait
echo.
echo 📋 Post-Reset Checklist:
echo   □ Update environment files with your settings
echo   □ Restore any custom configurations
echo   □ Re-upload test videos
echo   □ Verify all services are working
echo   □ Run health check: python health-check-complete.py
echo.
echo 🆘 If you need to restore from backup:
echo   - Environment files are in: %BACKUP_DIR%
echo   - Database backup: %BACKUP_DIR%\database_backup.sql
echo   - Logs are available for troubleshooting
echo.
echo ============================================================================

echo.
echo Emergency reset completed successfully!
echo Press any key to exit...
pause >nul
exit /b 0