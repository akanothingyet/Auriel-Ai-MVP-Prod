# Redis Cluster Guide for Auriel AI

## Overview

The Auriel AI Redis cluster is designed to provide high-performance caching for 52 AI systems, video processing, and real-time features. It consists of specialized Redis instances optimized for different workloads.

## Architecture

### Redis Instances

1. **Master Instance** (`redis-master:6379`)
   - General purpose caching
   - Analytics and dashboard data
   - Search results
   - 4GB memory allocation

2. **Video Processing Instance** (`redis-video-cache:6380`)
   - Video metadata and frames
   - Clip segments and processing results
   - 8GB memory allocation (largest for video data)

3. **AI Systems Instance** (`redis-ai-cache:6381`)
   - AI model results and predictions
   - Feature extractions from 52 AI systems
   - Machine learning outputs
   - 6GB memory allocation

4. **Session Instance** (`redis-session:6382`)
   - User sessions and authentication
   - Real-time updates and WebSocket data
   - 2GB memory allocation

### High Availability

- **Redis Sentinel**: 3 sentinel instances monitor master health
- **Automatic Failover**: Sentinels manage failover to replicas
- **Read Replicas**: Each instance has read replicas for load distribution

## Configuration Files

### Main Configuration
- `/config/redis/redis-cluster.conf` - Main Redis configuration
- `/config/redis/redis-video-cache.conf` - Video processing optimizations
- `/config/redis/redis-ai-cache.conf` - AI systems optimizations
- `/config/redis/redis-session.conf` - Session and real-time optimizations
- `/config/redis/sentinel.conf` - Sentinel configuration

### Docker Compose
- `/deployment/docker/infrastructure/docker-compose.redis-cluster.yml`

## Cache Routing Strategy

The system automatically routes cache operations to appropriate instances:

```python
# Video-related data → Video Instance
cache.set("video_metadata", video_id, metadata)
cache.set("video_frames", video_id, frames)
cache.set("video_clips", video_id, clips)

# AI-related data → AI Instance  
cache.set("ai_model_results", model_id, results)
cache.set("ai_features", video_id, features)
cache.set("ai_predictions", video_id, predictions)

# Session data → Session Instance
cache.set("user_session", user_id, session_data)
cache.set("realtime_updates", user_id, updates)

# General data → Master Instance
cache.set("analytics_dashboard", "daily", analytics)
cache.set("search_results", query, results)
```

## Performance Optimizations

### Memory Management
- **LFU Eviction**: Uses Least Frequently Used for AI/video data
- **LRU Eviction**: Uses Least Recently Used for session data
- **Memory Limits**: Enforced per instance to prevent OOM
- **Active Defragmentation**: Reduces memory fragmentation

### Connection Pooling
- **Max Connections**: 2000 per instance for AI workloads
- **Connection Timeout**: 5s with retry on timeout
- **Keep-Alive**: TCP keep-alive enabled

### Persistence
- **RDB Snapshots**: Periodic saves for data safety
- **AOF Logging**: Append-only file for durability
- **Background Saves**: Non-blocking persistence operations

## Monitoring and Alerting

### Health Monitoring
```bash
# Check cluster health
./scripts/redis_cluster_manager.sh health

# Show detailed metrics
./scripts/redis_cluster_manager.sh metrics

# Continuous monitoring
./scripts/redis_cluster_manager.sh monitor 3600 60
```

### Key Metrics
- **Hit Rate**: Target >80% for optimal performance
- **Memory Usage**: Alert at 85% capacity
- **Fragmentation Ratio**: Keep below 2.0
- **Connection Count**: Monitor against limits
- **Operations per Second**: Track throughput

### Alerting Thresholds
- Memory usage >85%
- Hit rate <80%
- Fragmentation ratio >2.0
- Connection usage >80%
- Instance unavailable

## Backup and Recovery

### Automated Backups
```bash
# Create full backup
python3 scripts/redis_backup_manager.py backup --type all

# Schedule automatic backups every 6 hours
python3 scripts/redis_backup_manager.py schedule --interval 6

# List available backups
python3 scripts/redis_backup_manager.py list

# Restore from backup
python3 scripts/redis_backup_manager.py restore ai backup_file.json.gz
```

### Backup Types
1. **RDB Snapshots**: Binary snapshots of data
2. **AOF Files**: Append-only transaction logs
3. **Logical Backups**: JSON exports of all keys

### Retention Policy
- **Default Retention**: 30 days
- **Automatic Cleanup**: Removes old backups
- **Configurable**: Adjust retention period as needed

## Deployment and Management

### Starting the Cluster
```bash
# Start all instances
./scripts/redis_cluster_manager.sh start

# Check status
./scripts/redis_cluster_manager.sh status

# Verify health
./scripts/redis_cluster_manager.sh health
```

### Stopping the Cluster
```bash
# Stop all instances
./scripts/redis_cluster_manager.sh stop

# Restart cluster
./scripts/redis_cluster_manager.sh restart
```

### Connecting to Instances
```bash
# Connect to master
./scripts/redis_cluster_manager.sh connect master

# Connect to AI instance
./scripts/redis_cluster_manager.sh connect ai

# Connect to video instance
./scripts/redis_cluster_manager.sh connect video

# Connect to session instance
./scripts/redis_cluster_manager.sh connect session
```

### Viewing Logs
```bash
# All instances
./scripts/redis_cluster_manager.sh logs

# Specific instance
./scripts/redis_cluster_manager.sh logs video 200

# Follow logs in real-time
./scripts/redis_cluster_manager.sh logs ai 100
```

