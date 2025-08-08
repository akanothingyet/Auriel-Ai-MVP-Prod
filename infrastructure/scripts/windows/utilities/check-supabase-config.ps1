#!/usr/bin/env pwsh

Write-Host "🔍 Finding Supabase Configuration" -ForegroundColor Green
Write-Host ""

# Check if Supabase is running
$supabaseKong = docker ps --filter "name=kong" --format "{{.Names}}" | Select-String "kong"
if (-not $supabaseKong) {
    Write-Host "⚠️  Supabase doesn't appear to be running" -ForegroundColor Yellow
    Write-Host "You may need to add Supabase to your docker-compose.yml" -ForegroundColor Yellow
} else {
    Write-Host "✅ Supabase Kong gateway found" -ForegroundColor Green
}

# Check for Supabase environment variables
Write-Host "`n📋 Checking for Supabase environment variables..." -ForegroundColor Cyan

$envFile = ".env"
if (Test-Path $envFile) {
    $envContent = Get-Content $envFile
    $supabaseUrl = $envContent | Select-String "SUPABASE_URL"
    $supabaseAnonKey = $envContent | Select-String "SUPABASE_ANON_KEY"
    $supabaseServiceKey = $envContent | Select-String "SUPABASE_SERVICE_ROLE_KEY"
    
    if ($supabaseUrl) {
        Write-Host "Found SUPABASE_URL: $supabaseUrl" -ForegroundColor Green
    } else {
        Write-Host "❌ SUPABASE_URL not found in .env" -ForegroundColor Red
    }
    
    if ($supabaseAnonKey) {
        Write-Host "Found SUPABASE_ANON_KEY: [HIDDEN]" -ForegroundColor Green
    } else {
        Write-Host "❌ SUPABASE_ANON_KEY not found in .env" -ForegroundColor Red
    }
}

# Get Supabase keys from running instance
Write-Host "`n🔑 Attempting to get Supabase keys from running instance..." -ForegroundColor Cyan

# Check docker compose for Supabase services
$dockerComposeFile = "docker-compose.yml"
if (Test-Path $dockerComposeFile) {
    $composeContent = Get-Content $dockerComposeFile -Raw
    if ($composeContent -match "supabase") {
        Write-Host "✅ Found Supabase in docker-compose.yml" -ForegroundColor Green
        
        # Try to get logs for JWT secret
        Write-Host "`nChecking Supabase logs for configuration..." -ForegroundColor Cyan
        docker compose logs supabase-kong | Select-String "anon key" | Select-Object -First 5
    } else {
        Write-Host "⚠️  Supabase not found in docker-compose.yml" -ForegroundColor Yellow
        Write-Host "You'll need to add Supabase services to your docker-compose.yml" -ForegroundColor Yellow
    }
}

Write-Host "`n📝 Next Steps:" -ForegroundColor Yellow
Write-Host "1. If Supabase is not set up, add it to your docker-compose.yml" -ForegroundColor White
Write-Host "2. Get the anon key from Supabase dashboard or logs" -ForegroundColor White
Write-Host "3. Add to your .env file:" -ForegroundColor White
Write-Host "   SUPABASE_URL=http://localhost:54321" -ForegroundColor Gray
Write-Host "   SUPABASE_ANON_KEY=your-anon-key-here" -ForegroundColor Gray
Write-Host "   SUPABASE_SERVICE_ROLE_KEY=your-service-key-here" -ForegroundColor Gray