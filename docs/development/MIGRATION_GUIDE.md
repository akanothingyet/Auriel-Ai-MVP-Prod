# Auriel AI Reorganization Migration Guide

## Overview

This guide helps developers migrate from the old project structure to the new clean architecture implemented on August 8, 2025. The reorganization moved from a flat, cluttered structure to a professional, scalable architecture following industry best practices.

## What Changed

### Major Structural Changes

1. **Source Code Consolidation**
   - All source code moved to `src/` directory
   - Frontend moved from root to `src/frontend/`
   - Backend consolidated in `src/backend/`
   - AI systems organized in `src/ai-core/`

2. **Infrastructure Isolation**
   - All deployment configs moved to `infrastructure/`
   - Third-party services grouped in `infrastructure/third-party/`
   - Docker configs centralized in `infrastructure/docker/`

3. **Configuration Management**
   - Environment configs moved to `config/`
   - Database scripts organized in `config/database/`
   - Python requirements moved to `config/requirements/`

4. **Documentation Consolidation**
   - 22 documentation files moved to `docs/reports/`
   - Clear categorization in `docs/` subdirectories

## Migration Checklist

### For Developers

#### ✅ Command Line Changes
```bash
# OLD COMMANDS
python backend/api/main.py
cd frontend && npm run dev
python test_complete_pipeline.py
pip install -r requirements.txt

# NEW COMMANDS  
python src/backend/main.py
cd src/frontend && npm run dev
python tests/test_complete_pipeline.py
pip install -r config/requirements/requirements.txt
```

#### ✅ Import Path Updates

**Python Imports**
```python
# OLD
from backend.api.main import app
from backend.services.video_processor import VideoProcessor
from backend.models.video import Video

# NEW
from src.backend.api.main import app
from src.backend.services.video_processor import VideoProcessor
from src.backend.models.video import Video
```

**Frontend Imports (TypeScript/JavaScript)**
```typescript
// Most relative imports unchanged within frontend
import Component from '../components/Component'
import { useHook } from '../hooks/useHook'

// Absolute imports may need updates if configured
// Check tsconfig.json and next.config.mjs paths
```

#### ✅ Configuration File Updates

**Environment Variables**
```bash
# Frontend environment file location changed
# OLD: frontend/.env.local
# NEW: src/frontend/.env.local

NEXT_PUBLIC_AI_SERVER_URL=http://localhost:7777
```

**Docker Configurations**
```yaml
# Update any docker-compose.yml files with new paths
services:
  frontend:
    build: ./src/frontend  # was: ./frontend
    context: ./src/frontend
  backend:
    build: ./src/backend   # was: ./backend
    context: ./src/backend
```

#### ✅ IDE and Editor Settings

**VSCode Workspace Settings**
```json
{
  "folders": [
    {
      "name": "Frontend",
      "path": "./src/frontend"
    },
    {
      "name": "Backend", 
      "path": "./src/backend"
    },
    {
      "name": "AI Core",
      "path": "./src/ai-core"
    }
  ]
}
```

**TypeScript Configuration**
```json
{
  "compilerOptions": {
    "paths": {
      "@/*": ["./src/frontend/*"],
      "@/components/*": ["./src/frontend/components/*"],
      "@/hooks/*": ["./src/frontend/hooks/*"]
    }
  }
}
```

### For DevOps/Infrastructure

#### ✅ Deployment Script Updates
```bash
# Update any deployment scripts with new paths

# Build commands
cd src/frontend && npm run build
python src/backend/main.py

# Docker builds
docker build -f infrastructure/docker/Dockerfile.frontend ./src/frontend
docker build -f infrastructure/docker/Dockerfile.backend ./src/backend
```

#### ✅ CI/CD Pipeline Updates
```yaml
# GitHub Actions example
steps:
  - name: Install Frontend Dependencies
    run: |
      cd src/frontend
      npm install
      
  - name: Install Backend Dependencies  
    run: |
      pip install -r config/requirements/requirements.txt
      
  - name: Run Tests
    run: |
      python -m pytest tests/
```

#### ✅ Monitoring and Logging
```bash
# Update any log file paths or monitoring configs
# that referenced old directory structure

# OLD paths in configs
/app/backend/logs/
/app/frontend/build/

# NEW paths in configs  
/app/src/backend/logs/
/app/src/frontend/build/
```

## File Location Reference

### Critical Files - Before and After

| Component | Old Path | New Path |
|-----------|----------|----------|
| Main Server | `backend/api/main.py` | `src/backend/main.py` |
| Frontend Entry | `app/page.tsx` | `src/frontend/app/app/page.tsx` |
| API Routes | `backend/api/` | `src/backend/api/` |
| Components | `components/` | `src/frontend/components/` |
| AI Systems | `backend/agents/ai_ml/` | `src/ai-core/production/` |
| Docker Config | `docker-compose.yml` | `infrastructure/docker/docker-compose.yml` |
| Supabase Config | `supabase/` | `infrastructure/third-party/supabase/` |
| Database Scripts | `init-scripts/` | `config/database/init-scripts/` |
| Requirements | `requirements.txt` | `config/requirements/requirements.txt` |
| Documentation | Root `*.md` files | `docs/reports/*.md` |

### Documentation Movement Map