## Security

### Authentication
- **Password Protection**: All instances require authentication
- **Environment Variables**: Passwords stored in `.env` files
- **Network Isolation**: Instances run in private Docker network

### Access Control
- **Protected Mode**: Enabled on all instances
- **Bind Configuration**: Limited to container network
- **Connection Limits**: Prevents resource exhaustion

## Troubleshooting

### Common Issues

#### High Memory Usage
```bash
# Check memory stats
./scripts/redis_cluster_manager.sh metrics

# Check fragmentation
redis-cli -p 6379 -a $REDIS_PASSWORD INFO memory | grep fragmentation

# Trigger defragmentation
redis-cli -p 6379 -a $REDIS_PASSWORD MEMORY DOCTOR
```

#### Low Hit Rate
```bash
# Check cache statistics
python3 scripts/redis_health_monitor.py --report-only

# Analyze cache patterns
redis-cli -p 6379 -a $REDIS_PASSWORD --latency-history -i 1

# Review TTL settings
redis-cli -p 6379 -a $REDIS_PASSWORD --scan --pattern "*" | head -20
```

#### Connection Issues
```bash
# Check network connectivity
docker network inspect auriel-network

# Verify service health
docker-compose -f deployment/docker/infrastructure/docker-compose.redis-cluster.yml ps

# Check container logs
docker logs auriel-redis-master
```

#### Performance Issues
```bash
# Monitor slow queries
redis-cli -p 6379 -a $REDIS_PASSWORD SLOWLOG GET 10

# Check CPU usage
docker stats auriel-redis-master

# Monitor network I/O
docker exec auriel-redis-master cat /proc/net/dev
```

### Recovery Procedures

#### Instance Failure
1. Check instance health: `./scripts/redis_cluster_manager.sh health`
2. Review logs: `./scripts/redis_cluster_manager.sh logs failed_instance`
3. Restart instance: `docker restart auriel-redis-failed_instance`
4. Verify recovery: `./scripts/redis_cluster_manager.sh health`

#### Data Corruption
1. Stop affected instance
2. Restore from latest backup: `python3 scripts/redis_backup_manager.py restore instance backup.json.gz`
3. Start instance
4. Verify data integrity

#### Complete Cluster Failure
1. Stop all instances: `./scripts/redis_cluster_manager.sh stop`
2. Restore from backups for each instance
3. Start cluster: `./scripts/redis_cluster_manager.sh start`
4. Verify all services: `./scripts/redis_cluster_manager.sh health`

## Scaling

### Horizontal Scaling
```bash
# Add more replicas
./scripts/redis_cluster_manager.sh scale up 3

# Remove replicas
./scripts/redis_cluster_manager.sh scale down 1
```

### Vertical Scaling
1. Update memory limits in docker-compose.yml
2. Update Redis maxmemory configuration
3. Restart cluster: `./scripts/redis_cluster_manager.sh restart`

## Integration with Auriel AI

### Cache Usage in Code
```python
from src.core.cache.redis_cache import RedisCache

# Initialize cache
cache = RedisCache()

# Video processing
video_metadata = cache.get("video_metadata", video_id)
if not video_metadata:
    video_metadata = process_video(video_id)
    cache.set("video_metadata", video_id, video_metadata)

# AI predictions
ai_results = cache.get("ai_predictions", f"{model_id}:{video_id}")
if not ai_results:
    ai_results = run_ai_model(model_id, video_data)
    cache.set("ai_predictions", f"{model_id}:{video_id}", ai_results)

# Session management
session_data = cache.get("user_session", user_id)
cache.set("user_session", user_id, updated_session, ttl=3600)
```

### Cache Invalidation
```python
# Invalidate video-related cache when video is updated
cache.invalidate_video_cache(video_id)

# Invalidate user cache when user data changes
cache.invalidate_user_cache(user_id)

# Invalidate specific patterns
cache.invalidate("ai:model:face_detection:*", reason="model_updated")
```

## Maintenance

### Regular Tasks
1. **Daily**: Monitor health and performance metrics
2. **Weekly**: Review cache hit rates and optimization opportunities
3. **Monthly**: Analyze backup integrity and retention policies
4. **Quarterly**: Performance tuning and capacity planning

### Configuration Updates
1. Update configuration files
2. Test in development environment
3. Create backup before applying changes
4. Apply updates: `./scripts/redis_cluster_manager.sh update-config`
5. Monitor for issues after deployment

### Capacity Planning
- Monitor memory usage trends
- Plan for 52 AI systems growth
- Consider video processing volume increases
- Evaluate need for additional instances

## Best Practices

### Development
- Use appropriate cache types for data patterns
- Set reasonable TTL values
- Implement proper error handling for cache misses
- Test cache invalidation scenarios

### Operations
- Regular health monitoring
- Automated backup verification
- Disaster recovery testing
- Performance baseline establishment

### Security
- Regular password rotation
- Network security audits
- Access logging and monitoring
- Encryption for sensitive data

## Support and Contacts

For Redis cluster issues:
1. Check this documentation
2. Review logs and metrics
3. Consult troubleshooting section
4. Contact platform team if needed

## Version History

- **v1.0**: Initial Redis cluster implementation
- **v1.1**: Added specialized instances for AI and video
- **v1.2**: Enhanced monitoring and backup capabilities
- **v1.3**: Performance optimizations for 52 AI systems