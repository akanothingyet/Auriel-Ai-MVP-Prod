# Auriel AI MVP - Production Deployment Runbook

**Version:** 1.0  
**Date:** January 28, 2025  
**Status:** READY FOR PRODUCTION LAUNCH

## 🚀 Quick Start Commands

### Immediate Production Launch
```bash
# 1. Start AI Orchestration Service (CRITICAL)
cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp
python3 scripts/processing/ai-orchestration/ai_orchestration_service.py

# 2. Verify AI Service Health
curl http://localhost:8001/health

# 3. Check All Services Status
docker-compose -f deployment/docker/core/docker-compose.production.yml ps

# 4. Validate Production Environment
python3 scripts/dev/performance_baseline.py
```

## 📋 Pre-Launch Checklist

### Environment Preparation
- [ ] **Production secrets configured** in `.env.production`
- [ ] **SSL certificates** installed and validated
- [ ] **Database connections** tested and optimized
- [ ] **Redis cluster** healthy (3 nodes)
- [ ] **Docker services** all running

### Service Health Validation
```bash
# Check each critical service
curl http://localhost:8001/health          # AI Orchestration
curl http://localhost:8055/server/health   # Directus CMS
curl http://localhost:3000                 # Frontend
curl http://localhost:9090                 # Prometheus
curl http://localhost:3001                 # Grafana
```

### Security Validation
```bash
# Run security scans
python3 scripts/security/scan-credentials.py
python3 scripts/security/security_audit.py

# Verify no credential exposure
grep -r "REPLACE_WITH" config/production/
```

## 🎯 Deployment Execution

### Phase 1: Critical Services (0-30 min)

#### Step 1: Start AI Orchestration Service
```bash
# Terminal 1: AI Service
cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp
export FLASK_ENV=production
export FLASK_APP=scripts/processing/ai-orchestration/ai_orchestration_service.py
python3 -m flask run --host=0.0.0.0 --port=8001

# Verify startup
curl http://localhost:8001/health
curl http://localhost:8001/ai/orchestration/status
```

#### Step 2: Fix Directus Health (Parallel)
```bash
# Terminal 2: Directus Debug
docker logs directus
docker exec -it directus sh

# Inside container
curl -v http://localhost:8055/server/health
npx directus database install
npx directus users create --email admin@aurielai.com --password AurielAdmin2025! --role administrator
exit

# Verify fix
curl http://localhost:8055/server/health
```

#### Step 3: Validate Critical Services
```bash
# Check all critical endpoints
./scripts/check-service-health.sh

# Expected outputs:
# ✅ AI Orchestration: Healthy (52/52 systems active)
# ✅ Directus: Healthy (200 OK)
# ✅ Database: Connected
# ✅ Redis: Cluster healthy
```

### Phase 2: Performance Optimization (30-60 min)

#### Step 1: GPU Resource Allocation
```bash
# Check GPU availability
nvidia-smi

# Optimize AI system resource allocation
python3 scripts/dev/postgres-memory-optimizer.py
python3 src/core/gpu/gpu_manager.py --optimize

# Verify GPU allocation
curl http://localhost:8001/ai/orchestration/gpu-status
```

#### Step 2: Video Processing Pipeline
```bash
# Test video processing performance
python3 tests/video_pipeline_validation_suite.py

# Should complete in < 5 minutes
# Monitor with: docker stats
```

### Phase 3: Production Services (60-90 min)

#### Step 1: Start Production Stack
```bash
# Start production services
docker-compose -f deployment/docker/core/docker-compose.production.yml up -d

# Verify all services running
docker-compose -f deployment/docker/core/docker-compose.production.yml ps

# Check health
./scripts/check-service-health.sh
```

#### Step 2: Configure Load Balancer
```bash
# Nginx configuration
docker exec -it auriel-nginx-lb nginx -t
docker exec -it auriel-nginx-lb nginx -s reload

# Test load balancing
curl -H "Host: aurielai.com" http://localhost/
```

### Phase 4: Monitoring & Validation (90-120 min)

#### Step 1: Enable Monitoring
```bash
# Start monitoring stack
docker-compose -f deployment/docker/infrastructure/docker-compose.monitoring.yml up -d

# Configure alerts
curl -X POST http://localhost:9093/-/reload

# Validate dashboards
curl http://localhost:3001  # Grafana
curl http://localhost:9090  # Prometheus
```

