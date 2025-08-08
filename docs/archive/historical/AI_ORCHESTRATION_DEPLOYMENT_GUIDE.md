# AI Orchestration Deployment Guide
## Complete Setup for 52 AI Systems Integration

### Overview
This guide will activate and deploy the complete AI orchestration system with all 52 AI intelligence systems for Auriel AI. The system provides:

- **Full AI Integration**: All 52 AI systems operational
- **Production API**: RESTful API for AI processing
- **GPU Acceleration**: Optimized for video processing
- **Redis Caching**: AI results caching system
- **Database Integration**: PostgreSQL with AI-specific schema
- **Batch Processing**: Concurrent AI video processing
- **Real-time Monitoring**: Performance metrics and system health

### Prerequisites
- Docker and Docker Compose installed
- At least 16GB RAM (32GB recommended)
- GPU support (optional but recommended)
- Python 3.9+ for testing scripts

### Quick Start

#### 1. Environment Setup
```bash
# Navigate to platform directory
cd auriel-ai-platform

# Create environment file (if not exists)
cp .env.example .env

# Edit environment variables
nano .env
```

Required environment variables:
```env
DB_PASSWORD=your_secure_database_password
REDIS_PASSWORD=AurielRedis2024
JWT_SECRET=your_jwt_secret_key_here
SUPABASE_ANON_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
DIRECTUS_KEY=your_directus_key
DIRECTUS_SECRET=your_directus_secret
ADMIN_EMAIL=admin@auriel.ai
ADMIN_PASSWORD=secure_admin_password
```

#### 2. Deploy AI Orchestration System
```bash
# Start all services
docker-compose up -d

# Verify deployment
python3 ../check_ai_deployment_status.py

# Wait for all services to initialize (2-3 minutes)
docker-compose logs -f ai-orchestrator
```

#### 3. Verify AI Systems
```bash
# Quick endpoint test
bash ../test_ai_orchestration_endpoints.sh

# Comprehensive AI systems test
python3 ../test_ai_orchestration_deployment.py

# Manual health check
curl http://localhost:8001/health
curl http://localhost:8001/ai/orchestration/status
```

### Service Architecture

#### Core Services
| Service | Port | Purpose |
|---------|------|---------|
| AI Orchestrator | 8001 | Main AI processing coordination |
| PostgreSQL | 5432 | Primary database |
| Redis AI Cache | 6381 | AI results caching |
| Redis Video Cache | 6380 | Video processing cache |
| Redis Session Cache | 6382 | User session management |
| Directus CMS | 8055 | Content management |
| Supabase Auth | 9999 | Authentication service |
| PostgREST API | 3000 | Database REST API |

#### AI System Categories
The orchestration engine manages 52 AI systems across categories:

1. **Core AI Systems (1-16)**
   - Intelligent video intake
   - Clip selection intelligence
   - Face/emotion analysis
   - Audio transcription
   - Pattern recognition
   - Visual learning systems

2. **Scene & Motion Intelligence (17-21)**
   - Scene detection
   - Object detection and tracking
   - Action recognition
   - Scene classification

3. **Text & Language Intelligence (22-27)**
   - OCR engine
   - Language detection
   - Caption generation
   - Hashtag intelligence
   - Script generation

4. **Visual Enhancement Systems (28-35)**
   - Thumbnail optimization
   - Color grading
   - Visual style matching
   - Quality optimization
   - Aesthetic scoring

5. **Trend & Analytics Systems (36-42)**
   - Trend forecasting
   - Cross-platform analysis
   - Market trend analysis
   - Performance analytics
   - Recommendation engine

6. **Quality Assessment Systems (43-47)**
   - VMAF integration
   - Perceptual quality
   - Compression optimization
   - Artifact detection

7. **Specialized Systems (48-52)**
   - Audio source separation
   - Multi-modal understanding
   - Edge deployment
   - Brand consistency

### API Endpoints

#### Health & Status
```bash
# System health check
GET /health

# AI orchestration status
GET /ai/orchestration/status

# List all AI systems
GET /ai/systems

# Resource utilization
GET /ai/orchestration/resources
```

#### Video Processing
```bash
# Process single video
POST /ai/orchestration/process
{
  "video_id": "uuid",
  "video_path": "/path/to/video.mp4",
  "platform_target": "tiktok",
  "priority": "high",
  "systems_required": ["intake", "clip_selection", "viral_intelligence"]
}

# Get processing result
GET /ai/orchestration/result/{request_id}

# Production AI processing
POST /ai/production/process
```

#### Batch Processing
```bash
# Create batch job
POST /ai/orchestration/batch
{
  "batch_name": "batch_001",
  "video_data": [{"video_id": "1", "video_path": "/path/1.mp4"}],
  "processing_config": {"platform_target": "tiktok"}
}

# Start batch processing
POST /ai/orchestration/batch/{batch_id}/start

# Get batch status
GET /ai/orchestration/batch/{batch_id}/status

# List all batches
GET /ai/orchestration/batches
```

### Database Schema

The system includes comprehensive database tables:

- `ai_processing_results` - AI processing results and metadata
- `ai_batch_jobs` - Batch processing job management
- `ai_system_status` - Individual AI system health tracking
- `ai_performance_metrics` - System performance data
- `ai_resource_utilization` - Resource usage tracking

### Monitoring & Debugging

