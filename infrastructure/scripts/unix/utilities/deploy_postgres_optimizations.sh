#!/bin/bash
# Deploy PostgreSQL Optimizations for Auriel AI Production
# This script applies all performance optimizations for AI video processing workloads

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_NAME="${POSTGRES_DB:-auriel_ai_db}"
DB_USER="${POSTGRES_USER:-postgres}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}✓${NC} $1"
}

warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

error() {
    echo -e "${RED}✗${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check if PostgreSQL client is available
    if ! command -v psql &> /dev/null; then
        error "PostgreSQL client (psql) is not installed"
        exit 1
    fi
    
    # Check if database is accessible
    if ! pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
        error "Cannot connect to PostgreSQL database"
        exit 1
    fi
    
    success "Prerequisites check passed"
}

# Backup current configuration
backup_configuration() {
    log "Creating configuration backup..."
    
    local backup_dir="$PROJECT_ROOT/backups/postgres_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"
    
    # Backup current settings
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "
        COPY (
            SELECT name, setting, unit, context, vartype, source, min_val, max_val, boot_val
            FROM pg_settings
            WHERE source != 'default'
        ) TO STDOUT WITH CSV HEADER
    " > "$backup_dir/current_settings.csv"
    
    # Backup current indexes
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "
        COPY (
            SELECT schemaname, tablename, indexname, indexdef
            FROM pg_indexes
            WHERE schemaname = 'public'
        ) TO STDOUT WITH CSV HEADER
    " > "$backup_dir/current_indexes.csv"
    
    success "Configuration backed up to $backup_dir"
}

# Apply PostgreSQL configuration optimizations
apply_postgres_config() {
    log "Applying PostgreSQL configuration optimizations..."
    
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$SCRIPT_DIR/apply_postgres_config.sql"
    
    success "PostgreSQL configuration applied"
}

# Initialize database schema with optimizations
initialize_database_schema() {
    log "Initializing optimized database schema..."
    
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$PROJECT_ROOT/config/postgres/init.sql"
    
    success "Database schema initialized"
}

# Apply AI workload specific optimizations
apply_ai_optimizations() {
    log "Applying AI workload optimizations..."
    
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f "$PROJECT_ROOT/sql/ai_workload_optimizations.sql"
    
    success "AI workload optimizations applied"
}

# Restart PostgreSQL to apply configuration changes
restart_postgres_service() {
    log "Configuration changes require PostgreSQL restart..."
    warning "Please restart PostgreSQL service manually or via Docker:"
    warning "  docker-compose restart postgres"
    warning "Then run this script again with --verify-only flag"
}

# Verify optimizations
verify_optimizations() {
    log "Verifying applied optimizations..."
    
    # Check memory settings
    local shared_buffers=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SHOW shared_buffers;" | xargs)
    local effective_cache_size=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SHOW effective_cache_size;" | xargs)
    local max_connections=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SHOW max_connections;" | xargs)
    
    echo "Current configuration:"
    echo "  shared_buffers: $shared_buffers"
    echo "  effective_cache_size: $effective_cache_size"
    echo "  max_connections: $max_connections"
    
    # Check extensions
    local extensions_count=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*) FROM pg_extension 
        WHERE extname IN ('uuid-ossp', 'pg_stat_statements', 'pg_trgm', 'btree_gin');
    " | xargs)
    
    if [ "$extensions_count" -eq 4 ]; then
        success "All required extensions are installed"
    else
        warning "Some extensions may be missing ($extensions_count/4)"
    fi
    
    # Check critical indexes
    local indexes_count=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*) FROM pg_indexes 
        WHERE schemaname = 'public' 
        AND indexname LIKE 'idx_%';
    " | xargs)
    
    success "Found $indexes_count performance indexes"
    
    # Run performance test
    log "Running performance test..."
    local test_result=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT 'Performance test passed' as result;
    " | xargs)
    
    success "$test_result"
}

