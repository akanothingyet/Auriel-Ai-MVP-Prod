#!/bin/bash

# Auriel AI Redis Connectivity Test Script
# Tests all Redis connections and Directus integration
# Updated: 2025-07-28

set -e

echo "🧪 Testing Auriel AI Redis Connectivity..."
echo "=========================================="

# Load environment variables
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Environment variables loaded"
else
    echo "❌ .env file not found!"
    exit 1
fi

REDIS_PASSWORD="${REDIS_PASSWORD:-AurielRedis2024}"

# Test function
test_redis_connection() {
    local host=$1
    local port=$2
    local name=$3
    local password=${4:-$REDIS_PASSWORD}
    
    echo -n "Testing $name ($host:$port)... "
    
    if redis-cli -h "$host" -p "$port" -a "$password" ping >/dev/null 2>&1; then
        echo "✅ CONNECTED"
        
        # Test basic operations
        echo -n "  └─ Testing operations... "
        if redis-cli -h "$host" -p "$port" -a "$password" set "test:$port" "working" >/dev/null 2>&1; then
            if [ "$(redis-cli -h "$host" -p "$port" -a "$password" get "test:$port" 2>/dev/null)" = "working" ]; then
                echo "✅ READ/WRITE OK"
                redis-cli -h "$host" -p "$port" -a "$password" del "test:$port" >/dev/null 2>&1
            else
                echo "❌ READ FAILED"
            fi
        else
            echo "❌ WRITE FAILED"
        fi
        
        return 0
    else
        echo "❌ FAILED"
        return 1
    fi
}

# Test Docker containers status
echo ""
echo "📋 Docker Container Status:"
echo "----------------------------"
docker-compose ps | grep -E "(directus|redis)" || echo "❌ No matching containers found"

echo ""
echo "🔌 Testing Redis Instances:"
echo "----------------------------"

# Test all Redis instances  
test_redis_connection "localhost" "6382" "Session Master" "$REDIS_PASSWORD"
test_redis_connection "localhost" "6380" "Video Master" "$REDIS_PASSWORD"
test_redis_connection "localhost" "6381" "AI Master" "$REDIS_PASSWORD"

echo ""
echo "🎯 Testing Directus-Specific Operations:"
echo "----------------------------------------"

# Test Directus cache operations
echo -n "Testing Directus cache namespace... "
if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" set "directus:cache:test" "directus_working" >/dev/null 2>&1; then
    if [ "$(redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" get "directus:cache:test" 2>/dev/null)" = "directus_working" ]; then
        echo "✅ WORKING"
        redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" del "directus:cache:test" >/dev/null 2>&1
    else
        echo "❌ FAILED (read)"
    fi
else
    echo "❌ FAILED (write)"
fi

# Test session storage
echo -n "Testing session storage... "
if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" hset "directus:session:test" "user_id" "test_user" "created" "$(date +%s)" >/dev/null 2>&1; then
    if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" hget "directus:session:test" "user_id" >/dev/null 2>&1; then
        echo "✅ WORKING"
        redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" del "directus:session:test" >/dev/null 2>&1
    else
        echo "❌ FAILED (read)"
    fi
else
    echo "❌ FAILED (write)"
fi

# Test rate limiting
echo -n "Testing rate limiting storage... "
if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" incr "directus:ratelimit:test" >/dev/null 2>&1; then
    redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" expire "directus:ratelimit:test" 60 >/dev/null 2>&1
    echo "✅ WORKING"
    redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" del "directus:ratelimit:test" >/dev/null 2>&1
else
    echo "❌ FAILED"
fi

echo ""
echo "🏥 Testing Directus Health:"
echo "---------------------------"

# Test Directus health endpoint
echo -n "Testing Directus server health... "
if curl -f -s http://localhost:8055/server/health >/dev/null 2>&1; then
    echo "✅ HEALTHY"
    
    # Get detailed health info
    echo "  └─ Health details:"
    curl -s http://localhost:8055/server/health | jq '.' 2>/dev/null || echo "    (Health response received but not JSON formatted)"
else
    echo "❌ UNHEALTHY"
    
    # Check if Directus is even running
    if docker-compose ps | grep directus | grep -q "Up"; then
        echo "  └─ Container is running, but health check failed"
        echo "  └─ Recent logs:"
        docker-compose logs --tail=5 directus 2>/dev/null || echo "    (Cannot access logs)"
    else
        echo "  └─ Container is not running"
    fi
fi

echo ""
echo "🔍 Network and Service Discovery:"
echo "---------------------------------"

# Test network connectivity from Directus container
echo -n "Testing Directus → Redis network... "
if docker-compose exec -T directus ping -c 1 redis-session-master >/dev/null 2>&1; then
    echo "✅ NETWORK OK"
    
    # Test Redis authentication from within Directus container
    echo -n "  └─ Testing Redis auth from Directus... "
    if docker-compose exec -T directus redis-cli -h redis-session-master -p 6382 -a "$REDIS_PASSWORD" ping 2>/dev/null | grep -q "PONG"; then
        echo "✅ AUTH OK"
    else
        echo "❌ AUTH FAILED"
    fi
else
    echo "❌ NETWORK FAILED"
fi

echo ""
echo "📊 Redis Memory and Performance:"
echo "--------------------------------"

for port in 6380 6381 6382; do
    case $port in
        6380) tier="Video" ;;
        6381) tier="AI" ;;
        6382) tier="Session" ;;
    esac
    
    echo -n "$tier Redis (port $port): "
    
    if info=$(redis-cli -h localhost -p $port -a "$REDIS_PASSWORD" info memory 2>/dev/null); then
        used_memory=$(echo "$info" | grep "used_memory_human:" | cut -d: -f2 | tr -d '\r')
        max_memory=$(echo "$info" | grep "maxmemory_human:" | cut -d: -f2 | tr -d '\r')
        echo "✅ Memory: $used_memory / $max_memory"
    else
        echo "❌ INFO FAILED"
    fi
done

echo ""
echo "🏁 Test Summary:"
echo "================"

# Final connectivity summary
redis_ok=0
directus_ok=0

if redis-cli -h localhost -p 6382 -a "$REDIS_PASSWORD" ping >/dev/null 2>&1; then
    redis_ok=1
fi

if curl -f -s http://localhost:8055/server/health >/dev/null 2>&1; then
    directus_ok=1
fi

if [ $redis_ok -eq 1 ] && [ $directus_ok -eq 1 ]; then
    echo "🎉 ALL SYSTEMS OPERATIONAL"
    echo "   ✅ Redis connectivity: WORKING"
    echo "   ✅ Directus health: HEALTHY"
    echo "   ✅ Integration: READY"
    exit 0
elif [ $redis_ok -eq 1 ]; then
    echo "⚠️  PARTIAL SUCCESS"
    echo "   ✅ Redis connectivity: WORKING"
    echo "   ❌ Directus health: FAILED"
    echo "   → Check Directus configuration and logs"
    exit 1
elif [ $directus_ok -eq 1 ]; then
    echo "⚠️  PARTIAL SUCCESS"
    echo "   ❌ Redis connectivity: FAILED"
    echo "   ✅ Directus health: HEALTHY (but may not have Redis caching)"
    echo "   → Check Redis configuration and network"
    exit 1
else
    echo "❌ SYSTEM FAILURE"
    echo "   ❌ Redis connectivity: FAILED"
    echo "   ❌ Directus health: FAILED"
    echo "   → Check Docker Compose configuration and run: docker-compose up -d"
    exit 1
fi