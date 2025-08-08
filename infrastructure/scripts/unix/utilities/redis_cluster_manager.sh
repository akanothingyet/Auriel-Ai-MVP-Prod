#!/bin/bash
# Redis Cluster Management Script for Auriel AI
# Provides convenient commands for managing the Redis cluster

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DOCKER_COMPOSE_FILE="$PROJECT_ROOT/deployment/docker/infrastructure/docker-compose.redis-cluster.yml"
ENV_FILE="$PROJECT_ROOT/development/config/.env"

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

# Check if Docker Compose file exists
check_compose_file() {
    if [[ ! -f "$DOCKER_COMPOSE_FILE" ]]; then
        log_error "Docker Compose file not found: $DOCKER_COMPOSE_FILE"
        exit 1
    fi
}

# Check if environment file exists
check_env_file() {
    if [[ ! -f "$ENV_FILE" ]]; then
        log_warning "Environment file not found: $ENV_FILE"
        log_info "Using default environment variables"
    fi
}

# Load environment variables
load_env() {
    if [[ -f "$ENV_FILE" ]]; then
        export $(grep -v '^#' "$ENV_FILE" | xargs)
        log_info "Environment variables loaded from $ENV_FILE"
    fi
}

# Create Docker network if it doesn't exist
create_network() {
    if ! docker network ls | grep -q "auriel-network"; then
        log_info "Creating Docker network: auriel-network"
        docker network create auriel-network
        log_success "Docker network created"
    else
        log_info "Docker network 'auriel-network' already exists"
    fi
}

# Start Redis cluster
start_cluster() {
    log_info "Starting Redis cluster..."
    check_compose_file
    load_env
    create_network
    
    cd "$PROJECT_ROOT"
    docker-compose -f "$DOCKER_COMPOSE_FILE" up -d
    
    log_info "Waiting for services to be healthy..."
    sleep 10
    
    # Check service health
    check_health
}

# Stop Redis cluster
stop_cluster() {
    log_info "Stopping Redis cluster..."
    check_compose_file
    
    cd "$PROJECT_ROOT"
    docker-compose -f "$DOCKER_COMPOSE_FILE" down
    
    log_success "Redis cluster stopped"
}

# Restart Redis cluster
restart_cluster() {
    log_info "Restarting Redis cluster..."
    stop_cluster
    sleep 5
    start_cluster
}

# Check cluster health
check_health() {
    log_info "Checking Redis cluster health..."
    
    # Redis instances to check
    declare -A instances=(
        ["master"]="6379"
        ["video"]="6380"
        ["ai"]="6381"
        ["session"]="6382"
    )
    
    local password="${REDIS_PASSWORD:-AurielRedis2024}"
    local healthy_count=0
    local total_count=${#instances[@]}
    
    for instance in "${!instances[@]}"; do
        port="${instances[$instance]}"
        log_info "Checking $instance instance on port $port..."
        
        if docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" ping > /dev/null 2>&1; then
            log_success "$instance instance is healthy"
            ((healthy_count++))
        else
            log_error "$instance instance is not responding"
        fi
    done
    
    # Check sentinels
    for i in {1..3}; do
        port=$((26378 + i))
        log_info "Checking sentinel $i on port $port..."
        
        if docker exec "auriel-redis-sentinel$i" redis-cli -p "$port" ping > /dev/null 2>&1; then
            log_success "Sentinel $i is healthy"
        else
            log_warning "Sentinel $i is not responding"
        fi
    done
    
    if [[ $healthy_count -eq $total_count ]]; then
        log_success "All Redis instances are healthy ($healthy_count/$total_count)"
    else
        log_warning "Some Redis instances are unhealthy ($healthy_count/$total_count)"
    fi
}

# Show cluster status
show_status() {
    log_info "Redis cluster status:"
    
    cd "$PROJECT_ROOT"
    docker-compose -f "$DOCKER_COMPOSE_FILE" ps
    
    echo ""
    check_health
}

# Show cluster metrics
show_metrics() {
    log_info "Redis cluster metrics:"
    
    declare -A instances=(
        ["master"]="6379"
        ["video"]="6380"
        ["ai"]="6381"
        ["session"]="6382"
    )
    
    local password="${REDIS_PASSWORD:-AurielRedis2024}"
    
    for instance in "${!instances[@]}"; do
        port="${instances[$instance]}"
        echo -e "\n${BLUE}=== $instance Instance (Port $port) ===${NC}"
        
        if docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" ping > /dev/null 2>&1; then
            # Memory info
            echo "Memory Usage:"
            docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" INFO memory | grep -E "(used_memory_human|used_memory_peak_human|mem_fragmentation_ratio)"
            
            # Performance info
            echo -e "\nPerformance:"
            docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" INFO stats | grep -E "(total_commands_processed|instantaneous_ops_per_sec|keyspace_hits|keyspace_misses)"
            
            # Connection info
            echo -e "\nConnections:"
            docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" INFO clients | grep -E "(connected_clients|maxclients)"
            
            # Key count
            echo -e "\nKeys:"
            docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" DBSIZE
        else
            log_error "$instance instance is not responding"
        fi
    done
}

# Backup cluster
backup_cluster() {
    log_info "Creating cluster backup..."
    
    if [[ -f "$SCRIPT_DIR/redis_backup_manager.py" ]]; then
        python3 "$SCRIPT_DIR/redis_backup_manager.py" backup --type all
        log_success "Cluster backup completed"
    else
        log_error "Backup script not found: $SCRIPT_DIR/redis_backup_manager.py"
        exit 1
    fi
}

# Monitor cluster
monitor_cluster() {
    local duration="${1:-3600}"  # Default 1 hour
    local interval="${2:-60}"    # Default 1 minute
    
    log_info "Starting cluster monitoring (duration: ${duration}s, interval: ${interval}s)"
    
    if [[ -f "$SCRIPT_DIR/redis_health_monitor.py" ]]; then
        python3 "$SCRIPT_DIR/redis_health_monitor.py" --duration "$duration" --interval "$interval"
    else
        log_error "Health monitor script not found: $SCRIPT_DIR/redis_health_monitor.py"
        exit 1
    fi
}

# Connect to Redis instance
connect_redis() {
    local instance="${1:-master}"
    
    declare -A instances=(
        ["master"]="6379"
        ["video"]="6380"
        ["ai"]="6381"
        ["session"]="6382"
    )
    
    if [[ -z "${instances[$instance]}" ]]; then
        log_error "Invalid instance: $instance. Valid options: ${!instances[*]}"
        exit 1
    fi
    
    local port="${instances[$instance]}"
    local password="${REDIS_PASSWORD:-AurielRedis2024}"
    
    log_info "Connecting to $instance instance on port $port..."
    docker exec -it "auriel-redis-$instance" redis-cli -p "$port" -a "$password"
}

# Flush all data (dangerous!)
flush_cluster() {
    log_warning "This will delete ALL data in the Redis cluster!"
    read -p "Are you sure you want to continue? (type 'yes' to confirm): " confirm
    
    if [[ "$confirm" != "yes" ]]; then
        log_info "Operation cancelled"
        exit 0
    fi
    
    declare -A instances=(
        ["master"]="6379"
        ["video"]="6380"
        ["ai"]="6381"
        ["session"]="6382"
    )
    
    local password="${REDIS_PASSWORD:-AurielRedis2024}"
    
    for instance in "${!instances[@]}"; do
        port="${instances[$instance]}"
        log_info "Flushing $instance instance..."
        
        if docker exec "auriel-redis-$instance" redis-cli -p "$port" -a "$password" FLUSHALL; then
            log_success "$instance instance flushed"
        else
            log_error "Failed to flush $instance instance"
        fi
    done
}

# Scale cluster (add/remove replicas)
scale_cluster() {
    local action="${1}"
    local count="${2}"
    
    case "$action" in
        "up")
            log_info "Scaling cluster up to $count replicas..."
            cd "$PROJECT_ROOT"
            docker-compose -f "$DOCKER_COMPOSE_FILE" up -d --scale redis-replica="$count"
            ;;
        "down")
            log_info "Scaling cluster down..."
            cd "$PROJECT_ROOT"
            docker-compose -f "$DOCKER_COMPOSE_FILE" down
            docker-compose -f "$DOCKER_COMPOSE_FILE" up -d --scale redis-replica="$count"
            ;;
        *)
            log_error "Invalid scale action: $action. Use 'up' or 'down'"
            exit 1
            ;;
    esac
}

