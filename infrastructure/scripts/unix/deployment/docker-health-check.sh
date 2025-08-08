#!/bin/bash

# =============================================================================
# Auriel AI Docker Health Check Script
# =============================================================================
# Comprehensive health checks for all Auriel AI services
# This script validates service availability, connectivity, and performance
# =============================================================================

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${SCRIPT_DIR}/health-check-$(date +%Y%m%d_%H%M%S).log"
HEALTH_REPORT="${SCRIPT_DIR}/health-report-$(date +%Y%m%d_%H%M%S).json"
TIMEOUT=30
VERBOSE=false
JSON_OUTPUT=false

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Parse arguments
for arg in "$@"; do
    case $arg in
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -j|--json)
            JSON_OUTPUT=true
            shift
            ;;
        -t|--timeout)
            TIMEOUT="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [-v|--verbose] [-j|--json] [-t|--timeout SECONDS]"
            echo "  -v, --verbose    : Enable verbose output"
            echo "  -j, --json       : Output results in JSON format"
            echo "  -t, --timeout    : Set timeout for health checks (default: 30s)"
            exit 0
            ;;
    esac
done

# Logging functions
log() {
    local level=$1
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    if [[ "$VERBOSE" == "true" || "$level" != "DEBUG" ]]; then
        echo -e "[${timestamp}] [${level}] ${message}" | tee -a "${LOG_FILE}"
    fi
}

log_info() { log "INFO" "$*"; }
log_warn() { log "WARN" "$*"; }
log_error() { log "ERROR" "$*"; }
log_debug() { log "DEBUG" "$*"; }

# Print functions
print_header() { echo -e "${BLUE}=== $* ===${NC}"; }
print_success() { echo -e "${GREEN}✓${NC} $*"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $*"; }
print_error() { echo -e "${RED}✗${NC} $*"; }
print_info() { echo -e "${BLUE}ℹ${NC} $*"; }

# Global health status
declare -A service_health
overall_health="healthy"

# Check if a service is running
check_container_running() {
    local container_name=$1
    if docker ps --format "{{.Names}}" | grep -q "^${container_name}$"; then
        return 0
    else
        return 1
    fi
}

# Check container health status
check_container_health() {
    local container_name=$1
    local health_status
    
    if ! check_container_running "$container_name"; then
        service_health["$container_name"]="stopped"
        return 1
    fi
    
    health_status=$(docker inspect --format='{{.State.Health.Status}}' "$container_name" 2>/dev/null || echo "no-healthcheck")
    
    case "$health_status" in
        "healthy")
            service_health["$container_name"]="healthy"
            return 0
            ;;
        "unhealthy")
            service_health["$container_name"]="unhealthy"
            return 1
            ;;
        "starting")
            service_health["$container_name"]="starting"
            return 2
            ;;
        "no-healthcheck")
            # No health check defined, check if container is running
            if docker ps --format "{{.Names}}" --filter "status=running" | grep -q "^${container_name}$"; then
                service_health["$container_name"]="running"
                return 0
            else
                service_health["$container_name"]="stopped"
                return 1
            fi
            ;;
        *)
            service_health["$container_name"]="unknown"
            return 1
            ;;
    esac
}

# HTTP health check
check_http_endpoint() {
    local name=$1
    local url=$2
    local expected_status=${3:-200}
    local timeout=${4:-$TIMEOUT}
    
    log_debug "Checking HTTP endpoint: $name at $url"
    
    if curl -s -f --max-time "$timeout" -o /dev/null -w "%{http_code}" "$url" | grep -q "$expected_status"; then
        print_success "$name: HTTP endpoint responding"
        return 0
    else
        print_error "$name: HTTP endpoint not responding"
        return 1
    fi
}

# TCP port check
check_tcp_port() {
    local name=$1
    local host=$2
    local port=$3
    local timeout=${4:-$TIMEOUT}
    
    log_debug "Checking TCP port: $name at $host:$port"
    
    if timeout "$timeout" bash -c "</dev/tcp/$host/$port" 2>/dev/null; then
        print_success "$name: Port $port is accessible"
        return 0
    else
        print_error "$name: Port $port is not accessible"
        return 1
    fi
}

