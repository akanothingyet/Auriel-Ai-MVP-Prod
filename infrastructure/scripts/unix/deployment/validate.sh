#!/bin/bash
# Auriel AI Docker Configuration Validation Script
# Tests the unified Docker compose setup

set -e

# Configuration
DOCKER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$DOCKER_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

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

# Test function wrapper
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    TESTS_RUN=$((TESTS_RUN + 1))
    log_info "Running test: $test_name"
    
    if eval "$test_command"; then
        log_success "✓ $test_name"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        return 0
    else
        log_error "✗ $test_name"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        return 1
    fi
}

# Test environment file existence and validity
test_environment_files() {
    log_info "Testing environment files..."
    
    # Check template exists
    run_test "Environment template exists" "[[ -f '${DOCKER_DIR}/environments/.env.template' ]]"
    
    # Check development environment
    if [[ -f "${DOCKER_DIR}/environments/.env.development" ]]; then
        run_test "Development environment file exists" "true"
        
        # Check required variables
        local required_vars=(
            "POSTGRES_PASSWORD"
            "JWT_SECRET"
            "DIRECTUS_KEY"
            "SUPABASE_ANON_KEY"
        )
        
        for var in "${required_vars[@]}"; do
            run_test "Environment has $var" "grep -q '^${var}=' '${DOCKER_DIR}/environments/.env.development'"
        done
    else
        log_warning "Development environment file doesn't exist, creating from template..."
        cp "${DOCKER_DIR}/environments/.env.template" "${DOCKER_DIR}/environments/.env.development"
        run_test "Created development environment from template" "true"
    fi
}

# Test Docker compose file syntax
test_compose_syntax() {
    log_info "Testing Docker compose syntax..."
    
    cd "$DOCKER_DIR"
    
    # Test main compose file
    run_test "Main compose file syntax" "docker-compose -f docker-compose.yml config > /dev/null 2>&1"
    
    # Test with override file
    run_test "Override compose file syntax" "docker-compose -f docker-compose.yml -f docker-compose.override.yml config > /dev/null 2>&1"
    
    # Test production file
    run_test "Production compose file syntax" "docker-compose -f docker-compose.yml -f docker-compose.prod.yml config > /dev/null 2>&1"
}

# Test service definitions
test_service_definitions() {
    log_info "Testing service definitions..."
    
    cd "$DOCKER_DIR"
    
    # Get list of services
    local services=($(docker-compose config --services 2>/dev/null))
    
    run_test "Services are defined" "[[ ${#services[@]} -gt 0 ]]"
    
    # Test specific critical services
    local critical_services=(
        "postgres"
        "redis-master"
        "directus"
        "auriel-ai"
        "ai-orchestration"
    )
    
    for service in "${critical_services[@]}"; do
        run_test "Service $service is defined" "echo '${services[@]}' | grep -q '$service'"
    done
}

# Test port allocation
test_port_allocation() {
    log_info "Testing port allocation..."
    
    cd "$DOCKER_DIR"
    
    # Extract ports from compose configuration
    local ports=$(docker-compose config 2>/dev/null | grep -E '^\s*-\s*"[0-9]+:[0-9]+"' | sed 's/.*"\([0-9]*\):.*/\1/' | sort | uniq)
    
    # Check for duplicate ports
    local duplicate_ports=$(echo "$ports" | sort | uniq -d)
    
    if [[ -z "$duplicate_ports" ]]; then
        run_test "No duplicate port allocations" "true"
    else
        run_test "No duplicate port allocations" "false"
        log_error "Duplicate ports found: $duplicate_ports"
    fi
    
    # Test specific port assignments
    local expected_ports=(
        "5432:postgres"
        "6379:redis"
        "8055:directus"
        "54321:kong"
        "5003:auriel-ai"
        "8001:ai-orchestration"
    )
    
    for port_service in "${expected_ports[@]}"; do
        IFS=':' read -r port service <<< "$port_service"
        run_test "Port $port allocated for $service" "echo '$ports' | grep -q '$port'"
    done
}

# Test volume definitions
test_volume_definitions() {
    log_info "Testing volume definitions..."
    
    cd "$DOCKER_DIR"
    
    # Get list of volumes
    local volumes=$(docker-compose config --volumes 2>/dev/null)
    
    run_test "Volumes are defined" "[[ -n '$volumes' ]]"
    
    # Test specific critical volumes
    local critical_volumes=(
        "postgres_data"
        "redis_master_data"
        "app_data"
        "directus_uploads"
        "minio_data"
    )
    
    for volume in "${critical_volumes[@]}"; do
        run_test "Volume $volume is defined" "echo '$volumes' | grep -q '$volume'"
    done
}

# Test network configuration
test_network_configuration() {
    log_info "Testing network configuration..."
    
    cd "$DOCKER_DIR"
    
    # Check if auriel-network is defined
    run_test "auriel-network is defined" "docker-compose config 2>/dev/null | grep -q 'auriel-network'"
    
    # Check network driver
    run_test "Network uses bridge driver" "docker-compose config 2>/dev/null | grep -A5 'auriel-network:' | grep -q 'driver: bridge'"
}

