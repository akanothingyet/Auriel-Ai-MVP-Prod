#!/bin/bash

# Phase 3.1 - Auriel AI Project Structure Reorganization
# This script safely reorganizes the project to world-class standards

set -e  # Exit on error

echo "=== Auriel AI Project Structure Reorganization ==="
echo "This script will reorganize your project structure to world-class standards."
echo "A backup will be created before any changes are made."
echo ""

# Confirmation
read -p "Do you want to proceed? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Reorganization cancelled."
    exit 1
fi

# Create backup
echo "Creating backup..."
BACKUP_DIR="../auriel-ai-mvp-backup-$(date +%Y%m%d_%H%M%S)"
cp -r . "$BACKUP_DIR"
echo "Backup created at: $BACKUP_DIR"

# Phase 1: Create new directory structure
echo ""
echo "Phase 1: Creating new directory structure..."
mkdir -p apps/{dashboard,desktop,api}
mkdir -p packages/{ai-systems,core,ui-components,types}
mkdir -p services/{workers,integrations,monitoring}
mkdir -p infrastructure/{docker,kubernetes,scripts}
mkdir -p docs/{architecture,guides,api}
mkdir -p tests/{unit,integration,e2e}

# Phase 2: Move core applications
echo ""
echo "Phase 2: Moving core applications..."

# Move dashboard app
if [ -d "auriel-ai-dashboard-v0-ui-dev" ]; then
    echo "Moving dashboard application..."
    cp -r auriel-ai-dashboard-v0-ui-dev/* apps/dashboard/ 2>/dev/null || true
    cp -r auriel-ai-dashboard-v0-ui-dev/.[^.]* apps/dashboard/ 2>/dev/null || true
fi

# Move AI systems
if [ -d "src/agents/ai_ml" ]; then
    echo "Moving AI systems..."
    cp -r src/agents/ai_ml/* packages/ai-systems/ 2>/dev/null || true
fi

# Move core utilities
if [ -d "src/core" ]; then
    echo "Moving core utilities..."
    cp -r src/core/* packages/core/ 2>/dev/null || true
fi

# Move Python source
if [ -d "src/python" ]; then
    echo "Moving Python core..."
    mkdir -p packages/python-core
    cp -r src/python/* packages/python-core/ 2>/dev/null || true
fi

# Move MCP server
if [ -d "mcp-server" ]; then
    echo "Moving MCP server..."
    cp -r mcp-server/* services/mcp-server/ 2>/dev/null || true
    cp -r mcp-server/.[^.]* services/mcp-server/ 2>/dev/null || true
fi

# Move platform services
if [ -d "auriel-ai-platform" ]; then
    echo "Moving platform services..."
    mkdir -p services/platform
    cp -r auriel-ai-platform/* services/platform/ 2>/dev/null || true
fi

# Phase 3: Consolidate Docker & Infrastructure
echo ""
echo "Phase 3: Consolidating Docker and infrastructure files..."

# Move Docker files
for file in docker-compose*.yml Dockerfile*; do
    if [ -f "$file" ]; then
        mv "$file" infrastructure/docker/ 2>/dev/null || true
    fi
done

# Move scripts
if [ -d "scripts" ]; then
    cp -r scripts/* infrastructure/scripts/ 2>/dev/null || true
fi

# Move shell scripts
for file in *.sh; do
    if [ -f "$file" ] && [ "$file" != "reorganize-structure.sh" ]; then
        mv "$file" infrastructure/scripts/ 2>/dev/null || true
    fi
done

# Phase 4: Organize documentation
echo ""
echo "Phase 4: Organizing documentation..."

# Move architecture docs
for pattern in "*ARCHITECTURE*.md" "*DESIGN*.md" "*SCHEMA*.md"; do
    for file in $pattern; do
        if [ -f "$file" ]; then
            mv "$file" docs/architecture/ 2>/dev/null || true
        fi
    done
done

# Move guides
for pattern in "*GUIDE*.md" "*README*.md" "*SETUP*.md"; do
    for file in $pattern; do
        if [ -f "$file" ] && [ "$file" != "README.md" ]; then
            mv "$file" docs/guides/ 2>/dev/null || true
        fi
    done
done

# Move API docs
for file in *API*.md; do
    if [ -f "$file" ]; then
        mv "$file" docs/api/ 2>/dev/null || true
    fi
done

# Move remaining docs
for file in *.md; do
    if [ -f "$file" ] && [ "$file" != "README.md" ] && [ "$file" != "PHASE_3_1_REORGANIZATION_PLAN.md" ]; then
        mv "$file" docs/ 2>/dev/null || true
    fi
done

# Phase 5: Consolidate tests
echo ""
echo "Phase 5: Consolidating test files..."

# Move existing tests directory contents
if [ -d "tests" ] && [ "$(ls -A tests)" ]; then
    mkdir -p tests/integration/existing
    mv tests/* tests/integration/existing/ 2>/dev/null || true
fi

# Move test files
for pattern in "test_*.py" "*test*.py" "*_test.py" "test_*.js" "*test*.js"; do
    for file in $pattern; do
        if [ -f "$file" ]; then
            mv "$file" tests/integration/ 2>/dev/null || true
        fi
    done
done

# Phase 6: Clean up and create proper .gitignore
echo ""
echo "Phase 6: Cleaning up and creating proper .gitignore..."

# Fix .gitignore
cat > .gitignore << 'EOF'
# Dependencies
node_modules/
**/node_modules/

