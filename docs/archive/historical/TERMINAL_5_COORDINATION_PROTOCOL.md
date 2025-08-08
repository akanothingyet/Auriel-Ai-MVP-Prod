# Terminal 5 - Database Operations Coordination Protocol

## Overview

Terminal 5 is specialized for database operations monitoring and optimization within the Auriel AI system. It coordinates with the main orchestration terminal through structured protocols and shared status files.

## Terminal 5 Responsibilities

### Core Focus Areas
- **PostgreSQL Optimization**: Memory optimization (256MB → 4GB), query performance, indexing
- **Redis Cluster Management**: Cluster health, initialization, performance monitoring
- **Directus Control Plane**: Health monitoring, collection validation, workflow automation
- **Database Schema Validation**: Structure verification, integrity checks, migration support

### Specialist Agents
1. **directus-specialist**: Control plane management, collection configuration, workflow automation
2. **supabase-specialist**: Real-time features, edge functions, database optimization
3. **database-architect**: Schema design, query optimization, data modeling
4. **performance-optimizer**: PostgreSQL optimization, Redis cluster, caching strategies

## Coordination Protocol

### Status Communication
Terminal 5 maintains coordination through structured status files:

#### Primary Status Log
- **File**: `/tmp/auriel-ai-status-db.log`
- **Format**: Timestamped log entries
- **Content**: Real-time operational status, health metrics, alerts

#### Coordination File
- **File**: `/tmp/auriel-ai-terminal-coordination.json`
- **Format**: JSON structure
- **Updates**: Every 30 seconds

### Coordination JSON Structure
```json
{
  "terminal_5": {
    "status": "active|initializing|stopped|error",
    "focus": "Database Operations",
    "pid": 12345,
    "start_time": "2025-01-XX 00:00:00Z",
    "last_update": "2025-01-XX 00:00:00Z",
    "health_score": 95,
    "active_specialists": 4,
    "completed_tasks": 5,
    "active_alerts": 0,
    "specialists": {
      "directus_specialist": {
        "status": "active|pending|error",
        "health": 100,
        "last_check": "2025-01-XX 00:00:00Z"
      },
      "supabase_specialist": {
        "status": "active|pending|error", 
        "health": 95,
        "last_check": "2025-01-XX 00:00:00Z"
      },
      "database_architect": {
        "status": "active|pending|error",
        "health": 98,
        "last_check": "2025-01-XX 00:00:00Z"
      },
      "performance_optimizer": {
        "status": "active|pending|error",
        "health": 92,
        "last_check": "2025-01-XX 00:00:00Z"
      }
    },
    "tasks": {
      "postgresql_memory_optimization": {
        "status": "completed|in_progress|pending|error",
        "target": "4GB",
        "current": "1GB",
        "progress": 100
      },
      "redis_cluster_initialization": {
        "status": "completed|in_progress|pending|error",
        "nodes": 3,
        "health": "healthy"
      },
      "directus_health_monitoring": {
        "status": "active|error",
        "health_score": 95,
        "last_check": "2025-01-XX 00:00:00Z"
      },
      "database_schema_validation": {
        "status": "completed|error",
        "validated_tables": 6,
        "issues_found": 0
      },
      "performance_monitoring_integration": {
        "status": "active|error",
        "metrics_active": true,
        "alerts_active": 2
      }
    },
    "metrics": {
      "database_connections": 45,
      "query_performance_ms": 85,
      "memory_usage_mb": 2048,
      "redis_memory_mb": 512,
      "directus_response_time_ms": 120
    }
  }
}
```

## Monitoring Components

### 1. PostgreSQL Memory Optimizer
- **Script**: `postgres-memory-optimizer.py`
- **Function**: Optimize PostgreSQL memory settings from default 256MB to 4GB+ configuration
- **Key Settings**:
  - `shared_buffers`: 256MB → 1GB
  - `effective_cache_size`: 4GB → 3GB
  - `work_mem`: 4MB → 16MB
  - `maintenance_work_mem`: 64MB → 256MB

### 2. Redis Cluster Monitor
- **Script**: `redis-cluster-monitor.py`
- **Function**: Monitor Redis cluster health and performance
- **Capabilities**:
  - Cluster health assessment
  - Memory optimization
  - Performance metrics collection
  - Connection monitoring

### 3. Directus Health Monitor
- **Script**: `directus-health-monitor.py`
- **Function**: Monitor Directus control plane health
- **Checks**:
  - API availability and response times
  - Database connectivity
  - Collection schema validation
  - User and role configuration
  - Workflow automation status

### 4. Database Schema Validator
- **Script**: `database-schema-validator.py`
- **Function**: Validate database schema integrity
- **Features**:
  - Table structure validation
  - Index optimization verification
  - Foreign key constraint checking
  - Migration script generation

