# Intelligence Database Architecture

## Overview

The Intelligence Database Architecture provides a comprehensive data layer for Auriel AI's learning system, pattern recognition, and continuous improvement capabilities. It supports millions of clip records with fast pattern matching queries, efficient learning updates, and version-controlled models.

## Architecture Components

### 1. Core Schema (`schema.py`)

The database schema is organized into several key areas:

#### Clip Performance Tracking
- **ClipPerformance**: Comprehensive metrics including views, engagement rates, virality scores, and time-based velocities
- **PatternInstance**: Links discovered patterns to specific clips with impact metrics
- **LearningHistory**: Tracks predictions vs actual outcomes for continuous improvement

#### Pattern Storage System
- **PatternLibrary**: Master repository of all discovered patterns with feature vectors
- **EmotionalArc**: Templates for emotional progression in content
- **PlatformPattern**: Platform-specific optimization patterns
- **TrendEvolution**: Tracks trend lifecycle from emergence to decline

#### Feedback Mechanism
- **UserFeedback**: Multi-metric ratings with detailed feedback
- **ExternalMetric**: Imported performance data from external sources
- **ABTestVariant**: A/B test configurations and results
- **ABTestResult**: Statistical analysis of test outcomes

#### ML Model Storage
- **MLModel**: Model registry with architecture and hyperparameters
- **ModelVersion**: Version control with performance metrics
- **TrainingDataset**: Training data management with quality metrics
- **PerformanceBenchmark**: Model performance benchmarks

### 2. Connection Management (`connection.py`)

Provides robust database connectivity with:
- **Connection Pooling**: Configurable pool sizes with overflow handling
- **Multi-Database Support**: PostgreSQL, MySQL, and SQLite with automatic fallback
- **Optimization**: Platform-specific optimizations (WAL mode for SQLite, connection timeouts for PostgreSQL)
- **Health Checks**: Connection health monitoring and automatic recovery

### 3. Migration System (`migrations.py`)

Handles schema evolution using Alembic:
- **Automatic Migrations**: Generate migrations from model changes
- **Version Control**: Track and manage schema versions
- **Rollback Support**: Safe downgrades with backup creation
- **Validation**: Schema validation against models

### 4. Security Layer (`security.py`)

Comprehensive security measures:
- **Field-Level Encryption**: Encrypt sensitive data using Fernet
- **Query Sanitization**: Prevent SQL injection attacks
- **Audit Logging**: Track all database access and modifications
- **Role-Based Access Control**: Granular permissions by role
- **API Key Management**: Secure key generation and validation

### 5. Backup & Recovery (`backup.py`)

Automated backup system:
- **Multi-Format Support**: Native backups for each database type
- **Compression**: Automatic gzip compression
- **Scheduling**: Automated daily backups with retention policies
- **JSON Export/Import**: Cross-database data portability
- **Verification**: Backup integrity checking

### 6. Monitoring & Performance (`monitoring.py`)

Real-time performance tracking:
- **Query Profiling**: Track slow queries and patterns
- **Connection Monitoring**: Pool usage and wait times
- **Table Metrics**: Row counts, sizes, and access patterns
- **Health Scoring**: Overall database health assessment
- **Recommendations**: Automated performance suggestions

## Usage Examples

### Basic Setup

```python
from src.intelligence.database import init_database, get_db_session

# Initialize database
db_manager = init_database()

# Use database session
with get_db_session() as session:
    # Query clips
    clips = session.query(ClipPerformance).filter(
        ClipPerformance.virality_score > 8.0
    ).all()
```

### Pattern Recognition

```python
from src.intelligence.database.schema import PatternLibrary, PatternInstance

# Store a new pattern
pattern = PatternLibrary(
    pattern_type="hook",
    pattern_name="question_hook",
    pattern_data={"hook_type": "rhetorical_question"},
    feature_vector=[0.8, 0.2, 0.5, 0.9],
    avg_engagement=0.85
)
session.add(pattern)

# Find similar patterns
similar = session.query(PatternLibrary).filter(
    PatternLibrary.pattern_type == "hook",
    PatternLibrary.avg_engagement > 0.8
).all()
```

### ML Model Management

```python
from src.intelligence.database.schema import MLModel, ModelVersion

# Register new model
model = MLModel(
    model_name="virality_predictor",
    model_type="regression",
    target_metric="virality_score"
)
session.add(model)

# Add model version
version = ModelVersion(
    model_id=model.id,
    version_number="2.0.0",
    model_path="/models/virality_v2.pt",
    validation_accuracy=0.92,
    status=ModelStatus.ACTIVE
)
session.add(version)
```

### Performance Monitoring

