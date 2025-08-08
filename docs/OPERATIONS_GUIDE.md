# Auriel AI Operations Guide

## Overview

This guide provides comprehensive operational procedures for maintaining, monitoring, and troubleshooting Auriel AI in production environments. It covers day-to-day operations, incident response, performance optimization, and maintenance procedures.

## System Monitoring

### Health Check Endpoints

#### Primary Health Check
```bash
# Basic health status
curl http://localhost:7777/health

# Expected healthy response
{
  "status": "healthy",
  "timestamp": "2023-12-08T10:30:00Z",
  "ai_systems": {
    "status": "ready",
    "available_systems": 4,
    "total_systems": 4
  },
  "directories": {
    "uploads": 15,
    "clips": 45,
    "thumbnails": 12
  }
}
```

#### Detailed AI Systems Status
```bash
# Comprehensive AI systems information
curl http://localhost:7777/api/v1/ai-systems/status

# Key indicators to monitor:
# - real_ai_systems_count: Should be 4
# - mock_systems_count: Should be 0  
# - real_ai_coverage_percentage: Should be 100.0
```

### Performance Metrics

#### Processing Performance
```bash
# Monitor processing times from logs
grep "PROCESSING COMPLETE" /var/log/auriel/auriel.log | tail -20

# Average processing time calculation
grep "processing_time.*seconds" /var/log/auriel/auriel.log | \
awk '{sum+=$NF; count++} END {print "Average:", sum/count, "seconds"}'
```

#### System Resource Usage
```bash
# Memory usage
free -h
ps aux | grep python | grep auriel

# Disk usage
df -h /opt/auriel-ai/storage/
du -sh /opt/auriel-ai/storage/*

# CPU usage
top -p $(pgrep -f auriel_real_server)
```

#### Video Processing Stats
```bash
# Count processed videos by day
find storage/uploads/ -name "*.mp4" -newermt "1 day ago" | wc -l

# Generated clips count
find storage/clips/ -name "*_shorts.mp4" | wc -l

# Storage usage by category
du -sh storage/uploads/
du -sh storage/clips/
du -sh storage/subtitles/
```

### Log Monitoring

#### Key Log Files
```bash
# Application logs
tail -f /var/log/auriel/auriel.log                    # Main application
tail -f /var/log/supervisor/auriel-backend.log        # Supervisor managed
journalctl -u auriel-backend -f                       # Systemd service
docker logs -f auriel-backend                         # Docker deployment
```

#### Critical Log Patterns

**Success Patterns**:
```bash
# Successful uploads
grep "UPLOAD COMPLETE" /var/log/auriel/auriel.log

# Successful processing
grep "PROCESSING COMPLETE" /var/log/auriel/auriel.log

# AI systems healthy
grep "AI SYSTEMS INITIALIZED AND READY" /var/log/auriel/auriel.log
```

**Error Patterns**:
```bash
# Upload failures
grep "UPLOAD FAILED" /var/log/auriel/auriel.log

# Processing failures  
grep "PROCESSING FAILED" /var/log/auriel/auriel.log

# AI system errors
grep "AI SYSTEMS.*ERROR" /var/log/auriel/auriel.log

# WebSocket connection issues
grep "WebSocket.*error" /var/log/auriel/auriel.log
```

#### Log Analysis Scripts

**Error Rate Calculator**:
```bash
#!/bin/bash
# error_rate.sh - Calculate error rates for the last hour

LOG_FILE="/var/log/auriel/auriel.log"
SINCE=$(date -d '1 hour ago' '+%Y-%m-%d %H:%M:%S')

TOTAL_UPLOADS=$(grep -c "UPLOAD REQUEST RECEIVED" "$LOG_FILE" | \
                grep -A1 "$SINCE" | wc -l)
FAILED_UPLOADS=$(grep -c "UPLOAD FAILED" "$LOG_FILE" | \
                 grep -A1 "$SINCE" | wc -l)

if [ $TOTAL_UPLOADS -gt 0 ]; then
    ERROR_RATE=$(( FAILED_UPLOADS * 100 / TOTAL_UPLOADS ))
    echo "Upload error rate (last hour): $ERROR_RATE% ($FAILED_UPLOADS/$TOTAL_UPLOADS)"
else
    echo "No uploads in the last hour"
fi
```

