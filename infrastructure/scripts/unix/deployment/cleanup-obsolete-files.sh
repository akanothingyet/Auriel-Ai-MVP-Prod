#!/bin/bash
# Auriel AI Docker Compose Files Cleanup Script
# Removes 33+ obsolete Docker compose files safely

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
ARCHIVE_DIR="$PROJECT_ROOT/archive/docker-compose-cleanup-$TIMESTAMP"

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

# Create archive for safety
create_archive() {
    log_info "Creating safety archive at: $ARCHIVE_DIR"
    mkdir -p "$ARCHIVE_DIR"
    
    # Find all Docker compose files (excluding our new unified ones)
    local files_to_archive=(
        # Main platform files
        "auriel-ai-platform/docker-compose.yml"
        "auriel-ai-platform/docker-compose-with-supabase.yml"
        "auriel-ai-platform/docker-compose-backup.yml"
        "auriel-ai-platform/docker-compose-local.yml"
        
        # MCP server files
        "mcp-server/docker-compose.yml"
        
        # Config health checks
        "config/healthchecks/docker-compose.healthchecks.yml"
    )
    
    # Archive specific deployment files
    local deployment_files=(
        "deployment/docker/specialized/docker-compose.elk.yml"
        "deployment/docker/specialized/docker-compose.directus-test.yml"
        "deployment/docker/specialized/docker-compose.edge-functions.yml"
        "deployment/docker/specialized/docker-compose.airgapped.yml"
        "deployment/docker/ml/docker-compose.local-ml.yml"
        "deployment/docker/ml/docker-compose.cloud-free.yml"
        "deployment/docker/core/docker-compose.production.yml"
        "deployment/docker/core/docker-compose.yml"
        "deployment/docker/core/docker-compose.auriel-ai.yml"
        "deployment/docker/storage/docker-compose.minio.yml"
        "deployment/docker/storage/docker-compose.local-repositories.yml"
    )
    
    # Combine all files
    local all_files=("${files_to_archive[@]}" "${deployment_files[@]}")
    local archived_count=0
    
    for file in "${all_files[@]}"; do
        local full_path="$PROJECT_ROOT/$file"
        if [[ -f "$full_path" ]]; then
            # Create directory structure in archive
            local archive_path="$ARCHIVE_DIR/$(dirname "$file")"
            mkdir -p "$archive_path"
            cp "$full_path" "$ARCHIVE_DIR/$file"
            archived_count=$((archived_count + 1))
        fi
    done
    
    # Archive entire credential-removal-backup directory if it exists
    if [[ -d "$PROJECT_ROOT/credential-removal-backup" ]]; then
        cp -r "$PROJECT_ROOT/credential-removal-backup" "$ARCHIVE_DIR/"
        archived_count=$((archived_count + 1))
        log_info "Archived credential-removal-backup directory"
    fi
    
    log_success "Archived $archived_count files/directories to $ARCHIVE_DIR"
}

# Count files before cleanup
count_files() {
    local count=$(find "$PROJECT_ROOT" -name "docker-compose*.yml" -not -path "*/docker/*" -not -path "*/archive/*" | wc -l)
    echo $count
}

# Remove obsolete files
remove_obsolete_files() {
    log_info "Removing obsolete Docker compose files..."
    local removed_count=0
    
    # Remove main platform files
    local main_files=(
        "auriel-ai-platform/docker-compose.yml"
        "auriel-ai-platform/docker-compose-with-supabase.yml"
        "auriel-ai-platform/docker-compose-backup.yml"
        "auriel-ai-platform/docker-compose-local.yml"
    )
    
    for file in "${main_files[@]}"; do
        local full_path="$PROJECT_ROOT/$file"
        if [[ -f "$full_path" ]]; then
            rm "$full_path"
            log_success "Removed: $file"
            removed_count=$((removed_count + 1))
        fi
    done
    
    # Remove MCP server file
    if [[ -f "$PROJECT_ROOT/mcp-server/docker-compose.yml" ]]; then
        rm "$PROJECT_ROOT/mcp-server/docker-compose.yml"
        log_success "Removed: mcp-server/docker-compose.yml"
        removed_count=$((removed_count + 1))
    fi
    
    # Remove entire credential-removal-backup directory
    if [[ -d "$PROJECT_ROOT/credential-removal-backup" ]]; then
        rm -rf "$PROJECT_ROOT/credential-removal-backup"
        log_success "Removed: credential-removal-backup/ directory"
        removed_count=$((removed_count + 1))
    fi
    
    # Remove obsolete deployment files
    local deployment_files=(
        "deployment/docker/specialized/docker-compose.elk.yml"
        "deployment/docker/specialized/docker-compose.directus-test.yml"
        "deployment/docker/specialized/docker-compose.edge-functions.yml"
        "deployment/docker/specialized/docker-compose.airgapped.yml"
        "deployment/docker/ml/docker-compose.local-ml.yml"
        "deployment/docker/ml/docker-compose.cloud-free.yml"
        "deployment/docker/core/docker-compose.production.yml"
        "deployment/docker/core/docker-compose.yml"
        "deployment/docker/core/docker-compose.auriel-ai.yml"
        "deployment/docker/storage/docker-compose.minio.yml"
        "deployment/docker/storage/docker-compose.local-repositories.yml"
    )
    
    for file in "${deployment_files[@]}"; do
        local full_path="$PROJECT_ROOT/$file"
        if [[ -f "$full_path" ]]; then
            rm "$full_path"
            log_success "Removed: $file"
            removed_count=$((removed_count + 1))
        fi
    done
    
    # Remove config health checks
    if [[ -f "$PROJECT_ROOT/config/healthchecks/docker-compose.healthchecks.yml" ]]; then
        rm "$PROJECT_ROOT/config/healthchecks/docker-compose.healthchecks.yml"
        log_success "Removed: config/healthchecks/docker-compose.healthchecks.yml"
        removed_count=$((removed_count + 1))
    fi
    
    log_success "Removed $removed_count obsolete files/directories"
}