# Test configuration files
test_configuration_files() {
    log_info "Testing configuration files..."
    
    # PostgreSQL configuration
    run_test "PostgreSQL config exists" "[[ -f '${DOCKER_DIR}/config/postgres/postgresql.conf' ]]"
    
    # Redis configuration
    run_test "Redis master config exists" "[[ -f '${DOCKER_DIR}/config/redis/redis-master.conf' ]]"
    run_test "Redis replica config exists" "[[ -f '${DOCKER_DIR}/config/redis/redis-replica.conf' ]]"
    run_test "Redis sentinel config exists" "[[ -f '${DOCKER_DIR}/config/redis/sentinel.conf' ]]"
    
    # Nginx configuration
    run_test "Nginx config exists" "[[ -f '${DOCKER_DIR}/config/nginx/nginx.conf' ]]"
    
    # Test nginx config syntax
    if command -v nginx >/dev/null 2>&1; then
        run_test "Nginx config syntax" "nginx -t -c '${DOCKER_DIR}/config/nginx/nginx.conf' 2>/dev/null"
    else
        log_warning "nginx not installed, skipping syntax test"
    fi
}

# Test deployment script
test_deployment_script() {
    log_info "Testing deployment script..."
    
    run_test "Deploy script exists" "[[ -f '${DOCKER_DIR}/deploy.sh' ]]"
    run_test "Deploy script is executable" "[[ -x '${DOCKER_DIR}/deploy.sh' ]]"
    
    # Test script help function
    run_test "Deploy script shows help" "'${DOCKER_DIR}/deploy.sh' --help >/dev/null 2>&1"
}

# Test Docker prerequisites
test_docker_prerequisites() {
    log_info "Testing Docker prerequisites..."
    
    run_test "Docker is installed" "command -v docker >/dev/null 2>&1"
    run_test "Docker is running" "docker info >/dev/null 2>&1"
    run_test "Docker Compose is installed" "command -v docker-compose >/dev/null 2>&1"
    
    # Test Docker version
    local docker_version=$(docker --version | grep -oE '[0-9]+\.[0-9]+')
    local major_version=$(echo $docker_version | cut -d. -f1)
    local minor_version=$(echo $docker_version | cut -d. -f2)
    
    run_test "Docker version is 20.10+" "[[ $major_version -gt 20 ]] || [[ $major_version -eq 20 && $minor_version -ge 10 ]]"
}

# Test resource requirements
test_resource_requirements() {
    log_info "Testing resource requirements..."
    
    # Check available memory
    local available_memory=$(free -g | awk '/^Mem:/{print $7}')
    run_test "Sufficient memory available (8GB+)" "[[ $available_memory -ge 8 ]]"
    
    # Check available disk space
    local available_disk=$(df -BG "$DOCKER_DIR" | awk 'NR==2{print $4}' | sed 's/G//')
    run_test "Sufficient disk space (20GB+)" "[[ $available_disk -ge 20 ]]"
    
    # Check CPU cores
    local cpu_cores=$(nproc)
    run_test "Sufficient CPU cores (4+)" "[[ $cpu_cores -ge 4 ]]"
}

# Test dry run deployment
test_dry_run() {
    log_info "Testing dry run deployment..."
    
    cd "$DOCKER_DIR"
    
    # Test config generation without starting services
    run_test "Configuration generates without errors" "docker-compose --env-file environments/.env.development config >/dev/null 2>&1"
    
    # Test image pulling (without starting)
    local public_images=$(docker-compose config 2>/dev/null | grep -E '^\s*image:' | awk '{print $2}' | grep -v '^auriel' | head -3)
    
    for image in $public_images; do
        run_test "Can pull image $image" "docker pull '$image' >/dev/null 2>&1"
    done
}

# Generate validation report
generate_report() {
    log_info "Generating validation report..."
    
    local report_file="${DOCKER_DIR}/validation_report.txt"
    
    cat > "$report_file" << EOF
Auriel AI Docker Configuration Validation Report
Generated: $(date)

SUMMARY:
========
Tests Run: $TESTS_RUN
Tests Passed: $TESTS_PASSED
Tests Failed: $TESTS_FAILED
Success Rate: $(( TESTS_PASSED * 100 / TESTS_RUN ))%

CONFIGURATION STATUS:
====================
EOF

    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo "✓ Configuration is valid and ready for deployment" >> "$report_file"
    else
        echo "✗ Configuration has issues that need to be addressed" >> "$report_file"
    fi

    cat >> "$report_file" << EOF

NEXT STEPS:
===========
EOF

    if [[ $TESTS_FAILED -eq 0 ]]; then
        cat >> "$report_file" << EOF
1. Review and customize environments/.env.development
2. Run: ./deploy.sh start
3. Verify services with: ./deploy.sh status
4. Check health with: ./deploy.sh health
EOF
    else
        cat >> "$report_file" << EOF
1. Review failed tests above
2. Fix configuration issues
3. Re-run validation: ./validate.sh
4. Deploy once all tests pass
EOF
    fi

    log_success "Validation report saved to: $report_file"
}

# Main execution
main() {
    log_info "Starting Auriel AI Docker Configuration Validation"
    log_info "================================================"
    
    cd "$DOCKER_DIR"
    
    # Run all test suites
    test_docker_prerequisites
    test_resource_requirements
    test_environment_files
    test_compose_syntax
    test_service_definitions
    test_port_allocation
    test_volume_definitions
    test_network_configuration
    test_configuration_files
    test_deployment_script
    test_dry_run
    
    # Generate summary
    log_info "================================================"
    log_info "Validation Summary:"
    log_success "Tests Passed: $TESTS_PASSED"
    
    if [[ $TESTS_FAILED -gt 0 ]]; then
        log_error "Tests Failed: $TESTS_FAILED"
    fi
    
    log_info "Total Tests: $TESTS_RUN"
    
    # Generate report
    generate_report
    
    # Exit with appropriate code
    if [[ $TESTS_FAILED -eq 0 ]]; then
        log_success "All validations passed! Configuration is ready for deployment."
        exit 0
    else
        log_error "Some validations failed. Please review the issues above."
        exit 1
    fi
}

# Run main function
main "$@"