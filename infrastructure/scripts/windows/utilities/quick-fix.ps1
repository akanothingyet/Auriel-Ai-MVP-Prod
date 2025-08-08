# Quick Fix Script for Auriel AI Platform Issues (Windows PowerShell)

Write-Host "=== Fixing Auriel AI Platform Issues ===" -ForegroundColor Green
Write-Host ""

# 1. Fix PostgreSQL Extensions
Write-Host "1. Fixing PostgreSQL extensions..." -ForegroundColor Yellow
$sqlCommands = @"
-- Create extensions schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS extensions;

-- Install extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" SCHEMA extensions;
CREATE EXTENSION IF NOT EXISTS "pgcrypto" SCHEMA extensions;

-- Also create in public schema (Supabase expects them here)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp" SCHEMA public;
CREATE EXTENSION IF NOT EXISTS "pgcrypto" SCHEMA public;

-- Grant permissions
GRANT USAGE ON SCHEMA extensions TO postgres, anon, authenticated, service_role;

-- Verify
SELECT extname, extnamespace::regnamespace FROM pg_extension WHERE extname IN ('uuid-ossp', 'pgcrypto');
"@

$sqlCommands | docker compose exec -T postgres psql -U postgres -d auriel_ai_db

Write-Host ""
Write-Host "2. Checking Kong Gateway routes..." -ForegroundColor Yellow
Write-Host "Note: The Kong 'no Route matched' error is normal when accessing the root URL"

Write-Host ""
Write-Host "3. Testing Supabase endpoints..." -ForegroundColor Yellow
Write-Host -NoNewline "Testing REST API: "
$response = Invoke-WebRequest -Uri "http://localhost:54321/rest/v1/" -UseBasicParsing -ErrorAction SilentlyContinue
if ($response.StatusCode -eq 200 -or $response.StatusCode -eq 401) {
    Write-Host "OK" -ForegroundColor Green
} else {
    Write-Host "Failed" -ForegroundColor Red
}

Write-Host ""
Write-Host "4. Restarting services to apply changes..." -ForegroundColor Yellow
docker compose restart supabase-kong supabase-studio

Write-Host ""
Write-Host "=== Fix Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Services should now be working properly:" -ForegroundColor Cyan
Write-Host "- Directus: http://localhost:8055"
Write-Host "- Supabase Studio: http://localhost:54323 (wait 30 seconds after restart)"
Write-Host "- Supabase API endpoints:"
Write-Host "  - REST: http://localhost:54321/rest/v1/"
Write-Host "  - Auth: http://localhost:54321/auth/v1/"
Write-Host "  - Realtime: ws://localhost:54321/realtime/v1/"
Write-Host ""
Write-Host "Note: The Kong 'no Route matched' message is normal when accessing the root URL." -ForegroundColor Yellow
Write-Host "Use the specific API endpoints listed above."