### Automated Monitoring Setup

#### Health Check Script
```bash
#!/bin/bash
# health_check.sh - Automated health monitoring

HEALTH_URL="http://localhost:7777/health"
LOG_FILE="/var/log/auriel/monitor.log"
ALERT_EMAIL="admin@company.com"

check_health() {
    local response
    local http_code
    
    response=$(curl -s -w "%{http_code}" "$HEALTH_URL")
    http_code=${response: -3}
    
    if [ "$http_code" -eq 200 ]; then
        echo "$(date): Service healthy" >> "$LOG_FILE"
        return 0
    else
        echo "$(date): Service unhealthy (HTTP $http_code)" >> "$LOG_FILE"
        
        # Send alert email
        echo "Auriel AI health check failed at $(date)" | \
        mail -s "Auriel AI Alert: Service Unhealthy" "$ALERT_EMAIL"
        
        # Attempt restart
        sudo supervisorctl restart auriel-backend
        sleep 30
        
        # Recheck after restart
        response=$(curl -s -w "%{http_code}" "$HEALTH_URL")
        http_code=${response: -3}
        
        if [ "$http_code" -eq 200 ]; then
            echo "$(date): Service recovered after restart" >> "$LOG_FILE"
            echo "Auriel AI service recovered after restart" | \
            mail -s "Auriel AI Alert: Service Recovered" "$ALERT_EMAIL"
        else
            echo "$(date): Service failed to recover - manual intervention required" >> "$LOG_FILE"
            echo "Auriel AI service failed to recover - manual intervention required" | \
            mail -s "Auriel AI CRITICAL: Manual Intervention Required" "$ALERT_EMAIL"
        fi
        
        return 1
    fi
}

# Cron entry: */5 * * * * /path/to/health_check.sh
check_health
```

#### Resource Monitoring Script
```bash
#!/bin/bash
# resource_monitor.sh - Monitor system resources

LOG_FILE="/var/log/auriel/resources.log"
TIMESTAMP=$(date)

# Memory usage (percentage)
MEMORY_USAGE=$(free | grep Mem | awk '{printf("%.1f", $3/$2 * 100.0)}')

# Disk usage (percentage)  
DISK_USAGE=$(df /opt/auriel-ai | awk 'NR==2 {print $5}' | sed 's/%//')

# CPU usage (percentage)
CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')

# Storage usage (GB)
STORAGE_USAGE=$(du -sh /opt/auriel-ai/storage/ | awk '{print $1}')

# Log metrics
echo "$TIMESTAMP,Memory:${MEMORY_USAGE}%,Disk:${DISK_USAGE}%,CPU:${CPU_USAGE}%,Storage:${STORAGE_USAGE}" >> "$LOG_FILE"

# Alert thresholds
if [ "${DISK_USAGE}" -gt 85 ]; then
    echo "Disk usage critical: ${DISK_USAGE}%" | \
    mail -s "Auriel AI Alert: Disk Space Low" admin@company.com
fi

if [ "${MEMORY_USAGE%.*}" -gt 90 ]; then
    echo "Memory usage critical: ${MEMORY_USAGE}%" | \
    mail -s "Auriel AI Alert: High Memory Usage" admin@company.com
fi
```

## Incident Response

### Service Outage Response

