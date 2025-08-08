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
