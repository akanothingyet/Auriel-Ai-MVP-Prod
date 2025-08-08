# Claude-GitHub Integration Guide

## How This Works

Since Claude cannot directly connect to GitHub, this system provides a bridge between Claude's local file access and your Git workflow.

### 1. Start a Session
```bash
# Pull latest changes
git pull origin main

# Create a work branch
python .claude/git_helper.py
# Select option 2: Create work branch
```

### 2. Work with Claude
- Claude can read, write, and modify files in your project
- All changes are tracked in `.claude/session_changes.json`
- Claude will update `.claude/workflow.md` with change summaries

### 3. Review and Commit
```bash
# Use the helper to review changes
python .claude/git_helper.py
# Select option 3: Review session changes

# Commit when ready
# Select option 4: Commit changes
```

### 4. Push to GitHub
```bash
# Push your branch
python .claude/git_helper.py
# Select option 5: Push to remote

# Create PR on GitHub
```

## File Change Tracking

When Claude modifies a file, it can track the change:
```python
# Claude adds this to track changes
# In .claude/session_changes.json
{
  "file": "services/ai_orchestration.py",
  "description": "Optimized AI pipeline performance",
  "timestamp": "2024-07-30T10:30:00"
}
```

## Collaborative Workflow

1. **You**: "Claude, can you optimize the video processing pipeline?"
2. **Claude**: Reads files, makes changes, tracks modifications
3. **You**: Review changes with `git diff`
4. **You**: Commit and push using the helper tool
5. **Friend**: Pulls your branch and reviews

## Best Practices

1. **Always create a branch** before starting work with Claude
2. **Review all changes** before committing
3. **Use descriptive commit messages**
4. **Create small, focused PRs**
5. **Keep `.claude/` directory in `.gitignore`

## Quick Commands

```bash
# See what Claude changed
git status
git diff

# Quick commit all Claude changes
git add -A && git commit -m "feat: improvements via Claude"

# Push to your branch
git push origin HEAD
```

## Limitations

- Claude cannot:
  - Make commits directly
  - Push to GitHub
  - Create PRs
  - Access private repos
  - See GitHub issues/PRs

- Claude can:
  - Read/write local files
  - Create helper scripts
  - Track changes
  - Generate commit messages
  - Help with code review prep