#### Level 1: Service Unresponsive
```bash
# 1. Check if process is running
ps aux | grep auriel_real_server
systemctl status auriel-backend

# 2. Check port binding
netstat -tulpn | grep :7777
lsof -i :7777

# 3. Review recent logs
tail -100 /var/log/auriel/auriel.log | grep -i error

# 4. Restart service
sudo systemctl restart auriel-backend
# OR
sudo supervisorctl restart auriel-backend

# 5. Verify recovery
curl http://localhost:7777/health
```

#### Level 2: Partial Service Degradation
```bash
# 1. Check AI systems status
curl http://localhost:7777/api/v1/ai-systems/status

# 2. Test upload functionality
curl -X POST "http://localhost:7777/api/v1/storage/upload/direct" \
     -F "file=@test_video.mp4"

# 3. Check storage space
df -h /opt/auriel-ai/storage/

# 4. Monitor active jobs
grep "PROCESSING" /var/log/auriel/auriel.log | tail -20

# 5. If Whisper issues, restart with CPU mode
export WHISPER_DEVICE=cpu
sudo systemctl restart auriel-backend
```

#### Level 3: Data Corruption or Loss
```bash
# 1. Stop service immediately
sudo systemctl stop auriel-backend

# 2. Assess damage
find storage/ -type f -size 0  # Empty files
find storage/ -type f ! -readable  # Unreadable files

# 3. Restore from backup
rsync -av /backup/auriel-ai/latest/storage/ /opt/auriel-ai/storage/

# 4. Verify file integrity
md5sum storage/uploads/*.mp4 > /tmp/checksums.txt

# 5. Start service with verification
sudo systemctl start auriel-backend
curl http://localhost:7777/health
```

### Performance Degradation Response

#### Slow Processing Times
```bash
# 1. Check current processing jobs
grep "PROCESSING" /var/log/auriel/auriel.log | tail -10

# 2. Monitor system resources
htop
iotop  # Disk I/O
nethogs  # Network usage

# 3. Check Whisper model usage
python3 -c "
from backend.core.shared_whisper_service import get_shared_whisper_service
service = get_shared_whisper_service()
print('Status:', service.get_status())
"

# 4. Optimize if needed
# Switch to smaller Whisper model temporarily
export WHISPER_MODEL_SIZE=tiny
sudo systemctl restart auriel-backend

# 5. Clear processing queue if stuck
# (Requires application-specific queue management)
```

#### High Memory Usage
```bash
# 1. Identify memory consumers
ps aux | sort -k4 -nr | head -10

# 2. Check for memory leaks
# Monitor over time
while true; do
    echo "$(date): $(ps -o pid,vsz,rss,comm -p $(pgrep auriel_real_server))"
    sleep 60
done

# 3. Clear model cache
python3 -c "
from backend.core.shared_whisper_service import get_shared_whisper_service
service = get_shared_whisper_service()
service.unload()
print('Model cache cleared')
"

# 4. Restart service if memory leak suspected
sudo systemctl restart auriel-backend
```

### Error Code Response Matrix

| Error Type | Immediate Action | Follow-up | Prevention |
|------------|------------------|-----------|------------|
| Upload Failed | Check disk space, permissions | Review upload validation | Monitor storage usage |
| AI Processing Failed | Check GPU/CPU resources | Review model loading | Resource monitoring |
| WebSocket Disconnected | Check network connectivity | Review client code | Connection pooling |
| Storage Error | Check filesystem health | Run fsck if needed | Regular backups |
| High Memory Usage | Restart service, clear cache | Identify memory leak | Memory monitoring |
| Port Conflict | Kill conflicting process | Update port config | Process monitoring |

## Maintenance Procedures

### Daily Maintenance

