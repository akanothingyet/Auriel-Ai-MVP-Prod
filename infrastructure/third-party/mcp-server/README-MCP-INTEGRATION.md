# Auriel AI MCP Server - Complete Integration Guide

## Overview
This guide covers the complete setup of the Auriel AI MCP Server with Docker Desktop, Claude Desktop, Claude Code, and Cursor on macOS.

## Architecture
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ Claude Desktop  │     │  Claude Code    │     │     Cursor      │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                         │
         │                       │                         │
         ▼                       ▼                         ▼
┌────────────────────────────────────────────────────────────────┐
│                    MCP Server (Unified)                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐    │
│  │ Local Mode   │  │ Docker Mode  │  │ HTTP Bridge Mode │    │
│  └──────────────┘  └──────────────┘  └──────────────────┘    │
└────────────────────────────────────────────────────────────────┘
         │                       │                         │
         ▼                       ▼                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   PostgreSQL    │     │    Supabase     │     │   AI Services   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Quick Start

### 1. Run the Setup Script
```bash
cd mcp-server
./setup-all-integrations.sh
```

### 2. Start Docker Services
```bash
docker compose up -d
```

### 3. Verify Services
```bash
# Check Docker containers
docker ps

# Check MCP HTTP Bridge
curl http://localhost:8765/health

# View logs
docker compose logs -f
```

## Docker Desktop Integration

### Container Services
1. **auriel-postgres** - PostgreSQL database (port 5432)
2. **auriel-mcp-server** - MCP server container
3. **auriel-mcp-bridge** - HTTP bridge for IDE integration (port 8765)

### Docker Desktop Dashboard
- Open Docker Desktop
- Navigate to Containers
- You should see the "auriel-mcp-network" with all three containers running
- Click on any container to view logs, stats, or exec into it

### Docker Commands
```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f [service-name]

# Execute commands in MCP container
docker exec -it auriel-mcp-server sh

# Test MCP server in Docker
docker exec -i auriel-mcp-server node /app/server-unified.js
```

## Claude Desktop Configuration

The MCP server is automatically configured for Claude Desktop. After setup:
1. Restart Claude Desktop
2. The MCP server will be available as "auriel-ai-unified"
3. Test with: "Use MCP to get system status"

## Claude Code Configuration

Claude Code uses the same configuration as Claude Desktop:
1. Run `claude mcp` in terminal
2. The server should appear in the list
3. Use MCP tools directly in your Claude Code sessions

## Cursor Configuration

### Method 1: HTTP Bridge (Recommended)
1. The HTTP bridge runs on port 8765
2. Install MCP extension in Cursor
3. Use Command Palette: "MCP: Connect to Server"
4. Enter URL: `http://localhost:8765`

### Method 2: Direct Configuration
1. Copy cursor-mcp-config.json to Cursor settings
2. Restart Cursor
3. MCP tools will be available in the assistant

## Available Tools

### System Tools
- `get_system_status` - Check all connections and services

### Database Tools
- `execute_sql` - Run SELECT queries on PostgreSQL
- `list_tables` - List all database tables

### Supabase Tools
- `upload_video_record` - Create video records
- `get_training_videos` - Retrieve training videos
- `save_analysis_results` - Save AI analysis
- `update_video_status` - Update video status

### AI Integration Tools
- `process_video_with_ai` - Trigger AI processing

## Testing Integration

### Test Local MCP Server
```bash
node test-final-server.js
```

### Test Docker MCP Server
```bash
docker exec -i auriel-mcp-server node test-final-server.js
```

### Test HTTP Bridge
```bash
# Start a session
curl -X POST http://localhost:8765/session/start

# List tools (replace SESSION_ID)
curl http://localhost:8765/session/SESSION_ID/tools

# Call a tool
curl -X POST http://localhost:8765/session/SESSION_ID/tools/call \
  -H "Content-Type: application/json" \
  -d '{"name": "get_system_status", "arguments": {}}'
```

## Troubleshooting

### Docker Issues
- **Containers not starting**: Check `docker compose logs`
- **Port conflicts**: Ensure ports 5432 and 8765 are free
- **Permission issues**: Run Docker Desktop with proper permissions

### MCP Connection Issues
- **Claude Desktop**: Check ~/Library/Application Support/Claude/claude_desktop_config.json
- **Server not found**: Ensure Docker containers are running
- **Authentication errors**: Verify .env file has correct credentials

### Database Issues
- **Connection refused**: Check PostgreSQL container is healthy
- **Authentication failed**: Verify POSTGRES_PASSWORD in .env matches docker-compose.yml

## Environment Variables

Create a `.env` file with:
```env
# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=hudsonmolthan
POSTGRES_PASSWORD=${DB_PASSWORD}

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# AI Configuration
AI_SYSTEM_VERSION=1.0
PROCESSING_TIMEOUT=300
MAX_CONCURRENT_JOBS=5
```

## Security Notes
- Never commit .env files to version control
- Use Docker secrets for production
- Rotate service keys regularly
- Enable SSL for production HTTP bridge

## Support
- Check logs: `docker compose logs -f`
- Test connections: `./test-all-connections.sh`
- Restart services: `docker compose restart`