```python
from src.intelligence.database.monitoring import get_monitor

# Get monitor instance
monitor = get_monitor()

# Check health
health = monitor.get_health_status()
print(f"Database health: {health['status']} ({health['health_score']}%)")

# Get performance summary
summary = monitor.get_performance_summary()
print(f"Total queries: {summary['query_performance']['total_queries']}")

# Get recommendations
recommendations = monitor.get_recommendations()
for rec in recommendations:
    print(f"{rec['severity']}: {rec['recommendation']}")
```

### Backup Operations

```python
from src.intelligence.database.backup import BackupManager

# Create backup manager
backup_manager = BackupManager()

# Create backup
backup_path = backup_manager.backup()
print(f"Backup created: {backup_path}")

# Schedule automatic backups
backup_manager.schedule_automatic_backups(
    schedule_time="03:00",
    retention_days=30
)

# List backups
backups = backup_manager.list_backups()
for backup in backups:
    print(f"{backup['name']} - {backup['size']} bytes")
```

## Configuration

### Environment Variables

```bash
# Database connection
INTELLIGENCE_DATABASE_URL=postgresql://user:pass@localhost/auriel_ai
DB_HOST=localhost
DB_PORT=5432
DB_USER=auriel
DB_PASSWORD=secure_password
DB_NAME=auriel_ai

# Connection pool
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=40
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600

# Monitoring
SLOW_QUERY_THRESHOLD=1.0
DB_ECHO_SQL=false

# Security
DB_ROLE=admin
```

### Database Roles

- **admin**: Full access to all tables and operations
- **analyst**: Read all, write to performance data
- **ml_engineer**: Manage ML models and patterns
- **viewer**: Read-only access to specific tables

## Performance Considerations

### Indexing Strategy
- Primary keys on all UUID fields
- Indexes on frequently queried columns (platform, content_type, virality_score)
- Composite indexes for complex queries
- Full-text indexes for pattern matching

### Query Optimization
- Use connection pooling for concurrent access
- Batch operations when possible
- Leverage query profiler to identify slow queries
- Regular VACUUM and ANALYZE for PostgreSQL

### Scaling Guidelines
- Partition large tables by date or platform
- Use read replicas for analytics queries
- Consider sharding for extreme scale
- Archive old data to separate storage

## Security Best Practices

### Data Protection
- Encrypt sensitive fields (API keys, user data)
- Use prepared statements to prevent SQL injection
- Implement row-level security for multi-tenant scenarios
- Regular security audits via audit logs

### Access Control
- Principle of least privilege for database roles
- Rotate credentials regularly
- Use SSL/TLS for database connections
- Monitor failed authentication attempts

### Backup Security
- Encrypt backups at rest
- Store backups in separate location
- Test restore procedures regularly
- Maintain backup access logs

## Migration Guide

### Creating Migrations

```bash
# Create new migration
python -c "from src.intelligence.database.migrations import MigrationRunner; MigrationRunner.create_migration('Add new feature')"

# Apply migrations
python -c "from src.intelligence.database.migrations import MigrationRunner; MigrationRunner.upgrade()"

# Check status
python -c "from src.intelligence.database.migrations import MigrationRunner; print(MigrationRunner.status())"
```

### Schema Changes
1. Modify models in `schema.py`
2. Generate migration automatically
3. Review and adjust migration if needed
4. Test migration on development database
5. Apply to production with backup

## Troubleshooting

### Common Issues

**Connection Pool Exhausted**
- Increase `DB_POOL_SIZE` and `DB_MAX_OVERFLOW`
- Check for connection leaks
- Review connection wait times in monitoring

**Slow Queries**
- Check query profiler for problematic queries
- Add appropriate indexes
- Consider query restructuring
- Use EXPLAIN ANALYZE to understand query plans

**Migration Failures**
- Check migration history for conflicts
- Validate schema before migration
- Create backup before major changes
- Use rollback if needed

**High Memory Usage**
- Review table sizes and consider partitioning
- Optimize connection pool settings
- Check for memory leaks in long-running queries
- Monitor cache usage

## Integration with ML Pipeline

The database integrates seamlessly with the ML learning system:

1. **Feature Storage**: Pattern feature vectors for similarity matching
2. **Training Data**: Managed datasets with versioning
3. **Model Registry**: Track all model versions and performance
4. **Prediction Logging**: Store predictions for accuracy tracking
5. **Feedback Loop**: Automatic retraining triggers based on performance

## Future Enhancements

Planned improvements for the database architecture:

1. **Time-Series Optimization**: Specialized storage for temporal data
2. **Graph Relationships**: Neo4j integration for complex pattern relationships
3. **Real-Time Streaming**: Kafka integration for live data processing
4. **Distributed Caching**: Redis layer for frequently accessed patterns
5. **Advanced Analytics**: OLAP cube for multi-dimensional analysis

## Conclusion

The Intelligence Database Architecture provides a robust, scalable, and secure foundation for Auriel AI's learning capabilities. With comprehensive monitoring, automated backups, and strong security measures, it ensures reliable operation while supporting continuous improvement through data-driven insights.