#### Morning Health Check
```bash
#!/bin/bash
# daily_health_check.sh - Comprehensive daily health verification

echo "=== Auriel AI Daily Health Check - $(date) ==="

# 1. Service status
if systemctl is-active --quiet auriel-backend; then
    echo "✅ Service is running"
else
    echo "❌ Service is not running"
    exit 1
fi

# 2. Health endpoint
if curl -f -s http://localhost:7777/health >/dev/null; then
    echo "✅ Health endpoint responding"
else
    echo "❌ Health endpoint not responding"
fi

# 3. AI systems status
AI_STATUS=$(curl -s http://localhost:7777/api/v1/ai-systems/status | \
           python3 -c "import sys,json; data=json.load(sys.stdin); print(data['enhanced_ai_status']['real_ai_systems_count'])")
if [ "$AI_STATUS" = "4" ]; then
    echo "✅ All AI systems active ($AI_STATUS/4)"
else
    echo "⚠️ Some AI systems inactive ($AI_STATUS/4)"
fi

# 4. Storage usage
DISK_USAGE=$(df /opt/auriel-ai | awk 'NR==2 {print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -lt 80 ]; then
    echo "✅ Disk usage normal (${DISK_USAGE}%)"
else
    echo "⚠️ Disk usage high (${DISK_USAGE}%)"
fi

# 5. Recent errors
ERROR_COUNT=$(grep -c "ERROR" /var/log/auriel/auriel.log | head -n 1)
if [ "$ERROR_COUNT" -lt 10 ]; then
    echo "✅ Error count normal ($ERROR_COUNT in last 24h)"
else
    echo "⚠️ High error count ($ERROR_COUNT in last 24h)"
fi

# 6. Processing performance
RECENT_JOBS=$(grep "PROCESSING COMPLETE" /var/log/auriel/auriel.log | \
              grep "$(date +%Y-%m-%d)" | wc -l)
echo "📊 Videos processed today: $RECENT_JOBS"

echo "=== Health check completed ==="
```

#### Log Rotation
```bash
# /etc/logrotate.d/auriel
/var/log/auriel/*.log {
    daily
    rotate 30
    missingok
    notifempty
    compress
    delaycompress
    copytruncate
    create 644 auriel auriel
    postrotate
        systemctl reload auriel-backend
    endscript
}
```

### Weekly Maintenance

#### Storage Cleanup
```bash
#!/bin/bash
# weekly_cleanup.sh - Clean up old files and temporary data

echo "=== Weekly Auriel AI Cleanup - $(date) ==="

# 1. Remove old uploads (>30 days)
DELETED_UPLOADS=$(find /opt/auriel-ai/storage/uploads/ -type f -mtime +30 -delete -print | wc -l)
echo "Deleted $DELETED_UPLOADS old uploads"

# 2. Remove orphaned clips (no corresponding upload)
# (Application-specific logic needed)

# 3. Clean temporary files
TEMP_FILES=$(find /tmp -name "tmp*auriel*" -mtime +1 -delete -print | wc -l)
echo "Cleaned $TEMP_FILES temporary files"

# 4. Archive old logs
find /var/log/auriel/ -name "*.log.*" -mtime +90 -delete
echo "Archived old log files"

# 5. Update storage statistics
echo "Storage usage after cleanup:"
du -sh /opt/auriel-ai/storage/*

# 6. Defragment if needed (ext4)
if [ "$(df -T /opt/auriel-ai | awk 'NR==2 {print $2}')" = "ext4" ]; then
    echo "Running e4defrag on storage directory..."
    sudo e4defrag /opt/auriel-ai/storage/
fi
```

#### Security Updates
```bash
#!/bin/bash
# weekly_security_updates.sh - Apply security updates

echo "=== Weekly Security Updates - $(date) ==="

# 1. System package updates
sudo apt update
sudo apt list --upgradable
sudo apt upgrade -y

# 2. Python package updates (security only)
pip list --outdated
pip install --upgrade pip

# 3. Check for security vulnerabilities
npm audit  # For frontend dependencies

# 4. Update SSL certificates if needed
sudo certbot renew --dry-run

# 5. Restart services if kernel updated
if [ -f /var/run/reboot-required ]; then
    echo "Reboot required after updates"
    # Schedule maintenance window for reboot
fi
```

