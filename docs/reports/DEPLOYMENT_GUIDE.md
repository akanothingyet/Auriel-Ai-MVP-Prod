# Auriel AI Production Deployment Guide

**Version:** 1.0  
**Target Environment:** Production-ready deployment  
**System Requirements:** 4 Working AI Systems + Infrastructure

## Overview

This guide covers the complete deployment of Auriel AI system from development environment to production-ready infrastructure. The deployment supports the current 4 working AI systems with architecture prepared for scaling to all 52 systems.

## Prerequisites

### System Requirements

#### Minimum Hardware
- **CPU**: 8 cores (Intel i7 or AMD equivalent)
- **RAM**: 32GB RAM (64GB recommended)
- **Storage**: 1TB SSD for system + 5TB for video storage
- **Network**: 1Gbps connection
- **GPU**: NVIDIA GPU with 8GB+ VRAM (optional but recommended)

#### Recommended Production Hardware
- **CPU**: 16+ cores (Intel Xeon or AMD EPYC)
- **RAM**: 128GB RAM
- **Storage**: NVMe SSD RAID array (10TB+)
- **Network**: 10Gbps connection
- **GPU**: Multiple NVIDIA A100 or RTX 4090 GPUs

#### Software Dependencies
- **Operating System**: Ubuntu 22.04 LTS (recommended) or CentOS 8+
- **Python**: 3.8+ (3.10 recommended)
- **Docker**: 24.0+ and Docker Compose 2.20+
- **Node.js**: 18+ (for frontend)
- **FFmpeg**: 4.4+ with GPU acceleration support
- **CUDA**: 11.8+ (if using GPU acceleration)

## Installation Methods

### Method 1: Docker Deployment (Recommended)

#### Step 1: Clone Repository
```bash
# Clone the repository
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# Switch to production branch
git checkout production  # or main for latest
```

#### Step 2: Environment Configuration
```bash
# Copy environment template
cp .env.example .env.production

# Edit production configuration
nano .env.production
```

**Required Environment Variables:**
```bash
# System Configuration
NODE_ENV=production
AURIEL_ENV=production
API_PORT=7777
FRONTEND_PORT=3000

# Database Configuration  
DATABASE_URL=postgresql://auriel:password@postgres:5432/auriel_ai
REDIS_URL=redis://redis:6379

# Storage Configuration
STORAGE_PATH=/app/storage
UPLOADS_PATH=/app/storage/uploads
CLIPS_PATH=/app/storage/clips
SUBTITLES_PATH=/app/storage/subtitles

# AI System Configuration
WHISPER_MODEL=base
WHISPER_DEVICE=cuda  # or cpu
ENABLE_GPU_ACCELERATION=true

# Security Configuration
JWT_SECRET=your-secure-jwt-secret-here
API_KEY=your-secure-api-key-here
ALLOWED_ORIGINS=https://your-domain.com

# External Services (Optional)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key
DIRECTUS_URL=https://your-directus-instance.com
DIRECTUS_TOKEN=your-directus-token

# Monitoring & Logging
LOG_LEVEL=info
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project
```

#### Step 3: Docker Deployment
```bash
# Create production docker-compose override
cp docker-compose.override.yml.example docker-compose.production.yml

# Start production services
docker-compose -f docker-compose.yml -f docker-compose.production.yml up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f auriel-api
```

#### Step 4: Verify Deployment
```bash
# Health check
curl http://localhost:7777/health

# Expected response
{
  "status": "healthy",
  "ai_systems": {
    "total": 4,
    "real_ai_systems": 4,
    "mock_systems": 0
  }
}
```

### Method 2: Manual Installation

#### Step 1: System Setup
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3.10 python3.10-venv python3-pip
sudo apt install -y nodejs npm
sudo apt install -y ffmpeg
sudo apt install -y postgresql postgresql-contrib
sudo apt install -y redis-server
sudo apt install -y nginx
sudo apt install -y certbot python3-certbot-nginx

# Install CUDA (for GPU acceleration)
wget https://developer.download.nvidia.com/compute/cuda/11.8.0/local_installers/cuda_11.8.0_520.61.05_linux.run
sudo sh cuda_11.8.0_520.61.05_linux.run
```

#### Step 2: Database Setup
```bash
# Setup PostgreSQL
sudo -u postgres createuser auriel
sudo -u postgres createdb auriel_ai
sudo -u postgres psql -c "ALTER USER auriel WITH PASSWORD 'secure_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE auriel_ai TO auriel;"

# Setup Redis
sudo systemctl enable redis-server
sudo systemctl start redis-server
```

#### Step 3: Application Setup
```bash
# Create application user
sudo useradd -m -s /bin/bash auriel
sudo usermod -aG docker auriel

# Switch to application user
sudo su - auriel

