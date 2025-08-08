#!/bin/bash

# Auriel AI Directus Redis Diagnostic Script
# Comprehensive diagnosis of Redis connectivity issues
# Updated: 2025-07-28

set -e

echo "🔍 Diagnosing Auriel AI Directus Redis Issues..."
echo "================================================"

# Load environment variables
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Environment variables loaded"
else
    echo "❌ .env file not found!"
    exit 1
fi

REDIS_PASSWORD="${REDIS_PASSWORD:-AurielRedis2024}"

echo ""
echo "🔧 Environment Configuration:"
echo "-----------------------------"
echo "  REDIS_PASSWORD: ${REDIS_PASSWORD:0:8}***"
echo "  DB_PASSWORD: ${DB_PASSWORD:0:8}***"
echo "  DIRECTUS_PUBLIC_URL: ${DIRECTUS_PUBLIC_URL:-http://localhost:8055}"
echo ""

echo "📦 Docker Container Status:"
echo "---------------------------"
docker-compose ps | grep -E "(directus|redis)" || echo "❌ No matching containers found"

echo ""
echo "🔍 Container Health Checks:"
echo "---------------------------"

# Check each Redis container individually
for service in redis-session-master redis-video-master redis-ai-master; do
    echo -n "$service: "
    
    if docker-compose ps | grep "$service" | grep -q "Up"; then
        echo -n "✅ RUNNING "
        
        # Check health status
        if docker-compose ps | grep "$service" | grep -q "healthy"; then
            echo "✅ HEALTHY"
        elif docker-compose ps | grep "$service" | grep -q "unhealthy"; then
            echo "❌ UNHEALTHY"
        else
            echo "🟡 STARTING"
        fi
    else
        echo "❌ NOT RUNNING"
    fi
done

# Check Directus container
echo -n "directus: "
if docker-compose ps | grep "directus" | grep -q "Up"; then
    echo -n "✅ RUNNING "
    
    if docker-compose ps | grep "directus" | grep -q "healthy"; then
        echo "✅ HEALTHY"
    elif docker-compose ps | grep "directus" | grep -q "unhealthy"; then
        echo "❌ UNHEALTHY"  
    else
        echo "🟡 STARTING"
    fi
else
    echo "❌ NOT RUNNING"
fi

echo ""
echo "📋 Recent Container Logs:"
echo "------------------------"

# Show recent logs for debugging
echo "🔸 Redis Session Master logs:"
docker-compose logs --tail=10 redis-session-master 2>/dev/null || echo "❌ Cannot access logs"

echo ""
echo "🔸 Directus logs:"
docker-compose logs --tail=15 directus 2>/dev/null || echo "❌ Cannot access logs"

echo ""
echo "🌐 Network Connectivity Tests:"
echo "------------------------------"

# Test network connectivity
echo -n "Directus → Redis Session Master: "
if docker-compose exec -T directus ping -c 1 redis-session-master >/dev/null 2>&1; then
    echo "✅ REACHABLE"
    
    # Test port connectivity
    echo -n "  └─ Port 6382 connectivity: "
    if docker-compose exec -T directus nc -z redis-session-master 6382 2>/dev/null; then
        echo "✅ OPEN"
    else
        echo "❌ CLOSED"
    fi
else
    echo "❌ UNREACHABLE"
fi

# Test DNS resolution
echo -n "DNS resolution (redis-session-master): "
if docker-compose exec -T directus nslookup redis-session-master >/dev/null 2>&1; then
    echo "✅ RESOLVED"
else
    echo "❌ NOT RESOLVED"
fi

echo ""
echo "🔐 Redis Authentication Tests:"
echo "------------------------------"

# Test Redis authentication from host
echo -n "Host → Redis (auth test): "
if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" ping >/dev/null 2>&1; then
    echo "✅ SUCCESS"
else
    echo "❌ FAILED"
    
    # Try without password
    echo -n "  └─ Trying without password: "
    if redis-cli -h localhost -p 6382 ping >/dev/null 2>&1; then
        echo "⚠️  SUCCESS (no auth required!)"
    else
        echo "❌ ALSO FAILED"
    fi
fi

# Test Redis authentication from Directus container  
echo -n "Directus → Redis (auth test): "
if docker-compose exec -T directus redis-cli -h redis-session-master -p 6382 -a "$REDIS_PASSWORD" ping 2>/dev/null | grep -q "PONG"; then
    echo "✅ SUCCESS"
else
    echo "❌ FAILED"
    
    # Check if redis-cli is available in Directus container
    echo -n "  └─ Redis CLI availability: "
    if docker-compose exec -T directus which redis-cli >/dev/null 2>&1; then
        echo "✅ AVAILABLE"
    else
        echo "❌ NOT INSTALLED"
        echo "     Installing redis-cli in Directus container..."
        docker-compose exec -T directus apk add redis >/dev/null 2>&1 || echo "     Failed to install redis-cli"
    fi
fi

echo ""
echo "⚙️  Directus Configuration Analysis:"
echo "-----------------------------------"

