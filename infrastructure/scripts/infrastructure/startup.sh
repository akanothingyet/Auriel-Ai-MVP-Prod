#!/bin/bash
# Auriel AI Infrastructure Startup Script
# Deploys and initializes the complete local infrastructure stack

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
HEALTH_CHECK_SCRIPT="$SCRIPT_DIR/health-check.sh"

echo -e "${BLUE}🚀 Auriel AI Infrastructure Startup${NC}"
echo "===================================="

# Function to print step
print_step() {
    echo -e "\n${YELLOW}📋 $1${NC}"
    echo "$(printf '%.0s-' {1..50})"
}

# Function to wait for service
wait_for_service() {
    local service_name=$1
    local max_attempts=${2:-30}
    local attempt=1
    
    echo -n "Waiting for $service_name to be ready"
    
    while [ $attempt -le $max_attempts ]; do
        if docker compose -f "$DOCKER_COMPOSE_FILE" exec -T "$service_name" echo "ready" > /dev/null 2>&1; then
            echo -e " ${GREEN}✅${NC}"
            return 0
        fi
        echo -n "."
        sleep 2
        ((attempt++))
    done
    
    echo -e " ${RED}❌ TIMEOUT${NC}"
    return 1
}

# Function to wait for database
wait_for_database() {
    local max_attempts=60
    local attempt=1
    
    echo -n "Waiting for PostgreSQL to be ready"
    
    while [ $attempt -le $max_attempts ]; do
        if docker compose -f "$DOCKER_COMPOSE_FILE" exec -T postgres pg_isready -U postgres -d auriel_ai_db > /dev/null 2>&1; then
            echo -e " ${GREEN}✅${NC}"
            return 0
        fi
        echo -n "."
        sleep 2
        ((attempt++))
    done
    
    echo -e " ${RED}❌ TIMEOUT${NC}"
    return 1
}

# Function to wait for Redis cluster
wait_for_redis() {
    local max_attempts=30
    local attempt=1
    
    echo -n "Waiting for Redis cluster to be ready"
    
    while [ $attempt -le $max_attempts ]; do
        if docker compose -f "$DOCKER_COMPOSE_FILE" exec -T redis-node-1 redis-cli -p 7001 -a "${REDIS_PASSWORD:-AurielRedis2024}" ping > /dev/null 2>&1; then
            echo -e " ${GREEN}✅${NC}"
            return 0
        fi
        echo -n "."
        sleep 2
        ((attempt++))
    done
    
    echo -e " ${RED}❌ TIMEOUT${NC}"
    return 1
}

