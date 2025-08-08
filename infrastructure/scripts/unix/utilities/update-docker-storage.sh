#!/bin/bash

# Update Docker Compose Storage Configuration Script
# This script creates a docker-compose override file for proper storage mapping

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PLATFORM_DIR="$PROJECT_ROOT/auriel-ai-platform"

echo -e "${BLUE}🐳 Creating Docker Compose Storage Override${NC}"

# Create docker-compose.storage.yml
cat > "$PLATFORM_DIR/docker-compose.storage.yml" << 'EOF'
# Docker Compose Storage Override
# This file configures proper volume mappings for video processing

version: '3.8'

services:
  # Update storage service with proper volume mappings
  storage:
    volumes:
      - ./volumes/storage:/var/lib/storage:z
      - ./volumes/storage/temp/uploads:/tmp/uploads:z
      - ./volumes/storage/videos:/var/lib/storage/videos:z
      - ./volumes/storage/thumbnails:/var/lib/storage/thumbnails:z
      - ./volumes/storage/clips:/var/lib/storage/clips:z
      - ./volumes/storage/exports:/var/lib/storage/exports:z
    environment:
      # Additional storage paths
      VIDEO_UPLOAD_PATH: /var/lib/storage/videos/raw
      VIDEO_PROCESSING_PATH: /var/lib/storage/videos/processing
      VIDEO_PROCESSED_PATH: /var/lib/storage/videos/processed
      THUMBNAIL_PATH: /var/lib/storage/thumbnails
      CLIPS_PATH: /var/lib/storage/clips
      EXPORTS_PATH: /var/lib/storage/exports
      TEMP_PATH: /var/lib/storage/temp

  # Update AI orchestrator with proper volume mappings
  ai-orchestrator:
    volumes:
      - ./volumes/storage/videos/processing:/app/processing:z
      - ./volumes/storage:/app/storage:z
      - ./volumes/storage/cache:/app/cache:z
      - ./volumes/storage/models:/app/models:ro
      - ./volumes/storage/datasets:/app/datasets:ro
      - ./volumes/storage/videos/raw:/app/videos/raw:ro
      - ./volumes/storage/videos/processed:/app/videos/processed:z
      - ./volumes/storage/clips:/app/clips:z
      - ./volumes/storage/thumbnails:/app/thumbnails:z
    environment:
      # Storage paths
      VIDEO_INPUT_PATH: /app/videos/raw
      VIDEO_OUTPUT_PATH: /app/videos/processed
      VIDEO_PROCESSING_PATH: /app/processing
      CLIPS_OUTPUT_PATH: /app/clips
      THUMBNAILS_OUTPUT_PATH: /app/thumbnails
      MODELS_PATH: /app/models
      CACHE_PATH: /app/cache

  # Update upload handler with proper volume mappings
  upload-handler:
    volumes:
      - ./volumes/storage/videos/raw:/app/uploads:z
      - ./volumes/storage/temp:/app/temp:z
      - ./volumes/storage/temp/chunks:/app/chunks:z
    environment:
      UPLOAD_PATH: /app/uploads
      TEMP_PATH: /app/temp
      CHUNK_PATH: /app/chunks
      MAX_CHUNK_SIZE: 104857600  # 100MB chunks
      CLEANUP_INTERVAL: 3600     # Clean temp files hourly

  # Update NGINX with proper storage access
  nginx:
    volumes:
      - ./config/nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./config/nginx/conf.d:/etc/nginx/conf.d:ro
      - ./volumes/storage:/var/www/storage:ro
      - ./volumes/storage/videos/processed:/var/www/videos:ro
      - ./volumes/storage/thumbnails:/var/www/thumbnails:ro
      - ./volumes/storage/clips:/var/www/clips:ro
      - ./volumes/storage/exports:/var/www/exports:ro
      - nginx_cache:/var/cache/nginx
      - nginx_logs:/var/log/nginx

  # Update imgproxy with proper storage access
  imgproxy:
    volumes:
      - ./volumes/storage:/var/lib/storage:ro
      - ./volumes/storage/thumbnails:/var/lib/thumbnails:ro
      - ./volumes/storage/videos/processed:/var/lib/videos:ro

