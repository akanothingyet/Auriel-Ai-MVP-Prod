# 🎯 Auriel AI Docker - Mac Quick Reference Card

## 🚀 Quick Deploy (After First Setup)
```bash
cd ~/Projects/auriel-ai
./quick-start.sh
```

## 📍 Essential URLs
- **Directus CMS**: http://localhost:8055
- **Grafana**: http://localhost:3001
- **Prometheus**: http://localhost:9090
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:7001-7003

## 🔧 Common Commands

### Service Management
```bash
# Start all services
docker-compose -f docker-compose.production.yml up -d

# Stop all services
./stop-all.sh

# Restart a service
docker-compose -f docker-compose.production.yml restart [service-name]

# View service status
docker ps
```

### Logs & Debugging
```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f postgres

# Run diagnostics
./troubleshoot.sh

# Check resource usage
docker stats
```

### Database Operations
```bash
# Connect to PostgreSQL
docker exec -it auriel-ai-mvp-postgres-1 psql -U postgres -d auriel_ai_db

# Backup database
docker exec auriel-ai-mvp-postgres-1 pg_dump -U postgres auriel_ai_db > backup.sql

# Restore database
docker exec -i auriel-ai-mvp-postgres-1 psql -U postgres -d auriel_ai_db < backup.sql
```

### Fix Common Issues
```bash
# Port conflict (e.g., 5432)
sudo lsof -i :5432
kill -9 [PID]

# Service won't start
docker-compose -f docker-compose.production.yml logs [service-name]
docker-compose -f docker-compose.production.yml restart [service-name]

# Clean restart
docker-compose -f docker-compose.production.yml down
docker-compose -f docker-compose.production.yml up -d
```

## 🔑 Default Ports
- 80: NGINX
- 3001: Grafana
- 3002: Upload Handler
- 5432: PostgreSQL
- 6432: PgBouncer
- 7001-7003: Redis Cluster
- 8055: Directus
- 9090: Prometheus
- 9100: Node Exporter
- 54321: Kong API

## 🆘 Emergency Commands
```bash
# Stop everything immediately
docker stop $(docker ps -q)

# Remove all containers (keeps data)
docker-compose -f docker-compose.production.yml down

# Remove everything including data
docker-compose -f docker-compose.production.yml down -v

# Free up disk space
docker system prune -a
```

## 📱 Quick Health Check
```bash
# Are services running?
docker ps | grep -E "(postgres|redis|directus|nginx)" | wc -l
# Should show: 6+ services

# Is database accessible?
docker exec auriel-ai-mvp-postgres-1 pg_isready
# Should show: accepting connections

# Are there any restarts?
docker ps -a | grep "Restarting"
# Should show: nothing
```

---
Keep this handy during deployment! 🎯