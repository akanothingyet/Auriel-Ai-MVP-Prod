#!/bin/bash

# Auriel AI - Docker PostgreSQL Optimization Script
# This script checks and applies PostgreSQL optimizations for Docker deployments
# Author: Auriel AI Team
# Date: $(date +"%Y-%m-%d")

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Docker container names
POSTGRES_CONTAINER="${POSTGRES_CONTAINER:-auriel-postgres}"
PGBOUNCER_CONTAINER="${PGBOUNCER_CONTAINER:-auriel-pgbouncer}"

# Database configuration
DB_NAME="${POSTGRES_DB:-auriel_ai_db}"
DB_USER="${POSTGRES_USER:-${MINIO_ROOT_USER}}"
DB_PASSWORD="${POSTGRES_PASSWORD:-${MINIO_ROOT_PASSWORD}}"

# Log file
LOG_FILE="docker_phase1_optimizations_$(date +%Y%m%d_%H%M%S).log"

# Function to log messages
log() {
    echo -e "$1" | tee -a "$LOG_FILE"
}

# Function to execute SQL in Docker container
docker_exec_sql() {
    local sql="$1"
    local description="$2"
    
    log "${BLUE}Executing in Docker: ${description}${NC}"
    
    docker exec -e PGPASSWORD=$DB_PASSWORD $POSTGRES_CONTAINER \
        psql -U $DB_USER -d $DB_NAME -c "$sql" 2>&1 | tee -a "$LOG_FILE"
    
    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        log "${GREEN}✓ Success: ${description}${NC}"
        return 0
    else
        log "${RED}✗ Failed: ${description}${NC}"
        return 1
    fi
}

# Function to execute SQL file in Docker container
docker_exec_sql_file() {
    local file="$1"
    local description="$2"
    
    if [ ! -f "$file" ]; then
        log "${YELLOW}⚠ Warning: File not found - $file${NC}"
        return 1
    fi
    
    log "${BLUE}Executing SQL file in Docker: ${description}${NC}"
    
    # Copy file to container and execute
    docker cp "$file" $POSTGRES_CONTAINER:/tmp/temp_sql_file.sql
    docker exec -e PGPASSWORD=$DB_PASSWORD $POSTGRES_CONTAINER \
        psql -U $DB_USER -d $DB_NAME -f /tmp/temp_sql_file.sql 2>&1 | tee -a "$LOG_FILE"
    
    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        log "${GREEN}✓ Success: ${description}${NC}"
        docker exec $POSTGRES_CONTAINER rm /tmp/temp_sql_file.sql
        return 0
    else
        log "${RED}✗ Failed: ${description}${NC}"
        return 1
    fi
}

# Main execution
log "${GREEN}=== Auriel AI Docker PostgreSQL Optimization Check ===${NC}"
log "Timestamp: $(date)"
log "PostgreSQL Container: $POSTGRES_CONTAINER"
log "Database: $DB_NAME"
log "Log file: $LOG_FILE"

# Step 1: Check if PostgreSQL container is running
log "\n${BLUE}=== Step 1: Checking Docker Containers ===${NC}"

if docker ps | grep -q $POSTGRES_CONTAINER; then
    log "${GREEN}✓ PostgreSQL container '$POSTGRES_CONTAINER' is running${NC}"
else
    log "${RED}✗ PostgreSQL container '$POSTGRES_CONTAINER' is not running${NC}"
    log "Start the container with: docker-compose up -d postgres"
    exit 1
fi

# Check pgBouncer container
if docker ps | grep -q $PGBOUNCER_CONTAINER; then
    log "${GREEN}✓ pgBouncer container '$PGBOUNCER_CONTAINER' is running${NC}"
else
    log "${YELLOW}⚠ pgBouncer container '$PGBOUNCER_CONTAINER' is not running${NC}"
fi

# Step 2: Check database connectivity
log "\n${BLUE}=== Step 2: Checking Database Connectivity ===${NC}"
if docker_exec_sql "SELECT version();" "PostgreSQL version check"; then
    log "${GREEN}✓ Database connection successful${NC}"
