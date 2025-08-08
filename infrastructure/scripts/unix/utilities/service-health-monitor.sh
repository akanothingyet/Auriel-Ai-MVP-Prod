#!/bin/bash

# Auriel AI Service Health Monitoring Script
# Monitors critical service health and implements auto-recovery

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Auriel AI Service Health Monitor${NC}"
echo "================================================================"

# Critical services to monitor
CRITICAL_SERVICES=(
    "auriel-ai-platform-postgres-1"
    "auriel-ai-platform-redis-video-master-1"
    "auriel-ai-platform-redis-ai-master-1"
    "auriel-ai-platform-redis-session-master-1"
    "auriel-ai-platform-directus-1"
    "auriel-ai-platform-auth-1"
    "auriel-ai-platform-storage-1"
    "auriel-ai-platform-rest-1"
    "auriel-ai-platform-upload-handler-1"
    "auriel-ai-platform-video-queue-manager-1"
    "auriel-ai-platform-ai-orchestrator-1"
    "auriel-ai-platform-websocket-server-1"
)

# Function to check service health
check_service_health() {
    local service=$1
    local status=$(docker ps --format "table {{.Names}}\t{{.Status}}" | grep "$service" | awk '{print $2}')
    
    if [[ $status == *"healthy"* ]]; then
        echo -e "${GREEN}✅ $service: HEALTHY${NC}"
        return 0
    elif [[ $status == *"unhealthy"* ]]; then
        echo -e "${RED}❌ $service: UNHEALTHY${NC}"
        return 1
    elif [[ $status == *"starting"* ]]; then
        echo -e "${YELLOW}🔄 $service: STARTING${NC}"
        return 2
    elif [[ $status == *"Restarting"* ]]; then
        echo -e "${RED}🔄 $service: RESTARTING${NC}"
        return 3
    else
        echo -e "${RED}❌ $service: DOWN${NC}"
        return 4
    fi
}

# Function to restart unhealthy service
restart_service() {
    local service=$1
    echo -e "${YELLOW}🔄 Restarting $service...${NC}"
    docker restart "$service"
    sleep 10
}

# Function to check database connectivity
check_database_connectivity() {
    echo -e "${BLUE}🔍 Checking database connectivity...${NC}"
    
    if docker exec auriel-ai-platform-postgres-1 pg_isready -U postgres -d auriel_ai_db > /dev/null 2>&1; then
        echo -e "${GREEN}✅ PostgreSQL: Connected${NC}"
        return 0
    else
        echo -e "${RED}❌ PostgreSQL: Connection failed${NC}"
        return 1
    fi
}

# Function to check Redis connectivity
check_redis_connectivity() {
    echo -e "${BLUE}🔍 Checking Redis connectivity...${NC}"
    
    # Check video Redis
    if docker exec auriel-ai-platform-redis-video-master-1 redis-cli -p 6380 -a AurielRedis2024 ping > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Redis Video: Connected${NC}"
    else
        echo -e "${RED}❌ Redis Video: Connection failed${NC}"
    fi
    
    # Check AI Redis
    if docker exec auriel-ai-platform-redis-ai-master-1 redis-cli -p 6381 -a AurielRedis2024 ping > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Redis AI: Connected${NC}"
    else
        echo -e "${RED}❌ Redis AI: Connection failed${NC}"
    fi
    
    # Check session Redis
    if docker exec auriel-ai-platform-redis-session-master-1 redis-cli -p 6382 -a AurielRedis2024 ping > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Redis Session: Connected${NC}"
    else
        echo -e "${RED}❌ Redis Session: Connection failed${NC}"
    fi
}

# Function to generate service status report
generate_status_report() {
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    local report_file="/tmp/auriel_service_health_$(date +%s).json"
    
    echo "{" > "$report_file"
    echo "  \"timestamp\": \"$timestamp\"," >> "$report_file"
    echo "  \"services\": {" >> "$report_file"
    
    local first=true
    for service in "${CRITICAL_SERVICES[@]}"; do
        if [ "$first" = false ]; then
            echo "," >> "$report_file"
        fi
        first=false
        
        local status=$(docker ps --format "{{.Status}}" --filter "name=$service")
        echo -n "    \"$service\": \"$status\"" >> "$report_file"
    done
    
    echo "" >> "$report_file"
    echo "  }" >> "$report_file"
    echo "}" >> "$report_file"
    
    echo -e "${BLUE}📊 Status report saved: $report_file${NC}"
}

# Main monitoring loop
main() {
    echo -e "${BLUE}📊 SERVICE HEALTH CHECK${NC}"
    echo "================================================================"
    
    local unhealthy_services=()
    local restarting_services=()
    
    # Check all critical services
    for service in "${CRITICAL_SERVICES[@]}"; do
        check_service_health "$service"
        local result=$?
        
        case $result in
            1) unhealthy_services+=("$service") ;;
            3) restarting_services+=("$service") ;;
            4) unhealthy_services+=("$service") ;;
        esac
    done
    
    echo ""
    echo -e "${BLUE}🔍 CONNECTIVITY CHECKS${NC}"
    echo "================================================================"
    
    check_database_connectivity
    check_redis_connectivity
    
    echo ""
    echo -e "${BLUE}📊 SUMMARY${NC}"
    echo "================================================================"
    
    local healthy_count=$((${#CRITICAL_SERVICES[@]} - ${#unhealthy_services[@]} - ${#restarting_services[@]}))
    
    echo -e "${GREEN}✅ Healthy Services: $healthy_count/${#CRITICAL_SERVICES[@]}${NC}"
    
    if [ ${#unhealthy_services[@]} -gt 0 ]; then
        echo -e "${RED}❌ Unhealthy Services: ${#unhealthy_services[@]}${NC}"
        for service in "${unhealthy_services[@]}"; do
            echo -e "   - $service"
        done
    fi
    
    if [ ${#restarting_services[@]} -gt 0 ]; then
        echo -e "${YELLOW}🔄 Restarting Services: ${#restarting_services[@]}${NC}"
        for service in "${restarting_services[@]}"; do
            echo -e "   - $service"
        done
    fi
    
    # Auto-recovery for unhealthy services
    if [ ${#unhealthy_services[@]} -gt 0 ]; then
        echo ""
        echo -e "${YELLOW}🔧 AUTO-RECOVERY INITIATED${NC}"
        echo "================================================================"
        
        for service in "${unhealthy_services[@]}"; do
            restart_service "$service"
        done
    fi
    
    # Generate status report
    generate_status_report
    
    # Exit with error code if any services are unhealthy
    if [ ${#unhealthy_services[@]} -gt 0 ]; then
        exit 1
    fi
}

# Run monitoring
main "$@"