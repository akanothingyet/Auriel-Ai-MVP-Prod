# 🎯 Auriel AI Partial Commit & Deployment System

## Overview

I've created a complete system for you and your friend to work on different parts of the Auriel AI project without having to commit or download the entire codebase each time.

## 📁 Created Tools

### 1. **Partial Commit Helper** (Python - Cross-platform)
- **File**: `.claude/partial-commit-helper.py`
- **Usage**: `python .claude/partial-commit-helper.py`
- Features:
  - Auto-detects which components have changes
  - Commits only specific components
  - Generates deployment instructions
  - Creates component-specific branches

### 2. **Quick Commit Tool** (Windows)
- **File**: `.claude/partial-commit.bat`
- **Usage**: Double-click or run `.claude\partial-commit.bat`
- Simple menu for Windows users

### 3. **Shell Script** (Linux/Mac)
- **File**: `.claude/partial-commit.sh`
- **Usage**: `./.claude/partial-commit.sh`
- Bash version with color output

### 4. **Comprehensive Guides**
- `.claude/PARTIAL_COMMIT_GUIDE.md` - Detailed instructions
- `.claude/PARTIAL_DEPLOYMENT_VISUAL_GUIDE.md` - Visual workflow

## 🚀 Quick Start

### For You (Making Changes):

#### Step 1: Work on your component
```bash
# Example: Edit AI orchestration files
# Make your changes to services/ai_orchestration/
```

#### Step 2: Commit only that component
```bash
# Windows:
.claude\partial-commit.bat
# Select: 1 (AI Orchestration)

# OR Python (any platform):
python .claude/partial-commit-helper.py
# Select: 2 (Commit specific component)

# OR Manual:
git add services/ai_orchestration/
git commit -m "feat(ai): improve performance"
git push origin feature/ai-improvement
```

### For Your Friend (Deploying):

#### Option 1: Get only the files they need
```bash
# Fetch available updates
git fetch origin

# See what changed
git diff HEAD origin/feature/ai-improvement --name-only

# Get ONLY the AI files
git checkout origin/feature/ai-improvement -- services/ai_orchestration/

# Deploy just AI
python scripts/deploy_ai_orchestration.py
docker-compose up -d ai-orchestrator
```

#### Option 2: Cherry-pick specific commits
```bash
# See commits
git log origin/feature/ai-improvement --oneline

# Pick the one they want
git cherry-pick abc1234
```

## 📦 Component Breakdown

The tools recognize these components:

1. **ai-orchestration**: AI system files
2. **video-processing**: Video pipeline
3. **frontend**: UI/Dashboard
4. **database**: SQL/Migrations
5. **docker**: Infrastructure
6. **directus**: CMS
7. **terminal-X**: Specific terminals
8. **monitoring**: Logging/metrics

## 💡 Best Practices

### 1. Branch Naming
```bash
feature/component-description
fix/component-issue
deploy/component-version
```

### 2. Commit Messages
```bash
feat(ai): add new feature
fix(video): resolve memory leak
perf(frontend): optimize loading
docs(api): update endpoints
```

### 3. Communication
After pushing, tell your friend:
- Which branch has changes
- Which component was updated
- Any special deployment steps

## 🔧 Example Workflows

### Scenario: You fix AI, friend deploys immediately
```bash
# You:
git checkout -b fix/ai-memory-leak
# fix code
python .claude/partial-commit-helper.py
# Commit AI only, push

# Friend:
git fetch origin
git checkout origin/fix/ai-memory-leak -- services/ai_orchestration/
docker-compose restart ai-orchestrator
```

### Scenario: Work on multiple components, deploy separately
```bash
# You:
# Work on AI
git add services/ai_orchestration/
git commit -m "feat(ai): phase 1"

# Work on frontend
git add app/frontend/
git commit -m "feat(frontend): phase 2"

git push origin feature/multi-update

# Friend deploys AI first:
git fetch origin
git cherry-pick <ai-commit-hash>
docker-compose up -d ai-orchestrator

# Later, friend deploys frontend:
git cherry-pick <frontend-commit-hash>
npm run build && docker-compose up -d frontend
```

## 🛠️ Tool Commands Reference

### Partial Commit Helper (Python)
- **Show changes**: Option 1
- **Commit component**: Option 2
- **Manual staging**: Option 3
- **Create branch**: Option 4
- **Generate instructions**: Option 5

### Quick Commands
```bash
# See what you changed
git status

# See detailed changes
git diff

# Add specific directory
git add services/ai_orchestration/

# Add specific file
git add path/to/file.py

# Interactive add
git add -i

# Commit with message
git commit -m "type(scope): description"

# Push to branch
git push origin branch-name
```

## 📝 Notes

- All session tracking files are git-ignored
- The tools work with your existing Git setup
- No external dependencies required
- Works with your Docker deployment

## 🤝 Collaboration Tips

1. **Communicate via PR descriptions**
2. **Use feature flags for gradual rollout**
3. **Test locally before pushing**
4. **Document deployment steps**
5. **Tag stable versions**

---

With this system, you can:
- ✅ Work on components independently
- ✅ Commit only what you changed
- ✅ Your friend deploys only what's ready
- ✅ No full repository downloads
- ✅ No Docker rebuilds for unchanged services

Let me know if you'd like to customize any of these tools for your specific workflow!
