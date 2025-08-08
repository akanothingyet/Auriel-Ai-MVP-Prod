# Auriel AI Deployment Guide

## Overview

This guide covers deployment procedures for Auriel AI across different environments, from local development to production deployment. The system is designed for simplicity and reliability with multiple deployment options.

## Quick Start Options

### Option 1: One-Command Deployment (Recommended)
```bash
# Clone and start everything automatically
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp
python start_complete_system.py
```

### Option 2: Backend Only
```bash
# Just the FastAPI server with built-in UI
python auriel_real_server.py
# Access at http://localhost:7777
```

### Option 3: Development Mode
```bash
# Terminal 1: Backend
python auriel_real_server.py

# Terminal 2: Frontend (optional)
cd frontend && npm run dev
# Access at http://localhost:3000
```

## Prerequisites

### System Requirements

**Minimum Requirements**:
- **OS**: Windows 10+, macOS 10.15+, Ubuntu 18.04+
- **Python**: 3.8+ (3.9 recommended)
- **Node.js**: 16+ (for frontend development)
- **Memory**: 4GB RAM minimum
- **Storage**: 10GB free space
- **CPU**: 2+ cores

**Recommended Requirements**:
- **Memory**: 8GB+ RAM
- **Storage**: 50GB+ SSD storage
- **CPU**: 4+ cores
- **GPU**: NVIDIA GPU with 4GB+ VRAM (optional, for Whisper acceleration)

### Software Dependencies

#### Core Dependencies
```bash
# Python (required)
python --version  # Should be 3.8+

# FFmpeg (required for video processing)
ffmpeg -version

# Node.js (optional, for frontend development)
node --version    # Should be 16+
npm --version
```

#### Installing Dependencies

**Ubuntu/Debian**:
```bash
# System packages
sudo apt update
sudo apt install python3 python3-pip ffmpeg git

# Optional: NVIDIA CUDA for GPU acceleration
sudo apt install nvidia-cuda-toolkit
```

**macOS**:
```bash
# Using Homebrew
brew install python ffmpeg git

# Optional: Node.js for frontend
brew install node
```

**Windows**:
```powershell
# Install Python from python.org
# Install FFmpeg from https://ffmpeg.org/download.html
# Add FFmpeg to PATH

# Optional: Install Node.js from nodejs.org
```

## Installation Procedures

### 1. Repository Setup
```bash
# Clone the repository
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# Verify structure
ls -la
# Should see: auriel_real_server.py, simplified_ai_orchestrator.py, requirements.txt
```

### 2. Python Environment Setup

#### Option A: Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Option B: System Installation
```bash
# Install directly to system Python
pip install -r requirements.txt
```

#### Option C: Conda Environment
```bash
# Create conda environment
conda create -n auriel python=3.9
conda activate auriel

# Install dependencies
pip install -r requirements.txt
```

### 3. Frontend Setup (Optional)
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Build for production (optional)
npm run build

# Return to root
cd ..
```

### 4. Verify Installation
```bash
# Test Python dependencies
python -c "import fastapi, uvicorn, requests; print('Core dependencies OK')"

# Test Whisper (optional, will install on first use)
python -c "
try:
    import whisper
    print('Whisper available')
except ImportError:
    print('Whisper will be installed on first use')
"

# Test FFmpeg
ffmpeg -version | head -1
```

## Environment Configuration

### Environment Variables

Create `.env` file in project root:
```bash
# Optional configuration
WHISPER_MODEL_SIZE=base          # tiny, base, small, medium, large
WHISPER_DEVICE=auto              # auto, cpu, cuda
MAX_UPLOAD_SIZE=10737418240      # 10GB in bytes
LOG_LEVEL=INFO                   # DEBUG, INFO, WARNING, ERROR
SERVER_HOST=0.0.0.0              # Server bind address
SERVER_PORT=7777                 # Server port
FRONTEND_PORT=3000               # Frontend port (dev mode)

# Production settings
PYTHONPATH=/path/to/auriel-ai
STORAGE_ROOT=/data/auriel-storage
```

### Storage Configuration

The system automatically creates storage directories:
```bash
# Default structure (created automatically)
storage/
├── uploads/       # Video uploads
├── clips/         # Generated clips  
├── subtitles/     # Subtitle files
└── thumbnails/    # Video thumbnails
```

**Custom Storage Location**:
```bash
# Set custom storage path
export STORAGE_ROOT="/data/auriel-storage"
python auriel_real_server.py
```

### GPU Configuration (Optional)

#### NVIDIA CUDA Setup
```bash
# Check CUDA availability
nvidia-smi

