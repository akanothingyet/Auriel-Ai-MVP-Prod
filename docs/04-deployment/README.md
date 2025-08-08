# Auriel AI Complete Deployment Guide

## 🎯 **Comprehensive Setup Plan for Full Production Deployment**

This guide will establish Docker, set up Directus CMS, integrate Supabase, and launch the complete Auriel AI system for full-scale testing.

---

## 📋 **Phase 1: Docker Environment Setup**

### **Step 1.1: Verify Docker Installation**

```bash
# Check if Docker is installed
docker --version
docker-compose --version

# If not installed on macOS:
brew install docker docker-compose

# Start Docker Desktop (if using GUI)
open -a Docker

# Verify Docker is running
docker info
```

### **Step 1.2: Prepare Docker Environment**

```bash
cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp

# Create necessary directories
mkdir -p {data/{uploads,processed},logs,nginx,directus/{database,uploads}}

# Set proper permissions
chmod -R 755 data logs nginx directus
```

### **Step 1.3: Enhanced Docker Compose Configuration**

Create the optimized `docker-compose.yml`:

```yaml
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    container_name: auriel-postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-auriel_ai_db}
      POSTGRES_USER: ${POSTGRES_USER:-${MINIO_ROOT_USER}}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-AurielAI_SecureDB_2025!}
      POSTGRES_INITDB_ARGS: "--encoding=UTF-8 --lc-collate=C --lc-ctype=C"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./sql:/docker-entrypoint-initdb.d
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-${MINIO_ROOT_USER}} -d ${POSTGRES_DB:-auriel_ai_db}"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis Cache
  redis:
    image: redis:7-alpine
    container_name: auriel-redis
    restart: unless-stopped
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  # Directus CMS
  directus:
    image: directus/directus:latest
    container_name: auriel-directus
    restart: unless-stopped
    environment:
      KEY: ${DIRECTUS_KEY:-auriel-directus-key-production}
      SECRET: ${DIRECTUS_SECRET:-auriel-directus-secret-production}
      DB_CLIENT: pg
      DB_HOST: postgres
      DB_PORT: 5432
      DB_DATABASE: ${POSTGRES_DB:-auriel_ai_db}
      DB_USER: ${POSTGRES_USER:-${MINIO_ROOT_USER}}
      DB_PASSWORD: ${POSTGRES_PASSWORD:-AurielAI_SecureDB_2025!}
      CACHE_ENABLED: true
      CACHE_STORE: redis
      CACHE_REDIS: redis://redis:6379
      ADMIN_EMAIL: ${ADMIN_EMAIL:-admin@auriel.ai}
      ADMIN_PASSWORD: ${ADMIN_PASSWORD:-AurielAdmin2025!}
      PUBLIC_URL: ${PUBLIC_URL:-http://localhost:8055}
      CORS_ENABLED: true
      CORS_ORIGIN: true
      MAX_PAYLOAD_SIZE: 5GB
      FILE_STORAGE_LOCATIONS: local
      STORAGE_LOCAL_DRIVER: local
      STORAGE_LOCAL_ROOT: ./uploads
    volumes:
      - directus_uploads:/directus/uploads
      - directus_extensions:/directus/extensions
    ports:
      - "8055:8055"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost:8055/server/health"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Supabase Local Stack
  supabase-postgres:
    image: supabase/postgres:latest
    container_name: auriel-supabase-db
    restart: unless-stopped
    environment:
      POSTGRES_PASSWORD: ${SUPABASE_DB_PASSWORD:-SupabaseLocal2025!}
      POSTGRES_DB: postgres
      POSTGRES_USER: postgres
    volumes:
      - supabase_postgres_data:/var/lib/postgresql/data
    ports:
      - "54322:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  supabase-api:
    image: supabase/gotrue:latest
    container_name: auriel-supabase-auth
    restart: unless-stopped
    environment:
      GOTRUE_API_HOST: 0.0.0.0
      GOTRUE_API_PORT: 9999
      API_EXTERNAL_URL: ${SUPABASE_URL:-http://localhost:54321}
      GOTRUE_DB_DRIVER: postgres
      GOTRUE_DB_DATABASE_URL: postgres://postgres:${SUPABASE_DB_PASSWORD:-SupabaseLocal2025!}@supabase-postgres:5432/postgres?sslmode=disable
      GOTRUE_SITE_URL: ${PUBLIC_URL:-http://localhost:3000}
      GOTRUE_JWT_SECRET: ${JWT_SECRET:-your-super-secret-jwt-token-with-at-least-32-characters-long}
      GOTRUE_JWT_EXP: 3600
    depends_on:
      supabase-postgres:
        condition: service_healthy
    ports:
      - "9999:9999"

  # AI Orchestration Service
  ai-orchestration:
    build:
      context: .
      dockerfile: Dockerfile.ai
    container_name: auriel-ai-orchestration
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql://${POSTGRES_USER:-${MINIO_ROOT_USER}}:${POSTGRES_PASSWORD:-AurielAI_SecureDB_2025!}@postgres:5432/${POSTGRES_DB:-auriel_ai_db}
      REDIS_URL: redis://redis:6379
      DIRECTUS_URL: http://directus:8055
      DIRECTUS_TOKEN: ${DIRECTUS_TOKEN}
      SUPABASE_URL: ${SUPABASE_URL:-http://localhost:54321}
      SUPABASE_ANON_KEY: ${SUPABASE_ANON_KEY}
      GPU_ENABLED: ${GPU_ENABLED:-false}
      AI_MODELS_PATH: /app/models
      VIDEO_STORAGE_PATH: /app/data/videos
      MAX_CONCURRENT_JOBS: ${MAX_CONCURRENT_JOBS:-5}
    volumes:
      - ./data:/app/data
      - ./models:/app/models
      - ./logs:/app/logs
    ports:
      - "8001:8001"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      directus:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Next.js Frontend
  frontend:
    build:
      context: ./auriel-ai-dashboard-v0-ui-dev
      dockerfile: Dockerfile
    container_name: auriel-frontend
    restart: unless-stopped
    environment:
      NEXT_PUBLIC_API_URL: ${NEXT_PUBLIC_API_URL:-http://localhost:8001}
      NEXT_PUBLIC_DIRECTUS_URL: ${NEXT_PUBLIC_DIRECTUS_URL:-http://localhost:8055}
      NEXT_PUBLIC_SUPABASE_URL: ${NEXT_PUBLIC_SUPABASE_URL:-http://localhost:54321}
      NEXT_PUBLIC_SUPABASE_ANON_KEY: ${SUPABASE_ANON_KEY}
    ports:
      - "3000:3000"
    depends_on:
      - directus
      - ai-orchestration
    volumes:
      - ./auriel-ai-dashboard-v0-ui-dev:/app
      - /app/node_modules
      - /app/.next

  # Nginx Reverse Proxy
  nginx:
    image: nginx:alpine
    container_name: auriel-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - nginx_cache:/var/cache/nginx
    depends_on:
      - frontend
      - directus
      - ai-orchestration
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost/health"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  postgres_data:
  redis_data:
  directus_uploads:
  directus_extensions:
  supabase_postgres_data:
  nginx_cache:

networks:
  default:
    name: auriel-network
```

