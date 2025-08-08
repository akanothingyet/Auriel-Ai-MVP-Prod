#!/bin/bash
# Auriel AI MCP Infrastructure Startup Script
# Comprehensive startup sequence for all 52 AI systems infrastructure

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.mcp.yml"
ENV_FILE=".env.mcp"
HEALTH_CHECK_TIMEOUT=300  # 5 minutes
HEALTH_CHECK_INTERVAL=10  # 10 seconds

# Function to print colored output
print_status() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

print_success() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] ✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] ⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ❌ $1${NC}"
}

print_header() {
    echo -e "${PURPLE}"
    echo "=============================================="
    echo "$1"
    echo "=============================================="
    echo -e "${NC}"
}

# Function to check if a service is healthy
check_service_health() {
    local service_name=$1
    local max_attempts=$((HEALTH_CHECK_TIMEOUT / HEALTH_CHECK_INTERVAL))
    local attempt=1

    print_status "Checking health of $service_name..."
    
    while [ $attempt -le $max_attempts ]; do
        if docker-compose -f $COMPOSE_FILE ps | grep "$service_name" | grep -q "healthy\|Up"; then
            print_success "$service_name is healthy"
            return 0
        fi
        
        print_status "Waiting for $service_name to be healthy (attempt $attempt/$max_attempts)..."
        sleep $HEALTH_CHECK_INTERVAL
        attempt=$((attempt + 1))
    done
    
    print_error "$service_name failed to become healthy within $HEALTH_CHECK_TIMEOUT seconds"
    return 1
}

# Function to wait for multiple services
wait_for_services() {
    local services=("$@")
    local all_healthy=true
    
    for service in "${services[@]}"; do
        if ! check_service_health "$service"; then
            all_healthy=false
        fi
    done
    
    if [ "$all_healthy" = false ]; then
        print_error "Some services failed to start properly"
        return 1
    fi
    
    print_success "All services are healthy"
    return 0
}

# Function to create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    directories=(
        "volumes/postgres"
        "volumes/redis"
        "volumes/rabbitmq"
        "volumes/kafka"
        "volumes/zookeeper"
        "volumes/milvus"
        "volumes/minio"
        "volumes/etcd"
        "volumes/temporal"
        "volumes/mlflow"
        "volumes/prometheus"
        "volumes/grafana"
        "volumes/jaeger"
        "volumes/alertmanager"
        "logs"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
        print_status "Created directory: $dir"
    done
    
    print_success "All directories created"
}

# Function to check prerequisites
check_prerequisites() {
    print_header "CHECKING PREREQUISITES"
    
    # Check if Docker is running
    if ! docker info >/dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_success "Docker is running"
    
    # Check if docker-compose is available
    if ! command -v docker-compose >/dev/null 2>&1; then
        print_error "docker-compose is not installed. Please install docker-compose and try again."
        exit 1
    fi
    print_success "docker-compose is available"
    
    # Check if compose file exists
    if [ ! -f "$COMPOSE_FILE" ]; then
        print_error "Docker compose file '$COMPOSE_FILE' not found"
        exit 1
    fi
    print_success "Docker compose file found"
    
    # Check if environment file exists
    if [ ! -f "$ENV_FILE" ]; then
        print_warning "Environment file '$ENV_FILE' not found"
        if [ -f "${ENV_FILE}.template" ]; then
            print_status "Copying template environment file..."
            cp "${ENV_FILE}.template" "$ENV_FILE"
            print_warning "Please edit $ENV_FILE with your actual configuration values"
            read -p "Press Enter to continue after editing the environment file..."
        else
            print_error "No environment template found. Please create $ENV_FILE"
            exit 1
        fi
    fi
    print_success "Environment file found"
}

# Function to start core infrastructure
start_core_infrastructure() {
    print_header "STARTING CORE INFRASTRUCTURE"
    
    # Start database and core services first
    print_status "Starting PostgreSQL and Redis..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d postgres pgbouncer redis-master
    
    # Wait for database services
    wait_for_services "postgres" "pgbouncer" "redis-master"
    
    print_success "Core infrastructure started successfully"
}

# Function to start message brokers
start_message_brokers() {
    print_header "STARTING MESSAGE BROKERS"
    
    print_status "Starting Zookeeper..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d zookeeper
    wait_for_services "zookeeper"
    
    print_status "Starting Kafka..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d kafka
    wait_for_services "kafka"
    
    print_status "Starting RabbitMQ..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d rabbitmq
    wait_for_services "rabbitmq"
    
    print_success "Message brokers started successfully"
}

# Function to start AI/ML infrastructure
start_ai_infrastructure() {
    print_header "STARTING AI/ML INFRASTRUCTURE"
    
    print_status "Starting MinIO and etcd..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d minio etcd
    wait_for_services "minio" "etcd"
    
    print_status "Starting Milvus vector database..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d milvus
    wait_for_services "milvus"
    
    print_status "Starting MLflow..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d mlflow
    wait_for_services "mlflow"
    
    print_success "AI/ML infrastructure started successfully"
}

# Function to start workflow orchestration
start_workflow_orchestration() {
    print_header "STARTING WORKFLOW ORCHESTRATION"
    
    print_status "Starting Temporal..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d temporal temporal-web
    wait_for_services "temporal" "temporal-web"
    
    print_success "Workflow orchestration started successfully"
}

# Function to start monitoring stack
start_monitoring() {
    print_header "STARTING MONITORING STACK"
    
    print_status "Starting Prometheus..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d prometheus
    wait_for_services "prometheus"
    
    print_status "Starting Grafana and AlertManager..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d grafana alertmanager
    wait_for_services "grafana" "alertmanager"
    
    print_status "Starting Jaeger for distributed tracing..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d jaeger
    wait_for_services "jaeger"
    
    print_status "Starting metrics exporters..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d postgres_exporter redis_exporter node_exporter cadvisor
    wait_for_services "postgres_exporter" "redis_exporter" "node_exporter" "cadvisor"
    
    print_success "Monitoring stack started successfully"
}

