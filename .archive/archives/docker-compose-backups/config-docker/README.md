# Auriel AI - Consolidated Docker Deployment

This directory contains the **unified and production-ready** Docker setup for the complete Auriel AI platform, consolidating all previously scattered Docker configurations into a single, comprehensive deployment.

## 🎯 What's Included

### Core Services (Always Running)
- **PostgreSQL 15** + **pgBouncer** - Optimized database with connection pooling
- **Redis Cluster** - Multi-instance setup (AI models, video processing, sessions)
- **Directus** - Control plane and visual content management
- **Complete Supabase Stack** - Self-hosted with all components
- **AI Orchestration Service** - **52 AI systems** integration
- **MCP Server** - Claude Code integration
- **Video Processing Pipeline** - AI-powered video analysis and clip generation
- **Frontend Dashboard** - Next.js application
- **WebSocket Server** - Real-time updates

### Optional Services (Profiles)
- **Monitoring Stack** (`--profile monitoring`)
  - Prometheus metrics collection
  - Grafana dashboards
  - Loki log aggregation
- **Production Stack** (`--profile production`)
  - Nginx reverse proxy with SSL
  - Enhanced security configurations

## 🚀 Quick Start

### 1. Initial Setup
```bash
# Navigate to the consolidated docker directory
cd config/docker

# Copy and customize environment variables
cp .env.template .env
# Edit .env with your actual values
```

### 2. Deploy Core Platform
```bash
# Run the deployment script
./scripts/deploy.sh

# Or manually with docker-compose
docker-compose up -d
```

### 3. Optional: Add Monitoring
```bash
# Deploy with monitoring stack
docker-compose --profile monitoring up -d
```

### 4. Optional: Production Setup
```bash
# Deploy with production configurations
docker-compose --profile production up -d
```

## 📋 Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend Dashboard** | http://localhost:3000 | Main user interface |
| **Directus Admin** | http://localhost:8055 | Content management |
| **Supabase Studio** | http://localhost:54323 | Database admin |
| **Supabase API** | http://localhost:54321 | API gateway |
| **AI Orchestration** | http://localhost:8001 | 52 AI systems |
| **MCP Server** | http://localhost:8080 | Claude integration |
| **MinIO Console** | http://localhost:9001 | Object storage |
| **Prometheus** | http://localhost:9090 | Metrics (monitoring profile) |
| **Grafana** | http://localhost:3001 | Dashboards (monitoring profile) |

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Nginx (Production)                       │
├─────────────────────────────────────────────────────────────────┤
│  Frontend (3000)  │  Directus (8055)  │  Supabase (54321)     │
├─────────────────────────────────────────────────────────────────┤
│         AI Orchestration (8001) - 52 AI Systems                │
│         MCP Server (8080) - Claude Integration                 │
├─────────────────────────────────────────────────────────────────┤
│  Video Processor  │  Queue Manager   │  WebSocket Server      │
├─────────────────────────────────────────────────────────────────┤
│  PostgreSQL + pgBouncer  │  Redis Cluster  │  MinIO Storage   │
├─────────────────────────────────────────────────────────────────┤
│       Monitoring: Prometheus + Grafana + Loki (Optional)       │
└─────────────────────────────────────────────────────────────────┘
```

## 🧠 52 AI Systems Integration

The AI Orchestration service provides access to 52 specialized AI systems organized into categories:

- **Video Analysis** (4 systems) - Scene detection, object recognition, motion tracking, quality assessment
- **Audio Processing** (4 systems) - Speech recognition, music analysis, noise reduction, classification
- **Content Generation** (4 systems) - Text, image, video, and audio synthesis
- **NLP Processing** (4 systems) - Sentiment analysis, entity extraction, summarization, translation
- **Computer Vision** (4 systems) - Face detection, OCR, image classification, style transfer
- **Recommendation** (3 systems) - Content recommendation, user preferences, trend analysis
- **Optimization** (3 systems) - Performance, resource allocation, quality optimization
- **Security** (3 systems) - Content moderation, privacy protection, access control
- **Analytics** (3 systems) - Usage analytics, performance metrics, user behavior
- **Automation** (3 systems) - Workflow automation, batch processing, scheduling
- **Integration** (3 systems) - API management, data synchronization, error handling
- **Monitoring** (3 systems) - Health monitoring, alert system, logging
- **Personalization** (3 systems) - User personalization, content adaptation, preference learning
- **Additional specialized systems** (14+ systems) - Various domain-specific AI capabilities

## 📁 Directory Structure

```
config/docker/
├── docker-compose.yml          # Main orchestration file
├── .env.template              # Environment variables template
├── README.md                  # This file
├── dockerfiles/               # Custom Dockerfiles
│   ├── Dockerfile.ai          # AI Orchestration service
│   ├── Dockerfile.mcp         # MCP Server
│   ├── Dockerfile.video       # Video processing
│   ├── Dockerfile.queue       # Queue management
│   └── Dockerfile.websocket   # WebSocket server
├── config/                    # Service configurations
│   ├── nginx/                 # Nginx configurations
│   ├── redis/                 # Redis configurations
│   ├── postgres/              # PostgreSQL configurations
│   ├── kong/                  # Kong API gateway
│   ├── prometheus/            # Monitoring configurations
│   └── grafana/               # Dashboard configurations
├── scripts/                   # Deployment scripts
│   ├── deploy.sh              # Main deployment script
│   └── ai-orchestrator-startup.sh # AI service startup
└── sql/                       # Database initialization scripts
```

## 🔧 Management Commands

### Service Management
```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d [service-name]

