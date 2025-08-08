# Git Commands Quick Reference for Auriel AI MVP

## Current Setup
- **Branch**: agents-only
- **Remote**: https://github.com/akanothingyet/auriel-ai-mvp.git

## Basic Commands

### 1. Check Status
```bash
git status
```

### 2. Stage Changes
```bash
# Stage all changes
git add .

# Stage specific files
git add filename.ext

# Stage all Python files
git add *.py
```

### 3. Commit Changes
```bash
git commit -m "Your commit message here"
```

### 4. Push to GitHub
```bash
# Push to current branch (agents-only)
git push origin agents-only

# Force push (use with caution!)
git push -f origin agents-only
```

## Common Workflows

### Quick Commit & Push (All Changes)
```bash
git add .
git commit -m "Update auriel-ai-mvp"
git push origin agents-only
```

### Commit Specific Files
```bash
git add README.md DEPLOYMENT_GUIDE.md
git commit -m "Update documentation"
git push origin agents-only
```

### Check What Will Be Committed
```bash
git status
git diff --staged
```

### Undo Staging
```bash
# Unstage all files
git reset

# Unstage specific file
git reset filename.ext
```

### View Commit History
```bash
git log --oneline -10
```

### Switch Branches
```bash
# Switch to main branch
git checkout main

# Switch back to agents-only
git checkout agents-only

# Create and switch to new branch
git checkout -b feature/new-feature
```

### Pull Latest Changes
```bash
git pull origin agents-only
```

## Troubleshooting

### If Push is Rejected
```bash
# Pull first, then push
git pull origin agents-only
git push origin agents-only
```

### Check Remote Configuration
```bash
git remote -v
```

### View All Branches
```bash
# Local branches
git branch

# All branches (including remote)
git branch -a
```

## Tips
1. Always check `git status` before committing
2. Write clear, descriptive commit messages
3. Commit frequently with logical chunks of work
4. Pull before pushing to avoid conflicts
5. Use `.gitignore` to exclude files (already configured)

## Using the Helper Scripts
- **Windows Command Prompt**: Run `commit-to-github.bat`
- **PowerShell**: Run `.\commit-to-github.ps1`
