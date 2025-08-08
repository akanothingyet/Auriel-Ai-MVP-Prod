#!/usr/bin/env pwsh

Write-Host "🔧 Fixing Supabase Real-time Configuration" -ForegroundColor Green
Write-Host ""

# Check if PostgreSQL container is running
$pgContainer = docker ps --filter "name=postgres" --format "{{.Names}}" | Select-String "postgres"
if (-not $pgContainer) {
    Write-Host "❌ PostgreSQL container is not running!" -ForegroundColor Red
    Write-Host "Run 'docker compose up -d' first" -ForegroundColor Yellow
    exit 1
}

Write-Host "1️⃣ Checking current configuration..." -ForegroundColor Cyan
docker compose exec -T postgres psql -U postgres -d auriel_ai_db -f - < check-wal-settings.sql

Write-Host "`n2️⃣ Applying real-time configuration fixes..." -ForegroundColor Cyan
docker compose exec -T postgres psql -U postgres -d auriel_ai_db -f - < fix-realtime-config.sql

Write-Host "`n3️⃣ Checking if PostgreSQL restart is needed..." -ForegroundColor Cyan
$walLevel = docker compose exec -T postgres psql -U postgres -d auriel_ai_db -t -c "SHOW wal_level;" | ForEach-Object { $_.Trim() }

if ($walLevel -ne "logical") {
    Write-Host "⚠️  PostgreSQL restart required to apply wal_level change!" -ForegroundColor Yellow
    $restart = Read-Host "Restart PostgreSQL now? (y/n)"
    
    if ($restart -eq 'y') {
        Write-Host "Restarting PostgreSQL..." -ForegroundColor Cyan
        docker compose restart postgres
        Write-Host "Waiting for PostgreSQL to be ready..." -ForegroundColor Cyan
        Start-Sleep -Seconds 10
        
        # Wait for PostgreSQL to be ready
        $attempts = 0
        while ($attempts -lt 30) {
            $isReady = docker compose exec -T postgres pg_isready -U postgres 2>$null
            if ($LASTEXITCODE -eq 0) {
                Write-Host "✅ PostgreSQL is ready!" -ForegroundColor Green
                break
            }
            Write-Host "." -NoNewline
            Start-Sleep -Seconds 1
            $attempts++
        }
        Write-Host ""
    }
}

Write-Host "`n4️⃣ Running real-time configuration check..." -ForegroundColor Cyan
cd src
npx ts-node check-realtime-config.ts
cd ..

Write-Host "`n✅ Real-time configuration fix completed!" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Check if your monitoring script now receives real-time updates" -ForegroundColor White
Write-Host "2. If not, check Supabase logs: docker compose logs supabase-kong" -ForegroundColor White