# Database connectivity check
check_database_connection() {
    local db_name=$1
    local container_name=$2
    
    log_debug "Checking database connection: $db_name"
    
    if docker exec "$container_name" pg_isready -U postgres -d auriel_ai_db &>/dev/null; then
        print_success "$db_name: Database connection OK"
        return 0
    else
        print_error "$db_name: Database connection failed"
        return 1
    fi
}

# Redis connectivity check
check_redis_connection() {
    local redis_name=$1
    local container_name=$2
    local port=$3
    local password=${4:-""}
    
    log_debug "Checking Redis connection: $redis_name"
    
    local auth_arg=""
    if [[ -n "$password" ]]; then
        auth_arg="-a $password"
    fi
    
    if docker exec "$container_name" redis-cli -p "$port" $auth_arg ping 2>/dev/null | grep -q "PONG"; then
        print_success "$redis_name: Redis connection OK"
        return 0
    else
        print_error "$redis_name: Redis connection failed"
        return 1
    fi
}

# Check disk usage for volumes
check_volume_disk_usage() {
    local volume_name=$1
    local threshold=${2:-90}
    
    log_debug "Checking disk usage for volume: $volume_name"
    
    if docker volume inspect "$volume_name" &>/dev/null; then
        local usage
        usage=$(docker run --rm -v "$volume_name:/check" alpine:latest df /check | awk 'NR==2 {print $5}' | sed 's/%//')
        
        if [[ "$usage" -lt "$threshold" ]]; then
            print_success "Volume $volume_name: Disk usage ${usage}% (OK)"
            return 0
        else
            print_warning "Volume $volume_name: Disk usage ${usage}% (High)"
            return 1
        fi
    else
        print_error "Volume $volume_name: Not found"
        return 1
    fi
}

# Check system resources
check_system_resources() {
    print_header "System Resources"
    
    # Memory usage
    local mem_usage
    mem_usage=$(free | awk 'NR==2{printf "%.2f", $3*100/$2}')
    if (( $(echo "$mem_usage < 90" | bc -l) )); then
        print_success "Memory usage: ${mem_usage}%"
    else
        print_warning "Memory usage: ${mem_usage}% (High)"
        overall_health="degraded"
    fi
    
    # Disk space
    local disk_usage
    disk_usage=$(df / | awk 'NR==2{print $5}' | sed 's/%//')
    if [[ "$disk_usage" -lt 90 ]]; then
        print_success "Disk usage: ${disk_usage}%"
    else
        print_warning "Disk usage: ${disk_usage}% (High)"
        overall_health="degraded"
    fi
    
    # Docker daemon
    if docker info &>/dev/null; then
        print_success "Docker daemon: Running"
    else
        print_error "Docker daemon: Not responding"
        overall_health="unhealthy"
    fi
}

# Check core infrastructure services
check_core_services() {
    print_header "Core Infrastructure Services"
    
    local core_services=(
        "auriel-postgres:PostgreSQL Database"
        "auriel-pgbouncer:PgBouncer Connection Pooler"
        "auriel-redis-node-1:Redis Node 1"
        "auriel-redis-node-2:Redis Node 2"
        "auriel-redis-node-3:Redis Node 3"
    )
    
    for service_info in "${core_services[@]}"; do
        IFS=':' read -r container_name description <<< "$service_info"
        
        if check_container_health "$container_name"; then
            print_success "$description: Healthy"
        else
            print_error "$description: ${service_health[$container_name]}"
            overall_health="unhealthy"
        fi
    done
    
    # Additional connectivity checks
    if check_container_running "auriel-postgres"; then
        check_database_connection "PostgreSQL" "auriel-postgres"
        check_tcp_port "PostgreSQL" "localhost" "5432"
    fi
    
    if check_container_running "auriel-pgbouncer"; then
        check_tcp_port "PgBouncer" "localhost" "6432"
    fi
    
    # Redis checks
    for i in {1..3}; do
        local port=$((7000 + i))
        if check_container_running "auriel-redis-node-$i"; then
            check_redis_connection "Redis Node $i" "auriel-redis-node-$i" "$port" "${REDIS_PASSWORD:-AurielRedis2024}"
            check_tcp_port "Redis Node $i" "localhost" "$port"
        fi
    done
}

