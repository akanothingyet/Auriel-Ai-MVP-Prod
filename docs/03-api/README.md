# API Documentation

Complete API reference for Auriel AI's REST APIs, WebSocket connections, and webhook integrations.

## Quick Navigation

- **[API Reference](reference.md)** - Complete REST API endpoints
- **[WebSocket API](websocket.md)** - Real-time communication protocols  
- **[Webhooks](webhooks.md)** - Event notification system

## API Overview

Auriel AI provides a comprehensive RESTful API for video processing, clip management, and AI system integration.

### Base URLs
- **Development**: `http://localhost:7777/api/v1`
- **Production**: `https://api.auriel.ai/v1`
- **Directus**: `http://localhost:8055/api` (CMS API)

### Authentication
All API endpoints require authentication via Bearer token:
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
     https://api.auriel.ai/v1/videos
```

### Rate Limits
- **Free Tier**: 100 requests/hour
- **Pro Tier**: 1,000 requests/hour  
- **Enterprise**: Custom limits

## Core APIs

### Video Processing API
Upload, process, and manage videos through AI analysis.

```bash
# Upload video
POST /api/v1/videos/upload

# Process video  
POST /api/v1/videos/{id}/process

# Get processing status
GET /api/v1/videos/{id}/status

# List generated clips
GET /api/v1/videos/{id}/clips
```

### Clips Management API
Manage and export generated video clips.

```bash
# List all clips
GET /api/v1/clips

# Get clip details
GET /api/v1/clips/{id}

# Export clip
POST /api/v1/clips/{id}/export

# Batch export
POST /api/v1/clips/batch-export
```

### AI Systems API
Interface with individual AI analysis systems.

```bash
# List available AI systems
GET /api/v1/ai/systems

# Get system status
GET /api/v1/ai/systems/{system_id}/status

# Run specific analysis
POST /api/v1/ai/analyze
```

### Team Collaboration API
Manage team access and collaboration features.

```bash
# List team members
GET /api/v1/team/members

# Share clip with team
POST /api/v1/clips/{id}/share

# Get collaboration status
GET /api/v1/team/activity
```

## Real-time APIs

### WebSocket Connections
Real-time updates for processing status and team collaboration.

- **Processing Updates**: Live video processing progress
- **Team Activity**: Real-time collaboration events
- **System Status**: Health monitoring and alerts

### Webhook Notifications  
Automated notifications for key events.

- **Processing Complete**: Video analysis finished
- **Clip Generated**: New viral clip created
- **Error Notifications**: Processing failures
- **Team Events**: Collaboration activities

## SDK & Libraries

### Official SDKs
- **JavaScript/TypeScript**: `@auriel-ai/sdk`
- **Python**: `auriel-ai-sdk`
- **Go**: `go-auriel-ai`

### Installation
```bash
# Node.js
npm install @auriel-ai/sdk

# Python
pip install auriel-ai-sdk

# Go
go get github.com/auriel-ai/go-auriel-ai
```

### Quick Example
```typescript
import { AurielAI } from '@auriel-ai/sdk'

const client = new AurielAI({
  apiKey: 'your-api-key',
  baseURL: 'https://api.auriel.ai/v1'
})

// Upload and process video
const video = await client.videos.upload('./video.mp4')
const processing = await client.videos.process(video.id)

// Get clips when ready
const clips = await client.videos.getClips(video.id)
```

## Response Formats

### Standard Response Structure
```json
{
  "success": true,
  "data": {
    // Response data
  },
  "meta": {
    "timestamp": "2025-01-08T12:00:00Z",
    "version": "v1.0",
    "request_id": "req_abc123"
  }
}
```

### Error Response Structure
```json
{
  "success": false,
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Video file format not supported",
    "details": {
      "supported_formats": ["mp4", "mov", "avi"]
    }
  },
  "meta": {
    "timestamp": "2025-01-08T12:00:00Z",
    "request_id": "req_abc123"
  }
}
```

## Common Use Cases

### 1. Automated Video Processing
Perfect for content creators who want to automatically generate clips from longer videos.

```bash
# Upload video
curl -X POST https://api.auriel.ai/v1/videos/upload \
  -H "Authorization: Bearer YOUR_KEY" \
  -F "video=@long_video.mp4"

