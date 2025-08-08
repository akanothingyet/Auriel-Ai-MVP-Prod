#!/bin/bash
# Auriel AI Unified Docker Deployment Script
# Supports development, production, and monitoring deployments

set -e

# Configuration
DOCKER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$DOCKER_DIR")"
ENV_FILE="${DOCKER_DIR}/environments/.env.development"
COMPOSE_FILE="${DOCKER_DIR}/docker-compose.yml"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Display usage information
usage() {
    cat << EOF
Auriel AI Docker Deployment Script

Usage: $0 [COMMAND] [OPTIONS]

Commands:
  start            Start all services
  stop             Stop all services
  restart          Restart all services
  status           Show service status
  logs             Show service logs
  clean            Clean up containers and volumes
  reset            Reset everything (destructive)
  backup           Backup database and volumes
  restore          Restore from backup
  update           Update and rebuild services
  health           Check service health

Options:
  -e, --env ENV    Environment file (default: .env.development)
  -p, --profile    Docker Compose profile (production, monitoring, ai-services)
  -s, --service    Specific service name
  -f, --follow     Follow logs output
  -h, --help       Show this message

Examples:
  $0 start                          # Start development environment
  $0 start --profile production     # Start production environment
  $0 logs --service postgres        # Show postgres logs
  $0 status                         # Show all service status
  $0 clean                          # Clean up development environment

Environment Profiles:
  development      Default development setup (all services enabled)
  production       Production setup with security hardening
  monitoring       Enable monitoring stack (Prometheus, Grafana, Loki)
  ai-services      Enable AI/ML services (model-manager, etc.)

EOF
}

# Parse command line arguments
parse_args() {
    COMMAND=""
    ENVIRONMENT="development"
    PROFILES=""
    SERVICE=""
    FOLLOW_LOGS=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            start|stop|restart|status|logs|clean|reset|backup|restore|update|health)
                COMMAND="$1"
                shift
                ;;
            -e|--env)
                ENVIRONMENT="$2"
                shift 2
                ;;
            -p|--profile)
                PROFILES="$PROFILES,$2"
                shift 2
                ;;
            -s|--service)
                SERVICE="$2"
                shift 2
                ;;
            -f|--follow)
                FOLLOW_LOGS=true
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                usage
                exit 1
                ;;
        esac
    done

    if [[ -z "$COMMAND" ]]; then
        log_error "No command specified"
        usage
        exit 1
    fi

    # Set environment file based on environment
    ENV_FILE="${DOCKER_DIR}/environments/.env.${ENVIRONMENT}"
    
    # Clean up profiles string
    PROFILES=$(echo "$PROFILES" | sed 's/^,//')
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi

    # Check environment file
    if [[ ! -f "$ENV_FILE" ]]; then
        log_warning "Environment file not found: $ENV_FILE"
        if [[ -f "${DOCKER_DIR}/environments/.env.template" ]]; then
            log_info "Creating environment file from template..."
            cp "${DOCKER_DIR}/environments/.env.template" "$ENV_FILE"
            log_warning "Please edit $ENV_FILE with your configuration"
        else
            log_error "No environment template found"
            exit 1
        fi
    fi

    log_success "Prerequisites check completed"
}

# Build docker-compose command
build_compose_cmd() {
    local cmd="docker-compose"
    cmd="$cmd --env-file $ENV_FILE"
    cmd="$cmd -f $COMPOSE_FILE"

    # Add override file for development
    if [[ "$ENVIRONMENT" == "development" ]]; then
        local override_file="${DOCKER_DIR}/docker-compose.override.yml"
        if [[ -f "$override_file" ]]; then
            cmd="$cmd -f $override_file"
        fi
    fi

    # Add production file if needed
    if [[ "$ENVIRONMENT" == "production" ]]; then
        local prod_file="${DOCKER_DIR}/docker-compose.prod.yml"
        if [[ -f "$prod_file" ]]; then
            cmd="$cmd -f $prod_file"
        fi
    fi

    # Add profiles
    if [[ -n "$PROFILES" ]]; then
        cmd="$cmd --profile $PROFILES"
    fi

    echo "$cmd"
}

# Initialize network
init_network() {
    log_info "Initializing Docker network..."
    
    if ! docker network ls | grep -q "auriel-network"; then
        docker network create auriel-network
        log_success "Created auriel-network"
    else
        log_info "Network auriel-network already exists"
    fi
}

# Start services
start_services() {
    log_info "Starting services in $ENVIRONMENT environment..."
    
    init_network
    
    local compose_cmd=$(build_compose_cmd)
    
    if [[ -n "$SERVICE" ]]; then
        log_info "Starting service: $SERVICE"
        $compose_cmd up -d "$SERVICE"
    else
        log_info "Starting all services..."
        $compose_cmd up -d
    fi
    
    log_success "Services started successfully"
    show_status
}