# Remove old volume definitions and use bind mounts for better control
volumes:
  # Keep only the essential named volumes
  postgres_data:
  redis_video_data:
  redis_ai_data:
  redis_session_data:
  redis_video_replica_data:
  redis_ai_replica_data:
  redis_session_replica_data:
  redis_sentinel_1_data:
  redis_sentinel_2_data:
  redis_sentinel_3_data:
  minio_data:
  nginx_cache:
  nginx_logs:
  edge_runtime_cache:
  # Remove these as we're using bind mounts
  # video_processing:
  # video_cache:
  # upload_temp:
  # video_storage:
  # thumbnail_storage:
EOF

echo -e "${GREEN}✅ Created docker-compose.storage.yml${NC}"

# Create a startup script that includes storage volumes
echo -e "\n${BLUE}📝 Creating storage-aware startup script...${NC}"

cat > "$PLATFORM_DIR/start-with-storage.sh" << 'EOF'
#!/bin/bash

# Startup script with storage configuration

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "🚀 Starting Auriel AI with proper storage configuration..."

# Ensure storage directories exist
if [ ! -d "$SCRIPT_DIR/volumes/storage" ]; then
    echo "⚠️  Storage directories not found. Running initialization..."
    "$SCRIPT_DIR/../scripts/init-storage.sh"
fi

# Check permissions
echo "🔒 Checking storage permissions..."
if [ -w "$SCRIPT_DIR/volumes/storage" ]; then
    echo "✅ Storage directory is writable"
else
    echo "❌ Storage directory is not writable. Fixing permissions..."
    sudo chmod -R 755 "$SCRIPT_DIR/volumes/storage"
fi

# Start services with storage override
echo "🐳 Starting Docker services..."
docker-compose -f docker-compose.yml -f docker-compose.storage.yml up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 10

# Check service health
docker-compose ps

echo "✅ Auriel AI started with storage configuration"
echo "📁 Storage root: $SCRIPT_DIR/volumes/storage"
echo "🌐 Access the platform at: http://localhost:3000"
EOF

chmod +x "$PLATFORM_DIR/start-with-storage.sh"

echo -e "${GREEN}✅ Created start-with-storage.sh${NC}"

# Create a storage health check script
echo -e "\n${BLUE}🩺 Creating storage health check script...${NC}"

cat > "$SCRIPT_DIR/check-storage-health.sh" << 'EOF'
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
EOF

chmod +x "$SCRIPT_DIR/check-storage-health.sh"

echo -e "${GREEN}✅ Created check-storage-health.sh${NC}"

# Create cron job setup script
echo -e "\n${BLUE}⏰ Creating cron job setup script...${NC}"

cat > "$SCRIPT_DIR/setup-storage-cron.sh" << 'EOF'
#!/bin/bash

# Setup cron jobs for storage maintenance

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "⏰ Setting up storage maintenance cron jobs..."

# Create cron job entries
CRON_JOBS="
# Auriel AI Storage Maintenance
0 2 * * * $SCRIPT_DIR/cleanup-temp-storage.sh >> /var/log/auriel-storage-cleanup.log 2>&1
0 * * * * $SCRIPT_DIR/check-storage-health.sh >> /var/log/auriel-storage-health.log 2>&1
"

# Add to crontab
(crontab -l 2>/dev/null | grep -v "Auriel AI Storage"; echo "$CRON_JOBS") | crontab -

echo "✅ Cron jobs installed:"
echo "   - Daily cleanup at 2 AM"
echo "   - Hourly health checks"
echo ""
echo "View logs at:"
echo "   - /var/log/auriel-storage-cleanup.log"
echo "   - /var/log/auriel-storage-health.log"
EOF

chmod +x "$SCRIPT_DIR/setup-storage-cron.sh"

echo -e "${GREEN}✅ Created setup-storage-cron.sh${NC}"

echo -e "\n${BLUE}📊 Docker storage configuration complete!${NC}"
echo -e "${GREEN}✅ Created docker-compose.storage.yml${NC}"
echo -e "${GREEN}✅ Created startup and health check scripts${NC}"
echo -e "${GREEN}✅ Created cron job setup script${NC}"

echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Review docker-compose.storage.yml"
echo "2. Run: cd auriel-ai-platform && ./start-with-storage.sh"
echo "3. Run: ./scripts/check-storage-health.sh"
echo "4. Optional: Run ./scripts/setup-storage-cron.sh for automated maintenance"