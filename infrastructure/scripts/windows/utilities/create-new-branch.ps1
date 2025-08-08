Write-Host "========================================"
Write-Host "Create New Branch with Current Project" -ForegroundColor Cyan
Write-Host "========================================"
Write-Host ""

# Show current status
Write-Host "Current branch: " -NoNewline
$currentBranch = git branch --show-current
Write-Host $currentBranch -ForegroundColor Yellow
Write-Host ""

# Suggest branch names
Write-Host "Suggested branch names:" -ForegroundColor Green
Write-Host "  - auriel-$(Get-Date -Format 'yyyy-MM-dd')"
Write-Host "  - mvp-backup-$(Get-Date -Format 'yyyyMMdd')"
Write-Host "  - feature/auriel-latest"
Write-Host "  - development"
Write-Host "  - production-ready"
Write-Host ""

# Get branch name
$branchName = Read-Host "Enter your new branch name"
if ([string]::IsNullOrWhiteSpace($branchName)) {
    Write-Host "❌ Branch name cannot be empty!" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit
}

# Validate branch name
if ($branchName -match '[^a-zA-Z0-9\-_/]') {
    Write-Host "⚠️  Warning: Branch name contains special characters" -ForegroundColor Yellow
    $continue = Read-Host "Continue anyway? (y/n)"
    if ($continue -ne 'y') {
        exit
    }
}

# Check if branch exists
$branchExists = git show-ref --verify --quiet "refs/heads/$branchName" 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "⚠️  Branch '$branchName' already exists locally!" -ForegroundColor Yellow
    $overwrite = Read-Host "Delete and recreate it? (y/n)"
    if ($overwrite -eq 'y') {
        git branch -D $branchName
    } else {
        Write-Host "Cancelled." -ForegroundColor Yellow
        exit
    }
}

# Create new branch
Write-Host ""
Write-Host "Creating new branch '$branchName'..." -ForegroundColor Yellow
git checkout -b $branchName

# Show what will be committed
Write-Host ""
Write-Host "Files to be committed:" -ForegroundColor Yellow
Write-Host "----------------------------------------"
git status --short
Write-Host "----------------------------------------"
Write-Host ""

# Count files
$status = git status --porcelain
$fileCount = ($status | Measure-Object).Count
Write-Host "Total files: $fileCount" -ForegroundColor Cyan
Write-Host ""

# Confirm
$continue = Read-Host "Commit all files to '$branchName'? (y/n)"
if ($continue -ne 'y') {
    Write-Host "Switching back to $currentBranch..." -ForegroundColor Yellow
    git checkout $currentBranch
    exit
}

# Stage and commit
Write-Host ""
Write-Host "Staging all files..." -ForegroundColor Yellow
git add .
Write-Host "✓ Files staged!" -ForegroundColor Green

$commitMsg = Read-Host "Enter commit message (or Enter for default)"
if ([string]::IsNullOrWhiteSpace($commitMsg)) {
    $commitMsg = "Initial commit to $branchName - $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
}

Write-Host ""
Write-Host "Committing..." -ForegroundColor Yellow
git commit -m "$commitMsg"

# Push to GitHub
Write-Host ""
Write-Host "========================================"
Write-Host "Ready to push to GitHub" -ForegroundColor Green
Write-Host "This creates: origin/$branchName"
Write-Host "========================================"
Write-Host ""

$push = Read-Host "Push to GitHub? (y/n)"
if ($push -eq 'y') {
    Write-Host ""
    Write-Host "Pushing to origin/$branchName..." -ForegroundColor Yellow
    git push -u origin $branchName
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "========================================"
        Write-Host "✓ SUCCESS! New branch created on GitHub!" -ForegroundColor Green
        Write-Host "========================================"
        Write-Host ""
        Write-Host "Branch URL:" -ForegroundColor Cyan
        Write-Host "https://github.com/akanothingyet/auriel-ai-mvp/tree/$branchName" -ForegroundColor White
        Write-Host ""
        Write-Host "You are now on branch: $branchName" -ForegroundColor Green
    } else {
        Write-Host "❌ Push failed!" -ForegroundColor Red
    }
} else {
    Write-Host ""
    Write-Host "Committed locally to: $branchName" -ForegroundColor Yellow
    Write-Host "To push later: git push -u origin $branchName" -ForegroundColor Cyan
}

Write-Host ""
Read-Host "Press Enter to exit"
