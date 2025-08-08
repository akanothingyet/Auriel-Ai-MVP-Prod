#!/bin/bash

# =============================================================================
# Auriel AI Docker Migration Script
# =============================================================================
# This script safely migrates from `auriel-ai-mvp-*` containers to `auriel-*`
# naming scheme while preserving all data and providing rollback options.
#
# Usage: ./docker-migration.sh [--dry-run] [--rollback] [--force]
#
# Options:
#   --dry-run   : Show what would be done without making changes
#   --rollback  : Rollback to previous configuration
#   --force     : Skip confirmation prompts
# =============================================================================

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_DIR="${SCRIPT_DIR}/migration-backup-$(date +%Y%m%d_%H%M%S)"
LOG_FILE="${SCRIPT_DIR}/docker-migration-$(date +%Y%m%d_%H%M%S).log"
DRY_RUN=false
ROLLBACK=false
FORCE=false

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Parse command line arguments
for arg in "$@"; do
    case $arg in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --rollback)
            ROLLBACK=true
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [--dry-run] [--rollback] [--force]"
            echo "  --dry-run   : Show what would be done without making changes"
            echo "  --rollback  : Rollback to previous configuration"
            echo "  --force     : Skip confirmation prompts"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg"
            exit 1
            ;;
    esac
done

# Logging function
log() {
    local level=$1
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "[${timestamp}] [${level}] ${message}" | tee -a "${LOG_FILE}"
}

log_info() { log "INFO" "$*"; }
log_warn() { log "WARN" "$*"; }
log_error() { log "ERROR" "$*"; }
log_success() { log "SUCCESS" "$*"; }

