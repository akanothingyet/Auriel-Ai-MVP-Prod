# Reference Documentation

This directory contains comprehensive reference materials for Auriel AI.

## Documentation Index

### API References
- [API Reference Guide](api-reference-guide.md) - Complete API documentation
- [Command Reference](command-reference.md) - CLI commands and scripts
- [Environment Variables](environment-variables.md) - Configuration reference

### Configuration References
- [Supabase Configuration](supabase-config.md) - Supabase setup and configuration
- [Directus Collections](directus-collections.md) - Directus schema and collections
- [Deployment Reference](deployment-reference.md) - Deployment configurations

### Product Documentation
- [Product Requirements](product-requirements.md) - Product requirements document
- [FAQ](faq.md) - Frequently asked questions

## Quick Reference

### Essential APIs
- **Video Processing**: `/api/v1/videos`
- **AI Analysis**: `/api/v1/analysis`
- **Clip Generation**: `/api/v1/clips`
- **Export**: `/api/v1/export`

### Key Commands
```bash
# Start services
./start-auriel-ai.sh

# Stop services
./stop-auriel-ai.sh

# View logs
docker-compose logs -f

# Health check
curl http://localhost:8055/server/ping
```

### Environment Variables
```env
# Core Services
DIRECTUS_URL=http://localhost:8055
SUPABASE_URL=http://localhost:54321
AI_ORCHESTRATOR_URL=http://localhost:8001

# Database
POSTGRES_HOST=postgres
POSTGRES_DB=auriel_ai_db
POSTGRES_USER=postgres

# Security
JWT_SECRET=your-jwt-secret
API_SECRET=your-api-secret
```

### Service Ports
- **Frontend**: 3000
- **Directus**: 8055
- **AI Orchestrator**: 8001
- **Supabase**: 54321
- **PostgreSQL**: 5432
- **Redis**: 6379

## API Authentication

### JWT Authentication
```bash
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     http://localhost:8055/items/videos
```

### API Key Authentication
```bash
curl -H "X-API-Key: YOUR_API_KEY" \
     http://localhost:8001/api/v1/process
```

## Common Patterns

### Video Upload
```javascript
const formData = new FormData();
formData.append('video', file);
formData.append('title', 'My Video');

const response = await fetch('/api/v1/videos/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});
```

### AI Analysis Request
```javascript
const analysis = await fetch('/api/v1/analysis', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({
    video_id: 'uuid',
    systems: ['viral_prediction', 'audio_analysis']
  })
});
```

### Clip Export
```javascript
const exportRequest = await fetch('/api/v1/export', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({
    clip_ids: ['uuid1', 'uuid2'],
    format: 'mp4',
    platform: 'tiktok'
  })
});
```

## Error Handling

### Standard Error Response
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid video format",
    "details": {
      "field": "video",
      "accepted_formats": ["mp4", "mov", "avi"]
    }
  }
}
```

### Common Error Codes
- `VALIDATION_ERROR`: Input validation failed
- `AUTHENTICATION_ERROR`: Invalid or missing authentication
- `AUTHORIZATION_ERROR`: Insufficient permissions
- `RATE_LIMIT_ERROR`: Too many requests
- `PROCESSING_ERROR`: AI processing failed
- `STORAGE_ERROR`: File storage error

## Performance Guidelines

### Rate Limits
- **API requests**: 1000 requests/hour per user
- **Video uploads**: 10 uploads/hour per user
- **AI processing**: 5 concurrent processes per user

### Best Practices
- Use pagination for large datasets
- Implement request caching where appropriate
- Monitor rate limit headers
- Use WebSocket for real-time updates
- Batch requests when possible

## Testing

### Health Check Endpoints
```bash
# Service health
curl http://localhost:8055/server/ping

# Database health
curl http://localhost:8055/server/health

# AI services health
curl http://localhost:8001/health
```

### Test Data
Reference test data is available in the test fixtures:
- Sample videos for testing
- Mock AI analysis results
- Test user accounts
- Example export configurations

## Support

### Documentation
- [Getting Started](../01-getting-started/README.md)
- [Architecture](../02-architecture/README.md)
- [Development](../03-development/README.md)
- [Operations](../05-operations/README.md)

### Community
- GitHub Issues for bug reports
- Discussions for questions
- Wiki for community documentation

---

*This reference documentation is maintained by the Auriel AI development team. For updates or corrections, please submit a pull request.*