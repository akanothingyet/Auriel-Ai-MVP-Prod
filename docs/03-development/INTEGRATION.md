# Auriel AI Integration Documentation

**Last Updated**: January 27, 2025  
**Version**: 1.0  
**Type**: Development Integration Guide

## Table of Contents

1. [Integration Overview](#integration-overview)
2. [Service Architecture](#service-architecture)
3. [Configuration Guide](#configuration-guide)
4. [API Integration](#api-integration)
5. [Service Discovery](#service-discovery)
6. [Common Issues](#common-issues)
7. [Testing Guidelines](#testing-guidelines)
8. [Integration Patterns](#integration-patterns)

## Integration Overview

Auriel AI uses a microservices architecture with multiple integration points between services. This document provides comprehensive guidance for integrating with and between Auriel AI services.

### Key Integration Components

- **Core Services**: PostgreSQL, Redis, Directus CMS
- **AI Services**: 52 AI intelligence systems via orchestrator
- **Edge Functions**: Supabase edge functions for real-time features
- **API Gateway**: Kong for API management and routing
- **Message Queue**: Redis for async job processing
- **WebSocket**: Real-time updates and collaboration

## Service Architecture

### Service Communication Matrix

| Service | Internal URL | External URL | Port | Protocol |
|---------|-------------|--------------|------|----------|
| PostgreSQL | `postgres:5432` | N/A | 5432 | TCP |
| Redis | `redis:6379` | N/A | 6379 | TCP |
| Directus | `directus:8055` | `/admin` | 8055 | HTTP |
| AI Orchestrator | `ai-orchestration:8001` | `/api/ai` | 8001 | HTTP |
| MCP Server | `mcp-server:8080` | N/A | 8080 | HTTP |
| Kong Gateway | `kong:8000` | `/api` | 8000/8443 | HTTP/S |
| Frontend | `frontend:3000` | `/` | 3000 | HTTP |

### Docker Network Architecture

```yaml
networks:
  auriel-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.28.0.0/16
```

### Service Dependencies

```mermaid
graph TD
    A[Frontend] --> B[Kong Gateway]
    B --> C[Directus CMS]
    B --> D[AI Orchestrator]
    D --> E[52 AI Systems]
    D --> F[Redis Queue]
    C --> G[PostgreSQL]
    D --> G
    H[Edge Functions] --> D
    H --> G
```

## Configuration Guide

### Environment Variables

All services use environment variables for configuration. Create a `.env` file based on `.env.template`:

```bash
# Database Configuration
DATABASE_URL=postgres://postgres:password@localhost:5432/auriel_ai_db
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# Redis Configuration
REDIS_URL=redis://redis:6379
REDIS_HOST=redis
REDIS_PORT=6379

# Service URLs (Docker Internal)
AI_ORCHESTRATOR_URL=http://ai-orchestration:8001
AI_BRIDGE_URL=http://ai-orchestration:8001
DIRECTUS_URL=http://directus:8055
MCP_SERVER_URL=http://mcp-server:8080

# API Configuration
API_BASE_URL=http://localhost:8000
KONG_ADMIN_URL=http://kong:8001

# Authentication
JWT_SECRET=your_jwt_secret_here
API_KEY=your_api_key_here
```

### Docker Compose Configuration

```yaml
version: '3.8'

services:
  your-service:
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - AI_ORCHESTRATOR_URL=${AI_ORCHESTRATOR_URL}
      - REDIS_URL=${REDIS_URL}
    networks:
      - auriel-network
    depends_on:
      - postgres
      - redis
      - ai-orchestration
```

## API Integration

### Authentication

All API requests require authentication using JWT tokens:

```javascript
// Example: Authenticate and get token
const response = await fetch('http://localhost:8000/api/auth/login', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password'
  })
});

const { access_token } = await response.json();

// Use token in subsequent requests
const headers = {
  'Authorization': `Bearer ${access_token}`,
  'Content-Type': 'application/json'
};
```

### Common API Endpoints

#### Video Processing
```javascript
// Upload video for processing
const formData = new FormData();
formData.append('video', videoFile);
formData.append('title', 'My Video');

const response = await fetch('http://localhost:8000/api/videos/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});
```

#### AI Analysis
```javascript
// Trigger AI analysis
const response = await fetch('http://localhost:8000/api/ai/analyze', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    video_id: 'uuid-here',
    analysis_types: ['viral_prediction', 'face_emotion', 'scene_detection']
  })
});
```

## Service Discovery

### Dynamic Service Discovery

Services can discover each other using environment variables or the service registry:

```python
import os
from urllib.parse import urlparse

class ServiceDiscovery:
    @staticmethod
    def get_service_url(service_name):
        """Get service URL from environment or defaults"""
        service_map = {
            'ai_orchestrator': os.getenv('AI_ORCHESTRATOR_URL', 'http://ai-orchestration:8001'),
            'directus': os.getenv('DIRECTUS_URL', 'http://directus:8055'),
            'redis': os.getenv('REDIS_URL', 'redis://redis:6379'),
            'postgres': os.getenv('DATABASE_URL', 'postgres://postgres:5432/auriel_ai_db')
        }
        return service_map.get(service_name)
```

### Health Checks

All services expose health check endpoints:

```bash
# Check service health
curl http://localhost:8001/health  # AI Orchestrator
curl http://localhost:8055/server/health  # Directus
curl http://localhost:8000/status  # Kong Gateway
```

## Common Issues

### Issue: Service Connection Refused

**Symptoms**: `Connection refused` errors when services try to communicate

**Solution**:
1. Ensure all services are on the same Docker network
2. Use service names (not localhost) for internal communication
3. Check service is running: `docker-compose ps`
4. Verify environment variables are set correctly

### Issue: Database Connection Errors

**Symptoms**: `ECONNREFUSED` or `password authentication failed`

**Solution**:
```bash
# Check database is running
docker-compose exec postgres pg_isready

# Verify connection string
echo $DATABASE_URL

# Test connection
docker-compose exec postgres psql -U postgres -d auriel_ai_db -c "SELECT 1"
```

### Issue: AI Service Timeout

**Symptoms**: Requests to AI services timeout after 30s

**Solution**:
1. Increase timeout in client:
   ```javascript
   const response = await fetch(url, {
     signal: AbortSignal.timeout(120000) // 2 minutes
   });
   ```
2. Check AI service logs: `docker-compose logs ai-orchestration`
3. Monitor resource usage: `docker stats`

## Testing Guidelines

### Integration Test Setup

```python
# tests/integration/test_service_integration.py
import pytest
import asyncio
from auriel_ai.services import ServiceDiscovery

@pytest.mark.integration
async def test_all_services_healthy():
    """Test all services are reachable"""
    services = ['ai_orchestrator', 'directus', 'redis', 'postgres']
    
    for service in services:
        url = ServiceDiscovery.get_service_url(service)
        # Test connection
        assert await check_service_health(url)
```

### Running Integration Tests

```bash
# Run all integration tests
pytest tests/integration/ -m integration

# Run with Docker Compose
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

## Integration Patterns

### 1. Async Job Processing

```python
# Producer
import redis
import json

r = redis.from_url(os.getenv('REDIS_URL'))

def queue_video_processing(video_id):
    job = {
        'id': str(uuid.uuid4()),
        'video_id': video_id,
        'timestamp': datetime.utcnow().isoformat()
    }
    r.lpush('video_processing_queue', json.dumps(job))
```

### 2. Event-Driven Updates

```javascript
// WebSocket client for real-time updates
const ws = new WebSocket('ws://localhost:8055/websocket');

ws.on('message', (data) => {
  const event = JSON.parse(data);
  if (event.type === 'video.processed') {
    updateUI(event.data);
  }
});
```

### 3. Circuit Breaker Pattern

```python
from circuit_breaker import CircuitBreaker

ai_breaker = CircuitBreaker(
    failure_threshold=5,
    recovery_timeout=60,
    expected_exception=ConnectionError
)

@ai_breaker
def call_ai_service(data):
    response = requests.post(
        f"{AI_ORCHESTRATOR_URL}/analyze",
        json=data,
        timeout=30
    )
    return response.json()
```

## Best Practices

1. **Always use environment variables** for service URLs
2. **Implement retry logic** for network calls
3. **Use health checks** before making requests
4. **Log all integration points** for debugging
5. **Handle timeouts gracefully**
6. **Use connection pooling** for databases
7. **Implement circuit breakers** for external services
8. **Monitor service metrics** continuously

---

*For additional integration support, check the [API Reference](./api-reference.md) or [Troubleshooting Guide](../07-reference/troubleshooting.md).*