# Show logs
show_logs() {
    local instance="${1:-all}"
    local lines="${2:-100}"
    
    cd "$PROJECT_ROOT"
    
    if [[ "$instance" == "all" ]]; then
        docker-compose -f "$DOCKER_COMPOSE_FILE" logs --tail="$lines" -f
    else
        docker-compose -f "$DOCKER_COMPOSE_FILE" logs --tail="$lines" -f "redis-$instance"
    fi
}

# Update configuration
update_config() {
    log_info "Updating Redis configuration..."
    
    # Restart cluster to apply new config
    restart_cluster
    
    log_success "Configuration updated"
}

# Show help
show_help() {
    echo "Redis Cluster Manager for Auriel AI"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo "Commands:"
    echo "  start                 Start the Redis cluster"
    echo "  stop                  Stop the Redis cluster"
    echo "  restart               Restart the Redis cluster"
    echo "  status                Show cluster status"
    echo "  health                Check cluster health"
    echo "  metrics               Show cluster metrics"
    echo "  backup                Create cluster backup"
    echo "  monitor [duration] [interval]  Monitor cluster (default: 1h, 1m intervals)"
    echo "  connect [instance]    Connect to Redis instance (default: master)"
    echo "  flush                 Flush all data (DESTRUCTIVE!)"
    echo "  scale <up|down> <count>  Scale cluster replicas"
    echo "  logs [instance] [lines]  Show logs (default: all instances, 100 lines)"
    echo "  update-config         Update and apply configuration"
    echo "  help                  Show this help message"
    echo ""
    echo "Instance options for connect: master, video, ai, session"
    echo ""
    echo "Examples:"
    echo "  $0 start              # Start the cluster"
    echo "  $0 connect ai         # Connect to AI instance"
    echo "  $0 monitor 7200 30    # Monitor for 2 hours with 30s intervals"
    echo "  $0 logs video         # Show logs for video instance"
}

# Main command dispatcher
main() {
    case "${1:-help}" in
        "start")
            start_cluster
            ;;
        "stop")
            stop_cluster
            ;;
        "restart")
            restart_cluster
            ;;
        "status")
            show_status
            ;;
        "health")
            check_health
            ;;
        "metrics")
            show_metrics
            ;;
        "backup")
            backup_cluster
            ;;
        "monitor")
            monitor_cluster "$2" "$3"
            ;;
        "connect")
            connect_redis "$2"
            ;;
        "flush")
            flush_cluster
            ;;
        "scale")
            scale_cluster "$2" "$3"
            ;;
        "logs")
            show_logs "$2" "$3"
            ;;
        "update-config")
            update_config
            ;;
        "help"|"--help"|"-h")
            show_help
            ;;
        *)
            log_error "Unknown command: $1"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# Check dependencies
check_dependencies() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed or not in PATH"
        exit 1
    fi
}

# Run main function
check_dependencies
main "$@"