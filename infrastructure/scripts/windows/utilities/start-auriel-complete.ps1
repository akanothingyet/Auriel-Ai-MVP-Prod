#Requires -Version 5.1
<#
.SYNOPSIS
    Auriel AI Complete Startup Script (PowerShell)

.DESCRIPTION
    Complete automated startup script for the entire Auriel AI video processing platform.
    Handles infrastructure setup, AI system activation, and frontend deployment.

.PARAMETER Clean
    Clean up old containers before starting

.PARAMETER Build
    Build Docker images before starting

.PARAMETER Wait
    Wait for all health checks to pass

.PARAMETER Verbose
    Enable verbose output

.PARAMETER AiOnly
    Start only AI systems (skip infrastructure)

.PARAMETER NoFrontend
    Skip frontend startup

.PARAMETER Minimal
    Start minimal set of services

.EXAMPLE
    .\start-auriel-complete.ps1
    Standard startup with all services

.EXAMPLE
    .\start-auriel-complete.ps1 -Clean -Wait -Verbose
    Clean startup with health checks and verbose output

.EXAMPLE
    .\start-auriel-complete.ps1 -Minimal
    Start only essential services

.EXAMPLE
    .\start-auriel-complete.ps1 -AiOnly
    Start only AI systems
#>

param(
    [switch]$Clean,
    [switch]$Build, 
    [switch]$Wait,
    [switch]$Verbose,
    [switch]$AiOnly,
    [switch]$NoFrontend,
    [switch]$Minimal,
    [switch]$Help
)

# Script configuration
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogFile = Join-Path $ScriptDir "auriel_startup.log"
$StartupTime = Get-Date

# Function definitions
function Write-Log {
    param(
        [string]$Message,
        [ValidateSet("INFO", "SUCCESS", "WARNING", "ERROR")]
        [string]$Level = "INFO"
    )
    
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logEntry = "[$timestamp] [$Level] $Message"
    
    # Color coding for console output
    switch ($Level) {
        "SUCCESS" { Write-Host $logEntry -ForegroundColor Green }
        "WARNING" { Write-Host $logEntry -ForegroundColor Yellow }
        "ERROR" { Write-Host $logEntry -ForegroundColor Red }
        default { Write-Host $logEntry -ForegroundColor White }
    }
    
    # Write to log file
    Add-Content -Path $LogFile -Value $logEntry
}

function Test-Prerequisites {
    Write-Log "Checking prerequisites..." "INFO"
    
    # Check Docker
    try {
        $dockerVersion = docker --version 2>$null
        if (-not $dockerVersion) {
            throw "Docker not found"
        }
        Write-Log "Docker found: $dockerVersion" "SUCCESS"
        
        # Check if Docker is running
        docker info 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "Docker is not running"
        }
        Write-Log "Docker is running" "SUCCESS"
        
    } catch {
        Write-Log "Docker check failed: $_" "ERROR"
        Write-Log "Please install Docker Desktop and ensure it's running" "ERROR"
        exit 1
    }
    
    # Check Docker Compose
    try {
        docker compose version 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $script:ComposeCmd = "docker compose"
        } else {
            docker-compose --version 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $script:ComposeCmd = "docker-compose"
            } else {
                throw "Docker Compose not found"
            }
        }
        Write-Log "Docker Compose available: $script:ComposeCmd" "SUCCESS"
        
    } catch {
        Write-Log "Docker Compose check failed: $_" "ERROR"
        exit 1
    }
    
    # Check Node.js (if not AI-only mode)
    if (-not $AiOnly) {
        try {
            $nodeVersion = node --version 2>$null
            if (-not $nodeVersion) {
                throw "Node.js not found"
            }
            Write-Log "Node.js found: $nodeVersion" "SUCCESS"
            
        } catch {
            Write-Log "Node.js check failed: $_" "ERROR"
            Write-Log "Please install Node.js 18+ and add to PATH" "ERROR"
            exit 1
        }
    }
    
    # Check Python
    try {
        $pythonVersion = python --version 2>$null
        if (-not $pythonVersion) {
            throw "Python not found"
        }
        Write-Log "Python found: $pythonVersion" "SUCCESS"
        
    } catch {
        Write-Log "Python check failed: $_" "ERROR"
        Write-Log "Please install Python 3.9+ and add to PATH" "ERROR"
        exit 1
    }
    
    Write-Log "✅ Prerequisites check passed" "SUCCESS"
}