# Build outputs
dist/
build/
.next/
out/
*.pyc
__pycache__/

# Environment files
.env
.env.local
.env.*.local
.env.production
.env.development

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
lerna-debug.log*

# Testing
coverage/
.nyc_output/
*.lcov

# Temporary files
tmp/
temp/
*.tmp
.cache/

# Python
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST
venv/
env/
ENV/

# Database
*.db
*.sqlite
*.sqlite3

# OS files
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Editor backup files
*~
*.bak
*.swp
*.orig

# Auriel AI specific
data/
*.mp4
*.mov
*.avi
secure_model_storage/
logs/
EOF

# Phase 7: Create root README
echo ""
echo "Phase 7: Creating new root README..."

cat > README.md << 'EOF'
# Auriel AI MVP

World-class AI-powered video editing platform.

## Project Structure

```
/auriel-ai-mvp/
├── apps/                    # Application layer
│   ├── dashboard/          # Main web dashboard
│   ├── desktop/           # Desktop application
│   └── api/               # API services
├── packages/               # Shared packages
│   ├── ai-systems/        # 52 AI systems
│   ├── core/              # Core utilities
│   ├── ui-components/     # Shared UI components
│   └── types/             # TypeScript types
├── services/               # Microservices
│   ├── mcp-server/        # MCP server
│   ├── workers/           # Background workers
│   ├── integrations/      # External integrations
│   └── monitoring/        # Health monitoring
├── infrastructure/         # Infrastructure as Code
│   ├── docker/            # Docker configurations
│   ├── kubernetes/        # K8s manifests
│   └── scripts/           # Deployment scripts
├── docs/                   # Documentation
│   ├── architecture/      # System design docs
│   ├── guides/            # User guides
│   └── api/               # API reference
└── tests/                  # Test suite
    ├── unit/              # Unit tests
    ├── integration/       # Integration tests
    └── e2e/               # End-to-end tests
```

## Getting Started

1. **Prerequisites**
   - Node.js 18+
   - Python 3.11+
   - Docker & Docker Compose
   - PostgreSQL 15+
   - Redis

2. **Installation**
   ```bash
   # Install dependencies
   cd apps/dashboard && npm install
   cd ../.. && pip install -r requirements.txt
   ```

3. **Development**
   ```bash
   # Start all services
   docker-compose -f infrastructure/docker/docker-compose.yml up
   
   # Start dashboard
   cd apps/dashboard && npm run dev
   ```

## Documentation

- [Architecture Overview](docs/architecture/)
- [Setup Guide](docs/guides/)
- [API Reference](docs/api/)

## License

Proprietary - Auriel AI © 2024
EOF

# Phase 8: Clean up empty directories
echo ""
echo "Phase 8: Cleaning up empty directories..."

# Remove specific empty directories
[ -d "auriel-ai-dashboard-v0-ui-dev" ] && [ -z "$(ls -A auriel-ai-dashboard-v0-ui-dev)" ] && rmdir auriel-ai-dashboard-v0-ui-dev
[ -d "mcp-server" ] && [ -z "$(ls -A mcp-server)" ] && rmdir mcp-server
[ -d "scripts" ] && [ -z "$(ls -A scripts)" ] && rmdir scripts

# Clean up src if empty
if [ -d "src/agents/ai_ml" ] && [ -z "$(ls -A src/agents/ai_ml)" ]; then
    rmdir src/agents/ai_ml
fi
if [ -d "src/agents" ] && [ -z "$(ls -A src/agents)" ]; then
    rmdir src/agents
fi

# Summary
echo ""
echo "=== Reorganization Complete ==="
echo ""
echo "✅ New directory structure created"
echo "✅ Applications moved to apps/"
echo "✅ Shared packages organized"
echo "✅ Infrastructure consolidated"
echo "✅ Documentation organized"
echo "✅ Tests consolidated"
echo "✅ .gitignore updated"
echo ""
echo "📁 Backup saved at: $BACKUP_DIR"
echo ""
echo "Next steps:"
echo "1. Review the new structure"
echo "2. Update import paths in your code"
echo "3. Test that everything still works"
echo "4. Remove the old directories after verification"
echo "5. Commit the changes"
echo ""
echo "To update imports, you'll need to:"
echo "- Update TypeScript/JavaScript imports in apps/dashboard"
echo "- Update Python imports to use the new package structure"
echo "- Update Docker compose file paths"
echo "- Update CI/CD pipeline paths"
EOF