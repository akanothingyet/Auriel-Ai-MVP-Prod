#!/bin/bash

# Storage Health Check Script

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
STORAGE_ROOT="$SCRIPT_DIR/../auriel-ai-platform/volumes/storage"

echo "🩺 Checking Auriel AI Storage Health..."

# Check if storage root exists
if [ -d "$STORAGE_ROOT" ]; then
    echo -e "${GREEN}✅ Storage root exists${NC}"
else
    echo -e "${RED}❌ Storage root missing${NC}"
    exit 1
fi

# Check permissions
echo -e "\n📝 Checking permissions..."
if [ -r "$STORAGE_ROOT" ] && [ -w "$STORAGE_ROOT" ] && [ -x "$STORAGE_ROOT" ]; then
    echo -e "${GREEN}✅ Storage root has correct permissions${NC}"
else
    echo -e "${RED}❌ Storage root has incorrect permissions${NC}"
    ls -ld "$STORAGE_ROOT"
fi

# Check critical directories
critical_dirs=(
    "videos/raw"
    "videos/processing"
    "videos/processed"
    "thumbnails"
    "clips"
    "exports"
    "temp"
)

echo -e "\n📁 Checking critical directories..."
for dir in "${critical_dirs[@]}"; do
    if [ -d "$STORAGE_ROOT/$dir" ]; then
        echo -e "${GREEN}✅ $dir exists${NC}"
    else
        echo -e "${RED}❌ $dir missing${NC}"
    fi
done

# Check disk space
echo -e "\n💾 Checking disk space..."
df -h "$STORAGE_ROOT" | tail -1 | awk '{
    use = substr($5, 1, length($5)-1)
    if (use < 80) 
        printf "\033[0;32m✅ Disk usage: %s (healthy)\033[0m\n", $5
    else if (use < 90)
        printf "\033[1;33m⚠️  Disk usage: %s (warning)\033[0m\n", $5
    else
        printf "\033[0;31m❌ Disk usage: %s (critical)\033[0m\n", $5
}'

# Check for old temp files
echo -e "\n🧹 Checking for old temp files..."
old_files=$(find "$STORAGE_ROOT/temp" -type f -mtime +7 2>/dev/null | wc -l)
if [ "$old_files" -gt 0 ]; then
    echo -e "${YELLOW}⚠️  Found $old_files old temp files (>7 days)${NC}"
    echo "   Run cleanup-temp-storage.sh to remove them"
else
    echo -e "${GREEN}✅ No old temp files found${NC}"
fi

# Check Docker volume mounts
echo -e "\n🐳 Checking Docker volume mounts..."
if docker-compose ps | grep -q "storage.*Up"; then
    echo -e "${GREEN}✅ Storage service is running${NC}"
    
    # Check if volumes are properly mounted
    docker exec auriel-ai-platform-storage-1 ls -la /var/lib/storage >/dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Storage volumes are properly mounted${NC}"
    else
        echo -e "${RED}❌ Storage volumes mount issue${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  Storage service is not running${NC}"
fi

# Summary
echo -e "\n📊 Storage Health Summary:"
echo "   Storage Root: $STORAGE_ROOT"
echo "   Total Space: $(df -h "$STORAGE_ROOT" | tail -1 | awk '{print $2}')"
echo "   Used Space: $(df -h "$STORAGE_ROOT" | tail -1 | awk '{print $3}')"
echo "   Available: $(df -h "$STORAGE_ROOT" | tail -1 | awk '{print $4}')"

# Check if any video processing is happening
processing_files=$(find "$STORAGE_ROOT/videos/processing" -type f 2>/dev/null | wc -l)
if [ "$processing_files" -gt 0 ]; then
    echo -e "\n${YELLOW}🎬 Active video processing: $processing_files files${NC}"
fi