function Initialize-Environment {
    if ($AiOnly) {
        return
    }
    
    Write-Log "Setting up environment..." "INFO"
    
    # Create .env files from templates
    $envFiles = @(
        @{Source = "docker\.env.template"; Target = "docker\.env"},
        @{Source = "frontend\.env.example"; Target = "frontend\.env.local"},
        @{Source = "AURIEL AI\.env.template"; Target = "AURIEL AI\.env"}
    )
    
    foreach ($envFile in $envFiles) {
        $sourcePath = Join-Path $ScriptDir $envFile.Source
        $targetPath = Join-Path $ScriptDir $envFile.Target
        
        if (-not (Test-Path $targetPath) -and (Test-Path $sourcePath)) {
            Copy-Item $sourcePath $targetPath
            Write-Log "Created $(Split-Path $targetPath -Leaf)" "SUCCESS"
        }
    }
    
    Write-Log "✅ Environment setup completed" "SUCCESS"
}

function Invoke-Cleanup {
    if (-not $Clean) {
        return
    }
    
    Write-Log "Cleaning up old containers..." "INFO"
    
    # Stop and remove Auriel containers
    $aurielContainers = docker ps -aq --filter "name=auriel" 2>$null
    if ($aurielContainers) {
        docker stop $aurielContainers 2>$null | Out-Null
        docker rm $aurielContainers 2>$null | Out-Null
        Write-Log "Stopped and removed existing Auriel containers" "SUCCESS"
    }
    
    # Remove networks
    $networks = @("auriel-network", "auriel-monitoring", "mcp-network")
    foreach ($network in $networks) {
        docker network rm $network 2>$null | Out-Null
    }
    
    # Prune unused resources
    docker system prune -f 2>$null | Out-Null
    
    Write-Log "✅ Cleanup completed" "SUCCESS"
}

function Initialize-DockerNetworks {
    if ($AiOnly) {
        return
    }
    
    Write-Log "Setting up Docker networks..." "INFO"
    
    $networks = @("auriel-network", "auriel-monitoring", "mcp-network")
    
    foreach ($network in $networks) {
        $networkExists = docker network inspect $network 2>$null
        if (-not $networkExists) {
            docker network create $network --driver bridge 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                Write-Log "Created network: $network" "SUCCESS"
            } else {
                Write-Log "Failed to create network: $network" "ERROR"
                exit 1
            }
        } else {
            Write-Log "Network $network already exists" "INFO"
        }
    }
    
    Write-Log "✅ Docker networks ready" "SUCCESS"
}

function Start-DatabaseServices {
    if ($AiOnly) {
        return
    }
    
    Write-Log "Starting database services..." "INFO"
    
    Push-Location (Join-Path $ScriptDir "docker")
    
    try {
        # Build images if requested
        if ($Build) {
            Write-Log "Building Docker images..." "INFO"
            & $script:ComposeCmd -f docker-compose.core.yml build --no-cache
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to build Docker images"
            }
            Write-Log "Docker images built successfully" "SUCCESS"
        }
        
        # Start PostgreSQL and Redis
        Write-Log "Starting PostgreSQL and Redis..." "INFO"
        & $script:ComposeCmd -f docker-compose.core.yml up -d postgres redis-master
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to start database services"
        }
        
        # Wait for database services
        Write-Log "Waiting for database services to initialize..." "INFO"
        Start-Sleep -Seconds 30
        
        # Verify database connectivity
        Write-Log "Verifying database connectivity..." "INFO"
        $retryCount = 0
        $maxRetries = 30
        
        do {
            $retryCount++
            docker exec auriel-postgres pg_isready -U auriel_user -d auriel_ai_db 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                break
            }
            
            if ($retryCount -ge $maxRetries) {
                throw "Database connection timeout"
            }
            
            Write-Log "Waiting for PostgreSQL... (attempt $retryCount/$maxRetries)" "INFO"
            Start-Sleep -Seconds 5
        } while ($true)
        
        Write-Log "✅ Database services are running" "SUCCESS"
        
    } finally {
        Pop-Location
    }
}

