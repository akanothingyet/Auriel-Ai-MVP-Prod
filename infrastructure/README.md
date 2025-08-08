# Infrastructure - Deployment & DevOps

## Overview

The infrastructure directory contains all deployment, containerization, and DevOps utilities for Auriel AI. It provides cross-platform deployment scripts, Docker configurations, and operational tooling for both development and production environments.

## Directory Structure

```
infrastructure/
├── docker/                     # Container Configurations
│   └── __init__.py
├── scripts/                    # Deployment Scripts
│   ├── windows/               # Windows-specific scripts
│   │   └── start.bat         # Windows quick start
│   └── unix/                 # Unix/macOS scripts
│       └── start.sh          # Unix/macOS quick start
└── __init__.py
```

## Components Overview

### Docker Infrastructure (`docker/`)
**Status**: Scaffolded - Ready for Docker configuration

Contains containerization configurations for:
- Development environment setup
- Production deployment containers
- Multi-service orchestration
- Cross-platform container builds

**Planned Files**:
```
docker/
├── Dockerfile.backend        # FastAPI backend container
├── Dockerfile.frontend       # Next.js frontend container  
├── Dockerfile.ai-core        # AI systems container
├── docker-compose.yml        # Development orchestration
├── docker-compose.prod.yml   # Production orchestration
└── .dockerignore            # Docker ignore patterns
```

### Platform Scripts (`scripts/`)
**Status**: Basic cross-platform scripts available

Provides quick-start scripts for different operating systems:

#### Windows Scripts (`scripts/windows/`)
- `start.bat` - One-command Windows deployment

#### Unix/macOS Scripts (`scripts/unix/`)
- `start.sh` - One-command Unix/macOS deployment

## Quick Start Scripts

### Windows Quick Start (`scripts/windows/start.bat`)
```batch
@echo off
echo Starting Auriel AI on Windows...

REM Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Please install Python 3.8+
    exit /b 1
)

REM Install dependencies
pip install -r requirements.txt

REM Start backend server
cd src\backend
python main.py
```

### Unix/macOS Quick Start (`scripts/unix/start.sh`)
```bash
#!/bin/bash
echo "Starting Auriel AI on Unix/macOS..."

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo "Python3 not found. Please install Python 3.8+"
    exit 1
fi

# Install dependencies
pip3 install -r requirements.txt

# Start backend server
cd src/backend
python3 main.py
```

## Docker Configuration (Planned)

### Development Environment
```yaml
# docker-compose.yml (planned)
version: '3.8'
services:
  backend:
    build:
      context: .
      dockerfile: infrastructure/docker/Dockerfile.backend
    ports:
      - "7777:7777"
    volumes:
      - ./src/backend:/app/backend
      - ./storage:/app/storage
    environment:
      - LOG_LEVEL=DEBUG
      - WHISPER_MODEL_SIZE=base
    
  frontend:
    build:
      context: .
      dockerfile: infrastructure/docker/Dockerfile.frontend
    ports:
      - "3000:3000"
    volumes:
      - ./src/frontend:/app
    environment:
      - NEXT_PUBLIC_AI_SERVER_URL=http://backend:7777
    
  ai-core:
    build:
      context: .
      dockerfile: infrastructure/docker/Dockerfile.ai-core
    volumes:
      - ./src/ai-core:/app/ai-core
      - ./storage:/app/storage
    environment:
      - WHISPER_MODEL_SIZE=base
      - WHISPER_DEVICE=cpu
```

### Production Environment
```yaml
# docker-compose.prod.yml (planned)
version: '3.8'
services:
  backend:
    build:
      context: .
      dockerfile: infrastructure/docker/Dockerfile.backend
      target: production
    ports:
      - "7777:7777"
    volumes:
      - ./storage:/app/storage
    environment:
      - LOG_LEVEL=INFO
      - WHISPER_MODEL_SIZE=base
      - WHISPER_DEVICE=cuda
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./infrastructure/nginx:/etc/nginx/conf.d
      - ./storage/static:/var/www/static
```

## Dockerfile Templates (Planned)

