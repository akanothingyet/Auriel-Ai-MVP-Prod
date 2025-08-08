#!/bin/bash
# PostgreSQL Health Check Script for Auriel AI
# Comprehensive health monitoring for production PostgreSQL deployment

set -e

# Configuration
DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_NAME="${POSTGRES_DB:-auriel_ai_db}"
DB_USER="${POSTGRES_USER:-postgres}"
PGBOUNCER_PORT="${PGBOUNCER_PORT:-6432}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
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

# Check if PostgreSQL is running and accepting connections
check_postgres_connectivity() {
    log "Checking PostgreSQL connectivity..."
    
    if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
        success "PostgreSQL is accepting connections"
        return 0
    else
        error "PostgreSQL is not accepting connections"
        return 1
    fi
}

# Check pgBouncer connectivity
check_pgbouncer_connectivity() {
    log "Checking pgBouncer connectivity..."
    
    if pg_isready -h "$DB_HOST" -p "$PGBOUNCER_PORT" -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1; then
        success "pgBouncer is accepting connections"
        return 0
    else
        warning "pgBouncer is not accepting connections"
        return 1
    fi
}

# Check database performance metrics
check_performance_metrics() {
    log "Checking performance metrics..."
    
    # Connection usage
    local conn_usage=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        WITH conn_stats AS (
            SELECT COUNT(*) as current_conn,
                   (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') as max_conn
            FROM pg_stat_activity
            WHERE datname = current_database()
        )
        SELECT ROUND((current_conn::float / max_conn::float) * 100, 1)
        FROM conn_stats;
    " 2>/dev/null | xargs)
    
    if (( $(echo "$conn_usage < 80" | bc -l) )); then
        success "Connection usage: ${conn_usage}% (Good)"
    elif (( $(echo "$conn_usage < 90" | bc -l) )); then
        warning "Connection usage: ${conn_usage}% (High)"
    else
        error "Connection usage: ${conn_usage}% (Critical)"
    fi
    
    # Cache hit ratio
    local cache_hit=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT ROUND(
            CASE 
                WHEN blks_hit + blks_read = 0 THEN 100
                ELSE 100.0 * blks_hit / (blks_hit + blks_read)
            END, 2
        )
        FROM pg_stat_database
        WHERE datname = current_database();
    " 2>/dev/null | xargs)
    
    if (( $(echo "$cache_hit > 95" | bc -l) )); then
        success "Cache hit ratio: ${cache_hit}% (Excellent)"
    elif (( $(echo "$cache_hit > 90" | bc -l) )); then
        warning "Cache hit ratio: ${cache_hit}% (Good)"
    else
        error "Cache hit ratio: ${cache_hit}% (Needs attention)"
    fi
    
    # Active AI systems
    local ai_systems=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*)
        FROM ai_systems_status
        WHERE status = 'active'
        AND last_heartbeat > now() - interval '5 minutes';
    " 2>/dev/null | xargs)
    
    if [ "$ai_systems" -ge 50 ]; then
        success "Active AI systems: $ai_systems (Excellent)"
    elif [ "$ai_systems" -ge 40 ]; then
        warning "Active AI systems: $ai_systems (Good)"
    else
        error "Active AI systems: $ai_systems (Critical - check system health)"
    fi
}

# Check for slow queries
check_slow_queries() {
    log "Checking for slow queries..."
    
    local slow_queries=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*)
        FROM pg_stat_statements
        WHERE mean_time > 1000
        AND query NOT LIKE '%pg_stat_statements%';
    " 2>/dev/null | xargs || echo "0")
    
    if [ "$slow_queries" -eq 0 ]; then
        success "No slow queries detected"
    elif [ "$slow_queries" -le 5 ]; then
        warning "Found $slow_queries slow queries (monitor)"
    else
        error "Found $slow_queries slow queries (needs optimization)"
    fi
}

# Check processing job queue
check_processing_queue() {
    log "Checking processing job queue..."
    
    local pending_jobs=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*)
        FROM processing_jobs
        WHERE status = 'pending'
        AND expires_at > now();
    " 2>/dev/null | xargs || echo "0")
    
    local running_jobs=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*)
        FROM processing_jobs
        WHERE status = 'processing';
    " 2>/dev/null | xargs || echo "0")
    
    if [ "$pending_jobs" -le 50 ]; then
        success "Processing queue healthy: ${pending_jobs} pending, ${running_jobs} running"
    elif [ "$pending_jobs" -le 200 ]; then
        warning "Processing queue busy: ${pending_jobs} pending, ${running_jobs} running"
    else
        error "Processing queue overloaded: ${pending_jobs} pending, ${running_jobs} running"
    fi
}

# Check disk space
check_disk_space() {
    log "Checking disk space..."
    
    local disk_usage=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
    
    if [ "$disk_usage" -lt 70 ]; then
        success "Disk usage: ${disk_usage}% (Good)"
    elif [ "$disk_usage" -lt 85 ]; then
        warning "Disk usage: ${disk_usage}% (Monitor)"
    else
        error "Disk usage: ${disk_usage}% (Critical - cleanup needed)"
    fi
}

