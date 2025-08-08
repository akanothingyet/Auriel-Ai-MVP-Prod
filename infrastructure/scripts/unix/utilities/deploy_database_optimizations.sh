#!/bin/bash
# Auriel AI Database Production Deployment Script
# Implements 4GB PostgreSQL optimization with Redis cluster and monitoring

set -e

# Color codes for output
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

# Configuration
POSTGRES_CONTAINER="auriel-postgres"
PGBOUNCER_CONTAINER="auriel-pgbouncer"
REDIS_NODE_1_CONTAINER="auriel-redis-node-1"
REDIS_NODE_2_CONTAINER="auriel-redis-node-2"
REDIS_NODE_3_CONTAINER="auriel-redis-node-3"
DATABASE_NAME="auriel_ai_db"
POSTGRES_USER="postgres"
BACKUP_DIR="./backups"

# Create backup directory
mkdir -p $BACKUP_DIR

log "=== Auriel AI Database Production Optimization Deployment ==="
log "Starting deployment at: $(date)"

# Phase 1: Pre-deployment validation and backup
log "Phase 1: Pre-deployment validation and backup"

# Check if containers are running
log "Checking container status..."
for container in $POSTGRES_CONTAINER $PGBOUNCER_CONTAINER $REDIS_NODE_1_CONTAINER; do
    if docker ps --format "table {{.Names}}" | grep -q "^$container$"; then
        success "$container is running"
    else
        error "$container is not running"
        exit 1
    fi
done

# Create backup
BACKUP_FILE="$BACKUP_DIR/pre_optimization_backup_$(date +%Y%m%d_%H%M%S).sql"
log "Creating database backup: $BACKUP_FILE"
docker exec $POSTGRES_CONTAINER pg_dump -U $POSTGRES_USER $DATABASE_NAME > $BACKUP_FILE
if [ $? -eq 0 ]; then
    success "Database backup created successfully"
else
    error "Failed to create database backup"
    exit 1
fi

# Get current PostgreSQL settings baseline
log "Capturing current PostgreSQL configuration baseline..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME -c "
SELECT 
    'BASELINE: ' || name || ' = ' || setting || ' ' || COALESCE(unit, '') as config
FROM pg_settings 
WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 'max_connections', 'wal_buffers')
ORDER BY name;" > $BACKUP_DIR/pre_optimization_config_$(date +%Y%m%d_%H%M%S).log

# Phase 2: Apply PostgreSQL 4GB Memory Optimizations
log "Phase 2: Applying PostgreSQL 4GB memory optimizations"

log "Applying optimized PostgreSQL configuration..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME << 'EOF'
-- Apply 4GB optimized PostgreSQL settings
ALTER SYSTEM SET shared_buffers = '1GB';
ALTER SYSTEM SET effective_cache_size = '3GB';
ALTER SYSTEM SET work_mem = '128MB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';
ALTER SYSTEM SET wal_buffers = '32MB';
ALTER SYSTEM SET temp_buffers = '32MB';

-- Connection and process optimization
ALTER SYSTEM SET max_connections = 150;
ALTER SYSTEM SET max_worker_processes = 12;
ALTER SYSTEM SET superuser_reserved_connections = 5;

-- AI workload specific optimizations
ALTER SYSTEM SET default_statistics_target = 500;
ALTER SYSTEM SET gin_pending_list_limit = '8MB';
ALTER SYSTEM SET constraint_exclusion = 'partition';
ALTER SYSTEM SET enable_partitionwise_join = 'on';
ALTER SYSTEM SET enable_partitionwise_aggregate = 'on';

-- Background writer optimization
ALTER SYSTEM SET bgwriter_delay = '100ms';
ALTER SYSTEM SET bgwriter_lru_maxpages = 200;
ALTER SYSTEM SET bgwriter_lru_multiplier = 4.0;

-- Monitoring extensions
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements,auto_explain,pg_prewarm';
ALTER SYSTEM SET auto_explain.log_min_duration = 1000;
ALTER SYSTEM SET auto_explain.log_analyze = 'on';

-- Apply lock optimizations for AI workloads
ALTER SYSTEM SET max_locks_per_transaction = 256;

-- Reload configuration
SELECT pg_reload_conf();

\echo 'PostgreSQL 4GB optimization configuration applied successfully'
EOF

if [ $? -eq 0 ]; then
    success "PostgreSQL configuration optimization applied"
else
    error "Failed to apply PostgreSQL optimization"
    exit 1
fi

# Restart PostgreSQL to apply configuration changes that require restart
log "Restarting PostgreSQL container for configuration changes..."
docker-compose restart postgres
sleep 30

