# Auriel AI MCP Infrastructure Setup Guide

This guide provides comprehensive instructions for setting up and managing the MCP (Model Context Protocol) infrastructure for Auriel AI's 52 AI systems.

## 🏗️ Architecture Overview

The MCP infrastructure consists of the following components organized by category:

### Core Database & Storage
- **PostgreSQL 15** - Primary database with vector extension support
- **pgBouncer** - Connection pooling for database optimization
- **Redis** - High-performance caching and session management

### Message Brokers & Event Streaming
- **RabbitMQ** - Message broker for inter-system communication
- **Apache Kafka** - Event streaming for high-throughput data processing
- **Zookeeper** - Coordination service for Kafka

### AI/ML Infrastructure
- **MLflow** - Experiment tracking and model registry
- **Milvus** - Vector database for embeddings and similarity search
- **MinIO** - S3-compatible object storage
- **etcd** - Distributed configuration store

### Workflow Orchestration
- **Temporal** - Durable workflow execution engine
- **Temporal Web** - Web UI for workflow management

### API Gateway & Networking
- **Kong** - API gateway with authentication and rate limiting
- **NGINX** - Reverse proxy and load balancer (optional)

### Monitoring & Observability
- **Prometheus** - Metrics collection and alerting
- **Grafana** - Visualization and dashboards
- **AlertManager** - Alert routing and notifications
- **Jaeger** - Distributed tracing
- **Various Exporters** - PostgreSQL, Redis, Node, and Container metrics

## 🚀 Quick Start

### Prerequisites

1. **Docker & Docker Compose**
   ```bash
   # Verify installation
   docker --version
   docker-compose --version
   ```

2. **System Requirements**
   - Minimum 8GB RAM (16GB recommended)
   - 50GB available disk space
   - Docker Desktop with at least 4GB memory allocation

### 1. Environment Setup

```bash
# Copy environment template
cp .env.mcp.template .env.mcp

# Edit configuration values
nano .env.mcp
```

**Required Environment Variables:**
```bash
# Database
POSTGRES_PASSWORD=your_secure_password

# Redis
REDIS_PASSWORD=your_redis_password

# RabbitMQ
RABBITMQ_PASSWORD=your_rabbitmq_password

# Monitoring
GRAFANA_ADMIN_PASSWORD=your_grafana_password
```

### 2. Start Infrastructure

```bash
# Make startup script executable
chmod +x scripts/start-mcp-infrastructure.sh

# Start all services
./scripts/start-mcp-infrastructure.sh
```

### 3. Verify Installation

The startup script will automatically:
- Create necessary directories
- Start services in the correct order
- Wait for health checks
- Display service endpoints
- Run connectivity tests

## 📊 Service Endpoints

After successful startup, services will be available at:

| Service | Endpoint | Description |
|---------|----------|-------------|
| PostgreSQL | `localhost:5432` | Direct database connection |
| pgBouncer | `localhost:6432` | Pooled database connection |
| Redis | `localhost:6379` | Cache and session store |
| RabbitMQ Management | `http://localhost:15672` | Message broker UI |
| Kafka | `localhost:9092` | Event streaming |
| MLflow | `http://localhost:5000` | ML experiment tracking |
| Milvus | `localhost:19530` (gRPC)<br>`http://localhost:9091` (HTTP) | Vector database |
| MinIO Console | `http://localhost:9001` | Object storage UI |
| Temporal gRPC | `localhost:7233` | Workflow engine API |
| Temporal Web | `http://localhost:8088` | Workflow management UI |
| Kong Proxy | `http://localhost:8000` | API gateway |
| Kong Admin | `http://localhost:8001` | Gateway configuration |
| Prometheus | `http://localhost:9090` | Metrics and monitoring |
| Grafana | `http://localhost:3001` | Dashboards and visualization |
| AlertManager | `http://localhost:9093` | Alert management |
| Jaeger | `http://localhost:16686` | Distributed tracing |

## 🔧 Configuration Details

### Database Configuration

**PostgreSQL** is configured with:
- 4GB memory optimization
- Vector extension support
- Statement statistics tracking
- Optimized for AI workloads

**Connection Pooling** via pgBouncer:
- Transaction-level pooling
- 25 default pool size
- 1000 max client connections

### Message Brokers

**RabbitMQ** includes:
- Pre-configured exchanges and queues for AI systems
- Video processing workflows
- System event routing
- Management UI for monitoring

**Kafka** setup:
- 8 partitions for parallel processing
- 1-week retention policy
- JMX metrics enabled

### AI/ML Services

**MLflow** configuration:
- PostgreSQL backend store
- Artifact storage in `/mlflow/artifacts`
- Experiment tracking for all 52 AI systems

**Milvus** vector database:
- 2GB cache for embeddings
- GPU acceleration ready
- Integrated with MinIO for storage

### Monitoring Stack

**Prometheus** collects metrics from:
- PostgreSQL (via postgres_exporter)
- Redis (via redis_exporter)
- System metrics (via node_exporter)
- Container metrics (via cAdvisor)
- All application services

**Grafana** includes:
- Pre-configured data sources
- Dashboard provisioning
- Alert visualization

## 🛠️ Management Commands

### Service Management