# Start processing with custom options
curl -X POST https://api.auriel.ai/v1/videos/{video_id}/process \
  -H "Authorization: Bearer YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "platforms": ["tiktok", "youtube_shorts"],
    "viral_threshold": 0.8,
    "max_clips": 5
  }'
```

### 2. Batch Processing
Process multiple videos efficiently.

```bash
# Batch upload and process
curl -X POST https://api.auriel.ai/v1/videos/batch-process \
  -H "Authorization: Bearer YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "videos": [
      {"url": "https://example.com/video1.mp4"},
      {"url": "https://example.com/video2.mp4"}
    ],
    "processing_options": {
      "platforms": ["all"],
      "priority": "high"
    }
  }'
```

### 3. Integration with Existing Workflows
Integrate Auriel AI into your existing content pipeline.

```python
import requests
from datetime import datetime

# Process new uploads automatically
def process_new_upload(video_file_path):
    # Upload to Auriel AI
    response = requests.post(
        'https://api.auriel.ai/v1/videos/upload',
        headers={'Authorization': 'Bearer YOUR_KEY'},
        files={'video': open(video_file_path, 'rb')}
    )
    
    video_id = response.json()['data']['id']
    
    # Start processing
    requests.post(
        f'https://api.auriel.ai/v1/videos/{video_id}/process',
        headers={'Authorization': 'Bearer YOUR_KEY'},
        json={'priority': 'high'}
    )
    
    return video_id
```

## API Versioning

### Current Version: v1
- **Status**: Stable
- **Release Date**: 2024-12-01
- **Support Until**: 2026-12-01

### Breaking Changes Policy
- **Major Version Changes**: 12 months advance notice
- **Minor Version Changes**: 3 months advance notice  
- **Patch Updates**: No breaking changes

### Version Headers
```bash
# Specify API version
curl -H "API-Version: v1" \
     -H "Authorization: Bearer YOUR_KEY" \
     https://api.auriel.ai/videos
```

## Error Handling

### Common Error Codes
- `400` - Bad Request: Invalid parameters
- `401` - Unauthorized: Invalid API key
- `403` - Forbidden: Insufficient permissions
- `404` - Not Found: Resource doesn't exist
- `429` - Too Many Requests: Rate limit exceeded
- `500` - Internal Error: Server error

### Retry Strategy
```javascript
async function apiRequest(endpoint, options, retries = 3) {
  for (let i = 0; i < retries; i++) {
    try {
      const response = await fetch(endpoint, options)
      if (response.ok) return response.json()
      
      if (response.status === 429) {
        // Rate limited - wait and retry
        await new Promise(resolve => setTimeout(resolve, 1000 * (i + 1)))
        continue
      }
      
      throw new Error(`HTTP ${response.status}`)
    } catch (error) {
      if (i === retries - 1) throw error
    }
  }
}
```

## Testing & Development

### Sandbox Environment
- **Base URL**: `https://sandbox-api.auriel.ai/v1`
- **API Key**: Use sandbox keys (prefix: `sk_sandbox_`)
- **Limitations**: Processing time limits, no real charges

### Testing Tools
- **Postman Collection**: Import our complete API collection
- **OpenAPI Spec**: Download OpenAPI 3.0 specification
- **curl Examples**: Copy-paste ready curl commands

## Support & Resources

### Getting Help
- **API Documentation Issues**: [GitHub Issues](https://github.com/your-org/auriel-ai-mvp/issues)
- **Developer Support**: developers@auriel.ai
- **Community**: [Discord Developer Channel](https://discord.gg/auriel-ai-dev)

### Additional Resources
- **[API Reference](reference.md)** - Complete endpoint documentation
- **[WebSocket Guide](websocket.md)** - Real-time integration
- **[Webhook Setup](webhooks.md)** - Event notifications
- **[SDK Documentation](https://docs.auriel.ai/sdks)** - Language-specific guides

---

**Ready to integrate?** → [API Reference](reference.md) | [Quick Start Example](../01-getting-started/quick-start.md)