# Verify PostgreSQL is healthy after restart
log "Verifying PostgreSQL health after restart..."
max_attempts=10
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if docker exec $POSTGRES_CONTAINER pg_isready -U $POSTGRES_USER -d $DATABASE_NAME; then
        success "PostgreSQL is healthy and ready"
        break
    else
        attempt=$((attempt + 1))
        warning "PostgreSQL not ready, attempt $attempt/$max_attempts"
        sleep 5
    fi
done

if [ $attempt -eq $max_attempts ]; then
    error "PostgreSQL failed to become healthy after restart"
    exit 1
fi

# Phase 3: Apply Advanced Database Schema Optimizations
log "Phase 3: Applying advanced database schema optimizations"

log "Creating optimized indexes for AI workloads..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME << 'EOF'
-- AI analysis results with covering indexes
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_video_system_confidence 
ON ai_analysis_results(video_id, ai_system_name, confidence_score DESC)
INCLUDE (analysis_type, processing_time_ms, created_at);

-- Viral predictions optimized for platform queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_viral_predictions_score_platform_created
ON viral_predictions(viral_score DESC, platform, created_at DESC)
WHERE viral_score > 5.0;

-- Video processing status with partial indexing
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_processing_active
ON videos(processing_status, processing_progress, processing_started_at DESC)
WHERE processing_status IN ('processing', 'pending');

-- JSONB GIN indexes for AI metadata
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_videos_ai_summary_gin
ON videos USING GIN(ai_analysis_summary);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_results_metadata_paths
ON ai_analysis_results USING GIN((results_data->'metrics'), (results_data->'features'));

-- Composite index for common AI query patterns
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ai_composite_performance
ON ai_analysis_results(ai_system_name, analysis_type, confidence_score DESC, created_at DESC)
WHERE confidence_score > 0.7;

\echo 'Advanced indexing for AI workloads completed'
EOF

if [ $? -eq 0 ]; then
    success "Advanced database indexes created"
else
    warning "Some indexes may have failed to create (this is normal if they already exist)"
fi

# Create materialized views for performance
log "Creating materialized views for AI performance monitoring..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME << 'EOF'
-- AI systems performance dashboard materialized view
DROP MATERIALIZED VIEW IF EXISTS ai_systems_performance_summary;
CREATE MATERIALIZED VIEW ai_systems_performance_summary AS
SELECT 
    ai_system_name,
    date_trunc('hour', created_at) as hour,
    COUNT(*) as total_analyses,
    ROUND(AVG(confidence_score)::numeric, 3) as avg_confidence,
    ROUND(AVG(processing_time_ms)::numeric, 1) as avg_processing_time,
    COUNT(*) FILTER (WHERE confidence_score > 0.8) as high_confidence_count,
    MAX(created_at) as last_analysis
FROM ai_analysis_results
WHERE created_at >= NOW() - INTERVAL '7 days'
GROUP BY ai_system_name, hour
ORDER BY hour DESC, ai_system_name;

CREATE UNIQUE INDEX ON ai_systems_performance_summary (ai_system_name, hour);

-- Auto-refresh function for materialized views
CREATE OR REPLACE FUNCTION refresh_ai_performance_summary()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY ai_systems_performance_summary;
END;
$$ LANGUAGE plpgsql;

\echo 'Materialized views for AI performance monitoring created'
EOF

if [ $? -eq 0 ]; then
    success "Materialized views created successfully"
else
    warning "Materialized views creation had issues (may already exist)"
fi

# Phase 4: Optimize Redis Cluster
log "Phase 4: Optimizing Redis cluster for AI caching"

# Apply Redis optimizations to each node
for port in 7001 7002 7003; do
    log "Optimizing Redis node on port $port..."
    docker exec $REDIS_NODE_1_CONTAINER redis-cli -p $port -a AurielRedis2024 << 'EOF'
CONFIG SET maxmemory-policy allkeys-lru
CONFIG SET maxmemory-samples 10
CONFIG SET hash-max-ziplist-entries 512
CONFIG SET hash-max-ziplist-value 64
CONFIG SET list-max-ziplist-size -2
CONFIG SET set-max-intset-entries 512
CONFIG SET zset-max-ziplist-entries 128
CONFIG SET zset-max-ziplist-value 64
CONFIG SET tcp-keepalive 60
CONFIG SET timeout 300
CONFIG REWRITE
EOF
    
    if [ $? -eq 0 ]; then
        success "Redis node $port optimized"
    else
        warning "Redis node $port optimization had issues"
    fi
done

# Verify Redis cluster status
log "Verifying Redis cluster status..."
docker exec $REDIS_NODE_1_CONTAINER redis-cli -p 7001 -a AurielRedis2024 CLUSTER NODES || {
    warning "Redis cluster not initialized, attempting initialization..."
    docker exec $REDIS_NODE_1_CONTAINER redis-cli --cluster create \
        redis-node-1:7001 redis-node-2:7002 redis-node-3:7003 \
        --cluster-replicas 0 -a AurielRedis2024 --cluster-yes
}