# Check application services
check_application_services() {
    print_header "Application Services"
    
    local app_services=(
        "auriel-directus:Directus CMS"
        "auriel-kong:Kong API Gateway"
        "auriel-auth:Supabase Auth"
        "auriel-upload-handler:Upload Handler"
    )
    
    for service_info in "${app_services[@]}"; do
        IFS=':' read -r container_name description <<< "$service_info"
        
        if check_container_health "$container_name"; then
            print_success "$description: Healthy"
        else
            print_error "$description: ${service_health[$container_name]}"
            overall_health="unhealthy"
        fi
    done
    
    # Application endpoint checks
    if check_container_running "auriel-directus"; then
        check_http_endpoint "Directus" "http://localhost:8055/server/health"
    fi
    
    if check_container_running "auriel-kong"; then
        check_tcp_port "Kong API Gateway" "localhost" "54321"
    fi
    
    if check_container_running "auriel-upload-handler"; then
        check_http_endpoint "Upload Handler" "http://localhost:3002/health"
    fi
}

# Check monitoring services
check_monitoring_services() {
    print_header "Monitoring Services"
    
    local monitoring_services=(
        "auriel-prometheus:Prometheus"
        "auriel-grafana:Grafana"
        "auriel-alertmanager:AlertManager"
        "auriel-node-exporter:Node Exporter"
        "auriel-postgres-exporter:PostgreSQL Exporter"
        "auriel-redis-exporter:Redis Exporter"
    )
    
    for service_info in "${monitoring_services[@]}"; do
        IFS=':' read -r container_name description <<< "$service_info"
        
        if check_container_health "$container_name"; then
            print_success "$description: Healthy"
        else
            print_warning "$description: ${service_health[$container_name]}"
            if [[ "$overall_health" == "healthy" ]]; then
                overall_health="degraded"
            fi
        fi
    done
    
    # Monitoring endpoint checks
    if check_container_running "auriel-prometheus"; then
        check_http_endpoint "Prometheus" "http://localhost:9090/-/healthy"
    fi
    
    if check_container_running "auriel-grafana"; then
        check_http_endpoint "Grafana" "http://localhost:3001/api/health"
    fi
    
    if check_container_running "auriel-alertmanager"; then
        check_http_endpoint "AlertManager" "http://localhost:9093/-/healthy"
    fi
}

# Check MCP services
check_mcp_services() {
    print_header "MCP Services"
    
    local mcp_services=(
        "auriel-temporal:Temporal Workflow"
        "auriel-temporal-web:Temporal Web UI"
        "auriel-rabbitmq:RabbitMQ"
        "auriel-kafka:Kafka"
        "auriel-zookeeper:Zookeeper"
        "auriel-mlflow:MLflow"
        "auriel-milvus:Milvus Vector DB"
        "auriel-etcd:etcd"
        "auriel-minio:MinIO"
        "auriel-jaeger:Jaeger Tracing"
    )
    
    for service_info in "${mcp_services[@]}"; do
        IFS=':' read -r container_name description <<< "$service_info"
        
        if check_container_health "$container_name"; then
            print_success "$description: Healthy"
        else
            print_warning "$description: ${service_health[$container_name]} (Optional MCP service)"
        fi
    done
    
    # MCP endpoint checks
    if check_container_running "auriel-temporal"; then
        check_tcp_port "Temporal" "localhost" "7233"
    fi
    
    if check_container_running "auriel-rabbitmq"; then
        check_tcp_port "RabbitMQ" "localhost" "5672"
        check_http_endpoint "RabbitMQ Management" "http://localhost:15672" "200"
    fi
    
    if check_container_running "auriel-kafka"; then
        check_tcp_port "Kafka" "localhost" "9092"
    fi
}