# Validate unified configuration still works
validate_configuration() {
    log_info "Validating unified Docker configuration..."
    
    cd "$SCRIPT_DIR"
    
    # Test syntax
    if docker-compose --env-file environments/.env.development config --quiet >/dev/null 2>&1; then
        log_success "✓ Unified configuration syntax is valid"
    else
        log_error "✗ Unified configuration has syntax errors"
        return 1
    fi
    
    # Test service definitions
    local services=$(docker-compose --env-file environments/.env.development config --services 2>/dev/null | wc -l)
    if [[ $services -gt 15 ]]; then
        log_success "✓ All expected services are defined ($services services)"
    else
        log_warning "⚠ Only $services services found, expected 15+"
    fi
    
    return 0
}

# Generate cleanup report
generate_report() {
    local report_file="$SCRIPT_DIR/cleanup_report_$TIMESTAMP.txt"
    
    cat > "$report_file" << EOF
Auriel AI Docker Compose Cleanup Report
Generated: $(date)

CLEANUP SUMMARY:
===============
Files Before Cleanup: $files_before
Files After Cleanup: $files_after
Files Removed: $((files_before - files_after))
Archive Location: $ARCHIVE_DIR

REMAINING DOCKER COMPOSE FILES:
==============================
EOF
    
    find "$PROJECT_ROOT" -name "docker-compose*.yml" -not -path "*/archive/*" | while read -r file; do
        echo "✓ ${file#$PROJECT_ROOT/}" >> "$report_file"
    done
    
    cat >> "$report_file" << EOF

ACTIVE CONFIGURATION:
====================
Main File: docker/docker-compose.yml
Development Override: docker/docker-compose.override.yml
Production Override: docker/docker-compose.prod.yml
Environment Template: docker/environments/.env.template
Environment Development: docker/environments/.env.development

DEPLOYMENT COMMANDS:
===================
Start Development: cd docker && ./deploy.sh start
Start Production: cd docker && ./deploy.sh start --env production --profile production
Check Status: cd docker && ./deploy.sh status
View Logs: cd docker && ./deploy.sh logs
Health Check: cd docker && ./deploy.sh health

ROLLBACK INSTRUCTIONS (if needed):
==================================
1. Stop current services: cd docker && ./deploy.sh stop
2. Restore from archive: cp -r $ARCHIVE_DIR/* $PROJECT_ROOT/
3. Use old deployment method with original files

EOF
    
    log_success "Cleanup report saved to: $report_file"
}

# Display summary
show_summary() {
    log_info "========================================"
    log_info "Docker Compose Cleanup Summary"
    log_info "========================================"
    log_success "Files before cleanup: $files_before"
    log_success "Files after cleanup: $files_after"
    log_success "Files removed: $((files_before - files_after))"
    log_success "Archive location: $ARCHIVE_DIR"
    log_info ""
    log_info "Active Configuration:"
    log_info "  • Main: docker/docker-compose.yml"
    log_info "  • Development: docker/docker-compose.override.yml"
    log_info "  • Production: docker/docker-compose.prod.yml"
    log_info ""
    log_info "Quick Start Commands:"
    log_info "  • Start: cd docker && ./deploy.sh start"
    log_info "  • Status: cd docker && ./deploy.sh status"
    log_info "  • Logs: cd docker && ./deploy.sh logs"
    log_info ""
    log_success "Cleanup completed successfully!"
}

# Main execution
main() {
    log_info "Starting Auriel AI Docker Compose Cleanup"
    log_info "=========================================="
    
    cd "$PROJECT_ROOT"
    
    # Count files before cleanup
    files_before=$(count_files)
    log_info "Found $files_before Docker compose files to process"
    
    # Confirm with user
    log_warning "This will remove $files_before obsolete Docker compose files"
    log_info "Files will be safely archived to: $ARCHIVE_DIR"
    read -p "Continue with cleanup? (y/N): " -n 1 -r
    echo
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "Cleanup cancelled by user"
        exit 0
    fi
    
    # Create safety archive
    create_archive
    
    # Remove obsolete files
    remove_obsolete_files
    
    # Count files after cleanup
    files_after=$(count_files)
    
    # Validate configuration
    if ! validate_configuration; then
        log_error "Configuration validation failed!"
        log_error "Files have been archived to: $ARCHIVE_DIR"
        log_error "You may need to restore and investigate"
        exit 1
    fi
    
    # Generate report
    generate_report
    
    # Show summary
    show_summary
    
    log_success "All Docker compose files have been successfully consolidated!"
}

# Run main function
main "$@"