# Install CUDA-enabled PyTorch
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Verify GPU detection
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
```

#### Force CPU Mode
```bash
# If GPU causes issues, force CPU mode
export WHISPER_DEVICE=cpu
python auriel_real_server.py
```

## Deployment Options

### Development Deployment

#### Single Process (Fastest Start)
```bash
# Start backend with built-in web UI
python auriel_real_server.py

# Access:
# - Main interface: http://localhost:7777
# - Upload page: http://localhost:7777/upload  
# - Clips gallery: http://localhost:7777/clips
# - API docs: http://localhost:7777/docs
```

#### Dual Process (Full Development)
```bash
# Terminal 1: Backend API
python auriel_real_server.py

# Terminal 2: Frontend development server
cd frontend
npm run dev

# Access:
# - Frontend: http://localhost:3000 (React dev server)
# - Backend: http://localhost:7777 (API + built-in UI)
```

### Production Deployment

#### Process Management with Supervisor

**Install Supervisor**:
```bash
# Ubuntu/Debian
sudo apt install supervisor

# macOS
brew install supervisor

# Start supervisor
sudo systemctl enable supervisor
sudo systemctl start supervisor
```

**Configuration** (`/etc/supervisor/conf.d/auriel.conf`):
```ini
[program:auriel-backend]
command=/path/to/venv/bin/python auriel_real_server.py
directory=/path/to/auriel-ai-mvp
user=auriel
autostart=true
autorestart=true
startsecs=10
startretries=3
stdout_logfile=/var/log/auriel/backend.log
stderr_logfile=/var/log/auriel/backend_error.log
environment=PYTHONPATH="/path/to/auriel-ai-mvp"

[program:auriel-frontend]
command=/usr/bin/npm start
directory=/path/to/auriel-ai-mvp/frontend
user=auriel
autostart=true
autorestart=true
stdout_logfile=/var/log/auriel/frontend.log
stderr_logfile=/var/log/auriel/frontend_error.log
```

**Start Services**:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start auriel-backend
sudo supervisorctl start auriel-frontend
```

#### Systemd Service (Linux)

**Backend Service** (`/etc/systemd/system/auriel-backend.service`):
```ini
[Unit]
Description=Auriel AI Backend
After=network.target

[Service]
Type=simple
User=auriel
Group=auriel
WorkingDirectory=/path/to/auriel-ai-mvp
Environment=PYTHONPATH=/path/to/auriel-ai-mvp
ExecStart=/path/to/venv/bin/python auriel_real_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Enable and Start**:
```bash
sudo systemctl daemon-reload
sudo systemctl enable auriel-backend
sudo systemctl start auriel-backend
sudo systemctl status auriel-backend
```

### Docker Deployment

#### Single Container (Backend Only)

**Dockerfile**:
```dockerfile
FROM python:3.9-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create storage directories
RUN mkdir -p /app/storage/{uploads,clips,subtitles,thumbnails}

# Expose port
EXPOSE 7777

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s \
    CMD curl -f http://localhost:7777/health || exit 1

# Start application
CMD ["python", "auriel_real_server.py"]
```

**Build and Run**:
```bash
# Build image
docker build -t auriel-ai:latest .

# Run container
docker run -d \
    --name auriel-backend \
    -p 7777:7777 \
    -v /data/auriel:/app/storage \
    --restart unless-stopped \
    auriel-ai:latest

# Check logs
docker logs -f auriel-backend
```

#### Multi-Container with Docker Compose

**docker-compose.yml**:
```yaml
version: '3.8'

services:
  backend:
    build: .
    container_name: auriel-backend
    ports:
      - "7777:7777"
    volumes:
      - ./storage:/app/storage
      - ./logs:/app/logs
    environment:
      - WHISPER_MODEL_SIZE=base
      - LOG_LEVEL=INFO
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:7777/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  frontend:
    build: 
      context: ./frontend
      dockerfile: Dockerfile
    container_name: auriel-frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:7777
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  storage:
  logs:
```

**Frontend Dockerfile** (`frontend/Dockerfile`):
```dockerfile
FROM node:18-slim

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
```

**Deploy with Compose**:
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Cloud Deployment

#### AWS EC2 Deployment

**1. Launch EC2 Instance**:
```bash
# Choose instance type based on requirements:
# - t3.medium: Development/testing (4GB RAM)
# - t3.large: Small production (8GB RAM)
# - c5.xlarge: High performance (16GB RAM)
# - p3.2xlarge: GPU acceleration (GPU + 61GB RAM)
```

**2. Setup Instance**:
```bash
# Connect to instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3 python3-pip ffmpeg git supervisor nginx

# Clone and setup Auriel AI
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp
pip3 install -r requirements.txt

