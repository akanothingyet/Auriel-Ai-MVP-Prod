Write-Host "Auriel AI Frontend Startup Script" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan
Write-Host ""

# Check if port 3000 is in use
$port3000 = Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue
if ($port3000) {
    Write-Host "Port 3000 is currently in use. Stopping existing process..." -ForegroundColor Yellow
    $port3000 | ForEach-Object {
        Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 2
}

# Change to frontend directory
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "Starting Auriel AI Frontend on port 3000..." -ForegroundColor Green
Write-Host "Access the frontend at: http://localhost:3000" -ForegroundColor Green
Write-Host ""

# Start the development server
npm run dev