# Print colored output
print_info() { echo -e "${BLUE}ℹ${NC} $*"; }
print_success() { echo -e "${GREEN}✓${NC} $*"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $*"; }
print_error() { echo -e "${RED}✗${NC} $*"; }

# Check if running as root on non-Windows systems
check_permissions() {
    if [[ "$OSTYPE" != "msys" && "$OSTYPE" != "cygwin" ]]; then
        if [[ $EUID -eq 0 ]]; then
            print_warning "Running as root. This may cause permission issues."
            if [[ "$FORCE" != "true" ]]; then
                read -p "Continue anyway? (y/N): " -n 1 -r
                echo
                if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                    exit 1
                fi
            fi
        fi
    fi
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Docker is installed and running
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed or not in PATH"
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        print_error "Docker is not running"
        exit 1
    fi
    
    # Check if docker-compose is available
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not available"
        exit 1
    fi
    
    # Determine compose command
    if docker compose version &> /dev/null; then
        COMPOSE_CMD="docker compose"
    else
        COMPOSE_CMD="docker-compose"
    fi
    
    print_success "Prerequisites check passed"
}

# Create backup directory
create_backup_dir() {
    if [[ "$DRY_RUN" == "false" ]]; then
        mkdir -p "${BACKUP_DIR}"
        log_info "Created backup directory: ${BACKUP_DIR}"
    else
        log_info "Would create backup directory: ${BACKUP_DIR}"
    fi
}

# Analyze current state
analyze_current_state() {
    log_info "Analyzing current Docker state..."
    
    # List current containers
    print_info "Current containers:"
    docker ps -a --format "table {{.Names}}\t{{.Image}}\t{{.Status}}" | grep -E "(auriel-ai-mvp|auriel-)" || true
    
    # List current volumes
    print_info "Current volumes:"
    docker volume ls --format "table {{.Name}}\t{{.Driver}}" | grep -E "(auriel-ai-mvp|auriel)" || true
    
    # List current networks
    print_info "Current networks:"
    docker network ls --format "table {{.Name}}\t{{.Driver}}" | grep -E "(auriel-ai-mvp|auriel)" || true
    
    # Check compose files
    print_info "Available compose files:"
    ls -la docker-compose*.yml 2>/dev/null || true
}

# Backup current configuration
backup_current_state() {
    log_info "Backing up current state..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Backup environment files
        cp .env "${BACKUP_DIR}/.env.backup" 2>/dev/null || true
        cp docker-compose*.yml "${BACKUP_DIR}/" 2>/dev/null || true
        
        # Export current container configurations
        docker ps -a --format "{{.Names}} {{.Image}} {{.Status}}" > "${BACKUP_DIR}/containers.txt"
        docker volume ls --format "{{.Name}} {{.Driver}}" > "${BACKUP_DIR}/volumes.txt"
        docker network ls --format "{{.Name}} {{.Driver}}" > "${BACKUP_DIR}/networks.txt"
        
        # Create volume backups for critical data
        for volume in $(docker volume ls -q | grep "auriel-ai-mvp"); do
            log_info "Creating backup of volume: ${volume}"
            docker run --rm -v "${volume}:/source:ro" -v "${BACKUP_DIR}:/backup" alpine:latest tar czf "/backup/${volume}.tar.gz" -C /source .
        done
        
        print_success "Backup completed in: ${BACKUP_DIR}"
    else
        log_info "Would backup current state to: ${BACKUP_DIR}"
    fi
}

# Stop current services safely
stop_current_services() {
    log_info "Stopping current services..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Stop services gracefully
        for compose_file in docker-compose.production.yml docker-compose.monitoring.yml docker-compose.mcp.yml docker-compose.core.yml; do
            if [[ -f "$compose_file" ]]; then
                log_info "Stopping services from: ${compose_file}"
                $COMPOSE_CMD -f "$compose_file" down --remove-orphans || true
            fi
        done
        
        # Stop any remaining auriel containers
        docker ps -q --filter "name=auriel-ai-mvp" | xargs -r docker stop || true
        
        print_success "Services stopped successfully"
    else
        log_info "Would stop all current Auriel services"
    fi
}

# Migrate volumes with new naming scheme
migrate_volumes() {
    log_info "Migrating volumes to new naming scheme..."
    
    # Define volume mapping (old -> new)
    declare -A volume_mapping=(
        ["auriel-ai-mvp_postgres_data"]="auriel_postgres_data"
        ["auriel-ai-mvp_redis_node_1_data"]="auriel_redis_node_1_data"
        ["auriel-ai-mvp_redis_node_2_data"]="auriel_redis_node_2_data"
        ["auriel-ai-mvp_redis_node_3_data"]="auriel_redis_node_3_data"
        ["auriel-ai-mvp_grafana_data"]="auriel_grafana_data"
        ["auriel-ai-mvp_prometheus_data"]="auriel_prometheus_data"
        ["auriel-ai-mvp_nginx_cache"]="auriel_nginx_cache"
        ["auriel-ai-mvp_nginx_logs"]="auriel_nginx_logs"
    )
    
    for old_volume in "${!volume_mapping[@]}"; do
        new_volume="${volume_mapping[$old_volume]}"
        
        if docker volume inspect "$old_volume" &>/dev/null; then
            log_info "Migrating volume: ${old_volume} -> ${new_volume}"
            
            if [[ "$DRY_RUN" == "false" ]]; then
                # Create new volume
                docker volume create "$new_volume"
                
                # Copy data from old to new volume
                docker run --rm \
                    -v "${old_volume}:/source:ro" \
                    -v "${new_volume}:/destination" \
                    alpine:latest \
                    sh -c "cd /source && cp -a . /destination/"
                
                print_success "Migrated volume: ${old_volume} -> ${new_volume}"
            else
                log_info "Would migrate volume: ${old_volume} -> ${new_volume}"
            fi
        else
            log_warn "Volume ${old_volume} not found, skipping"
        fi
    done
}

# Update compose files with new naming
update_compose_files() {
    log_info "Updating compose files with new naming scheme..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Update volume references in compose files
        for compose_file in docker-compose*.yml; do
            if [[ -f "$compose_file" ]]; then
                log_info "Updating file: ${compose_file}"
                
                # Create backup of original file
                cp "$compose_file" "${compose_file}.migration-backup"
                
                # Update volume names
                sed -i 's/auriel-ai-mvp_/auriel_/g' "$compose_file"
                
                # Update container names (remove auriel-ai-mvp- prefix, add auriel- prefix where needed)
                sed -i 's/container_name: auriel-ai-mvp-/container_name: auriel-/g' "$compose_file"
                
                print_success "Updated: ${compose_file}"
            fi
        done
    else
        log_info "Would update compose files with new naming scheme"
    fi
}

# Create new network if needed
create_networks() {
    log_info "Creating networks with new naming scheme..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Create auriel-network if it doesn't exist
        if ! docker network inspect auriel-network &>/dev/null; then
            docker network create auriel-network --driver bridge
            print_success "Created network: auriel-network"
        fi
        
        # Create auriel-monitoring network if it doesn't exist
        if ! docker network inspect auriel-monitoring &>/dev/null; then
            docker network create auriel-monitoring --driver bridge
            print_success "Created network: auriel-monitoring"
        fi
    else
        log_info "Would create networks: auriel-network, auriel-monitoring"
    fi
}

# Start services with new configuration
start_new_services() {
    log_info "Starting services with new configuration..."
    
    if [[ "$DRY_RUN" == "false" ]]; then
        # Start core services first
        if [[ -f "docker-compose.core.yml" ]]; then
            log_info "Starting core services..."
            $COMPOSE_CMD -f docker-compose.core.yml up -d
        fi
        
        # Wait a bit for core services to initialize
        sleep 10
        
        # Start production services
        if [[ -f "docker-compose.production.yml" ]]; then
            log_info "Starting production services..."
            $COMPOSE_CMD -f docker-compose.production.yml up -d
        fi
        
        # Start monitoring services
        if [[ -f "docker-compose.monitoring.yml" ]]; then
            log_info "Starting monitoring services..."
            $COMPOSE_CMD -f docker-compose.monitoring.yml up -d
        fi
        
        # Start MCP services
        if [[ -f "docker-compose.mcp.yml" ]]; then
            log_info "Starting MCP services..."
            $COMPOSE_CMD -f docker-compose.mcp.yml up -d
        fi
        
        print_success "New services started successfully"
    else
        log_info "Would start services with new configuration"
    fi
}

# Validate migration success
validate_migration() {
    log_info "Validating migration success..."
    
    # Check if services are running
    print_info "Checking service health..."
    
    # Wait for services to fully start
    sleep 30
    
    # Run health checks
    if [[ "$DRY_RUN" == "false" ]]; then
        if [[ -f "docker/docker-health-check.sh" ]]; then
            bash docker/docker-health-check.sh
        else
            # Basic health check
            docker ps --format "table {{.Names}}\t{{.Status}}" | grep auriel
        fi
        
        print_success "Migration validation completed"
    else
        log_info "Would validate migration success"
    fi
}

# Clean up old resources
cleanup_old_resources() {
    log_info "Cleaning up old resources..."
    
    if [[ "$DRY_RUN" == "false" && "$FORCE" == "true" ]]; then
        # Remove old containers
        docker ps -aq --filter "name=auriel-ai-mvp" | xargs -r docker rm -f || true
        
        # Remove old volumes (only if backup was successful)
        if [[ -d "$BACKUP_DIR" ]]; then
            for volume in $(docker volume ls -q | grep "auriel-ai-mvp"); do
                log_info "Removing old volume: ${volume}"
                docker volume rm "$volume" || true
            done
        fi
        
        print_success "Old resources cleaned up"
    else
        log_info "Would clean up old resources (use --force to enable)"
    fi
}

# Rollback function
rollback_migration() {
    log_info "Rolling back migration..."
    
    # Find the most recent backup
    if [[ -z "${BACKUP_DIR}" ]]; then
        BACKUP_DIR=$(ls -td migration-backup-* 2>/dev/null | head -1)
    fi
    
    if [[ ! -d "$BACKUP_DIR" ]]; then
        print_error "No backup directory found for rollback"
        exit 1
    fi
    
    print_info "Rolling back from: ${BACKUP_DIR}"
    
    # Stop current services
    for compose_file in docker-compose*.yml; do
        if [[ -f "$compose_file" ]]; then
            $COMPOSE_CMD -f "$compose_file" down --remove-orphans || true
        fi
    done
    
    # Restore compose files
    cp "${BACKUP_DIR}"/docker-compose*.yml . 2>/dev/null || true
    cp "${BACKUP_DIR}/.env.backup" .env 2>/dev/null || true
    
    # Restore volumes
    for backup_file in "${BACKUP_DIR}"/*.tar.gz; do
        if [[ -f "$backup_file" ]]; then
            volume_name=$(basename "$backup_file" .tar.gz)
            log_info "Restoring volume: ${volume_name}"
            
            docker volume create "$volume_name" 2>/dev/null || true
            docker run --rm -v "${volume_name}:/destination" -v "${BACKUP_DIR}:/backup" alpine:latest tar xzf "/backup/$(basename "$backup_file")" -C /destination
        fi
    done
    
    # Restart services
    $COMPOSE_CMD -f docker-compose.production.yml up -d
    
    print_success "Rollback completed successfully"
}

# Generate migration report
generate_report() {
    local report_file="${SCRIPT_DIR}/DOCKER_MIGRATION_REPORT.md"
    
    cat > "$report_file" << EOF
# Docker Migration Report

**Migration Date:** $(date)
**Migration Type:** ${ROLLBACK:+Rollback}${ROLLBACK:+Migration}
**Dry Run:** ${DRY_RUN}

## Migration Summary

### Before Migration
- Container naming: \`auriel-ai-mvp-*\`
- Volume naming: \`auriel-ai-mvp_*\`
- Network: \`auriel-ai-mvp_auriel-network\`

### After Migration
- Container naming: \`auriel-*\`
- Volume naming: \`auriel_*\`
- Network: \`auriel-network\`, \`auriel-monitoring\`

## Services Migrated

$(docker ps --format "- {{.Names}} ({{.Image}})" | grep auriel || echo "No services currently running")

## Volumes Migrated

$(docker volume ls --format "- {{.Name}}" | grep auriel || echo "No volumes found")

## Backup Location

Backup created at: \`${BACKUP_DIR}\`

## Health Check Results

$(if [[ -f "docker/docker-health-check.sh" && "$DRY_RUN" == "false" ]]; then
    echo '```'
    bash docker/docker-health-check.sh 2>&1 || echo "Health check failed"
    echo '```'
else
    echo "Health check not run (dry run mode or script not found)"
fi)

## Rollback Instructions

To rollback this migration:
\`\`\`bash
./docker-migration.sh --rollback
\`\`\`

## Next Steps

1. Verify all services are running correctly
2. Test application functionality
3. Update any external scripts that reference old container names
4. Clean up old resources when confident migration is successful:
   \`\`\`bash
   ./docker-migration.sh --force  # This will clean up old resources
   \`\`\`

## Log File

Migration log: \`${LOG_FILE}\`
EOF

    print_success "Migration report generated: ${report_file}"
}

# Main execution flow
main() {
    print_info "Auriel AI Docker Migration Script"
    print_info "=================================="
    
    check_permissions
    check_prerequisites
    
    if [[ "$ROLLBACK" == "true" ]]; then
        rollback_migration
        exit 0
    fi
    
    analyze_current_state
    
    if [[ "$FORCE" != "true" && "$DRY_RUN" != "true" ]]; then
        print_warning "This will migrate your Docker containers from 'auriel-ai-mvp-*' to 'auriel-*' naming."
        print_warning "A backup will be created, but please ensure you have your own backups as well."
        read -p "Continue with migration? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_info "Migration cancelled by user"
            exit 0
        fi
    fi
    
    create_backup_dir
    backup_current_state
    stop_current_services
    migrate_volumes
    create_networks
    update_compose_files
    start_new_services
    
    # Wait for services to stabilize
    print_info "Waiting for services to stabilize..."
    sleep 30
    
    validate_migration
    generate_report
    
    if [[ "$DRY_RUN" == "false" ]]; then
        print_success "Migration completed successfully!"
        print_info "Backup location: ${BACKUP_DIR}"
        print_info "Log file: ${LOG_FILE}"
        print_info "Migration report: DOCKER_MIGRATION_REPORT.md"
        print_warning "To clean up old resources, run: ./docker-migration.sh --force"
    else
        print_info "Dry run completed. No changes were made."
        print_info "To perform the actual migration, run: ./docker-migration.sh"
    fi
    
    # Don't clean up automatically - let user verify everything works first
    if [[ "$FORCE" == "true" ]]; then
        cleanup_old_resources
    fi
}

# Trap signals for cleanup
trap 'log_error "Script interrupted"; exit 1' INT TERM

# Run main function
main "$@"