# Phase 1 Infrastructure Deployment Guide

## Overview
This guide covers the deployment of Phase 1: Foundation & Core Infrastructure for Auriel AI's database management system.

## Components Implemented

### 1.1 PostgreSQL Optimizations
- **Connection Pooling**: pgBouncer configured for efficient connection management
- **Time-Series Partitioning**: Automatic partitioning for metrics and logs
- **Advanced Indexing**: GIN, GiST, BRIN, and specialized indexes
- **Full-Text Search**: Custom search configuration with trigram support

### 1.2 Redis Caching Layer
- **Cluster Configuration**: High-availability Redis setup with Sentinel
- **Cache Invalidation**: Smart invalidation strategies with pattern matching
- **Session Management**: Secure session storage with expiration
- **Pub/Sub**: Real-time event broadcasting system

### 1.3 Security Implementation
- **Row Level Security**: Fine-grained access control at database level
- **Column Encryption**: AES-256-GCM encryption for sensitive fields
- **Audit Trails**: Comprehensive logging of all security events
- **Rate Limiting**: Flexible rate limiting with multiple strategies
- **JWT Authentication**: Secure token-based auth with refresh tokens

## Deployment Steps

### Prerequisites
```bash
# Required software
- Docker & Docker Compose
- PostgreSQL 15+
- Redis 7+
- Python 3.11+
- Node.js 18+ (for MCP server)
```

### Step 1: Database Setup

1. **Start PostgreSQL with optimizations**:
```bash
# Apply PostgreSQL configuration
sudo cp config/postgres/postgresql.conf /etc/postgresql/15/main/
sudo systemctl restart postgresql

# Or use Docker
docker-compose up -d postgres
```

2. **Setup pgBouncer**:
```bash
# Start pgBouncer
docker-compose -f docker-compose.pgbouncer.yml up -d

# Verify connection pooling
psql -h localhost -p 6432 -U ${MINIO_ROOT_USER} -d auriel_ai_db
```

3. **Apply database migrations**:
```bash
# Run all SQL scripts in order
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/partitioning/01_time_series_partitioning.sql
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/indexing/02_advanced_indexing.sql
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/search/03_full_text_search.sql
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/security/04_row_level_security.sql
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/security/05_column_encryption.sql
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < sql/security/06_audit_trails.sql
```

### Step 2: Redis Setup

1. **Start Redis cluster**:
```bash
# Start Redis with Sentinel for HA
docker-compose -f docker-compose.redis-cluster.yml up -d

# Verify cluster
redis-cli -h localhost -p 6379 ping
redis-cli -h localhost -p 26379 sentinel masters
```

2. **Configure Redis for persistence**:
```bash
# Already configured in redis-cluster.conf
# Verify with:
redis-cli CONFIG GET save
redis-cli CONFIG GET appendonly
```

### Step 3: Application Configuration

1. **Environment variables**:
```bash
# Create .env file
cat > .env << EOF
# Database
DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}
PGBOUNCER_URL=postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# Redis
REDIS_URL=redis://localhost:6379
REDIS_PASSWORD=auriel_redis_secure
REDIS_SENTINELS=localhost:26379,localhost:26380,localhost:26381

# Security
JWT_SECRET_KEY=$(openssl rand -hex 32)
ENCRYPTION_MASTER_KEY=$(openssl rand -base64 32)

# Audit
AUDIT_LOG_DIR=/var/log/auriel/audit
ENABLE_AUDIT_ENCRYPTION=true
EOF
```

2. **Install Python dependencies**:
```bash
pip install -r requirements.txt
```

### Step 4: Security Configuration

1. **Initialize encryption keys**:
```python
from src.core.security.encryption import KeyManagementService

# Generate and store master key
kms = KeyManagementService()
master_key = kms.get_master_key()
print(f"Master key generated and stored")
```

2. **Setup JWT authentication**:
```python
from src.core.security.jwt_auth import JWTAuth

# Initialize JWT with Redis backend
jwt_auth = JWTAuth(redis_client)
print(f"JWT authentication configured")
```

3. **Configure rate limiting**:
```python
from src.core.security.rate_limiter import RateLimiter

# Initialize rate limiter
rate_limiter = RateLimiter(redis_client)
print(f"Rate limiting configured with default limits")
```

### Step 5: Verification

Run the comprehensive test suite:
```bash
cd tests/phase1
./run_tests.sh
```

### Step 6: Monitoring Setup

1. **Database monitoring**:
```sql
-- Check partition health
SELECT * FROM pg_partman.check_partitions();

-- Monitor index usage
SELECT * FROM analyze_index_usage();

-- Check query performance
SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;
```

2. **Redis monitoring**:
```bash
# Monitor Redis performance
redis-cli --latency
redis-cli --bigkeys
redis-cli INFO stats
```

3. **Application monitoring**:
```python
# Get cache statistics
cache = RedisCache()
stats = cache.get_stats()
print(json.dumps(stats, indent=2))

# Get audit statistics
audit_logger = AuditLogger()
audit_stats = audit_logger.get_statistics()
print(json.dumps(audit_stats, indent=2))
```

## Production Checklist

- [ ] PostgreSQL optimizations applied
- [ ] pgBouncer connection pooling active
- [ ] Time-series partitions created
- [ ] All indexes created and analyzed
- [ ] Full-text search configured
- [ ] Redis cluster running with Sentinel
- [ ] Redis persistence enabled
- [ ] Row Level Security policies active
- [ ] Column encryption keys generated
- [ ] Audit logging enabled
- [ ] Rate limiting configured
- [ ] JWT authentication tested
- [ ] All tests passing
- [ ] Monitoring dashboards setup
- [ ] Backup procedures in place

## Maintenance Tasks

### Daily
- Monitor partition creation
- Check audit log size
- Review security alerts

### Weekly
- Analyze index usage
- Review rate limit violations
- Update cache statistics

### Monthly
- Rotate encryption keys
- Archive old audit logs
- Performance tuning review

## Troubleshooting

### Connection Pool Exhaustion
```bash
# Check pgBouncer stats
psql -h localhost -p 6432 -U ${MINIO_ROOT_USER} -d pgbouncer -c "SHOW POOLS"
psql -h localhost -p 6432 -U ${MINIO_ROOT_USER} -d pgbouncer -c "SHOW STATS"

# Increase pool size if needed
vim config/pgbouncer/pgbouncer.ini
# Update default_pool_size
```

### Cache Performance Issues
```python
# Clear specific cache types
cache.invalidate("video:*", reason="performance_tuning")

# Check Redis memory
redis-cli INFO memory

# Enable Redis eviction if needed
redis-cli CONFIG SET maxmemory-policy allkeys-lru
```

### Authentication Failures
```python
# Check JWT token validity
payload = jwt_auth.verify_token(token)
if not payload:
    # Check audit logs for details
    events = audit_logger.search_logs(
        event_types=[AuditEventType.AUTH_FAILURE],
        user_id=user_id
    )
```

## Support

For issues or questions:
1. Check audit logs: `audit.recent_events`
2. Review system metrics: `system_metrics` table
3. Check Redis logs: `docker logs auriel-redis-master`
4. PostgreSQL logs: `/var/log/postgresql/`

## Next Steps

With Phase 1 complete, proceed to:
- Phase 2: Complete Directus CMS Integration
- Phase 3: Enhance Supabase Integration
- Phase 4: Machine Learning Infrastructure