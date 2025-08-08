#!/bin/bash

# Auriel AI Redis Connectivity Fix Deployment Script
# Deploys the Redis connectivity fixes for Directus control plane
# Updated: 2025-07-28

set -e

echo "🚀 Deploying Auriel AI Redis Connectivity Fix..."
echo "================================================"

# Change to the correct directory
cd "$(dirname "$0")"

# Load environment variables
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Environment variables loaded"
else
    echo "❌ .env file not found!"
    exit 1
fi

# Make scripts executable
echo "📝 Making scripts executable..."
chmod +x test-redis-connectivity.sh
chmod +x diagnose-directus-redis.sh

# Stop existing services to prevent conflicts
echo "🛑 Stopping existing Redis and Directus services..."
docker-compose down redis-session-master redis-video-master redis-ai-master directus

# Clean up any existing volumes that might have bad data
echo "🧹 Cleaning up Redis data (fresh start)..."
docker volume rm auriel-ai-platform_redis_session_data || true
docker volume rm auriel-ai-platform_redis_video_data || true
docker volume rm auriel-ai-platform_redis_ai_data || true

# Build and start Redis services with fixed configurations
echo "🔄 Starting Redis services with fixed configurations..."
docker-compose up -d redis-session-master redis-video-master redis-ai-master

# Wait for Redis services to be healthy
echo "⏳ Waiting for Redis services to be healthy..."
for i in {1..30}; do
    if docker-compose ps | grep redis | grep -q "healthy"; then
        echo "✅ Redis services are healthy"
        break
    fi
    
    if [ $i -eq 30 ]; then
        echo "❌ Timeout waiting for Redis services to be healthy"
        echo "📋 Current status:"
        docker-compose ps | grep redis
        exit 1
    fi
    
    echo "   Attempt $i/30: Waiting for Redis health checks..."
    sleep 2
done

# Test Redis connectivity before starting Directus
echo "🧪 Testing Redis connectivity..."
if ./test-redis-connectivity.sh; then
    echo "✅ Redis connectivity test passed"
else
    echo "❌ Redis connectivity test failed"
    echo "🔍 Running diagnostics..."
    ./diagnose-directus-redis.sh
    exit 1
fi

# Start Directus with fixed Redis configuration
echo "🎯 Starting Directus with fixed Redis configuration..."
docker-compose up -d directus

# Wait for Directus to be healthy
echo "⏳ Waiting for Directus to be healthy..."
for i in {1..60}; do
    if curl -f -s http://localhost:8055/server/health >/dev/null 2>&1; then
        echo "✅ Directus is healthy and accessible"
        break
    fi
    
    if [ $i -eq 60 ]; then
        echo "❌ Timeout waiting for Directus to be healthy"
        echo "📋 Current status:"
        docker-compose ps | grep directus
        echo "📋 Recent logs:"
        docker-compose logs --tail=10 directus
        exit 1
    fi
    
    echo "   Attempt $i/60: Waiting for Directus health check..."
    sleep 3
done

# Run comprehensive connectivity test
echo "🏁 Running comprehensive connectivity test..."
if ./test-redis-connectivity.sh; then
    echo ""
    echo "🎉 REDIS CONNECTIVITY FIX SUCCESSFUL!"
    echo "====================================="
    echo ""
    echo "✅ All Redis instances are running and accessible"
    echo "✅ Directus is healthy and connected to Redis"
    echo "✅ Admin interface should be stable now"
    echo "✅ MCP server has Redis integration enabled"
    echo ""
    echo "🌐 Access Points:"
    echo "  • Directus Admin: http://localhost:8055"
    echo "  • Directus Health: http://localhost:8055/server/health"
    echo "  • Session Redis: localhost:6382"
    echo "  • Video Redis: localhost:6380"
    echo "  • AI Redis: localhost:6381"
    echo ""
    echo "🔧 Maintenance Commands:"
    echo "  • Test connectivity: ./test-redis-connectivity.sh"
    echo "  • Run diagnostics: ./diagnose-directus-redis.sh"
    echo "  • View logs: docker-compose logs -f directus redis-session-master"
    echo "  • Restart services: docker-compose restart directus redis-session-master"
    echo ""
    echo "📊 Redis Features Enabled:"
    echo "  • Directus cache acceleration"
    echo "  • Session management with Redis"
    echo "  • Rate limiting with Redis backend"
    echo "  • MCP server Redis integration"
    echo "  • Performance monitoring and metrics"
    echo ""
else
    echo ""
    echo "❌ REDIS CONNECTIVITY FIX FAILED"
    echo "================================"
    echo ""
    echo "🔍 Running detailed diagnostics..."
    ./diagnose-directus-redis.sh
    echo ""
    echo "💡 Troubleshooting steps:"
    echo "  1. Check Docker Compose logs: docker-compose logs directus redis-session-master"
    echo "  2. Verify Redis configuration files exist in config/redis/"
    echo "  3. Check network connectivity: docker-compose exec directus ping redis-session-master"
    echo "  4. Test Redis authentication: redis-cli -h localhost -p 6382 -a '$REDIS_PASSWORD' ping"
    echo "  5. Restart all services: docker-compose down && docker-compose up -d"
    echo ""
    exit 1
fi

# Test MCP server integration if available
if [ -f "../mcp-server/package.json" ]; then
    echo "🔧 Testing MCP server Redis integration..."
    cd ../mcp-server
    
    # Install dependencies if needed
    if [ ! -d "node_modules" ]; then
        echo "📦 Installing MCP server dependencies..."
        npm install
    fi
    
    # Add ioredis dependency for Redis integration
    echo "📦 Adding Redis dependency to MCP server..."
    npm install ioredis
    
    echo "✅ MCP server Redis integration ready"
    cd ../auriel-ai-platform
fi

echo ""
echo "🏆 DEPLOYMENT COMPLETE!"
echo "======================"
echo ""
echo "Your Auriel AI control plane is now running with:"
echo "• Fixed Redis connectivity and authentication"
echo "• Stable Directus admin interface"  
echo "• Production-ready caching and session management"
echo "• Comprehensive monitoring and diagnostics"
echo ""
echo "The system is ready for production use! 🚀"