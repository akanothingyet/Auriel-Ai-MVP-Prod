# Complete Docker Services Documentation

This document lists all services in the Auriel AI Docker infrastructure.

## Core Services

### Application Layer
- **frontend**: Next.js UI (Port 3000)
- **auriel-ai**: Main Flask application (Port 5003)
- **ai-orchestration**: AI coordination service (Port 8001)
- **mcp-server**: Claude integration (Port 8080)

### Database Layer
- **postgres**: PostgreSQL 15 (Port 5432)
- **pgbouncer**: Connection pooling (Port 6432)
- **redis-master**: Primary cache (Port 6379)
- **redis-replica1**: Cache replica (Port 6380)
- **redis-sentinel**: High availability (Port 26379)

### Supabase Stack
- **kong**: API Gateway (Port 54321)
- **auth**: GoTrue authentication
- **realtime**: WebSocket subscriptions
- **storage**: File storage API
- **rest**: PostgREST API
- **meta**: Database introspection
- **studio**: Admin UI (Port 54323)

### Control Plane
- **directus**: CMS and admin (Port 8055)

### Storage
- **minio**: S3-compatible storage (Ports 9000-9001)

### Video Processing
- **ai-video-processor**: Video analysis
- **video-queue-manager**: Job management
- **websocket-server**: Real-time updates (Port 8090)

### AI/ML Infrastructure
- **model-manager**: Model serving (Port 8002)

### Monitoring
- **prometheus**: Metrics (Port 9090)
- **grafana**: Dashboards (Port 3001)
- **loki**: Log aggregation (Port 3100)
- **nginx**: Reverse proxy (Ports 80, 443)

## Service Dependencies

Each service has specific dependencies that must be healthy before starting.
See docker-compose.yml for detailed dependency chains.

## Resource Requirements

Minimum recommended resources:
- CPU: 8 cores
- RAM: 16GB
- Storage: 50GB

For production:
- CPU: 16+ cores
- RAM: 32GB+
- Storage: 500GB+ SSD