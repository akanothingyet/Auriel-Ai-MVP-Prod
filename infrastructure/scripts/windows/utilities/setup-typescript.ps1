# Setup script for Auriel AI Platform TypeScript client

Write-Host "🚀 Setting up Auriel AI Platform TypeScript client..." -ForegroundColor Cyan
Write-Host ""

# Install npm dependencies
Write-Host "📦 Installing npm packages..." -ForegroundColor Yellow
npm install

Write-Host ""
Write-Host "✅ Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Make sure Docker services are running: docker compose up -d"
Write-Host "2. Test the connection: npm run dev src/test-connection.ts"
Write-Host "3. Build the TypeScript files: npm run build"
Write-Host ""
Write-Host "Example usage:" -ForegroundColor Cyan
Write-Host "  - Check src/example-usage.ts for usage examples"
Write-Host "  - Run: npm run dev src/example-usage.ts"
