#!/bin/bash
# Archive obsolete Docker setups after consolidation

set -e

echo "📦 Archiving Obsolete Docker Setups"
echo "==================================="

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
ARCHIVE_DIR="$PROJECT_ROOT/archived-docker-setups-$(date +%Y%m%d_%H%M%S)"

echo "📁 Project root: $PROJECT_ROOT"
echo "📁 Archive directory: $ARCHIVE_DIR"

# Create archive directory
mkdir -p "$ARCHIVE_DIR"

echo ""
echo "🔍 Identifying obsolete Docker configurations..."

# List of directories and files to archive
OBSOLETE_PATHS=(
    "docker"
    "auriel-ai-platform/docker-compose*.yml"
    "auriel-ai-platform/containers"
    "auriel-ai-platform/volumes"
    "auriel-ai-platform/config"
    "auriel-ai-docker-package-mac"
    "migration-backup-20250731_143831"
    "migration-backup-20250731_143847"
    "migration-backup-manual"
)

echo ""
echo "📋 Will archive the following:"
for path in "${OBSOLETE_PATHS[@]}"; do
    full_path="$PROJECT_ROOT/$path"
    if [ -e "$full_path" ]; then
        echo "   ✅ $path"
    else
        echo "   ⚠️  $path (not found, skipping)"
    fi
done

echo ""
read -p "❓ Proceed with archiving? This will move old Docker setups to archive. (y/N): " confirm

if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
    echo "❌ Archive cancelled"
    exit 0
fi

echo ""
echo "📦 Archiving obsolete Docker setups..."

# Archive each path
for path in "${OBSOLETE_PATHS[@]}"; do
    full_path="$PROJECT_ROOT/$path"
    if [ -e "$full_path" ]; then
        echo "📁 Archiving $path..."
        
        # Create directory structure in archive
        archive_path="$ARCHIVE_DIR/$(dirname "$path")"
        mkdir -p "$archive_path"
        
        # Move to archive
        mv "$full_path" "$ARCHIVE_DIR/$path"
        echo "   ✅ Moved to archive"
    fi
done

# Create a README in the archive
cat > "$ARCHIVE_DIR/README.md" << EOF
# Archived Docker Setups - $(date)

This directory contains the obsolete Docker configurations that were consolidated into \`config/docker/\`.

## Archived Components

### /docker Directory
- Original consolidated attempt
- Contains most complete configuration
- **Used as basis for new consolidated setup**

### /auriel-ai-platform Directory  
- Complex multi-Redis setup
- Comprehensive service definitions
- Overly complex for production use

### /auriel-ai-docker-package-mac Directory
- Simplified production setup
- Optimized for 4GB systems
- Missing video processing and AI orchestration

### Migration Backups
- Various backup directories from previous consolidation attempts

## New Consolidated Setup

All these configurations have been analyzed and the best components consolidated into:
\`config/docker/\`

This new setup includes:
- ✅ All 52 AI systems integration
- ✅ Complete Supabase self-hosted stack
- ✅ Video processing pipeline
- ✅ Monitoring and observability
- ✅ Production-ready configurations
- ✅ Simplified management

## Restoration

If you need to restore any of these configurations:
1. Copy the desired directory back to the project root
2. Update any references in scripts
3. Ensure environment variables are configured

**Note: The consolidated setup in \`config/docker/\` is recommended for all use cases.**
EOF

echo ""
echo "📊 Archive Summary:"
echo "=================="
echo "📁 Archive location: $ARCHIVE_DIR"
echo "📦 Total archived items: $(find "$ARCHIVE_DIR" -mindepth 1 -maxdepth 1 | wc -l)"
echo ""
echo "✅ Obsolete Docker setups archived successfully!"
echo ""
echo "🎯 Next steps:"
echo "   1. Test the consolidated setup: cd config/docker && ./scripts/deploy.sh"
echo "   2. Verify all services are working"
echo "   3. Update any remaining references to old paths"
echo "   4. Delete archive directory if everything works correctly"
echo ""
echo "💡 To use the new consolidated setup:"
echo "   cd config/docker"
echo "   ./scripts/deploy.sh"