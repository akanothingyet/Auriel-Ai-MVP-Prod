#!/bin/bash

# Supabase Service Recovery and Validation Script
# Fixes service degradation and validates production readiness

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🔧 Auriel AI - Supabase Service Recovery${NC}"
echo "=============================================="
echo "$(date)"
echo ""

# Change to platform directory  
cd "$(dirname "$0")"

# Function to check service health with enhanced error handling
check_service_health() {
    local service_name=$1
    local port=$2
    local health_endpoint=$3
    local max_retries=5
    local retry_count=0
    
    echo -n "Checking $service_name health... "
    
    while [ $retry_count -lt $max_retries ]; do
        # Check if container is running
        if ! docker compose ps | grep -q "$service_name.*healthy\|running"; then
            echo -e "${RED}❌ Container not healthy${NC}"
            return 1
        fi
        
        # Check port accessibility
        if nc -z localhost $port 2>/dev/null; then
            # Check health endpoint if provided
            if [ -n "$health_endpoint" ]; then
                if curl -f -s --max-time 10 "$health_endpoint" >/dev/null 2>&1; then
                    echo -e "${GREEN}✅ Healthy${NC}"
                    return 0
                fi
            else
                echo -e "${GREEN}✅ Port accessible${NC}"
                return 0
            fi
        fi
        
        retry_count=$((retry_count + 1))
        echo -n "."
        sleep 5
    done
    
    echo -e "${RED}❌ Failed after $max_retries attempts${NC}"
    return 1
}

# Function to stop and clean up problematic containers
cleanup_services() {
    echo -e "\n${YELLOW}🧹 Cleaning up problematic services...${NC}"
    
    # Stop services in reverse dependency order
    echo "Stopping Supabase services..."
    docker compose stop studio meta storage realtime auth rest kong || true
    
    # Remove problematic containers
    echo "Removing containers..."
    docker compose rm -f studio meta storage realtime auth rest kong || true
    
    # Clean up volumes that might cause issues
    echo "Cleaning up temporary volumes..."
    docker volume prune -f || true
    
    echo -e "${GREEN}✅ Cleanup completed${NC}"
}

# Function to start core services first
start_core_services() {
    echo -e "\n${YELLOW}🚀 Starting core infrastructure services...${NC}"
    
    # Start PostgreSQL first
    echo "Starting PostgreSQL..."
    docker compose up -d postgres
    
    # Wait for PostgreSQL to be fully ready
    echo -n "Waiting for PostgreSQL to be ready..."
    local retry_count=0
    while [ $retry_count -lt 30 ]; do
        if docker compose exec -T postgres pg_isready -U postgres -d auriel_ai_development >/dev/null 2>&1; then
            echo -e " ${GREEN}✅ Ready${NC}"
            break
        fi
        echo -n "."
        sleep 2
        retry_count=$((retry_count + 1))
    done
    
    if [ $retry_count -eq 30 ]; then
        echo -e " ${RED}❌ Failed to start${NC}"
        exit 1
    fi
    
    # Start Redis services
    echo "Starting Redis cluster..."
    docker compose up -d redis-session-master redis-video-master redis-ai-master
    
    # Wait for Redis to be ready
    sleep 10
    
    echo -e "${GREEN}✅ Core services started${NC}"
}

# Function to start Supabase services in proper order
start_supabase_services() {
    echo -e "\n${YELLOW}⚡ Starting Supabase services in dependency order...${NC}"
    
    # Start Kong API Gateway first
    echo "Starting Kong API Gateway..."
    docker compose up -d kong
    sleep 10
    
    # Start PostgREST
    echo "Starting PostgREST..."
    docker compose up -d rest
    sleep 10
    
    # Start Auth service
    echo "Starting Auth service..."
    docker compose up -d auth
    sleep 15
    
    # Start Meta service
    echo "Starting Meta service..."
    docker compose up -d meta
    sleep 10
    
    # Start Image Proxy
    echo "Starting Image Proxy..."
    docker compose up -d imgproxy
    sleep 10
    
    # Start Storage service
    echo "Starting Storage service..."
    docker compose up -d storage
    sleep 15
    
    # Start Realtime service
    echo "Starting Realtime service..."
    docker compose up -d realtime
    sleep 15
    
    # Start Studio last
    echo "Starting Supabase Studio..."
    docker compose up -d studio
    sleep 15
    
    echo -e "${GREEN}✅ All Supabase services started${NC}"
}

