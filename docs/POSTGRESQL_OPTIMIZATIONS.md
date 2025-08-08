# PostgreSQL Phase 1 Optimizations Guide

This guide provides instructions for checking and applying Phase 1 PostgreSQL optimizations for the Auriel AI MVP.

## Overview

Phase 1 optimizations focus on:
- **Time-series partitioning** for high-volume tables
- **Advanced indexing** strategies for video processing workloads
- **Full-text search** configuration for content discovery
- **PostgreSQL configuration** tuning for 10-15 concurrent users
- **Connection pooling** with pgBouncer

## Quick Start

### For Docker Deployments

```bash
# Run the Docker optimization script
cd scripts/
bash docker_postgres_optimizations.sh
```

### For Standard Deployments

```bash
# Run the optimization checker
cd scripts/
python check_postgres_optimizations.py

# Or use the bash script
bash apply_phase1_postgres_optimizations.sh
```

## Optimization Components

### 1. Time-Series Partitioning (`sql/partitioning/01_time_series_partitioning.sql`)

Implements partitioning for high-volume tables:
- **system_metrics**: Monthly partitions
- **jobs**: Weekly partitions  
- **clip_performance**: Daily partitions
- **user_activity_logs**: Monthly partitions
- **api_request_logs**: Daily partitions
- **video_analytics_events**: Hourly partitions

Benefits:
- Faster queries on recent data
- Efficient data retention policies
- Improved maintenance operations

### 2. Advanced Indexing (`sql/indexing/02_advanced_indexing.sql`)

Creates optimized indexes for:
- Video processing status queries
- Pattern recognition lookups
- Performance analytics
- JSONB metadata searches
- Full-text search operations

Index types used:
- B-tree indexes for standard lookups
- GIN indexes for JSONB and full-text search
- BRIN indexes for time-series data
- Partial indexes for filtered queries
- Covering indexes for index-only scans

### 3. Full-Text Search (`sql/search/03_full_text_search.sql`)

Configures PostgreSQL for intelligent content search:
- Custom text search configuration for video content
- Synonym support for common terms
- Fuzzy search with trigram matching
- Auto-complete suggestions
- Search analytics tracking

### 4. PostgreSQL Configuration (`config/postgres/postgresql.conf`)

Optimized settings for video processing workloads:
- Memory allocation (2GB shared buffers for 8GB RAM)
- Parallel query execution
- Write performance optimizations
- Autovacuum tuning
- Connection limits

### 5. Connection Pooling (`config/pgbouncer/`)

pgBouncer configuration for efficient connection management:
- Transaction pooling mode
- Separate pools for different workloads
- Connection limits and timeouts
- Monitoring and statistics

## Applying Optimizations

### Step 1: Check Current Status

```bash
# Check what optimizations are already applied
python scripts/check_postgres_optimizations.py
```

This generates:
- `optimization_report_[timestamp].json`: Detailed status report
- `apply_missing_optimizations.sql`: Script for missing extensions

### Step 2: Apply Extensions

```sql
-- Connect to your database
psql -h localhost -U ${MINIO_ROOT_USER} -d auriel_ai_db

-- Apply missing extensions
\i apply_missing_optimizations.sql
```

### Step 3: Apply Partitioning

```bash
# Apply time-series partitioning
psql -h localhost -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/partitioning/01_time_series_partitioning.sql
```

**Note**: This requires the `pg_partman` extension. Data migration from existing tables is handled automatically.

### Step 4: Apply Indexing

```bash
# Apply advanced indexes
psql -h localhost -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/indexing/02_advanced_indexing.sql
```

### Step 5: Apply Full-Text Search

```bash
# Configure full-text search
psql -h localhost -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/search/03_full_text_search.sql
```

### Step 6: Update PostgreSQL Configuration

```bash
# Backup current configuration
sudo cp /etc/postgresql/15/main/postgresql.conf /etc/postgresql/15/main/postgresql.conf.backup

# Apply optimized configuration
sudo cp config/postgres/postgresql.conf /etc/postgresql/15/main/

# Reload PostgreSQL
sudo systemctl reload postgresql
```

### Step 7: Setup pgBouncer

```bash
# Install pgBouncer (if not installed)
sudo apt-get install pgbouncer

# Copy configuration files
sudo cp config/pgbouncer/pgbouncer.ini /etc/pgbouncer/
sudo cp config/pgbouncer/userlist.txt /etc/pgbouncer/

# Start pgBouncer
sudo systemctl start pgbouncer
sudo systemctl enable pgbouncer
```

## Docker-Specific Instructions

### Using Docker Compose

```yaml
# Add to your docker-compose.yml or use docker-compose.pgbouncer.yml
services:
  pgbouncer:
    image: pgbouncer/pgbouncer:latest
    container_name: auriel-pgbouncer
    ports:
      - "6432:6432"
    volumes:
      - ./config/pgbouncer/pgbouncer.ini:/etc/pgbouncer/pgbouncer.ini:ro
    depends_on:
      - postgres
```

### Apply Optimizations in Docker

```bash
# Copy and execute optimization scripts
docker cp sql/partitioning/01_time_series_partitioning.sql auriel-postgres:/tmp/
docker exec -it auriel-postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f /tmp/01_time_series_partitioning.sql
```

## Monitoring and Maintenance

### Check Index Usage

```sql
-- View unused indexes
SELECT * FROM analyze_index_usage() WHERE unused = true;

-- Check index bloat
SELECT * FROM index_bloat_check WHERE bloat_percentage > 20;
```

### Monitor Partitions

```sql
-- Check partition status
SELECT 
    parent_table,
    partition_type,
    partition_interval,
    premake,
    retention_keep_table
FROM part_config;

-- Run partition maintenance
SELECT maintain_partitions();
```

### Performance Monitoring

```sql
-- Cache hit ratio (should be > 90%)
SELECT 
    sum(blks_hit)*100.0/sum(blks_hit+blks_read) as cache_hit_ratio 
FROM pg_stat_database;

-- Top slow queries
SELECT 
    query,
    mean_exec_time,
    calls
FROM pg_stat_statements 
ORDER BY mean_exec_time DESC 
LIMIT 10;
```

## Troubleshooting

### Common Issues

1. **Extension installation fails**
   - Ensure you have superuser privileges
   - Some extensions may need to be installed at OS level first

2. **Partitioning errors**
   - Check if pg_partman is installed
   - Ensure tables don't have foreign key constraints

3. **Index creation slow**
   - Use CONCURRENTLY option to avoid locking
   - Increase maintenance_work_mem temporarily

4. **pgBouncer connection issues**
   - Check userlist.txt has correct credentials
   - Verify firewall allows port 6432

### Rollback Procedures

```sql
-- Disable partitioning
SELECT partman.drop_all_partitions('public.table_name');

-- Drop indexes
DROP INDEX CONCURRENTLY IF EXISTS index_name;

-- Restore original configuration
sudo cp /etc/postgresql/15/main/postgresql.conf.backup /etc/postgresql/15/main/postgresql.conf
sudo systemctl reload postgresql
```

## Performance Expectations

After applying Phase 1 optimizations:
- Query performance: 2-5x improvement for time-based queries
- Write performance: 30-50% improvement for high-volume inserts
- Maintenance operations: 70% faster VACUUM and ANALYZE
- Connection overhead: 90% reduction with pgBouncer

## Next Steps

- Monitor performance metrics for 1-2 weeks
- Adjust configuration based on actual workload
- Consider Phase 2 optimizations for larger scale
- Implement automated monitoring and alerting