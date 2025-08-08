# Auriel AI Unified Docker Configuration

This directory contains the consolidated Docker configuration for Auriel AI, replacing the previous 33+ scattered compose files with a unified, production-ready architecture.

## Quick Start

```bash
# Copy environment template and configure
cp environments/.env.template environments/.env.development
# Edit the .env.development file with your settings

# Start development environment
./deploy.sh start

# Check service status
./deploy.sh status

# View logs
./deploy.sh logs

# Stop all services
./deploy.sh stop
```

## Architecture Overview

### Service Distribution

#### Terminal 5: Database Foundation Services
- **PostgreSQL**: Primary database with optimized configuration
- **pgBouncer**: Connection pooling for performance
- **Redis Cluster**: Master/replica setup with Sentinel for high availability

#### Control Plane Services
- **Directus**: Visual editor and control plane (Port 8055)
- **Supabase Stack**: Complete self-hosted setup
  - Kong API Gateway (Port 54321)
  - GoTrue Authentication
  - Realtime subscriptions
  - Storage API
  - PostgREST
  - Studio (Port 54323)

#### Frontend Services
- **Next.js Frontend**: Main UI application (Port 3000)
  - Built from ui-dashboard directory
  - Production-ready Next.js application
  - Connected to Supabase and Directus
  - Health checks enabled at /api/health
- **WebSocket Server**: Real-time updates (Port 8090)
  - Real-time progress updates for video processing
  - Connected to Redis for pub/sub messaging
  - WebSocket connectivity at ws://localhost:8090

#### Core Application Services
- **Auriel AI**: Main application server (Port 5003)
- **AI Orchestration**: AI system coordination (Port 8001)
- **MCP Server**: Claude Code integration (Port 8080)

#### Video Processing Pipeline
- **AI Video Processor**: Core video processing engine
  - Handles video upload and processing workflows
  - AI-powered clip generation and analysis
  - Connected to AI Orchestration service
  - Shared volumes for upload and processed content
- **Video Queue Manager**: Job queue management
  - Redis-based job queue for video processing tasks
  - Manages processing workload and prioritization
  - Connected to PostgreSQL for job tracking
- **WebSocket Server**: Real-time progress updates
  - Live progress updates for video processing
  - Real-time notifications for clip generation
  - Connected to Redis for pub/sub messaging

#### AI/ML Infrastructure
- **MinIO**: S3-compatible storage (Ports 9000-9001)
- **Model Manager**: MLflow integration (Port 8002)

#### Monitoring & Observability
- **Prometheus**: Metrics collection (Port 9090)
- **Grafana**: Visualization dashboards (Port 3001)
- **Loki**: Log aggregation (Port 3100)
- **nginx**: Reverse proxy (Ports 80, 443)

## Environment Configurations

### Development Environment
```bash
./deploy.sh start --env development
```
- All services exposed for development access
- Hot reload enabled for application code
- Debug logging enabled
- Simple passwords for easy access

### Production Environment
```bash
./deploy.sh start --env production --profile production
```
- Security hardening enabled
- Services not exposed directly (nginx proxy only)
- Resource limits and replicas configured
- SSL/TLS termination
- Enhanced logging and monitoring

### Monitoring Only
```bash
./deploy.sh start --profile monitoring
```
- Prometheus, Grafana, Loki stack only
- Useful for monitoring existing services

### AI Services
```bash
./deploy.sh start --profile ai-services
```
- Enable GPU-accelerated AI/ML services
- Model Manager, CLIP server, etc.

## Deployment Commands

### Basic Operations
```bash
# Start all services
./deploy.sh start

# Start specific service
./deploy.sh start --service postgres

# Stop all services
./deploy.sh stop

# Restart all services
./deploy.sh restart

# Show service status
./deploy.sh status
```

### Logging & Debugging
```bash
# Show logs for all services
./deploy.sh logs

# Show logs for specific service
./deploy.sh logs --service postgres

# Follow logs in real-time
./deploy.sh logs --follow

# Follow logs for specific service
./deploy.sh logs --service auriel-ai --follow
```

### Maintenance Operations
```bash
# Health check all services
./deploy.sh health

# Clean up containers and volumes
./deploy.sh clean

# Reset everything (destructive)
./deploy.sh reset

# Backup database and volumes
./deploy.sh backup

# Update and rebuild services
./deploy.sh update
```

## Configuration Files

### Environment Variables
- `environments/.env.template`: Template with all required variables
- `environments/.env.development`: Development configuration
- `environments/.env.production`: Production configuration

### Docker Compose Files
- `docker-compose.yml`: Main configuration with all services
- `docker-compose.override.yml`: Development overrides (auto-loaded)
- `docker-compose.prod.yml`: Production overrides

### Service Configurations
- `config/postgres/`: PostgreSQL configuration files
- `config/redis/`: Redis cluster and Sentinel configuration
- `config/nginx/`: Reverse proxy configuration
- `config/prometheus/`: Monitoring configuration
- `config/grafana/`: Dashboard configuration

## Network Architecture

All services run on a single bridge network (`auriel-network`) for simplified service discovery and communication:

```
auriel-network (bridge)
├── postgres (5432)
├── pgbouncer (6432)
├── redis-master (6379)
├── redis-replica1 (6380)
├── redis-sentinel (26379)
├── directus (8055)
├── kong (54321)
├── auriel-ai (5003)
├── ai-orchestration (8001)
├── mcp-server (8080)
├── minio (9000-9001)
└── monitoring services
```