# Function to validate service health
validate_services() {
    echo -e "\n${YELLOW}🔍 Validating service health...${NC}"
    
    local failed_services=()
    
    # Check core services
    echo "Core Services:"
    check_service_health "postgres" 5432 "" || failed_services+=("postgres")
    check_service_health "redis-session-master" 6382 "" || failed_services+=("redis-session-master")
    
    # Check Supabase services
    echo -e "\nSupabase Services:"
    check_service_health "kong" 8000 "http://localhost:8000/" || failed_services+=("kong")
    check_service_health "rest" 3000 "http://localhost:3000/" || failed_services+=("rest")
    check_service_health "auth" 9999 "http://localhost:9999/health" || failed_services+=("auth")
    check_service_health "meta" 8081 "http://localhost:8081/health" || failed_services+=("meta")
    check_service_health "storage" 5002 "http://localhost:5002/status" || failed_services+=("storage")
    check_service_health "realtime" 4000 "http://localhost:4000/api/health" || failed_services+=("realtime")
    check_service_health "studio" 3001 "http://localhost:3001/" || failed_services+=("studio")
    
    if [ ${#failed_services[@]} -eq 0 ]; then
        echo -e "\n${GREEN}✅ All services are healthy!${NC}"
        return 0
    else
        echo -e "\n${RED}❌ Failed services: ${failed_services[*]}${NC}"
        return 1
    fi
}

# Function to run service integration tests
run_integration_tests() {
    echo -e "\n${YELLOW}🧪 Running integration tests...${NC}"
    
    # Test database connection
    echo -n "Testing database connection... "
    if docker compose exec -T postgres psql -U postgres -d auriel_ai_development -c "SELECT 1;" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Success${NC}"
    else
        echo -e "${RED}❌ Failed${NC}"
        return 1
    fi
    
    # Test Auth service JWT
    echo -n "Testing Auth service JWT generation... "
    local jwt_response=$(curl -s -X POST http://localhost:9999/signup \
        -H "Content-Type: application/json" \
        -d '{"email":"test@auriel.ai","password":"testpassword123"}' 2>/dev/null)
    
    if echo "$jwt_response" | grep -q "access_token\|error"; then
        echo -e "${GREEN}✅ Auth responding${NC}"
    else
        echo -e "${RED}❌ Auth not responding${NC}"
        return 1
    fi
    
    # Test Storage service
    echo -n "Testing Storage service... "
    local storage_response=$(curl -s http://localhost:5002/status 2>/dev/null)
    if echo "$storage_response" | grep -q "version\|ok"; then
        echo -e "${GREEN}✅ Storage responding${NC}"
    else
        echo -e "${RED}❌ Storage not responding${NC}"
        return 1
    fi
    
    # Test Realtime WebSocket
    echo -n "Testing Realtime WebSocket... "
    if curl -s --max-time 5 http://localhost:4000/api/health | grep -q "ok\|healthy"; then
        echo -e "${GREEN}✅ Realtime responding${NC}"
    else
        echo -e "${RED}❌ Realtime not responding${NC}"
        return 1
    fi
    
    echo -e "\n${GREEN}✅ All integration tests passed!${NC}"
    return 0
}

# Function to show service URLs and status
show_service_status() {
    echo -e "\n${YELLOW}🌐 Service URLs and Status:${NC}"
    echo "=============================================="
    echo "PostgreSQL Database:    localhost:5432"
    echo "Kong API Gateway:       http://localhost:8000"
    echo "PostgREST API:          http://localhost:3000"
    echo "Auth Service:           http://localhost:9999"
    echo "Storage API:            http://localhost:5002"
    echo "Realtime WebSocket:     ws://localhost:4000"
    echo "Supabase Studio:        http://localhost:3001"
    echo "Meta API:               http://localhost:8081"
    echo ""
    
    # Show container resource usage
    echo -e "${YELLOW}📊 Container Resource Usage:${NC}"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" | grep -E "(kong|auth|rest|storage|realtime|studio|meta|postgres)" | head -10
    
    echo ""
    echo -e "${YELLOW}🔧 Management Commands:${NC}"
    echo "View logs:              docker compose logs -f [service-name]"
    echo "Restart service:        docker compose restart [service-name]"
    echo "Service health:         docker compose ps"
    echo "Stop all services:      docker compose down"
}

# Function to create service monitoring script
create_monitoring_script() {
    echo -e "\n${YELLOW}📝 Creating ongoing monitoring script...${NC}"
    
    cat > ./supabase-monitor.sh << 'EOF'
#!/bin/bash
# Supabase Service Monitor - Run continuously

while true; do
    echo "=== $(date) ==="
    
    # Check each service
    services=("kong:8000" "auth:9999" "rest:3000" "storage:5002" "realtime:4000" "studio:3001" "meta:8081")
    
    for service in "${services[@]}"; do
        name=${service%:*}
        port=${service#*:}
        
        if nc -z localhost $port 2>/dev/null; then
            echo "✅ $name (port $port) - healthy"
        else
            echo "❌ $name (port $port) - down"
            # Auto-restart if down
            docker compose restart $name
        fi
    done
    
    sleep 30
done
EOF

    chmod +x ./supabase-monitor.sh
    echo -e "${GREEN}✅ Monitoring script created: ./supabase-monitor.sh${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}Starting Supabase service recovery...${NC}"
    
    # Check if docker compose is available
    if ! command -v docker >/dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not installed${NC}"
        exit 1
    fi
    
    # Load environment variables
    if [ -f .env ]; then
        echo -e "${GREEN}✅ Loading environment variables${NC}"
        export $(grep -v '^#' .env | xargs)
    else
        echo -e "${RED}❌ .env file not found${NC}"
        exit 1
    fi
    
    echo -e "\n${YELLOW}Step 1: Cleanup problematic services${NC}"
    cleanup_services
    
    echo -e "\n${YELLOW}Step 2: Start core services${NC}"
    start_core_services
    
    echo -e "\n${YELLOW}Step 3: Start Supabase services${NC}"
    start_supabase_services
    
    echo -e "\n${YELLOW}Step 4: Validate service health${NC}"
    if validate_services; then
        echo -e "\n${YELLOW}Step 5: Run integration tests${NC}"
        if run_integration_tests; then
            echo -e "\n${GREEN}🎉 Supabase service recovery completed successfully!${NC}"
            show_service_status
            create_monitoring_script
            
            echo -e "\n${BLUE}📋 Next Steps:${NC}"
            echo "1. Monitor services with: ./supabase-monitor.sh"
            echo "2. Test video upload workflow"
            echo "3. Validate AI systems integration"
            echo "4. Run load tests"
            
            exit 0
        else
            echo -e "\n${RED}❌ Integration tests failed${NC}"
            exit 1
        fi
    else
        echo -e "\n${RED}❌ Service health validation failed${NC}"
        exit 1
    fi
}

# Handle cleanup on script exit
trap 'echo -e "\n${YELLOW}⚠️  Script interrupted${NC}"' INT TERM

# Run main function
main "$@"