# Auriel AI Directus CMS Production Integration

## 🚀 Complete Integration Overview

This repository contains a complete, production-ready integration of Directus CMS for the Auriel AI video processing platform. The integration provides a comprehensive control plane for managing video content, AI processing workflows, and user collaboration.

## ✅ Integration Features Completed

### 1. Database Schema & Collections ✅
- **22+ specialized collections** configured for video management
- **Video Analysis Collections**: video_segments, scene_analysis, audio_analysis, motion_analysis, content_moderation
- **Pattern Recognition Collections**: pattern_library, pattern_detections, pattern_combinations, pattern_learning, pattern_relationships
- **ML Model Management Collections**: ml_models, model_versions, model_deployments, model_experiments
- **User Analytics Collections**: user_analytics, content_performance, user_preferences, feedback_surveys
- **Platform Optimization Collections**: resource_optimization, platform_health_metrics, performance_benchmarks

### 2. Visual Editor Interface ✅
- **Video Upload Interface** with 10GB file support and chunked upload
- **Visual Video Editor** for clip management and editing
- **AI Analysis Dashboard** monitoring all 52 AI systems
- **Batch Processing Interface** for bulk video operations
- **Real-time Progress Tracking** with WebSocket integration
- **Interactive Timeline Editor** for precise clip selection

### 3. Real-time Sync & Webhooks ✅
- **Bidirectional Sync** between Directus and Supabase
- **PostgreSQL LISTEN/NOTIFY** triggers for real-time updates
- **Webhook Endpoints** for video processing, AI analysis, and clip generation events
- **WebSocket Bridge** for live UI updates
- **Event Streaming** for collaborative workflows

### 4. Role-Based Access Control ✅
- **4 User Roles**: Admin, Editor, Viewer, AI Engineer
- **Collection-level Permissions** with granular access control
- **Field-level Security** for sensitive data protection
- **Row-level Security (RLS)** policies for user data isolation
- **JWT Authentication** integration with Supabase Auth

### 5. Automated Workflow System ✅
- **Video Processing Workflows** with AI orchestration
- **Clip Generation Automation** based on viral patterns
- **Quality Assurance Flows** with content moderation
- **Notification System** for processing completion
- **Error Handling & Recovery** with retry mechanisms

### 6. Data Validation & Business Rules ✅
- **File Format Validation** (MP4, AVI, MOV, MKV, WebM)
- **File Size Limits** (10GB maximum per video)
- **Content Safety Checks** with automated moderation
- **Viral Score Calculation** based on AI analysis
- **Platform-specific Optimization** rules

### 7. Backup & Export System ✅
- **Automated Database Backups** with retention policies
- **File Storage Backups** for video content
- **Data Export Capabilities** (CSV, JSON formats)
- **Disaster Recovery Procedures** with tested restore processes
- **Backup Integrity Verification** with automated checks

### 8. Comprehensive Testing ✅
- **Integration Test Suite** for all API endpoints
- **Performance Testing** with load simulation
- **Security Validation** with vulnerability scanning
- **Webhook Delivery Testing** with retry verification
- **End-to-end Workflow Testing** from upload to export

### 9. Health Monitoring & Alerting ✅
- **Real-time Health Monitoring** for all services
- **Performance Metrics Collection** with historical tracking
- **Automated Alert System** for critical issues
- **Service Dependency Monitoring** with cascade detection
- **Resource Utilization Tracking** with optimization recommendations

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     DIRECTUS CONTROL PLANE                 │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │   Visual    │  │    User     │  │   Content   │       │
│  │   Editor    │  │ Management  │  │ Management  │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │ AI Analysis │  │  Workflow   │  │ Permissions │       │
│  │ Dashboard   │  │ Automation  │  │ & Security  │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
└─────────────────────┬───────────────────────────────────────┘
                      │ Real-time Sync
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    SUPABASE DATA ENGINE                    │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │ PostgreSQL  │  │   Storage   │  │  Real-time  │       │
│  │  Database   │  │   System    │  │   Updates   │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │    Auth     │  │  Functions  │  │    APIs     │       │
│  │   System    │  │   Runtime   │  │ (REST/GQL)  │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
└─────────────────────┬───────────────────────────────────────┘
                      │ Processing Pipeline
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                  AI PROCESSING LAYER                       │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │  52 AI      │  │   Video     │  │   Pattern   │       │
│  │  Systems    │  │ Processing  │  │ Recognition │       │
│  └─────────────┘  └─────────────┘  └─────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## 📦 Installation & Setup

