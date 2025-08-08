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
