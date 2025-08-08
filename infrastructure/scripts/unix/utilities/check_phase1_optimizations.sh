#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
CONTAINER="auriel-postgres"
DB_NAME="auriel_ai_db"
DB_USER="postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
REPORT_FILE="phase1_optimization_report_${TIMESTAMP}.md"

echo -e "${GREEN}=== Auriel AI Phase 1 PostgreSQL Optimization Check ===${NC}"
echo "Timestamp: $(date)"
echo "Container: ${CONTAINER}"
echo "Database: ${DB_NAME}"
echo "Report: ${REPORT_FILE}"
echo

# Start report
cat > "$REPORT_FILE" << EOF
# Auriel AI Phase 1 PostgreSQL Optimization Report
Generated: $(date)
Database: ${DB_NAME}

## Summary
This report shows the current state of Phase 1 PostgreSQL optimizations.

EOF

# Function to execute SQL in Docker
exec_sql() {
    docker exec ${CONTAINER} psql -U ${DB_USER} -d ${DB_NAME} -t -c "$1" 2>/dev/null
}

# Function to check if extension exists
check_extension() {
    local ext=$1
    result=$(exec_sql "SELECT count(*) FROM pg_extension WHERE extname = '${ext}';")
    if [[ $(echo $result | tr -d ' ') -eq 1 ]]; then
        echo -e "${GREEN}✓ Extension ${ext} is installed${NC}"
        echo "- ✓ Extension ${ext} is installed" >> "$REPORT_FILE"
        return 0
    else
        echo -e "${RED}✗ Extension ${ext} is NOT installed${NC}"
        echo "- ✗ Extension ${ext} is NOT installed" >> "$REPORT_FILE"
        return 1
    fi
}

# Function to check if table is partitioned
check_partition() {
    local table=$1
    result=$(exec_sql "SELECT count(*) FROM pg_partitioned_table WHERE partrelid = '${table}'::regclass;")
    if [[ $(echo $result | tr -d ' ') -eq 1 ]]; then
        echo -e "${GREEN}✓ Table ${table} is partitioned${NC}"
        echo "- ✓ Table ${table} is partitioned" >> "$REPORT_FILE"
        return 0
    else
        echo -e "${YELLOW}⚠ Table ${table} is NOT partitioned${NC}"
        echo "- ⚠ Table ${table} is NOT partitioned" >> "$REPORT_FILE"
        return 1
    fi
}

# 1. Check Extensions
echo -e "${BLUE}=== Checking PostgreSQL Extensions ===${NC}"
echo "## PostgreSQL Extensions" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

EXTENSIONS=(
    "uuid-ossp"
    "pg_trgm"
    "btree_gin"
    "btree_gist"
    "bloom"
    "unaccent"
    "fuzzystrmatch"
    "pg_partman"
    "pg_cron"
)

missing_extensions=0
for ext in "${EXTENSIONS[@]}"; do
    if ! check_extension "$ext"; then
        ((missing_extensions++))
    fi
done
echo

# 2. Check Partitioning
echo -e "${BLUE}=== Checking Table Partitioning ===${NC}"
echo "## Table Partitioning" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

# First check if the tables exist
TABLES_TO_PARTITION=(
    "video_analyses"
    "processing_jobs"
    "user_activity_logs"
    "platform_metrics"
    "notification_history"
    "viral_scores"
)

for table in "${TABLES_TO_PARTITION[@]}"; do
    table_exists=$(exec_sql "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_name = '${table}';")
    if [[ $(echo $table_exists | tr -d ' ') -eq 1 ]]; then
        check_partition "$table"
    else
        echo -e "${YELLOW}⚠ Table ${table} does not exist${NC}"
        echo "- ⚠ Table ${table} does not exist" >> "$REPORT_FILE"
    fi
done
echo

# 3. Check Indexes
echo -e "${BLUE}=== Checking Advanced Indexes ===${NC}"
echo "## Advanced Indexes" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

# Check for GIN indexes on JSONB columns
gin_count=$(exec_sql "SELECT count(*) FROM pg_indexes WHERE indexdef LIKE '%USING gin%';")
echo -e "${BLUE}GIN indexes (for JSONB): ${gin_count}${NC}"
echo "- GIN indexes found: ${gin_count}" >> "$REPORT_FILE"

# Check for BRIN indexes
brin_count=$(exec_sql "SELECT count(*) FROM pg_indexes WHERE indexdef LIKE '%USING brin%';")
echo -e "${BLUE}BRIN indexes (for time-series): ${brin_count}${NC}"
echo "- BRIN indexes found: ${brin_count}" >> "$REPORT_FILE"

