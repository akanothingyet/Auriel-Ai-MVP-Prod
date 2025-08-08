#!/bin/bash

# Verify migration completeness
# This script checks that all files were properly migrated

echo "=== Migration Verification ==="
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Counters
WARNINGS=0
ERRORS=0

# Function to check directory
check_directory() {
    local dir=$1
    local desc=$2
    
    if [ -d "$dir" ]; then
        local count=$(find "$dir" -type f | wc -l)
        echo -e "${GREEN}✓${NC} $desc: $count files"
    else
        echo -e "${RED}✗${NC} $desc: Directory not found"
        ((ERRORS++))
    fi
}

# Function to check file
check_file() {
    local file=$1
    local desc=$2
    
    if [ -f "$file" ]; then
        echo -e "${GREEN}✓${NC} $desc"
    else
        echo -e "${YELLOW}⚠${NC} $desc: Not found (may be okay)"
        ((WARNINGS++))
    fi
}

echo "Checking new directory structure..."
echo ""

# Check main directories
check_directory "apps/dashboard" "Dashboard app"
check_directory "packages/ai-systems" "AI systems"
check_directory "packages/core" "Core utilities"
check_directory "services/mcp-server" "MCP server"
check_directory "infrastructure/docker" "Docker configs"
check_directory "docs" "Documentation"
check_directory "tests" "Tests"

echo ""
echo "Checking critical files..."
echo ""

# Check critical files
check_file "apps/dashboard/package.json" "Dashboard package.json"
check_file "apps/dashboard/next.config.js" "Next.js config"
check_file ".gitignore" "Git ignore file"
check_file "README.md" "Root README"

echo ""
echo "Checking for potential issues..."
echo ""

# Check for node_modules in git
if git ls-files | grep -q "node_modules"; then
    echo -e "${RED}✗${NC} node_modules found in git! Run: git rm -r --cached node_modules"
    ((ERRORS++))
else
    echo -e "${GREEN}✓${NC} No node_modules in git"
fi

# Check for large files
echo ""
echo "Checking for large files (>50MB)..."
find . -type f -size +50M | grep -v node_modules | grep -v .git | while read file; do
    size=$(du -h "$file" | cut -f1)
    echo -e "${YELLOW}⚠${NC} Large file: $file ($size)"
    ((WARNINGS++))
done

# Check for broken symbolic links
echo ""
echo "Checking for broken symbolic links..."
find . -type l ! -exec test -e {} \; -print | while read link; do
    echo -e "${YELLOW}⚠${NC} Broken link: $link"
    ((WARNINGS++))
done

# Check Python imports
echo ""
echo "Checking Python imports..."
IMPORT_ISSUES=0
grep -r "from src\." --include="*.py" . 2>/dev/null | grep -v "packages" | while read line; do
    if [ $IMPORT_ISSUES -eq 0 ]; then
        echo -e "${YELLOW}⚠${NC} Found old Python imports that need updating:"
    fi
    echo "  $line"
    ((IMPORT_ISSUES++))
done

# Check TypeScript/JavaScript imports
echo ""
echo "Checking TypeScript/JavaScript imports..."
IMPORT_ISSUES=0
grep -r "from ['\"]\.\./\.\./mcp-server" --include="*.ts" --include="*.tsx" --include="*.js" --include="*.jsx" . 2>/dev/null | while read line; do
    if [ $IMPORT_ISSUES -eq 0 ]; then
        echo -e "${YELLOW}⚠${NC} Found old TS/JS imports that need updating:"
    fi
    echo "  $line"
    ((IMPORT_ISSUES++))
done

# Summary
echo ""
echo "=== Verification Summary ==="
echo ""

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed!${NC}"
    echo ""
    echo "Migration appears successful. Next steps:"
    echo "1. Run: chmod +x update-imports.py && ./update-imports.py"
    echo "2. Test the application"
    echo "3. Commit the changes"
else
    echo -e "Found ${RED}$ERRORS errors${NC} and ${YELLOW}$WARNINGS warnings${NC}"
    echo ""
    echo "Please review the issues above before proceeding."
fi

# File count comparison
echo ""
echo "=== File Count Comparison ==="
echo ""
echo "Old structure:"
[ -d "src" ] && echo "  src/: $(find src -type f 2>/dev/null | wc -l) files"
[ -d "auriel-ai-dashboard-v0-ui-dev" ] && echo "  dashboard: $(find auriel-ai-dashboard-v0-ui-dev -type f 2>/dev/null | wc -l) files"
[ -d "mcp-server" ] && echo "  mcp-server: $(find mcp-server -type f 2>/dev/null | wc -l) files"

echo ""
echo "New structure:"
echo "  apps/: $(find apps -type f 2>/dev/null | wc -l) files"
echo "  packages/: $(find packages -type f 2>/dev/null | wc -l) files"
echo "  services/: $(find services -type f 2>/dev/null | wc -l) files"
echo "  Total: $(find apps packages services -type f 2>/dev/null | wc -l) files"