# Kong Gateway Routes Configuration

## Overview
Kong Gateway is configured and running on port 8000 with routes to all major services.

## Configured Routes

### Supabase Services
- **Auth Service**: `/auth/v1/*` → `http://auth:9999`
- **PostgREST API**: `/rest/v1/*` → `http://rest:3000`
- **Realtime**: `/realtime/v1/*` → `http://realtime:4000`
- **Storage**: `/storage/v1/*` → `http://storage:5000`
- **Edge Functions**: `/functions/v1/*` → `http://edge-runtime:9998`
- **Postgres Meta**: `/pg/*` → `http://meta:8080`

### Auriel AI Services
- **Main API**: `/api/*` → `http://directus:8055` (temporary, until main app is running)
  - `/api/status` - Status endpoint
  - `/api/videos` - Video management
  - `/api/clips` - Clip management
  - `/api/export` - Export functionality

### Control Plane
- **Directus Admin**: `/directus/*` → `http://directus:8055`
- **Admin Panel**: `/admin` → `http://directus:8055`
- **Server Health**: `/server/health` → `http://directus:8055`
- **Directus API**: `/items`, `/files`, `/assets`, `/graphql` → `http://directus:8055`

### AI Services
- **AI Orchestration**: `/ai/*` → `http://ai-orchestrator:8000`
- **AI Health**: `/ai/health` → `http://ai-orchestrator:8000`
- **General Health**: `/health` → `http://ai-orchestrator:8000` (shows AI systems status)

### Real-time Services
- **WebSocket Server**: `/ws/*` → `http://websocket-server:3000`
- **Upload Handler**: `/api/upload/*` → `http://upload-handler:3000`
- **Queue Manager**: `/api/queue/*` → `http://video-queue-manager:3000`

### Integration Services
- **MCP Bridge**: `/mcp/*` → `http://auriel-mcp-bridge:8765`

## Testing Routes

You can test any route using curl:
```bash
# Test API status
curl http://localhost:8000/api/status

# Test Directus health
curl http://localhost:8000/server/health

# Test AI orchestrator health
curl http://localhost:8000/health

# Test Supabase auth
curl http://localhost:8000/auth/v1/health
```

## CORS Configuration
All routes have CORS enabled with:
- Origins: `*` (all origins allowed)
- Methods: GET, HEAD, PUT, PATCH, POST, DELETE
- Credentials: true

## Authentication
- Supabase services use key authentication with anon and service_role keys
- Other services currently have open access (configure authentication as needed)

## Network Configuration
- Kong is on the `auriel-ai-platform_auriel-network` network
- MCP Bridge has been connected to the same network for communication

## Next Steps
1. Deploy the main Auriel AI application and update the `/api/*` routes to point to it
2. Configure authentication for AI services and admin endpoints
3. Set up rate limiting and request size limits as needed
4. Configure SSL/TLS for production use