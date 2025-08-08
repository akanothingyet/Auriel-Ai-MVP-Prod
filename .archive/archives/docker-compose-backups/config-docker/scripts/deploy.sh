#!/bin/bash
# Auriel AI - Consolidated Deployment Script

set -e

echo "🚀 Auriel AI - Consolidated Docker Deployment"
echo "============================================"

# Change to the consolidated docker directory
cd "$(dirname "$0")/.."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📋 Creating .env file from template..."
    cp .env.template .env
    echo "⚠️  Please edit .env file with your actual values before proceeding!"
    echo "💡 Key values to update:"
    echo "   - POSTGRES_PASSWORD"
    echo "   - REDIS_PASSWORD" 
    echo "   - JWT_SECRET"
    echo "   - DIRECTUS_KEY and DIRECTUS_SECRET"
    echo "   - ADMIN_EMAIL and ADMIN_PASSWORD"
    echo "   - OPENAI_API_KEY"
    echo "   - MINIO_ROOT_PASSWORD"
    echo ""
    read -p "Press Enter after updating .env file..."
fi

# Create Docker network
echo "🌐 Creating Docker network..."
docker network create auriel-network 2>/dev/null || echo "Network already exists"

# Load environment variables
source .env

echo "🏗️  Building and starting services..."
echo "📊 This deployment includes:"
echo "   ✅ PostgreSQL + pgBouncer (Database)"
echo "   ✅ Redis Cluster (3 instances + Sentinel)"
echo "   ✅ Directus (Control Plane)"
echo "   ✅ Complete Supabase Stack"
echo "   ✅ AI Orchestration (52 Systems)"
echo "   ✅ MCP Server (Claude Integration)"
echo "   ✅ Video Processing Pipeline"
echo "   ✅ Frontend Dashboard"
echo "   ✅ Monitoring Stack (optional)"
echo "   ✅ Nginx Reverse Proxy (optional)"
echo ""

# Start core services first
echo "🔧 Starting core infrastructure..."
docker-compose up -d postgres pgbouncer redis-master redis-video redis-session redis-sentinel minio

echo "⏳ Waiting for core services to be healthy..."
sleep 30

# Start Supabase stack
echo "🔧 Starting Supabase services..."
docker-compose up -d kong auth realtime storage rest meta studio edge-runtime

echo "⏳ Waiting for Supabase services..."
sleep 20

# Start Directus
echo "🔧 Starting Directus control plane..."
docker-compose up -d directus

echo "⏳ Waiting for Directus..."
sleep 15

# Start AI services
echo "🧠 Starting AI orchestration services..."
docker-compose up -d ai-orchestration mcp-server

echo "⏳ Waiting for AI services..."
sleep 10

# Start video processing
echo "🎥 Starting video processing services..."
docker-compose up -d ai-video-processor video-queue-manager websocket-server

# Start frontend
echo "🎨 Starting frontend..."
docker-compose up -d frontend

echo "📊 Deployment Summary:"
echo "======================"
echo "🔍 Access Points:"
echo "   • Frontend Dashboard: http://localhost:3000"
echo "   • Directus Admin: http://localhost:8055"
echo "   • Supabase Studio: http://localhost:54323"
echo "   • Supabase API: http://localhost:54321"
echo "   • AI Orchestration: http://localhost:8001"
echo "   • MCP Server: http://localhost:8080"
echo "   • MinIO Console: http://localhost:9001"
echo ""
echo "🏥 Health Checks:"
echo "   • All services include health checks"
echo "   • Use: docker-compose ps"
echo "   • Use: docker-compose logs [service]"
echo ""
echo "📈 Optional Services:"
echo "   • Monitoring: docker-compose --profile monitoring up -d"
echo "   • Production: docker-compose --profile production up -d"
echo ""

# Optional monitoring stack
read -p "🔍 Deploy monitoring stack? (y/N): " deploy_monitoring
if [ "$deploy_monitoring" = "y" ] || [ "$deploy_monitoring" = "Y" ]; then
    echo "📊 Starting monitoring services..."
    docker-compose --profile monitoring up -d
    echo "   • Prometheus: http://localhost:9090"
    echo "   • Grafana: http://localhost:3001"
    echo "   • Loki: http://localhost:3100"
fi

echo ""
echo "✅ Auriel AI deployment completed!"
echo "🎯 52 AI systems are now available via the orchestration service"
echo "💡 Check service status: docker-compose ps"
echo "📋 View logs: docker-compose logs -f [service-name]"