# Stop services
stop_services() {
    log_info "Stopping services..."
    
    local compose_cmd=$(build_compose_cmd)
    
    if [[ -n "$SERVICE" ]]; then
        log_info "Stopping service: $SERVICE"
        $compose_cmd stop "$SERVICE"
    else
        log_info "Stopping all services..."
        $compose_cmd down
    fi
    
    log_success "Services stopped successfully"
}

# Restart services
restart_services() {
    log_info "Restarting services..."
    stop_services
    sleep 2
    start_services
}

# Show service status
show_status() {
    log_info "Service status:"
    
    local compose_cmd=$(build_compose_cmd)
    $compose_cmd ps
    
    # Show health status
    log_info "Health status:"
    docker ps --format "table {{.Names}}\t{{.Status}}" | grep auriel
}

# Show logs
show_logs() {
    local compose_cmd=$(build_compose_cmd)
    
    if [[ -n "$SERVICE" ]]; then
        if [[ "$FOLLOW_LOGS" == true ]]; then
            $compose_cmd logs -f "$SERVICE"
        else
            $compose_cmd logs --tail=100 "$SERVICE"
        fi
    else
        if [[ "$FOLLOW_LOGS" == true ]]; then
            $compose_cmd logs -f
        else
            $compose_cmd logs --tail=100
        fi
    fi
}

# Clean up
clean_up() {
    log_warning "This will remove all containers and unnamed volumes"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "Cleaning up..."
        
        local compose_cmd=$(build_compose_cmd)
        $compose_cmd down -v --remove-orphans
        
        # Remove unused images
        docker image prune -f
        
        log_success "Cleanup completed"
    else
        log_info "Cleanup cancelled"
    fi
}

# Reset everything
reset_everything() {
    log_error "WARNING: This will destroy ALL data including databases!"
    read -p "Are you sure? Type 'YES' to continue: " -r
    
    if [[ $REPLY == "YES" ]]; then
        log_info "Resetting everything..."
        
        # Stop all services
        local compose_cmd=$(build_compose_cmd)
        $compose_cmd down -v --remove-orphans
        
        # Remove all Auriel volumes
        docker volume ls | grep auriel | awk '{print $2}' | xargs -r docker volume rm
        
        # Remove network
        docker network rm auriel-network 2>/dev/null || true
        
        log_success "Reset completed"
    else
        log_info "Reset cancelled"
    fi
}

# Backup data
backup_data() {
    log_info "Creating backup..."
    
    local backup_dir="${PROJECT_ROOT}/backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"
    
    # Backup database
    if docker ps | grep -q auriel-postgres; then
        log_info "Backing up PostgreSQL database..."
        docker exec auriel-postgres pg_dump -U postgres auriel_ai_db > "$backup_dir/database.sql"
    fi
    
    # Backup volumes
    log_info "Backing up volumes..."
    docker run --rm -v auriel-postgres-data:/data -v "$backup_dir":/backup ubuntu tar czf /backup/postgres-data.tar.gz -C /data .
    docker run --rm -v auriel-minio-data:/data -v "$backup_dir":/backup ubuntu tar czf /backup/minio-data.tar.gz -C /data .
    
    log_success "Backup created at: $backup_dir"
}

# Health check
health_check() {
    log_info "Performing health checks..."
    
    local compose_cmd=$(build_compose_cmd)
    
    # Check service health
    local unhealthy_services=$($compose_cmd ps --filter health=unhealthy --format "{{.Service}}" 2>/dev/null || true)
    
    if [[ -n "$unhealthy_services" ]]; then
        log_error "Unhealthy services detected:"
        echo "$unhealthy_services"
        exit 1
    else
        log_success "All services are healthy"
    fi
    
    # Check key endpoints
    local endpoints=(
        "http://localhost:5003/api/status:Auriel AI"
        "http://localhost:8055/server/health:Directus"
        "http://localhost:54321/health:Supabase"
    )
    
    for endpoint_info in "${endpoints[@]}"; do
        IFS=':' read -r url name <<< "$endpoint_info"
        if curl -f -s "$url" > /dev/null 2>&1; then
            log_success "$name is responding"
        else
            log_error "$name is not responding at $url"
        fi
    done
}

# Update services
update_services() {
    log_info "Updating services..."
    
    local compose_cmd=$(build_compose_cmd)
    
    # Pull latest images
    $compose_cmd pull
    
    # Rebuild custom images
    $compose_cmd build --no-cache
    
    # Restart services
    restart_services
    
    log_success "Services updated successfully"
}

# Main execution
main() {
    parse_args "$@"
    check_prerequisites
    
    cd "$DOCKER_DIR"
    
    case $COMMAND in
        start)
            start_services
            ;;
        stop)
            stop_services
            ;;
        restart)
            restart_services
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs
            ;;
        clean)
            clean_up
            ;;
        reset)
            reset_everything
            ;;
        backup)
            backup_data
            ;;
        health)
            health_check
            ;;
        update)
            update_services
            ;;
        *)
            log_error "Unknown command: $COMMAND"
            usage
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"