### 5. Main Database Monitor
- **Script**: `terminal-5-database-monitor.py`
- **Function**: Coordinate all database monitoring activities
- **Responsibilities**:
  - Orchestrate all specialist monitoring
  - Maintain health scores
  - Generate alerts
  - Update coordination status

## Operational Procedures

### Startup Sequence
1. **Environment Initialization**
   - Check Python environment and dependencies
   - Initialize status logs and coordination files
   - Validate database connectivity

2. **Component Initialization**
   - Initialize PostgreSQL configuration
   - Connect to Redis cluster
   - Authenticate with Directus
   - Validate database schemas

3. **Optimization Execution**
   - Run PostgreSQL memory optimization
   - Check Redis cluster status
   - Validate Directus health
   - Perform schema validation

4. **Monitoring Activation**
   - Start continuous monitoring loop
   - Begin status updates every 30 seconds
   - Activate alert systems

### Health Score Calculation
Health scores are calculated based on:
- **Specialist Status**: Active specialists contribute positively
- **Task Completion**: Completed tasks improve score
- **Alert Levels**: Critical/error alerts reduce score
- **Response Times**: Fast response times maintain high scores

Formula:
```
Base Score: 100
- Failed Specialists: -20 each
- Pending Specialists: -10 each  
- Failed Tasks: -15 each
- Pending Tasks: -5 each
- Critical Alerts: -25 each
- Error Alerts: -10 each
```

### Alert Management
Terminal 5 generates alerts for:
- **Critical**: Database connectivity failures, system crashes
- **Error**: PostgreSQL optimization failures, schema validation errors
- **Warning**: High response times, missing collections, suboptimal configurations
- **Info**: Successful optimizations, status updates

### Integration with Main Orchestration

Terminal 5 coordinates with the main orchestration terminal through:

1. **Status File Monitoring**: Main orchestration monitors coordination file for Terminal 5 status
2. **Health Score Reporting**: Provides quantitative health metrics for system-wide status
3. **Task Completion Signaling**: Reports completion of database optimization tasks
4. **Alert Escalation**: Critical database issues are escalated to main orchestration

## Usage Examples

### Starting Terminal 5
```bash
# Interactive mode
./scripts/dev/terminal-5-launcher.sh

# Direct start
./scripts/dev/terminal-5-launcher.sh start

# Run optimizations only
./scripts/dev/terminal-5-launcher.sh optimize
```

### Monitoring Status
```bash
# Check status
./scripts/dev/terminal-5-launcher.sh status

# View logs
./scripts/dev/terminal-5-launcher.sh logs

# Follow logs in real-time
./scripts/dev/terminal-5-launcher.sh logs -f
```

### Individual Component Testing
```bash
# Test PostgreSQL optimization
python3 scripts/dev/postgres-memory-optimizer.py

# Test Redis cluster monitoring
python3 scripts/dev/redis-cluster-monitor.py

# Test Directus health
python3 scripts/dev/directus-health-monitor.py

# Test schema validation
python3 scripts/dev/database-schema-validator.py
```

## Performance Targets

Terminal 5 aims to achieve:
- **PostgreSQL Response Time**: < 100ms for standard queries
- **Redis Response Time**: < 10ms for cache operations
- **Directus Response Time**: < 500ms for API calls
- **Database Connection Pool**: < 80% utilization
- **Overall Health Score**: > 90%

## Troubleshooting

### Common Issues
1. **Database Connection Failures**
   - Check PostgreSQL service status
   - Verify connection credentials
   - Test network connectivity

2. **Redis Connectivity Issues**  
   - Verify Redis service is running
   - Check cluster configuration
   - Test Redis authentication

3. **Directus Health Failures**
   - Verify Directus service status
   - Check admin credentials
   - Test API endpoints

4. **Schema Validation Errors**
   - Review migration scripts
   - Check database permissions
   - Validate table structures

### Log Locations
- **Main Status Log**: `/tmp/auriel-ai-status-db.log`
- **Coordination File**: `/tmp/auriel-ai-terminal-coordination.json`
- **PostgreSQL Optimization**: `/tmp/postgresql_config_backup_*.json`
- **Schema Validation**: `/tmp/auriel-ai-schema-validation.json`
- **Migration Scripts**: `/tmp/auriel-ai-schema-migration.sql`

## Security Considerations

Terminal 5 handles sensitive database operations:
- Database credentials are read from environment variables
- All database connections use secure authentication
- Coordination files have restricted permissions
- Sensitive data is not logged in plain text
- Database modifications are logged for audit trails

## Future Enhancements

Planned improvements for Terminal 5:
- **Automated Schema Migration**: Apply schema fixes automatically
- **Performance Baselining**: Track performance trends over time
- **Predictive Alerting**: Alert on performance degradation trends
- **Multi-Database Support**: Extend monitoring to additional databases
- **Cloud Integration**: Support for cloud database services