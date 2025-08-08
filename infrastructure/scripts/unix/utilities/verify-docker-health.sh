#!/bin/bash
# Docker Services Health Check and Communication Verification
# Ensures all containers are properly accessible and can communicate

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🏥 Auriel AI Docker Health Check${NC}"
echo "===================================="

# Function to check service health
check_service() {
    local service_name=$1
    local check_command=$2
    local display_name=$3
    
    echo -n "Checking $display_name... "
    
    if eval "$check_command" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Healthy${NC}"
        return 0
    else
        echo -e "${RED}❌ Unhealthy${NC}"
        return 1
    fi
}

# Function to test container networking
test_container_networking() {
    local from_container=$1
    local to_host=$2
    local to_port=$3
    local service_name=$4
    
    echo -n "  Testing $from_container → $service_name... "
    
    if docker exec "$from_container" nc -zv "$to_host" "$to_port" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Connected${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed${NC}"
        return 1
    fi
}

# Function to check PostgreSQL
check_postgres() {
    echo -e "\n${YELLOW}📊 PostgreSQL Status:${NC}"
    
    # Check if container is running
    if ! docker compose ps postgres | grep -q "running"; then
        echo -e "${RED}Container not running${NC}"
        return 1
    fi
    
    # Check PostgreSQL health
    check_service "postgres" \
        "docker compose exec -T postgres pg_isready -U postgres -d auriel_ai_db" \
        "PostgreSQL Service"
    
    # Check database exists
    echo -n "Checking database... "
    if docker compose exec -T postgres psql -U postgres -lqt | grep -q "auriel_ai_db"; then
        echo -e "${GREEN}✅ Database exists${NC}"
    else
        echo -e "${RED}❌ Database not found${NC}"
    fi
    
    # Check tables
    echo -n "Checking tables... "
    local table_count=$(docker compose exec -T postgres psql -U postgres -d auriel_ai_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" 2>/dev/null | tr -d ' ')
    if [ "$table_count" -gt 0 ] 2>/dev/null; then
        echo -e "${GREEN}✅ $table_count tables found${NC}"
    else
        echo -e "${YELLOW}⚠️  No tables found${NC}"
    fi
}

# Function to check Directus
check_directus() {
    echo -e "\n${YELLOW}🎛️  Directus Status:${NC}"
    
    # Check if container is running
    if ! docker compose ps directus | grep -q "running"; then
        echo -e "${RED}Container not running${NC}"
        return 1
    fi
    
    # Check Directus health
    check_service "directus" \
        "curl -sf http://localhost:8055/server/health" \
        "Directus API"
    
    # Check Directus can connect to PostgreSQL
    echo -n "Database connection... "
    if docker compose logs directus 2>&1 | tail -20 | grep -q "Database connection established"; then
        echo -e "${GREEN}✅ Connected${NC}"
    else
        echo -e "${YELLOW}⚠️  Check logs for details${NC}"
    fi
}

# Function to check Supabase services
check_supabase() {
    echo -e "\n${YELLOW}⚡ Supabase Status:${NC}"
    
    # Check Kong API Gateway
    check_service "kong" \
        "curl -sf http://localhost:54321" \
        "API Gateway (Kong)"
    
    # Check Studio
    check_service "studio" \
        "curl -sf http://localhost:54323" \
        "Supabase Studio"
    
    # Check PostgREST
    check_service "rest" \
        "docker compose exec -T rest nc -zv localhost 3000" \
        "PostgREST API"
    
    # Check Auth
    check_service "auth" \
        "docker compose exec -T auth nc -zv localhost 9999" \
        "Auth Service"
}

# Function to verify inter-container communication
verify_communication() {
    echo -e "\n${YELLOW}🔗 Inter-Container Communication:${NC}"
    
    # Test from Directus
    if docker compose ps directus | grep -q "running"; then
        echo "From Directus container:"
        test_container_networking "auriel-ai-platform-directus-1" "postgres" "5432" "PostgreSQL"
    fi
    
    # Test from PostgREST
    if docker compose ps rest | grep -q "running"; then
        echo "From PostgREST container:"
        test_container_networking "auriel-ai-platform-rest-1" "postgres" "5432" "PostgreSQL"
    fi
    
    # Test from Auth
    if docker compose ps auth | grep -q "running"; then
        echo "From Auth container:"
        test_container_networking "auriel-ai-platform-auth-1" "postgres" "5432" "PostgreSQL"
    fi
}

# Function to check environment variables
check_environment() {
    echo -e "\n${YELLOW}🔐 Environment Configuration:${NC}"
    
    if [ -f .env ]; then
        echo -e "${GREEN}✅ .env file exists${NC}"
        
        # Check critical variables
        local required_vars=(
            "POSTGRES_PASSWORD"
            "DIRECTUS_KEY"
            "DIRECTUS_SECRET"
            "JWT_SECRET"
            "ADMIN_EMAIL"
            "ADMIN_PASSWORD"
        )
        
        local missing_vars=()
        for var in "${required_vars[@]}"; do
            if ! grep -q "^${var}=" .env; then
                missing_vars+=("$var")
            fi
        done
        
        if [ ${#missing_vars[@]} -eq 0 ]; then
            echo -e "${GREEN}✅ All required variables present${NC}"
        else
            echo -e "${RED}❌ Missing variables: ${missing_vars[*]}${NC}"
        fi
    else
        echo -e "${RED}❌ .env file not found${NC}"
    fi
}

# Function to show service URLs
show_urls() {
    echo -e "\n${YELLOW}🌐 Service URLs:${NC}"
    echo "Directus Admin: http://localhost:8055"
    echo "Supabase API: http://localhost:54321"
    echo "Supabase Studio: http://localhost:54323"
    echo "PostgreSQL: localhost:5432"
}

# Function to show troubleshooting tips
show_troubleshooting() {
    echo -e "\n${YELLOW}🔧 Troubleshooting Commands:${NC}"
    echo "View all logs: docker compose logs -f"
    echo "View specific service: docker compose logs -f [service-name]"
    echo "Restart all services: docker compose restart"
    echo "Rebuild services: docker compose up -d --build"
    echo "Check disk space: df -h"
    echo "Remove old containers: docker system prune -a"
}

# Main execution
main() {
    cd "$(dirname "$0")"
    
    # Check if docker compose is available
    if ! command -v docker >/dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not installed${NC}"
        exit 1
    fi
    
    # Check environment
    check_environment
    
    # Check services
    check_postgres
    check_directus
    check_supabase
    
    # Verify communication
    verify_communication
    
    # Show URLs
    show_urls
    
    # Summary
    echo -e "\n${BLUE}📊 Health Check Complete${NC}"
    echo "===================================="
    
    # Check if all services are healthy
    if docker compose ps | grep -v "NAME" | grep -q "unhealthy\|Exit"; then
        echo -e "${RED}⚠️  Some services are unhealthy${NC}"
        show_troubleshooting
        exit 1
    else
        echo -e "${GREEN}✅ All services appear healthy${NC}"
    fi
}

# Run main function
main "$@"