# 🚀 Auriel AI Partial Deployment Workflow

## Visual Flow

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│    YOU      │     │   GITHUB    │     │   FRIEND    │
└─────┬───────┘     └──────┬──────┘     └──────┬──────┘
      │                     │                    │
      │ 1. Change Files     │                    │
      ├──────────────>      │                    │
      │                     │                    │
      │ 2. Partial Commit   │                    │
      ├──────────────>      │                    │
      │   ┌─────────────────┴───┐               │
      │   │ branch: feature/ai  │               │
      │   │ ✓ ai_orchestration  │               │
      │   │ ✗ video_processing  │               │
      │   │ ✗ frontend         │               │
      │   └─────────────────────┘               │
      │                     │                    │
      │ 3. Push             │                    │
      ├────────────────────>│                    │
      │                     │                    │
      │                     │ 4. Fetch           │
      │                     │<───────────────────┤
      │                     │                    │
      │                     │ 5. Checkout AI     │
      │                     │<───────────────────┤
      │                     │    (only)          │
      │                     │                    │
      │                     │ 6. Deploy AI       │
      │                     │                    ├──> 🚀
      │                     │                    │
```

## 🎯 Quick Commands

### For You (Making Changes):

```bash
# Option 1: Use the Windows helper
.claude\partial-commit.bat

# Option 2: Use Python helper  
python .claude/partial-commit-helper.py

# Option 3: Manual commands
git add services/ai_orchestration/     # Add one component
git commit -m "feat(ai): new feature"  # Clear message
git push origin feature/ai-update      # Push to branch
```

### For Your Friend (Deploying):

```bash
# See what's available
git fetch origin
git branch -r  # See remote branches

# Option 1: Get files from specific branch
git checkout origin/feature/ai-update -- services/ai_orchestration/

# Option 2: Merge entire branch (if wanted)
git merge origin/feature/ai-update

# Option 3: Cherry-pick specific commit
git log origin/feature/ai-update --oneline
git cherry-pick abc1234

# Deploy just that component
docker-compose up -d ai-orchestrator
```

## 📦 Component Map

| Component | Path | Deploy Command |
|-----------|------|----------------|
| AI Orchestration | `services/ai_orchestration/` | `python deploy_ai_orchestration.py` |
| Video Processing | `services/video_processing/` | `python deploy_video_processing_production.py` |
| Frontend | `app/frontend/`, `src/` | `npm run build && docker-compose up -d frontend` |
| Database | `sql/`, `migrations/` | `./deploy-database-schema.sh` |
| Terminal 2 | `services/terminal_2/` | `python deploy_terminal_2.py` |
| Terminal 3 | `services/terminal_3/` | `./start-terminal-3.sh` |
| Directus | `directus/` | `./setup-directus-production.sh` |
| Monitoring | `monitoring/` | `docker-compose -f docker-compose.monitoring.yml up -d` |

## 💡 Pro Tips

1. **Always branch for features**
   ```bash
   git checkout -b feature/video-optimization
   ```

2. **Use conventional commits**
   ```
   feat(ai): add new model
   fix(video): memory leak
   perf(frontend): optimize rendering
   docs(api): update endpoints
   ```

3. **Test before pushing**
   ```bash
   # Test your component locally
   python test_ai_systems.py
   
   # Then push
   git push origin feature/your-branch
   ```

4. **Communicate via PR descriptions**
   - List what changed
   - How to test
   - Deployment notes

## 🔄 Example Scenarios

### Scenario 1: Emergency AI Fix
```bash
# You:
git checkout -b hotfix/ai-memory-leak
# fix the issue
git add services/ai_orchestration/orchestrator.py
git commit -m "fix(ai): resolve memory leak in pipeline"
git push origin hotfix/ai-memory-leak

# Friend:
git fetch origin
git checkout origin/hotfix/ai-memory-leak -- services/ai_orchestration/orchestrator.py
docker-compose restart ai-orchestrator
```

### Scenario 2: Frontend Update (No Backend)
```bash
# You:
git add app/frontend/ src/ components/
git commit -m "feat(ui): new dashboard design"
git push origin feature/new-dashboard

# Friend:
git fetch origin
git checkout origin/feature/new-dashboard -- app/frontend/ src/ components/
npm install && npm run build
docker-compose up -d frontend
```

### Scenario 3: Multi-Component Feature
```bash
# You:
# Work on AI + Frontend together
git add services/ai_orchestration/ app/frontend/
git commit -m "feat: AI-powered dashboard analytics"
git push origin feature/ai-dashboard

# Friend can choose:
# Option A: Deploy both
git merge origin/feature/ai-dashboard
docker-compose up -d ai-orchestrator frontend

# Option B: Deploy AI first, frontend later
git checkout origin/feature/ai-dashboard -- services/ai_orchestration/
docker-compose up -d ai-orchestrator
# ... test ...
git checkout origin/feature/ai-dashboard -- app/frontend/
docker-compose up -d frontend
```

## 🛠️ Troubleshooting

**Q: How do I see what files will be deployed?**
```bash
git diff HEAD origin/branch-name --name-only
```

**Q: How do I undo a partial checkout?**
```bash
git checkout HEAD -- path/to/files
```

**Q: How do I see commit history for one component?**
```bash
git log --oneline -- services/ai_orchestration/
```

**Q: How do I test without deploying?**
```bash
# Create a test branch
git checkout -b test/friend-changes
git merge origin/feature/update
# Test locally
# If good, deploy to production
```

---

Remember: The key is **clear communication** about what changed and what needs to be deployed! 🎯