# Configure as production service
sudo cp deployment/supervisor/auriel.conf /etc/supervisor/conf.d/
sudo supervisorctl reread && sudo supervisorctl update
```

**3. Nginx Configuration** (`/etc/nginx/sites-available/auriel`):
```nginx
server {
    listen 80;
    server_name your-domain.com;

    # File upload size limit
    client_max_body_size 10G;

    # Proxy to backend
    location / {
        proxy_pass http://127.0.0.1:7777;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket support
    location /ws/ {
        proxy_pass http://127.0.0.1:7777;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Static files and video streaming
    location /api/v1/clip/stream/ {
        proxy_pass http://127.0.0.1:7777;
        proxy_buffering off;
        proxy_set_header Range $http_range;
    }
}
```

**4. SSL with Let's Encrypt**:
```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

#### Google Cloud Platform Deployment

**1. Setup GCP Project**:
```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
gcloud init

# Create project
gcloud projects create auriel-ai-project
gcloud config set project auriel-ai-project
```

**2. Deploy to Cloud Run**:
```bash
# Build and deploy
gcloud builds submit --tag gcr.io/auriel-ai-project/auriel-backend
gcloud run deploy auriel-backend \
    --image gcr.io/auriel-ai-project/auriel-backend \
    --platform managed \
    --region us-central1 \
    --memory 4Gi \
    --cpu 2 \
    --max-instances 10 \
    --timeout 3600 \
    --port 7777
```

**3. Configure Storage**:
```bash
# Create Cloud Storage bucket
gsutil mb gs://auriel-ai-storage

# Mount storage (in container)
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```

## Production Checklist

### Pre-Deployment Verification

#### System Tests
```bash
# 1. Health check
curl http://localhost:7777/health

# 2. Upload test
curl -X POST "http://localhost:7777/api/v1/storage/upload/direct" \
     -F "file=@test_video.mp4"

# 3. AI systems status
curl http://localhost:7777/api/v1/ai-systems/status

# 4. Complete pipeline test
python test_complete_pipeline.py
```

#### Performance Tests
```bash
# Load test with multiple uploads
for i in {1..5}; do
  curl -X POST "http://localhost:7777/api/v1/storage/upload/direct" \
       -F "file=@test_video_$i.mp4" &
done
wait

# Memory usage monitoring
htop  # or ps aux | grep python
```

### Security Hardening

#### File System Security
```bash
# Create dedicated user
sudo useradd -r -s /bin/false auriel
sudo mkdir -p /opt/auriel-ai
sudo chown -R auriel:auriel /opt/auriel-ai

# Set proper permissions
sudo chmod 755 /opt/auriel-ai
sudo chmod -R 644 /opt/auriel-ai/storage
```

#### Network Security
```bash
# Firewall configuration (UFW)
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# Fail2ban for SSH protection
sudo apt install fail2ban
```

#### Application Security
```python
# production_config.py
ALLOWED_ORIGINS = [
    "https://yourdomain.com",
    "https://www.yourdomain.com"
]

MAX_UPLOAD_SIZE = 10737418240  # 10GB
RATE_LIMIT_UPLOADS = "10/hour"
RATE_LIMIT_API = "100/minute"
```

### Monitoring Setup

#### Log Configuration
```python
# Enhanced logging for production
import logging.handlers

handler = logging.handlers.RotatingFileHandler(
    '/var/log/auriel/auriel.log',
    maxBytes=100*1024*1024,  # 100MB
    backupCount=5
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[handler, logging.StreamHandler()]
)
```

#### Health Monitoring Script
```bash
#!/bin/bash
# monitor.sh - Simple health monitoring

HEALTH_URL="http://localhost:7777/health"
LOG_FILE="/var/log/auriel/monitor.log"

check_health() {
    if curl -f -s "$HEALTH_URL" >/dev/null; then
        echo "$(date): Service healthy" >> "$LOG_FILE"
        return 0
    else
        echo "$(date): Service unhealthy - restarting" >> "$LOG_FILE"
        sudo supervisorctl restart auriel-backend
        return 1
    fi
}

# Run every 5 minutes via cron
# */5 * * * * /path/to/monitor.sh
check_health
```

### Backup and Recovery

#### Backup Script
```bash
#!/bin/bash
# backup.sh - Backup critical data

BACKUP_DIR="/backup/auriel-ai"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p "$BACKUP_DIR/$DATE"

# Backup storage directory
tar -czf "$BACKUP_DIR/$DATE/storage.tar.gz" storage/

# Backup configuration
cp .env "$BACKUP_DIR/$DATE/"
cp -r logs/ "$BACKUP_DIR/$DATE/"

# Clean old backups (keep 30 days)
find "$BACKUP_DIR" -type d -mtime +30 -exec rm -rf {} +
```

#### Recovery Procedure
```bash
# 1. Stop services
sudo supervisorctl stop auriel-backend

# 2. Restore from backup
cd /opt/auriel-ai
tar -xzf /backup/auriel-ai/YYYYMMDD_HHMMSS/storage.tar.gz

# 3. Restore configuration
cp /backup/auriel-ai/YYYYMMDD_HHMMSS/.env .

# 4. Start services
sudo supervisorctl start auriel-backend

# 5. Verify health
curl http://localhost:7777/health
```

## Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find process using port 7777
sudo lsof -i :7777
sudo netstat -tulpn | grep :7777

# Kill process
sudo kill -9 <PID>

# Or use the auto-cleanup script
python start_complete_system.py  # Automatically handles port conflicts
```

#### Whisper Installation Issues
```bash
# Install specific version
pip install openai-whisper==20231117

# Install with torch dependencies
pip install torch torchaudio

# Clear pip cache if needed
pip cache purge
```

#### FFmpeg Not Found
```bash
# Verify FFmpeg installation
which ffmpeg
ffmpeg -version

# Add to PATH (if needed)
export PATH=$PATH:/usr/local/bin
echo 'export PATH=$PATH:/usr/local/bin' >> ~/.bashrc
```

#### GPU/CUDA Issues
```bash
# Check CUDA installation
nvidia-smi
nvcc --version

# Force CPU mode if GPU problematic
export WHISPER_DEVICE=cpu
export CUDA_VISIBLE_DEVICES=""
```

#### Permission Errors
```bash
# Fix storage permissions
sudo chown -R $USER:$USER storage/
chmod -R 755 storage/

# SELinux issues (CentOS/RHEL)
sudo setsebool -P httpd_can_network_connect 1
```

### Performance Issues

#### High Memory Usage
```bash
# Monitor memory usage
free -h
ps aux | grep python | head

# Optimize Whisper model size
export WHISPER_MODEL_SIZE=tiny  # Use smaller model

# Clear model cache
python -c "
from backend.core.shared_whisper_service import get_shared_whisper_service
service = get_shared_whisper_service()
service.unload()
"
```

#### Slow Processing
```bash
# Check CPU usage
htop

# Verify GPU acceleration
python -c "
import torch
print('CUDA available:', torch.cuda.is_available())
print('CUDA devices:', torch.cuda.device_count())
"

# Monitor disk I/O
iotop
```

### Log Analysis

#### Key Log Locations
```bash
# Application logs
tail -f /var/log/auriel/auriel.log

# System logs
journalctl -u auriel-backend -f

# Supervisor logs
tail -f /var/log/supervisor/auriel-backend.log

# Docker logs
docker logs -f auriel-backend
```

#### Log Patterns to Monitor
```bash
# Successful processing
grep "PROCESSING COMPLETE" /var/log/auriel/auriel.log

# Failed uploads
grep "UPLOAD FAILED" /var/log/auriel/auriel.log

# AI system errors
grep "AI SYSTEMS" /var/log/auriel/auriel.log | grep ERROR

# WebSocket issues
grep "WebSocket" /var/log/auriel/auriel.log | grep error
```

## Maintenance Procedures

### Regular Maintenance

#### Daily Tasks
```bash
# Check service status
sudo systemctl status auriel-backend

# Monitor disk usage
df -h /opt/auriel-ai/storage/

# Review error logs
tail -50 /var/log/auriel/auriel.log | grep ERROR
```

#### Weekly Tasks
```bash
# Clean up old uploads (>30 days)
find storage/uploads/ -type f -mtime +30 -delete

# Rotate logs
sudo logrotate /etc/logrotate.d/auriel

# Update system packages
sudo apt update && sudo apt upgrade -y
```

#### Monthly Tasks
```bash
# Full backup
./backup.sh

# Performance review
# - Check average processing times
# - Review resource usage trends
# - Update capacity planning

# Security updates
pip install --upgrade -r requirements.txt
npm audit fix  # For frontend
```

### Scaling Procedures

#### Vertical Scaling (Upgrade Server)
```bash
# 1. Stop services gracefully
sudo supervisorctl stop all

# 2. Create snapshot/backup
# (Cloud provider specific)

# 3. Resize instance
# (Cloud provider specific)

# 4. Start services
sudo supervisorctl start all

# 5. Verify performance improvement
```

#### Horizontal Scaling (Load Balancer)
```bash
# 1. Setup multiple instances
# 2. Configure shared storage (NFS/S3)
# 3. Setup load balancer (nginx/AWS ALB)
# 4. Update DNS records
# 5. Test failover scenarios
```

---

This deployment guide provides comprehensive procedures for deploying Auriel AI across different environments. Choose the deployment option that best fits your requirements and follow the appropriate section for detailed setup instructions.