# Stop all services
docker-compose down

# View service status
docker-compose ps

# View logs
docker-compose logs -f [service-name]

# Restart service
docker-compose restart [service-name]
```

### Debugging
```bash
# Check service health
docker-compose ps

# View real-time logs
docker-compose logs -f

# Execute commands in running container
docker-compose exec [service-name] bash

# Check AI systems status
curl http://localhost:8001/health
```

### Maintenance
```bash
# Update images
docker-compose pull

# Rebuild services
docker-compose build --no-cache

# Clean up unused resources
docker system prune -a
```

## 🔒 Security Configuration

### Production Deployment
1. **Update all passwords** in `.env` file
2. **Configure SSL certificates** in `config/nginx/ssl/`
3. **Set up firewall rules** for exposed ports
4. **Enable monitoring** with `--profile monitoring`
5. **Review CORS settings** in Kong configuration

### Environment Variables
Key security variables to customize:
- `POSTGRES_PASSWORD` - Database password
- `REDIS_PASSWORD` - Redis authentication
- `JWT_SECRET` - JWT signing key
- `DIRECTUS_KEY` & `DIRECTUS_SECRET` - Directus security
- `ADMIN_PASSWORD` - Admin account password
- `MINIO_ROOT_PASSWORD` - Object storage password

## 📊 Performance Optimization

### Resource Allocation
Services are configured with resource limits:
- **PostgreSQL**: 4GB RAM, 2 CPUs
- **AI Orchestration**: 4GB RAM, 2 CPUs
- **Redis Cluster**: 6GB total RAM
- **Video Processing**: 4GB RAM, 2 CPUs

### Scaling Options
- **Horizontal scaling**: Add Redis replicas
- **Load balancing**: Nginx upstream configuration
- **AI scaling**: Increase `MAX_CONCURRENT_AI_JOBS`
- **Database scaling**: pgBouncer connection pooling

## 🆘 Troubleshooting

### Common Issues
1. **Port conflicts**: Check if ports are already in use
2. **Memory issues**: Increase Docker memory limits
3. **Network issues**: Ensure `auriel-network` exists
4. **Permission issues**: Check file permissions on config files

### Health Checks
All services include health checks. Unhealthy services will show in:
```bash
docker-compose ps
```

### Log Analysis
- **Application logs**: `docker-compose logs -f [service]`
- **Database logs**: `docker-compose logs -f postgres`
- **AI systems logs**: `docker-compose logs -f ai-orchestration`

## 🔄 Migration from Old Setups

This consolidated setup replaces:
- `/docker/` directory setup
- `/auriel-ai-platform/` setup  
- `/auriel-ai-docker-package-mac/` setup

After verifying the consolidated setup works:
1. Stop old deployments
2. Migrate data if needed
3. Archive old configurations
4. Update any references to point to `config/docker/`

## 🚀 Production Deployment Checklist

- [ ] Customize `.env` with production values
- [ ] Set up SSL certificates
- [ ] Configure firewall rules
- [ ] Enable monitoring profile
- [ ] Set up backup strategy
- [ ] Configure log rotation
- [ ] Test all health endpoints
- [ ] Verify AI systems functionality
- [ ] Set up alerting
- [ ] Document access credentials

## 📞 Support

For issues with this consolidated setup:
1. Check service logs: `docker-compose logs -f [service]`
2. Verify environment variables in `.env`
3. Ensure all dependencies are healthy
4. Check network connectivity between services

This consolidated setup provides a complete, production-ready deployment of the Auriel AI platform with all 52 AI systems integrated and ready for use.