# Function to start API gateway
start_api_gateway() {
    print_header "STARTING API GATEWAY"
    
    print_status "Starting Kong API Gateway..."
    docker-compose -f $COMPOSE_FILE --env-file $ENV_FILE up -d kong
    wait_for_services "kong"
    
    print_success "API Gateway started successfully"
}

# Function to display service status
show_service_status() {
    print_header "SERVICE STATUS OVERVIEW"
    
    echo -e "${CYAN}"
    docker-compose -f $COMPOSE_FILE ps
    echo -e "${NC}"
    
    print_header "SERVICE ENDPOINTS"
    
    echo -e "${CYAN}🔗 Core Services:${NC}"
    echo "  PostgreSQL:      localhost:5432"
    echo "  pgBouncer:       localhost:6432"
    echo "  Redis:           localhost:6379"
    echo ""
    
    echo -e "${CYAN}🔗 Message Brokers:${NC}"
    echo "  RabbitMQ:        http://localhost:15672 (Management UI)"
    echo "  Kafka:           localhost:9092"
    echo ""
    
    echo -e "${CYAN}🔗 AI/ML Services:${NC}"
    echo "  MLflow:          http://localhost:5000"
    echo "  Milvus:          localhost:19530 (gRPC), http://localhost:9091 (HTTP)"
    echo "  MinIO:           http://localhost:9001 (Console)"
    echo ""
    
    echo -e "${CYAN}🔗 Workflow Orchestration:${NC}"
    echo "  Temporal:        localhost:7233 (gRPC)"
    echo "  Temporal Web:    http://localhost:8088"
    echo ""
    
    echo -e "${CYAN}🔗 Monitoring:${NC}"
    echo "  Prometheus:      http://localhost:9090"
    echo "  Grafana:         http://localhost:3001"
    echo "  AlertManager:    http://localhost:9093"
    echo "  Jaeger:          http://localhost:16686"
    echo ""
    
    echo -e "${CYAN}🔗 API Gateway:${NC}"
    echo "  Kong:            http://localhost:8000 (Proxy)"
    echo "  Kong Admin:      http://localhost:8001"
    echo ""
    
    print_success "All services are accessible via the endpoints listed above"
}

# Function to run health checks
run_health_checks() {
    print_header "RUNNING COMPREHENSIVE HEALTH CHECKS"
    
    # Test database connectivity
    print_status "Testing PostgreSQL connectivity..."
    if docker-compose -f $COMPOSE_FILE exec -T postgres pg_isready -U postgres >/dev/null 2>&1; then
        print_success "PostgreSQL is responding"
    else
        print_error "PostgreSQL is not responding"
    fi
    
    # Test Redis connectivity
    print_status "Testing Redis connectivity..."
    if docker-compose -f $COMPOSE_FILE exec -T redis-master redis-cli ping >/dev/null 2>&1; then
        print_success "Redis is responding"
    else
        print_error "Redis is not responding"
    fi
    
    # Test HTTP endpoints
    endpoints=(
        "http://localhost:15672/api/overview|RabbitMQ API"
        "http://localhost:5000/health|MLflow"
        "http://localhost:9091/health|Milvus"
        "http://localhost:8088/health|Temporal Web"
        "http://localhost:9090/-/healthy|Prometheus"
        "http://localhost:3001/api/health|Grafana"
        "http://localhost:16686/|Jaeger"
    )
    
    for endpoint in "${endpoints[@]}"; do
        url=$(echo $endpoint | cut -d'|' -f1)
        name=$(echo $endpoint | cut -d'|' -f2)
        
        print_status "Testing $name endpoint..."
        if curl -sf "$url" >/dev/null 2>&1; then
            print_success "$name is responding"
        else
            print_warning "$name is not responding (this may be normal during startup)"
        fi
    done
}

# Main execution
main() {
    print_header "AURIEL AI MCP INFRASTRUCTURE STARTUP"
    echo -e "${CYAN}Starting comprehensive MCP infrastructure for 52 AI systems${NC}"
    echo ""
    
    # Check prerequisites
    check_prerequisites
    
    # Create directories
    create_directories
    
    # Start services in order
    start_core_infrastructure
    start_message_brokers
    start_ai_infrastructure
    start_workflow_orchestration
    start_monitoring
    start_api_gateway
    
    # Show status and run health checks
    show_service_status
    run_health_checks
    
    print_header "STARTUP COMPLETE"
    print_success "Auriel AI MCP Infrastructure is now running!"
    echo ""
    echo -e "${YELLOW}Next steps:${NC}"
    echo "1. Configure your AI systems to connect to the infrastructure"
    echo "2. Set up Grafana dashboards for monitoring"
    echo "3. Configure Temporal workflows for video processing"
    echo "4. Set up MLflow experiments for model tracking"
    echo ""
    echo -e "${CYAN}To stop all services: docker-compose -f $COMPOSE_FILE down${NC}"
    echo -e "${CYAN}To view logs: docker-compose -f $COMPOSE_FILE logs -f [service_name]${NC}"
    echo ""
}

# Handle script arguments
case "${1:-}" in
    "stop")
        print_status "Stopping all MCP services..."
        docker-compose -f $COMPOSE_FILE down
        print_success "All services stopped"
        ;;
    "restart")
        print_status "Restarting MCP infrastructure..."
        docker-compose -f $COMPOSE_FILE down
        sleep 5
        main
        ;;
    "status")
        show_service_status
        ;;
    "health")
        run_health_checks
        ;;
    *)
        main
        ;;
esac