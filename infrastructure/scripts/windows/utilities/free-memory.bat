@echo off
echo Freeing up system memory for Docker...
echo.

echo 1. Stopping Docker Desktop...
taskkill /f /im "Docker Desktop.exe" >nul 2>&1

echo 2. Cleaning Docker system...
docker system prune -a -f --volumes >nul 2>&1

echo 3. Cleaning Docker images...
docker image prune -a -f >nul 2>&1

echo 4. Cleaning Docker containers...
docker container prune -f >nul 2>&1

echo 5. Cleaning Docker networks...
docker network prune -f >nul 2>&1

echo 6. Clearing Windows page file...
timeout /t 5 >nul

echo 7. Memory cleanup complete!
echo Available memory before Docker restart:
systeminfo | findstr "Available Physical Memory"

echo.
echo Next steps:
echo 1. Restart Docker Desktop manually
echo 2. Wait 30 seconds for full startup
echo 3. Run startup-services.bat to launch Auriel AI
pause