## Volume Management

Named volumes ensure data persistence:

### Database Volumes
- `auriel-postgres-data`: PostgreSQL data
- `auriel-redis-master-data`: Redis master data
- `auriel-redis-replica1-data`: Redis replica data
- `auriel-sentinel-data`: Sentinel configuration

### Application Volumes
- `auriel-app-data`: Application data
- `auriel-app-logs`: Application logs
- `auriel-uploads`: User uploads
- `auriel-processed`: Processed content

### Service Volumes
- `auriel-directus-uploads`: Directus uploads
- `auriel-minio-data`: Object storage
- `auriel-model-cache`: AI model cache

### Monitoring Volumes
- `auriel-prometheus-data`: Metrics data
- `auriel-grafana-data`: Dashboard data
- `auriel-loki-data`: Log data

## Resource Allocation

### Production Resource Limits

#### Database Tier
- **PostgreSQL**: 4GB RAM, 2 CPU cores
- **Redis Cluster**: 2GB RAM, 1 CPU core each

#### Application Tier
- **Auriel AI**: 2GB RAM, 1 CPU core (2 replicas)
- **AI Orchestration**: 2GB RAM, 1 CPU core (2 replicas)
- **Directus**: 1GB RAM, 0.5 CPU cores

#### AI/ML Tier
- **Model Manager**: 4GB RAM, 2 CPU cores + GPU
- **CLIP Server**: GPU allocation required
- **MinIO**: 1GB RAM, 0.5 CPU cores

## Security Features

### Network Security
- Single bridge network with controlled access
- No unnecessary port exposure in production
- nginx reverse proxy with rate limiting

### Authentication & Authorization
- JWT-based authentication
- Service-to-service authentication
- Redis and PostgreSQL password protection

### Data Protection
- Volume encryption support
- Backup encryption
- SSL/TLS termination at nginx

## Health Monitoring

### Health Checks
All services include comprehensive health checks:
- Database connectivity verification
- API endpoint validation
- Resource utilization monitoring

### Monitoring Stack
- **Prometheus**: Metrics collection with alerts
- **Grafana**: Visual dashboards and notifications
- **Loki**: Centralized log aggregation
- **AlertManager**: Alert routing and escalation

## Troubleshooting

### Common Issues

#### Services Won't Start
```bash
# Check logs
./deploy.sh logs --service <service-name>

# Check resource usage
docker stats

# Verify environment configuration
cat environments/.env.development
```

#### Database Connection Issues
```bash
# Check PostgreSQL health
./deploy.sh logs --service postgres

# Test connection directly
docker exec -it auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT 1;"

# Check pgBouncer status
docker exec -it auriel-pgbouncer psql -h localhost -p 6432 -U postgres -d auriel_ai_db -c "SHOW STATS;"
```

#### Memory Issues
```bash
# Check resource usage
docker stats

# Restart services with clean state
./deploy.sh restart

# Clean up unused resources
docker system prune -f
```

#### Frontend Connection Issues
```bash
# Check frontend health
curl http://localhost:3000/api/health

# View frontend logs
docker logs auriel-frontend

# Restart frontend
docker-compose restart frontend
```

#### Video Processing Issues
```bash
# Check video processor status
docker logs auriel-video-processor

# Monitor queue
docker exec auriel-video-queue redis-cli -a ${REDIS_PASSWORD} llen video_processing

# Check WebSocket connectivity
wscat -c ws://localhost:8090
```

### Debug Mode

Enable debug logging by setting in your environment file:
```bash
LOG_LEVEL=debug
FLASK_DEBUG=1
```

## Migration from Old Setup

The old scattered Docker compose files have been consolidated. If you're migrating:

1. **Backup existing data**:
   ```bash
   ./deploy.sh backup
   ```

2. **Stop old services**:
   ```bash
   # Stop services using old compose files
   docker-compose -f old-compose-file.yml down
   ```

3. **Update configuration**:
   ```bash
   cp environments/.env.template environments/.env.development
   # Edit with your existing configuration
   ```

4. **Start new unified setup**:
   ```bash
   ./deploy.sh start
   ```

## Performance Tuning

### Database Optimization
- PostgreSQL configuration optimized for mixed workloads
- Connection pooling via pgBouncer
- Read replicas for scaling

### Caching Strategy
- Redis cluster for high availability
- Application-level caching
- nginx proxy caching

### Resource Management
- Container resource limits prevent resource contention
- Health checks ensure service reliability
- Monitoring provides performance insights

## Support & Maintenance

### Regular Maintenance
```bash
# Weekly health check
./deploy.sh health

# Monthly backup
./deploy.sh backup

# Update services
./deploy.sh update
```

### Log Rotation
Logs are automatically rotated to prevent disk space issues. Configure retention in:
- `config/loki/loki-config.yml`
- `config/prometheus/prometheus.yml`

### Scaling
For horizontal scaling, modify replicas in `docker-compose.prod.yml`:
```yaml
services:
  auriel-ai:
    deploy:
      replicas: 4  # Scale to 4 instances
```

---

This unified Docker configuration provides a production-ready, scalable foundation for Auriel AI that supports the 52 AI systems architecture and multi-terminal workflow requirements.