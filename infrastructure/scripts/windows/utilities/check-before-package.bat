@echo off
REM Pre-packaging checker for Auriel AI Docker setup

echo ===================================
echo Auriel AI Docker Pre-Package Check
echo ===================================
echo.

set "errors=0"

REM Check for Docker
docker --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed or not in PATH
    set /a errors+=1
) else (
    echo [OK] Docker is installed
)

REM Check for required files
echo.
echo Checking required files...

if exist "docker\docker-compose.yml" (
    echo [OK] docker\docker-compose.yml found
) else (
    echo [ERROR] docker\docker-compose.yml not found
    set /a errors+=1
)

if exist ".env.template" (
    echo [OK] .env.template found
) else (
    echo [WARNING] .env.template not found - will create from .env if exists
)

if exist "docker\deploy.sh" (
    echo [OK] docker\deploy.sh found
) else (
    echo [ERROR] docker\deploy.sh not found
    set /a errors+=1
)

if exist "requirements.txt" (
    echo [OK] requirements.txt found
) else (
    echo [ERROR] requirements.txt not found
    set /a errors+=1
)

REM Check for sensitive files
echo.
echo Checking for sensitive data...

if exist ".env" (
    echo [WARNING] .env file exists - make sure it doesn't contain real passwords!
    echo          The packager will create a sanitized template version
)

REM Check Docker images
echo.
echo Checking Docker images...
docker images | findstr auriel >nul 2>&1
if errorlevel 1 (
    echo [INFO] No Auriel Docker images found locally
    echo        Images will need to be built on the target machine
) else (
    echo [OK] Auriel Docker images found
    echo     You can optionally export these during packaging
)

REM Summary
echo.
echo ===================================
if %errors% equ 0 (
    echo Status: READY TO PACKAGE
    echo.
    echo You can now run package-docker.bat to create the shareable package
) else (
    echo Status: ERRORS FOUND
    echo.
    echo Please fix the errors above before packaging
)
echo ===================================
echo.
pause