# Auriel AI Project Reorganization Plan

## Current Status
The project needs to be reorganized according to ARCHITECTURE.md structure. This document outlines the specific moves required.

## Directory Structure Target

```
auriel-ai/
├── src/                          # Source code
│   ├── frontend/                 # Next.js web application
│   ├── backend/                  # FastAPI server  
│   └── ai-core/                  # AI Systems (already structured)
├── infrastructure/               # Deployment and DevOps
│   ├── docker/                   # Container configurations
│   ├── scripts/                  # Deployment scripts
│   └── third-party/              # Vendor integrations
├── config/                       # Configuration files
│   ├── database/                 # Database configurations
│   └── requirements/             # Python requirements
├── tests/                        # Test suites (already exists)
└── docs/                         # Documentation
    └── reports/                  # Generated reports
```

## Required Moves

### PHASE 1: Frontend Structure (IN PROGRESS)
```bash
# Move frontend directories to src/frontend/
mv app/ src/frontend/app/
mv components/ src/frontend/components/ 
mv hooks/ src/frontend/hooks/
mv public/ src/frontend/public/
mv styles/ src/frontend/styles/
mv types/ src/frontend/types/
```

### PHASE 2: Backend Structure  
```bash
# Merge backend directories (preserve existing src/backend structure)
cp -r backend/* src/backend/
mv database/ src/backend/database/
rm -rf backend/  # After successful merge
```

### PHASE 3: Infrastructure Organization
```bash
# Create infrastructure structure
mkdir -p infrastructure/{docker,scripts,third-party}

# Move directories
mv docker/* infrastructure/docker/
mv scripts/ infrastructure/scripts/
mv supabase/ infrastructure/third-party/supabase/
mv directus/ infrastructure/third-party/directus/
mv mcp-server/ infrastructure/third-party/mcp-server/

# Clean up empty directories
rm -rf docker/
```

### PHASE 4: Configuration Consolidation
```bash
# Create config structure
mkdir -p config/{database,requirements}

# Move configuration files
mv configs/* config/
mv init-scripts/ config/database/init-scripts/
mv requirements/ config/requirements/

# Clean up
rm -rf configs/ init-scripts/
```

### PHASE 5: Documentation Organization
```bash
# Create docs structure
mkdir -p docs/reports/

# Move documentation files (preserve key files in root)
mv SYSTEM_READY.md docs/reports/
mv SERVER_STARTUP_GUIDE.txt docs/reports/
mv PROJECT_STRUCTURE.md docs/reports/
mv QUICK_START.md docs/reports/
mv DEPLOYMENT_GUIDE.md docs/reports/
mv DEVELOPER_GUIDE.md docs/reports/
mv PRODUCTION_RUNBOOK.md docs/reports/
mv WORKING_SYSTEMS_DOCUMENTATION.md docs/reports/
mv API_REFERENCE.md docs/reports/
mv 52_SYSTEMS_ROADMAP.md docs/reports/
mv PHASE_*.md docs/reports/
mv FINAL_*.md docs/reports/
mv RESTRUCTURING_*.md docs/reports/
mv AURIEL_AI_*.md docs/reports/
mv *_REPORT.md docs/reports/
mv *_COMPLETE.md docs/reports/
```

### PHASE 6: Clean Up
```bash
# Remove binaries and temporary files
rm supabase-cli supabase-cli.exe
rm f263476ee4d2f9a79f45a71d99dc6fdc.png
rm Info.plist
rm reorganize_structure.py
rm *_TIMESTAMP.txt
rm *.json  # Backup/report JSONs
rm simple-mcp-config.json

# Add to .gitignore
echo "clips/" >> .gitignore
echo "uploads/" >> .gitignore

# Remove empty upload/clip directories if they exist
rm -rf clips/ uploads/
```

## Manual Execution Required

Due to the complexity and number of files, these moves should be executed manually via terminal commands or file manager. The structure is ready to be implemented.

## Verification Commands

After reorganization, verify structure:
```bash
tree -d -L 3
ls -la src/
ls -la infrastructure/
ls -la config/
ls -la docs/
```

## Next Steps After Reorganization

1. Update package.json paths if necessary
2. Update import statements in Next.js config
3. Update Docker configurations for new paths
4. Update documentation to reflect new structure
5. Test application startup to ensure all paths work
6. Commit changes to git

## Key Preservation Notes

- Keep README.md, CLAUDE.md, ARCHITECTURE.md in root
- Preserve src/ai-core/ structure (already compliant)
- Preserve existing src/backend/ files, merge with moved backend/
- Maintain all functional code and configurations
- Keep tests/ directory as-is (already structured correctly)