# Check required extensions
check_extensions() {
    log "Checking required extensions..."
    
    local extensions=("uuid-ossp" "pg_stat_statements" "pg_trgm" "btree_gin")
    local missing_extensions=()
    
    for ext in "${extensions[@]}"; do
        local exists=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
            SELECT COUNT(*) FROM pg_extension WHERE extname = '$ext';
        " 2>/dev/null | xargs || echo "0")
        
        if [ "$exists" -eq 0 ]; then
            missing_extensions+=("$ext")
        fi
    done
    
    if [ ${#missing_extensions[@]} -eq 0 ]; then
        success "All required extensions are installed"
    else
        error "Missing extensions: ${missing_extensions[*]}"
    fi
}

# Check critical tables
check_critical_tables() {
    log "Checking critical tables..."
    
    local tables=("videos" "video_clips" "ai_analysis_results" "processing_jobs" "ai_systems_status")
    local missing_tables=()
    
    for table in "${tables[@]}"; do
        local exists=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name = '$table';
        " 2>/dev/null | xargs || echo "0")
        
        if [ "$exists" -eq 0 ]; then
            missing_tables+=("$table")
        fi
    done
    
    if [ ${#missing_tables[@]} -eq 0 ]; then
        success "All critical tables exist"
    else
        error "Missing tables: ${missing_tables[*]}"
    fi
}

# Check locks and blocking queries
check_locks() {
    log "Checking for locks and blocking queries..."
    
    local blocked_queries=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "
        SELECT COUNT(*)
        FROM pg_stat_activity
        WHERE wait_event_type = 'Lock'
        AND datname = current_database();
    " 2>/dev/null | xargs || echo "0")
    
    if [ "$blocked_queries" -eq 0 ]; then
        success "No blocked queries"
    else
        warning "Found $blocked_queries blocked queries"
    fi
}

# Generate health report
generate_health_report() {
    log "Generating health report..."
    
    local report_file="/tmp/postgres_health_$(date +%Y%m%d_%H%M%S).json"
    
    cat > "$report_file" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "database": "$DB_NAME",
    "host": "$DB_HOST",
    "checks_performed": [
        "connectivity",
        "performance_metrics",
        "slow_queries",
        "processing_queue",
        "disk_space",
        "extensions",
        "critical_tables",
        "locks"
    ],
    "recommendations": []
}
EOF
    
    success "Health report generated: $report_file"
}

# Main health check function
main() {
    echo -e "${BLUE}╔══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║                    Auriel AI PostgreSQL Health Check            ║${NC}"
    echo -e "${BLUE}╚══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    local exit_code=0
    local checks_passed=0
    local total_checks=8
    
    # Run all health checks
    check_postgres_connectivity && ((checks_passed++)) || exit_code=1
    check_pgbouncer_connectivity && ((checks_passed++)) || true  # Don't fail on pgBouncer
    check_performance_metrics && ((checks_passed++)) || exit_code=1
    check_slow_queries && ((checks_passed++)) || exit_code=1
    check_processing_queue && ((checks_passed++)) || exit_code=1
    check_disk_space && ((checks_passed++)) || exit_code=1
    check_extensions && ((checks_passed++)) || exit_code=1
    check_critical_tables && ((checks_passed++)) || exit_code=1
    check_locks && ((checks_passed++)) || true  # Don't fail on locks
    
    echo ""
    echo -e "${BLUE}╔══════════════════════════════════════════════════════════════════╗${NC}"
    
    if [ $exit_code -eq 0 ] && [ $checks_passed -ge 7 ]; then
        echo -e "${BLUE}║${GREEN}                        HEALTH CHECK PASSED                       ${BLUE}║${NC}"
        echo -e "${BLUE}║${NC}  Database is healthy and ready for production AI workloads      ${BLUE}║${NC}"
    elif [ $checks_passed -ge 5 ]; then
        echo -e "${BLUE}║${YELLOW}                     HEALTH CHECK WARNING                        ${BLUE}║${NC}"
        echo -e "${BLUE}║${NC}  Database is functional but has performance issues              ${BLUE}║${NC}"
        exit_code=1
    else
        echo -e "${BLUE}║${RED}                       HEALTH CHECK FAILED                       ${BLUE}║${NC}"
        echo -e "${BLUE}║${NC}  Database has critical issues that need immediate attention     ${BLUE}║${NC}"
        exit_code=2
    fi
    
    echo -e "${BLUE}║${NC}  Checks passed: $checks_passed/$total_checks                                    ${BLUE}║${NC}"
    echo -e "${BLUE}╚══════════════════════════════════════════════════════════════════╝${NC}"
    
    # Generate report if requested
    if [ "${1:-}" = "--report" ]; then
        generate_health_report
    fi
    
    exit $exit_code
}

# Run health check
main "$@"