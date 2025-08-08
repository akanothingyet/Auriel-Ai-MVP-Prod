Write-Host "========================================"
Write-Host "Auriel AI MVP - Git Commit Helper" -ForegroundColor Cyan
Write-Host "========================================"
Write-Host ""

# Display repository info
Write-Host "Repository Info:" -ForegroundColor Yellow
Write-Host "  Branch: " -NoNewline
git branch --show-current
Write-Host "  Remote: https://github.com/akanothingyet/auriel-ai-mvp.git"
Write-Host ""

# Check for uncommitted changes
Write-Host "Checking for changes..." -ForegroundColor Yellow
$status = git status --porcelain

if ($status.Count -eq 0) {
    Write-Host "No changes to commit!" -ForegroundColor Green
    Write-Host "Your working directory is clean."
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit
}

# Display current status
Write-Host "Current changes:" -ForegroundColor Yellow
Write-Host "----------------------------------------"
git status --short
Write-Host "----------------------------------------"
Write-Host ""

# Count changes
$modifiedFiles = ($status | Where-Object { $_ -match '^ M' }).Count
$newFiles = ($status | Where-Object { $_ -match '^\?\?' }).Count
$deletedFiles = ($status | Where-Object { $_ -match '^ D' }).Count

Write-Host "Summary:" -ForegroundColor Cyan
Write-Host "  Modified files: $modifiedFiles"
Write-Host "  New files: $newFiles"
Write-Host "  Deleted files: $deletedFiles"
Write-Host ""

# Ask to continue
$continue = Read-Host "Do you want to stage all changes and commit? (y/n)"
if ($continue -ne 'y') {
    Write-Host "Commit cancelled." -ForegroundColor Yellow
    exit
}

# Stage all changes
Write-Host ""
Write-Host "Staging all changes..." -ForegroundColor Yellow
git add .
Write-Host "✓ All changes staged!" -ForegroundColor Green
Write-Host ""

# Get commit message
$commitMsg = Read-Host "Enter your commit message (or press Enter for default)"
if ([string]::IsNullOrWhiteSpace($commitMsg)) {
    $commitMsg = "Update auriel-ai-mvp - $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
}

# Commit changes
Write-Host ""
Write-Host "Committing changes..." -ForegroundColor Yellow
git commit -m "$commitMsg"
Write-Host ""

# Check if commit was successful
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Changes committed successfully!" -ForegroundColor Green
    Write-Host ""
    
    # Ask to push
    $pushChanges = Read-Host "Do you want to push to GitHub? (y/n)"
    if ($pushChanges -eq 'y') {
        Write-Host ""
        Write-Host "Pushing to origin/agents-only..." -ForegroundColor Yellow
        git push origin agents-only
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "========================================"
            Write-Host "✓ Successfully pushed to GitHub!" -ForegroundColor Green
            Write-Host "========================================"
            Write-Host ""
            Write-Host "View your repository at:" -ForegroundColor Cyan
            Write-Host "https://github.com/akanothingyet/auriel-ai-mvp/tree/agents-only"
        } else {
            Write-Host ""
            Write-Host "❌ Push failed. Please check your connection and credentials." -ForegroundColor Red
        }
    } else {
        Write-Host ""
        Write-Host "Changes committed locally but not pushed." -ForegroundColor Yellow
        Write-Host "To push later, run: git push origin agents-only" -ForegroundColor Cyan
    }
} else {
    Write-Host "❌ Commit failed. Please check the error messages above." -ForegroundColor Red
}

Write-Host ""
Read-Host "Press Enter to exit"