### Monthly Maintenance

#### Performance Review
```bash
#!/bin/bash
# monthly_performance_review.sh - Generate performance report

REPORT_FILE="/var/log/auriel/monthly_report_$(date +%Y%m).txt"

echo "=== Auriel AI Monthly Performance Report - $(date +%B %Y) ===" > "$REPORT_FILE"

# 1. Processing statistics
TOTAL_VIDEOS=$(find /opt/auriel-ai/storage/uploads/ -name "*.mp4" | wc -l)
TOTAL_CLIPS=$(find /opt/auriel-ai/storage/clips/ -name "*_shorts.mp4" | wc -l)

echo "Videos processed: $TOTAL_VIDEOS" >> "$REPORT_FILE"
echo "Clips generated: $TOTAL_CLIPS" >> "$REPORT_FILE"

# 2. Average processing times
PROCESSING_TIMES=$(grep "processing_time.*seconds" /var/log/auriel/auriel.log | \
                  awk '{print $NF}' | \
                  awk '{sum+=$1; count++} END {printf "%.2f", sum/count}')
echo "Average processing time: ${PROCESSING_TIMES} seconds" >> "$REPORT_FILE"

# 3. Error rates
TOTAL_REQUESTS=$(grep -c "UPLOAD REQUEST RECEIVED" /var/log/auriel/auriel.log)
FAILED_REQUESTS=$(grep -c "UPLOAD FAILED\|PROCESSING FAILED" /var/log/auriel/auriel.log)
ERROR_RATE=$(echo "scale=2; $FAILED_REQUESTS * 100 / $TOTAL_REQUESTS" | bc)
echo "Error rate: ${ERROR_RATE}%" >> "$REPORT_FILE"

# 4. Resource utilization peaks
echo "" >> "$REPORT_FILE"
echo "Resource Utilization Summary:" >> "$REPORT_FILE"
awk -F',' '{print $3}' /var/log/auriel/resources.log | \
sort -n | tail -1 | \
sed 's/.*:/Peak CPU usage: /' >> "$REPORT_FILE"

# 5. Storage growth
STORAGE_SIZE=$(du -sh /opt/auriel-ai/storage/ | awk '{print $1}')
echo "Current storage usage: $STORAGE_SIZE" >> "$REPORT_FILE"

echo "Report generated: $REPORT_FILE"
```

#### Backup Verification
```bash
#!/bin/bash
# monthly_backup_verification.sh - Verify backup integrity

BACKUP_DIR="/backup/auriel-ai"
TEST_DIR="/tmp/auriel_backup_test"

echo "=== Monthly Backup Verification - $(date) ==="

# 1. Find latest backup
LATEST_BACKUP=$(ls -t "$BACKUP_DIR" | head -1)
echo "Testing backup: $LATEST_BACKUP"

# 2. Extract test backup
mkdir -p "$TEST_DIR"
cd "$TEST_DIR"
tar -xzf "$BACKUP_DIR/$LATEST_BACKUP/storage.tar.gz"

# 3. Verify file integrity
find storage/ -name "*.mp4" -exec file {} \; | grep -v "MP4\|AVI\|video" && {
    echo "❌ Corrupted video files found in backup"
    exit 1
}

echo "✅ Video files integrity verified"

# 4. Test random files
RANDOM_FILES=$(find storage/ -name "*.mp4" | sort -R | head -3)
for file in $RANDOM_FILES; do
    if [ -s "$file" ]; then
        echo "✅ $file - size OK"
    else
        echo "❌ $file - zero size"
    fi
done

# 5. Cleanup
rm -rf "$TEST_DIR"
echo "Backup verification completed"
```

## Performance Optimization

### System Tuning

