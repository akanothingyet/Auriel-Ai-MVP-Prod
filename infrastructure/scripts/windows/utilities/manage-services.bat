@echo off
echo Auriel AI - Service Management
echo ==============================
echo.
echo 1. Start All Services
echo 2. Stop All Services  
echo 3. Restart All Services
echo 4. View Service Status
echo 5. View Service Logs
echo 6. Health Check
echo 7. Exit
echo.

set /p choice="Enter your choice (1-7): "

if "%choice%"=="1" goto start
if "%choice%"=="2" goto stop
if "%choice%"=="3" goto restart
if "%choice%"=="4" goto status
if "%choice%"=="5" goto logs
if "%choice%"=="6" goto health
if "%choice%"=="7" goto exit
goto menu

:start
echo Starting all services...
docker-compose -f docker-compose.production.yml up -d
goto end

:stop
echo Stopping all services...
docker-compose -f docker-compose.production.yml down
goto end

:restart
echo Restarting all services...
docker-compose -f docker-compose.production.yml restart
goto end

:status
echo Service Status:
echo ===============
docker-compose -f docker-compose.production.yml ps
echo.
echo Container Resource Usage:
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"
goto end

:logs
set /p service="Enter service name (or press Enter for all): "
if "%service%"=="" (
    docker-compose -f docker-compose.production.yml logs -f --tail=50
) else (
    docker-compose -f docker-compose.production.yml logs -f --tail=50 %service%
)
goto end

:health
echo Health Check Results:
echo ====================
echo.
echo Postgres Health:
docker-compose -f docker-compose.production.yml exec postgres pg_isready -U postgres || echo "Postgres: UNHEALTHY"
echo.
echo Redis Cluster Health:
docker-compose -f docker-compose.production.yml exec redis-node-1 redis-cli -p 7001 ping || echo "Redis Node 1: UNHEALTHY"
docker-compose -f docker-compose.production.yml exec redis-node-2 redis-cli -p 7002 ping || echo "Redis Node 2: UNHEALTHY" 
docker-compose -f docker-compose.production.yml exec redis-node-3 redis-cli -p 7003 ping || echo "Redis Node 3: UNHEALTHY"
echo.
echo Directus Health:
curl -f http://localhost:8055/server/health >nul 2>&1 && echo "Directus: HEALTHY" || echo "Directus: UNHEALTHY"
echo.
echo Upload Handler Health:
curl -f http://localhost:3002/health >nul 2>&1 && echo "Upload Handler: HEALTHY" || echo "Upload Handler: UNHEALTHY"
goto end

:exit
exit /b 0

:end
echo.
pause
goto menu