else
    log "${RED}✗ Cannot connect to database. Exiting.${NC}"
    exit 1
fi

# Step 3: Apply optimizations
log "\n${BLUE}=== Step 3: Applying Phase 1 Optimizations ===${NC}"

# Create a comprehensive optimization script
cat > docker_apply_optimizations.sql << 'EOF'
-- Auriel AI Docker PostgreSQL Phase 1 Optimizations
BEGIN;

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS btree_gin;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS bloom;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;

-- Note: pg_partman and pg_cron may require superuser privileges
-- and additional container configuration

COMMIT;
EOF

# Apply the optimization script
docker_exec_sql_file "docker_apply_optimizations.sql" "Basic extensions"

# Step 4: Apply optimization SQL files if they exist
log "\n${BLUE}=== Step 4: Applying Optimization SQL Files ===${NC}"

# Check and apply partitioning
if [ -f "sql/partitioning/01_time_series_partitioning.sql" ]; then
    log "${YELLOW}Note: Partitioning requires pg_partman extension${NC}"
    read -p "Apply partitioning optimizations? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker_exec_sql_file "sql/partitioning/01_time_series_partitioning.sql" "Time-series partitioning"
    fi
fi

# Check and apply indexing
if [ -f "sql/indexing/02_advanced_indexing.sql" ]; then
    read -p "Apply advanced indexing? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker_exec_sql_file "sql/indexing/02_advanced_indexing.sql" "Advanced indexing"
    fi
fi

# Check and apply full-text search
if [ -f "sql/search/03_full_text_search.sql" ]; then
    read -p "Apply full-text search configuration? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker_exec_sql_file "sql/search/03_full_text_search.sql" "Full-text search"
    fi
fi

# Step 5: Update PostgreSQL configuration in container
log "\n${BLUE}=== Step 5: PostgreSQL Configuration ===${NC}"

# Check current configuration
docker_exec_sql "SHOW shared_buffers;" "Current shared_buffers"
docker_exec_sql "SHOW effective_cache_size;" "Current effective_cache_size"
docker_exec_sql "SHOW work_mem;" "Current work_mem"

# Create optimized postgresql.conf for Docker
cat > docker_postgresql_optimized.conf << 'EOF'
# Optimized PostgreSQL configuration for Docker
# Based on config/postgres/postgresql.conf

# Memory (adjusted for Docker containers)
shared_buffers = 1GB
effective_cache_size = 3GB
work_mem = 25MB
maintenance_work_mem = 256MB

# Connections
max_connections = 100

# Write performance
synchronous_commit = off
checkpoint_completion_target = 0.9
wal_buffers = 16MB

# Query optimization
random_page_cost = 1.1
effective_io_concurrency = 200

# Parallel execution
max_parallel_workers_per_gather = 2
max_parallel_workers = 4

# Logging
log_statement = 'ddl'
log_duration = off
log_lock_waits = on
log_temp_files = 0

# Statistics
track_activities = on
track_counts = on
track_io_timing = on

# Autovacuum
autovacuum = on
autovacuum_max_workers = 3
autovacuum_naptime = 30s
EOF

log "${GREEN}✓ Created optimized PostgreSQL configuration for Docker${NC}"
log "To apply: docker cp docker_postgresql_optimized.conf $POSTGRES_CONTAINER:/var/lib/postgresql/data/postgresql.conf"
log "Then restart: docker-compose restart postgres"

# Step 6: pgBouncer setup for Docker
log "\n${BLUE}=== Step 6: pgBouncer Configuration ===${NC}"

if [ -f "config/pgbouncer/pgbouncer.ini" ]; then
    log "${GREEN}✓ pgBouncer configuration found${NC}"
    
    # Create docker-compose override for pgBouncer
    cat > docker-compose.pgbouncer.yml << 'EOF'
version: '3.8'