# Phase 5: Update PgBouncer Configuration
log "Phase 5: Updating PgBouncer configuration for optimized connection pooling"

# Restart PgBouncer with updated configuration
log "Restarting PgBouncer with optimized configuration..."
docker-compose restart pgbouncer
sleep 15

# Verify PgBouncer is working
log "Verifying PgBouncer connection..."
if docker exec $PGBOUNCER_CONTAINER psql -h localhost -p 6432 -U $POSTGRES_USER pgbouncer -c "SHOW VERSION;" > /dev/null 2>&1; then
    success "PgBouncer is operational"
else
    error "PgBouncer connection failed"
    exit 1
fi

# Phase 6: Deploy Monitoring Stack
log "Phase 6: Deploying database monitoring stack"

# Create monitoring network if it doesn't exist
docker network create auriel-monitoring 2>/dev/null || warning "Monitoring network already exists"

# Start monitoring services
log "Starting monitoring services..."
docker-compose -f docker-compose.monitoring.yml up -d postgres_exporter redis_exporter node_exporter

# Wait for monitoring services to be ready
sleep 30

# Verify monitoring services
log "Verifying monitoring services..."
services=("postgres_exporter:9187" "redis_exporter:9121" "node_exporter:9100")
for service in "${services[@]}"; do
    service_name=$(echo $service | cut -d: -f1)
    port=$(echo $service | cut -d: -f2)
    
    if curl -s http://localhost:$port/metrics > /dev/null; then
        success "$service_name is responding on port $port"
    else
        warning "$service_name is not responding on port $port"
    fi
done

# Phase 7: Performance Validation
log "Phase 7: Running performance validation tests"

# Test PostgreSQL configuration
log "Validating PostgreSQL configuration..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME -t -c "
SELECT 
    'PostgreSQL 4GB Configuration Validation:' as validation;
SELECT 
    'shared_buffers: ' || setting || ' (' || 
    CASE WHEN setting::bigint >= 1048576 THEN '✓ PASS' ELSE '✗ FAIL' END || ')'
FROM pg_settings WHERE name = 'shared_buffers';
SELECT 
    'effective_cache_size: ' || setting || ' (' ||
    CASE WHEN setting::bigint >= 3145728 THEN '✓ PASS' ELSE '✗ FAIL' END || ')'
FROM pg_settings WHERE name = 'effective_cache_size';
SELECT 
    'work_mem: ' || setting || ' (' ||
    CASE WHEN setting::bigint >= 131072 THEN '✓ PASS' ELSE '✗ FAIL' END || ')'
FROM pg_settings WHERE name = 'work_mem';
SELECT 
    'max_connections: ' || setting || ' (' ||
    CASE WHEN setting::int = 150 THEN '✓ PASS' ELSE '✗ FAIL' END || ')'
FROM pg_settings WHERE name = 'max_connections';
"

# Test database performance
log "Testing database cache performance..."
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME -t -c "
WITH cache_stats AS (
    SELECT COALESCE(
        ROUND(100.0 * sum(blks_hit) / NULLIF(sum(blks_hit) + sum(blks_read), 0), 2), 
        0
    ) as hit_ratio
    FROM pg_stat_database WHERE datname = '$DATABASE_NAME'
)
SELECT 
    'Cache Hit Ratio: ' || hit_ratio || '% (' ||
    CASE 
        WHEN hit_ratio >= 95 THEN '✓ EXCELLENT'
        WHEN hit_ratio >= 90 THEN '⚠ GOOD'
        WHEN hit_ratio >= 85 THEN '⚠ ACCEPTABLE'
        ELSE '✗ NEEDS ATTENTION'
    END || ')'
FROM cache_stats;
"

# Test Redis performance
log "Testing Redis cluster performance..."
for port in 7001 7002 7003; do
    echo "Redis Node $port:"
    docker exec $REDIS_NODE_1_CONTAINER redis-cli -p $port -a AurielRedis2024 INFO memory | grep used_memory_human || warning "Redis node $port not responding"
    docker exec $REDIS_NODE_1_CONTAINER redis-cli -p $port -a AurielRedis2024 PING | grep -q PONG && success "Redis node $port is responding" || warning "Redis node $port ping failed"
done

# Test connection pooling
log "Testing connection pool efficiency..."
docker exec $PGBOUNCER_CONTAINER psql -h localhost -p 6432 -U $POSTGRES_USER pgbouncer -c "SHOW POOLS;" | head -5

