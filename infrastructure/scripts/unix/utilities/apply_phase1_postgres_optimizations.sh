#!/bin/bash

# Auriel AI - Phase 1 PostgreSQL Optimization Script
# This script checks and applies PostgreSQL optimizations for the running database
# Author: Auriel AI Team
# Date: $(date +"%Y-%m-%d")

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
DB_HOST="${POSTGRES_HOST:-localhost}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_NAME="${POSTGRES_DB:-auriel_ai_db}"
DB_USER="${POSTGRES_USER:-${MINIO_ROOT_USER}}"
DB_PASSWORD="${POSTGRES_PASSWORD:-${MINIO_ROOT_PASSWORD}}"

# pgBouncer configuration
PGBOUNCER_PORT="${PGBOUNCER_PORT:-6432}"
PGBOUNCER_CONFIG_DIR="${PGBOUNCER_CONFIG_DIR:-/etc/pgbouncer}"

# Log file
LOG_FILE="phase1_optimizations_$(date +%Y%m%d_%H%M%S).log"

# Function to log messages
log() {
    echo -e "$1" | tee -a "$LOG_FILE"
}

# Function to execute SQL and capture output
execute_sql() {
    local sql="$1"
    local description="$2"
    
    log "${BLUE}Executing: ${description}${NC}"
    
    PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "$sql" 2>&1 | tee -a "$LOG_FILE"
    
    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        log "${GREEN}✓ Success: ${description}${NC}"
        return 0
    else
        log "${RED}✗ Failed: ${description}${NC}"
        return 1
    fi
}

# Function to execute SQL file
execute_sql_file() {
    local file="$1"
    local description="$2"
    
    if [ ! -f "$file" ]; then
        log "${YELLOW}⚠ Warning: File not found - $file${NC}"
        return 1
    fi
    
    log "${BLUE}Executing SQL file: ${description}${NC}"
    
    PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f "$file" 2>&1 | tee -a "$LOG_FILE"
    
    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        log "${GREEN}✓ Success: ${description}${NC}"
        return 0
    else
        log "${RED}✗ Failed: ${description}${NC}"
        return 1
    fi
}