services:
  pgbouncer:
    image: pgbouncer/pgbouncer:latest
    container_name: auriel-pgbouncer
    ports:
      - "6432:6432"
    environment:
      DATABASES_HOST: postgres
      DATABASES_PORT: 5432
      DATABASES_USER: ${MINIO_ROOT_USER}
      DATABASES_PASSWORD: ${POSTGRES_PASSWORD:-${MINIO_ROOT_PASSWORD}}
      DATABASES_DBNAME: auriel_ai_db
      POOL_MODE: transaction
      MAX_CLIENT_CONN: 1000
      DEFAULT_POOL_SIZE: 25
    volumes:
      - ./config/pgbouncer/pgbouncer.ini:/etc/pgbouncer/pgbouncer.ini:ro
      - ./config/pgbouncer/userlist.txt:/etc/pgbouncer/userlist.txt:ro
    networks:
      - auriel-network
    depends_on:
      - postgres
EOF
    
    log "${GREEN}✓ Created docker-compose.pgbouncer.yml${NC}"
    log "To start pgBouncer: docker-compose -f docker-compose.yml -f docker-compose.pgbouncer.yml up -d pgbouncer"
fi

# Step 7: Generate optimization report
log "\n${BLUE}=== Step 7: Optimization Summary ===${NC}"

# Check what's been applied
log "\nChecking applied optimizations:"

# Check extensions
extensions=("uuid-ossp" "pg_trgm" "btree_gin" "btree_gist" "bloom")
for ext in "${extensions[@]}"; do
    result=$(docker exec -e PGPASSWORD=$DB_PASSWORD $POSTGRES_CONTAINER \
        psql -U $DB_USER -d $DB_NAME -tAc "SELECT 1 FROM pg_extension WHERE extname='$ext'" 2>/dev/null || echo "0")
    
    if [ "$result" = "1" ]; then
        log "${GREEN}✓ Extension '$ext' is installed${NC}"
    else
        log "${YELLOW}⚠ Extension '$ext' is not installed${NC}"
    fi
done

# Create summary
cat > docker_optimization_summary.txt << EOF
Auriel AI Docker PostgreSQL Optimization Summary
Generated: $(date)

Container: $POSTGRES_CONTAINER
Database: $DB_NAME

Applied Optimizations:
- Basic PostgreSQL extensions
- Configuration file generated (docker_postgresql_optimized.conf)
- pgBouncer compose file created (docker-compose.pgbouncer.yml)

Next Steps:
1. Apply PostgreSQL configuration:
   docker cp docker_postgresql_optimized.conf $POSTGRES_CONTAINER:/var/lib/postgresql/data/postgresql.conf
   docker-compose restart postgres

2. Start pgBouncer:
   docker-compose -f docker-compose.yml -f docker-compose.pgbouncer.yml up -d pgbouncer

3. Apply advanced optimizations (if not already done):
   - Partitioning: sql/partitioning/01_time_series_partitioning.sql
   - Indexing: sql/indexing/02_advanced_indexing.sql
   - Full-text search: sql/search/03_full_text_search.sql

4. Monitor performance:
   docker exec $POSTGRES_CONTAINER pg_stat_statements

For detailed log, see: $LOG_FILE
EOF

log "\n${GREEN}=== Optimization complete ===${NC}"
log "Summary saved to: docker_optimization_summary.txt"

# Cleanup
rm -f docker_apply_optimizations.sql

log "\n${BLUE}Quick commands for monitoring:${NC}"
log "Check connections: docker exec $POSTGRES_CONTAINER psql -U $DB_USER -d $DB_NAME -c 'SELECT count(*) FROM pg_stat_activity;'"
log "Check cache hit ratio: docker exec $POSTGRES_CONTAINER psql -U $DB_USER -d $DB_NAME -c 'SELECT sum(blks_hit)*100/sum(blks_hit+blks_read) as cache_hit_ratio FROM pg_stat_database;'"
log "Check slow queries: docker exec $POSTGRES_CONTAINER psql -U $DB_USER -d $DB_NAME -c 'SELECT query, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 5;'"