# Clone and setup application
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install additional AI dependencies
pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cu118
pip install openai-whisper
pip install transformers

# Setup frontend
cd src/frontend
npm install
npm run build
cd ..

# Create storage directories
mkdir -p storage/{uploads,clips,subtitles,thumbnails}
chmod 755 storage/
```

#### Step 4: Service Configuration

**Create systemd service for API:**
```bash
sudo nano /etc/systemd/system/auriel-api.service
```

```ini
[Unit]
Description=Auriel AI API Server
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=auriel
Group=auriel
WorkingDirectory=/home/auriel/auriel-ai-mvp
Environment=PATH=/home/auriel/auriel-ai-mvp/venv/bin
ExecStart=/home/auriel/auriel-ai-mvp/venv/bin/python src/backend/main.py
Restart=always
RestartSec=3
StandardOutput=syslog
StandardError=syslog
SyslogIdentifier=auriel-api

[Install]
WantedBy=multi-user.target
```

**Enable and start services:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable auriel-api
sudo systemctl start auriel-api
sudo systemctl status auriel-api
```

#### Step 5: Nginx Configuration
```bash
sudo nano /etc/nginx/sites-available/auriel-ai
```

```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    # API Backend
    location /api/ {
        proxy_pass http://127.0.0.1:7777;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Health check
    location /health {
        proxy_pass http://127.0.0.1:7777;
    }

    # Static files and frontend
    location / {
        root /home/auriel/auriel-ai-mvp/src/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # File downloads
    location /download/ {
        alias /home/auriel/auriel-ai-mvp/storage/;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }

    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
}
```

**Enable site and SSL:**
```bash
sudo ln -s /etc/nginx/sites-available/auriel-ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Setup SSL certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

## Production Configuration

### Security Hardening

#### Firewall Configuration
```bash
# Configure UFW firewall
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

#### Application Security
```bash
# Set proper file permissions
chmod 600 .env.production
chown -R auriel:auriel storage/
chmod -R 755 storage/

# Restrict API access (if needed)
# Add IP whitelist in nginx configuration
```

### Database Optimization

#### PostgreSQL Configuration
```bash
sudo nano /etc/postgresql/14/main/postgresql.conf
```

```ini
# Memory settings
shared_buffers = 4GB                    # 25% of total RAM
effective_cache_size = 12GB             # 75% of total RAM
maintenance_work_mem = 1GB

# Connection settings
max_connections = 200
work_mem = 64MB

# WAL settings
wal_buffers = 16MB
checkpoint_completion_target = 0.9

# Performance settings
random_page_cost = 1.1
effective_io_concurrency = 200
```

#### Database Backup Strategy
```bash
# Create backup script
nano /home/auriel/backup-db.sh
```

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/auriel/backups"
DB_NAME="auriel_ai"

mkdir -p $BACKUP_DIR

# Database backup
pg_dump $DB_NAME | gzip > $BACKUP_DIR/auriel_db_$DATE.sql.gz

# Keep only 7 days of backups
find $BACKUP_DIR -name "auriel_db_*.sql.gz" -mtime +7 -delete

echo "Database backup completed: $DATE"
```

```bash
chmod +x /home/auriel/backup-db.sh

# Schedule daily backups
crontab -e
0 2 * * * /home/auriel/backup-db.sh
```

### Monitoring & Logging

#### System Monitoring
```bash
# Install monitoring tools
sudo apt install -y htop iotop nethogs

# Setup log rotation
sudo nano /etc/logrotate.d/auriel-ai
```

```
/home/auriel/auriel-ai-mvp/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 auriel auriel
}
```

#### Health Monitoring Script
```bash
nano /home/auriel/health-monitor.sh
```

```bash
#!/bin/bash

# Check API health
HEALTH_STATUS=$(curl -s http://localhost:7777/health | jq -r '.status')

if [ "$HEALTH_STATUS" != "healthy" ]; then
    echo "ALERT: Auriel AI API is not healthy"
    # Send alert (email, slack, etc.)
    systemctl restart auriel-api
fi

# Check disk space
DISK_USAGE=$(df /home/auriel/auriel-ai-mvp/storage | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 90 ]; then
    echo "ALERT: Disk usage is at ${DISK_USAGE}%"
    # Clean up old files or send alert
fi

# Check system resources
MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100.0}')
if [ $MEMORY_USAGE -gt 90 ]; then
    echo "ALERT: Memory usage is at ${MEMORY_USAGE}%"
fi
```

### Performance Optimization

#### GPU Acceleration Setup
```bash
# Verify CUDA installation
nvidia-smi
nvcc --version

# Update environment for GPU acceleration
echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc

