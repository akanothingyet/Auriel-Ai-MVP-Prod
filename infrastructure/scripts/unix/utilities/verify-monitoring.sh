#!/bin/bash

# Auriel AI Monitoring Verification Script
# Comprehensive health check for the monitoring infrastructure

set -euo pipefail

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONITORING_COMPOSE_FILE="docker-compose.monitoring.yml"
ENV_FILE=".env.monitoring"

# Logging functions
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if a service is responding
check_service() {
    local service_name="$1"
    local endpoint="$2"
    local expected_status="${3:-200}"
    
    log "Checking $service_name at $endpoint"
    
    # Use docker exec to test from within the monitoring network
    if docker exec auriel-prometheus wget -q --spider "$endpoint" 2>/dev/null; then
        success "$service_name is responding"
        return 0
    else
        error "$service_name is NOT responding at $endpoint"
        return 1
    fi
}

# Check Prometheus targets
check_prometheus_targets() {
    log "Checking Prometheus targets..."
    
    # Get targets status from Prometheus API
    local targets_response
    if targets_response=$(docker exec auriel-prometheus wget -qO- "http://localhost:9090/api/v1/targets" 2>/dev/null); then
        local up_targets down_targets
        up_targets=$(echo "$targets_response" | python3 -c "import sys, json; data=json.load(sys.stdin); print(len([t for t in data['data']['activeTargets'] if t['health'] == 'up']))" 2>/dev/null || echo "0")
        down_targets=$(echo "$targets_response" | python3 -c "import sys, json; data=json.load(sys.stdin); print(len([t for t in data['data']['activeTargets'] if t['health'] == 'down']))" 2>/dev/null || echo "0")
        
        success "Prometheus targets: $up_targets UP, $down_targets DOWN"
        
        if [ "$down_targets" -gt 0 ]; then
            warning "Some targets are down. Check Prometheus UI at http://localhost:9090/targets"
        fi
    else
        error "Could not retrieve Prometheus targets"
    fi
}

# Check metrics collection
check_metrics_collection() {
    log "Checking metrics collection..."
    
    # Test basic queries
    local queries=(
        "up"
        "node_cpu_seconds_total"
        "container_memory_usage_bytes"
        "prometheus_notifications_total"
    )
    
    for query in "${queries[@]}"; do
        if docker exec auriel-prometheus wget -qO- "http://localhost:9090/api/v1/query?query=$query" 2>/dev/null | python3 -c "import sys, json; data=json.load(sys.stdin); exit(0 if data['status'] == 'success' and len(data['data']['result']) > 0 else 1)" 2>/dev/null; then
            success "Query '$query' returning data"
        else
            warning "Query '$query' not returning data"
        fi
    done
}

# Check Grafana dashboards
check_grafana_dashboards() {
    log "Checking Grafana dashboards..."
    
    # Check if Grafana API is accessible
    if docker exec auriel-grafana wget -q --spider "http://localhost:3000/api/health" 2>/dev/null; then
        success "Grafana API is accessible"
        
        # Check for available dashboards
        local dashboard_count
        if dashboard_count=$(docker exec auriel-grafana wget -qO- --user=admin:AurielMonitor2024 "http://localhost:3000/api/search" 2>/dev/null | python3 -c "import sys, json; data=json.load(sys.stdin); print(len(data))" 2>/dev/null); then
            success "Grafana has $dashboard_count dashboards available"
        else
            warning "Could not retrieve dashboard count from Grafana"
        fi
    else
        error "Grafana API is not accessible"
    fi
}

# Check AlertManager
check_alertmanager() {
    log "Checking AlertManager..."
    
    if docker exec auriel-alertmanager wget -q --spider "http://localhost:9093/-/healthy" 2>/dev/null; then
        success "AlertManager is healthy"
        
        # Check for active alerts
        if alert_count=$(docker exec auriel-alertmanager wget -qO- "http://localhost:9093/api/v1/alerts" 2>/dev/null | python3 -c "import sys, json; data=json.load(sys.stdin); print(len(data['data']))" 2>/dev/null); then
            if [ "$alert_count" -gt 0 ]; then
                warning "$alert_count alerts are currently active"
            else
                success "No active alerts"
            fi
        fi
    else
        error "AlertManager is not healthy"
    fi
}

# Check container health
check_container_health() {
    log "Checking container health status..."
    
    # Core monitoring services
    local services=(
        "auriel-prometheus"
        "auriel-grafana" 
        "auriel-alertmanager"
        "auriel-node-exporter"
        "auriel-cadvisor"
        "auriel-blackbox-exporter"
    )
    
    for service in "${services[@]}"; do
        local status
        if status=$(docker inspect "$service" --format='{{.State.Health.Status}}' 2>/dev/null); then
            if [ "$status" = "healthy" ]; then
                success "$service is healthy"
            elif [ "$status" = "starting" ]; then
                warning "$service is starting up"
            else
                error "$service health status: $status"
            fi
        else
            # Check if container is running without health check
            if docker inspect "$service" --format='{{.State.Status}}' 2>/dev/null | grep -q "running"; then
                success "$service is running (no health check)"
            else
                error "$service is not running"
            fi
        fi
    done
}

# Check disk space and resources
check_resources() {
    log "Checking system resources..."
    
    # Check disk space for monitoring volumes
    local volumes=(
        "prometheus_data"
        "grafana_data"
        "alertmanager_data"
    )
    
    for volume in "${volumes[@]}"; do
        if docker volume inspect "$volume" >/dev/null 2>&1; then
            success "Volume $volume exists"
        else
            warning "Volume $volume does not exist"
        fi
    done
    
    # Check memory usage of monitoring containers
    log "Memory usage of monitoring containers:"
    docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.CPUPerc}}" \
        auriel-prometheus auriel-grafana auriel-alertmanager 2>/dev/null || warning "Could not get container stats"
}

