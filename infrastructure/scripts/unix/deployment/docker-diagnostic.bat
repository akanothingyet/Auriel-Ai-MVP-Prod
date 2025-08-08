@echo off
echo Docker Service Diagnostic
echo =========================
echo.

echo 1. Checking Docker CLI...
docker --version
echo.

echo 2. Checking Docker Service Status...
sc query com.docker.service
echo.

echo 3. Checking Docker Desktop Processes...
wmic process where "name like '%docker%'" get name,processid
echo.

echo 4. Attempting to start Docker service (requires admin)...
net start com.docker.service
echo.

echo 5. Testing Docker connectivity...
docker ps
echo.

echo 6. Available system memory...
systeminfo | findstr "Available Physical Memory"
echo.

pause