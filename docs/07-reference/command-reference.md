# ⌨️ Command Reference

Complete reference of all commands used in the Auriel AI system.

## 🚀 System Management

### Starting & Stopping

```bash
# Start all services
./start_auriel_ai.sh

# Stop all services
./stop_auriel_ai.sh

# Restart all services
./restart_auriel_ai.sh

# View service status
docker-compose ps
```

### Docker Commands

```bash
# View all containers
docker ps -a

# View logs (all services)
docker-compose logs -f

# View logs (specific service)
docker-compose logs -f [service-name]
# Example: docker-compose logs -f directus

# Restart specific service
docker-compose restart [service-name]

# Rebuild containers
docker-compose up -d --build

# Clean up Docker resources
docker system prune -a --volumes
```

## 📹 Video Processing

### Basic Processing

```bash
# Process video with default settings
python generate_clips_consistent.py

# Upload and process single video
python upload_video.py /path/to/video.mp4

# Upload training video (viral content)
python upload_training_video.py /path/to/viral_video.mp4

# Batch upload videos from folder
python batch_upload_videos.py /path/to/video/folder/
```

### Advanced Processing

```bash
# Process with custom parameters
python process_video.py --quality 90 --crf 20 --preset slow

# Generate clips for specific platforms
python generate_clips.py --platforms tiktok,youtube,instagram

# Process with AI analysis only
python analyze_video.py --video-id [uuid] --no-clips
```

## 🗄️ Database Operations

### PostgreSQL Access

```bash
# Connect to database
psql postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# Backup database
docker exec auriel-postgres pg_dump -U postgres auriel_ai_db > backup_$(date +%Y%m%d).sql

# Restore database
docker exec -i auriel-postgres psql -U postgres auriel_ai_db < backup.sql

# Run SQL file
docker exec -i auriel-postgres psql -U postgres -d auriel_ai_db -f /path/to/file.sql
```

### Redis Operations

```bash
# Connect to Redis
redis-cli -h localhost -p 6379 -a AurielRedis2024

# Clear all cache
redis-cli -h localhost -p 6379 -a AurielRedis2024 FLUSHALL

# Monitor Redis activity
redis-cli -h localhost -p 6379 -a AurielRedis2024 MONITOR

# Check memory usage
redis-cli -h localhost -p 6379 -a AurielRedis2024 INFO memory
```

## 🧪 Testing

### Connection Tests

```bash
# Test database connection
python test_simple_connection.py

# Test MCP server
curl http://localhost:3001/health

# Test Directus API
curl http://localhost:8055/server/health

# Test Supabase connection
python test_supabase_connection.py
```

### AI System Tests

```bash
# Test all AI systems
python test_ai_systems.py

# Test specific AI category
python test_ai_systems.py --category video_analysis

# Test with sample video
python test_ai_windows.py

# Run full integration test
python tests/test_full_pipeline.py
```

## 🛠️ Development

### Environment Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install AI dependencies
pip install -r requirements_ai_complete.txt

# Install Node dependencies
cd mcp-server && npm install

# Set up pre-commit hooks
pre-commit install
```

### Code Quality

```bash
# Run linting
flake8 src/
black src/ --check

# Run type checking
mypy src/

# Run tests
pytest tests/

# Run test coverage
pytest --cov=src tests/
```

## 🔧 Maintenance

### System Cleanup

```bash
# Remove old clips (older than 7 days)
find ./uploads -name "*.mp4" -mtime +7 -delete

# Clean Docker logs
truncate -s 0 $(docker inspect --format='{{.LogPath}}' $(docker ps -qa))

# Vacuum PostgreSQL
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "VACUUM ANALYZE;"

# Optimize database
docker exec auriel-postgres psql -U postgres -d auriel_ai_db -c "REINDEX DATABASE auriel_ai_db;"
```

### Backup Operations

```bash
# Full system backup
./backup_auriel_ai.sh

# Backup uploads only
tar -czf uploads_backup_$(date +%Y%m%d).tar.gz uploads/

# Backup configuration
cp .env .env.backup_$(date +%Y%m%d)
cp docker-compose.yml docker-compose.yml.backup_$(date +%Y%m%d)
```

## 📊 Monitoring

### Service Health

```bash
# Check all services health
./check_health.sh

# Monitor resource usage
docker stats

# View Directus metrics
curl http://localhost:8055/server/info

# Check disk usage
df -h
du -sh uploads/
```

### Logs and Debugging

```bash
# Follow all logs
docker-compose logs -f

# Export logs to file
docker-compose logs > logs_$(date +%Y%m%d).txt

# Search logs for errors
docker-compose logs | grep -i error

# View Python application logs
tail -f logs/auriel_ai.log
```

## 🚨 Emergency Commands

### Service Recovery

```bash
# Force stop all containers
docker-compose down -v

# Remove all containers and volumes (CAUTION: Data loss!)
docker-compose down -v --remove-orphans

# Reset specific service
docker-compose rm -f -s -v [service-name]
docker-compose up -d [service-name]
```

### Database Recovery

```bash
# Emergency database backup
docker exec auriel-postgres pg_dump -U postgres auriel_ai_db > emergency_backup.sql

# Reset database (CAUTION: Data loss!)
./reset_database.sh

# Restore from backup
docker exec -i auriel-postgres psql -U postgres -c "DROP DATABASE IF EXISTS auriel_ai_db;"
docker exec -i auriel-postgres psql -U postgres -c "CREATE DATABASE auriel_ai_db;"
docker exec -i auriel-postgres psql -U postgres auriel_ai_db < backup.sql
```

## 🔐 Security Commands

### Access Management

```bash
# Change Directus admin password
docker exec -it auriel-directus npx directus users passwd --email admin@example.com

# Generate new API key
python generate_api_key.py

# Revoke API access
python revoke_api_key.py --key [api-key]
```

### SSL/TLS Setup

```bash
# Generate self-signed certificate (development)
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/private.key \
  -out nginx/ssl/certificate.crt

# Test SSL configuration
openssl s_client -connect localhost:443
```

## 📦 Deployment Commands

### Production Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy to production
docker-compose -f docker-compose.prod.yml up -d

# Scale services
docker-compose -f docker-compose.prod.yml up -d --scale worker=3

# Rolling update
docker-compose -f docker-compose.prod.yml up -d --no-deps [service-name]
```

### Environment Management

```bash
# Switch to production environment
export AURIEL_ENV=production
source .env.production

# Switch to development environment
export AURIEL_ENV=development
source .env.development
```

## 📝 Utility Scripts

### Data Management

```bash
# Export clips metadata to CSV
python export_clips_data.py --format csv --output clips_export.csv

# Import videos from CSV
python import_videos_batch.py --file video_list.csv

# Generate performance report
python generate_performance_report.py --days 30
```

### Migration Scripts

```bash
# Run database migrations
python manage.py migrate

# Create new migration
python manage.py makemigrations

# Rollback migration
python manage.py migrate [app_name] [migration_name]
```

---

**Pro Tip**: Create aliases for frequently used commands in your shell configuration:
```bash
alias auriel-start='./start_auriel_ai.sh'
alias auriel-logs='docker-compose logs -f'
alias auriel-process='python generate_clips_consistent.py'
```