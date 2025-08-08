# Auriel AI MVP Production Deployment Runbook

## Overview

This runbook provides comprehensive procedures for deploying, operating, and maintaining the Auriel AI MVP in production environments. The platform comprises 52 AI systems, Docker services, Supabase, and Directus components working together to deliver intelligent video processing capabilities.

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Deployment Procedures](#deployment-procedures)
3. [Post-Deployment Verification](#post-deployment-verification)
4. [Rollback Procedures](#rollback-procedures)
5. [Monitoring Setup](#monitoring-setup)
6. [Operational Procedures](#operational-procedures)
7. [Troubleshooting Guide](#troubleshooting-guide)
8. [Emergency Procedures](#emergency-procedures)
9. [Maintenance Windows](#maintenance-windows)
10. [Performance Optimization](#performance-optimization)

---

## Pre-Deployment Checklist

### Infrastructure Requirements

#### Hardware Specifications
- [ ] **CPU**: Minimum 16 cores, Recommended 32+ cores
- [ ] **RAM**: Minimum 64GB, Recommended 128GB+
- [ ] **GPU**: NVIDIA RTX 3090 (24GB VRAM) or better
- [ ] **Storage**: 
  - [ ] NVMe SSD: 2TB+ for models and cache
  - [ ] High-speed storage: 10TB+ for video processing
- [ ] **Network**: 10Gbps+ bandwidth for video uploads

#### Software Prerequisites
- [ ] **Docker**: Version 24.0+
- [ ] **Docker Compose**: Version 2.20+
- [ ] **Python**: Version 3.9-3.11
- [ ] **PostgreSQL**: Version 15+ (for external DB)
- [ ] **Redis**: Version 7.0+ (for external cache)
- [ ] **Nginx**: Version 1.20+ (for reverse proxy)

### Environment Configuration

#### Required Environment Variables
```bash
# Core Configuration
export POSTGRES_PASSWORD="<secure-password>"
export DIRECTUS_KEY="<32-char-random-key>"
export DIRECTUS_SECRET="<64-char-random-secret>"
export JWT_SECRET="<64-char-jwt-secret>"
export APP_SECRET="<64-char-app-secret>"

# API Keys
export SUPABASE_ANON_KEY="<supabase-anon-key>"
export SUPABASE_SERVICE_ROLE_KEY="<supabase-service-key>"
export OPENAI_API_KEY="<openai-api-key>"

# URLs
export DIRECTUS_PUBLIC_URL="https://admin.yourapp.com"
export SUPABASE_PUBLIC_URL="https://api.yourapp.com"
export PUBLIC_URL="https://yourapp.com"

# Credentials
export ADMIN_EMAIL="admin@yourapp.com"
export ADMIN_PASSWORD="<secure-admin-password>"
```

#### Security Checklist
- [ ] All secrets are randomly generated (minimum 32 characters)
- [ ] Database passwords meet complexity requirements
- [ ] SSL certificates are valid and properly configured
- [ ] Firewall rules are configured for required ports only
- [ ] API keys have appropriate permissions and rate limits
- [ ] Backup encryption keys are securely stored
- [ ] Log retention policies are configured

#### Network Configuration
- [ ] **Ports Open**:
  - [ ] 80/443 (HTTP/HTTPS) - Public web traffic
  - [ ] 8055 (Directus Admin) - Internal/VPN only
  - [ ] 54321 (Supabase API) - Backend services
  - [ ] 54323 (Supabase Studio) - Internal/VPN only
- [ ] **Load Balancer**: Configured for high availability
- [ ] **CDN**: Setup for static assets and video delivery
- [ ] **DNS**: All domains properly configured with health checks

### Backup Strategy

#### Pre-Deployment Backup
- [ ] **Database Backup**:
  ```bash
  pg_dump -h localhost -U postgres -d auriel_ai_db > backup_pre_deployment_$(date +%Y%m%d_%H%M%S).sql
  ```
- [ ] **Configuration Backup**:
  ```bash
  tar -czf config_backup_$(date +%Y%m%d_%H%M%S).tar.gz \
    .env* docker-compose*.yml config/ auriel-ai-platform/volumes/
  ```
- [ ] **Model Backup**:
  ```bash
  tar -czf models_backup_$(date +%Y%m%d_%H%M%S).tar.gz models/ secure_model_storage/
  ```

#### Backup Verification
- [ ] All backup files are readable and complete
- [ ] Backup restoration tested in staging environment
- [ ] Backup files stored in secure, separate location
- [ ] Recovery time objective (RTO) documented and tested

---

## Deployment Procedures

### Phase 1: Infrastructure Preparation

#### 1.1 System Preparation
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y curl wget git unzip htop iotop nethogs

# Configure system limits
echo "* soft nofile 65536" | sudo tee -a /etc/security/limits.conf
echo "* hard nofile 65536" | sudo tee -a /etc/security/limits.conf
echo "fs.file-max = 2097152" | sudo tee -a /etc/sysctl.conf

# Reload limits
sudo sysctl -p
```

#### 1.2 Docker Environment Setup
```bash
# Create deployment directory
mkdir -p /opt/auriel-ai
cd /opt/auriel-ai

# Clone repository
git clone https://github.com/your-org/auriel-ai-mvp-mvp.git .
git checkout main

# Set proper permissions
chmod +x scripts/*.sh
chmod 600 .env*
```

#### 1.3 Environment Configuration
```bash
# Copy and configure environment files
cp .env.template .env.production
cp auriel-ai-platform/.env.template auriel-ai-platform/.env

# Generate secure secrets
./scripts/security/generate-secrets.sh

# Validate configuration
./scripts/dev/validate-config.sh production
```

### Phase 2: Core Services Deployment

#### 2.1 Database Initialization
```bash
# Start PostgreSQL service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d postgres

# Wait for database to be ready
timeout 60 bash -c 'until docker exec auriel-postgres pg_isready -U postgres; do sleep 2; done'

# Initialize database schema
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -f /docker-entrypoint-initdb.d/init.sql

# Verify database initialization
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT count(*) FROM information_schema.tables;"
```

#### 2.2 Cache Layer Setup
```bash
# Configure Redis
mkdir -p config/redis
cp config/redis/redis.conf.template config/redis/redis.conf

# Start Redis service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d redis

# Verify Redis connectivity
docker exec auriel-redis redis-cli ping
```

#### 2.3 Directus Control Plane
```bash
# Start Directus service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d directus

# Wait for Directus to be ready
timeout 120 bash -c 'until curl -f http://localhost:8055/server/health; do sleep 5; done'

# Apply Directus schema
docker exec auriel-directus npx directus schema apply /directus/schema/auriel-ai-schema.yaml

# Create admin user if needed
docker exec auriel-directus npx directus users create --email "${ADMIN_EMAIL}" --password "${ADMIN_PASSWORD}" --role administrator
```

### Phase 3: Supabase Services

#### 3.1 Supabase API Gateway
```bash
# Start Kong API Gateway
docker-compose -f auriel-ai-platform/docker-compose.yml up -d kong

# Verify Kong configuration
curl -f http://localhost:54321/health
```

#### 3.2 Authentication Service
```bash
# Start GoTrue auth service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d auth

# Verify auth service
curl -f http://localhost:54321/auth/v1/settings
```

#### 3.3 Real-time Services
```bash
# Start Realtime service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d realtime

# Start Storage service
docker-compose -f auriel-ai-platform/docker-compose.yml up -d storage

# Start PostgREST
docker-compose -f auriel-ai-platform/docker-compose.yml up -d rest

# Start pg_meta
docker-compose -f auriel-ai-platform/docker-compose.yml up -d meta

# Start Supabase Studio
docker-compose -f auriel-ai-platform/docker-compose.yml up -d studio
```

### Phase 4: AI Processing Pipeline

#### 4.1 Model Loading
```bash
# Download AI models
./scripts/ai_processors.py --download-models

# Verify model integrity
python3 -c "
import torch
import os
for model_file in os.listdir('models/'):
    if model_file.endswith('.pth'):
        try:
            torch.load(f'models/{model_file}', map_location='cpu')
            print(f'✅ {model_file} - OK')
        except Exception as e:
            print(f'❌ {model_file} - ERROR: {e}')
"
```

#### 4.2 AI Services Startup
```bash
# Start AI orchestration engine
nohup python3 src/agents/ai_ml/orchestration/ai_orchestration_engine.py > logs/ai-orchestrator.log 2>&1 &

# Start MCP server
cd mcp-server
nohup python3 mcp-server.js > ../logs/mcp-server.log 2>&1 &
cd ..

# Verify AI systems
python3 scripts/dev/performance_baseline.py --verify-ai-systems
```

#### 4.3 Processing Workers
```bash
# Start processing workers
for i in {1..4}; do
    nohup python3 src/core/video_processing/worker.py --worker-id $i > logs/worker-$i.log 2>&1 &
done

# Verify worker status
curl http://localhost:8000/api/v1/workers/status
```

### Phase 5: Web Services

#### 5.1 API Server
```bash
# Start main API server
nohup python3 src/api/main.py --port 8000 --workers 4 > logs/api-server.log 2>&1 &

# Verify API health
curl -f http://localhost:8000/health
```

#### 5.2 Frontend Dashboard
```bash
# Build and start Next.js dashboard
cd auriel-ai-dashboard-v0-ui-dev
npm run build
nohup npm start > ../logs/dashboard.log 2>&1 &
cd ..

# Verify dashboard
curl -f http://localhost:3000
```

#### 5.3 Reverse Proxy
```bash
# Configure Nginx
sudo cp config/nginx/auriel-ai.conf /etc/nginx/sites-available/
sudo ln -sf /etc/nginx/sites-available/auriel-ai.conf /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Verify HTTPS
curl -f https://yourapp.com/health
```

---

## Post-Deployment Verification

### System Health Checks

#### Core Services Verification
```bash
#!/bin/bash
# Health check script

echo "=== Auriel AI Production Health Check ==="

# Check Docker services
echo "📦 Docker Services:"
docker-compose -f auriel-ai-platform/docker-compose.yml ps

# Check database connectivity
echo "🗄️  Database:"
docker exec auriel-postgres pg_isready -U postgres && echo "✅ PostgreSQL - OK" || echo "❌ PostgreSQL - FAILED"

# Check cache
echo "🔄 Cache:"
docker exec auriel-redis redis-cli ping && echo "✅ Redis - OK" || echo "❌ Redis - FAILED"

# Check Directus
echo "🎛️  Control Plane:"
curl -sf http://localhost:8055/server/health > /dev/null && echo "✅ Directus - OK" || echo "❌ Directus - FAILED"

# Check Supabase services
echo "🚀 Supabase Services:"
curl -sf http://localhost:54321/health > /dev/null && echo "✅ Kong API Gateway - OK" || echo "❌ Kong - FAILED"
curl -sf http://localhost:54321/auth/v1/settings > /dev/null && echo "✅ GoTrue Auth - OK" || echo "❌ Auth - FAILED"

# Check AI systems
echo "🤖 AI Systems:"
python3 -c "
from src.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
engine = AIOrchestrationEngine()
status = engine.health_check()
print(f'✅ AI Systems - {status[\"active_systems\"]}/52 Active' if status['healthy'] else '❌ AI Systems - FAILED')
"

# Check API endpoints
echo "🌐 API Endpoints:"
curl -sf http://localhost:8000/health > /dev/null && echo "✅ Main API - OK" || echo "❌ Main API - FAILED"
curl -sf http://localhost:3000 > /dev/null && echo "✅ Dashboard - OK" || echo "❌ Dashboard - FAILED"

echo "=== Health Check Complete ==="
```

#### Performance Verification
```bash
# Load test critical endpoints
./scripts/load_testing/run_performance_tests.sh

# Verify response times
python3 scripts/dev/performance_baseline.py --benchmark

# Check resource utilization
echo "Resource Usage:"
echo "CPU: $(top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1"%"}')"
echo "Memory: $(free | grep Mem | awk '{printf("%.2f%%", $3/$2 * 100.0)}')"
echo "Disk: $(df -h / | awk 'NR==2{printf "%s", $5}')"
```

#### End-to-End Testing
```bash
# Test complete video processing pipeline
python3 tests/integration/test_full_pipeline.py --production

# Test user workflows
python3 tests/integration/test_user_workflows.py

# Verify AI model accuracy
python3 tests/ai_validation/test_model_accuracy.py
```

---

## Rollback Procedures

### Emergency Rollback (< 5 minutes)

#### Level 1: Service Restart
```bash
# Quick service restart
docker-compose -f auriel-ai-platform/docker-compose.yml restart

# Verify services
./scripts/health-check.sh
```

#### Level 2: Configuration Rollback
```bash
# Stop all services
docker-compose -f auriel-ai-platform/docker-compose.yml down

# Restore previous configuration
tar -xzf config_backup_YYYYMMDD_HHMMSS.tar.gz

# Restart services
docker-compose -f auriel-ai-platform/docker-compose.yml up -d

# Verify rollback
./scripts/health-check.sh
```

#### Level 3: Database Rollback
```bash
# Stop all services
docker-compose -f auriel-ai-platform/docker-compose.yml down

# Restore database
docker-compose -f auriel-ai-platform/docker-compose.yml up -d postgres
docker exec auriel-postgres psql -U postgres -d auriel_ai_db < backup_pre_deployment_YYYYMMDD_HHMMSS.sql

# Restart all services
docker-compose -f auriel-ai-platform/docker-compose.yml up -d

# Full verification
./scripts/comprehensive_health_check.sh
```

### Planned Rollback

#### Version Rollback
```bash
# Document current state
./scripts/generate-system-report.sh > rollback_state_$(date +%Y%m%d_%H%M%S).log

# Checkout previous version
git stash
git checkout previous-stable-tag

# Deploy previous version
./scripts/deploy.sh --rollback

# Verify rollback success
./scripts/integration_tests.sh
```

#### Gradual Rollback (Blue-Green)
```bash
# Switch traffic to blue environment
./scripts/traffic-switch.sh blue

# Verify blue environment health
./scripts/health-check.sh --environment blue

# Deactivate green environment
./scripts/environment-deactivate.sh green
```

---

## Monitoring Setup

### Metrics Collection

#### Prometheus Configuration
```yaml
# config/prometheus/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

scrape_configs:
  - job_name: 'auriel-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 10s

  - job_name: 'auriel-workers'
    static_configs:
      - targets: ['localhost:8001', 'localhost:8002', 'localhost:8003', 'localhost:8004']

  - job_name: 'postgres'
    static_configs:
      - targets: ['localhost:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['localhost:9121']

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']

  - job_name: 'cadvisor'
    static_configs:
      - targets: ['localhost:8080']

alertmanager:
  static_configs:
    - targets: ['localhost:9093']
```

#### Alert Rules
```yaml
# config/prometheus/alert_rules.yml
groups:
  - name: auriel-ai-alerts
    rules:
      # Service Health
      - alert: ServiceDown
        expr: up == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.job }} is down"
          description: "{{ $labels.job }} has been down for more than 30 seconds"

      # API Response Time
      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High API response time"
          description: "95th percentile response time is {{ $value }}s"

      # Error Rate
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value | humanizePercentage }}"

      # Database
      - alert: DatabaseConnectionExhaustion
        expr: pg_stat_database_numconns / pg_settings_max_connections > 0.8
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Database connection pool near exhaustion"

      # AI Processing
      - alert: ProcessingQueueBacklog
        expr: auriel_processing_queue_size > 100
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Processing queue backlog"
          description: "{{ $value }} jobs queued for processing"

      # System Resources
      - alert: HighCPUUsage
        expr: 100 - (avg by(instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage"

      - alert: HighMemoryUsage
        expr: (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes > 0.9
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "High memory usage"

      - alert: DiskSpaceLow
        expr: (node_filesystem_size_bytes - node_filesystem_free_bytes) / node_filesystem_size_bytes > 0.85
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Disk space low"
```

### Grafana Dashboards

#### System Overview Dashboard
```json
{
  "dashboard": {
    "title": "Auriel AI - System Overview",
    "panels": [
      {
        "title": "API Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "Requests/sec"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "singlestat",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m]) / rate(http_requests_total[5m])",
            "legendFormat": "Error Rate"
          }
        ]
      },
      {
        "title": "AI Systems Status",
        "type": "table",
        "targets": [
          {
            "expr": "auriel_ai_system_status",
            "legendFormat": "{{ system_name }}"
          }
        ]
      }
    ]
  }
}
```

### Log Aggregation

#### ELK Stack Configuration
```bash
# Start ELK stack
docker-compose -f config/elk/docker-compose.elk.yml up -d

# Configure log shipping
cat > config/filebeat/filebeat.yml << 'EOF'
filebeat.inputs:
  - type: log
    enabled: true
    paths:
      - /opt/auriel-ai/logs/*.log
    fields:
      service: auriel-ai
    fields_under_root: true

output.logstash:
  hosts: ["localhost:5044"]

processors:
  - add_host_metadata:
      when.not.contains.tags: forwarded
EOF

# Start log shipping
sudo /usr/share/filebeat/bin/filebeat -c config/filebeat/filebeat.yml
```

---

## Operational Procedures

### Daily Operations

#### Health Monitoring
```bash
#!/bin/bash
# daily_health_check.sh

DATE=$(date '+%Y-%m-%d %H:%M:%S')
REPORT_FILE="logs/daily_health_$(date +%Y%m%d).log"

echo "=== Daily Health Check - $DATE ===" >> "$REPORT_FILE"

# System resources
echo "System Resources:" >> "$REPORT_FILE"
echo "CPU: $(top -bn1 | grep "Cpu(s)" | sed "s/.*, *\([0-9.]*\)%* id.*/\1/" | awk '{print 100 - $1"%"}')" >> "$REPORT_FILE"
echo "Memory: $(free | grep Mem | awk '{printf("%.2f%%", $3/$2 * 100.0)}')" >> "$REPORT_FILE"
echo "Disk: $(df -h / | awk 'NR==2{printf "%s", $5}')" >> "$REPORT_FILE"

# Service status
echo "Service Status:" >> "$REPORT_FILE"
docker-compose ps >> "$REPORT_FILE"

# Database health
echo "Database Health:" >> "$REPORT_FILE"
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "
SELECT 
  schemaname,
  tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
FROM pg_tables 
WHERE schemaname = 'public' 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC 
LIMIT 10;
" >> "$REPORT_FILE" 2>&1

# Processing statistics
echo "Processing Statistics:" >> "$REPORT_FILE"
curl -s http://localhost:8000/api/v1/statistics/daily >> "$REPORT_FILE"

# Error summary
echo "Error Summary:" >> "$REPORT_FILE"
grep -c "ERROR" logs/*.log | head -10 >> "$REPORT_FILE"

echo "=== End Health Check ===" >> "$REPORT_FILE"
echo "" >> "$REPORT_FILE"

# Send alerts if needed
ERROR_COUNT=$(grep -c "ERROR" logs/*.log | awk -F: '{sum+=$2} END {print sum}')
if [ "$ERROR_COUNT" -gt 100 ]; then
    echo "High error count: $ERROR_COUNT" | mail -s "Auriel AI Alert" admin@yourapp.com
fi
```

#### Log Rotation
```bash
# Configure logrotate
cat > /etc/logrotate.d/auriel-ai << 'EOF'
/opt/auriel-ai/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 auriel auriel
    postrotate
        docker kill -s USR1 $(docker ps -q --filter name=auriel)
    endscript
}
EOF
```

### Weekly Operations

#### Performance Review
```bash
#!/bin/bash
# weekly_performance_review.sh

WEEK_START=$(date -d "7 days ago" '+%Y-%m-%d')
WEEK_END=$(date '+%Y-%m-%d')

echo "=== Weekly Performance Review ($WEEK_START to $WEEK_END) ==="

# Processing statistics
echo "Video Processing Statistics:"
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "
SELECT 
  DATE(created_at) as date,
  COUNT(*) as videos_processed,
  AVG(processing_duration_ms) as avg_processing_time_ms,
  MAX(processing_duration_ms) as max_processing_time_ms
FROM video_processing_jobs 
WHERE created_at >= '$WEEK_START' 
GROUP BY DATE(created_at) 
ORDER BY date;
"

# AI system performance
echo "AI System Performance:"
python3 scripts/analytics/weekly_ai_performance.py --start-date "$WEEK_START" --end-date "$WEEK_END"

# Resource utilization trends
echo "Resource Utilization Trends:"
./scripts/analytics/resource_trends.sh "$WEEK_START" "$WEEK_END"

# Top errors
echo "Top Errors:"
grep "ERROR" logs/*.log | grep -E "$WEEK_START|$WEEK_END" | cut -d' ' -f4- | sort | uniq -c | sort -nr | head -10
```

### Monthly Operations

#### Security Audit
```bash
#!/bin/bash
# monthly_security_audit.sh

echo "=== Monthly Security Audit - $(date) ==="

# Check for outdated packages
echo "Outdated Packages:"
docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.CreatedAt}}" | grep -E "(months|year)"

# SSL certificate status
echo "SSL Certificate Status:"
for domain in yourapp.com api.yourapp.com admin.yourapp.com; do
    expiry=$(echo | openssl s_client -servername "$domain" -connect "$domain:443" 2>/dev/null | openssl x509 -noout -dates | grep notAfter | cut -d= -f2)
    echo "$domain: $expiry"
done

# Access log analysis
echo "Access Log Analysis:"
./scripts/security/analyze_access_logs.sh

# Vulnerability scan
echo "Vulnerability Scan:"
docker run --rm -v /opt/auriel-ai:/app aquasec/trivy fs /app
```

---

## Troubleshooting Guide

### Common Issues

#### Service Won't Start
**Symptoms**: Docker containers exit immediately or fail to start

**Diagnosis**:
```bash
# Check container logs
docker-compose logs [service-name]

# Check resource constraints
docker stats --no-stream

# Check port conflicts
netstat -tulpn | grep -E ":5432|:6379|:8000|:8055"

# Verify configuration
docker-compose config
```

**Solutions**:
1. Check environment variables are set correctly
2. Verify file permissions on volumes
3. Ensure sufficient system resources
4. Check for port conflicts

#### Database Connection Issues
**Symptoms**: Connection refused errors, timeout errors

**Diagnosis**:
```bash
# Test database connectivity
docker exec auriel-postgres pg_isready -U postgres

# Check connection count
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT count(*) FROM pg_stat_activity;"

# Monitor slow queries
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT query, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"
```

**Solutions**:
1. Increase connection pool size
2. Optimize slow queries
3. Add database indexes
4. Consider read replicas for scaling

#### AI Processing Failures
**Symptoms**: Video processing stuck, model loading errors

**Diagnosis**:
```bash
# Check GPU utilization
nvidia-smi

# Check model files
ls -la models/
du -sh models/*

# Check processing queue
curl http://localhost:8000/api/v1/processing/queue/status

# Check worker logs
tail -f logs/worker-*.log
```

**Solutions**:
1. Restart processing workers
2. Clear processing cache
3. Verify model integrity
4. Check GPU memory availability

#### High Memory Usage
**Symptoms**: Out of memory errors, container restarts

**Diagnosis**:
```bash
# Monitor memory usage
watch -n 5 'free -m && docker stats --no-stream'

# Check for memory leaks
python3 -c "
import gc
import psutil
process = psutil.Process()
print(f'Memory: {process.memory_info().rss / 1024 / 1024:.2f} MB')
print(f'Objects: {len(gc.get_objects())}')
"
```

**Solutions**:
1. Implement proper cleanup in AI processing
2. Increase container memory limits
3. Optimize batch processing sizes
4. Use model quantization to reduce memory usage

### Performance Issues

#### Slow API Response Times
**Investigation**:
```bash
# API response time benchmark
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/api/v1/videos

# Database query analysis
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "SELECT query, calls, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"

# Check cache hit rate
docker exec auriel-redis redis-cli info stats | grep hit_rate
```

**Optimization**:
1. Add database indexes for frequently queried columns
2. Implement Redis caching for expensive operations
3. Use connection pooling
4. Optimize API endpoints with pagination

#### Video Processing Bottlenecks
**Investigation**:
```bash
# Processing queue analysis
python3 scripts/analytics/processing_bottleneck_analysis.py

# Worker utilization
curl http://localhost:8000/api/v1/workers/utilization

# GPU utilization over time
nvidia-smi dmon -s mu -d 5 -c 12
```

**Optimization**:
1. Scale processing workers horizontally
2. Optimize AI model inference batch sizes
3. Implement video preprocessing pipeline
4. Use GPU memory more efficiently

---

## Emergency Procedures

### Critical System Failure

#### Emergency Response Team
- **Incident Commander**: Primary on-call engineer
- **Database Expert**: Database administrator
- **Infrastructure Expert**: DevOps engineer
- **AI/ML Expert**: Machine learning engineer

#### Immediate Actions (First 5 minutes)
1. **Assess Impact**:
   ```bash
   # Check service status
   ./scripts/emergency/rapid_health_check.sh
   
   # Check error rates
   curl -s http://localhost:9090/api/v1/query?query=rate\(http_requests_total\{status=~\"5..\"\}\[5m\]\) | jq .
   ```

2. **Implement Circuit Breaker**:
   ```bash
   # Stop accepting new requests
   ./scripts/emergency/enable_maintenance_mode.sh
   
   # Drain existing connections
   ./scripts/emergency/drain_connections.sh
   ```

3. **Initial Triage**:
   ```bash
   # Identify failing components
   docker-compose ps | grep -v "Up"
   
   # Check system resources
   ./scripts/emergency/resource_check.sh
   ```

#### Data Protection (5-15 minutes)
1. **Database Backup**:
   ```bash
   # Emergency database backup
   docker exec auriel-postgres pg_dump -U postgres -d auriel_ai_db | gzip > emergency_backup_$(date +%Y%m%d_%H%M%S).sql.gz
   ```

2. **Processing State Preservation**:
   ```bash
   # Save processing queue state
   curl http://localhost:8000/api/v1/processing/queue/export > processing_state_$(date +%Y%m%d_%H%M%S).json
   ```

#### Recovery Actions (15-30 minutes)
1. **Service Recovery**:
   ```bash
   # Attempt service restart
   ./scripts/emergency/service_recovery.sh
   
   # If restart fails, rollback
   ./scripts/emergency/emergency_rollback.sh
   ```

2. **Verification**:
   ```bash
   # Comprehensive health check
   ./scripts/emergency/full_system_verification.sh
   
   # Performance verification
   ./scripts/emergency/performance_verification.sh
   ```

### Data Loss Prevention

#### Real-time Backup During Emergency
```bash
#!/bin/bash
# emergency_backup.sh

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup/emergency_$TIMESTAMP"

mkdir -p "$BACKUP_DIR"

# Database backup
echo "Backing up database..."
docker exec auriel-postgres pg_dump -U postgres -d auriel_ai_db | gzip > "$BACKUP_DIR/database.sql.gz"

# Configuration backup
echo "Backing up configuration..."
tar -czf "$BACKUP_DIR/config.tar.gz" .env* docker-compose*.yml config/

# Processing data backup
echo "Backing up processing data..."
tar -czf "$BACKUP_DIR/processing_data.tar.gz" data/processing/ logs/

# Model backup (if space allows)
echo "Backing up models..."
tar -czf "$BACKUP_DIR/models.tar.gz" models/ secure_model_storage/

echo "Emergency backup completed: $BACKUP_DIR"
```

### Communication Plan

#### Internal Communication
```bash
# Send alert to team
./scripts/emergency/send_team_alert.sh "CRITICAL: System failure detected"

# Update status page
curl -X POST "https://status.yourapp.com/api/incidents" \
  -H "Authorization: Bearer $STATUS_PAGE_TOKEN" \
  -d '{
    "name": "Service Degradation",
    "status": "investigating",
    "message": "We are currently investigating service issues"
  }'
```

#### External Communication
- Update status page immediately
- Send notification to customers if downtime > 5 minutes
- Provide regular updates every 15 minutes during incident

---

## Maintenance Windows

### Scheduled Maintenance Procedures

#### Pre-Maintenance Checklist
- [ ] Maintenance window scheduled and communicated
- [ ] All stakeholders notified 48 hours in advance
- [ ] Backup procedures completed and verified
- [ ] Rollback plan prepared and tested
- [ ] Emergency contacts available
- [ ] Status page updated

#### Database Maintenance
```bash
#!/bin/bash
# database_maintenance.sh

echo "Starting database maintenance..."

# Create maintenance backup
pg_dump -h localhost -U postgres -d auriel_ai_db > maintenance_backup_$(date +%Y%m%d_%H%M%S).sql

# Update statistics
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "ANALYZE;"

# Reindex large tables
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "REINDEX INDEX CONCURRENTLY idx_videos_upload_date;"

# Vacuum full on weekends only
if [ $(date +%u) -eq 7 ]; then
    docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "VACUUM FULL;"
fi

echo "Database maintenance completed."
```

#### System Updates
```bash
#!/bin/bash
# system_updates.sh

echo "Starting system updates..."

# Update Docker images
docker-compose pull

# Update system packages
sudo apt update && sudo apt upgrade -y

# Restart services with rolling update
./scripts/maintenance/rolling_restart.sh

# Verify system health
./scripts/health-check.sh

echo "System updates completed."
```

#### AI Model Updates
```bash
#!/bin/bash
# model_updates.sh

echo "Starting AI model updates..."

# Download new models
./scripts/ai_processors.py --update-models

# Verify model integrity
python3 scripts/model_verification.py

# Gradual model rollout
./scripts/ai/gradual_model_rollout.sh

# Performance validation
python3 scripts/ai/model_performance_validation.py

echo "AI model updates completed."
```

---

## Performance Optimization

### Database Optimization

#### Query Optimization
```sql
-- Create optimized indexes
CREATE INDEX CONCURRENTLY idx_videos_processing_status ON videos(processing_status, created_at);
CREATE INDEX CONCURRENTLY idx_analytics_events_video_timestamp ON analytics_events(video_id, timestamp);
CREATE INDEX CONCURRENTLY idx_ai_results_video_system ON ai_results(video_id, ai_system, confidence);

-- Partitioning for large tables
CREATE TABLE analytics_events_y2024m01 PARTITION OF analytics_events
FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

-- Materialized views for expensive queries
CREATE MATERIALIZED VIEW mv_daily_processing_stats AS
SELECT 
    DATE(created_at) as date,
    COUNT(*) as total_videos,
    AVG(processing_duration_ms) as avg_processing_time,
    SUM(CASE WHEN processing_status = 'completed' THEN 1 ELSE 0 END) as completed_videos
FROM video_processing_jobs 
GROUP BY DATE(created_at);

-- Refresh materialized views daily
SELECT cron.schedule('refresh-daily-stats', '0 1 * * *', 'REFRESH MATERIALIZED VIEW mv_daily_processing_stats;');
```

#### Connection Pool Tuning
```python
# Optimized database connection settings
DATABASE_CONFIG = {
    'pool_size': 20,
    'max_overflow': 30,
    'pool_timeout': 30,
    'pool_pre_ping': True,
    'pool_recycle': 3600,
    'echo': False,
    'connect_args': {
        'connect_timeout': 10,
        'options': '-c default_transaction_isolation=read_committed'
    }
}
```

### AI Processing Optimization

#### Model Loading Optimization
```python
import torch
from functools import lru_cache

class OptimizedModelLoader:
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model_cache = {}
    
    @lru_cache(maxsize=5)
    def load_model(self, model_name):
        if model_name not in self.model_cache:
            model_path = f"models/{model_name}.pth"
            
            # Load with memory mapping for large models
            model = torch.load(model_path, map_location='cpu', mmap=True)
            
            # Quantize model for inference
            if self.device.type == 'cuda':
                model = torch.quantization.quantize_dynamic(
                    model, {torch.nn.Linear}, dtype=torch.qint8
                )
            
            model.to(self.device)
            model.eval()
            
            self.model_cache[model_name] = model
        
        return self.model_cache[model_name]
    
    def batch_inference(self, model, inputs, batch_size=8):
        results = []
        
        with torch.no_grad():
            for i in range(0, len(inputs), batch_size):
                batch = inputs[i:i+batch_size]
                batch_tensor = torch.stack(batch).to(self.device)
                
                # Mixed precision inference
                with torch.cuda.amp.autocast():
                    batch_results = model(batch_tensor)
                
                results.extend(batch_results.cpu())
                
                # Clear cache between batches
                if self.device.type == 'cuda':
                    torch.cuda.empty_cache()
        
        return results
```

#### Processing Pipeline Optimization
```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp

class OptimizedProcessingPipeline:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=mp.cpu_count())
        self.gpu_semaphore = asyncio.Semaphore(2)  # Limit concurrent GPU operations
    
    async def process_video_optimized(self, video_path):
        # Parallel preprocessing
        preprocessing_tasks = [
            self.extract_audio(video_path),
            self.extract_frames(video_path),
            self.extract_metadata(video_path)
        ]
        
        audio_path, frames, metadata = await asyncio.gather(*preprocessing_tasks)
        
        # GPU-bound operations with semaphore
        async with self.gpu_semaphore:
            ai_results = await self.run_ai_analysis(frames, audio_path)
        
        # CPU-bound post-processing
        final_results = await asyncio.get_event_loop().run_in_executor(
            self.executor, self.post_process_results, ai_results, metadata
        )
        
        return final_results
    
    async def extract_frames(self, video_path):
        # Use FFmpeg for efficient frame extraction
        cmd = [
            'ffmpeg', '-i', video_path,
            '-vf', 'fps=1,scale=224:224',
            '-f', 'image2pipe', '-'
        ]
        
        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE
        )
        
        frames = []
        while True:
            chunk = await process.stdout.read(224 * 224 * 3)
            if not chunk:
                break
            frames.append(self.bytes_to_tensor(chunk))
        
        await process.wait()
        return frames
```

### Caching Strategy

#### Multi-Level Caching
```python
import redis
import json
from functools import wraps

class MultiLevelCache:
    def __init__(self):
        self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
        self.local_cache = {}
        self.local_cache_size = 1000
    
    def cached(self, ttl=300, cache_level='both'):
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                cache_key = f"{func.__name__}:{hash(str(args) + str(kwargs))}"
                
                # Try local cache first
                if cache_level in ['local', 'both'] and cache_key in self.local_cache:
                    return self.local_cache[cache_key]
                
                # Try Redis cache
                if cache_level in ['redis', 'both']:
                    cached_result = self.redis_client.get(cache_key)
                    if cached_result:
                        result = json.loads(cached_result)
                        # Store in local cache
                        if cache_level in ['local', 'both']:
                            self._store_local(cache_key, result)
                        return result
                
                # Compute result
                result = func(*args, **kwargs)
                
                # Store in caches
                if cache_level in ['redis', 'both']:
                    self.redis_client.setex(cache_key, ttl, json.dumps(result))
                
                if cache_level in ['local', 'both']:
                    self._store_local(cache_key, result)
                
                return result
            return wrapper
        return decorator
    
    def _store_local(self, key, value):
        if len(self.local_cache) >= self.local_cache_size:
            # Remove oldest entry (simple LRU)
            oldest_key = next(iter(self.local_cache))
            del self.local_cache[oldest_key]
        
        self.local_cache[key] = value

# Usage
cache = MultiLevelCache()

@cache.cached(ttl=600, cache_level='both')
def expensive_ai_operation(video_id, analysis_type):
    # Expensive computation here
    return results
```

This comprehensive production deployment runbook provides detailed procedures for deploying, operating, and maintaining the Auriel AI MVP platform. It covers all aspects from initial deployment through ongoing operations, troubleshooting, and optimization.

Key features of this runbook:
- **Comprehensive coverage**: Pre-deployment through ongoing operations
- **Production-ready**: Includes monitoring, alerting, and incident response
- **Scalable**: Procedures for handling growth and optimization
- **Maintainable**: Regular maintenance procedures and health checks
- **Disaster recovery**: Detailed rollback and emergency procedures

The runbook should be regularly updated based on operational experience and system evolution.