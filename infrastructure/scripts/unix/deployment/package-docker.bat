@echo off
REM Auriel AI Docker Setup Packager for Windows
REM This script creates a shareable package of your Docker setup

setlocal enabledelayedexpansion

set "PROJECT_ROOT=%~dp0"
set "PACKAGE_NAME=auriel-ai-docker-package"
set "OUTPUT_DIR=%PROJECT_ROOT%%PACKAGE_NAME%"
set "TIMESTAMP=%date:~-4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "TIMESTAMP=!TIMESTAMP: =0!"

echo ===================================
echo Auriel AI Docker Setup Packager
echo ===================================

REM Step 1: Create package directory
echo Creating package directory...
if exist "%OUTPUT_DIR%" rmdir /s /q "%OUTPUT_DIR%"
mkdir "%OUTPUT_DIR%"

REM Step 2: Copy Docker configuration
echo Copying Docker configuration...
xcopy /E /I /Y "%PROJECT_ROOT%docker" "%OUTPUT_DIR%\docker" >nul 2>&1
copy /Y "%PROJECT_ROOT%docker-compose.yml" "%OUTPUT_DIR%\" >nul 2>&1
copy /Y "%PROJECT_ROOT%docker-compose.production.yml" "%OUTPUT_DIR%\" >nul 2>&1

REM Step 3: Copy deployment files
echo Copying deployment files...
mkdir "%OUTPUT_DIR%\deployment"
xcopy /E /I /Y "%PROJECT_ROOT%deployment\docker" "%OUTPUT_DIR%\deployment\docker" >nul 2>&1

REM Step 4: Copy source code
echo Copying source code...
mkdir "%OUTPUT_DIR%\src"
xcopy /E /I /Y "%PROJECT_ROOT%src" "%OUTPUT_DIR%\src" >nul 2>&1

REM Step 5: Copy configuration
echo Copying configuration files...
mkdir "%OUTPUT_DIR%\config"
xcopy /E /I /Y "%PROJECT_ROOT%config" "%OUTPUT_DIR%\config" >nul 2>&1

REM Step 6: Copy requirements
echo Copying requirements...
copy /Y "%PROJECT_ROOT%requirements.txt" "%OUTPUT_DIR%\" >nul 2>&1
xcopy /E /I /Y "%PROJECT_ROOT%requirements" "%OUTPUT_DIR%\requirements" >nul 2>&1

REM Step 7: Copy MCP server if exists
if exist "%PROJECT_ROOT%mcp-server" (
    echo Copying MCP server...
    xcopy /E /I /Y "%PROJECT_ROOT%mcp-server" "%OUTPUT_DIR%\mcp-server" >nul 2>&1
)

REM Step 8: Copy environment template
echo Creating environment template...
if exist "%PROJECT_ROOT%.env.template" (
    copy /Y "%PROJECT_ROOT%.env.template" "%OUTPUT_DIR%\.env.template" >nul 2>&1
) else (
    echo Warning: .env.template not found
)

REM Step 9: Create data directories
echo Creating data directory structure...
mkdir "%OUTPUT_DIR%\data\uploads" 2>nul
mkdir "%OUTPUT_DIR%\data\processed" 2>nul
mkdir "%OUTPUT_DIR%\logs" 2>nul

REM Step 10: Create Windows setup script
echo Creating Windows setup script...
(
echo @echo off
echo echo ===================================
echo echo Auriel AI Docker Quick Setup
echo echo ===================================
echo.
echo REM Check Docker
echo docker --version ^>nul 2^>^&1
echo if errorlevel 1 ^(
echo     echo ERROR: Docker is not installed
echo     echo Please install Docker Desktop from https://docker.com
echo     pause
echo     exit /b 1
echo ^)
echo.
echo echo Prerequisites check passed
echo.
echo REM Setup environment
echo if not exist .env ^(
echo     echo Setting up environment...
echo     copy .env.template .env ^>nul
echo     echo.
echo     echo Please edit .env file with your configuration:
echo     echo   - ADMIN_EMAIL
echo     echo   - ADMIN_PASSWORD
echo     echo   - POSTGRES_PASSWORD
echo     echo   - JWT_SECRET ^(32+ chars^)
echo     echo   - DIRECTUS_KEY ^(32+ chars^)
echo     echo   - DIRECTUS_SECRET ^(32+ chars^)
echo     echo.
echo     notepad .env
echo     echo.
echo     pause
echo ^)
echo.
echo REM Start deployment
echo echo Starting services...
echo cd docker
echo docker-compose up -d
echo.
echo echo ===================================
echo echo Setup complete!
echo echo.
echo echo Services are starting up. This may take 2-3 minutes.
echo echo.
echo echo Access your services at:
echo echo   Main App: http://localhost:5003
echo echo   Directus: http://localhost:8055
echo echo   Supabase: http://localhost:54323
echo echo.
echo echo To check status: docker-compose ps
echo echo To view logs: docker-compose logs
echo pause
) > "%OUTPUT_DIR%\quick-setup.bat"

REM Step 11: Create package info
echo Creating package info...
(
echo Auriel AI Docker Package
echo Created: %date% %time%
echo Version: %TIMESTAMP%
echo.
echo This package contains everything needed to deploy Auriel AI using Docker.
echo.
echo Contents:
echo - Docker configuration files
echo - Docker Compose setup
echo - Source code for building images
echo - Configuration templates
echo - Setup scripts
echo - Documentation
echo.
echo To get started:
echo 1. Run quick-setup.bat
echo 2. Follow the prompts
) > "%OUTPUT_DIR%\README.txt"

REM Step 12: Clean up sensitive files
echo Cleaning up sensitive files...
if exist "%OUTPUT_DIR%\.env" del "%OUTPUT_DIR%\.env"
if exist "%OUTPUT_DIR%\*.log" del "%OUTPUT_DIR%\*.log"

REM Step 13: Create archive
echo Creating archive...
cd "%PROJECT_ROOT%"

REM Use PowerShell to create zip
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path '%PACKAGE_NAME%' -DestinationPath 'auriel-docker-setup-%TIMESTAMP%.zip' -Force"

echo ===================================
echo Package created successfully!
echo.
echo Output files:
echo   - %OUTPUT_DIR%\ (directory)
echo   - auriel-docker-setup-%TIMESTAMP%.zip
echo.
echo Share the .zip file with your friend
echo They should run quick-setup.bat to get started
echo ===================================
pause