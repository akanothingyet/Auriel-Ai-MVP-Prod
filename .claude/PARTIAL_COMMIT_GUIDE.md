# Partial Commit & Deployment Guide for Auriel AI

## Quick Start: Commit Only What You Changed

### Method 1: Using the Helper Tool
```bash
python .claude/partial-commit-helper.py
# Select option 2: Commit specific component
# Choose the component you worked on
```

### Method 2: Manual Selective Commits

#### Commit Only AI Orchestration Changes:
```bash
# Stage only AI orchestration files
git add services/ai_orchestration/
git add config/ai_orchestration.yaml
git add scripts/deploy_ai_orchestration.py

# Commit with clear message
git commit -m "update(ai-orchestration): optimize pipeline performance"

# Push to specific branch
git push origin feature/ai-orchestration-update
```

#### Commit Only Frontend Changes:
```bash
# Stage frontend files
git add app/frontend/
git add src/
git add components/
git add package.json

# Commit
git commit -m "fix(frontend): update dashboard UI components"
git push origin feature/frontend-updates
```

## For Your Friend: Pull & Deploy Specific Parts

### Option 1: Cherry-Pick Specific Commits
```bash
# See available commits
git fetch origin
git log origin/main --oneline

# Cherry-pick only the commits they need
git cherry-pick <commit-hash>

# Deploy that specific component
python scripts/deploy_ai_orchestration.py  # for AI changes
# OR
docker-compose up -d frontend  # for frontend changes
```

### Option 2: Pull Specific Files
```bash
# Fetch latest without merging
git fetch origin

# Get only specific files from a branch
git checkout origin/feature/ai-updates -- services/ai_orchestration/
git checkout origin/feature/ai-updates -- scripts/deploy_ai_orchestration.py

# Deploy just that component
python scripts/deploy_ai_orchestration.py
```

### Option 3: Sparse Checkout (Permanent)
```bash
# Enable sparse checkout
git sparse-checkout init

# Configure which parts to track
git sparse-checkout set services/ai_orchestration app/frontend

# Now pulls only affect those directories
git pull origin main
```

## Component-Based Deployment Examples

### 1. Video Processing Only
```bash
# You commit:
git add services/video_processing/ app/video_pipeline/
git commit -m "feat(video): add GPU acceleration"
git push origin deploy/video-processing

# Friend deploys:
git fetch origin
git checkout origin/deploy/video-processing -- services/video_processing/
python scripts/deploy_video_processing_production.py
docker-compose restart video-processor
```

### 2. Database Changes Only
```bash
# You commit:
git add sql/migrations/
git commit -m "migration: add user analytics tables"
git push origin deploy/database-migration

# Friend deploys:
git fetch origin
git checkout origin/deploy/database-migration -- sql/migrations/
./scripts/deploy-database-schema.sh
```

### 3. Multiple Components (But Not All)
```bash
# You commit AI + Frontend:
git add services/ai_orchestration/ app/frontend/
git commit -m "feat: integrate AI with new UI"
git push origin feature/ai-frontend-integration

# Friend deploys both:
git fetch origin
git merge origin/feature/ai-frontend-integration
docker-compose up -d ai-orchestrator frontend
```

## Best Practices for Partial Commits

### 1. Use Clear Commit Messages
```bash
# Format: type(component): description
"feat(ai-orchestration): add parallel processing"
"fix(frontend): resolve dashboard memory leak"
"perf(video): optimize ffmpeg encoding"
"docs(api): update endpoint documentation"
```

### 2. Create Component Branches
```bash
# Branch naming convention
feature/frontend-dashboard
fix/ai-orchestration-memory
deploy/video-processing-v2
hotfix/database-connection
```

### 3. Tag Deployable States
```bash
# Tag when a component is ready
git tag -a "video-v2.1.0" -m "Video processing v2.1.0 - GPU support"
git tag -a "frontend-v3.0.0" -m "Frontend v3.0.0 - New dashboard"
git push origin --tags
```

### 4. Use Git Stash for Temporary Storage
```bash
# Save work you're not ready to commit
git stash push -m "WIP: frontend responsive design"

# Work on urgent fix
git add services/ai_orchestration/emergency_fix.py
git commit -m "hotfix(ai): resolve memory leak"

# Restore your work
git stash pop
```

## Deployment Strategies

### A. Component Isolation
```yaml
# docker-compose.override.yml for development
version: '3.8'
services:
  ai-orchestrator:
    profiles: ["ai"]
  
  frontend:
    profiles: ["frontend"]
  
  video-processor:
    profiles: ["video"]

# Deploy only what changed
docker-compose --profile ai up -d
```

### B. Feature Flags
```python
# config/features.py
FEATURES = {
    "new_ai_pipeline": os.getenv("ENABLE_NEW_AI_PIPELINE", "false") == "true",
    "dashboard_v2": os.getenv("ENABLE_DASHBOARD_V2", "false") == "true",
}

# Deploy code but control activation
os.environ["ENABLE_NEW_AI_PIPELINE"] = "true"
```

### C. Blue-Green Deployment
```bash
# Deploy to staging slot
git checkout feature/new-video-processor
docker-compose -f docker-compose.staging.yml up -d

# Test, then switch
docker-compose -f docker-compose.production.yml down video-processor
docker-compose -f docker-compose.staging.yml up -d video-processor
```

## Quick Reference Commands

```bash
# See what changed
git status

# Add specific files
git add path/to/file.py

# Add all files in directory
git add services/ai_orchestration/

# Interactive staging
git add -p  # Choose hunks
git add -i  # Interactive menu

# Commit with message
git commit -m "type(scope): description"

# Push to branch
git push origin branch-name

# Friend: fetch without merge
git fetch origin

# Friend: get specific files
git checkout origin/branch -- path/to/files/

# Friend: see changes before pulling
git diff HEAD origin/branch

# Friend: merge only if happy
git merge origin/branch
```

## Example Workflow

1. **You update AI orchestration:**
```bash
# Make changes to AI files
# ...

# Use the helper
python .claude/partial-commit-helper.py
# Choose: 2 (Commit specific component)
# Choose: ai-orchestration

# Push
git push origin feature/ai-update
```

2. **Friend deploys just AI:**
```bash
# Fetch your changes
git fetch origin

# Review what changed
git diff HEAD origin/feature/ai-update -- services/ai_orchestration/

# Pull just AI files
git checkout origin/feature/ai-update -- services/ai_orchestration/

# Deploy
docker-compose up -d ai-orchestrator
python scripts/validate_ai_systems.py
```

3. **Later, friend gets frontend when ready:**
```bash
# Get frontend updates from different branch
git checkout origin/feature/frontend-update -- app/frontend/

# Rebuild and deploy
npm install && npm run build
docker-compose up -d frontend
```

This way, you can work on different parts independently and your friend can deploy only what's ready!
