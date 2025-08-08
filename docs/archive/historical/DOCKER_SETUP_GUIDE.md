# Auriel AI Docker Setup Guide

This guide helps you fix Docker container setup and environment issues, including zsh environment errors, missing commands, and MCP server connectivity.

## 🚀 Quick Start

1. **Navigate to the platform directory:**
   ```bash
   cd auriel-ai-platform
   ```

2. **Make scripts executable:**
   ```bash
   # On macOS/Linux
   chmod +x docker-environment-setup.sh
   chmod +x verify-docker-health.sh
   chmod +x docker-shell-fix.sh
   
   # For MCP server
   chmod +x ../mcp-server/connect-mcp-docker.sh
   ```

3. **Run the environment setup:**
   ```bash
   ./docker-environment-setup.sh
   ```

4. **Apply shell fixes:**
   ```bash
   ./docker-shell-fix.sh
   ```

5. **Verify health:**
   ```bash
   ./verify-docker-health.sh
   ```

## 🔧 Fixing Common Issues

### Zsh Environment Errors

If you see errors like:
- `bash: command not found`
- `tr: command not found`
- Locale warnings

**Solution:**
1. Run the shell fix script:
   ```bash
   ./docker-shell-fix.sh
   ```

2. Restart Docker services:
   ```bash
   docker compose down
   docker compose up -d
   ```

### MCP Server Connection

To connect to the MCP server:

1. **Navigate to MCP directory:**
   ```bash
   cd ../mcp-server
   ```

2. **Make script executable:**
   ```bash
   chmod +x connect-mcp-docker.sh
   ```

3. **Connect to MCP:**
   ```bash
   # Interactive mode
   ./connect-mcp-docker.sh
   
   # Stdio mode (for piped input)
   ./connect-mcp-docker.sh stdio
   
   # Run tests
   ./connect-mcp-docker.sh test
   ```

### Container Communication Issues

If containers can't communicate:

1. **Check network:**
   ```bash
   docker network ls | grep auriel
   ```

2. **Verify services are on the same network:**
   ```bash
   docker compose ps
   ```

3. **Test connectivity:**
   ```bash
   # From host to services
   curl http://localhost:8055/server/health  # Directus
   curl http://localhost:54321              # Supabase
   ```

## 📁 File Structure

After setup, you'll have these helper scripts:

```
auriel-ai-platform/
├── docker-environment-setup.sh    # Main setup script
├── docker-shell-fix.sh           # Fixes shell issues
├── verify-docker-health.sh       # Health check script
├── docker-exec.sh               # Container access helper
├── psql.sh                      # Quick PostgreSQL access
├── directus-shell.sh            # Directus shell access
├── node-repl.sh                 # Node REPL access
└── docker-compose.override.yml  # Environment fixes

mcp-server/
└── connect-mcp-docker.sh        # MCP connection script
```

## 🌐 Service URLs

After successful setup:

- **Directus Admin**: http://localhost:8055
  - Email: admin@aurielai.com
  - Password: AurielAdmin2024!

- **Supabase API**: http://localhost:54321
- **Supabase Studio**: http://localhost:54323
- **PostgreSQL**: localhost:5432
  - User: postgres
  - Password: auriel_secure_password_2024

## Additional Services

### Frontend Services
- **Next.js Frontend**: http://localhost:3000
  - Main UI application built from ui-dashboard
  - Health check endpoint: http://localhost:3000/api/health
  - Connected to Supabase and Directus APIs
  - Production-ready with environment variables

### Video Processing
- **Video Processor**: Internal service
  - Handles video upload and AI-powered clip generation
  - Connected to AI Orchestration for processing
  - Shared volumes: /app/uploads and /app/processed
- **Queue Manager**: Internal service
  - Redis-based job queue for video processing
  - Manages workload prioritization and scheduling
- **WebSocket**: ws://localhost:8090
  - Real-time progress updates for video processing
  - Live notifications for clip generation status

### AI/ML Services
- **Model Manager**: http://localhost:8002
  - MLflow integration for model management
  - Connected to MinIO for model artifacts storage
  - GPU support available with ai-services profile
- **MinIO Console**: http://localhost:9001
  - User: Check MINIO_ROOT_USER in .env
  - Password: Check MINIO_ROOT_PASSWORD in .env
  - S3-compatible storage for models, datasets, and artifacts
  - Pre-configured buckets: directus, supabase, models, artifacts, datasets

### Monitoring
- **Loki**: http://localhost:3100
  - Centralized log aggregation service
  - Integrated with Grafana for log visualization
- **Prometheus**: http://localhost:9090
  - Metrics collection with alert rules
  - Monitors all services with health checks
- **Grafana**: http://localhost:3001 (when using monitoring profile)
  - Visual dashboards and alerting
  - Pre-configured dashboards for system monitoring

## 🔍 Troubleshooting

### Check Service Status
```bash
docker compose ps
```

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f directus
docker compose logs -f postgres
```

### Access Container Shell
```bash
# Using the helper script (recommended)
./docker-exec.sh directus

# Direct Docker command
docker compose exec directus sh
```

### Reset Everything
```bash
# Stop and remove all containers
docker compose down -v

# Remove all data (careful!)
rm -rf volumes/

# Start fresh
./docker-environment-setup.sh
```

## 🔐 Environment Variables

The setup creates a `.env` file with default values. To customize:

1. Edit `.env` file
2. Update passwords and keys
3. Restart services:
   ```bash
   docker compose down
   docker compose up -d
   ```

## 🎯 Next Steps

1. **Verify all services are healthy:**
   ```bash
   ./verify-docker-health.sh
   ```

2. **Test database connection:**
   ```bash
   ./psql.sh -c "SELECT version();"
   ```

3. **Access Directus admin:**
   - Open http://localhost:8055
   - Login with credentials above

4. **Connect MCP server:**
   ```bash
   cd ../mcp-server
   ./connect-mcp-docker.sh test
   ```

## 💡 Tips

- Always use the helper scripts to avoid shell issues
- The `docker-compose.override.yml` fixes locale issues automatically
- If a service fails, check its logs first
- For production, update all passwords in `.env`

## 📞 Getting Help

If you encounter issues:

1. Check service logs: `docker compose logs [service-name]`
2. Verify environment: `./verify-docker-health.sh`
3. Check disk space: `df -h`
4. Ensure Docker Desktop is running
5. Try restarting Docker Desktop

Remember to always run scripts from the correct directory!