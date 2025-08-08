@echo off
REM =============================================================================
REM Auriel AI Startup Script (Windows)
REM =============================================================================
REM This script provides easy startup of Auriel AI services on Windows
REM with proper dependency management and health checking.
REM
REM Usage: start-auriel.bat [profile] [options]
REM
REM Profiles:
REM   core       : Start only core services (postgres, redis, directus)
REM   production : Start production services (default)
REM   monitoring : Start with monitoring services
REM   mcp        : Start with MCP services
REM   full       : Start all services
REM
REM Options:
REM   --build    : Build images before starting
REM   --pull     : Pull latest images before starting
REM   --clean    : Clean up old containers before starting
REM   --wait     : Wait for services to be healthy before returning
REM   --verbose  : Enable verbose output
REM =============================================================================

setlocal enabledelayedexpansion

REM Configuration
set "SCRIPT_DIR=%~dp0"
set "PROFILE=%~1"
if "%PROFILE%"=="" set "PROFILE=production"
set "BUILD=false"
set "PULL=false"
set "CLEAN=false"
set "WAIT=false"
set "VERBOSE=false"
set "COMPOSE_CMD=docker-compose"

REM Parse command line arguments
:parse_args
if "%~2"=="" goto :check_args_done
if "%~2"=="--build" (
    set "BUILD=true"
    shift
    goto :parse_args
)
if "%~2"=="--pull" (
    set "PULL=true"
    shift
    goto :parse_args
)
if "%~2"=="--clean" (
    set "CLEAN=true"
    shift
    goto :parse_args
)
if "%~2"=="--wait" (
    set "WAIT=true"
    shift
    goto :parse_args
)
if "%~2"=="--verbose" (
    set "VERBOSE=true"
    shift
    goto :parse_args
)
if "%~2"=="-h" goto :show_help
if "%~2"=="--help" goto :show_help
echo Unknown option: %~2
echo Use --help for usage information
exit /b 1

:show_help
echo Usage: %~nx0 [profile] [options]
echo.
echo Profiles:
echo   core       : Start only core services (postgres, redis, directus)
echo   production : Start production services (default)
echo   monitoring : Start with monitoring services
echo   mcp        : Start with MCP services
echo   full       : Start all services
echo.
echo Options:
echo   --build    : Build images before starting
echo   --pull     : Pull latest images before starting
echo   --clean    : Clean up old containers before starting
echo   --wait     : Wait for services to be healthy before returning
echo   --verbose  : Enable verbose output
exit /b 0

:check_args_done

REM Change to script directory
cd /d "%SCRIPT_DIR%"

REM Print header
echo Auriel AI Startup Script (Windows)
echo ==================================
echo Profile: %PROFILE%
echo Build: %BUILD%
echo Pull: %PULL%
echo Clean: %CLEAN%
echo Wait: %WAIT%
echo.

REM Check prerequisites
echo [INFO] Checking prerequisites...

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed or not in PATH
    exit /b 1
)

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running
    echo Please start Docker Desktop and try again
    exit /b 1
)

REM Check if docker-compose is available
docker compose version >nul 2>&1
if not errorlevel 1 (
    set "COMPOSE_CMD=docker compose"
) else (
    docker-compose --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Docker Compose is not available
        exit /b 1
    )
)

REM Check if .env file exists
if not exist ".env" (
    echo [WARNING] .env file not found. Creating from template...
    if exist ".env.template" (
        copy ".env.template" ".env" >nul
        echo [INFO] Please edit .env file with your configuration
    ) else (
        echo [ERROR] No .env.template found. Please create .env file manually
        exit /b 1
    )
)

echo [SUCCESS] Prerequisites check passed

REM Clean up old containers
if "%CLEAN%"=="true" (
    echo [INFO] Cleaning up old containers...
    
    REM Stop and remove old containers
    for /f "tokens=*" %%i in ('docker ps -aq --filter "name=auriel" 2^>nul') do (
        docker stop %%i >nul 2>&1
        docker rm %%i >nul 2>&1
    )
    
    REM Prune unused networks
    docker network prune -f >nul 2>&1
    
    echo [SUCCESS] Cleanup completed
)

REM Create required networks
echo [INFO] Creating required networks...

