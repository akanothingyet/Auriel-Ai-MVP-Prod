# 🚀 AURIEL AI - COMPLETE STARTUP GUIDE

**Complete startup guide and scripts to run the entire Auriel AI video processing platform from scratch**

---

## 📋 Table of Contents

1. [Quick Start](#quick-start)
2. [System Requirements](#system-requirements) 
3. [Environment Setup](#environment-setup)
4. [Automated Startup](#automated-startup)
5. [Manual Startup Process](#manual-startup-process)
6. [Health Checks & Validation](#health-checks--validation)
7. [Troubleshooting](#troubleshooting)
8. [Service URLs](#service-urls)
9. [Advanced Configuration](#advanced-configuration)

---

## 🎯 Quick Start

**For experienced users - run everything with one command:**

```batch
# Windows
.\start-auriel-complete.bat

# PowerShell
.\start-auriel-complete.ps1
```

**Then access:**
- **Frontend Dashboard**: http://localhost:3010
- **Directus Control Panel**: http://localhost:8055
- **Supabase Studio**: http://localhost:54321

---

## 💻 System Requirements

### Minimum Requirements
- Windows 10/11 (64-bit)
- 16GB RAM (32GB recommended)
- 500GB free disk space
- Docker Desktop 4.0+
- Node.js 18+ and npm/yarn
- Python 3.9+
- Git

### For AI Processing
- NVIDIA GPU with 8GB+ VRAM (recommended)
- CUDA 11.8+ drivers
- 64GB RAM for 52 AI systems

### Network Ports
The following ports must be available:
```
3010 - Frontend Dashboard
5432 - PostgreSQL Database  
6379-6381 - Redis Cluster
8055 - Directus CMS
8000 - AI Backend
8001 - AI Orchestration
8080 - MCP Server
9000-9001 - MinIO Storage
54321 - Supabase API Gateway
54323 - Supabase Studio
3001 - Grafana (monitoring)
9090 - Prometheus (monitoring)
```

---

## 🔧 Environment Setup

### 1. Prerequisites Check

```batch
# Check Docker
docker --version
docker info

# Check Node.js  
node --version
npm --version

# Check Python
python --version

# Check Git
git --version
```

### 2. Environment Variables Setup

The platform uses centralized configuration through `.env` files. Copy the template:

```batch
copy "docker\.env" ".env"
copy "frontend\.env.local" "frontend\.env.local"
copy "AURIEL AI\.env" "AURIEL AI\.env"
```

### 3. Required Environment Variables

**Core Configuration** (in `docker/.env`):
```env
# Database Configuration
POSTGRES_USER=auriel_user
POSTGRES_PASSWORD=auriel_secure_password_change_me
POSTGRES_DB=auriel_ai_db

# Redis Configuration  
REDIS_PASSWORD=auriel_redis_secure_password_change_me
SENTINEL_PASSWORD=auriel_sentinel_password_change_me

# Directus Configuration
DIRECTUS_KEY=auriel-directus-key-change-me
DIRECTUS_SECRET=auriel-directus-secret-32-chars-minimum
DIRECTUS_PUBLIC_URL=http://localhost:8055
ADMIN_EMAIL=admin@auriel-ai.com
ADMIN_PASSWORD=admin_secure_password_change_me

# Supabase Configuration  
JWT_SECRET=your-super-secret-jwt-token-with-at-least-32-characters
SUPABASE_ANON_KEY=your_supabase_anon_key_here
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key_here
SUPABASE_PUBLIC_URL=http://localhost:54321
REALTIME_SECRET_KEY_BASE=your_realtime_secret_64_chars_minimum_change_me

# AI Configuration
OPENAI_API_KEY=your_openai_api_key_here
SECRET_KEY=your_flask_secret_key_32_chars_min

# Storage Configuration
MINIO_ROOT_USER=auriel_minio_admin
MINIO_ROOT_PASSWORD=auriel_minio_secure_password_change_me

# Application URLs
PUBLIC_URL=http://localhost:3010
CORS_ORIGINS=http://localhost:3010,http://localhost:8055
```

**Frontend Configuration** (in `frontend/.env.local`):
```env
NEXT_PUBLIC_SUPABASE_URL=http://localhost:54321
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key_here
NEXT_PUBLIC_DIRECTUS_URL=http://localhost:8055
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 🚀 Automated Startup

### Use the Complete Startup Script

The `start-auriel-complete.bat` script handles everything automatically:

1. **Prerequisites check** - Verifies Docker, Node.js, Python
2. **Environment setup** - Creates .env files from templates
3. **Docker network creation** - Sets up required networks
4. **Database initialization** - Starts PostgreSQL and Redis
5. **Core services startup** - Directus, Supabase, MinIO
6. **AI systems activation** - Activates all 52 AI systems
7. **Frontend startup** - Starts the dashboard on port 3010
8. **Health validation** - Verifies all services are running

```batch
# Run the complete startup
.\start-auriel-complete.bat

# Or with options
.\start-auriel-complete.bat --clean --wait --verbose
```

**Script Options:**
- `--clean` - Clean old containers before starting
- `--wait` - Wait for health checks to pass
- `--verbose` - Show detailed output
- `--build` - Rebuild Docker images
- `--ai-only` - Start only AI systems
- `--no-frontend` - Skip frontend startup

---

## 🔨 Manual Startup Process

### Step 1: Start Core Infrastructure

```batch
# Navigate to project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# Create Docker networks
docker network create auriel-network --driver bridge
docker network create auriel-monitoring --driver bridge  
docker network create mcp-network --driver bridge

# Start core services (PostgreSQL, Redis, Directus)
cd docker
docker-compose -f docker-compose.core.yml up -d

# Wait for services to be ready
timeout /t 30

# Verify core services
docker-compose -f docker-compose.core.yml ps
```

### Step 2: Start Supabase Stack

```batch
# Start Supabase services
docker-compose -f docker-compose.yml up -d kong auth realtime storage rest meta studio

# Wait for Supabase to initialize
timeout /t 60

# Verify Supabase services  
docker-compose logs kong | findstr "started"
```

### Step 3: Start Application Services

```batch
# Start Auriel AI main application
docker-compose -f docker-compose.yml up -d auriel-ai ai-orchestration mcp-server

# Start video processing services
docker-compose -f docker-compose.yml up -d ai-video-processor video-queue-manager websocket-server

# Wait for services to initialize
timeout /t 30
```

### Step 4: Activate AI Systems

```batch
# Navigate to root directory
cd ..

# Activate all 52 AI systems
python activate_all_52_ai_systems.py

# Start AI backend server
python start_ai_backend_simple.py
```

### Step 5: Start Frontend

```batch
# Start frontend dashboard
cd frontend
npm install
npm run build
npm run start

# Or use the batch script
start-frontend.bat
```

### Step 6: Start Monitoring (Optional)

```batch
# Start monitoring services
cd docker
docker-compose -f docker-compose.yml --profile monitoring up -d
```

---

## 🔍 Health Checks & Validation

### Automated Health Check

```batch
# Run comprehensive health check
python scripts\health_check_all_services.py

# Check specific services
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### Manual Service Verification

**Database Services:**
```batch
# PostgreSQL
docker exec auriel-postgres pg_isready -U auriel_user -d auriel_ai_db

# Redis
docker exec auriel-redis-master redis-cli -a yourpassword ping
```

**Application Services:**
```batch
# Directus
curl http://localhost:8055/server/health

# Supabase
curl http://localhost:54321/rest/v1/

# AI Backend
curl http://localhost:8000/health

# Frontend
curl http://localhost:3010/api/health
```

**AI Systems:**
```batch
# Check AI systems status
curl http://localhost:8000/api/ai-model-registry/list-models

# Check AI orchestration
curl http://localhost:8001/health
```

### Expected Response Times
- Database queries: < 50ms
- API responses: < 200ms  
- AI processing: 2-30s depending on task
- Frontend load: < 2s

---

## 🛠️ Troubleshooting

### Common Issues

**1. Port Already in Use**
```batch
# Find and kill process using port
netstat -ano | findstr :3010
taskkill /PID <process_id> /F

# Or use the startup script with --clean
.\start-auriel-complete.bat --clean
```

**2. Docker Services Won't Start**
```batch
# Check Docker Desktop is running
docker info

# Check available resources
docker system df
docker system prune -f

# Restart Docker Desktop if needed
```

**3. Database Connection Errors**
```batch
# Check PostgreSQL logs
docker logs auriel-postgres

# Reset database
docker-compose -f docker/docker-compose.core.yml down -v
docker-compose -f docker/docker-compose.core.yml up -d
```

**4. AI Systems Not Activating**
```batch
# Check Python environment
python --version
pip list | findstr torch

# Check GPU availability (if using)
python -c "import torch; print(torch.cuda.is_available())"

# Restart AI activation
python activate_all_52_ai_systems.py --force-restart
```

**5. Frontend Build Errors**
```batch
# Clear Node.js cache
cd frontend
rm -rf node_modules package-lock.json
npm cache clean --force
npm install

# Use alternative port
set PORT=3011 && npm run dev
```

**6. Memory Issues**
```batch
# Check system memory
wmic OS get TotalVisibleMemorySize /value

# Increase Docker memory limit in Docker Desktop
# Settings > Resources > Advanced > Memory: 16GB+

# Reduce AI systems if needed
python activate_all_52_ai_systems.py --minimal-mode
```

### Service Logs

**View logs for specific services:**
```batch
# All services
docker-compose -f docker/docker-compose.yml logs -f

# Specific service
docker-compose -f docker/docker-compose.yml logs -f auriel-ai

# AI systems logs
tail -f ai_systems_activation.log

# Frontend logs  
cd frontend && npm run dev
```

### Recovery Procedures

**Complete Reset:**
```batch
# Stop all services
docker-compose -f docker/docker-compose.yml down -v
docker system prune -af --volumes

# Remove networks
docker network rm auriel-network auriel-monitoring mcp-network

# Restart everything
.\start-auriel-complete.bat --clean --build
```

**Database Reset:**
```batch
# Reset only database
docker-compose -f docker/docker-compose.core.yml down -v postgres redis-master
docker volume rm auriel-postgres-data auriel-redis-master-data
docker-compose -f docker/docker-compose.core.yml up -d postgres redis-master
```

---

## 🌐 Service URLs

### Core Application
- **Frontend Dashboard**: http://localhost:3010
- **AI Backend API**: http://localhost:8000  
- **AI Orchestration**: http://localhost:8001
- **MCP Server**: http://localhost:8080

### Data & Control Plane
- **Directus CMS**: http://localhost:8055
  - Email: admin@auriel-ai.com
  - Password: admin_secure_password_change_me
- **Supabase Studio**: http://localhost:54323
- **Supabase API**: http://localhost:54321

### Infrastructure Services  
- **PostgreSQL**: localhost:5432
- **Redis Master**: localhost:6379
- **Redis Replica**: localhost:6380
- **MinIO Console**: http://localhost:9001
- **pgBouncer**: localhost:6432

### Monitoring (Optional)
- **Grafana**: http://localhost:3001
- **Prometheus**: http://localhost:9090
- **Loki**: http://localhost:3100

### API Documentation
- **AI Backend Docs**: http://localhost:8000/docs
- **Supabase REST API**: http://localhost:54321/rest/v1/
- **Directus API**: http://localhost:8055/admin/

---

## ⚙️ Advanced Configuration

### Centralized Configuration

The platform uses `config/auriel.config.js` for centralized settings:

```javascript
module.exports = {
  // Database settings
  database: {
    host: process.env.POSTGRES_HOST || 'localhost',
    port: process.env.POSTGRES_PORT || 5432,
    database: process.env.POSTGRES_DB || 'auriel_ai_db',
    user: process.env.POSTGRES_USER || 'auriel_user',
    password: process.env.POSTGRES_PASSWORD,
    pool: {
      min: 2,
      max: 10,
      idle: 10000
    }
  },
  
  // AI processing settings  
  ai: {
    enableGPU: true,
    maxWorkers: 4,
    batchSize: 32,
    confidenceThreshold: 0.75,
    models: {
      cacheDir: './models',
      downloadTimeout: 3600
    }
  },
  
  // Video processing settings
  video: {
    maxSize: '1000MB',
    maxDuration: 3600,
    ffmpeg: {
      preset: 'medium',
      crf: 23,
      threads: 0
    }
  }
};
```

### Performance Tuning

**For High-Performance Systems:**
```env
# In docker/.env
POSTGRES_POOL_MAX=20
REDIS_MAXMEMORY=4gb  
AI_MAX_WORKERS=8
FFMPEG_THREADS=8
MAX_CONCURRENT_JOBS=5
```

**For Limited Resources:**
```env
# In docker/.env  
POSTGRES_POOL_MAX=5
REDIS_MAXMEMORY=1gb
AI_MAX_WORKERS=2
FFMPEG_THREADS=2
MAX_CONCURRENT_JOBS=1
```

### Custom AI System Configuration

Enable/disable specific AI systems in `activate_all_52_ai_systems.py`:

```python
# Minimal AI setup (faster startup)
MINIMAL_AI_SYSTEMS = [
    'ai_orchestration_engine',
    'viral_intelligence_engine', 
    'intelligent_clip_selector',
    'face_emotion_system',
    'batch_processing_coordinator'
]

# Full production setup (all 52 systems)
# Uses default configuration
```

### SSL/HTTPS Configuration

For production deployment with SSL:

```nginx
# In config/nginx/nginx.conf
server {
    listen 443 ssl;
    server_name your-domain.com;
    
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    
    location / {
        proxy_pass http://frontend:3000;
    }
    
    location /api/ {
        proxy_pass http://auriel-ai:5001;
    }
}
```

---

## 📊 Success Metrics

### System Ready When:
- ✅ All Docker containers running and healthy
- ✅ PostgreSQL accepting connections
- ✅ Redis cluster operational  
- ✅ Directus accessible at http://localhost:8055
- ✅ Supabase Studio accessible at http://localhost:54323
- ✅ AI Backend responding at http://localhost:8000
- ✅ Frontend loading at http://localhost:3010
- ✅ 52 AI systems activated and responding
- ✅ Video upload and processing workflow functional
- ✅ WebSocket real-time updates working

### Performance Benchmarks:
- **Startup Time**: < 5 minutes (all services)
- **AI Activation**: < 2 minutes (52 systems)  
- **Database Response**: < 50ms
- **API Response**: < 200ms
- **Frontend Load**: < 2 seconds
- **Video Processing**: < 5 minutes per video

---

## 🆘 Emergency Procedures

### Complete System Reset

```batch
# Nuclear option - reset everything
.\emergency-reset.bat

# Manual reset
docker-compose -f docker/docker-compose.yml down -v
docker system prune -af --volumes
docker network prune -f
.\start-auriel-complete.bat --clean --build --wait
```

### Backup Important Data

```batch
# Backup databases
docker exec auriel-postgres pg_dump auriel_ai_db > backup_$(date +%Y%m%d).sql

# Backup uploads
xcopy "docker\volumes\auriel-uploads" "backup\uploads" /E /I

# Backup configuration
xcopy ".env*" "backup\config" /Y
```

### Contact Information

- **Documentation**: See `docs/` directory
- **Logs**: Check `*.log` files in project root
- **Health Status**: Run `python scripts\health_check_all_services.py`

---

**🎉 You now have everything needed to run the complete Auriel AI platform!**

Use `start-auriel-complete.bat` for automatic startup, or follow the manual process for step-by-step control. The system will handle video upload, AI processing, clip generation, and export workflows with real-time monitoring and collaboration features.