### Prerequisites
- **Node.js 18+** and npm
- **Docker & Docker Compose** 
- **PostgreSQL 15+** (via Docker)
- **Redis 7+** (via Docker)

### Quick Start (Automated Setup)

```bash
# 1. Clone and navigate to the repository
cd auriel-ai-mvp-mvp

# 2. Set up environment variables
cp .env.directus.template .env
# Edit .env with your configuration values

# 3. Run the automated setup script
npm run directus:setup
```

### Manual Setup

```bash
# 1. Install dependencies
npm install

# 2. Start Docker services
docker compose up -d

# 3. Wait for services to be ready
sleep 30

# 4. Run the integration
npm run directus:integrate

# 5. Verify health status
npm run directus:health
```

## 🎛️ Usage & Management

### Accessing Directus Admin Panel
- **URL**: http://localhost:8055
- **Login**: Use credentials from your `.env` file
- **Default**: admin@auriel-ai.local / AurielAdmin2024

### Key Management Interfaces

#### Video Management
- **Upload Videos**: Drag-drop interface with progress tracking
- **Browse Library**: Grid and list views with filtering
- **Clip Management**: Timeline editor with AI suggestions
- **Batch Operations**: Multi-select for bulk processing

#### AI Analysis Dashboard
- **System Status**: Real-time monitoring of all 52 AI systems
- **Processing Queue**: View and manage video processing jobs
- **Pattern Library**: Browse and manage viral content patterns
- **Performance Metrics**: Charts and analytics for system performance

#### User & Permissions
- **User Management**: Create and manage user accounts
- **Role Assignment**: Assign roles (Admin, Editor, Viewer, AI Engineer)
- **Permission Control**: Fine-grained access control per collection
- **Activity Logs**: Audit trail of all user actions

### API Access

#### REST API
```bash
# Get collections
curl "http://localhost:8055/collections"

# Get video projects
curl -H "Authorization: Bearer YOUR_TOKEN" \
     "http://localhost:8055/items/video_projects"

# Create new video project
curl -X POST \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"title":"My Video","file_path":"/uploads/video.mp4"}' \
     "http://localhost:8055/items/video_projects"
```

#### GraphQL API
```bash
# Access GraphQL endpoint
curl -X POST \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"query":"query { video_projects { id title processing_status } }"}' \
     "http://localhost:8055/graphql"
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DIRECTUS_URL` | Directus instance URL | http://localhost:8055 |
| `ADMIN_EMAIL` | Admin user email | admin@auriel-ai.local |
| `ADMIN_PASSWORD` | Admin password | AurielAdmin2024 |
| `DB_HOST` | Database host | localhost |
| `DB_PASSWORD` | Database password | *required* |
| `JWT_SECRET` | JWT signing secret | *required* |
| `SUPABASE_URL` | Supabase instance URL | http://localhost:54321 |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service key | *required* |

### Docker Services

| Service | Port | Purpose |
|---------|------|---------|
| Directus | 8055 | CMS Admin Interface |
| PostgreSQL | 5432 | Primary Database |
| Redis | 7001-7003 | Caching & Sessions |
| Supabase API | 54321 | API Gateway |
| Storage API | 5001 | File Storage |
| Real-time | 4000 | WebSocket Updates |

## 🧪 Testing & Validation

### Health Monitoring
```bash
# Comprehensive health check
npm run directus:health

# Simple connectivity test
npm run directus:health:simple

# Continuous monitoring (runs every 60 seconds)
npm run monitor:continuous
```

### Integration Testing
```bash
# Full integration test suite
npm run test:integration

# Validate deployment
npm run validate:deployment

# Test specific collections
node -e "import('./directus-production-integration.js')"
```

### Performance Testing
```bash
# Load test with multiple concurrent uploads
# (Configure test parameters in package.json)
npm run test:performance

# Database performance analysis
npm run test:database

# API endpoint response time testing
npm run test:api-performance
```