| Old Location | New Location | Purpose |
|--------------|--------------|---------|
| `API_REFERENCE.md` | `docs/reports/API_REFERENCE.md` | API documentation |
| `DEPLOYMENT_GUIDE.md` | `docs/reports/DEPLOYMENT_GUIDE.md` | Deployment procedures |
| `DEVELOPER_GUIDE.md` | `docs/reports/DEVELOPER_GUIDE.md` | Developer onboarding |
| `52_SYSTEMS_ROADMAP.md` | `docs/reports/52_SYSTEMS_ROADMAP.md` | AI systems roadmap |
| `PRODUCTION_RUNBOOK.md` | `docs/reports/PRODUCTION_RUNBOOK.md` | Operations guide |
| `SYSTEM_STATUS.md` | `docs/reports/SYSTEM_STATUS.md` | Current system status |

## Testing Your Migration

### ✅ Verify Application Startup
```bash
# Test backend starts correctly
python src/backend/main.py

# Check if API is accessible
curl http://localhost:7777/health

# Test frontend development
cd src/frontend && npm run dev

# Verify frontend accessible at http://localhost:3000
```

### ✅ Verify Import Paths
```bash
# Test Python imports work
python -c "from src.backend.main import app; print('Backend imports OK')"

# Test AI system imports  
python -c "from src.ai_core.orchestrator import AurielAIOrchestrator; print('AI imports OK')"
```

### ✅ Verify Configurations
```bash
# Test requirements installation
pip install -r config/requirements/requirements.txt

# Test frontend dependencies
cd src/frontend && npm install

# Verify environment variables loaded correctly
```

### ✅ Run Test Suites
```bash
# Run unit tests
python -m pytest tests/unit/

# Run integration tests  
python -m pytest tests/integration/

# Run end-to-end tests
python -m pytest tests/e2e/
```

## Common Migration Issues

### Issue: Module Not Found Errors
```bash
# Problem
ImportError: No module named 'backend.api.main'

# Solution
# Update import to new path
from src.backend.api.main import app
```

### Issue: File Not Found in Scripts
```bash
# Problem
FileNotFoundError: requirements.txt not found

# Solution  
# Update script to use new path
pip install -r config/requirements/requirements.txt
```

### Issue: Docker Build Failures
```bash
# Problem
COPY failed: file not found in build context

# Solution
# Update Dockerfile with new paths
COPY src/frontend/package.json ./
```

### Issue: Frontend Routes Not Working
```bash
# Problem
404 errors on frontend routes after reorganization

# Solution
# Check Next.js configuration for path updates
# Verify src/frontend/app/ structure is correct
```

## Rollback Procedure

If issues arise during migration, a complete backup is available:

```bash
# Backup location
../auriel-ai-mvp-huddy-backup-20250808-020853/

# To rollback (if needed)
cd ..
rm -rf auriel-ai-mvp-huddy
mv auriel-ai-mvp-huddy-backup-20250808-020853 auriel-ai-mvp-huddy
cd auriel-ai-mvp-huddy
```

## Performance Impact

### Positive Changes
- **Reduced Root Clutter**: 29 documentation files organized
- **Faster Navigation**: Clear directory structure
- **Better IDE Performance**: Focused workspace folders
- **Cleaner Builds**: Separated source from configs

### No Performance Impact
- **Runtime Performance**: No changes to actual application performance
- **Build Times**: Similar build times with cleaner process
- **File Access**: Modern filesystems handle nested directories efficiently

## Team Onboarding Updates

### New Developer Checklist
1. **Clone Repository**: `git clone <repo-url>`
2. **Review Structure**: Read `docs/STRUCTURE.md`
3. **Setup Environment**: Follow updated paths in README.md
4. **Install Dependencies**: 
   ```bash
   pip install -r config/requirements/requirements.txt
   cd src/frontend && npm install
   ```
5. **Start Development**:
   ```bash
   python src/backend/main.py  # Terminal 1
   cd src/frontend && npm run dev  # Terminal 2
   ```

### Updated Documentation References
- **Getting Started**: `README.md` (updated with new paths)
- **Architecture Overview**: `ARCHITECTURE.md` (unchanged)
- **API Reference**: `docs/reports/API_REFERENCE.md`
- **Development Guide**: `docs/reports/DEVELOPER_GUIDE.md`
- **Structure Reference**: `docs/STRUCTURE.md`

## Continuous Integration Updates

### GitHub Actions Required Changes
```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Python
        run: pip install -r config/requirements/requirements.txt
        
      - name: Setup Frontend
        run: |
          cd src/frontend
          npm install
          
      - name: Run Tests
        run: python -m pytest tests/
        
      - name: Build Frontend
        run: |
          cd src/frontend
          npm run build
```

### Docker Compose Updates
```yaml
# infrastructure/docker/docker-compose.yml
version: '3.8'
services:
  backend:
    build: 
      context: ../../src/backend
      dockerfile: ../../infrastructure/docker/Dockerfile.backend
    volumes:
      - ../../src/backend:/app
      
  frontend:
    build:
      context: ../../src/frontend  
      dockerfile: ../../infrastructure/docker/Dockerfile.frontend
    volumes:
      - ../../src/frontend:/app
```

## Success Validation

After completing migration, verify success with:

```bash
# ✅ System health check
python src/backend/main.py &
sleep 5
curl http://localhost:7777/health

# ✅ Frontend build check  
cd src/frontend
npm run build

# ✅ Test suite check
cd ../..
python -m pytest tests/

# ✅ AI systems check
python -c "from src.ai_core.orchestrator import AurielAIOrchestrator; print('All systems operational')"
```

## Support

For migration issues:

1. **Check Common Issues**: Review section above
2. **Verify File Locations**: Use `docs/STRUCTURE.md` as reference
3. **Test Incrementally**: Verify each component works before proceeding
4. **Use Backup**: Rollback if critical issues arise
5. **Update Team**: Ensure all team members follow this guide

The reorganization provides a scalable foundation for expanding from 4 to 52 AI systems while maintaining professional, maintainable code organization.