function Start-CoreServices {
    if ($AiOnly) {
        return
    }
    
    Write-Log "Starting core application services..." "INFO"
    
    Push-Location (Join-Path $ScriptDir "docker")
    
    try {
        if ($Minimal) {
            Write-Log "Starting minimal services (Directus only)..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d directus
        } else {
            Write-Log "Starting full application stack..." "INFO"
            
            # Start Directus
            Write-Log "Starting Directus CMS..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d directus
            Start-Sleep -Seconds 20
            
            # Start Supabase stack
            Write-Log "Starting Supabase services..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d kong auth realtime storage rest meta studio
            Start-Sleep -Seconds 30
            
            # Start MinIO storage
            Write-Log "Starting MinIO storage..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d minio
            Start-Sleep -Seconds 10
            
            # Start application services
            Write-Log "Starting Auriel AI application services..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d auriel-ai ai-orchestration mcp-server
            Start-Sleep -Seconds 20
            
            # Start video processing services
            Write-Log "Starting video processing services..." "INFO"
            & $script:ComposeCmd -f docker-compose.yml up -d ai-video-processor video-queue-manager websocket-server
            Start-Sleep -Seconds 15
        }
        
        Write-Log "✅ Core application services started" "SUCCESS"
        
    } finally {
        Pop-Location
    }
}

function Start-AiSystems {
    Write-Log "Activating AI systems..." "INFO"
    
    $aiScript = Join-Path $ScriptDir "activate_all_52_ai_systems.py"
    
    if (-not (Test-Path $aiScript)) {
        Write-Log "AI activation script not found: $aiScript" "ERROR"
        exit 1
    }
    
    # Activate AI systems
    Write-Log "Activating all 52 AI systems..." "INFO"
    
    try {
        if ($Minimal) {
            python $aiScript --minimal-mode
        } else {
            python $aiScript
        }
        
        if ($LASTEXITCODE -ne 0) {
            throw "AI systems activation failed"
        }
        
        Write-Log "✅ AI systems activated" "SUCCESS"
        
    } catch {
        Write-Log "Failed to activate AI systems: $_" "ERROR"
        Write-Log "Check ai_systems_activation.log for details" "ERROR"
        exit 1
    }
    
    # Start AI backend server
    Write-Log "Starting AI backend server..." "INFO"
    
    $backendScript = Join-Path $ScriptDir "start_ai_backend_simple.py"
    
    if (Test-Path $backendScript) {
        $processArgs = @{
            FilePath = "python"
            ArgumentList = $backendScript
            WindowStyle = if ($Verbose) { "Normal" } else { "Minimized" }
        }
        Start-Process @processArgs
        
        Start-Sleep -Seconds 10
        Write-Log "✅ AI backend server started on port 8000" "SUCCESS"
    } else {
        Write-Log "AI backend script not found: $backendScript" "WARNING"
    }
}

