# Creating a New Branch - Quick Guide

## Using the Scripts

### Windows Command Prompt:
```bash
create-new-branch.bat
```

### PowerShell (with suggestions):
```powershell
.\create-new-branch.ps1
```

## Manual Commands

### Quick Version:
```bash
# Create and switch to new branch
git checkout -b your-branch-name

# Add all files
git add .

# Commit
git commit -m "Your message"

# Push to GitHub
git push -u origin your-branch-name
```

### Step by Step:
```bash
# 1. Create a new branch (replace 'your-branch-name')
git checkout -b your-branch-name

# 2. Verify you're on the new branch
git branch

# 3. Stage all your files
git add .

# 4. Commit with a message
git commit -m "Initial commit of auriel-ai-mvp"

# 5. Push to GitHub (creates the branch there)
git push -u origin your-branch-name
```

## Branch Name Suggestions

Good branch names for your situation:
- `auriel-2025-01-31`
- `mvp-stable`
- `production-ready`
- `feature/complete-auriel`
- `release/v1.0`
- `backup-20250131`

## What This Does

✅ Creates a brand new branch  
✅ Commits all your current files  
✅ Pushes to GitHub as a new branch  
❌ Does NOT pull any files  
❌ Does NOT affect other branches  
❌ Does NOT merge with anything  

## After Creating

Your new branch will appear at:
```
https://github.com/akanothingyet/auriel-ai-mvp/tree/your-branch-name
```

You can always switch back to your original branch:
```bash
git checkout agents-only
```