### Backend Dockerfile
```dockerfile
# infrastructure/docker/Dockerfile.backend (planned)
FROM python:3.9-slim as base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/backend ./backend
COPY src/ai-core ./ai-core

# Development stage
FROM base as development
ENV LOG_LEVEL=DEBUG
CMD ["python", "backend/main.py"]

# Production stage  
FROM base as production
ENV LOG_LEVEL=INFO
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7777"]
```

### Frontend Dockerfile
```dockerfile
# infrastructure/docker/Dockerfile.frontend (planned)
FROM node:18-alpine as base

WORKDIR /app

# Install dependencies
COPY src/frontend/package*.json ./
RUN npm ci --only=production

# Copy source code
COPY src/frontend .

# Development stage
FROM base as development
RUN npm ci
CMD ["npm", "run", "dev"]

# Production stage
FROM base as production
RUN npm run build
CMD ["npm", "run", "start"]
```

## Platform-Specific Deployment

### Windows Deployment
```batch
REM infrastructure/scripts/windows/deploy.bat (planned)
@echo off
echo Deploying Auriel AI on Windows...

REM Check Docker installation
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Docker not found. Installing Docker Desktop...
    REM Docker Desktop installation logic
)

REM Deploy with Docker Compose
docker-compose -f infrastructure/docker/docker-compose.yml up -d

echo Deployment complete!
echo Frontend: http://localhost:3000
echo Backend: http://localhost:7777
```

### Unix/macOS Deployment
```bash
#!/bin/bash
# infrastructure/scripts/unix/deploy.sh (planned)
echo "Deploying Auriel AI on Unix/macOS..."

# Check Docker installation
if ! command -v docker &> /dev/null; then
    echo "Docker not found. Please install Docker."
    exit 1
fi

# Deploy with Docker Compose
docker-compose -f infrastructure/docker/docker-compose.yml up -d

echo "Deployment complete!"
echo "Frontend: http://localhost:3000"
echo "Backend: http://localhost:7777"
```

## Configuration Management

### Environment Configuration
```bash
# infrastructure/config/.env.development (planned)
LOG_LEVEL=DEBUG
WHISPER_MODEL_SIZE=base
WHISPER_DEVICE=auto
MAX_UPLOAD_SIZE=10737418240
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# infrastructure/config/.env.production (planned)
LOG_LEVEL=INFO
WHISPER_MODEL_SIZE=large
WHISPER_DEVICE=cuda
MAX_UPLOAD_SIZE=21474836480
CORS_ORIGINS=https://app.auriel.ai
```

### Docker Compose Overrides
```yaml
# docker-compose.override.yml (for local development)
version: '3.8'
services:
  backend:
    environment:
      - DEBUG=true
    volumes:
      - ./logs:/app/logs
  
  frontend:
    environment:
      - NEXT_PUBLIC_DEBUG=true
```

## CI/CD Integration (Planned)

### GitHub Actions Workflow
```yaml
# .github/workflows/deploy.yml (planned)
name: Deploy Auriel AI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run tests
        run: |
          docker-compose -f infrastructure/docker/docker-compose.test.yml run --rm test
  
  deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to production
        run: |
          docker-compose -f infrastructure/docker/docker-compose.prod.yml up -d
```

## Monitoring & Logging (Planned)

### Log Aggregation
```yaml
# docker-compose.logging.yml (planned)
version: '3.8'
services:
  fluentd:
    image: fluentd:v1.14-debian
    volumes:
      - ./infrastructure/logging/fluentd.conf:/fluentd/etc/fluent.conf
      - ./logs:/var/log
    ports:
      - "24224:24224"
  
  elasticsearch:
    image: elasticsearch:8.5.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"
  
  kibana:
    image: kibana:8.5.0
    ports:
      - "5601:5601"
    depends_on:
      - elasticsearch
```

### Health Monitoring
```yaml
# docker-compose.monitoring.yml (planned)
version: '3.8'
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./infrastructure/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
  
  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
    volumes:
      - ./infrastructure/monitoring/grafana:/var/lib/grafana
```

## Development vs Production Differences

### Development Infrastructure
- **Hot Reload**: Code changes reflect immediately
- **Debug Logging**: Verbose logging enabled
- **Local Storage**: Files stored locally
- **Development Ports**: Non-standard ports for development
- **Security**: Relaxed security for development ease

