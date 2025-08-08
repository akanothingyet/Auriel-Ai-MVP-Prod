#!/bin/bash

# Storage Initialization Script for Auriel AI
# This script creates necessary storage directories and sets proper permissions

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
STORAGE_ROOT="$PROJECT_ROOT/auriel-ai-platform/volumes/storage"

echo -e "${BLUE}🚀 Initializing Auriel AI Storage Structure${NC}"

# Create main storage directories
echo -e "${GREEN}📁 Creating storage directories...${NC}"

# Main storage structure
directories=(
    # Video processing
    "$STORAGE_ROOT/videos/raw"
    "$STORAGE_ROOT/videos/processing"
    "$STORAGE_ROOT/videos/processed"
    "$STORAGE_ROOT/videos/failed"
    
    # Thumbnails
    "$STORAGE_ROOT/thumbnails/videos"
    "$STORAGE_ROOT/thumbnails/clips"
    
    # Clips
    "$STORAGE_ROOT/clips/generated"
    "$STORAGE_ROOT/clips/edited"
    "$STORAGE_ROOT/clips/approved"
    
    # Exports
    "$STORAGE_ROOT/exports/pending"
    "$STORAGE_ROOT/exports/completed"
    "$STORAGE_ROOT/exports/downloads"
    
    # Temporary storage
    "$STORAGE_ROOT/temp/uploads"
    "$STORAGE_ROOT/temp/chunks"
    "$STORAGE_ROOT/temp/processing"
    
    # Cache
    "$STORAGE_ROOT/cache/thumbnails"
    "$STORAGE_ROOT/cache/previews"
    "$STORAGE_ROOT/cache/transcodes"
    
    # Models and datasets (for AI)
    "$STORAGE_ROOT/models"
    "$STORAGE_ROOT/datasets"
    
    # Backups
    "$STORAGE_ROOT/backups/daily"
    "$STORAGE_ROOT/backups/weekly"
)

for dir in "${directories[@]}"; do
    if [ ! -d "$dir" ]; then
        mkdir -p "$dir"
        echo -e "  ✅ Created: ${dir#$PROJECT_ROOT/}"
    else
        echo -e "  ⏭️  Exists: ${dir#$PROJECT_ROOT/}"
    fi
done

# Set permissions
echo -e "\n${GREEN}🔒 Setting permissions...${NC}"

# Storage root should be accessible
chmod 755 "$STORAGE_ROOT"

# Set appropriate permissions for each directory type
# Videos - read/write for processing
find "$STORAGE_ROOT/videos" -type d -exec chmod 755 {} \;
find "$STORAGE_ROOT/videos" -type f -exec chmod 644 {} \; 2>/dev/null || true

# Thumbnails - read-heavy, write occasionally
find "$STORAGE_ROOT/thumbnails" -type d -exec chmod 755 {} \;
find "$STORAGE_ROOT/thumbnails" -type f -exec chmod 644 {} \; 2>/dev/null || true

# Temp - full access for processing
find "$STORAGE_ROOT/temp" -type d -exec chmod 777 {} \;

# Exports - protected
find "$STORAGE_ROOT/exports" -type d -exec chmod 755 {} \;

# Cache - accessible for reads
find "$STORAGE_ROOT/cache" -type d -exec chmod 755 {} \;

# Models - read-only after setup
find "$STORAGE_ROOT/models" -type d -exec chmod 755 {} \;

# Backups - restricted
find "$STORAGE_ROOT/backups" -type d -exec chmod 700 {} \;

# Create .gitkeep files to preserve empty directories
echo -e "\n${GREEN}📄 Creating .gitkeep files...${NC}"
for dir in "${directories[@]}"; do
    if [ ! -f "$dir/.gitkeep" ]; then
        touch "$dir/.gitkeep"
    fi
done

# Create storage info file
echo -e "\n${GREEN}📝 Creating storage info file...${NC}"
cat > "$STORAGE_ROOT/STORAGE_INFO.md" << EOF
# Auriel AI Storage Structure

## Directory Layout