# Check Directus environment variables
echo "🔸 Redis-related environment variables in Directus:"
docker-compose exec -T directus env 2>/dev/null | grep -E "(CACHE|REDIS|SESSION|RATE)" | sort || echo "❌ Cannot access Directus environment"

echo ""
echo "🔸 Directus internal Redis connection test:"
# Test if Directus can actually connect to Redis internally
if docker-compose exec -T directus node -e "
const redis = require('redis');
const client = redis.createClient({
  host: 'redis-session-master',
  port: 6382,
  password: '$REDIS_PASSWORD'
});
client.on('connect', () => { console.log('✅ Redis connection successful'); process.exit(0); });
client.on('error', (err) => { console.log('❌ Redis connection failed:', err.message); process.exit(1); });
setTimeout(() => { console.log('⏰ Connection timeout'); process.exit(1); }, 5000);
" 2>/dev/null; then
    echo "✅ Internal connection test passed"
else
    echo "❌ Internal connection test failed"
fi

echo ""
echo "📊 Redis Performance and Status:"
echo "--------------------------------"

# Get Redis info for each instance
for port in 6380 6381 6382; do
    case $port in
        6380) tier="Video Processing" ;;
        6381) tier="AI Model Cache" ;;
        6382) tier="Session Storage" ;;
    esac
    
    echo "🔸 $tier Redis (port $port):"
    
    if info=$(redis-cli -h localhost -p $port -a "$REDIS_PASSWORD" info server,memory,clients 2>/dev/null); then
        redis_version=$(echo "$info" | grep "redis_version:" | cut -d: -f2 | tr -d '\r')
        used_memory=$(echo "$info" | grep "used_memory_human:" | cut -d: -f2 | tr -d '\r')
        max_memory=$(echo "$info" | grep "maxmemory_human:" | cut -d: -f2 | tr -d '\r')
        connected_clients=$(echo "$info" | grep "connected_clients:" | cut -d: -f2 | tr -d '\r')
        
        echo "    Version: $redis_version"
        echo "    Memory: $used_memory / $max_memory"
        echo "    Clients: $connected_clients"
        echo "    Status: ✅ OPERATIONAL"
    else
        echo "    Status: ❌ NOT ACCESSIBLE"
    fi
    echo ""
done

echo ""
echo "🔧 Configuration File Verification:"  
echo "-----------------------------------"

# Check if our fixed config files exist
echo -n "Redis Session config file: "
if [ -f "config/redis/redis-session-master-fixed.conf" ]; then
    echo "✅ EXISTS"
    echo "  └─ Password in config: $(grep 'requirepass' config/redis/redis-session-master-fixed.conf | head -1)"
else
    echo "❌ MISSING"
fi

echo -n "Docker volume mapping: "
if docker-compose config | grep -q "redis-session-master-fixed.conf"; then
    echo "✅ MAPPED"
else
    echo "❌ NOT MAPPED"
fi

echo ""
echo "💡 Recommended Actions:"
echo "=======================" 

# Provide specific recommendations based on findings
redis_running=$(docker-compose ps | grep redis-session-master | grep -q "Up" && echo "yes" || echo "no")
directus_running=$(docker-compose ps | grep directus | grep -q "Up" && echo "yes" || echo "no")
redis_auth=$(redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" ping >/dev/null 2>&1 && echo "yes" || echo "no")

if [ "$redis_running" = "no" ]; then
    echo "🚨 CRITICAL: Redis containers not running"
    echo "   → Run: docker-compose up -d redis-session-master redis-video-master redis-ai-master"
    echo ""
fi

if [ "$directus_running" = "no" ]; then
    echo "🚨 CRITICAL: Directus container not running"  
    echo "   → Run: docker-compose up -d directus"
    echo ""
fi

if [ "$redis_auth" = "no" ] && [ "$redis_running" = "yes" ]; then
    echo "⚠️  WARNING: Redis authentication failing"
    echo "   → Check password in .env file"
    echo "   → Verify config files have correct password"
    echo "   → Run: docker-compose restart redis-session-master"
    echo ""
fi

if [ "$redis_running" = "yes" ] && [ "$directus_running" = "yes" ] && [ "$redis_auth" = "yes" ]; then
    if curl -f -s http://localhost:8055/server/health >/dev/null 2>&1; then
        echo "🎉 SYSTEM APPEARS HEALTHY"
        echo "   → All services running and accessible"
        echo "   → Test with: ./test-redis-connectivity.sh"
    else
        echo "⚠️  SERVICES RUNNING BUT DIRECTUS UNHEALTHY"
        echo "   → Check Directus logs: docker-compose logs directus"
        echo "   → Verify Directus Redis configuration"
    fi
fi

echo ""
echo "🔧 Quick Fix Commands:"
echo "====================="
echo "# Restart Redis services:"
echo "docker-compose restart redis-session-master redis-video-master redis-ai-master"
echo ""
echo "# Restart Directus:"
echo "docker-compose restart directus"
echo ""
echo "# Full system restart:"
echo "docker-compose down && docker-compose up -d"
echo ""
echo "# View live logs:"
echo "docker-compose logs -f directus redis-session-master"

echo ""
echo "🏁 Diagnosis Complete!"
echo "====================="