# Performance baseline check
check_performance_baseline() {
    log "Checking performance baseline..."
    
    # Check query response times
    local start_time end_time duration
    start_time=$(date +%s%N)
    
    if docker exec auriel-prometheus wget -qO- "http://localhost:9090/api/v1/query?query=up" >/dev/null 2>&1; then
        end_time=$(date +%s%N)
        duration=$(( (end_time - start_time) / 1000000 )) # Convert to milliseconds
        
        if [ "$duration" -lt 1000 ]; then
            success "Query response time: ${duration}ms (Good)"
        elif [ "$duration" -lt 5000 ]; then
            warning "Query response time: ${duration}ms (Acceptable)"
        else
            error "Query response time: ${duration}ms (Too slow)"
        fi
    else
        error "Could not test query performance"
    fi
}

# Check network connectivity
check_network_connectivity() {
    log "Checking network connectivity..."
    
    # Test connectivity between monitoring services
    if docker exec auriel-prometheus wget -q --spider "http://alertmanager:9093/-/healthy" 2>/dev/null; then
        success "Prometheus can reach AlertManager"
    else
        error "Prometheus cannot reach AlertManager"
    fi
    
    if docker exec auriel-grafana wget -q --spider "http://prometheus:9090/-/healthy" 2>/dev/null; then
        success "Grafana can reach Prometheus"
    else
        error "Grafana cannot reach Prometheus"
    fi
}

# Check alerting rules
check_alerting_rules() {
    log "Checking alerting rules..."
    
    if docker exec auriel-prometheus wget -qO- "http://localhost:9090/api/v1/rules" 2>/dev/null | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    rules_count = sum(len(group['rules']) for group in data['data']['groups'])
    print(f'Found {rules_count} alerting rules')
    exit(0)
except:
    exit(1)
" 2>/dev/null; then
        success "Alerting rules are loaded"
    else
        error "Could not retrieve alerting rules"
    fi
}

# Generate monitoring report
generate_report() {
    log "Generating monitoring report..."
    
    local report_file="monitoring_health_report_$(date +%Y%m%d_%H%M%S).txt"
    
    cat > "$report_file" << EOF
# Auriel AI Monitoring Health Report
Generated: $(date)

## Service Status
EOF
    
    # Add service statuses to report
    echo "### Core Services" >> "$report_file"
    docker-compose -f "$MONITORING_COMPOSE_FILE" --env-file "$ENV_FILE" ps >> "$report_file" 2>/dev/null || echo "Could not get service status" >> "$report_file"
    
    echo -e "\n### Resource Usage" >> "$report_file"
    docker stats --no-stream --format "table {{.Container}}\t{{.MemUsage}}\t{{.CPUPerc}}" \
        auriel-prometheus auriel-grafana auriel-alertmanager >> "$report_file" 2>/dev/null || echo "Could not get resource usage" >> "$report_file"
    
    echo -e "\n### Prometheus Targets" >> "$report_file"
    docker exec auriel-prometheus wget -qO- "http://localhost:9090/api/v1/targets" 2>/dev/null | \
        python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for target in data['data']['activeTargets']:
        print(f\"{target['labels']['job']}: {target['health']} - {target['scrapeUrl']}\")
except:
    print('Could not parse targets data')
" >> "$report_file" 2>/dev/null || echo "Could not get targets data" >> "$report_file"
    
    success "Report generated: $report_file"
}

# Main verification process
main() {
    log "Starting Auriel AI monitoring verification..."
    echo
    
    # Container health checks
    check_container_health
    echo
    
    # Service endpoint checks
    check_service "Prometheus" "http://localhost:9090/-/healthy"
    check_service "Grafana" "http://localhost:3000/api/health"
    check_service "AlertManager" "http://localhost:9093/-/healthy"
    check_service "Node Exporter" "http://localhost:9100/metrics"
    check_service "cAdvisor" "http://localhost:8080/healthz"
    check_service "Blackbox Exporter" "http://localhost:9115/-/healthy"
    echo
    
    # Monitoring functionality checks
    check_prometheus_targets
    echo
    
    check_metrics_collection
    echo
    
    check_grafana_dashboards
    echo
    
    check_alertmanager
    echo
    
    check_alerting_rules
    echo
    
    # Infrastructure checks
    check_network_connectivity
    echo
    
    check_resources
    echo
    
    check_performance_baseline
    echo
    
    # Generate comprehensive report
    generate_report
    echo
    
    # Final summary
    log "Monitoring verification completed!"
    echo
    echo "================= ACCESS INFORMATION ================="
    echo "Prometheus:     http://localhost:9090"
    echo "Grafana:        http://localhost:3001 (admin/AurielMonitor2024)"
    echo "AlertManager:   http://localhost:9093"
    echo "Node Exporter:  http://localhost:9100"
    echo "cAdvisor:       http://localhost:8080"
    echo "======================================================="
    echo
    echo "Next Steps:"
    echo "1. Access Grafana to view system dashboards"
    echo "2. Check Prometheus targets for any down services"
    echo "3. Configure alert notification channels"
    echo "4. Set up custom dashboards for your specific needs"
    echo "5. Review the generated monitoring report"
    echo
}

# Execute main function
main "$@"