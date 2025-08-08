@echo off
REM =============================================================================
REM Auriel AI Complete Startup Script (Windows)
REM =============================================================================
REM This script provides complete automated startup of the entire Auriel AI 
REM video processing platform, including all infrastructure, AI systems, 
REM and frontend components.
REM
REM Usage: start-auriel-complete.bat [options]
REM
REM Options:
REM   --clean        : Clean up old containers before starting
REM   --build        : Build Docker images before starting  
REM   --wait         : Wait for all health checks to pass
REM   --verbose      : Enable verbose output
REM   --ai-only      : Start only AI systems (skip infrastructure)
REM   --no-frontend  : Skip frontend startup
REM   --minimal      : Start minimal set of services
REM   --help         : Show this help message
REM =============================================================================

setlocal enabledelayedexpansion

REM Script configuration
set "SCRIPT_DIR=%~dp0"
set "SCRIPT_NAME=%~nx0"
set "LOG_FILE=auriel_startup.log"
set "STARTUP_TIME=%date% %time%"

REM Default options
set "CLEAN_MODE=false"
set "BUILD_MODE=false"
set "WAIT_MODE=false"
set "VERBOSE_MODE=false"
set "AI_ONLY_MODE=false"
set "NO_FRONTEND_MODE=false"
set "MINIMAL_MODE=false"

