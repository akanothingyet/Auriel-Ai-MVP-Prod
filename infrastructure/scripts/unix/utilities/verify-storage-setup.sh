#!/bin/bash

# Verify Storage Setup Script
# This script performs a comprehensive check of the storage configuration

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}🔍 Verifying Auriel AI Storage Setup${NC}"
echo "================================================"

# Function to check if a file exists
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✅ $2${NC}"
        return 0
    else
        echo -e "${RED}❌ $2 - Missing${NC}"
        return 1
    fi
}

# Function to check if a directory exists
check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✅ $2${NC}"
        return 0
    else
        echo -e "${RED}❌ $2 - Missing${NC}"
        return 1
    fi
}

# Function to check if a script is executable
check_executable() {
    if [ -x "$1" ]; then
        echo -e "${GREEN}✅ $2 is executable${NC}"
        return 0
    else
        echo -e "${RED}❌ $2 is not executable${NC}"
        return 1
    fi
}

# 1. Check Storage Directory Structure
echo -e "\n${YELLOW}1. Storage Directory Structure${NC}"
echo "--------------------------------"
STORAGE_ROOT="$PROJECT_ROOT/auriel-ai-platform/volumes/storage"

check_dir "$STORAGE_ROOT" "Storage root directory"
check_dir "$STORAGE_ROOT/videos/raw" "Raw videos directory"
check_dir "$STORAGE_ROOT/videos/processing" "Processing directory"
check_dir "$STORAGE_ROOT/videos/processed" "Processed videos directory"
check_dir "$STORAGE_ROOT/thumbnails" "Thumbnails directory"
check_dir "$STORAGE_ROOT/clips" "Clips directory"
check_dir "$STORAGE_ROOT/exports" "Exports directory"
check_dir "$STORAGE_ROOT/temp" "Temporary storage directory"
check_dir "$STORAGE_ROOT/cache" "Cache directory"
check_dir "$STORAGE_ROOT/models" "AI models directory"
check_dir "$STORAGE_ROOT/backups" "Backups directory"

# 2. Check Configuration Files
echo -e "\n${YELLOW}2. Configuration Files${NC}"
echo "----------------------"
check_file "$PROJECT_ROOT/auriel-ai-platform/docker-compose.storage.yml" "Docker compose storage override"
check_file "$PROJECT_ROOT/auriel-ai-platform/.env.storage" "Storage environment configuration"
check_file "$STORAGE_ROOT/STORAGE_INFO.md" "Storage documentation"

# 3. Check Scripts
echo -e "\n${YELLOW}3. Storage Scripts${NC}"
echo "------------------"
check_executable "$SCRIPT_DIR/init-storage.sh" "Storage initialization script"
check_executable "$SCRIPT_DIR/cleanup-temp-storage.sh" "Temp cleanup script"
check_executable "$SCRIPT_DIR/check-storage-health.sh" "Health check script"
check_executable "$SCRIPT_DIR/setup-storage-cron.sh" "Cron setup script"
check_executable "$PROJECT_ROOT/auriel-ai-platform/start-with-storage.sh" "Startup script"

# 4. Check Permissions
echo -e "\n${YELLOW}4. Directory Permissions${NC}"
echo "------------------------"
if [ -w "$STORAGE_ROOT" ]; then
    echo -e "${GREEN}✅ Storage root is writable${NC}"
else
    echo -e "${RED}❌ Storage root is not writable${NC}"
fi

# Check specific directory permissions
for dir in "videos" "temp" "exports" "backups"; do
    if [ -d "$STORAGE_ROOT/$dir" ]; then
        perms=$(stat -f "%Sp" "$STORAGE_ROOT/$dir" 2>/dev/null || stat -c "%a" "$STORAGE_ROOT/$dir" 2>/dev/null)
        echo -e "${GREEN}✅ $dir permissions: $perms${NC}"
    fi
done