#### CPU Optimization
```bash
# Set CPU governor for performance
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Increase file descriptor limits
echo "auriel soft nofile 65536" >> /etc/security/limits.conf
echo "auriel hard nofile 65536" >> /etc/security/limits.conf

# Optimize Python garbage collection
export PYTHONOPTIMIZE=1
export PYTHONUNBUFFERED=1
```

#### Memory Optimization
```bash
# Increase shared memory for larger models
echo "kernel.shmmax = 17179869184" >> /etc/sysctl.conf  # 16GB
echo "kernel.shmall = 4194304" >> /etc/sysctl.conf
sysctl -p

# Configure swap for emergency situations
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

#### Disk I/O Optimization
```bash
# Use faster I/O scheduler for SSD
echo noop | sudo tee /sys/block/sda/queue/scheduler

# Optimize filesystem mount options
# Add to /etc/fstab:
# /dev/sda1 /opt/auriel-ai ext4 defaults,noatime,errors=remount-ro 0 1

# Increase dirty page writeback interval
echo 'vm.dirty_writeback_centisecs = 1500' >> /etc/sysctl.conf
```

### Application Tuning

#### Whisper Model Optimization
```python
# optimized_whisper_config.py - Production Whisper configuration

WHISPER_OPTIMIZATION = {
    "model_size": "base",  # Balance of speed/accuracy
    "device": "cuda" if torch.cuda.is_available() else "cpu",
    "compute_type": "float16",  # Reduce memory usage
    "num_workers": 1,  # Prevent memory issues
    "beam_size": 1,  # Fastest inference
    "patience": 1.0,  # Early stopping
    "length_penalty": 1.0,  # No length penalty
    "repetition_penalty": 1.0,  # No repetition penalty
    "no_speech_threshold": 0.6,  # Skip silence
    "logprob_threshold": -1.0,  # Accept lower confidence
    "compression_ratio_threshold": 2.4,  # Detect repetition
}
```

#### FastAPI Performance Tuning
```python
# production_server_config.py - Optimized server configuration

import uvicorn
from auriel_real_server import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=7777,
        workers=1,  # Single worker for shared Whisper instance
        loop="uvloop",  # Faster event loop
        http="httptools",  # Faster HTTP parser  
        log_level="warning",  # Reduce log overhead
        access_log=False,  # Disable access logs for performance
        server_header=False,  # Remove server header
        date_header=False,  # Remove date header
        keep_alive_timeout=30,
        timeout_keep_alive=30,
        limit_concurrency=100,
        limit_max_requests=1000,
        backlog=2048
    )
```

### Storage Optimization

#### File System Tuning
```bash
# Create separate filesystems for different data types
# /dev/sdb1 -> /opt/auriel-ai/storage/uploads (frequent writes)
# /dev/sdc1 -> /opt/auriel-ai/storage/clips (frequent reads)

# Optimize ext4 for video files
sudo tune2fs -o journal_data_writeback /dev/sdb1
sudo tune2fs -O ^has_journal /dev/sdc1  # Disable journal for read-heavy partition
```

#### Storage Lifecycle Management
```bash
#!/bin/bash
# storage_lifecycle.sh - Implement tiered storage

# Move old clips to slower storage after 90 days
find /opt/auriel-ai/storage/clips/ -name "*.mp4" -mtime +90 \
    -exec rsync {} /mnt/archive/clips/ \; \
    -exec rm {} \;

# Compress old uploads after 180 days
find /opt/auriel-ai/storage/uploads/ -name "*.mp4" -mtime +180 \
    -exec gzip {} \;