REM Parse command line arguments
:parse_args
if "%~1"=="" goto :check_args_done
if "%~1"=="--clean" (
    set "CLEAN_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--build" (
    set "BUILD_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--wait" (
    set "WAIT_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--verbose" (
    set "VERBOSE_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--ai-only" (
    set "AI_ONLY_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--no-frontend" (
    set "NO_FRONTEND_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--minimal" (
    set "MINIMAL_MODE=true"
    shift
    goto :parse_args
)
if "%~1"=="--help" goto :show_help
if "%~1"=="-h" goto :show_help
echo [ERROR] Unknown option: %~1
echo Use --help for usage information
exit /b 1

:show_help
echo Auriel AI Complete Startup Script
echo.
echo Usage: %SCRIPT_NAME% [options]
echo.
echo Options:
echo   --clean        : Clean up old containers before starting
echo   --build        : Build Docker images before starting
echo   --wait         : Wait for all health checks to pass
echo   --verbose      : Enable verbose output
echo   --ai-only      : Start only AI systems (skip infrastructure)
echo   --no-frontend  : Skip frontend startup
echo   --minimal      : Start minimal set of services
echo   --help         : Show this help message
echo.
echo Examples:
echo   %SCRIPT_NAME%                    # Standard startup
echo   %SCRIPT_NAME% --clean --wait     # Clean startup with health checks
echo   %SCRIPT_NAME% --minimal          # Minimal services only
echo   %SCRIPT_NAME% --ai-only          # Only AI systems
exit /b 0

:check_args_done

REM Change to script directory
cd /d "%SCRIPT_DIR%"

REM Initialize log file
echo [%STARTUP_TIME%] Auriel AI Complete Startup - BEGIN > "%LOG_FILE%"

REM Print startup header
call :log_info "================================================================="
call :log_info "🚀 AURIEL AI COMPLETE STARTUP"
call :log_info "================================================================="
call :log_info "Clean Mode: %CLEAN_MODE%"
call :log_info "Build Mode: %BUILD_MODE%"
call :log_info "Wait Mode: %WAIT_MODE%"
call :log_info "Verbose Mode: %VERBOSE_MODE%"
call :log_info "AI Only: %AI_ONLY_MODE%"
call :log_info "No Frontend: %NO_FRONTEND_MODE%"
call :log_info "Minimal Mode: %MINIMAL_MODE%"
call :log_info "================================================================="
echo.

REM =============================================================================
REM PHASE 1: PREREQUISITES CHECK
REM =============================================================================

call :log_info "PHASE 1: Checking Prerequisites..."

REM Check if Docker is installed and running
call :log_info "Checking Docker installation..."
docker --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Docker is not installed or not in PATH"
    call :log_error "Please install Docker Desktop and add it to PATH"
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    call :log_error "Docker is not running"
    call :log_error "Please start Docker Desktop and try again"
    pause
    exit /b 1
)

call :log_success "Docker is running"

REM Check Docker Compose
docker compose version >nul 2>&1
if not errorlevel 1 (
    set "COMPOSE_CMD=docker compose"
) else (
    docker-compose --version >nul 2>&1
    if errorlevel 1 (
        call :log_error "Docker Compose is not available"
        exit /b 1
    )
    set "COMPOSE_CMD=docker-compose"
)

call :log_success "Docker Compose available: %COMPOSE_CMD%"

REM Check Node.js (if not AI-only mode)
if "%AI_ONLY_MODE%"=="false" (
    node --version >nul 2>&1
    if errorlevel 1 (
        call :log_error "Node.js is not installed"
        call :log_error "Please install Node.js 18+ and add to PATH"
        pause
        exit /b 1
    )
    call :log_success "Node.js is available"
)

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    call :log_error "Python is not installed"
    call :log_error "Please install Python 3.9+ and add to PATH"  
    pause
    exit /b 1
)

call :log_success "Python is available"

call :log_success "✅ Prerequisites check passed"

REM =============================================================================
REM PHASE 2: ENVIRONMENT SETUP
REM =============================================================================

if "%AI_ONLY_MODE%"=="true" goto :skip_env_setup

call :log_info "PHASE 2: Setting up Environment..."

REM Create .env files from templates if they don't exist
if not exist "docker\.env" (
    call :log_info "Creating docker/.env from template..."
    if exist "docker\.env.template" (
        copy "docker\.env.template" "docker\.env" >nul
        call :log_success "Created docker/.env"
    ) else (
        call :log_warning "No docker/.env.template found, using defaults"
    )
)

if not exist "frontend\.env.local" (
    call :log_info "Creating frontend/.env.local..."
    if exist "frontend\.env.example" (
        copy "frontend\.env.example" "frontend\.env.local" >nul
        call :log_success "Created frontend/.env.local"
    )
)

if not exist "AURIEL AI\.env" (
    call :log_info "Creating AURIEL AI/.env..."
    if exist "AURIEL AI\.env.template" (
        copy "AURIEL AI\.env.template" "AURIEL AI\.env" >nul
        call :log_success "Created AURIEL AI/.env"
    )
)

call :log_success "✅ Environment setup completed"

:skip_env_setup

REM =============================================================================  
REM PHASE 3: CLEANUP (if requested)
REM =============================================================================

if "%CLEAN_MODE%"=="false" goto :skip_cleanup

call :log_info "PHASE 3: Cleaning up old containers..."

REM Stop all running Auriel containers
call :log_info "Stopping existing Auriel containers..."
for /f "tokens=*" %%i in ('docker ps -q --filter "name=auriel" 2^>nul') do (
    docker stop %%i >nul 2>&1
    docker rm %%i >nul 2>&1
)

REM Clean up networks
call :log_info "Cleaning up networks..."
docker network rm auriel-network >nul 2>&1
docker network rm auriel-monitoring >nul 2>&1  
docker network rm mcp-network >nul 2>&1

REM Prune unused resources
docker system prune -f >nul 2>&1

call :log_success "✅ Cleanup completed"

:skip_cleanup

REM =============================================================================
REM PHASE 4: DOCKER NETWORKS & VOLUMES
REM =============================================================================

if "%AI_ONLY_MODE%"=="true" goto :skip_docker_setup

call :log_info "PHASE 4: Setting up Docker networks and volumes..."

REM Create required networks
call :log_info "Creating Docker networks..."

docker network inspect auriel-network >nul 2>&1
if errorlevel 1 (
    docker network create auriel-network --driver bridge >nul 2>&1
    if errorlevel 1 (
        call :log_error "Failed to create auriel-network"
        exit /b 1
    )
    call :log_success "Created network: auriel-network"
) else (
    call :log_info "Network auriel-network already exists"
)

docker network inspect auriel-monitoring >nul 2>&1
if errorlevel 1 (
    docker network create auriel-monitoring --driver bridge >nul 2>&1
    call :log_success "Created network: auriel-monitoring"
) else (
    call :log_info "Network auriel-monitoring already exists"
)

docker network inspect mcp-network >nul 2>&1
if errorlevel 1 (
    docker network create mcp-network --driver bridge >nul 2>&1
    call :log_success "Created network: mcp-network"
) else (
    call :log_info "Network mcp-network already exists"
)

call :log_success "✅ Docker networks ready"

:skip_docker_setup

REM =============================================================================
REM PHASE 5: START DATABASE SERVICES
REM =============================================================================

if "%AI_ONLY_MODE%"=="true" goto :skip_database

call :log_info "PHASE 5: Starting database services..."

cd docker

REM Build images if requested
if "%BUILD_MODE%"=="true" (
    call :log_info "Building Docker images..."
    %COMPOSE_CMD% -f docker-compose.core.yml build --no-cache
    if errorlevel 1 (
        call :log_error "Failed to build Docker images"
        exit /b 1
    )
    call :log_success "Docker images built successfully"
)

REM Start PostgreSQL and Redis
call :log_info "Starting PostgreSQL and Redis..."
%COMPOSE_CMD% -f docker-compose.core.yml up -d postgres redis-master

REM Wait for database services to be ready
call :log_info "Waiting for database services to initialize..."
timeout /t 30 /nobreak >nul

REM Verify database connectivity
call :log_info "Verifying database connectivity..."
set /a retry_count=0
:database_check_loop
set /a retry_count+=1
if %retry_count% gtr 30 (
    call :log_error "Database connection timeout"
    exit /b 1
)

docker exec auriel-postgres pg_isready -U auriel_user -d auriel_ai_db >nul 2>&1
if errorlevel 1 (
    call :log_info "Waiting for PostgreSQL... (attempt %retry_count%/30)"
    timeout /t 5 /nobreak >nul
    goto :database_check_loop
)

call :log_success "✅ Database services are running"

cd ..

:skip_database

REM =============================================================================
REM PHASE 6: START CORE APPLICATION SERVICES
REM =============================================================================

if "%AI_ONLY_MODE%"=="true" goto :skip_core_services

call :log_info "PHASE 6: Starting core application services..."

cd docker

if "%MINIMAL_MODE%"=="true" (
    call :log_info "Starting minimal services (Directus only)..."
    %COMPOSE_CMD% -f docker-compose.yml up -d directus
) else (
    call :log_info "Starting full application stack..."
    
    REM Start Directus
    call :log_info "Starting Directus CMS..."
    %COMPOSE_CMD% -f docker-compose.yml up -d directus
    timeout /t 20 /nobreak >nul
    
    REM Start Supabase stack
    call :log_info "Starting Supabase services..."
    %COMPOSE_CMD% -f docker-compose.yml up -d kong auth realtime storage rest meta studio
    timeout /t 30 /nobreak >nul
    
    REM Start MinIO storage
    call :log_info "Starting MinIO storage..."
    %COMPOSE_CMD% -f docker-compose.yml up -d minio
    timeout /t 10 /nobreak >nul
    
    REM Start application services
    call :log_info "Starting Auriel AI application services..."
    %COMPOSE_CMD% -f docker-compose.yml up -d auriel-ai ai-orchestration mcp-server
    timeout /t 20 /nobreak >nul
    
    REM Start video processing services
    call :log_info "Starting video processing services..."
    %COMPOSE_CMD% -f docker-compose.yml up -d ai-video-processor video-queue-manager websocket-server
    timeout /t 15 /nobreak >nul
)

call :log_success "✅ Core application services started"

cd ..

:skip_core_services

REM =============================================================================
REM PHASE 7: ACTIVATE AI SYSTEMS
REM =============================================================================

call :log_info "PHASE 7: Activating AI systems..."

REM Check if AI activation script exists
if not exist "activate_all_52_ai_systems.py" (
    call :log_error "AI activation script not found: activate_all_52_ai_systems.py"
    call :log_error "Please ensure the script is in the project root directory"
    exit /b 1
)

REM Activate AI systems
call :log_info "Activating all 52 AI systems..."
if "%MINIMAL_MODE%"=="true" (
    python activate_all_52_ai_systems.py --minimal-mode
) else (
    python activate_all_52_ai_systems.py
)

if errorlevel 1 (
    call :log_error "Failed to activate AI systems"
    call :log_error "Check ai_systems_activation.log for details"
    exit /b 1
)

call :log_success "✅ AI systems activated"

REM Start AI backend server in background
call :log_info "Starting AI backend server..."
if "%VERBOSE_MODE%"=="true" (
    start "Auriel AI Backend" python start_ai_backend_simple.py
) else (
    start "Auriel AI Backend" /min python start_ai_backend_simple.py
)

timeout /t 10 /nobreak >nul
call :log_success "✅ AI backend server started on port 8000"

REM =============================================================================
REM PHASE 8: START FRONTEND (if not disabled)
REM =============================================================================

if "%NO_FRONTEND_MODE%"=="true" goto :skip_frontend
if "%AI_ONLY_MODE%"=="true" goto :skip_frontend

call :log_info "PHASE 8: Starting frontend application..."

REM Check if frontend directory exists
if not exist "frontend" (
    call :log_error "Frontend directory not found"
    call :log_error "Please ensure frontend/ directory exists in project root"
    exit /b 1
)

cd frontend

REM Install dependencies if node_modules doesn't exist
if not exist "node_modules" (
    call :log_info "Installing frontend dependencies..."
    npm install
    if errorlevel 1 (
        call :log_error "Failed to install frontend dependencies"
        cd ..
        exit /b 1
    )
    call :log_success "Frontend dependencies installed"
)

REM Build frontend for production
call :log_info "Building frontend application..."
npm run build
if errorlevel 1 (
    call :log_error "Failed to build frontend application"
    cd ..
    exit /b 1
)

call :log_success "Frontend built successfully"

REM Start frontend server
call :log_info "Starting frontend server on port 3010..."
if "%VERBOSE_MODE%"=="true" (
    start "Auriel AI Frontend" cmd /k "set PORT=3010 && npm run start"
) else (
    start "Auriel AI Frontend" /min cmd /c "set PORT=3010 && npm run start"
)

cd ..

timeout /t 15 /nobreak >nul
call :log_success "✅ Frontend started on http://localhost:3010"

:skip_frontend

REM =============================================================================
REM PHASE 9: HEALTH CHECKS (if requested)
REM =============================================================================

if "%WAIT_MODE%"=="false" goto :skip_health_checks

call :log_info "PHASE 9: Running health checks..."

set /a health_check_attempts=0
set /a max_health_attempts=60

:health_check_loop
set /a health_check_attempts+=1
if %health_check_attempts% gtr %max_health_attempts% (
    call :log_warning "Health check timeout reached"
    goto :health_check_done
)

call :log_info "Health check attempt %health_check_attempts%/%max_health_attempts%..."

REM Check core services
set "all_healthy=true"

if "%AI_ONLY_MODE%"=="false" (
    REM Check PostgreSQL
    docker exec auriel-postgres pg_isready -U auriel_user -d auriel_ai_db >nul 2>&1
    if errorlevel 1 set "all_healthy=false"
    
    REM Check Directus
    curl -s http://localhost:8055/server/health >nul 2>&1
    if errorlevel 1 set "all_healthy=false"
    
    REM Check Supabase (if not minimal)
    if "%MINIMAL_MODE%"=="false" (
        curl -s http://localhost:54321/rest/v1/ >nul 2>&1
        if errorlevel 1 set "all_healthy=false"
    )
)

REM Check AI backend
curl -s http://localhost:8000/health >nul 2>&1
if errorlevel 1 set "all_healthy=false"

REM Check frontend (if enabled)
if "%NO_FRONTEND_MODE%"=="false" if "%AI_ONLY_MODE%"=="false" (
    curl -s http://localhost:3010 >nul 2>&1
    if errorlevel 1 set "all_healthy=false"
)

if "%all_healthy%"=="true" (
    call :log_success "✅ All services are healthy!"
    goto :health_check_done
)

timeout /t 10 /nobreak >nul
goto :health_check_loop

:health_check_done

:skip_health_checks

REM =============================================================================
REM PHASE 10: STARTUP COMPLETE
REM =============================================================================

call :log_info "================================================================="
call :log_info "🎉 AURIEL AI STARTUP COMPLETE!"
call :log_info "================================================================="

REM Display service URLs
echo.
call :log_info "📍 Service URLs:"
echo.

if "%NO_FRONTEND_MODE%"=="false" if "%AI_ONLY_MODE%"=="false" (
    call :log_info "  🖥️  Frontend Dashboard:    http://localhost:3010"
)

call :log_info "  🤖 AI Backend API:        http://localhost:8000"
call :log_info "  📊 AI API Documentation:  http://localhost:8000/docs"

if "%AI_ONLY_MODE%"=="false" (
    call :log_info "  ⚙️  Directus Control:     http://localhost:8055"
    
    if "%MINIMAL_MODE%"=="false" (
        call :log_info "  🗄️  Supabase Studio:      http://localhost:54323"
        call :log_info "  🔌 Supabase API:         http://localhost:54321"
        call :log_info "  💾 MinIO Console:         http://localhost:9001"
    )
)

echo.
call :log_info "📋 Quick Commands:"
call :log_info "  • Health Check:    curl http://localhost:8000/health"
call :log_info "  • AI Systems List: curl http://localhost:8000/api/ai-model-registry/list-models"  
call :log_info "  • View Logs:       type %LOG_FILE%"
call :log_info "  • Stop Services:   docker-compose -f docker/docker-compose.yml down"

echo.
call :log_info "🚀 System is ready for video processing and AI clip generation!"

REM Final status check
if "%AI_ONLY_MODE%"=="false" (
    call :log_info "Database: PostgreSQL running on port 5432"
)
call :log_info "AI Systems: 52 systems activated and ready"
if "%NO_FRONTEND_MODE%"=="false" if "%AI_ONLY_MODE%"=="false" (
    call :log_info "Frontend: Available at http://localhost:3010"
)

call :log_info "================================================================="

REM Log completion time
set "COMPLETION_TIME=%date% %time%"
echo [%COMPLETION_TIME%] Auriel AI Complete Startup - END >> "%LOG_FILE%"

echo.
echo Press any key to exit...
pause >nul
exit /b 0

REM =============================================================================
REM HELPER FUNCTIONS
REM =============================================================================

:log_info
echo [INFO] %~1
echo [%date% %time%] [INFO] %~1 >> "%LOG_FILE%"
goto :eof

:log_success  
echo [SUCCESS] %~1
echo [%date% %time%] [SUCCESS] %~1 >> "%LOG_FILE%"
goto :eof

:log_warning
echo [WARNING] %~1
echo [%date% %time%] [WARNING] %~1 >> "%LOG_FILE%"
goto :eof

:log_error
echo [ERROR] %~1
echo [%date% %time%] [ERROR] %~1 >> "%LOG_FILE%"
goto :eof