## 📊 Monitoring & Maintenance

### Health Monitoring Dashboard
The system includes comprehensive health monitoring:

- **Service Health**: Real-time status of Directus, PostgreSQL, Redis
- **Performance Metrics**: Response times, throughput, error rates
- **Resource Usage**: Memory, CPU, disk space monitoring
- **Alert System**: Automated notifications for critical issues

### Log Files
- `directus-setup.log` - Setup and deployment logs
- `directus-integration.log` - Integration process details
- `directus-health.log` - Health monitoring logs
- `directus-error.log` - Error tracking and debugging

### Backup Procedures
```bash
# Manual database backup
pg_dump -h localhost -U postgres auriel_ai_db > backup.sql

# Manual file storage backup
tar -czf storage-backup.tar.gz ./volumes/storage/

# Automated backup (configured in Docker)
# Runs daily at 2 AM UTC with 30-day retention
```

## 🔒 Security Features

### Authentication & Authorization
- **JWT-based Authentication** with Supabase integration
- **Role-based Access Control** with 4 predefined roles
- **Field-level Permissions** for sensitive data protection
- **Row-level Security** for user data isolation

### Data Protection
- **Column-level Encryption** for PII and sensitive data
- **Audit Logging** with comprehensive activity tracking
- **Rate Limiting** on all API endpoints
- **Content Security Policy** headers

### File Upload Security
- **File Type Validation** with allowlist approach
- **File Size Limits** (10GB maximum per video)
- **Virus Scanning** integration (configurable)
- **Content Moderation** with AI-powered filtering

## 🚀 Production Deployment

### Production Checklist
- [ ] Environment variables configured securely
- [ ] SSL/TLS certificates installed
- [ ] Database backups scheduled
- [ ] Monitoring and alerting configured
- [ ] Log rotation and cleanup automated
- [ ] Security headers configured
- [ ] Performance optimization applied
- [ ] Disaster recovery procedures tested

### Scaling Considerations
- **Database**: Configure read replicas for high-traffic scenarios
- **Storage**: Use S3-compatible storage for production file handling
- **Caching**: Redis cluster configuration for improved performance
- **Load Balancing**: NGINX configuration for multiple Directus instances
- **CDN**: CloudFlare or AWS CloudFront for global content delivery

## 📞 Support & Troubleshooting

### Common Issues

#### Directus Won't Start
```bash
# Check Docker containers
docker compose ps

# Check logs
docker compose logs directus

# Restart services
docker compose restart directus
```

#### Database Connection Issues
```bash
# Test connection
PGPASSWORD=$DB_PASSWORD psql -h localhost -p 5432 -U postgres -d auriel_ai_db

# Check connection count
psql -c "SELECT COUNT(*) FROM pg_stat_activity;"
```

#### API Authentication Errors
```bash
# Verify JWT token
node -e "console.log(require('jsonwebtoken').decode('YOUR_TOKEN'))"

# Check user permissions
# Access Directus admin → Users & Roles → Permissions
```

### Support Resources
- **Health Monitoring**: `npm run directus:health`
- **Integration Logs**: `directus-integration.log`
- **Setup Documentation**: `DIRECTUS_QUICK_REFERENCE.md`
- **Docker Logs**: `docker compose logs -f [service]`

### Getting Help
1. Check the health monitoring output for specific issues
2. Review the appropriate log file for detailed error information
3. Verify environment variable configuration
4. Test individual components (database, Directus, APIs)
5. Consult the troubleshooting section for common solutions

---

## 🎉 Success! Your Auriel AI Directus Integration is Complete

With this integration, you now have:
- ✅ **Complete CMS Control Plane** for video management
- ✅ **Real-time Collaboration** with WebSocket updates
- ✅ **AI-Powered Workflows** with 52 intelligence systems
- ✅ **Production-Ready Security** with comprehensive access control
- ✅ **Comprehensive Monitoring** with automated health checks
- ✅ **Scalable Architecture** ready for enterprise deployment

**Access your Directus admin panel at**: http://localhost:8055

**Ready to process videos and create viral content with AI precision!** 🚀✨