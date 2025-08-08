Write-Host "🔍 Checking Auriel AI Platform Services..." -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
$dockerRunning = $false
try {
    docker version | Out-Null
    $dockerRunning = $true
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running or not installed" -ForegroundColor Red
    Write-Host "   Please start Docker Desktop" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "📦 Checking container status:" -ForegroundColor Cyan
docker compose ps

Write-Host ""
Write-Host "🌐 Checking service endpoints:" -ForegroundColor Cyan

# Check PostgreSQL
try {
    Test-NetConnection -ComputerName localhost -Port 5432 -WarningAction SilentlyContinue | Out-Null
    Write-Host "✅ PostgreSQL (port 5432) is accessible" -ForegroundColor Green
} catch {
    Write-Host "❌ PostgreSQL (port 5432) is not accessible" -ForegroundColor Red
}

# Check Directus
try {
    $directusResponse = Invoke-WebRequest -Uri "http://localhost:8055/server/ping" -UseBasicParsing -ErrorAction SilentlyContinue
    Write-Host "✅ Directus (port 8055) is accessible" -ForegroundColor Green
} catch {
    Write-Host "❌ Directus (port 8055) is not accessible" -ForegroundColor Red
}

# Check Supabase Kong
try {
    $supabaseResponse = Invoke-WebRequest -Uri "http://localhost:54321/" -UseBasicParsing -ErrorAction SilentlyContinue
    Write-Host "✅ Supabase Kong (port 54321) is accessible" -ForegroundColor Green
} catch {
    if ($_.Exception.Response.StatusCode -eq 404) {
        Write-Host "✅ Supabase Kong (port 54321) is accessible (404 is normal)" -ForegroundColor Green
    } else {
        Write-Host "❌ Supabase Kong (port 54321) is not accessible" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "💡 Next steps:" -ForegroundColor Cyan
Write-Host "1. If services are down, run: docker compose up -d"
Write-Host "2. Check logs: docker compose logs directus"
Write-Host "3. Access Directus UI: http://localhost:8055"
Write-Host "4. Run connection test: npm run test-connection"