# Check for partial indexes
partial_count=$(exec_sql "SELECT count(*) FROM pg_indexes WHERE indexdef LIKE '%WHERE%';")
echo -e "${BLUE}Partial indexes: ${partial_count}${NC}"
echo "- Partial indexes found: ${partial_count}" >> "$REPORT_FILE"
echo

# 4. Check Full-Text Search Configuration
echo -e "${BLUE}=== Checking Full-Text Search ===${NC}"
echo "## Full-Text Search" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

fts_config=$(exec_sql "SELECT count(*) FROM pg_ts_config WHERE cfgname = 'auriel_search';")
if [[ $(echo $fts_config | tr -d ' ') -eq 1 ]]; then
    echo -e "${GREEN}✓ Custom FTS configuration 'auriel_search' exists${NC}"
    echo "- ✓ Custom FTS configuration 'auriel_search' exists" >> "$REPORT_FILE"
else
    echo -e "${RED}✗ Custom FTS configuration 'auriel_search' NOT found${NC}"
    echo "- ✗ Custom FTS configuration 'auriel_search' NOT found" >> "$REPORT_FILE"
fi
echo

# 5. Check Current PostgreSQL Settings
echo -e "${BLUE}=== Checking PostgreSQL Configuration ===${NC}"
echo "## PostgreSQL Configuration" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

# Check key performance settings
settings=(
    "shared_buffers"
    "effective_cache_size"
    "maintenance_work_mem"
    "max_connections"
    "max_parallel_workers"
    "wal_compression"
    "effective_io_concurrency"
)

for setting in "${settings[@]}"; do
    value=$(exec_sql "SHOW ${setting};")
    echo -e "${BLUE}${setting}: ${value}${NC}"
    echo "- ${setting}: ${value}" >> "$REPORT_FILE"
done
echo

# 6. Generate optimization scripts if needed
echo -e "${BLUE}=== Generating Optimization Scripts ===${NC}"
echo "## Recommendations" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

if [[ $missing_extensions -gt 0 ]]; then
    echo -e "${YELLOW}Creating script to install missing extensions...${NC}"
    cat > "install_missing_extensions.sql" << 'EXTSQL'
-- Install missing PostgreSQL extensions for Auriel AI
\echo 'Installing missing extensions...'

EXTSQL
    
    for ext in "${EXTENSIONS[@]}"; do
        if ! check_extension "$ext" >/dev/null 2>&1; then
            echo "CREATE EXTENSION IF NOT EXISTS \"${ext}\";" >> "install_missing_extensions.sql"
        fi
    done
    
    echo -e "${GREEN}Created: install_missing_extensions.sql${NC}"
    echo "- Created script: install_missing_extensions.sql" >> "$REPORT_FILE"
fi

# Check if we need to apply other optimizations
if [[ ! -f "sql/partitioning/01_time_series_partitioning.sql" ]]; then
    echo -e "${YELLOW}⚠ Partitioning SQL files not found. These may need to be created.${NC}"
    echo "- ⚠ Partitioning SQL files not found" >> "$REPORT_FILE"
fi

# Final summary
echo
echo -e "${GREEN}=== Summary ===${NC}"
echo "## Summary" >> "$REPORT_FILE"
echo >> "$REPORT_FILE"

if [[ $missing_extensions -eq 0 ]]; then
    echo -e "${GREEN}✓ All required extensions are installed${NC}"
    echo "- ✓ All required extensions are installed" >> "$REPORT_FILE"
else
    echo -e "${RED}✗ ${missing_extensions} extensions need to be installed${NC}"
    echo "- ✗ ${missing_extensions} extensions need to be installed" >> "$REPORT_FILE"
fi

echo
echo -e "${BLUE}Report saved to: ${REPORT_FILE}${NC}"
echo

# Provide next steps
echo -e "${YELLOW}=== Next Steps ===${NC}"
if [[ $missing_extensions -gt 0 ]]; then
    echo "1. Install missing extensions:"
    echo "   docker exec ${CONTAINER} psql -U ${DB_USER} -d ${DB_NAME} -f /install_missing_extensions.sql"
fi
echo "2. Apply partitioning if tables exist"
echo "3. Create advanced indexes"
echo "4. Configure full-text search"
echo "5. Update PostgreSQL configuration for optimal performance"