#!/usr/bin/env pwsh

Write-Host "🔍 Checking Auriel AI Platform Dependencies" -ForegroundColor Green
Write-Host ""

# Check if npm packages are installed
$requiredPackages = @("chalk", "cli-table3")
$missingPackages = @()

foreach ($package in $requiredPackages) {
    $packagePath = "node_modules\$package"
    if (Test-Path $packagePath) {
        Write-Host "✅ $package is installed" -ForegroundColor Green
    } else {
        Write-Host "❌ $package is NOT installed" -ForegroundColor Red
        $missingPackages += $package
    }
}

if ($missingPackages.Count -gt 0) {
    Write-Host "`n⚠️  Missing packages detected!" -ForegroundColor Yellow
    Write-Host "Run the following command to install:" -ForegroundColor White
    Write-Host "npm install" -ForegroundColor Cyan
    Write-Host ""
}

# Check PostgreSQL connection
Write-Host "`n🔍 Checking PostgreSQL Connection..." -ForegroundColor Cyan
$pgRunning = docker ps --filter "name=postgres" --format "{{.Names}}" | Select-String "postgres"

if ($pgRunning) {
    Write-Host "✅ PostgreSQL container is running" -ForegroundColor Green
    
    # Test connection
    $testQuery = "SELECT version();"
    try {
        $result = docker compose exec -T postgres psql -U postgres -d auriel_ai_db -t -c "$testQuery" 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ PostgreSQL connection successful" -ForegroundColor Green
            Write-Host "   Version: $($result.Trim())" -ForegroundColor Gray
        } else {
            Write-Host "❌ PostgreSQL connection failed" -ForegroundColor Red
        }
    } catch {
        Write-Host "❌ Could not connect to PostgreSQL" -ForegroundColor Red
    }
} else {
    Write-Host "❌ PostgreSQL container is not running" -ForegroundColor Red
    Write-Host "   Run: docker compose up -d" -ForegroundColor Yellow
}

Write-Host "`n📋 Quick Start Commands:" -ForegroundColor Yellow
Write-Host "1. Install dependencies: " -NoNewline
Write-Host "npm install" -ForegroundColor Cyan
Write-Host "2. Run PostgreSQL monitor: " -NoNewline
Write-Host "npm run monitor-pg" -ForegroundColor Cyan
Write-Host "3. Test real-time updates: " -NoNewline
Write-Host "npm run monitor-pg -- --test" -ForegroundColor Cyan
Write-Host ""