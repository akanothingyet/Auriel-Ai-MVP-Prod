# Auriel AI - Comprehensive Debugging Protocols

## 🔧 System Architecture Overview

The Auriel AI system consists of:
- **52 AI Processing Systems** (4 stages)
- **Flask Web Application** (Port 5003)
- **PostgreSQL Database** (Port 5432)
- **Redis Cache** (Port 6379)
- **Directus CMS** (Port 8055) - Optional
- **Supabase Backend** - Optional

## 🚨 Debugging Protocol Categories

### 1. AI Processing System Issues

#### Problem: AI Models Not Loading
```bash
# Diagnosis Commands
python3 -c "from src.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor; ai = ProductionAIProcessor(); print(ai.get_performance_report())"

# Expected Output: 52 AI systems active
# If Failed: Check model configurations and dependencies
```

**Fix Protocol:**
1. Check model configurations in `production_ai_pipeline.py:37-66`
2. Verify all AI system imports and dependencies
3. Restart AI processor with enhanced logging

#### Problem: Processing Pipeline Failure
```bash
# Debug Command
python3 -c "
import logging
logging.basicConfig(level=logging.DEBUG)
from src.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
ai = ProductionAIProcessor()
result = ai.process_video_comprehensive('/tmp/test.mp4', 'debug_job')
print('Success:', result.get('processing_metadata', {}).get('success', False))
"
```

**Fix Protocol:**
1. Enable debug logging: `logging.basicConfig(level=logging.DEBUG)`
2. Check individual stage processing: video_intelligence → content_optimization → platform_intelligence → advanced_features
3. Verify file paths and permissions
4. Monitor memory usage during processing

### 2. Flask Application Issues

#### Problem: Flask App Won't Start
```bash
# Diagnosis Commands
lsof -i :5003  # Check if port is in use
python3 src/gui/app.py --port 5003 --debug  # Start with debug mode

# Log Location
tail -f logs/auriel-ai.log
```

**Fix Protocol:**
1. Kill existing processes: `pkill -f "python3 src/gui/app.py"`
2. Change port: `--port 5004`
3. Check dependencies: `pip3 install -r requirements.txt`
4. Verify upload/processed folders exist

#### Problem: API Endpoints Not Responding
```bash
# Test Commands
curl -v http://localhost:5003/api/status
curl -X POST http://localhost:5003/api/upload -F "file=@test.mp4"
curl http://localhost:5003/api/jobs
```

**Fix Protocol:**
1. Check CORS configuration
2. Verify route definitions in `app.py`
3. Test with different HTTP methods
4. Check for Flask app context issues

### 3. Database Connection Issues

#### Problem: PostgreSQL Connection Failed
```bash
# Diagnosis Commands
brew services list | grep postgresql
psql -h localhost -p 5432 -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "SELECT version();"

# Connection Test
python3 -c "
import psycopg2
conn = psycopg2.connect(
    host='localhost', port=5432, 
    database='auriel_ai_db', user='${MINIO_ROOT_USER}',
    password='AurielAI_SecureDB_2025!'
)
print('Connected:', conn.status)
conn.close()
"
```

**Fix Protocol:**
1. Start PostgreSQL: `brew services start postgresql@15`
2. Create database: `createdb -U ${MINIO_ROOT_USER} auriel_ai_db`
3. Run schema: `psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/init.sql`
4. Check credentials in `.env` file

#### Problem: Database Schema Issues
```bash
# Schema Verification
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "\dt"  # List tables
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "SELECT COUNT(*) FROM users;"
```

**Fix Protocol:**
1. Re-run initialization: `psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/init.sql`
2. Check for migration errors
3. Verify table permissions
4. Reset database if needed: `dropdb auriel_ai_db && createdb auriel_ai_db`

### 4. Redis Cache Issues

#### Problem: Redis Not Available
```bash
# Diagnosis
brew services list | grep redis
redis-cli ping

# Connection Test
python3 -c "import redis; r = redis.Redis(); print(r.ping())"
```

**Fix Protocol:**
1. Start Redis: `brew services start redis`
2. Check port availability: `lsof -i :6379`
3. Test connection with different host/port
4. Fall back to in-memory caching (automatic in code)

### 5. File Upload/Processing Issues

#### Problem: File Upload Fails
```bash
# Test Upload
curl -X POST http://localhost:5003/api/upload \
  -F "file=@test.mp4" \
  -H "Content-Type: multipart/form-data"

# Check Permissions
ls -la data/uploads/
ls -la data/processed/
```

**Fix Protocol:**
1. Create directories: `mkdir -p data/{uploads,processed}`
2. Fix permissions: `chmod 755 data/{uploads,processed}`
3. Check file size limits: `MAX_CONTENT_LENGTH=2147483648` (2GB)
4. Verify secure_filename() function