function Start-Frontend {
    if ($NoFrontend -or $AiOnly) {
        return
    }
    
    Write-Log "Starting frontend application..." "INFO"
    
    $frontendDir = Join-Path $ScriptDir "frontend"
    
    if (-not (Test-Path $frontendDir)) {
        Write-Log "Frontend directory not found" "ERROR"
        return
    }
    
    Push-Location $frontendDir
    
    try {
        # Install dependencies if needed
        if (-not (Test-Path "node_modules")) {
            Write-Log "Installing frontend dependencies..." "INFO"
            npm install
            if ($LASTEXITCODE -ne 0) {
                throw "Failed to install frontend dependencies"
            }
            Write-Log "Frontend dependencies installed" "SUCCESS"
        }
        
        # Build frontend
        Write-Log "Building frontend application..." "INFO"
        npm run build
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to build frontend application"
        }
        Write-Log "Frontend built successfully" "SUCCESS"
        
        # Start frontend server
        Write-Log "Starting frontend server on port 3010..." "INFO"
        
        $env:PORT = "3010"
        $processArgs = @{
            FilePath = "npm"
            ArgumentList = "run", "start"
            WindowStyle = if ($Verbose) { "Normal" } else { "Minimized" }
        }
        Start-Process @processArgs
        
        Start-Sleep -Seconds 15
        Write-Log "✅ Frontend started on http://localhost:3010" "SUCCESS"
        
    } catch {
        Write-Log "Frontend startup failed: $_" "ERROR"
    } finally {
        Pop-Location
    }
}

function Test-ServiceHealth {
    if (-not $Wait) {
        return
    }
    
    Write-Log "Running health checks..." "INFO"
    
    $maxAttempts = 60
    $attempt = 0
    
    do {
        $attempt++
        Write-Log "Health check attempt $attempt/$maxAttempts..." "INFO"
        
        $allHealthy = $true
        
        # Check core services
        if (-not $AiOnly) {
            # PostgreSQL
            docker exec auriel-postgres pg_isready -U auriel_user -d auriel_ai_db 2>$null | Out-Null
            if ($LASTEXITCODE -ne 0) { $allHealthy = $false }
            
            # Directus
            try {
                Invoke-RestMethod -Uri "http://localhost:8055/server/health" -TimeoutSec 5 -ErrorAction Stop | Out-Null
            } catch {
                $allHealthy = $false
            }
            
            # Supabase (if not minimal)
            if (-not $Minimal) {
                try {
                    Invoke-RestMethod -Uri "http://localhost:54321/rest/v1/" -TimeoutSec 5 -ErrorAction Stop | Out-Null
                } catch {
                    $allHealthy = $false
                }
            }
        }
        
        # AI backend
        try {
            Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 5 -ErrorAction Stop | Out-Null
        } catch {
            $allHealthy = $false
        }
        
        # Frontend (if enabled)
        if (-not $NoFrontend -and -not $AiOnly) {
            try {
                Invoke-RestMethod -Uri "http://localhost:3010" -TimeoutSec 5 -ErrorAction Stop | Out-Null
            } catch {
                $allHealthy = $false
            }
        }
        
        if ($allHealthy) {
            Write-Log "✅ All services are healthy!" "SUCCESS"
            return
        }
        
        if ($attempt -ge $maxAttempts) {
            Write-Log "Health check timeout reached" "WARNING"
            return
        }
        
        Start-Sleep -Seconds 10
        
    } while ($true)
}