docker network inspect auriel-network >nul 2>&1
if errorlevel 1 (
    docker network create auriel-network --driver bridge >nul
    echo [SUCCESS] Created network: auriel-network
)

docker network inspect auriel-monitoring >nul 2>&1
if errorlevel 1 (
    docker network create auriel-monitoring --driver bridge >nul
    echo [SUCCESS] Created network: auriel-monitoring
)

docker network inspect mcp-network >nul 2>&1
if errorlevel 1 (
    docker network create mcp-network --driver bridge >nul
    echo [SUCCESS] Created network: mcp-network
)

REM Pull or build images
if "%PULL%"=="true" (
    echo [INFO] Pulling latest images...
    if "%PROFILE%"=="core" (
        %COMPOSE_CMD% -f docker/docker-compose-minimal.yml pull
    ) else if "%PROFILE%"=="production" (
        %COMPOSE_CMD% -f docker/docker-compose.yml pull
    ) else if "%PROFILE%"=="monitoring" (
        %COMPOSE_CMD% -f docker/docker-compose.yml pull
    ) else if "%PROFILE%"=="mcp" (
        %COMPOSE_CMD% -f docker/docker-compose.ai-orchestration.yml pull
    ) else if "%PROFILE%"=="full" (
        %COMPOSE_CMD% -f docker/docker-compose.yml -f docker/docker-compose.ai-orchestration.yml pull
    )
    echo [SUCCESS] Images pulled successfully
)

if "%BUILD%"=="true" (
    echo [INFO] Building custom images...
    if "%PROFILE%"=="core" (
        %COMPOSE_CMD% -f docker/docker-compose-minimal.yml build
    ) else if "%PROFILE%"=="production" (
        %COMPOSE_CMD% -f docker/docker-compose.yml build
    ) else if "%PROFILE%"=="monitoring" (
        %COMPOSE_CMD% -f docker/docker-compose.yml build
    ) else if "%PROFILE%"=="mcp" (
        %COMPOSE_CMD% -f docker/docker-compose.ai-orchestration.yml build
    ) else if "%PROFILE%"=="full" (
        %COMPOSE_CMD% -f docker/docker-compose.yml -f docker/docker-compose.ai-orchestration.yml build
    )
    echo [SUCCESS] Images built successfully
)

REM Start services based on profile
echo [INFO] Starting Auriel AI services with profile: %PROFILE%

if "%PROFILE%"=="core" (
    echo [INFO] Starting core services (PostgreSQL, Redis, Directus)...
    %COMPOSE_CMD% -f docker/docker-compose-minimal.yml up -d
) else if "%PROFILE%"=="production" (
    echo [INFO] Starting production services...
    %COMPOSE_CMD% -f docker/docker-compose.yml up -d
) else if "%PROFILE%"=="monitoring" (
    echo [INFO] Starting production services with monitoring...
    %COMPOSE_CMD% -f docker/docker-compose.yml up -d
) else if "%PROFILE%"=="mcp" (
    echo [INFO] Starting MCP services...
    %COMPOSE_CMD% -f docker/docker-compose.ai-orchestration.yml up -d
) else if "%PROFILE%"=="full" (
    echo [INFO] Starting all services...
    REM Start in order: core -> production -> ai orchestration
    %COMPOSE_CMD% -f docker/docker-compose-minimal.yml up -d
    timeout /t 10 /nobreak >nul
    %COMPOSE_CMD% -f docker/docker-compose.yml up -d
    timeout /t 10 /nobreak >nul
    %COMPOSE_CMD% -f docker/docker-compose.ai-orchestration.yml up -d
) else (
    echo [ERROR] Unknown profile: %PROFILE%
    echo [INFO] Available profiles: core, production, monitoring, mcp, full
    exit /b 1
)

echo [SUCCESS] Services started successfully

REM Give services a moment to start
timeout /t 5 /nobreak >nul

