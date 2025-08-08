# 🔧 Troubleshooting Guide

This guide covers common issues and their solutions when working with Auriel AI.

## 🐳 Docker Issues

### Docker Desktop Not Starting

#### macOS
```bash
# Check if Docker is installed
which docker

# Start Docker Desktop manually
open -a Docker

# Wait for Docker to fully start (30-60 seconds)
docker info
```

#### Windows
```powershell
# Start Docker Desktop
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"

# Verify Docker is running
docker version
```

### Container Issues

#### All Containers Down
```bash
# Stop all containers
docker-compose down

# Remove orphaned containers
docker container prune -f

# Restart with fresh build
docker-compose up -d --build
```

#### Specific Container Unhealthy
```bash
# Check container status
docker ps -a

# View logs for specific container
docker-compose logs [container-name]

# Restart specific container
docker-compose restart [container-name]
```

## 🗄️ Database Issues

### Cannot Connect to PostgreSQL
```bash
# Test connection
psql postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# If connection fails, check if PostgreSQL is running
docker ps | grep postgres

# Restart PostgreSQL
docker-compose restart auriel-postgres
```

### Database Migration Errors
```bash
# Reset database (WARNING: Deletes all data)
./reset_database.sh

# Run migrations manually
docker exec -it auriel-postgres psql -U postgres -d auriel_ai_db -f /migrations/init.sql
```

### Redis Connection Issues
```bash
# Test Redis connection
redis-cli -h localhost -p 6379 -a AurielRedis2024 ping

# Clear Redis cache
redis-cli -h localhost -p 6379 -a AurielRedis2024 FLUSHALL
```

## 🎨 Directus Issues

### Cannot Access Admin Panel

1. **Check if Directus is running:**
```bash
docker ps | grep directus
docker-compose logs directus
```

2. **Verify port availability:**
```bash
# macOS/Linux
lsof -i :8055

# Windows
netstat -an | findstr :8055
```

3. **Reset Directus:**
```bash
docker-compose restart directus
```

### Authentication Errors
```bash
# Reset admin password
docker exec -it auriel-directus npx directus users passwd --email ${LEGACY_ADMIN_EMAIL} --password ${LEGACY_ADMIN_PASSWORD}
```

### Missing Collections or Fields
```bash
# Re-run Directus setup
node setup-directus-visual-editor.js
```

## 🎥 Video Processing Issues

### FFmpeg Not Found
```bash
# Install FFmpeg
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# Windows (using Chocolatey)
choco install ffmpeg
```

### Video Processing Fails

1. **Check Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Verify file permissions:**
```bash
# Make uploads directory writable
chmod -R 755 uploads/
```

3. **Check disk space:**
```bash
df -h
```

### Slow Processing
- Ensure you have adequate RAM (16GB+)
- Close other resource-intensive applications
- Check CPU usage: `top` or `htop`

## 🤖 AI System Issues

### Missing AI Dependencies
```bash
# Install all AI requirements
pip install -r requirements_ai_complete.txt

# For specific issues
pip install --upgrade tensorflow torch transformers
```

### GPU Not Detected
```bash
# Check CUDA installation (NVIDIA only)
nvidia-smi

# For Apple Silicon
python -c "import torch; print(torch.backends.mps.is_available())"
```

### Model Download Failures
```bash
# Clear cache and retry
rm -rf ~/.cache/huggingface/
python -c "from transformers import pipeline; pipeline('sentiment-analysis')"
```

## 🔌 MCP Server Issues

### MCP Server Not Responding
```bash
# Check if running
curl http://localhost:3001/health

# View logs
docker-compose logs mcp-server

# Restart
docker-compose restart mcp-server
```

### MCP Tool Errors
```bash
# Test MCP connection
cd mcp-server
npm test

# Rebuild MCP server
npm install
npm run build
```

## 🌐 Network Issues

### Port Conflicts
```bash
# Find what's using a port (e.g., 8055)
# macOS/Linux
lsof -i :8055

# Windows
netstat -an | findstr :8055

# Change port in docker-compose.yml if needed
```

### CORS Errors
Add to `.env`:
```env
DIRECTUS_CORS_ENABLED=true
DIRECTUS_CORS_ORIGIN=http://localhost:3000,http://localhost:8055
```

## 💾 Storage Issues

### Disk Space
```bash
# Check available space
df -h

# Clean Docker resources
docker system prune -a --volumes

# Remove old clips
find ./uploads -name "*.mp4" -mtime +7 -delete
```

### File Upload Failures
```bash
# Check upload directory permissions
ls -la uploads/

# Create if missing
mkdir -p uploads/
chmod 755 uploads/
```

## 🔐 Permission Issues

### macOS Specific
```bash
# Fix permissions for setup script
chmod +x setup_auriel_ai_macos.sh
chmod +x start_auriel_ai.sh
chmod +x stop_auriel_ai.sh
```

### Linux Specific
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Logout and login again, then verify
groups
```

## 📊 Performance Issues

### Slow Dashboard
1. Clear browser cache
2. Check Redis is running
3. Optimize PostgreSQL:
```sql
VACUUM ANALYZE;
REINDEX DATABASE auriel_ai_db;
```

### Memory Issues
```bash
# Check memory usage
docker stats

# Increase Docker memory (Docker Desktop settings)
# Recommended: 8GB minimum
```

## 🆘 Emergency Recovery

### Complete System Reset
```bash
# WARNING: This deletes all data!
docker-compose down -v
rm -rf uploads/*
docker-compose up -d --build
./setup_auriel_ai_macos.sh
```

### Backup Before Reset
```bash
# Backup database
docker exec auriel-postgres pg_dump -U postgres auriel_ai_db > backup.sql

# Backup uploads
tar -czf uploads_backup.tar.gz uploads/
```

### Restore from Backup
```bash
# Restore database
docker exec -i auriel-postgres psql -U postgres auriel_ai_db < backup.sql

# Restore uploads
tar -xzf uploads_backup.tar.gz
```

## 📝 Getting More Help

### Diagnostic Information
When reporting issues, include:
```bash
# System info
uname -a

# Docker version
docker version

# Container status
docker ps -a

# Recent logs
docker-compose logs --tail=50
```

### Log Locations
- Docker logs: `docker-compose logs [service]`
- Application logs: `./logs/`
- Python errors: Check terminal output
- Browser console: F12 → Console tab

---

**Still having issues?** Create a detailed issue on GitHub with:
1. Error messages
2. Steps to reproduce
3. System information
4. Relevant logs