function Show-CompletionSummary {
    Write-Log "=================================================================" "INFO"
    Write-Log "🎉 AURIEL AI STARTUP COMPLETE!" "SUCCESS"
    Write-Log "=================================================================" "INFO" 
    
    Write-Host ""
    Write-Log "📍 Service URLs:" "INFO"
    Write-Host ""
    
    if (-not $NoFrontend -and -not $AiOnly) {
        Write-Log "  🖥️  Frontend Dashboard:    http://localhost:3010" "INFO"
    }
    
    Write-Log "  🤖 AI Backend API:        http://localhost:8000" "INFO"  
    Write-Log "  📊 AI API Documentation:  http://localhost:8000/docs" "INFO"
    
    if (-not $AiOnly) {
        Write-Log "  ⚙️  Directus Control:     http://localhost:8055" "INFO"
        
        if (-not $Minimal) {
            Write-Log "  🗄️  Supabase Studio:      http://localhost:54323" "INFO"
            Write-Log "  🔌 Supabase API:         http://localhost:54321" "INFO"
            Write-Log "  💾 MinIO Console:         http://localhost:9001" "INFO"
        }
    }
    
    Write-Host ""
    Write-Log "📋 Quick Commands:" "INFO"
    Write-Log "  • Health Check:    Invoke-RestMethod http://localhost:8000/health" "INFO"
    Write-Log "  • AI Systems List: Invoke-RestMethod http://localhost:8000/api/ai-model-registry/list-models" "INFO"
    Write-Log "  • View Logs:       Get-Content $LogFile" "INFO"
    Write-Log "  • Stop Services:   docker-compose -f docker/docker-compose.yml down" "INFO"
    
    Write-Host ""
    Write-Log "🚀 System is ready for video processing and AI clip generation!" "SUCCESS"
    
    # Final status
    if (-not $AiOnly) {
        Write-Log "Database: PostgreSQL running on port 5432" "INFO"
    }
    Write-Log "AI Systems: 52 systems activated and ready" "INFO"
    if (-not $NoFrontend -and -not $AiOnly) {
        Write-Log "Frontend: Available at http://localhost:3010" "INFO"
    }
    
    Write-Log "=================================================================" "INFO"
    
    # Log completion
    $completionTime = Get-Date
    Add-Content -Path $LogFile -Value "[$completionTime] Auriel AI Complete Startup - END"
}

# Main execution
function Main {
    if ($Help) {
        Get-Help $MyInvocation.MyCommand.Path -Full
        return
    }
    
    # Initialize log file
    Set-Location $ScriptDir
    "[$StartupTime] Auriel AI Complete Startup - BEGIN" | Out-File -FilePath $LogFile -Encoding UTF8
    
    # Display startup header
    Write-Log "=================================================================" "INFO"
    Write-Log "🚀 AURIEL AI COMPLETE STARTUP (PowerShell)" "INFO"
    Write-Log "=================================================================" "INFO"
    Write-Log "Clean Mode: $Clean" "INFO"
    Write-Log "Build Mode: $Build" "INFO"
    Write-Log "Wait Mode: $Wait" "INFO"
    Write-Log "Verbose Mode: $Verbose" "INFO"
    Write-Log "AI Only: $AiOnly" "INFO"
    Write-Log "No Frontend: $NoFrontend" "INFO"
    Write-Log "Minimal Mode: $Minimal" "INFO"
    Write-Log "=================================================================" "INFO"
    Write-Host ""
    
    try {
        # Execute startup phases
        Write-Log "PHASE 1: Checking Prerequisites..." "INFO"
        Test-Prerequisites
        
        Write-Log "PHASE 2: Setting up Environment..." "INFO"
        Initialize-Environment
        
        Write-Log "PHASE 3: Cleanup (if requested)..." "INFO"
        Invoke-Cleanup
        
        Write-Log "PHASE 4: Setting up Docker networks..." "INFO"
        Initialize-DockerNetworks
        
        Write-Log "PHASE 5: Starting database services..." "INFO"
        Start-DatabaseServices
        
        Write-Log "PHASE 6: Starting core application services..." "INFO"
        Start-CoreServices
        
        Write-Log "PHASE 7: Activating AI systems..." "INFO"
        Start-AiSystems
        
        Write-Log "PHASE 8: Starting frontend..." "INFO"
        Start-Frontend
        
        Write-Log "PHASE 9: Running health checks..." "INFO"
        Test-ServiceHealth
        
        Write-Log "PHASE 10: Startup complete!" "INFO"
        Show-CompletionSummary
        
    } catch {
        Write-Log "Startup failed: $_" "ERROR"
        Write-Log "Check the log file for details: $LogFile" "ERROR"
        exit 1
    }
}

# Script entry point
if ($MyInvocation.InvocationName -ne '.') {
    Main
}