# Main startup function
main() {
    print_step "Pre-flight Checks"
    
    # Check if Docker is running
    if ! docker info > /dev/null 2>&1; then
        echo -e "${RED}❌ Docker is not running. Please start Docker and try again.${NC}"
        exit 1
    fi
    echo "Docker... ${GREEN}✅ Running${NC}"
    
    # Check if docker-compose file exists
    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        echo -e "${RED}❌ Docker compose file not found: $DOCKER_COMPOSE_FILE${NC}"
        exit 1
    fi
    echo "Docker Compose file... ${GREEN}✅ Found${NC}"
    
    # Check if .env file exists
    if [ ! -f "$ENV_FILE" ]; then
        echo -e "${YELLOW}⚠️  Environment file not found. Creating from template...${NC}"
        if [ -f "$PROJECT_ROOT/.env.template" ]; then
            cp "$PROJECT_ROOT/.env.template" "$ENV_FILE"
            echo -e "${YELLOW}⚠️  Please edit .env file with your configuration before continuing.${NC}"
            exit 1
        else
            echo -e "${RED}❌ No environment template found. Please create .env file manually.${NC}"
            exit 1
        fi
    fi
    echo "Environment file... ${GREEN}✅ Found${NC}"
    
    # Load environment variables
    export $(grep -v '^#' "$ENV_FILE" | xargs)
    
    print_step "Infrastructure Deployment"
    
    # Create necessary directories
    echo "Creating storage directories..."
    mkdir -p "$PROJECT_ROOT/auriel-ai-platform/volumes/storage/videos"
    mkdir -p "$PROJECT_ROOT/auriel-ai-platform/volumes/storage/thumbnails"
    mkdir -p "$PROJECT_ROOT/auriel-ai-platform/volumes/temp"
    mkdir -p "$PROJECT_ROOT/backups"
    echo "Storage directories... ${GREEN}✅ Created${NC}"
    
    # Stop any running services
    echo "Stopping existing services..."
    docker compose -f "$DOCKER_COMPOSE_FILE" down > /dev/null 2>&1 || true
    echo "Previous services... ${GREEN}✅ Stopped${NC}"
    
    # Pull latest images
    echo "Pulling Docker images..."
    if docker compose -f "$DOCKER_COMPOSE_FILE" pull --quiet; then
        echo "Docker images... ${GREEN}✅ Updated${NC}"
    else
        echo "Docker images... ${YELLOW}⚠️  Some images may be outdated${NC}"
    fi
    
    print_step "Core Services Startup"
    
    # Start core infrastructure services first
    echo "Starting PostgreSQL and Redis cluster..."
    docker compose -f "$DOCKER_COMPOSE_FILE" up -d postgres redis-node-1 redis-node-2 redis-node-3
    
    # Wait for database
    if ! wait_for_database; then
        echo -e "${RED}❌ PostgreSQL failed to start. Check logs with: docker compose -f $DOCKER_COMPOSE_FILE logs postgres${NC}"
        exit 1
    fi
    
    # Wait for Redis
    if ! wait_for_redis; then
        echo -e "${RED}❌ Redis cluster failed to start. Check logs with: docker compose -f $DOCKER_COMPOSE_FILE logs redis-node-1${NC}"
        exit 1
    fi
    
    # Initialize Redis cluster if needed
    echo "Initializing Redis cluster..."
    docker compose -f "$DOCKER_COMPOSE_FILE" up redis-cluster-init || true
    
    # Start pgBouncer
    echo "Starting pgBouncer connection pooler..."
    docker compose -f "$DOCKER_COMPOSE_FILE" up -d pgbouncer
    
    print_step "Application Services Startup"
    
    # Start Directus
    echo "Starting Directus..."
    docker compose -f "$DOCKER_COMPOSE_FILE" up -d directus
    
    if ! wait_for_service "directus" 60; then
        echo -e "${YELLOW}⚠️  Directus may take longer to initialize on first run${NC}"
    fi
    
    # Start Supabase services
    echo "Starting Supabase services..."
    docker compose -f "$DOCKER_COMPOSE_FILE" up -d auth realtime storage rest meta kong studio
    
    # Wait for Kong API Gateway
    if ! wait_for_service "kong" 30; then
        echo -e "${YELLOW}⚠️  Kong API Gateway may need additional time${NC}"
    fi
    
    print_step "Optional Services Startup"
    
    # Start MinIO if configured
    if grep -q "minio:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting MinIO object storage..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d minio
    fi
    
    # Start NGINX if configured
    if grep -q "nginx:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting NGINX reverse proxy..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d nginx || echo "NGINX startup skipped (dependencies may not be available)"
    fi
    
    print_step "Video Processing Services"
    
    # Start video processing services if they exist
    if grep -q "ai-video-processor:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting AI video processor..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d ai-video-processor || echo "AI video processor startup skipped"
    fi
    
    if grep -q "upload-handler:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting upload handler..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d upload-handler || echo "Upload handler startup skipped"
    fi
    
    if grep -q "video-queue-manager:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting video queue manager..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d video-queue-manager || echo "Video queue manager startup skipped"
    fi
    
    if grep -q "websocket-server:" "$DOCKER_COMPOSE_FILE"; then
        echo "Starting WebSocket server..."
        docker compose -f "$DOCKER_COMPOSE_FILE" up -d websocket-server || echo "WebSocket server startup skipped"
    fi
    
    print_step "Health Check & Validation"
    
    # Wait a moment for all services to stabilize
    echo "Waiting for services to stabilize..."
    sleep 10
    
    # Run health check
    if [ -f "$HEALTH_CHECK_SCRIPT" ]; then
        chmod +x "$HEALTH_CHECK_SCRIPT"
        "$HEALTH_CHECK_SCRIPT"
    else
        echo -e "${YELLOW}⚠️  Health check script not found. Running basic validation...${NC}"
        docker compose -f "$DOCKER_COMPOSE_FILE" ps
    fi
    
    print_step "Startup Complete"
    
    echo -e "${GREEN}🎉 Auriel AI infrastructure is now running!${NC}"
    echo ""
    echo -e "${BLUE}📍 Access Points:${NC}"
    echo "• Directus Admin Panel: http://localhost:8055"
    echo "  Login: ${ADMIN_EMAIL:-admin@auriel.ai}"
    echo ""
    echo "• Supabase API Endpoint: http://localhost:54321"
    echo "• Supabase Studio: http://localhost:54323"
    echo ""
    echo "• PostgreSQL Database: localhost:5432"
    echo "  Database: auriel_ai_db"
    echo "  User: postgres"
    echo ""
    echo "• Redis Cluster: localhost:7001-7003"
    echo ""
    echo -e "${BLUE}🔧 Management Commands:${NC}"
    echo "• Check status: docker compose -f $DOCKER_COMPOSE_FILE ps"
    echo "• View logs: docker compose -f $DOCKER_COMPOSE_FILE logs [service-name]"
    echo "• Stop all: docker compose -f $DOCKER_COMPOSE_FILE down"
    echo "• Health check: $HEALTH_CHECK_SCRIPT"
    echo ""
    echo -e "${GREEN}✅ Ready for AI and frontend development!${NC}"
}

# Handle command line arguments
case "${1:-}" in
    --help|-h)
        echo "Auriel AI Infrastructure Startup Script"
        echo ""
        echo "Usage: $0 [options]"
        echo ""
        echo "Options:"
        echo "  --help, -h     Show this help message"
        echo "  --health       Run health check after startup"
        echo "  --quiet        Suppress verbose output"
        echo ""
        echo "Environment:"
        echo "  Requires .env file in project root with configuration"
        echo "  Will create from .env.template if available"
        exit 0
        ;;
    --health)
        main "$@"
        ;;
    --quiet)
        main "$@" 2>/dev/null
        ;;
    *)
        main "$@"
        ;;
esac