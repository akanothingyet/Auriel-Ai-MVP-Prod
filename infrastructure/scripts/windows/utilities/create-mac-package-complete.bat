@echo off
REM Complete Package Creator for Mac Users (Run from Windows)
REM =========================================================

echo.
echo Creating Complete Auriel AI Docker Package for Mac Users...
echo ==========================================================
echo.

REM Navigate to the package directory
cd auriel-ai-docker-package-mac

REM Create the zip file
echo Creating zip archive...
powershell -Command "Compress-Archive -Path * -DestinationPath ..\auriel-ai-docker-package-mac-complete.zip -Force"

echo.
echo Package created successfully!
echo.
echo =====================================
echo PACKAGE READY: auriel-ai-docker-package-mac-complete.zip
echo =====================================
echo.
echo Instructions for your Mac friend:
echo.
echo 1. Send them the file: auriel-ai-docker-package-mac-complete.zip
echo.
echo 2. They should run these commands:
echo    $ cd ~/Downloads
echo    $ unzip auriel-ai-docker-package-mac-complete.zip
echo    $ cd auriel-ai-docker-package-mac
echo    $ chmod +x *.sh
echo    $ ./setup-docker.sh
echo.
echo 3. After setup, they can use:
echo    $ ./quick-start.sh      # Start core services
echo    $ ./troubleshoot.sh     # Diagnose issues
echo    $ ./stop-all.sh         # Stop everything
echo.
echo File size and transfer options:
powershell -Command "(Get-Item ..\auriel-ai-docker-package-mac-complete.zip).Length / 1KB"
echo KB
echo.
echo Transfer options for this file:
echo - Email (if under 25MB)
echo - Google Drive / Dropbox
echo - WeTransfer
echo - USB drive
echo.
pause