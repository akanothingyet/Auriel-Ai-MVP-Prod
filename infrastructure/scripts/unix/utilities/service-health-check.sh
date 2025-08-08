#!/bin/bash

# Auriel AI Service Health Check Script
# Comprehensive service orchestration validation

set -e

echo "🔍 Auriel AI Service Health Check - $(date)"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Service health check function
check_service_health() {
    local service_name=$1
    local health_url=$2
    local expected_code=${3:-200}
    
    echo -n "Checking $service_name... "
    
    if curl -s -o /dev/null -w "%{http_code}" "$health_url" | grep -q "$expected_code"; then
        echo -e "${GREEN}✅ HEALTHY${NC}"
        return 0
    else
        echo -e "${RED}❌ UNHEALTHY${NC}"
        return 1
    fi
}

# Database connectivity check
check_database() {
    echo -n "Checking PostgreSQL connectivity... "
    if docker-compose exec -T postgres pg_isready -U postgres -d auriel_ai_db >/dev/null 2>&1; then
        echo -e "${GREEN}✅ CONNECTED${NC}"
        return 0
    else
        echo -e "${RED}❌ CONNECTION FAILED${NC}"
        return 1
    fi
}

# Redis connectivity check
check_redis() {
    local redis_service=$1
    local redis_port=$2
    echo -n "Checking Redis $redis_service:$redis_port... "
    
    if docker-compose exec -T "$redis_service" redis-cli -p "$redis_port" -a "AurielRedis2024" ping 2>/dev/null | grep -q "PONG"; then
        echo -e "${GREEN}✅ CONNECTED${NC}"
        return 0
    else
        echo -e "${RED}❌ CONNECTION FAILED${NC}"
        return 1
    fi
}

# Container status check
check_container_status() {
    echo "🐳 Container Status Check:"
    echo "========================="
    
    local containers=(
        "postgres"
        "redis-session-master"
        "redis-ai-master"
        "redis-video-master"
        "kong"
        "directus"
        "auth"
        "rest"
        "storage"
        "ai-orchestrator"
        "upload-handler"
    )
    
    for container in "${containers[@]}"; do
        local status=$(docker-compose ps -q "$container" 2>/dev/null)
        if [ -n "$status" ]; then
            local health=$(docker inspect --format='{{.State.Health.Status}}' "auriel-ai-platform-${container}-1" 2>/dev/null || echo "no-healthcheck")
            local state=$(docker inspect --format='{{.State.Status}}' "auriel-ai-platform-${container}-1" 2>/dev/null || echo "unknown")
            
            echo -n "  $container: "
            if [ "$state" = "running" ]; then
                if [ "$health" = "healthy" ]; then
                    echo -e "${GREEN}✅ RUNNING (healthy)${NC}"
                elif [ "$health" = "unhealthy" ]; then
                    echo -e "${YELLOW}⚠️  RUNNING (unhealthy)${NC}"
                else
                    echo -e "${BLUE}▶️  RUNNING (no health check)${NC}"
                fi
            else
                echo -e "${RED}❌ $state${NC}"
            fi
        else
            echo -e "  $container: ${RED}❌ NOT FOUND${NC}"
        fi
    done
}

# Service endpoint checks
check_service_endpoints() {
    echo ""
    echo "🌐 Service Endpoint Health Checks:"
    echo "=================================="
    
    # Wait for services to be ready
    sleep 5
    
    # Core services
    check_service_health "Kong API Gateway" "http://localhost:8000/status" "200"
    check_service_health "Directus Control Plane" "http://localhost:8055/server/health" "200"
    check_service_health "Auth Service" "http://localhost:9999/health" "200"
    check_service_health "PostgREST API" "http://localhost:3000/" "200"
    check_service_health "AI Orchestrator" "http://localhost:8002/health" "200"
    check_service_health "Upload Handler" "http://localhost:3002/health" "200"
    check_service_health "WebSocket Server" "http://localhost:3004/health" "200"
    
    # Check Nginx proxy
    check_service_health "Nginx Load Balancer" "http://localhost:80/health" "200"
}

# Database and Redis checks
check_infrastructure() {
    echo ""
    echo "🏗️  Infrastructure Health Checks:"
    echo "================================="
    
    check_database
    check_redis "redis-session-master" "6382"
    check_redis "redis-ai-master" "6381"
    check_redis "redis-video-master" "6380"
}

# Service communication test
test_service_communication() {
    echo ""
    echo "🔗 Service Communication Tests:"
    echo "==============================="
    
    # Test Kong -> AI Orchestrator communication
    echo -n "Kong -> AI Orchestrator routing... "
    if curl -s "http://localhost:8000/health" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ WORKING${NC}"
    else
        echo -e "${RED}❌ FAILED${NC}"
    fi
    
    # Test Nginx -> Kong routing
    echo -n "Nginx -> Kong API routing... "
    if curl -s "http://localhost:80/api/health" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ WORKING${NC}"
    else
        echo -e "${RED}❌ FAILED${NC}"
    fi
    
    # Test Directus -> Redis connection
    echo -n "Directus -> Redis Session caching... "
    if docker-compose logs directus | tail -20 | grep -q "ECONNREFUSED.*6379"; then
        echo -e "${RED}❌ FAILED (wrong Redis port)${NC}"
    else
        echo -e "${GREEN}✅ WORKING${NC}"
    fi
}

# Load test simulation
simulate_load_test() {
    echo ""
    echo "⚡ Load Test Simulation:"
    echo "======================="
    
    echo "Testing concurrent health check requests..."
    
    for i in {1..5}; do
        curl -s "http://localhost:80/health" >/dev/null 2>&1 &
    done
    wait
    
    echo -e "${GREEN}✅ Load test completed${NC}"
}

# Main execution
main() {
    echo "Starting comprehensive service health validation..."
    echo ""
    
    # Run all checks
    check_container_status
    check_infrastructure
    check_service_endpoints
    test_service_communication
    simulate_load_test
    
    echo ""
    echo "🎯 Health Check Summary:"
    echo "======================="
    
    # Count running services
    local running_services=$(docker-compose ps --format json | jq -r '.State' | grep -c "running" 2>/dev/null || echo "0")
    local total_services=$(docker-compose config --services | wc -l | tr -d ' ')
    
    echo "Services Running: $running_services/$total_services"
    
    if [ "$running_services" -eq "$total_services" ]; then
        echo -e "${GREEN}🚀 ALL SYSTEMS OPERATIONAL${NC}"
        exit 0
    else
        echo -e "${YELLOW}⚠️  SOME SERVICES NEED ATTENTION${NC}"
        
        echo ""
        echo "🔧 Quick Fix Commands:"
        echo "====================="
        echo "docker-compose restart directus storage"
        echo "docker-compose logs --tail=20 [service-name]"
        echo "docker-compose down && docker-compose up -d"
        
        exit 1
    fi
}

# Execute main function
main "$@"