```bash
# Start all services
./scripts/start-mcp-infrastructure.sh

# Stop all services
./scripts/start-mcp-infrastructure.sh stop

# Restart all services
./scripts/start-mcp-infrastructure.sh restart

# Check service status
./scripts/start-mcp-infrastructure.sh status

# Run health checks
./scripts/start-mcp-infrastructure.sh health
```

### Individual Service Commands

```bash
# Start specific services
docker-compose -f docker-compose.mcp.yml up -d postgres redis-master

# View logs
docker-compose -f docker-compose.mcp.yml logs -f mlflow

# Scale services
docker-compose -f docker-compose.mcp.yml up -d --scale redis-master=3

# Execute commands in containers
docker-compose -f docker-compose.mcp.yml exec postgres psql -U postgres -d auriel_ai_db
```

### Monitoring Commands

```bash
# View all container stats
docker stats

# Check resource usage
docker system df

# View network information
docker network ls
docker network inspect mcp-network
```

## 🔍 Troubleshooting

### Common Issues

1. **Services failing to start**
   ```bash
   # Check Docker resources
   docker system info
   
   # Increase Docker memory allocation in Docker Desktop settings
   # Recommended: 6GB+ for full stack
   ```

2. **Database connection issues**
   ```bash
   # Test PostgreSQL connectivity
   docker-compose -f docker-compose.mcp.yml exec postgres pg_isready -U postgres
   
   # Check pgBouncer status
   docker-compose -f docker-compose.mcp.yml logs pgbouncer
   ```

3. **Memory issues**
   ```bash
   # Monitor memory usage
   docker stats --no-stream
   
   # Adjust resource limits in docker-compose.mcp.yml
   ```

4. **Network connectivity**
   ```bash
   # Check network configuration
   docker network inspect mcp-network
   
   # Test service connectivity
   docker-compose -f docker-compose.mcp.yml exec redis-master redis-cli ping
   ```

### Log Analysis

```bash
# View aggregated logs
docker-compose -f docker-compose.mcp.yml logs --tail=100

# Follow logs for specific service
docker-compose -f docker-compose.mcp.yml logs -f prometheus

# Search logs for errors
docker-compose -f docker-compose.mcp.yml logs | grep -i error
```

### Performance Tuning

1. **Database Optimization**
   - Monitor query performance via pg_stat_statements
   - Adjust PostgreSQL configuration in `config/postgres/postgresql.conf`
   - Use pgBouncer for connection pooling

2. **Redis Optimization**
   - Monitor memory usage and eviction policies
   - Adjust `maxmemory` settings in Redis configuration
   - Use appropriate data structures for AI models

3. **Resource Allocation**
   - Monitor container resource usage
   - Adjust memory and CPU limits in compose file
   - Scale services horizontally as needed

## 🔐 Security Considerations

### Access Control
- Change default passwords in `.env.mcp`
- Use strong, unique passwords for all services
- Enable authentication for all web interfaces

### Network Security
- Services communicate via isolated Docker network
- API Gateway provides centralized access control
- Consider enabling TLS for production deployments

### Data Protection
- Regular database backups
- Encrypt sensitive environment variables
- Implement proper secret management

## 📈 Scaling Strategies

### Horizontal Scaling
```bash
# Scale Redis for high availability
docker-compose -f docker-compose.mcp.yml up -d --scale redis-master=3

# Scale Kafka brokers
docker-compose -f docker-compose.mcp.yml up -d --scale kafka=3
```

### Vertical Scaling
- Increase memory and CPU limits in compose file
- Optimize service configurations for higher throughput
- Monitor resource utilization and adjust accordingly

### Production Considerations
- Use external managed databases for critical services
- Implement proper backup and disaster recovery
- Set up monitoring and alerting for production environments
- Consider Kubernetes deployment for large-scale operations

## 🚨 Backup and Recovery

### Database Backups
```bash
# Manual PostgreSQL backup
docker-compose -f docker-compose.mcp.yml exec postgres pg_dump -U postgres auriel_ai_db > backup.sql

# Automated backup script
./scripts/backup-databases.sh
```

### Configuration Backups
```bash
# Backup all configurations
tar -czf mcp-config-backup.tar.gz config/ .env.mcp docker-compose.mcp.yml
```

### Disaster Recovery
1. Stop all services
2. Restore database from backup
3. Restore configuration files
4. Restart services using startup script

## 📚 Additional Resources

- [MLflow Documentation](https://mlflow.org/docs/latest/index.html)
- [Milvus Documentation](https://milvus.io/docs)
- [Temporal Documentation](https://docs.temporal.io/)
- [RabbitMQ Management](https://www.rabbitmq.com/management.html)
- [Prometheus Configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)
- [Grafana Dashboards](https://grafana.com/docs/grafana/latest/)

## 🆘 Support

For issues specific to the MCP infrastructure:
1. Check the troubleshooting section above
2. Review service logs for error messages
3. Verify system resources and Docker configuration
4. Consult individual service documentation

## 📋 Maintenance Schedule

### Daily
- Monitor service health via Grafana
- Check disk space and memory usage
- Review error logs

### Weekly
- Update Docker images
- Review performance metrics
- Backup configurations

### Monthly
- Database maintenance and optimization
- Security updates
- Capacity planning review