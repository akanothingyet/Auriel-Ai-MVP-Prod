#!/bin/bash
# Auriel AI Infrastructure Health Check Script
# Validates all services are running and healthy

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DOCKER_COMPOSE_FILE="$PROJECT_ROOT/auriel-ai-platform/docker-compose.yml"
ENV_FILE="$PROJECT_ROOT/.env"

# Load environment variables
if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

echo -e "${BLUE}🔍 Auriel AI Infrastructure Health Check${NC}"
echo "========================================"

# Function to check if service is running
check_service() {
    local service_name=$1
    local port=$2
    local host=${3:-localhost}
    
    echo -n "Checking $service_name ($host:$port)... "
    
    if curl -s --max-time 10 "http://$host:$port" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ HEALTHY${NC}"
        return 0
    else
        echo -e "${RED}❌ UNHEALTHY${NC}"
        return 1
    fi
}

# Function to check if Docker service is running
check_docker_service() {
    local service_name=$1
    
    echo -n "Docker service $service_name... "
    
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps "$service_name" | grep -q "Up"; then
        echo -e "${GREEN}✅ RUNNING${NC}"
        return 0
    else
        echo -e "${RED}❌ NOT RUNNING${NC}"
        return 1
    fi
}

# Function to check database connection
check_database() {
    echo -n "PostgreSQL database connection... "
    
    if docker compose -f "$DOCKER_COMPOSE_FILE" exec -T postgres pg_isready -U postgres -d auriel_ai_db > /dev/null 2>&1; then
        echo -e "${GREEN}✅ CONNECTED${NC}"
        return 0
    else
        echo -e "${RED}❌ CONNECTION FAILED${NC}"
        return 1
    fi
}

# Function to check Redis cluster
check_redis_cluster() {
    local node=$1
    local port=$2
    
    echo -n "Redis node $node ($port)... "
    
    if docker compose -f "$DOCKER_COMPOSE_FILE" exec -T "redis-node-$node" redis-cli -p "$port" -a "${REDIS_PASSWORD:-AurielRedis2024}" ping > /dev/null 2>&1; then
        echo -e "${GREEN}✅ CONNECTED${NC}"
        return 0
    else
        echo -e "${RED}❌ CONNECTION FAILED${NC}"
        return 1
    fi
}

# Main health check
main() {
    local failed_checks=0
    
    echo -e "\n${YELLOW}📦 Docker Services Status${NC}"
    echo "-------------------------"
    
    # Check Docker services
    services=("postgres" "redis-node-1" "redis-node-2" "redis-node-3" "directus" "kong" "auth" "storage" "realtime" "rest" "meta")
    
    for service in "${services[@]}"; do
        if ! check_docker_service "$service"; then
            ((failed_checks++))
        fi
    done
    
    echo -e "\n${YELLOW}🔗 Service Connectivity${NC}"
    echo "----------------------"
    
    # Check service endpoints
    if ! check_service "PostgreSQL" "5432"; then
        ((failed_checks++))
    fi
    
    if ! check_service "Directus" "8055"; then
        ((failed_checks++))
    fi
    
    if ! check_service "Supabase API Gateway" "54321"; then
        ((failed_checks++))
    fi
    
    if ! check_service "Supabase Studio" "54323"; then
        ((failed_checks++))
    fi
    
    echo -e "\n${YELLOW}💾 Database Health${NC}"
    echo "----------------"
    
    if ! check_database; then
        ((failed_checks++))
    fi
    
    echo -e "\n${YELLOW}⚡ Redis Cluster Health${NC}"
    echo "---------------------"
    
    if ! check_redis_cluster "1" "7001"; then
        ((failed_checks++))
    fi
    
    if ! check_redis_cluster "2" "7002"; then
        ((failed_checks++))
    fi
    
    if ! check_redis_cluster "3" "7003"; then
        ((failed_checks++))
    fi
    
    echo -e "\n${YELLOW}🎥 Video Processing Services${NC}"
    echo "---------------------------"
    
    # Check AI video processor if it exists
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps ai-video-processor > /dev/null 2>&1; then
        if ! check_service "AI Video Processor" "8001"; then
            ((failed_checks++))
        fi
    else
        echo "AI Video Processor... ${YELLOW}⚠️  NOT CONFIGURED${NC}"
    fi
    
    # Check upload handler if it exists
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps upload-handler > /dev/null 2>&1; then
        if ! check_service "Upload Handler" "3002"; then
            ((failed_checks++))
        fi
    else
        echo "Upload Handler... ${YELLOW}⚠️  NOT CONFIGURED${NC}"
    fi
    
    echo -e "\n${YELLOW}📊 Optional Services${NC}"
    echo "------------------"
    
    # Check MinIO if configured
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps minio > /dev/null 2>&1; then
        if ! check_service "MinIO" "9000"; then
            echo "MinIO... ${YELLOW}⚠️  OPTIONAL SERVICE UNHEALTHY${NC}"
        fi
    else
        echo "MinIO... ${YELLOW}⚠️  NOT CONFIGURED${NC}"
    fi
    
    # Summary
    echo -e "\n========================================"
    if [ $failed_checks -eq 0 ]; then
        echo -e "${GREEN}✅ ALL SYSTEMS HEALTHY${NC}"
        echo -e "${GREEN}🚀 Auriel AI infrastructure is ready for use!${NC}"
        
        echo -e "\n${BLUE}📍 Service URLs:${NC}"
        echo "• Directus Admin: http://localhost:8055"
        echo "• Supabase API: http://localhost:54321"
        echo "• Supabase Studio: http://localhost:54323"
        echo "• PostgreSQL: localhost:5432"
        echo "• Redis Cluster: localhost:7001-7003"
        
        exit 0
    else
        echo -e "${RED}❌ $failed_checks CHECK(S) FAILED${NC}"
        echo -e "${YELLOW}🔧 Some services may need attention${NC}"
        
        echo -e "\n${BLUE}💡 Troubleshooting Tips:${NC}"
        echo "• Run: docker compose -f $DOCKER_COMPOSE_FILE logs [service-name]"
        echo "• Check: docker compose -f $DOCKER_COMPOSE_FILE ps"
        echo "• Restart: docker compose -f $DOCKER_COMPOSE_FILE restart [service-name]"
        echo "• Full restart: docker compose -f $DOCKER_COMPOSE_FILE down && docker compose -f $DOCKER_COMPOSE_FILE up -d"
        
        exit 1
    fi
}

# Run health check
main "$@"