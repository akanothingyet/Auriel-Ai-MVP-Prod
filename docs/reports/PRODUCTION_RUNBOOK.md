# Auriel AI Production Runbook

**Version:** 1.0  
**Target Environment:** Production Operations  
**On-Call Reference:** Critical procedures and troubleshooting

## Emergency Response

### Critical Alerts

#### System Down (Priority 1)
**Symptoms:** API health check returns error, no video processing
**Response Time:** Immediate (< 5 minutes)

```bash
# Immediate checks
curl http://localhost:7777/health
systemctl status auriel-api
docker-compose ps  # If using Docker

# Quick restart
systemctl restart auriel-api
# OR
docker-compose restart auriel-api

# Check logs immediately
journalctl -u auriel-api -f --lines=50
```

**Escalation:** If not resolved in 15 minutes, page senior engineer

#### High Error Rate (Priority 2)
**Symptoms:** >10% of requests failing, processing timeouts
**Response Time:** 15 minutes

```bash
# Check error patterns
tail -f /var/log/auriel/api.log | grep ERROR

# Check resource usage
htop
df -h
nvidia-smi  # If using GPU

# Check processing queue
curl http://localhost:7777/api/processing/queue
```

### Contact Information
- **Primary On-Call:** [Phone: xxx-xxx-xxxx]
- **Secondary On-Call:** [Phone: xxx-xxx-xxxx] 
- **Engineering Manager:** [Slack: @manager]
- **Infrastructure Team:** [Slack: #infrastructure]

## System Monitoring

### Health Check Endpoints

#### Primary Health Check
```bash
# Basic health check
curl -s http://localhost:7777/health | jq

# Expected response
{
  "status": "healthy",
  "ai_systems": {
    "total": 4,
    "real_ai_systems": 4,
    "mock_systems": 0
  },
  "timestamp": "2025-01-27T10:00:00Z"
}
```

#### Detailed System Status
```bash
# Comprehensive status
curl -s http://localhost:7777/status | jq

# Check individual AI systems
curl -s http://localhost:7777/api/ai-systems/status | jq
```

### Key Performance Indicators (KPIs)

#### System Health Metrics
```bash
# Response time monitoring
curl -w "@curl-format.txt" -s -o /dev/null http://localhost:7777/health

# curl-format.txt content:
# time_total: %{time_total}\n
# time_connect: %{time_connect}\n  
# time_starttransfer: %{time_starttransfer}\n
```

**Alert Thresholds:**
- Response Time: >500ms (Warning), >2s (Critical)
- Error Rate: >5% (Warning), >10% (Critical)
- Queue Size: >10 jobs (Warning), >50 jobs (Critical)
- Disk Usage: >80% (Warning), >90% (Critical)
- Memory Usage: >85% (Warning), >95% (Critical)

#### Processing Metrics
```bash
# Check processing queue status
curl -s http://localhost:7777/api/processing/queue | jq '.queue_status'

# Monitor active jobs
watch "curl -s http://localhost:7777/api/processing/queue | jq '.active_jobs'"
```

## Operational Procedures

### Daily Operations Checklist

#### Morning Health Check (9:00 AM)
```bash
#!/bin/bash
# Daily morning checklist script

echo "=== Auriel AI Daily Health Check ==="
date

# 1. System health
echo "1. Checking system health..."
curl -s http://localhost:7777/health || echo "ALERT: Health check failed"

# 2. Disk space
echo "2. Checking disk space..."
df -h | grep -E "(storage|uploads|clips)" 

# 3. Processing queue
echo "3. Checking processing queue..."
curl -s http://localhost:7777/api/processing/queue | jq '.queue_status'

# 4. Error rate (last 24 hours)
echo "4. Checking error logs..."
grep -c "ERROR" /var/log/auriel/api.log

# 5. AI systems status
echo "5. Checking AI systems..."
curl -s http://localhost:7777/api/ai-systems/status | jq '.active_systems'

# 6. Resource usage
echo "6. Checking resource usage..."
echo "Memory: $(free -h | grep Mem | awk '{print $3"/"$2}')"
echo "CPU: $(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)%"

echo "=== Health check complete ==="
```

#### Evening Maintenance (10:00 PM)
```bash
#!/bin/bash
# Daily evening maintenance script

echo "=== Auriel AI Evening Maintenance ==="

# 1. Log rotation
logrotate /etc/logrotate.d/auriel-ai

# 2. Cleanup old files (>7 days)
find /storage/temp -name "*.tmp" -mtime +7 -delete
find /var/log/auriel -name "*.log.*" -mtime +7 -delete

# 3. Database backup
pg_dump auriel_ai | gzip > /backups/auriel_db_$(date +%Y%m%d).sql.gz

# 4. Storage cleanup
python scripts/cleanup_old_files.py --days 30

# 5. System updates check
apt list --upgradable | grep -E "(python|ffmpeg|nvidia)"

echo "=== Maintenance complete ==="
```

### Backup Procedures

#### Database Backup
```bash
# Daily backup script
#!/bin/bash
BACKUP_DIR="/backups/database"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Full database backup
pg_dump auriel_ai | gzip > $BACKUP_DIR/auriel_full_$DATE.sql.gz

# Schema only backup
pg_dump --schema-only auriel_ai > $BACKUP_DIR/auriel_schema_$DATE.sql

# Verify backup
gunzip -t $BACKUP_DIR/auriel_full_$DATE.sql.gz
if [ $? -eq 0 ]; then
    echo "Backup verified successfully"
else
    echo "ALERT: Backup verification failed"
fi

# Keep only 30 days of backups
find $BACKUP_DIR -name "auriel_*.gz" -mtime +30 -delete
```

#### Storage Backup
```bash
# Weekly storage backup
#!/bin/bash
BACKUP_DIR="/backups/storage"
DATE=$(date +%Y%m%d)

# Backup critical configuration files
tar -czf $BACKUP_DIR/config_$DATE.tar.gz \
    /etc/systemd/system/auriel-* \
    /etc/nginx/sites-available/auriel-ai \
    ~/.env.production

# Backup application code (excluding storage)
tar --exclude='storage' -czf $BACKUP_DIR/app_$DATE.tar.gz \
    /home/auriel/auriel-ai-mvp

# Sync storage to backup location (incremental)
rsync -av --delete /storage/ $BACKUP_DIR/storage_sync/
```

### Scaling Operations

#### Horizontal Scaling
```bash
# Add new API server instance
sudo cp /etc/systemd/system/auriel-api.service \
        /etc/systemd/system/auriel-api-2.service

# Edit port configuration
sudo nano /etc/systemd/system/auriel-api-2.service
# Change port from 7777 to 7778

# Start additional instance
sudo systemctl enable auriel-api-2
sudo systemctl start auriel-api-2

# Update load balancer configuration
sudo nano /etc/nginx/conf.d/upstream.conf
```

#### Vertical Scaling
```bash
# Monitor resource usage before scaling
iostat 1 10
free -h
nvidia-smi

# Increase memory limits
sudo systemctl edit auriel-api
# Add:
# [Service]
# MemoryLimit=16G

# Restart with new limits
sudo systemctl daemon-reload
sudo systemctl restart auriel-api
```

## Troubleshooting Guide

### Common Issues

#### Issue: High Memory Usage
**Symptoms:** System becomes unresponsive, OOM kills
**Diagnosis:**
```bash
# Check memory usage by process
ps aux --sort=-%mem | head -10

# Check Whisper model memory usage
python -c "
import torch
if torch.cuda.is_available():
    print(f'GPU Memory: {torch.cuda.memory_allocated()}')
"

# Check for memory leaks
valgrind --tool=memcheck --leak-check=full python backend/api/main.py
```

**Resolution:**
```bash
# Reduce Whisper model size
export WHISPER_MODEL=small  # Instead of base or large

# Clear GPU cache
python -c "import torch; torch.cuda.empty_cache()"

# Restart API server
sudo systemctl restart auriel-api

# Add memory monitoring
echo "*/5 * * * * root free -m | mail -s 'Memory Status' ops@company.com" >> /etc/crontab
```

#### Issue: Video Processing Stuck
**Symptoms:** Videos remain in "processing" status indefinitely
**Diagnosis:**
```bash
# Check processing queue
curl -s http://localhost:7777/api/processing/queue

# Check for stuck FFmpeg processes
ps aux | grep ffmpeg
ps aux | grep python | grep whisper

# Check system resources
htop
iotop -ao

# Check logs for errors
tail -f /var/log/auriel/api.log | grep -E "(ERROR|CRITICAL)"
```

**Resolution:**
```bash
# Kill stuck processes
pkill -f "ffmpeg.*processing"
pkill -f "python.*transcrib"

# Clear processing queue (if needed)
# Implement queue clear endpoint or manual cleanup

# Restart processing service
sudo systemctl restart auriel-api

# Requeue failed videos
python scripts/requeue_failed_videos.py
```

#### Issue: Storage Space Full
**Symptoms:** Upload failures, processing errors
**Diagnosis:**
```bash
# Check disk usage
df -h
du -sh /storage/* | sort -hr

# Find large files
find /storage -size +1G -exec ls -lh {} \;

# Check for temporary files
find /tmp -name "*auriel*" -size +100M
```

**Resolution:**
```bash
# Clean up old clips (>30 days)
find /storage/clips -name "*.mp4" -mtime +30 -delete

# Clean up failed uploads
find /storage/uploads -name "*.tmp" -mtime +1 -delete

# Move old files to archival storage
python scripts/archive_old_content.py --days 90

# Add monitoring
echo "df -h | grep -E '(9[0-9]%|100%)' && echo 'ALERT: Disk space critical'" > /etc/cron.hourly/disk-check
chmod +x /etc/cron.hourly/disk-check
```

#### Issue: AI System Failures
**Symptoms:** Transcription fails, clip generation errors
**Diagnosis:**
```bash
# Test Whisper directly
python -c "
from backend.core.shared_whisper_service import SharedWhisperService
service = SharedWhisperService()
try:
    service.load_model('base')
    print('Whisper OK')
except Exception as e:
    print(f'Whisper Error: {e}')
"

# Test CUDA availability
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"

# Check model files
ls -la ~/.cache/whisper/
```

**Resolution:**
```bash
# Reinstall Whisper
pip uninstall openai-whisper
pip install openai-whisper

# Clear model cache
rm -rf ~/.cache/whisper/

# Reinstall CUDA (if needed)
sudo apt purge nvidia-*
sudo ubuntu-drivers autoinstall
sudo reboot

# Fallback to CPU mode
export WHISPER_DEVICE=cpu
sudo systemctl restart auriel-api
```

### Performance Optimization

#### Database Optimization
```bash
# Database maintenance
sudo -u postgres psql auriel_ai -c "VACUUM FULL;"
sudo -u postgres psql auriel_ai -c "REINDEX DATABASE auriel_ai;"

# Update statistics
sudo -u postgres psql auriel_ai -c "ANALYZE;"

# Check slow queries
sudo -u postgres psql auriel_ai -c "
SELECT query, mean_time, calls 
FROM pg_stat_statements 
ORDER BY mean_time DESC 
LIMIT 10;"
```

#### API Performance Tuning
```bash
# Increase worker processes
# Edit /etc/systemd/system/auriel-api.service
ExecStart=/path/to/venv/bin/uvicorn backend.api.main:app \
    --host 0.0.0.0 \
    --port 7777 \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker

# Add connection pooling
export DATABASE_POOL_SIZE=20
export DATABASE_MAX_OVERFLOW=30

sudo systemctl daemon-reload
sudo systemctl restart auriel-api
```

## Security Procedures

### Security Monitoring
```bash
# Check for suspicious activity
grep -E "(404|403|401)" /var/log/nginx/access.log | tail -20

# Monitor failed login attempts
journalctl -u ssh -f | grep "Failed password"

# Check file integrity
aide --check

# Monitor process changes
ps aux > /tmp/processes.current
diff /tmp/processes.baseline /tmp/processes.current
```

### Security Updates
```bash
# Apply security updates
sudo apt update
sudo apt upgrade -y --security

# Update Python packages
pip list --outdated
pip install --upgrade package_name

# Update Docker images
docker-compose pull
docker-compose up -d

# Check for vulnerabilities
pip-audit
```

### Access Control
```bash
# Review system access
last -n 20
who

# Check sudo usage
grep "sudo" /var/log/auth.log | tail -10

# Review API keys
python scripts/audit_api_keys.py

# Check file permissions
find /storage -type f -perm /o+w -exec ls -l {} \;
```

## Monitoring & Alerting

### Automated Monitoring Script
```bash
#!/bin/bash
# monitoring/health_monitor.sh

ALERT_EMAIL="ops@company.com"
LOG_FILE="/var/log/auriel/health_monitor.log"

log_message() {
    echo "$(date): $1" >> $LOG_FILE
}

send_alert() {
    echo "$1" | mail -s "Auriel AI Alert" $ALERT_EMAIL
    log_message "ALERT: $1"
}

# Check API health
if ! curl -sf http://localhost:7777/health > /dev/null; then
    send_alert "API health check failed"
fi

# Check disk space
DISK_USAGE=$(df /storage | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 90 ]; then
    send_alert "Disk usage critical: ${DISK_USAGE}%"
fi

# Check memory usage
MEMORY_USAGE=$(free | grep Mem | awk '{printf "%.0f", $3/$2 * 100.0}')
if [ $MEMORY_USAGE -gt 95 ]; then
    send_alert "Memory usage critical: ${MEMORY_USAGE}%"
fi

# Check processing queue
QUEUE_SIZE=$(curl -s http://localhost:7777/api/processing/queue | jq -r '.queue_status.queued_jobs')
if [ "$QUEUE_SIZE" -gt 50 ]; then
    send_alert "Processing queue too large: $QUEUE_SIZE jobs"
fi

log_message "Health check completed"
```

### Grafana Dashboard Queries
```bash
# Prometheus metrics (if implemented)
# Response time
rate(http_request_duration_seconds[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])

# Processing queue size
auriel_processing_queue_size

# AI system status
auriel_ai_systems_active
```

## Disaster Recovery

### Recovery Procedures

#### Complete System Recovery
```bash
# 1. Restore from backup
sudo systemctl stop auriel-api

# 2. Restore database
gunzip -c /backups/database/auriel_full_latest.sql.gz | psql auriel_ai

# 3. Restore application
tar -xzf /backups/auriel_app_latest.tar.gz -C /

# 4. Restore configuration
tar -xzf /backups/config_latest.tar.gz -C /

# 5. Verify and start
sudo systemctl start auriel-api
curl http://localhost:7777/health
```

#### Partial Recovery (Data Only)
```bash
# Restore specific video data
python scripts/restore_video_data.py --video-id uuid-string --backup-date 2025-01-27

# Verify restoration
curl http://localhost:7777/api/videos/uuid-string
```

### Business Continuity
- **RTO (Recovery Time Objective):** 4 hours
- **RPO (Recovery Point Objective):** 1 hour
- **Backup Frequency:** Database (daily), Files (weekly)
- **Testing Schedule:** Monthly disaster recovery drills

This runbook provides comprehensive operational procedures for maintaining Auriel AI in production. Keep it updated as the system evolves and new components are added.