# Generate usage report
du -sh /opt/auriel-ai/storage/* | sort -hr
```

## Disaster Recovery

### Backup Procedures

#### Automated Backup Script
```bash
#!/bin/bash
# backup_system.sh - Comprehensive backup solution

BACKUP_ROOT="/backup/auriel-ai"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$BACKUP_ROOT/$DATE"
RETENTION_DAYS=30

# Create backup directory
mkdir -p "$BACKUP_DIR"

echo "Starting backup at $(date)"

# 1. Application files backup
tar -czf "$BACKUP_DIR/application.tar.gz" \
    --exclude=storage \
    --exclude=venv \
    --exclude=node_modules \
    --exclude=__pycache__ \
    /opt/auriel-ai/

# 2. Storage backup (incremental)
rsync -av --link-dest="$BACKUP_ROOT/latest" \
    /opt/auriel-ai/storage/ "$BACKUP_DIR/storage/"

# 3. Configuration backup
cp -r /etc/supervisor/conf.d/auriel* "$BACKUP_DIR/"
cp -r /etc/nginx/sites-available/auriel* "$BACKUP_DIR/" 2>/dev/null || true
cp /opt/auriel-ai/.env "$BACKUP_DIR/"

# 4. Database backup (if applicable)
# mysqldump auriel_db > "$BACKUP_DIR/database.sql"

# 5. Update latest symlink
rm -f "$BACKUP_ROOT/latest"
ln -s "$BACKUP_DIR" "$BACKUP_ROOT/latest"

# 6. Cleanup old backups
find "$BACKUP_ROOT" -maxdepth 1 -type d -mtime +$RETENTION_DAYS \
    -not -name "latest" -exec rm -rf {} +

echo "Backup completed at $(date)"
echo "Backup size: $(du -sh $BACKUP_DIR | cut -f1)"
```

#### Restore Procedures

**Full System Restore**:
```bash
#!/bin/bash
# restore_system.sh - Full system restore procedure

BACKUP_DATE="$1"
BACKUP_DIR="/backup/auriel-ai/$BACKUP_DATE"

if [ -z "$BACKUP_DATE" ]; then
    echo "Usage: $0 <YYYYMMDD_HHMMSS>"
    echo "Available backups:"
    ls -1 /backup/auriel-ai/ | grep -E "^[0-9]{8}_[0-9]{6}$"
    exit 1
fi

echo "Restoring from backup: $BACKUP_DATE"

# 1. Stop services
sudo systemctl stop auriel-backend nginx

# 2. Restore application files
cd /
sudo tar -xzf "$BACKUP_DIR/application.tar.gz"

# 3. Restore storage
sudo rsync -av "$BACKUP_DIR/storage/" /opt/auriel-ai/storage/

# 4. Restore configuration
sudo cp "$BACKUP_DIR/auriel.conf" /etc/supervisor/conf.d/
sudo cp "$BACKUP_DIR/.env" /opt/auriel-ai/

# 5. Fix permissions
sudo chown -R auriel:auriel /opt/auriel-ai/

# 6. Start services
sudo systemctl start auriel-backend nginx
sudo supervisorctl reread && sudo supervisorctl update

# 7. Verify restoration
sleep 10
curl -f http://localhost:7777/health && echo "Restore successful" || echo "Restore failed"
```

### High Availability Setup

#### Load Balancer Configuration (nginx)
```nginx
# /etc/nginx/conf.d/auriel-ha.conf
upstream auriel_backend {
    least_conn;
    server 10.0.1.10:7777 max_fails=3 fail_timeout=30s;
    server 10.0.1.11:7777 max_fails=3 fail_timeout=30s;
    server 10.0.1.12:7777 backup;  # Backup server
}

server {
    listen 80;
    server_name auriel.company.com;

    location / {
        proxy_pass http://auriel_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # Health check
        proxy_next_upstream error timeout invalid_header http_500 http_502 http_503;
        proxy_connect_timeout 5s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

#### Cluster Health Monitor
```bash
#!/bin/bash
# cluster_health_monitor.sh - Monitor cluster health

SERVERS=("10.0.1.10" "10.0.1.11" "10.0.1.12")
HEALTH_ENDPOINT="/health"

for server in "${SERVERS[@]}"; do
    if curl -f -s "http://$server:7777$HEALTH_ENDPOINT" >/dev/null; then
        echo "$server: ✅ Healthy"
    else
        echo "$server: ❌ Unhealthy"
        # Send alert
        echo "Server $server is unhealthy" | \
        mail -s "Auriel AI Cluster Alert" admin@company.com
    fi
done
```

## Security Operations

### Security Monitoring

#### Log Analysis for Security Events
```bash
#!/bin/bash
# security_monitor.sh - Monitor for security events

LOG_FILE="/var/log/auriel/auriel.log"
SECURITY_LOG="/var/log/auriel/security.log"
ALERT_EMAIL="security@company.com"

# Monitor for suspicious upload patterns
LARGE_UPLOADS=$(grep "file_size.*[0-9]\{10,\}" "$LOG_FILE" | wc -l)
if [ "$LARGE_UPLOADS" -gt 10 ]; then
    echo "$(date): Unusual large upload pattern detected ($LARGE_UPLOADS files)" >> "$SECURITY_LOG"
fi

# Monitor for failed authentication attempts (if implemented)
FAILED_AUTH=$(grep -c "401 Unauthorized" "$LOG_FILE")
if [ "$FAILED_AUTH" -gt 50 ]; then
    echo "$(date): High number of authentication failures ($FAILED_AUTH)" >> "$SECURITY_LOG"
    echo "High authentication failure rate detected" | \
    mail -s "Auriel AI Security Alert" "$ALERT_EMAIL"
fi

# Monitor for unusual API access patterns
UNUSUAL_PATHS=$(grep -E "(\.\./)|(admin)|(config)" "$LOG_FILE" | wc -l)
if [ "$UNUSUAL_PATHS" -gt 0 ]; then
    echo "$(date): Suspicious path access detected" >> "$SECURITY_LOG"
fi
```

#### SSL Certificate Monitoring
```bash
#!/bin/bash
# ssl_monitor.sh - Monitor SSL certificate expiration

DOMAIN="auriel.company.com"
EXPIRY_THRESHOLD=30  # Days

EXPIRY_DATE=$(openssl s_client -servername "$DOMAIN" -connect "$DOMAIN:443" 2>/dev/null | \
             openssl x509 -noout -enddate | cut -d= -f2)

EXPIRY_EPOCH=$(date -d "$EXPIRY_DATE" +%s)
CURRENT_EPOCH=$(date +%s)
DAYS_UNTIL_EXPIRY=$(( (EXPIRY_EPOCH - CURRENT_EPOCH) / 86400 ))

if [ "$DAYS_UNTIL_EXPIRY" -le "$EXPIRY_THRESHOLD" ]; then
    echo "SSL certificate expires in $DAYS_UNTIL_EXPIRY days" | \
    mail -s "SSL Certificate Expiration Warning" admin@company.com
fi
```

### Security Hardening Checklist

#### System Level
- [ ] Regular security updates applied
- [ ] Firewall configured (only necessary ports open)
- [ ] SSH key-based authentication only
- [ ] Fail2ban configured for SSH protection
- [ ] Log monitoring for suspicious activity
- [ ] File integrity monitoring (AIDE/Tripwire)
- [ ] Intrusion detection system (fail2ban/OSSEC)

#### Application Level
- [ ] Input validation on all endpoints
- [ ] File type restrictions enforced
- [ ] Upload size limits configured
- [ ] Path traversal protection implemented
- [ ] CORS properly configured for production
- [ ] Security headers implemented
- [ ] Error messages don't expose sensitive information

#### Infrastructure Level
- [ ] TLS/SSL properly configured
- [ ] Certificate auto-renewal working
- [ ] Load balancer security headers
- [ ] Database access restricted
- [ ] Storage access controls implemented
- [ ] Network segmentation in place
- [ ] Backup encryption enabled

---

This operations guide provides comprehensive procedures for maintaining Auriel AI in production. Regular execution of these procedures ensures optimal performance, security, and reliability.