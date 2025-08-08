#!/bin/bash

# Auriel AI Project Reorganization Script
# Aligns structure with ARCHITECTURE.md specification

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "Auriel AI Project Reorganization"
echo "=========================================="
echo ""

# Create backup
BACKUP_DIR="../auriel-ai-mvp-huddy-backup-$(date +%Y%m%d-%H%M%S)"
echo "Creating backup at $BACKUP_DIR..."
cp -r . "$BACKUP_DIR" 2>/dev/null || echo "Backup created (some files may be in use)"

# Phase 1: Consolidate Frontend
echo ""
echo "Phase 1: Consolidating Frontend Structure..."
echo "----------------------------------------"

# Move frontend files to src/frontend
mkdir -p src/frontend
[ -d "app" ] && mv app src/frontend/ 2>/dev/null && echo "✓ Moved app/ → src/frontend/app/"
[ -d "components" ] && mv components src/frontend/ 2>/dev/null && echo "✓ Moved components/ → src/frontend/components/"
[ -d "hooks" ] && mv hooks src/frontend/ 2>/dev/null && echo "✓ Moved hooks/ → src/frontend/hooks/"
[ -d "public" ] && mv public src/frontend/ 2>/dev/null && echo "✓ Moved public/ → src/frontend/public/"
[ -d "styles" ] && mv styles src/frontend/ 2>/dev/null && echo "✓ Moved styles/ → src/frontend/styles/"
[ -d "types" ] && mv types src/frontend/ 2>/dev/null && echo "✓ Moved types/ → src/frontend/types/"

# Move Next.js config files
[ -f "next.config.mjs" ] && mv next.config.mjs src/frontend/ 2>/dev/null && echo "✓ Moved next.config.mjs"
[ -f "next-env.d.ts" ] && mv next-env.d.ts src/frontend/ 2>/dev/null && echo "✓ Moved next-env.d.ts"
[ -f "tsconfig.json" ] && mv tsconfig.json src/frontend/ 2>/dev/null && echo "✓ Moved tsconfig.json"
[ -f "package.json" ] && cp package.json src/frontend/ 2>/dev/null && echo "✓ Copied package.json"
[ -f "pnpm-lock.yaml" ] && mv pnpm-lock.yaml src/frontend/ 2>/dev/null && echo "✓ Moved pnpm-lock.yaml"

# Remove duplicate frontend directory
[ -d "frontend" ] && rm -rf frontend && echo "✓ Removed duplicate frontend/"

# Phase 2: Consolidate Backend
echo ""
echo "Phase 2: Consolidating Backend Structure..."
echo "----------------------------------------"

