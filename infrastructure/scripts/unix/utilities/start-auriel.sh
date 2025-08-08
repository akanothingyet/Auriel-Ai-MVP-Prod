#!/bin/bash
# Auriel AI - Main Startup Script
# Points to the consolidated Docker setup

set -e

echo "🚀 Auriel AI - Starting Consolidated Docker Setup"
echo "================================================="

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONSOLIDATED_DIR="$SCRIPT_DIR/config/docker"

# Check if consolidated setup exists
if [ ! -d "$CONSOLIDATED_DIR" ]; then
    echo "❌ Error: Consolidated Docker setup not found at $CONSOLIDATED_DIR"
    echo "💡 Please ensure the consolidated setup is properly configured"
    exit 1
fi

# Check if docker-compose.yml exists
if [ ! -f "$CONSOLIDATED_DIR/docker-compose.yml" ]; then
    echo "❌ Error: docker-compose.yml not found in consolidated setup"
    exit 1
fi

echo "📂 Using consolidated setup at: $CONSOLIDATED_DIR"
echo "🎯 This includes all services: Database, Redis, Directus, Supabase, AI (52 systems), Frontend"
echo ""

# Change to consolidated directory and run deployment
cd "$CONSOLIDATED_DIR"

# Check if deployment script exists and use it
if [ -f "scripts/deploy.sh" ]; then
    echo "🔧 Running consolidated deployment script..."
    ./scripts/deploy.sh
else
    echo "🔧 Running docker-compose directly..."
    
    # Create network if it doesn't exist
    docker network create auriel-network 2>/dev/null || true
    
    # Start services
    docker-compose up -d
    
    echo "✅ Services started!"
    echo ""
    echo "🔍 Access Points:"
    echo "   • Frontend: http://localhost:3000"
    echo "   • Directus: http://localhost:8055"
    echo "   • Supabase: http://localhost:54321"
    echo "   • AI Orchestration: http://localhost:8001"
    echo ""
    echo "📊 Check status: docker-compose ps"
    echo "📋 View logs: docker-compose logs -f [service]"
fi