#### Container Logs
```bash
# View AI orchestrator logs
docker-compose logs -f ai-orchestrator

# View all service logs
docker-compose logs

# Check service status
docker-compose ps
```

#### Health Monitoring
```bash
# Continuous health monitoring
watch -n 5 "curl -s http://localhost:8001/health | jq"

# AI systems status
curl -s http://localhost:8001/ai/orchestration/status | jq

# Performance metrics
curl -s http://localhost:8001/ai/production/performance | jq
```

#### Redis Monitoring
```bash
# Connect to AI cache Redis
docker exec -it $(docker-compose ps -q redis-ai-master) redis-cli -p 6381 -a AurielRedis2024

# Monitor Redis operations
docker exec -it $(docker-compose ps -q redis-ai-master) redis-cli -p 6381 -a AurielRedis2024 monitor
```

### Performance Optimization

#### Resource Allocation
- **CPU**: 4+ cores recommended for AI processing
- **Memory**: 16GB minimum, 32GB recommended
- **GPU**: CUDA-compatible GPU for acceleration
- **Storage**: SSD recommended for video processing

#### Scaling Configuration
```yaml
# docker-compose.yml - AI Orchestrator scaling
ai-orchestrator:
  deploy:
    resources:
      limits:
        memory: 6G
        cpus: '4.0'
      reservations:
        memory: 4G
        cpus: '2.0'
```

### Troubleshooting

#### Common Issues

1. **AI Orchestrator Not Starting**
   ```bash
   # Check container logs
   docker-compose logs ai-orchestrator
   
   # Verify Python dependencies
   docker-compose exec ai-orchestrator pip list
   
   # Test database connectivity
   docker-compose exec ai-orchestrator python -c "import asyncpg; print('asyncpg available')"
   ```

2. **Database Connection Issues**
   ```bash
   # Check PostgreSQL status
   docker-compose ps postgres
   
   # Test database connection
   docker-compose exec postgres psql -U postgres -d auriel_ai_db -c "SELECT version();"
   
   # Verify AI schema
   docker-compose exec postgres psql -U postgres -d auriel_ai_db -c "\\dt ai_*"
   ```

3. **Redis Connection Issues**
   ```bash
   # Test Redis connectivity
   docker-compose exec redis-ai-master redis-cli -p 6381 -a AurielRedis2024 ping
   
   # Check Redis memory usage
   docker-compose exec redis-ai-master redis-cli -p 6381 -a AurielRedis2024 info memory
   ```

4. **AI Models Not Loading**
   ```bash
   # Check available AI systems
   curl http://localhost:8001/ai/systems | jq '.ai_systems[] | select(.loaded == false)'
   
   # View model loading logs
   docker-compose logs ai-orchestrator | grep -i "model\|load\|error"
   
   # Test individual system
   curl -X POST http://localhost:8001/ai/orchestration/process \
     -H "Content-Type: application/json" \
     -d '{"video_id":"test","video_path":"/tmp/test.mp4","systems_required":["intake"]}'
   ```

#### Performance Issues

1. **High Memory Usage**
   ```bash
   # Monitor resource usage
   docker stats
   
   # Check AI system memory usage
   curl http://localhost:8001/ai/orchestration/resources | jq '.resource_utilization'
   ```

2. **Slow Processing**
   ```bash
   # Check processing metrics
   curl http://localhost:8001/ai/production/performance | jq
   
   # Monitor batch processing
   curl http://localhost:8001/ai/orchestration/batches | jq
   ```

### Production Deployment

#### Security Considerations
- Change default passwords in production
- Use proper SSL/TLS certificates
- Configure firewall rules
- Enable authentication on Redis instances
- Use secure JWT secrets

#### Environment Variables for Production
```env
# Production database settings
DB_PASSWORD=ultra_secure_production_password
POSTGRES_HOST_AUTH_METHOD=md5

# Secure Redis
REDIS_PASSWORD=production_redis_password_2024

# JWT Security
JWT_SECRET=your_256_bit_production_jwt_secret

# Admin Credentials
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=production_admin_password
```

#### Backup Strategy
```bash
# Database backup
docker-compose exec postgres pg_dump -U postgres auriel_ai_db > backup_$(date +%Y%m%d).sql

# Redis backup
docker-compose exec redis-ai-master redis-cli -p 6381 -a $REDIS_PASSWORD --rdb dump_ai.rdb
```

### Support & Maintenance

#### Regular Maintenance Tasks
1. Monitor system health daily
2. Check disk space usage
3. Review error logs weekly
4. Update AI models monthly
5. Backup database weekly

#### Performance Monitoring
- Use the built-in health endpoints
- Monitor resource utilization
- Track AI processing success rates
- Review batch processing performance

### Success Metrics

When properly deployed, the system should achieve:
- ✅ All 52 AI systems loaded and responding
- ✅ Health endpoint returns "healthy" status
- ✅ Processing requests complete within expected timeframes
- ✅ Batch processing operates without errors
- ✅ Resource utilization remains within acceptable limits
- ✅ Database and Redis connectivity stable

### Next Steps

After successful deployment:
1. Integrate with frontend applications
2. Configure production workflows
3. Set up monitoring and alerting
4. Implement CI/CD pipelines
5. Scale services based on load requirements

For additional support or advanced configuration, refer to the individual component documentation or contact the development team.