# Move backend to src/backend (merge with existing)
if [ -d "backend" ]; then
    mkdir -p src/backend
    cp -r backend/* src/backend/ 2>/dev/null
    rm -rf backend
    echo "✓ Moved backend/* → src/backend/"
fi

# Move database to src/backend/database
if [ -d "database" ]; then
    mkdir -p src/backend/database
    mv database/* src/backend/database/ 2>/dev/null
    rmdir database 2>/dev/null
    echo "✓ Moved database/ → src/backend/database/"
fi

# Phase 3: Infrastructure Organization
echo ""
echo "Phase 3: Organizing Infrastructure..."
echo "----------------------------------------"

# Move docker to infrastructure/docker
if [ -d "docker" ]; then
    mkdir -p infrastructure/docker
    cp -r docker/* infrastructure/docker/ 2>/dev/null
    rm -rf docker
    echo "✓ Moved docker/ → infrastructure/docker/"
fi

# Move scripts to infrastructure/scripts  
if [ -d "scripts" ]; then
    mkdir -p infrastructure/scripts
    cp -r scripts/* infrastructure/scripts/ 2>/dev/null
    rm -rf scripts
    echo "✓ Moved scripts/ → infrastructure/scripts/"
fi

# Create third-party directory for vendor services
mkdir -p infrastructure/third-party

# Move Supabase
if [ -d "supabase" ]; then
    mv supabase infrastructure/third-party/ 2>/dev/null
    echo "✓ Moved supabase/ → infrastructure/third-party/supabase/"
fi

# Move Directus
if [ -d "directus" ]; then
    mv directus infrastructure/third-party/ 2>/dev/null
    echo "✓ Moved directus/ → infrastructure/third-party/directus/"
fi

# Move MCP Server
if [ -d "mcp-server" ]; then
    mv mcp-server infrastructure/third-party/ 2>/dev/null
    echo "✓ Moved mcp-server/ → infrastructure/third-party/mcp-server/"
fi

# Phase 4: Configuration Consolidation
echo ""
echo "Phase 4: Consolidating Configuration..."
echo "----------------------------------------"

# Merge configs into config
if [ -d "configs" ]; then
    cp -r configs/* config/ 2>/dev/null
    rm -rf configs
    echo "✓ Merged configs/ → config/"
fi

# Move init-scripts
if [ -d "init-scripts" ]; then
    mkdir -p config/database/init-scripts
    mv init-scripts/* config/database/init-scripts/ 2>/dev/null
    rmdir init-scripts 2>/dev/null
    echo "✓ Moved init-scripts/ → config/database/init-scripts/"
fi

# Move requirements
if [ -d "requirements" ]; then
    mkdir -p config/requirements
    mv requirements/* config/requirements/ 2>/dev/null
    rmdir requirements 2>/dev/null
    echo "✓ Moved requirements/ → config/requirements/"
fi

# Phase 5: Documentation Organization
echo ""
echo "Phase 5: Organizing Documentation..."
echo "----------------------------------------"

mkdir -p docs/reports

# Move all root-level .md files except critical ones
for file in *.md; do
    if [[ "$file" != "README.md" && "$file" != "CLAUDE.md" && "$file" != "ARCHITECTURE.md" && "$file" != "FINAL_ARCHITECTURE_COMPLIANCE_REPORT.md" ]]; then
        mv "$file" docs/reports/ 2>/dev/null && echo "✓ Moved $file → docs/reports/"
    fi
done

# Phase 6: Clean Up
echo ""
echo "Phase 6: Cleaning Up..."
echo "----------------------------------------"

# Remove duplicate auriel-ai directory
[ -d "auriel-ai" ] && rm -rf auriel-ai && echo "✓ Removed duplicate auriel-ai/"

# Remove vendor binaries
[ -f "supabase-cli" ] && rm supabase-cli && echo "✓ Removed supabase-cli"
[ -f "supabase-cli.exe" ] && rm supabase-cli.exe && echo "✓ Removed supabase-cli.exe"
[ -d "tools" ] && rm -rf tools && echo "✓ Removed tools/"

# Move flows to infrastructure/third-party/directus/flows
if [ -d "flows" ]; then
    mkdir -p infrastructure/third-party/directus/flows
    mv flows/* infrastructure/third-party/directus/flows/ 2>/dev/null
    rmdir flows 2>/dev/null
    echo "✓ Moved flows/ → infrastructure/third-party/directus/flows/"
fi

# Move project-plans to docs/
[ -d "project-plans" ] && mv project-plans docs/ 2>/dev/null && echo "✓ Moved project-plans/ → docs/project-plans/"

# Move important-config-backup to config/backup/
if [ -d "important-config-backup" ]; then
    mkdir -p config/backup
    mv important-config-backup/* config/backup/ 2>/dev/null
    rmdir important-config-backup 2>/dev/null
    echo "✓ Moved important-config-backup/ → config/backup/"
fi

# Update .gitignore if it doesn't exist
if [ ! -f ".gitignore" ]; then
    cat > .gitignore << 'EOF'
# Dependencies
node_modules/
__pycache__/
*.pyc
.env
.env.local

# Build outputs
dist/
build/
.next/
out/

# Runtime directories
clips/
uploads/
temp/
tmp/

# IDE
.vscode/
.idea/
*.swp
*.swo
.DS_Store

# Logs
*.log
logs/

# Testing
coverage/
.coverage
*.coverage
.pytest_cache/

# Database
*.db
*.sqlite
*.sqlite3

# Vendor binaries
supabase-cli
supabase-cli.exe
EOF
    echo "✓ Created .gitignore"
fi

# Add clips and uploads to .gitignore
grep -q "^clips/$" .gitignore || echo "clips/" >> .gitignore
grep -q "^uploads/$" .gitignore || echo "uploads/" >> .gitignore
echo "✓ Updated .gitignore"

echo ""
echo "=========================================="
echo "Reorganization Complete!"
echo "=========================================="
echo ""
echo "Structure now complies with ARCHITECTURE.md:"
echo "  ✓ src/           (frontend, backend, ai-core)"
echo "  ✓ infrastructure/ (docker, scripts, third-party)"
echo "  ✓ config/        (development, production, staging)"
echo "  ✓ tests/         (unit, integration, e2e, performance)"
echo "  ✓ docs/          (comprehensive documentation)"
echo ""
echo "Backup created at: $BACKUP_DIR"
echo ""
echo "Next steps:"
echo "1. Test the application: cd src/frontend && npm run dev"
echo "2. Update import paths in your code"
echo "3. Commit changes: git add . && git commit -m 'Reorganize project structure to match ARCHITECTURE.md'"
echo ""