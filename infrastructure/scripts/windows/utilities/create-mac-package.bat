@echo off
REM Package Creator for Auriel AI Docker - Mac Version
REM ===================================================

echo Creating Auriel AI Docker Package for Mac...

REM Copy docker directory
echo Copying Docker configurations...
xcopy /E /I /Y ..\docker auriel-ai-docker-package-mac\docker

REM Copy config directory
echo Copying service configurations...
xcopy /E /I /Y ..\config auriel-ai-docker-package-mac\config

REM Create a note about missing files
echo Creating notes file...
(
echo IMPORTANT: Configuration Files Needed
echo ====================================
echo.
echo The following configuration files need to be created:
echo.
echo 1. config/nginx/nginx.conf
echo 2. config/postgres/postgresql.conf
echo 3. config/redis/redis-cluster.conf
echo 4. config/prometheus/prometheus.yml
echo.
echo You can find templates for these in the main project repository.
echo Or use the default configurations from the Docker images.
) > auriel-ai-docker-package-mac\CONFIGURATION_NOTES.txt

REM Create the archive
echo.
echo Creating zip archive...
powershell Compress-Archive -Path auriel-ai-docker-package-mac -DestinationPath auriel-ai-docker-package-mac.zip -Force

echo.
echo ✅ Package created successfully!
echo.
echo The package is ready at: auriel-ai-docker-package-mac.zip
echo.
echo Send this file to your Mac friend along with these instructions:
echo 1. Extract the zip file
echo 2. Open Terminal and navigate to the extracted folder
echo 3. Run: chmod +x *.sh
echo 4. Run: ./setup-docker.sh
echo.
pause