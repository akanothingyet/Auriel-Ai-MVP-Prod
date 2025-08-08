# Phase 3.1 - Project Structure Reorganization Plan

## Current State Analysis
Based on the git status, we have:
- `auriel-ai-dashboard-v0-ui-dev/` - Main dashboard application
- `auriel-ai-platform/` - Platform services
- `src/` - Core source code including AI systems
- `mcp-server/` - MCP server implementation
- Multiple Docker compose files scattered
- 100+ documentation files in root
- Test files scattered throughout

## Target World-Class Structure

```
/auriel-ai-mvp/
├── apps/                    # Application layer
│   ├── dashboard/          # Main web app (from auriel-ai-dashboard-v0-ui-dev)
│   ├── desktop/           # Desktop app (if exists)
│   └── api/               # API services
├── packages/               # Shared code
│   ├── ai-systems/        # 52 AI systems (from src/agents/ai_ml)
│   ├── core/              # Core utilities (from src/core)
│   ├── ui-components/     # Shared UI components
│   └── types/             # TypeScript types
├── services/               # Microservices
│   ├── mcp-server/        # MCP server (from mcp-server/)
│   ├── workers/           # Background jobs
│   ├── integrations/      # External integrations
│   └── monitoring/        # Health monitoring
├── infrastructure/         # IaC and configs
│   ├── docker/            # Docker configs
│   ├── kubernetes/        # K8s manifests
│   └── scripts/           # Deploy scripts
├── docs/                   # Consolidated docs
│   ├── architecture/      # System design
│   ├── guides/            # User guides
│   └── api/               # API reference
└── tests/                  # All tests
    ├── unit/              # Unit tests
    ├── integration/       # Integration tests
    └── e2e/               # End-to-end tests
```

## Execution Steps

### Phase 1: Create New Structure
```bash
# Create main directories
mkdir -p apps/{dashboard,desktop,api}
mkdir -p packages/{ai-systems,core,ui-components,types}
mkdir -p services/{mcp-server,workers,integrations,monitoring}
mkdir -p infrastructure/{docker,kubernetes,scripts}
mkdir -p docs/{architecture,guides,api}
mkdir -p tests/{unit,integration,e2e}
```

### Phase 2: Move Core Applications
```bash
# Move dashboard
mv auriel-ai-dashboard-v0-ui-dev/* apps/dashboard/
rmdir auriel-ai-dashboard-v0-ui-dev

# Move AI systems
mv src/agents/ai_ml/* packages/ai-systems/
rmdir src/agents/ai_ml

# Move core utilities
mv src/core/* packages/core/

# Move MCP server
mv mcp-server/* services/mcp-server/
rmdir mcp-server
```

### Phase 3: Consolidate Docker & Infrastructure
```bash
# Move Docker files
mv docker-compose*.yml infrastructure/docker/
mv auriel-ai-platform/docker-compose*.yml infrastructure/docker/
mv Dockerfile* infrastructure/docker/

# Move scripts
mv scripts/* infrastructure/scripts/
mv *.sh infrastructure/scripts/
```

### Phase 4: Organize Documentation
```bash
# Move architecture docs
mv *ARCHITECTURE*.md docs/architecture/
mv *DESIGN*.md docs/architecture/
mv *SCHEMA*.md docs/architecture/

# Move guides
mv *GUIDE*.md docs/guides/
mv *README*.md docs/guides/
mv *SETUP*.md docs/guides/

# Move API docs
mv *API*.md docs/api/
```

### Phase 5: Consolidate Tests
```bash
# Move test files
mv tests/* tests/integration/
mv test_*.py tests/integration/
mv *test*.py tests/integration/
mv *_test.py tests/integration/
```

### Phase 6: Update Import Paths
This will require updating all import statements across the codebase.

### Phase 7: Clean Up
```bash
# Remove empty directories
find . -type d -empty -delete

# Update .gitignore
cat > .gitignore << 'EOF'
# Dependencies
node_modules/
**/node_modules/

# Build outputs
dist/
build/
.next/
out/

# Environment files
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
.DS_Store

# Logs
logs/
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# Testing
coverage/
.nyc_output/

# Temporary files
tmp/
temp/
*.tmp

# Python
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
venv/
env/

# Database
*.db
*.sqlite

# OS files
.DS_Store
Thumbs.db

# Editor backup files
*~
*.bak
EOF
```

## Critical Actions

1. **Fix .gitignore merge conflict** - Currently has merge conflict markers
2. **Remove node_modules from git** if accidentally committed
3. **Preserve all file content** - No files should be deleted, only moved
4. **Update all imports** after moving files
5. **Test everything** after reorganization

## Migration Script

I'll create a comprehensive migration script to handle this safely.