### **Step 1.4: Create Environment Configuration**

Create `.env` file with production settings:

```bash
# Database Configuration
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=${MINIO_ROOT_USER}
POSTGRES_PASSWORD=AurielAI_SecureDB_2025!

# Directus Configuration
DIRECTUS_KEY=auriel-directus-key-production
DIRECTUS_SECRET=auriel-directus-secret-production
ADMIN_EMAIL=admin@auriel.ai
ADMIN_PASSWORD=AurielAdmin2025!
PUBLIC_URL=http://localhost:8055

# Supabase Configuration
SUPABASE_DB_PASSWORD=SupabaseLocal2025!
SUPABASE_URL=http://localhost:54321
SUPABASE_ANON_KEY=your-anon-key-here
JWT_SECRET=your-super-secret-jwt-token-with-at-least-32-characters-long

# AI Configuration
GPU_ENABLED=false
MAX_CONCURRENT_JOBS=5

# API URLs
NEXT_PUBLIC_API_URL=http://localhost:8001
NEXT_PUBLIC_DIRECTUS_URL=http://localhost:8055
NEXT_PUBLIC_SUPABASE_URL=http://localhost:54321
```

---

## 📋 **Phase 2: Launch Core Services**

### **Step 2.1: Start Database Services**

```bash
# Start PostgreSQL and Redis first
docker-compose up -d postgres redis

# Wait for databases to be ready
docker-compose logs -f postgres redis

# Verify databases are running
docker-compose ps
docker-compose exec postgres pg_isready
docker-compose exec redis redis-cli ping
```

### **Step 2.2: Initialize Database Schema**

```bash
# Create initial schema
docker-compose exec postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f /docker-entrypoint-initdb.d/01_schema.sql

# Apply Directus migrations
docker-compose up -d directus
docker-compose logs -f directus

# Wait for Directus to fully initialize (watch for "Server started" message)
```

### **Step 2.3: Launch All Services**

```bash
# Start all remaining services
docker-compose up -d

# Monitor startup logs
docker-compose logs -f

# Verify all services are healthy
docker-compose ps
```

---

## 📋 **Phase 3: Configure Directus CMS**

### **Step 3.1: Access Directus Admin**

1. Open browser to: http://localhost:8055
2. Login with:
   - Email: admin@auriel.ai
   - Password: AurielAdmin2025!

### **Step 3.2: Configure Collections**

Run the Directus configuration script:

```bash
node setup-directus-collections.js
```

This will create:
- Video Projects collection
- AI Analysis collection
- Generated Clips collection
- Processing Jobs collection
- System Metrics collection

### **Step 3.3: Set Up Workflows**

1. Navigate to Settings → Flows
2. Import the workflow configurations
3. Enable webhooks for Supabase integration

---

## 📋 **Phase 4: AI System Integration**

### **Step 4.1: Verify AI Service**

```bash
# Check AI orchestration health
curl http://localhost:8001/health

# View AI system status
curl http://localhost:8001/ai/systems/status

# Check available AI models
curl http://localhost:8001/ai/models
```

### **Step 4.2: Test Video Processing**

```bash
# Upload test video
curl -X POST http://localhost:8001/api/videos/upload \
  -H "Content-Type: multipart/form-data" \
  -F "video=@test-video.mp4" \
  -F "title=Test Video" \
  -F "platform=tiktok"

# Monitor processing
curl http://localhost:8001/api/videos/{video_id}/status
```

---

## 📋 **Phase 5: Frontend Deployment**

### **Step 5.1: Access Frontend**

1. Open browser to: http://localhost:3000
2. You should see the Auriel AI dashboard

### **Step 5.2: Test Core Features**

1. **Upload Video**: Drag and drop a video file
2. **Monitor Processing**: Watch real-time progress
3. **View Results**: See generated clips
4. **Export Clips**: Download processed content

---

## 🔧 **Production Optimizations**

### **Performance Tuning**

```bash
# PostgreSQL optimization
docker-compose exec postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
"

# Restart PostgreSQL to apply changes
docker-compose restart postgres
```

### **Security Hardening**

```bash
# Update firewall rules
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 22/tcp
sudo ufw enable

# Set up SSL certificates (production)
certbot --nginx -d your-domain.com
```

---

## 🚨 **Monitoring & Maintenance**

### **View Logs**

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f ai-orchestration

# Last 100 lines
docker-compose logs --tail=100 directus
```

### **Resource Monitoring**

```bash
# Check resource usage
docker stats

# PostgreSQL performance
docker-compose exec postgres pg_stat_activity

# Redis memory usage
docker-compose exec redis redis-cli info memory
```

### **Backup Procedures**

```bash
# Backup PostgreSQL
docker-compose exec postgres pg_dump -U ${MINIO_ROOT_USER} auriel_ai_db > backup_$(date +%Y%m%d).sql

# Backup Directus uploads
tar -czf directus_uploads_$(date +%Y%m%d).tar.gz ./directus/uploads

# Backup Redis data
docker-compose exec redis redis-cli BGSAVE
```

---

## 🛠️ **Troubleshooting Guide**

### **Common Issues**

1. **Service Won't Start**
   ```bash
   # Check logs
   docker-compose logs service-name
   
   # Rebuild service
   docker-compose build --no-cache service-name
   docker-compose up -d service-name
   ```

2. **Database Connection Issues**
   ```bash
   # Test database connection
   docker-compose exec postgres psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "SELECT 1;"
   
   # Check network
   docker network inspect auriel-network
   ```

3. **Permission Errors**
   ```bash
   # Fix permissions
   sudo chown -R $(whoami):$(whoami) ./data ./logs ./directus
   chmod -R 755 ./data ./logs ./directus
   ```

### **Reset Everything**

```bash
# Stop all services
docker-compose down

# Remove volumes (WARNING: Deletes all data)
docker-compose down -v

# Remove all images
docker-compose down --rmi all

# Start fresh
docker-compose up -d
```

---

## ✅ **Deployment Checklist**

- [ ] Docker and Docker Compose installed
- [ ] Environment variables configured
- [ ] All services running and healthy
- [ ] Directus admin accessible
- [ ] Database schema initialized
- [ ] AI service responding
- [ ] Frontend loading correctly
- [ ] Video upload working
- [ ] Processing pipeline functional
- [ ] Clips generating successfully
- [ ] Export functionality working
- [ ] Monitoring configured
- [ ] Backups scheduled
- [ ] SSL certificates (production)
- [ ] Firewall configured (production)

---

## 🎉 **Success Indicators**

Your Auriel AI system is fully deployed when:

1. All Docker containers show "healthy" status
2. You can access Directus at http://localhost:8055
3. Frontend loads at http://localhost:3000
4. Video uploads process successfully
5. AI generates clips within 5 minutes
6. Export produces downloadable files
7. System metrics show normal operation

---

## 📞 **Support & Next Steps**

### **Getting Help**
- Check logs first: `docker-compose logs`
- Review documentation in `/docs`
- Contact technical support

### **Next Steps**
1. Configure production domain
2. Set up SSL certificates
3. Implement automated backups
4. Configure monitoring alerts
5. Scale services as needed

**Congratulations! Your Auriel AI system is now fully deployed and operational!** 🚀