# Legacy Docker Setup - Moved

This file has been consolidated into the unified setup guide.

## New Location
Please use: `/docs/01-getting-started/unified-setup-guide.md`

## Archive Location
Original content moved to: `/docs/archive/legacy/docker-setup.md`

---

# Original Content (DEPRECATED)

# Auriel AI Docker Infrastructure Setup Guide

## Overview

This guide documents the complete Docker infrastructure for Auriel AI's video processing platform, including all services, integrations, and the MCP server.

## Architecture

The infrastructure consists of the following services:

### Core Services
- **PostgreSQL** (postgres:15-alpine) - Primary database
- **Redis** (redis:7-alpine) - Caching and job queues
- **Directus** (directus:10.13.1) - Headless CMS

### Supabase Stack
- **Auth** (supabase/gotrue) - Authentication service
- **Realtime** (supabase/realtime) - WebSocket connections
- **Storage** (supabase/storage-api) - File storage for videos
- **REST** (postgrest/postgrest) - RESTful API
- **Meta** (supabase/postgres-meta) - Database introspection
- **Kong** (kong:2.8.1) - API Gateway
- **Studio** (supabase/studio) - Database UI

### Custom Services
- **MCP Server** - Model Context Protocol server for AI integrations

## Quick Start

### Prerequisites
- Docker Desktop installed and running
- At least 8GB RAM allocated to Docker
- 20GB free disk space

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd auriel-ai-mvp
   ```

2. **Configure environment**
   ```bash
   cp .env.auriel-ai .env
   ```

3. **Start all services**
   ```bash
   ./start-auriel-ai.sh
   ```

4. **Stop all services**
   ```bash
   ./stop-auriel-ai.sh
   ```

## Service URLs

- **Directus CMS**: http://localhost:8055
  - Login: `hudsonmolthan@gmail.com` / `${LEGACY_ADMIN_PASSWORD}`
  - Admin: `${ADMIN_EMAIL}` / `${APP_SECRET}Admin!`
  
- **Supabase Studio**: http://localhost:54323
  - Database management UI
  
- **Kong API Gateway**: http://localhost:54321
  - Main API endpoint
  
- **MCP HTTP Bridge**: http://localhost:8765
  - AI model integration endpoint

- **PostgreSQL**: localhost:5432
  - Database: `auriel_ai_db`
  - Users: `postgres`, `hudsonmolthan`

- **Redis**: localhost:6379
  - Password: `AurielRedis2024`

## Database Access

### PostgreSQL Credentials
```
Host: localhost
Port: 5432
Database: auriel_ai_db

Admin User:
Username: postgres
Password: ${APP_SECRET}

MCP User:
Username: hudsonmolthan
Password: ${DB_PASSWORD}
```

### Directus API Access
```
URL: http://localhost:8055
Token: qcNWlUFvMuOmF6EjoxiB6wSg1heQxgpA
```

## MCP Server Integration

The MCP (Model Context Protocol) server provides AI capabilities:

### Available Tools
1. **System Status** - Check all service connections
2. **Directus Operations** - CRUD operations on collections
3. **Supabase Operations** - Video management and analysis
4. **PostgreSQL Operations** - Direct database queries
5. **Video Processing** - AI-powered video analysis

### Testing MCP Connection
```bash
# Check health
curl http://localhost:8765/health

# Create session
curl -X POST http://localhost:8765/session/start

# List tools
curl http://localhost:8765/session/{sessionId}/tools
```

## Docker Commands

### View all containers
```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### View logs
```bash
docker logs auriel-postgres
docker logs auriel-directus
docker logs auriel-mcp-server
```

### Restart a service
```bash
docker restart auriel-directus
```

### Complete rebuild
```bash
docker-compose -f docker-compose.auriel-ai.yml down -v
docker-compose -f docker-compose.auriel-ai.yml up -d --build
```

## Troubleshooting

### Service Won't Start
1. Check logs: `docker logs <container-name>`
2. Verify port availability: `netstat -an | grep <port>`
3. Check Docker resources: Ensure enough RAM/disk space

### Database Connection Issues
1. Verify PostgreSQL is healthy: `docker ps | grep postgres`
2. Test connection: `docker exec auriel-postgres psql -U postgres -c "SELECT 1"`
3. Check network: `docker network inspect auriel-ai-mvp_auriel-network`

### MCP Server Issues
1. Check if running: `curl http://localhost:8765/health`
2. View logs: `tail -f mcp-server/http-bridge.log`
3. Restart: `pkill -f "node mcp-http-bridge.js" && cd mcp-server && node mcp-http-bridge.js`

## Testing

Run the comprehensive test suite:
```bash
npm install axios pg ioredis
node test-docker-integration.js
```

## Volume Management

### Backup volumes
```bash
docker run --rm -v auriel-ai-mvp_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres-backup.tar.gz -C /data .
```

### Restore volumes
```bash
docker run --rm -v auriel-ai-mvp_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres-backup.tar.gz -C /data
```

## Environment Variables

Key environment variables in `.env.auriel-ai`:
- `POSTGRES_PASSWORD` - PostgreSQL admin password
- `REDIS_PASSWORD` - Redis password
- `DIRECTUS_KEY` - Directus encryption key
- `JWT_SECRET` - JWT signing secret
- `SUPABASE_SERVICE_ROLE_KEY` - Supabase service key

## Security Notes

1. Change all default passwords before production use
2. Use environment-specific `.env` files
3. Never commit `.env` files to version control
4. Use Docker secrets for production deployments
5. Enable firewall rules for exposed ports

## Maintenance

### Daily Tasks
- Check service health: `docker ps`
- Monitor disk usage: `docker system df`
- Review logs for errors

### Weekly Tasks
- Backup databases
- Update Docker images: `docker-compose pull`
- Clean unused resources: `docker system prune`

### Monthly Tasks
- Review and rotate credentials
- Update documentation
- Performance analysis

## Support

For issues or questions:
1. Check service logs first
2. Verify all environment variables are set
3. Ensure Docker has sufficient resources
4. Check network connectivity between services

## Version History

- v1.0.0 - Initial setup with all core services
- Integrated MCP server for AI capabilities
- Added comprehensive health checks
- Configured persistent volumes