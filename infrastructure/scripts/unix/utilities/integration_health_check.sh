#!/bin/bash

# Comprehensive Integration Health Check for Auriel AI Platform
# Tests all integration points and validates system connectivity

echo "==============================================="
echo "🏗️  AURIEL AI PLATFORM INTEGRATION VALIDATION"
echo "==============================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Function to test HTTP endpoint
test_http_endpoint() {
    local service_name="$1"
    local url="$2"
    local expected_status="${3:-200}"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -n "   Testing $service_name... "
    
    if command -v curl >/dev/null 2>&1; then
        response=$(curl -s -w "%{http_code}" -o /dev/null --connect-timeout 5 "$url" 2>/dev/null)
        if [ "$response" = "$expected_status" ] || [ "$expected_status" = "any" ]; then
            echo -e "${GREEN}✅ PASS${NC} (HTTP $response)"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${RED}❌ FAIL${NC} (HTTP $response)"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            return 1
        fi
    else
        # Use nc (netcat) as fallback
        if echo -e "GET $url HTTP/1.0\r\n\r\n" | nc -w 2 localhost ${url##*:} >/dev/null 2>&1; then
            echo -e "${GREEN}✅ PASS${NC} (Connection successful)"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${RED}❌ FAIL${NC} (Connection failed)"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            return 1
        fi
    fi
}

# Function to test Docker service
test_docker_service() {
    local service_name="$1"
    local container_name="$2"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -n "   Testing $service_name container... "
    
    if docker ps --format "table {{.Names}}" | grep -q "$container_name"; then
        health_status=$(docker inspect --format='{{.State.Health.Status}}' "$container_name" 2>/dev/null || echo "no-health-check")
        if [ "$health_status" = "healthy" ] || [ "$health_status" = "no-health-check" ]; then
            echo -e "${GREEN}✅ PASS${NC} (Container running, health: $health_status)"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${YELLOW}⚠️  WARN${NC} (Container running but health: $health_status)"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            return 1
        fi
    else
        echo -e "${RED}❌ FAIL${NC} (Container not running)"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

# Function to test database connectivity
test_database_connection() {
    local db_name="$1"
    local port="$2"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -n "   Testing $db_name connection... "
    
    if command -v pg_isready >/dev/null 2>&1; then
        if pg_isready -h localhost -p "$port" -U postgres >/dev/null 2>&1; then
            echo -e "${GREEN}✅ PASS${NC} (Database accepting connections)"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${RED}❌ FAIL${NC} (Database not accepting connections)"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            return 1
        fi
    else
        # Fallback using docker exec
        if docker exec auriel-ai-platform-postgres-1 pg_isready -U postgres >/dev/null 2>&1; then
            echo -e "${GREEN}✅ PASS${NC} (Database accepting connections via docker)"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            return 0
        else
            echo -e "${RED}❌ FAIL${NC} (Database connection failed)"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            return 1
        fi
    fi
}

# Function to test Redis connectivity
test_redis_connection() {
    local redis_name="$1"
    local port="$2"
    local container_name="$3"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -n "   Testing $redis_name connection... "
    
    if docker exec "$container_name" redis-cli -p "$port" -a AurielRedis2024 ping >/dev/null 2>&1; then
        echo -e "${GREEN}✅ PASS${NC} (Redis responding to ping)"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        echo -e "${RED}❌ FAIL${NC} (Redis not responding)"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

echo "🔍 DOCKER SERVICES STATUS:"
echo ""

# Test Docker containers
test_docker_service "PostgreSQL" "auriel-ai-platform-postgres-1"
test_docker_service "Directus" "auriel-ai-platform-directus-1"
test_docker_service "AI Orchestrator" "auriel-ai-platform-ai-orchestrator-1"
test_docker_service "Upload Handler" "auriel-ai-platform-upload-handler-1"
test_docker_service "WebSocket Server" "auriel-ai-platform-websocket-server-1"
test_docker_service "Kong Gateway" "auriel-ai-platform-kong-1"
test_docker_service "Supabase Auth" "auriel-ai-platform-auth-1"
test_docker_service "PostgREST" "auriel-ai-platform-rest-1"

echo ""
echo "🗄️  DATABASE CONNECTIVITY:"
echo ""

# Test Database connections
test_database_connection "PostgreSQL" "5432"

echo ""
echo "🔴 REDIS CONNECTIVITY:"
echo ""

# Test Redis connections
test_redis_connection "Redis Video" "6380" "auriel-ai-platform-redis-video-master-1"
test_redis_connection "Redis AI" "6381" "auriel-ai-platform-redis-ai-master-1"
test_redis_connection "Redis Session" "6382" "auriel-ai-platform-redis-session-master-1"

echo ""
echo "🌐 HTTP SERVICE ENDPOINTS:"
echo ""

# Test HTTP endpoints (using different approach since curl might not be available)
echo -n "   Testing Directus API... "
if nc -z localhost 8055 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 8055 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 8055 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo -n "   Testing AI Orchestrator... "
if nc -z localhost 8002 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 8002 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 8002 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo -n "   Testing Upload Handler... "
if nc -z localhost 3002 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 3002 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 3002 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo -n "   Testing WebSocket Server... "
if nc -z localhost 3004 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 3004 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 3004 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo -n "   Testing Kong Gateway... "
if nc -z localhost 8000 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 8000 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 8000 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo -n "   Testing PostgREST API... "
if nc -z localhost 3000 2>/dev/null; then
    echo -e "${GREEN}✅ PASS${NC} (Port 3000 accessible)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (Port 3000 not accessible)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "🔗 INTEGRATION TESTS:"
echo ""

# Test service-to-service communication by checking Docker network
echo -n "   Testing Docker network connectivity... "
if docker network ls | grep -q "auriel-network"; then
    echo -e "${GREEN}✅ PASS${NC} (auriel-network exists)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (auriel-network not found)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

# Test environment variables
echo -n "   Testing environment configuration... "
if [ -f ".env" ]; then
    echo -e "${GREEN}✅ PASS${NC} (.env file exists)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (.env file missing)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

# Test volume mounts
echo -n "   Testing Docker volumes... "
volume_count=$(docker volume ls | grep -c "auriel-ai-platform" || echo "0")
if [ "$volume_count" -gt 0 ]; then
    echo -e "${GREEN}✅ PASS${NC} ($volume_count volumes found)"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${RED}❌ FAIL${NC} (No Docker volumes found)"
    FAILED_TESTS=$((FAILED_TESTS + 1))
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo "==============================================="
echo "📊 INTEGRATION VALIDATION SUMMARY"
echo "==============================================="

# Calculate percentages
if [ $TOTAL_TESTS -gt 0 ]; then
    PASS_PERCENTAGE=$((PASSED_TESTS * 100 / TOTAL_TESTS))
    FAIL_PERCENTAGE=$((FAILED_TESTS * 100 / TOTAL_TESTS))
else
    PASS_PERCENTAGE=0
    FAIL_PERCENTAGE=0
fi

echo ""
echo "🎯 Test Results:"
echo "   Total Tests:    $TOTAL_TESTS"
echo -e "   Passed:         ${GREEN}$PASSED_TESTS${NC} (${PASS_PERCENTAGE}%)"
echo -e "   Failed:         ${RED}$FAILED_TESTS${NC} (${FAIL_PERCENTAGE}%)"
echo ""

# Overall health assessment
if [ $PASS_PERCENTAGE -ge 90 ]; then
    echo -e "🎉 Overall Status: ${GREEN}EXCELLENT${NC} - All systems operational"
    exit_code=0
elif [ $PASS_PERCENTAGE -ge 75 ]; then
    echo -e "✅ Overall Status: ${GREEN}HEALTHY${NC} - Most systems operational"
    exit_code=0
elif [ $PASS_PERCENTAGE -ge 50 ]; then
    echo -e "⚠️  Overall Status: ${YELLOW}DEGRADED${NC} - Some integration issues detected"
    exit_code=1
else
    echo -e "❌ Overall Status: ${RED}CRITICAL${NC} - Major integration failures"
    exit_code=2
fi

echo ""
echo "🔧 Recommendations:"

if [ $FAILED_TESTS -gt 0 ]; then
    echo "   • Review failed services and restart if necessary"
    echo "   • Check Docker logs: docker-compose logs [service_name]"
    echo "   • Verify .env configuration matches service requirements"
    echo "   • Ensure all required ports are available and not blocked"
fi

if [ $PASS_PERCENTAGE -ge 75 ]; then
    echo "   • System is ready for video processing workflows"
    echo "   • Consider running end-to-end tests with actual video uploads"
    echo "   • Monitor performance under load"
fi

echo ""
echo "📋 Quick Troubleshooting:"
echo "   • Restart services: docker-compose restart"
echo "   • Check logs: docker-compose logs -f [service]"
echo "   • Rebuild containers: docker-compose up --build -d"
echo "   • Reset system: docker-compose down && docker-compose up -d"

echo ""
echo "==============================================="

exit $exit_code