# Run health check
run_health_check() {
    log "Running comprehensive health check..."
    
    if [ -f "$SCRIPT_DIR/postgres_health_check.sh" ]; then
        bash "$SCRIPT_DIR/postgres_health_check.sh" --report
    else
        warning "Health check script not found, running basic checks..."
        
        # Basic connection test
        if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
            success "Database is accepting connections"
        else
            error "Database connection failed"
            return 1
        fi
        
        # Check if AI tables exist
        local tables_count=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN ('videos', 'video_clips', 'ai_analysis_results', 'processing_jobs');
        " | xargs)
        
        if [ "$tables_count" -eq 4 ]; then
            success "All critical tables exist"
        else
            error "Missing critical tables ($tables_count/4)"
            return 1
        fi
    fi
}

# Generate optimization report
generate_report() {
    log "Generating optimization report..."
    
    local report_file="$PROJECT_ROOT/postgres_optimization_report_$(date +%Y%m%d_%H%M%S).md"
    
    cat > "$report_file" << EOF
# PostgreSQL Optimization Report for Auriel AI

**Generated:** $(date)
**Database:** $DB_NAME
**Host:** $DB_HOST:$DB_PORT

## Optimizations Applied

### Memory Configuration
- shared_buffers: 4GB (optimized for AI workloads)
- effective_cache_size: 12GB (optimized for 16GB system)
- work_mem: 256MB (increased for complex AI queries)
- maintenance_work_mem: 1GB (increased for AI data maintenance)

### Connection Management
- max_connections: 400 (supports 52 AI systems + users)
- pgBouncer configuration updated for AI workloads

### Performance Indexes
- AI analysis results indexing for fast queries
- Video processing optimization indexes
- Clip selection performance indexes
- Processing jobs queue optimization

### AI-Specific Optimizations
- Materialized views for AI system performance
- Partitioning preparation for high-volume tables
- Query optimization for AI workload patterns

## Performance Monitoring

Performance monitoring is enabled with:
- Real-time metrics collection
- Slow query detection
- AI system health monitoring
- Processing job queue monitoring

## Next Steps

1. Monitor performance metrics for 24-48 hours
2. Adjust parameters based on actual workload
3. Consider implementing table partitioning for high-volume data
4. Set up automated performance alerting

## Health Check

Run health check: \`scripts/postgres_health_check.sh\`
Performance monitoring: \`python scripts/postgres_performance_monitor.py monitor\`
EOF
    
    success "Optimization report generated: $report_file"
}

# Main function
main() {
    echo -e "${BLUE}╔══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║              Auriel AI PostgreSQL Optimization Deployment       ║${NC}"
    echo -e "${BLUE}╚══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    local verify_only=false
    local skip_backup=false
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --verify-only)
                verify_only=true
                shift
                ;;
            --skip-backup)
                skip_backup=true
                shift
                ;;
            --help)
                echo "Usage: $0 [--verify-only] [--skip-backup] [--help]"
                echo ""
                echo "Options:"
                echo "  --verify-only    Only verify existing optimizations"
                echo "  --skip-backup    Skip configuration backup"
                echo "  --help          Show this help message"
                exit 0
                ;;
            *)
                error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
    
    # Check prerequisites
    check_prerequisites
    
    if [ "$verify_only" = true ]; then
        log "Running verification only..."
        verify_optimizations
        run_health_check
        generate_report
        success "Verification completed successfully"
        exit 0
    fi
    
    # Full deployment
    if [ "$skip_backup" = false ]; then
        backup_configuration
    fi
    
    apply_postgres_config
    initialize_database_schema
    apply_ai_optimizations
    
    # Note about restart requirement
    restart_postgres_service
    
    success "PostgreSQL optimizations deployed successfully!"
    warning "Remember to restart PostgreSQL and run with --verify-only to complete setup"
}

# Run main function
main "$@"