REM Wait for services to be healthy
if "%WAIT%"=="true" (
    echo [INFO] Waiting for services to be healthy...
    
    set /a max_attempts=60
    set /a attempt=1
    
    :health_check_loop
    if !attempt! gtr !max_attempts! goto :health_check_timeout
    
    echo [INFO] Health check attempt !attempt!/!max_attempts!...
    
    if exist "docker\docker-health-check.sh" (
        bash docker/docker-health-check.sh --json >nul 2>&1
        if not errorlevel 1 (
            echo [SUCCESS] All services are healthy!
            goto :health_check_done
        )
    ) else (
        REM Basic health check - count unhealthy containers
        set /a unhealthy_count=0
        for /f %%i in ('docker ps --filter "health=unhealthy" -q 2^>nul ^| find /c /v ""') do set /a unhealthy_count=%%i
        
        set /a starting_count=0
        for /f %%i in ('docker ps --filter "health=starting" -q 2^>nul ^| find /c /v ""') do set /a starting_count=%%i
        
        if !unhealthy_count! equ 0 if !starting_count! equ 0 (
            echo [SUCCESS] All services appear to be running!
            goto :health_check_done
        )
    )
    
    timeout /t 10 /nobreak >nul
    set /a attempt+=1
    goto :health_check_loop
    
    :health_check_timeout
    echo [WARNING] Health check timeout reached. Some services may still be starting.
    echo [INFO] Run 'docker\docker-health-check.sh' to check service status
    
    :health_check_done
)

REM Display service information
echo [INFO] Service Information:
echo.

REM Show running containers
echo Running containers:
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | findstr auriel
if errorlevel 1 echo No Auriel containers running
echo.

REM Show service URLs based on profile
if "%PROFILE%"=="core" goto :show_core_urls
if "%PROFILE%"=="production" goto :show_production_urls
if "%PROFILE%"=="monitoring" goto :show_monitoring_urls
if "%PROFILE%"=="mcp" goto :show_mcp_urls
if "%PROFILE%"=="full" goto :show_all_urls

:show_core_urls
:show_production_urls
echo Service URLs:
echo   Directus CMS:        http://localhost:8055
echo   Supabase Studio:     http://localhost:54321
echo   Upload Handler:      http://localhost:3002
echo   PostgreSQL:          localhost:5432
echo   Redis Node 1:        localhost:7001
echo   Redis Node 2:        localhost:7002
echo   Redis Node 3:        localhost:7003
echo.
if "%PROFILE%"=="production" goto :show_info_footer
if "%PROFILE%"=="monitoring" goto :show_monitoring_urls
if "%PROFILE%"=="full" goto :show_monitoring_urls

:show_monitoring_urls
echo Monitoring URLs:
echo   Grafana:             http://localhost:3001
echo   Prometheus:          http://localhost:9090
echo   AlertManager:        http://localhost:9093
echo.
if "%PROFILE%"=="monitoring" goto :show_info_footer
if "%PROFILE%"=="full" goto :show_mcp_urls

:show_mcp_urls
echo MCP Service URLs:
echo   Temporal Web:        http://localhost:8088
echo   RabbitMQ Management: http://localhost:15672
echo   MLflow:              http://localhost:5000
echo   MinIO Console:       http://localhost:9001
echo   Jaeger:              http://localhost:16686
echo.
goto :show_info_footer

:show_all_urls
echo Service URLs:
echo   Directus CMS:        http://localhost:8055
echo   Supabase Studio:     http://localhost:54321
echo   Upload Handler:      http://localhost:3002
echo   PostgreSQL:          localhost:5432
echo   Redis Node 1:        localhost:7001
echo   Redis Node 2:        localhost:7002
echo   Redis Node 3:        localhost:7003
echo.
echo Monitoring URLs:
echo   Grafana:             http://localhost:3001
echo   Prometheus:          http://localhost:9090
echo   AlertManager:        http://localhost:9093
echo.
echo MCP Service URLs:
echo   Temporal Web:        http://localhost:8088
echo   RabbitMQ Management: http://localhost:15672
echo   MLflow:              http://localhost:5000
echo   MinIO Console:       http://localhost:9001
echo   Jaeger:              http://localhost:16686
echo.

:show_info_footer
echo [INFO] To check service health: docker\docker-health-check.sh
echo [INFO] To stop services: docker-compose down
echo [INFO] To view logs: docker-compose logs -f [service_name]

echo.
echo [SUCCESS] Auriel AI startup completed!

REM If not waiting, remind user about health check
if "%WAIT%"=="false" (
    echo [INFO] Services are starting up. Run 'docker\docker-health-check.sh' to check status.
)

exit /b 0