#### Step 2: End-to-End Testing
```bash
# Run comprehensive test suite
python3 tests/comprehensive_integration_test.py
python3 tests/phase3_comprehensive_test.py

# Load testing
python3 tests/load_testing/load_test_suite.py
```

## 🏥 Health Checks & Monitoring

### Critical Health Endpoints
```bash
# Service Health Dashboard
curl http://localhost:8001/health | jq .
curl http://localhost:8055/server/health
curl http://localhost:9090/-/healthy
curl http://localhost:3001/api/health

# AI Systems Status
curl http://localhost:8001/ai/orchestration/status | jq .

# Database Health
docker exec -it auriel-postgres-primary pg_isready -U auriel_user
docker exec -it auriel-redis-1 redis-cli ping
```

### Performance Monitoring
```bash
# Real-time metrics
docker stats

# Performance baseline
python3 scripts/dev/performance_baseline.py

# GPU utilization
nvidia-smi -l 1

# Database performance
docker exec -it auriel-postgres-primary psql -U auriel_user -d auriel_ai_db -c "SELECT * FROM pg_stat_activity;"
```

### Key Metrics to Monitor
| Metric | Target | Command |
|--------|--------|---------|
| AI Systems Active | 52/52 | `curl localhost:8001/ai/orchestration/status` |
| API Response Time | <100ms | `curl -w "%{time_total}" localhost:8001/health` |
| Video Processing | <5min | End-to-end test timing |
| Memory Usage | <80% | `docker stats --no-stream` |
| CPU Usage | <70% | `docker stats --no-stream` |
| GPU Utilization | <90% | `nvidia-smi` |

## 🚨 Troubleshooting Guide

### Common Issues & Solutions

#### AI Orchestration Service Won't Start
```bash
# Debug startup issues
cd scripts/processing/ai-orchestration/
python3 -c "
from ai_orchestration_service import initialize_ai_engine
initialize_ai_engine()
"

# Check dependencies
pip3 install -r requirements.txt

# Verify imports
python3 -c "from src.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine"
```

#### Directus Health Check Failing
```bash
# Reset Directus database
docker exec -it directus npx directus database install --force

# Recreate admin user
docker exec -it directus npx directus users create \
  --email admin@aurielai.com \
  --password AurielAdmin2025! \
  --role administrator

# Check database connection
docker exec -it directus npx directus database introspect
```

#### Performance Issues
```bash
# Check bottlenecks
python3 scripts/dev/performance_optimization_test.py

# Optimize database
python3 scripts/dev/postgres-memory-optimizer.py

# Clear caches
docker exec -it auriel-redis-1 redis-cli FLUSHALL
```

#### Docker Services Failing
```bash
# Check logs
docker-compose -f deployment/docker/core/docker-compose.production.yml logs -f

# Restart specific service
docker-compose -f deployment/docker/core/docker-compose.production.yml restart <service_name>

# Full restart (last resort)
docker-compose -f deployment/docker/core/docker-compose.production.yml down
docker-compose -f deployment/docker/core/docker-compose.production.yml up -d
```

## 🔒 Security Operations

### Production Security Checklist
```bash
# Scan for credentials
python3 scripts/security/scan-credentials.py

# Security audit
python3 scripts/security/security_audit.py

# Check SSL certificates
openssl x509 -in config/nginx/ssl/aurielai.crt -text -noout

# Verify no hardcoded secrets
grep -r "password.*=" . --exclude-dir=credential-removal-backup
```

### Access Control Validation
```bash
# Test authentication
curl -X POST http://localhost:8055/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@aurielai.com","password":"AurielAdmin2025!"}'

# Verify role-based access
curl -H "Authorization: Bearer <token>" http://localhost:8055/items/videos
```

## 📊 Go/No-Go Decision Matrix