# Check network connectivity
check_network_connectivity() {
    print_header "Network Connectivity"
    
    # Check if networks exist
    local networks=("auriel-network" "auriel-monitoring" "mcp-network")
    
    for network in "${networks[@]}"; do
        if docker network inspect "$network" &>/dev/null; then
            print_success "Network $network: Exists"
        else
            print_warning "Network $network: Not found"
        fi
    done
    
    # Test inter-service connectivity
    if check_container_running "auriel-postgres" && check_container_running "auriel-directus"; then
        if docker exec auriel-directus sh -c "nc -z postgres 5432" &>/dev/null; then
            print_success "Inter-service connectivity: Directus -> PostgreSQL"
        else
            print_error "Inter-service connectivity: Directus -> PostgreSQL failed"
            overall_health="unhealthy"
        fi
    fi
}

# Check volume health
check_volume_health() {
    print_header "Volume Health"
    
    local volumes=(
        "auriel_postgres_data"
        "auriel_redis_node_1_data"
        "auriel_redis_node_2_data"
        "auriel_redis_node_3_data"
        "auriel_grafana_data"
        "auriel_prometheus_data"
        "auriel_nginx_cache"
        "auriel_nginx_logs"
    )
    
    for volume in "${volumes[@]}"; do
        if docker volume inspect "$volume" &>/dev/null; then
            check_volume_disk_usage "$volume" 85
        else
            print_warning "Volume $volume: Not found"
        fi
    done
}

# Generate JSON report
generate_json_report() {
    local report_data='{'
    report_data+='"timestamp":"'$(date -Iseconds)'",'
    report_data+='"overall_health":"'$overall_health'",'
    report_data+='"services":{'
    
    local first=true
    for service in "${!service_health[@]}"; do
        if [[ "$first" != "true" ]]; then
            report_data+=','
        fi
        report_data+='"'$service'":"'${service_health[$service]}'"'
        first=false
    done
    
    report_data+='},'
    report_data+='"system":{'
    
    # Add system metrics
    local mem_usage
    mem_usage=$(free | awk 'NR==2{printf "%.2f", $3*100/$2}')
    local disk_usage
    disk_usage=$(df / | awk 'NR==2{print $5}' | sed 's/%//')
    
    report_data+='"memory_usage_percent":'$mem_usage','
    report_data+='"disk_usage_percent":'$disk_usage','
    report_data+='"docker_daemon_running":'$(if docker info &>/dev/null; then echo "true"; else echo "false"; fi)
    
    report_data+='}}'
    
    echo "$report_data" | jq '.' > "$HEALTH_REPORT" 2>/dev/null || echo "$report_data" > "$HEALTH_REPORT"
    
    if [[ "$JSON_OUTPUT" == "true" ]]; then
        cat "$HEALTH_REPORT"
    fi
}

# Main health check function
main() {
    print_info "Auriel AI Docker Health Check"
    print_info "============================="
    print_info "Timestamp: $(date)"
    print_info "Timeout: ${TIMEOUT}s"
    echo
    
    check_system_resources
    echo
    
    check_core_services
    echo
    
    check_application_services
    echo
    
    check_monitoring_services
    echo
    
    check_mcp_services
    echo
    
    check_network_connectivity
    echo
    
    check_volume_health
    echo
    
    # Summary
    print_header "Health Check Summary"
    
    local healthy_count=0
    local total_count=0
    
    for service in "${!service_health[@]}"; do
        ((total_count++))
        if [[ "${service_health[$service]}" == "healthy" || "${service_health[$service]}" == "running" ]]; then
            ((healthy_count++))
        fi
    done
    
    case "$overall_health" in
        "healthy")
            print_success "Overall Status: HEALTHY ($healthy_count/$total_count services operational)"
            ;;
        "degraded")
            print_warning "Overall Status: DEGRADED ($healthy_count/$total_count services operational)"
            ;;
        "unhealthy")
            print_error "Overall Status: UNHEALTHY ($healthy_count/$total_count services operational)"
            ;;
    esac
    
    echo
    print_info "Log file: $LOG_FILE"
    print_info "JSON report: $HEALTH_REPORT"
    
    # Generate JSON report
    generate_json_report
    
    # Exit with appropriate code
    case "$overall_health" in
        "healthy") exit 0 ;;
        "degraded") exit 1 ;;
        "unhealthy") exit 2 ;;
    esac
}

# Run main function
main "$@"