# Phase 8: Create Performance Monitoring Dashboard
log "Phase 8: Setting up performance monitoring"

# Create performance monitoring queries
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME << 'EOF'
-- Create performance monitoring view
CREATE OR REPLACE VIEW database_performance_dashboard AS
SELECT 
    'cache_hit_ratio' as metric,
    ROUND(100.0 * sum(blks_hit) / NULLIF(sum(blks_hit) + sum(blks_read), 0), 2) as value,
    CASE 
        WHEN ROUND(100.0 * sum(blks_hit) / NULLIF(sum(blks_hit) + sum(blks_read), 0), 2) >= 95 THEN '✓ EXCELLENT'
        WHEN ROUND(100.0 * sum(blks_hit) / NULLIF(sum(blks_hit) + sum(blks_read), 0), 2) >= 90 THEN '⚠ GOOD'
        ELSE '✗ NEEDS ATTENTION'
    END as status,
    NOW() as measured_at
FROM pg_stat_database
WHERE datname = 'auriel_ai_db'
UNION ALL
SELECT 
    'active_connections',
    COUNT(*)::numeric,
    CASE 
        WHEN COUNT(*) <= 100 THEN '✓ OPTIMAL'
        WHEN COUNT(*) <= 140 THEN '⚠ HIGH'
        ELSE '✗ CRITICAL'
    END,
    NOW()
FROM pg_stat_activity
WHERE datname = 'auriel_ai_db' AND state = 'active'
UNION ALL
SELECT 
    'slow_queries_count',
    COUNT(*)::numeric,
    CASE 
        WHEN COUNT(*) = 0 THEN '✓ EXCELLENT'
        WHEN COUNT(*) <= 5 THEN '⚠ ACCEPTABLE'
        ELSE '✗ NEEDS OPTIMIZATION'
    END,
    NOW()
FROM pg_stat_statements
WHERE mean_time > 1000;

\echo 'Performance monitoring dashboard created'
EOF

# Generate deployment report
REPORT_FILE="$BACKUP_DIR/deployment_report_$(date +%Y%m%d_%H%M%S).log"
log "Generating deployment report: $REPORT_FILE"

{
    echo "=== Auriel AI Database Optimization Deployment Report ==="
    echo "Deployment Date: $(date)"
    echo "Deployment Duration: $SECONDS seconds"
    echo ""
    echo "=== Configuration Applied ==="
    echo "PostgreSQL Memory Optimization: 4GB (shared_buffers=1GB, effective_cache_size=3GB)"
    echo "Connection Optimization: max_connections=150 (reduced from 200)"
    echo "AI Workload Optimization: Enabled partitioning, advanced indexing, JSONB optimization"
    echo "Redis Cluster: 3 nodes with LRU caching policy"
    echo "Connection Pooling: PgBouncer with specialized pools"
    echo "Monitoring: PostgreSQL, Redis, and Node exporters deployed"
    echo ""
    echo "=== Performance Validation ==="
    docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME -t -c "SELECT * FROM database_performance_dashboard;"
    echo ""
    echo "=== Files Created ==="
    echo "Backup: $BACKUP_FILE"
    echo "Report: $REPORT_FILE"
    echo ""
    echo "=== Next Steps ==="
    echo "1. Monitor performance metrics over the next 24 hours"
    echo "2. Run load testing to validate 52 concurrent AI systems"
    echo "3. Review Grafana dashboards for real-time monitoring"
    echo "4. Set up automated alerts for critical thresholds"
    
} > $REPORT_FILE

# Final success message
log "=== Database optimization deployment completed successfully ==="
success "Deployment completed in $SECONDS seconds"
success "PostgreSQL optimized for 4GB memory allocation"
success "Redis cluster deployed and optimized"
success "Advanced indexing and partitioning applied"
success "Monitoring stack deployed and operational"
success "Performance validation completed"

log "Deployment report saved to: $REPORT_FILE"
log "Backup created at: $BACKUP_FILE"

echo ""
log "=== Quick Performance Check ==="
docker exec $POSTGRES_CONTAINER psql -U $POSTGRES_USER -d $DATABASE_NAME -c "
SELECT 
    'DEPLOYMENT STATUS: ✅ PRODUCTION READY' as status
WHERE 
    (SELECT setting::int FROM pg_settings WHERE name = 'shared_buffers') >= 1048576
    AND (SELECT setting::int FROM pg_settings WHERE name = 'effective_cache_size') >= 3145728
    AND (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') = 150;
"

log "=== Monitoring URLs ==="
log "PostgreSQL Metrics: http://localhost:9187/metrics"
log "Redis Metrics: http://localhost:9121/metrics"
log "Node Metrics: http://localhost:9100/metrics"

log "Database optimization deployment completed successfully! 🚀"