### Production Infrastructure
- **Optimized Builds**: Minified, optimized code
- **Production Logging**: Structured, minimal logging
- **Cloud Storage**: Distributed file storage
- **Standard Ports**: HTTP/HTTPS standard ports
- **Security**: Full security hardening

## Resource Requirements

### Development Environment
- **CPU**: 4+ cores
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 20GB free space
- **Network**: Broadband internet for model downloads
- **GPU**: Optional, NVIDIA GPU with 4GB+ VRAM

### Production Environment
- **CPU**: 8+ cores
- **RAM**: 32GB minimum, 64GB recommended  
- **Storage**: 100GB+ SSD storage
- **Network**: High-speed internet, CDN integration
- **GPU**: NVIDIA GPU with 16GB+ VRAM for optimal performance

## Security Considerations

### Container Security
- **Non-root Users**: Containers run as non-root
- **Minimal Images**: Alpine/slim base images
- **Security Scanning**: Regular vulnerability scans
- **Secrets Management**: Environment-based secrets

### Network Security
- **Firewall Rules**: Restrictive ingress/egress rules
- **TLS Encryption**: HTTPS/TLS for all communications
- **API Authentication**: JWT-based API security
- **Rate Limiting**: Request rate limiting

## Troubleshooting

### Common Deployment Issues

**Docker Build Failures**:
```bash
# Clear Docker cache
docker system prune -a

# Rebuild from scratch
docker-compose build --no-cache

# Check logs
docker-compose logs backend
```

**Port Conflicts**:
```bash
# Check port usage
netstat -an | grep :7777
lsof -i :7777

# Use different ports
export BACKEND_PORT=7778
docker-compose up -d
```

**GPU Access Issues**:
```bash
# Check NVIDIA Docker runtime
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi

# Install NVIDIA Docker runtime
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
```

### Debug Commands
```bash
# Check container status
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Execute commands in containers
docker-compose exec backend bash
docker-compose exec frontend sh

# Monitor resource usage
docker stats
```

## Deployment Workflows

### Local Development
```bash
# Start development environment
./infrastructure/scripts/unix/start.sh

# Or with Docker
docker-compose up -d

# Access applications
open http://localhost:3000  # Frontend
open http://localhost:7777  # Backend API
```

### Staging Deployment
```bash
# Deploy to staging
docker-compose -f infrastructure/docker/docker-compose.staging.yml up -d

# Run integration tests
pytest tests/integration/ -v

# Validate deployment
curl -f http://staging.auriel.ai/health
```

### Production Deployment
```bash
# Deploy to production
docker-compose -f infrastructure/docker/docker-compose.prod.yml up -d

# Smoke tests
curl -f https://api.auriel.ai/health

# Monitor deployment
docker-compose -f infrastructure/docker/docker-compose.prod.yml logs -f
```

## Next Development Steps

### Phase 1: Docker Configuration (Week 1)
1. **Create Dockerfiles**
   - Backend container with FastAPI and AI dependencies
   - Frontend container with Next.js build
   - AI-specific container with GPU support

2. **Docker Compose Setup**
   - Development orchestration
   - Production orchestration  
   - Environment variable management

3. **Cross-platform Testing**
   - Windows Docker Desktop validation
   - macOS Docker validation
   - Linux Docker validation

### Phase 2: CI/CD Pipeline (Week 2)
1. **GitHub Actions Setup**
   - Automated testing on PR
   - Automated deployment on merge
   - Multi-platform builds

2. **Deployment Automation**
   - Infrastructure as code
   - Automated rollbacks
   - Health checks and monitoring

### Phase 3: Production Hardening (Week 3)
1. **Security Implementation**
   - Container security scanning
   - Secrets management
   - Network security policies

2. **Monitoring & Observability**
   - Logging aggregation
   - Metrics collection
   - Alerting setup

## References

- [Deployment Guide](../DEPLOYMENT_GUIDE.md) - Complete deployment procedures
- [Production Runbook](../PRODUCTION_RUNBOOK.md) - Operations manual
- [Docker Documentation](https://docs.docker.com/) - Docker reference
- [Security Guide](../docs/06-security/README.md) - Security best practices