#### Problem: Video Processing Hangs
```bash
# Monitor Process
ps aux | grep python3
top -p $(pgrep -f "src/gui/app.py")

# Check Processing Queue
python3 -c "
from src.gui.app import processing_jobs
print('Active jobs:', len(processing_jobs))
for job_id, job in processing_jobs.items():
    print(f'{job_id}: {job[\"status\"]} - {job.get(\"progress\", 0)}%')
"
```

**Fix Protocol:**
1. Set processing timeout: Check `TIMEOUT=120` in `.env`
2. Monitor memory usage during processing
3. Restart Flask app to clear stuck jobs
4. Check for infinite loops in AI processing

### 6. Docker/Container Issues

#### Problem: Docker Services Won't Start
```bash
# Diagnosis
docker --version
docker-compose --version
docker info

# Service Status
docker-compose ps
docker-compose logs
```

**Fix Protocol:**
1. Check Docker daemon: `sudo systemctl start docker` (Linux) or start Docker Desktop
2. Rebuild images: `docker-compose build --no-cache`
3. Clean up: `docker system prune -f`
4. Check ports: `docker-compose down && docker-compose up -d`

### 7. Integration Issues

#### Problem: Directus/Supabase Not Connected
```bash
# Test Directus
curl -s http://localhost:8055/server/health

# Test Integration
python3 -c "
from src.integrations.directus_client import DirectusClient
from src.integrations.supabase_client import SupabaseClient
d = DirectusClient()
s = SupabaseClient()
print('Directus:', d.base_url)
print('Supabase:', s.client is not None)
"
```

**Fix Protocol:**
1. Start Directus: `docker run -p 8055:8055 directus/directus`
2. Configure Supabase credentials in `.env`
3. Use graceful fallbacks (already implemented)
4. Test with mock data when services unavailable

## 🔍 Comprehensive System Health Check

```bash
# Run Full Health Check
python3 test_comprehensive_system.py

# Individual Component Tests
python3 -c "
import requests
import psycopg2
import redis
import os

# Flask
try:
    r = requests.get('http://localhost:5003/api/status', timeout=5)
    print('Flask:', 'OK' if r.status_code == 200 else 'FAIL')
except: print('Flask: FAIL')

# PostgreSQL
try:
    conn = psycopg2.connect(host='localhost', port=5432, database='auriel_ai_db', user='${MINIO_ROOT_USER}', password='AurielAI_SecureDB_2025!')
    print('PostgreSQL: OK')
    conn.close()
except: print('PostgreSQL: FAIL')

# Redis
try:
    r = redis.Redis()
    r.ping()
    print('Redis: OK')
except: print('Redis: FAIL')

# AI System
try:
    from src.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
    ai = ProductionAIProcessor()
    report = ai.get_performance_report()
    print(f'AI Systems: OK ({report[\"model_status\"][\"total_models\"]} systems)')
except Exception as e: print(f'AI Systems: FAIL - {e}')
"
```

## 📊 Performance Monitoring

### Real-time System Monitoring
```bash
# Monitor Resources
htop  # or top
iostat 1  # I/O monitoring
netstat -tlnp | grep :5003  # Network monitoring

# Application Logs
tail -f logs/auriel-ai.log
tail -f /usr/local/var/log/postgresql@15/server.log
```

### Performance Metrics
```bash
# AI Processing Performance
python3 -c "
from src.agents.ai_ml.production_ai_pipeline import ProductionAIProcessor
ai = ProductionAIProcessor()
report = ai.get_performance_report()
print('Performance Metrics:', report['ai_processor_performance'])
"

# Database Performance
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -c "
SELECT schemaname, tablename, n_tup_ins, n_tup_upd, n_tup_del 
FROM pg_stat_user_tables 
ORDER BY n_tup_ins DESC;
"
```

## 🚀 Emergency Recovery Procedures

### Complete System Reset
```bash
# Stop all services
pkill -f "python3 src/gui/app.py"
docker-compose down -v

# Reset database
dropdb -U ${MINIO_ROOT_USER} auriel_ai_db
createdb -U ${MINIO_ROOT_USER} auriel_ai_db
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db -f sql/init.sql

# Clear cache
redis-cli flushall

# Restart system
python3 src/gui/app.py --port 5003
```

### Backup and Restore
```bash
# Backup Database
pg_dump -U ${MINIO_ROOT_USER} auriel_ai_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore Database
psql -U ${MINIO_ROOT_USER} -d auriel_ai_db < backup_file.sql

# Backup Processed Files
tar -czf processed_backup_$(date +%Y%m%d_%H%M%S).tar.gz data/processed/
```

## 📞 Support Contacts

For additional support:
1. Check logs: `logs/auriel-ai.log`
2. Run diagnostics: `python3 test_comprehensive_system.py`
3. Review this debugging guide
4. Contact system administrator with diagnostic output

---
*Generated by Auriel AI Comprehensive Debugging System*