### Videos
- **raw/**: Original uploaded videos
- **processing/**: Videos currently being processed
- **processed/**: Completed video processing output
- **failed/**: Videos that failed processing

### Thumbnails
- **videos/**: Thumbnails for full videos
- **clips/**: Thumbnails for video clips

### Clips
- **generated/**: AI-generated clips
- **edited/**: User-edited clips
- **approved/**: Clips approved for export

### Exports
- **pending/**: Export jobs waiting to be processed
- **completed/**: Finished exports ready for download
- **downloads/**: Downloaded export files

### Temp
- **uploads/**: Temporary upload chunks
- **chunks/**: Video chunk storage during upload
- **processing/**: Temporary processing workspace

### Cache
- **thumbnails/**: Cached thumbnail images
- **previews/**: Cached preview videos
- **transcodes/**: Cached transcoded videos

### Models
- AI model files for video processing

### Datasets
- Training datasets for AI models

### Backups
- **daily/**: Daily backups
- **weekly/**: Weekly backups

## Permissions
- Videos: 755 (directories), 644 (files)
- Temp: 777 (full access for processing)
- Backups: 700 (restricted access)
- Others: 755 (standard read/execute)

## Size Limits
- Raw videos: 10GB max
- Thumbnails: 50MB max
- Clips: 5GB max
- Exports: 5GB max
EOF

# Create cleanup script for temp files
echo -e "\n${GREEN}🧹 Creating cleanup script...${NC}"
cat > "$SCRIPT_DIR/cleanup-temp-storage.sh" << 'EOF'
#!/bin/bash

# Cleanup temporary storage files older than 7 days

STORAGE_ROOT="$(dirname "$0")/../auriel-ai-platform/volumes/storage"

echo "🧹 Cleaning up temporary storage..."

# Clean temp uploads older than 7 days
find "$STORAGE_ROOT/temp" -type f -mtime +7 -delete 2>/dev/null
find "$STORAGE_ROOT/temp" -type d -empty -delete 2>/dev/null

# Clean failed processing older than 30 days
find "$STORAGE_ROOT/videos/failed" -type f -mtime +30 -delete 2>/dev/null

# Clean old exports older than 14 days
find "$STORAGE_ROOT/exports/downloads" -type f -mtime +14 -delete 2>/dev/null

echo "✅ Cleanup completed"
EOF

chmod +x "$SCRIPT_DIR/cleanup-temp-storage.sh"

# Check if running in Docker context
if [ -f /.dockerenv ]; then
    echo -e "\n${YELLOW}⚠️  Running in Docker container${NC}"
    echo "Adjusting permissions for Docker user..."
    
    # Get the Docker user ID (usually 1000)
    DOCKER_UID=${DOCKER_UID:-1000}
    DOCKER_GID=${DOCKER_GID:-1000}
    
    # Change ownership for Docker
    chown -R $DOCKER_UID:$DOCKER_GID "$STORAGE_ROOT"
fi

# Create environment file with storage paths
echo -e "\n${GREEN}🔧 Creating storage environment file...${NC}"
cat > "$PROJECT_ROOT/auriel-ai-platform/.env.storage" << EOF
# Storage Configuration
STORAGE_ROOT=/app/storage
VIDEO_UPLOAD_PATH=/app/storage/videos/raw
VIDEO_PROCESSING_PATH=/app/storage/videos/processing
VIDEO_PROCESSED_PATH=/app/storage/videos/processed
THUMBNAIL_PATH=/app/storage/thumbnails
CLIPS_PATH=/app/storage/clips
EXPORTS_PATH=/app/storage/exports
TEMP_PATH=/app/storage/temp
CACHE_PATH=/app/storage/cache

# Storage Limits
MAX_VIDEO_SIZE=10737418240  # 10GB
MAX_THUMBNAIL_SIZE=52428800  # 50MB
MAX_CLIP_SIZE=5368709120     # 5GB
MAX_EXPORT_SIZE=5368709120   # 5GB

# Cleanup Settings
TEMP_FILE_TTL_DAYS=7
FAILED_FILE_TTL_DAYS=30
EXPORT_FILE_TTL_DAYS=14

# Storage Backend
STORAGE_BACKEND=filesystem
# STORAGE_BACKEND=s3  # Uncomment for MinIO/S3
EOF

echo -e "\n${BLUE}📊 Storage initialization complete!${NC}"
echo -e "${GREEN}✅ All directories created${NC}"
echo -e "${GREEN}✅ Permissions set${NC}"
echo -e "${GREEN}✅ Environment file created${NC}"
echo -e "${GREEN}✅ Cleanup script created${NC}"

echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Review and adjust permissions if needed"
echo "2. Configure Supabase storage buckets"
echo "3. Update Docker compose with volume mappings"
echo "4. Set up automated cleanup cron job"

# Display storage structure
echo -e "\n${BLUE}📁 Storage Structure:${NC}"
tree -L 3 "$STORAGE_ROOT" 2>/dev/null || ls -la "$STORAGE_ROOT"