# 5. Check Environment Variables
echo -e "\n${YELLOW}5. Environment Variables${NC}"
echo "------------------------"
if [ -f "$PROJECT_ROOT/auriel-ai-platform/.env" ]; then
    echo -e "${GREEN}✅ .env file exists${NC}"
    
    # Check for storage variables
    if grep -q "STORAGE_ROOT" "$PROJECT_ROOT/auriel-ai-platform/.env"; then
        echo -e "${GREEN}✅ Storage variables configured in .env${NC}"
    else
        echo -e "${YELLOW}⚠️  Storage variables not found in .env${NC}"
        echo "   Consider adding storage configuration from .env.example"
    fi
else
    echo -e "${YELLOW}⚠️  .env file not found${NC}"
    echo "   Copy .env.example to .env and configure"
fi

# 6. Check Docker Configuration
echo -e "\n${YELLOW}6. Docker Configuration${NC}"
echo "-----------------------"
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✅ Docker is installed${NC}"
    
    # Check if Docker is running
    if docker info &> /dev/null; then
        echo -e "${GREEN}✅ Docker daemon is running${NC}"
    else
        echo -e "${RED}❌ Docker daemon is not running${NC}"
    fi
else
    echo -e "${RED}❌ Docker is not installed${NC}"
fi

# 7. Check Disk Space
echo -e "\n${YELLOW}7. Disk Space${NC}"
echo "-------------"
if [ -d "$STORAGE_ROOT" ]; then
    df -h "$STORAGE_ROOT" | tail -1 | awk '{
        use = substr($5, 1, length($5)-1)
        printf "Storage partition: %s used of %s total (%s available)\n", $3, $2, $4
        if (use < 80) 
            printf "\033[0;32m✅ Sufficient disk space available\033[0m\n"
        else if (use < 90)
            printf "\033[1;33m⚠️  Disk space running low\033[0m\n"
        else
            printf "\033[0;31m❌ Critical: Very low disk space\033[0m\n"
    }'
fi

# 8. Summary
echo -e "\n${BLUE}📊 Storage Setup Summary${NC}"
echo "========================"

# Count successes and failures
total_checks=0
passed_checks=0

# Re-run checks silently to count
for dir in "$STORAGE_ROOT" "$STORAGE_ROOT/videos/raw" "$STORAGE_ROOT/videos/processing" \
           "$STORAGE_ROOT/videos/processed" "$STORAGE_ROOT/thumbnails" "$STORAGE_ROOT/clips" \
           "$STORAGE_ROOT/exports" "$STORAGE_ROOT/temp"; do
    ((total_checks++))
    [ -d "$dir" ] && ((passed_checks++))
done

for file in "$PROJECT_ROOT/auriel-ai-platform/docker-compose.storage.yml" \
            "$PROJECT_ROOT/auriel-ai-platform/.env.storage" \
            "$STORAGE_ROOT/STORAGE_INFO.md"; do
    ((total_checks++))
    [ -f "$file" ] && ((passed_checks++))
done

echo -e "Total checks: $total_checks"
echo -e "Passed: ${GREEN}$passed_checks${NC}"
echo -e "Failed: ${RED}$((total_checks - passed_checks))${NC}"

if [ $passed_checks -eq $total_checks ]; then
    echo -e "\n${GREEN}✅ Storage setup is complete and ready!${NC}"
    echo -e "\n${YELLOW}Next steps:${NC}"
    echo "1. Copy .env.example to .env if not done"
    echo "2. Configure storage environment variables"
    echo "3. Start services: cd auriel-ai-platform && ./start-with-storage.sh"
    echo "4. Optional: Set up cron jobs with ./scripts/setup-storage-cron.sh"
else
    echo -e "\n${RED}❌ Storage setup is incomplete${NC}"
    echo -e "\n${YELLOW}Required actions:${NC}"
    echo "1. Run ./scripts/init-storage.sh to create directories"
    echo "2. Run ./scripts/update-docker-storage.sh to create configs"
    echo "3. Review any missing items above"
fi

echo -e "\n${BLUE}Storage Paths:${NC}"
echo "- Videos: $STORAGE_ROOT/videos/"
echo "- Thumbnails: $STORAGE_ROOT/thumbnails/"
echo "- Clips: $STORAGE_ROOT/clips/"
echo "- Exports: $STORAGE_ROOT/exports/"
echo "- Temp: $STORAGE_ROOT/temp/"