### GO Criteria (All must pass)
```bash
# Automated validation script
#!/bin/bash
set -e

echo "🔍 Validating GO Criteria..."

# AI Orchestration Service
curl -f http://localhost:8001/health || (echo "❌ AI Service DOWN" && exit 1)
echo "✅ AI Orchestration Service healthy"

# AI Systems Count
ACTIVE_SYSTEMS=$(curl -s http://localhost:8001/ai/orchestration/status | jq .active_systems)
if [ "$ACTIVE_SYSTEMS" -eq 52 ]; then
    echo "✅ All 52 AI systems active"
else
    echo "❌ Only $ACTIVE_SYSTEMS/52 AI systems active"
    exit 1
fi

# Directus Health
curl -f http://localhost:8055/server/health || (echo "❌ Directus unhealthy" && exit 1)
echo "✅ Directus healthy"

# Video Processing Test
START_TIME=$(date +%s)
python3 tests/test_video_processing_time.py
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))
if [ "$DURATION" -lt 300 ]; then  # 5 minutes
    echo "✅ Video processing time: ${DURATION}s (< 5min)"
else
    echo "❌ Video processing time: ${DURATION}s (> 5min)"
    exit 1
fi

# Security Scan
python3 scripts/security/scan-credentials.py --production || (echo "❌ Security issues found" && exit 1)
echo "✅ Security scan passed"

echo "🚀 ALL GO CRITERIA PASSED - READY FOR LAUNCH"
```

### NO-GO Triggers (Any fails launch)
- AI Orchestration service unresponsive
- <90% of AI systems operational  
- Video processing >7 minutes
- Critical security vulnerabilities
- Database connectivity issues
- SSL certificate invalid

## 🔄 Rollback Procedures

### Emergency Rollback (if launch fails)
```bash
# Immediate rollback to stable state
docker-compose -f deployment/docker/core/docker-compose.production.yml down

# Preserve data
docker run --rm -v auriel_postgres_data:/data alpine tar czf /backup/postgres_$(date +%Y%m%d_%H%M%S).tar.gz /data

# Restart previous stable configuration
docker-compose -f deployment/docker/core/docker-compose.yml up -d

# Notify team
echo "🚨 ROLLBACK EXECUTED: $(date)" >> deployment.log
```

### Gradual Recovery
```bash
# Start services one by one
docker-compose -f deployment/docker/core/docker-compose.production.yml up -d postgres-primary
sleep 30
docker-compose -f deployment/docker/core/docker-compose.production.yml up -d redis-node-1
sleep 30
docker-compose -f deployment/docker/core/docker-compose.production.yml up -d directus
sleep 30
# Continue for each service...
```

## 📞 Emergency Contacts & Escalation

### Production Incident Response
1. **Immediate Issues**: Check troubleshooting guide above
2. **Service Failures**: Execute rollback procedures
3. **Data Issues**: Contact database administrator
4. **Security Breaches**: Activate security incident response

### Key Files & Locations
- **Production Config**: `/config/production/.env.production`
- **Docker Compose**: `/deployment/docker/core/docker-compose.production.yml`
- **AI Service**: `/scripts/processing/ai-orchestration/ai_orchestration_service.py`
- **Logs**: `/logs/` and `docker logs <container>`
- **Backups**: `/backups/` and Docker volumes

## 📈 Post-Launch Operations

### First 24 Hours
```bash
# Monitor continuously
watch -n 30 './scripts/check-service-health.sh'

# Check performance every hour
0 * * * * cd /app && python3 scripts/dev/performance_baseline.py >> /logs/performance.log

# Monitor logs
tail -f logs/ai_orchestration.log
tail -f logs/directus.log
docker-compose -f deployment/docker/core/docker-compose.production.yml logs -f
```

### Weekly Maintenance
```bash
# Database optimization
python3 scripts/dev/postgres-memory-optimizer.py

# Clear old logs
find logs/ -name "*.log" -mtime +7 -delete

# Update security certificates
./scripts/security/rotate-credentials.sh

# Performance review
python3 scripts/dev/performance_optimization_test.py
```

---

## ✅ PRODUCTION LAUNCH CHECKLIST

Final validation before going live:

- [ ] All services healthy and responding
- [ ] AI Orchestration Service: 52/52 systems active  
- [ ] Video processing: <5 minutes end-to-end
- [ ] Security scan: No critical issues
- [ ] Monitoring: All dashboards green
- [ ] Team access: Login working for all users
- [ ] Backup: Recent backup verified
- [ ] SSL: Certificates valid and configured
- [ ] Performance: All metrics within targets

**🚀 READY FOR PRODUCTION LAUNCH**

---

*This runbook provides complete operational procedures for Auriel AI MVP production deployment and maintenance.*