# Function to check if extension exists
check_extension() {
    local extension="$1"
    local result=$(PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_extension WHERE extname='$extension'")
    
    if [ "$result" = "1" ]; then
        return 0
    else
        return 1
    fi
}

# Function to check if table is partitioned
check_partitioned_table() {
    local table="$1"
    local result=$(PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_class WHERE relname='$table' AND relkind='p'")
    
    if [ "$result" = "1" ]; then
        return 0
    else
        return 1
    fi
}

# Function to check PostgreSQL configuration
check_postgres_config() {
    log "\n${BLUE}=== Checking PostgreSQL Configuration ===${NC}"
    
    # Check current settings
    execute_sql "SHOW shared_buffers;" "Current shared_buffers"
    execute_sql "SHOW effective_cache_size;" "Current effective_cache_size"
    execute_sql "SHOW max_connections;" "Current max_connections"
    execute_sql "SHOW work_mem;" "Current work_mem"
    execute_sql "SHOW maintenance_work_mem;" "Current maintenance_work_mem"
    execute_sql "SHOW max_parallel_workers;" "Current max_parallel_workers"
}

# Function to check pgBouncer status
check_pgbouncer() {
    log "\n${BLUE}=== Checking pgBouncer Status ===${NC}"
    
    # Check if pgBouncer is running
    if command -v pgbouncer &> /dev/null; then
        if pgrep -x "pgbouncer" > /dev/null; then
            log "${GREEN}✓ pgBouncer is running${NC}"
            
            # Try to connect to pgBouncer admin database
            PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $PGBOUNCER_PORT -U $DB_USER -d pgbouncer -c "SHOW POOLS;" 2>&1 | tee -a "$LOG_FILE" || true
        else
            log "${YELLOW}⚠ pgBouncer is installed but not running${NC}"
        fi
    else
        log "${YELLOW}⚠ pgBouncer is not installed${NC}"
    fi
}

# Main execution
log "${GREEN}=== Auriel AI Phase 1 PostgreSQL Optimization Check ===${NC}"
log "Timestamp: $(date)"
log "Database: $DB_NAME on $DB_HOST:$DB_PORT"
log "User: $DB_USER"
log "Log file: $LOG_FILE"

# Step 1: Check database connectivity
log "\n${BLUE}=== Step 1: Checking Database Connectivity ===${NC}"
if execute_sql "SELECT version();" "PostgreSQL version check"; then
    log "${GREEN}✓ Database connection successful${NC}"
else
    log "${RED}✗ Cannot connect to database. Exiting.${NC}"
    exit 1
fi

# Step 2: Check existing extensions
log "\n${BLUE}=== Step 2: Checking Required Extensions ===${NC}"

extensions=("uuid-ossp" "pg_trgm" "btree_gin" "btree_gist" "bloom" "unaccent" "fuzzystrmatch")
missing_extensions=()

for ext in "${extensions[@]}"; do
    if check_extension "$ext"; then
        log "${GREEN}✓ Extension '$ext' is installed${NC}"
    else
        log "${YELLOW}⚠ Extension '$ext' is not installed${NC}"
        missing_extensions+=("$ext")
    fi
done

# Special check for pg_partman (required for partitioning)
if check_extension "pg_partman"; then
    log "${GREEN}✓ Extension 'pg_partman' is installed${NC}"
else
    log "${YELLOW}⚠ Extension 'pg_partman' is not installed - required for time-series partitioning${NC}"
    missing_extensions+=("pg_partman")
fi

# Special check for pg_cron (required for scheduled maintenance)
if check_extension "pg_cron"; then
    log "${GREEN}✓ Extension 'pg_cron' is installed${NC}"
else
    log "${YELLOW}⚠ Extension 'pg_cron' is not installed - required for scheduled maintenance${NC}"
    missing_extensions+=("pg_cron")
fi

# Step 3: Check partitioning status
log "\n${BLUE}=== Step 3: Checking Table Partitioning Status ===${NC}"

partitioned_tables=("system_metrics" "jobs" "clip_performance" "user_activity_logs" "api_request_logs" "video_analytics_events")
tables_to_partition=()

for table in "${partitioned_tables[@]}"; do
    if check_partitioned_table "$table"; then
        log "${GREEN}✓ Table '$table' is partitioned${NC}"
    else
        log "${YELLOW}⚠ Table '$table' is not partitioned${NC}"
        tables_to_partition+=("$table")
    fi
done

# Step 4: Check indexing status
log "\n${BLUE}=== Step 4: Checking Advanced Indexes ===${NC}"

# Check for some key indexes
key_indexes=(
    "idx_video_clips_status_created"
    "idx_video_clips_metadata_gin"
    "idx_pattern_library_type_confidence"
    "idx_videos_search_gin"
)

for idx in "${key_indexes[@]}"; do
    result=$(PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_indexes WHERE indexname='$idx'")
    if [ "$result" = "1" ]; then
        log "${GREEN}✓ Index '$idx' exists${NC}"
    else
        log "${YELLOW}⚠ Index '$idx' is missing${NC}"
    fi
done

# Step 5: Check full-text search configuration
log "\n${BLUE}=== Step 5: Checking Full-Text Search Configuration ===${NC}"

# Check for custom text search configuration
result=$(PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_ts_config WHERE cfgname='video_search'")
if [ "$result" = "1" ]; then
    log "${GREEN}✓ Custom text search configuration 'video_search' exists${NC}"
else
    log "${YELLOW}⚠ Custom text search configuration 'video_search' is missing${NC}"
fi

# Step 6: Check PostgreSQL configuration
check_postgres_config

# Step 7: Check pgBouncer
check_pgbouncer

# Step 8: Generate optimization report
log "\n${BLUE}=== Optimization Summary ===${NC}"

if [ ${#missing_extensions[@]} -eq 0 ] && [ ${#tables_to_partition[@]} -eq 0 ]; then
    log "${GREEN}✓ All Phase 1 optimizations are already applied!${NC}"
else
    log "${YELLOW}⚠ The following optimizations need to be applied:${NC}"
    
    if [ ${#missing_extensions[@]} -gt 0 ]; then
        log "\n${YELLOW}Missing Extensions:${NC}"
        for ext in "${missing_extensions[@]}"; do
            log "  - $ext"
        done
    fi
    
    if [ ${#tables_to_partition[@]} -gt 0 ]; then
        log "\n${YELLOW}Tables requiring partitioning:${NC}"
        for table in "${tables_to_partition[@]}"; do
            log "  - $table"
        done
    fi
fi

# Step 9: Create optimization script
log "\n${BLUE}=== Creating Optimization Apply Script ===${NC}"

cat > apply_missing_optimizations.sql << EOF
-- Auriel AI Phase 1 PostgreSQL Optimizations
-- Generated on $(date)
-- This script applies missing optimizations

BEGIN;

-- Install missing extensions
EOF

for ext in "${missing_extensions[@]}"; do
    echo "CREATE EXTENSION IF NOT EXISTS \"$ext\";" >> apply_missing_optimizations.sql
done

cat >> apply_missing_optimizations.sql << EOF

-- Apply partitioning if pg_partman is available
DO \$\$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_partman') THEN
        RAISE NOTICE 'pg_partman is available, partitioning can be applied';
        -- Note: Full partitioning script should be run separately
    ELSE
        RAISE WARNING 'pg_partman is not available, skipping partitioning';
    END IF;
END \$\$;

-- Apply advanced indexing if not exists
EOF

# Add missing indexes
for idx in "${key_indexes[@]}"; do
    result=$(PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_indexes WHERE indexname='$idx'")
    if [ "$result" != "1" ]; then
        echo "-- Index $idx will be created by indexing script" >> apply_missing_optimizations.sql
    fi
done

echo "COMMIT;" >> apply_missing_optimizations.sql

log "${GREEN}✓ Created apply_missing_optimizations.sql${NC}"

# Step 10: Provide recommendations
log "\n${BLUE}=== Recommendations ===${NC}"

log "\n1. To apply missing extensions, run:"
log "   ${YELLOW}psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f apply_missing_optimizations.sql${NC}"

if [ ${#tables_to_partition[@]} -gt 0 ]; then
    log "\n2. To apply partitioning, run:"
    log "   ${YELLOW}psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f sql/partitioning/01_time_series_partitioning.sql${NC}"
fi

log "\n3. To apply advanced indexing, run:"
log "   ${YELLOW}psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f sql/indexing/02_advanced_indexing.sql${NC}"

log "\n4. To apply full-text search, run:"
log "   ${YELLOW}psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f sql/search/03_full_text_search.sql${NC}"

log "\n5. To apply PostgreSQL configuration optimizations:"
log "   ${YELLOW}sudo cp config/postgres/postgresql.conf /etc/postgresql/\$(pg_version)/main/${NC}"
log "   ${YELLOW}sudo systemctl reload postgresql${NC}"

log "\n6. To set up pgBouncer:"
log "   ${YELLOW}sudo cp config/pgbouncer/pgbouncer.ini $PGBOUNCER_CONFIG_DIR/${NC}"
log "   ${YELLOW}sudo cp config/pgbouncer/userlist.txt $PGBOUNCER_CONFIG_DIR/${NC}"
log "   ${YELLOW}sudo systemctl start pgbouncer${NC}"

log "\n${GREEN}=== Optimization check complete ===${NC}"
log "Full log saved to: $LOG_FILE"

# Create a summary file
cat > optimization_summary.txt << EOF
Auriel AI Phase 1 PostgreSQL Optimization Summary
Generated: $(date)

Missing Extensions: ${#missing_extensions[@]}
Tables to Partition: ${#tables_to_partition[@]}

Next Steps:
1. Review the recommendations above
2. Apply optimizations in a maintenance window
3. Monitor performance after applying optimizations

For detailed information, see: $LOG_FILE
EOF

log "\n${GREEN}Summary saved to: optimization_summary.txt${NC}"