# Install PyTorch with CUDA support
pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cu118
```

#### Storage Optimization
```bash
# Setup storage raid (if multiple drives)
sudo mdadm --create --verbose /dev/md0 --level=0 --raid-devices=2 /dev/sdb /dev/sdc
sudo mkfs.ext4 /dev/md0
sudo mkdir /mnt/auriel-storage
sudo mount /dev/md0 /mnt/auriel-storage

# Update storage path in configuration
ln -sf /mnt/auriel-storage /home/auriel/auriel-ai-mvp/storage
```

### Scaling Configuration

#### Load Balancing Setup
```bash
# For multiple server instances
sudo nano /etc/nginx/conf.d/upstream.conf
```

```nginx
upstream auriel_api {
    server 127.0.0.1:7777;
    server 127.0.0.1:7778;  # Additional instance
    server 127.0.0.1:7779;  # Additional instance
}

server {
    listen 80;
    server_name your-domain.com;
    
    location /api/ {
        proxy_pass http://auriel_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

#### Container Orchestration
```yaml
# docker-compose.production.yml
version: '3.8'
services:
  auriel-api:
    build: .
    ports:
      - "7777-7779:7777"
    environment:
      - NODE_ENV=production
    volumes:
      - ./storage:/app/storage
    depends_on:
      - postgres
      - redis
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2.0'
          memory: 8GB
```

## Testing Deployment

### Automated Testing Suite
```bash
# Run system tests
cd tests
python test_production_deployment.py

# Test video processing pipeline
python test_complete_pipeline.py

# Load testing
pip install locust
locust -f load_test.py --host=http://localhost:7777
```

### Manual Testing Checklist
- [ ] API health check responds correctly
- [ ] Video upload functionality works
- [ ] Processing pipeline completes successfully
- [ ] Generated clips are accessible
- [ ] Subtitles are generated correctly
- [ ] Download endpoints function properly
- [ ] Error handling works as expected
- [ ] System recovers from failures gracefully

## Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find process using port
sudo lsof -i :7777
sudo kill -9 <process_id>

# Or use the automatic startup script
python start_auriel_system.py
```

#### GPU Not Detected
```bash
# Check CUDA installation
nvidia-smi
python -c "import torch; print(torch.cuda.is_available())"

# Reinstall CUDA drivers if needed
sudo apt purge nvidia-*
sudo ubuntu-drivers autoinstall
sudo reboot
```

#### High Memory Usage
```bash
# Monitor memory usage
htop
free -h

# Optimize Whisper model size
# Change WHISPER_MODEL from 'large' to 'base' or 'small'
```

#### Slow Processing
```bash
# Check system resources
htop
iotop
nvidia-smi

# Optimize FFmpeg settings
ffmpeg -hwaccels  # Check available hardware acceleration
```

### Log Analysis
```bash
# View API logs
sudo journalctl -u auriel-api -f

# View nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# View system logs
dmesg | tail
```

## Maintenance

### Regular Maintenance Tasks

#### Daily
- Check system health and logs
- Monitor disk space usage
- Verify backup completion

#### Weekly
- Update system packages
- Review performance metrics
- Clean up old temporary files

#### Monthly
- Security updates
- Database optimization
- Performance review and tuning

### Update Procedures

#### Application Updates
```bash
# Backup current installation
cp -r /home/auriel/auriel-ai-mvp /home/auriel/auriel-ai-mvp.backup.$(date +%Y%m%d)

# Pull latest changes
cd /home/auriel/auriel-ai-mvp
git pull origin production

# Update dependencies
source venv/bin/activate
pip install -r requirements.txt

# Restart services
sudo systemctl restart auriel-api
sudo systemctl reload nginx
```

#### System Updates
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Reboot if kernel updates
if [ -f /var/run/reboot-required ]; then
    sudo reboot
fi
```

## Backup & Recovery

### Complete Backup Strategy
```bash
# Full system backup script
#!/bin/bash
BACKUP_ROOT="/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Database backup
pg_dump auriel_ai | gzip > $BACKUP_ROOT/db_$DATE.sql.gz

# Application files
tar -czf $BACKUP_ROOT/app_$DATE.tar.gz /home/auriel/auriel-ai-mvp

# Storage files (videos, clips)
tar -czf $BACKUP_ROOT/storage_$DATE.tar.gz /home/auriel/auriel-ai-mvp/storage

# Configuration files
tar -czf $BACKUP_ROOT/config_$DATE.tar.gz /etc/nginx /etc/systemd/system/auriel-*
```

### Recovery Procedures
```bash
# Database recovery
gunzip -c db_backup.sql.gz | psql auriel_ai

# Application recovery
tar -xzf app_backup.tar.gz -C /

# Storage recovery
tar -xzf storage_backup.tar.gz -C /

# Restart services
sudo systemctl restart auriel-api nginx
```

This deployment guide provides a comprehensive approach to getting Auriel AI running in production with proper security, monitoring, and scalability considerations.