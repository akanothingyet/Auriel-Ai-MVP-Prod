@echo off
echo Docker Desktop Restart Guide
echo ===========================
echo.

echo Current memory status:
systeminfo | findstr "Available Physical Memory"
echo.

echo Step 1: Stopping Docker Desktop processes...
taskkill /f /im "Docker Desktop.exe" >nul 2>&1
taskkill /f /im "com.docker.backend.exe" >nul 2>&1
taskkill /f /im "com.docker.proxy.exe" >nul 2>&1
taskkill /f /im "vpnkit.exe" >nul 2>&1
timeout /t 5 >nul

echo Step 2: Cleaning up Docker resources...
docker system prune -f >nul 2>&1
docker network prune -f >nul 2>&1

echo Step 3: Manual Steps Required
echo ==============================
echo.
echo 1. Open Docker Desktop from Start Menu or Desktop
echo 2. Wait for Docker Engine to fully start (usually 30-60 seconds)
echo 3. Look for "Docker Desktop is running" in system tray
echo 4. Verify Docker is working by opening PowerShell and running:
echo    docker --version
echo.

echo Step 4: After Docker Desktop is running, execute:
echo    startup-services.bat
echo.

echo Memory after cleanup:
systeminfo | findstr "Available Physical Memory"
echo.

echo IMPORTANT: Do not run any Docker commands until Docker Desktop
echo has fully started and shows "running" status in the system tray.
echo.
pause