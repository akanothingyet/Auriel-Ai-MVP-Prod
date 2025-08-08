# API Endpoints Quick Reference Card

## Authentication
```bash
# Get access token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password"}'

# Use token in requests
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/videos
```

## Video Management

### Upload Video
```bash
curl -X POST http://localhost:8000/api/v1/video/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "video_file=@video.mp4" \
  -F "title=My Video" \
  -F "target_platform=youtube"
```

### List Videos
```bash
# All videos
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/list

# With pagination
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8000/api/v1/video/list?page=1&limit=20"

# Filter by status
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8000/api/v1/video/list?status=completed"
```

### Get Video Details
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}
```

### Delete Video
```bash
curl -X DELETE -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}
```

## Processing Operations

### Start Processing
```bash
curl -X POST http://localhost:8000/api/v1/video/process/full-pipeline \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "uuid-string",
    "processing_options": {
      "analyze_audio": true,
      "detect_faces": true,
      "extract_clips": true,
      "optimize_for_platform": "youtube"
    }
  }'
```

### Check Processing Status
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/processing/jobs/{job_id}
```

### Cancel Processing
```bash
curl -X DELETE -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/processing/jobs/{job_id}
```

### Processing Queue Status
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/processing/queue/status
```

## Clip Management

### List Generated Clips
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}/clips
```

### Get Clip Details
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/clips/{clip_id}
```

### Update Clip
```bash
curl -X PUT http://localhost:8000/api/v1/clips/{clip_id} \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Updated Clip Title",
    "start_time": 10.5,
    "end_time": 35.2,
    "platform_settings": {
      "youtube": {"quality": "1080p"},
      "tiktok": {"duration": 30}
    }
  }'
```

### Delete Clip
```bash
curl -X DELETE -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/clips/{clip_id}
```

## Export Operations

### Export Single Clip
```bash
curl -X POST http://localhost:8000/api/v1/clips/{clip_id}/export \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "youtube",
    "quality": "1080p",
    "format": "mp4"
  }'
```

### Batch Export
```bash
curl -X POST http://localhost:8000/api/v1/clips/batch-export \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "clip_ids": ["clip1", "clip2", "clip3"],
    "export_settings": {
      "platform": "tiktok",
      "quality": "720p"
    }
  }'
```

### Check Export Status
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/exports/{export_id}/status
```

### Download Export
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/exports/{export_id}/download \
  -o exported_clip.mp4
```

## Analytics & Insights

### Video Analytics
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}/analytics
```

### AI Analysis Results
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}/ai-analysis
```

### Performance Metrics
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/analytics/performance
```

### Viral Predictions
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/video/{video_id}/viral-predictions
```

## Team & Collaboration

### List Team Members
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/team/members
```

### Share Video/Project
```bash
curl -X POST http://localhost:8000/api/v1/video/{video_id}/share \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_email": "colleague@example.com",
    "permissions": "edit"
  }'
```

### Add Comment
```bash
curl -X POST http://localhost:8000/api/v1/video/{video_id}/comments \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "comment": "Great clip! Love the timing at 0:15",
    "timestamp": 15.0
  }'
```

## System Information

### Health Check
```bash
curl http://localhost:8000/api/v1/health
```

### System Status
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/system/status
```

### AI Systems Status
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/ai-systems/status
```

### Usage Statistics
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/v1/system/usage-stats
```

## WebSocket Connections

### Connect to Real-time Updates
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

// Authentication
ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'auth',
    token: 'YOUR_JWT_TOKEN'
  }));
};

// Subscribe to video processing updates
ws.send(JSON.stringify({
  type: 'subscribe',
  channel: 'video_processing',
  video_id: 'uuid-string'
}));
```

### WebSocket Message Types
```javascript
// Processing progress
{
  "type": "processing_progress",
  "video_id": "uuid",
  "progress": 45,
  "stage": "ai_analysis"
}

// Processing complete
{
  "type": "processing_complete",
  "video_id": "uuid",
  "clip_count": 8,
  "analysis_results": {...}
}

// Team collaboration
{
  "type": "team_update",
  "action": "comment_added",
  "video_id": "uuid",
  "user": "colleague@example.com"
}
```

## Response Formats

### Success Response
```json
{
  "success": true,
  "data": {
    // Response data here
  },
  "message": "Operation completed successfully"
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "UPLOAD_001",
    "message": "File size exceeds maximum limit",
    "details": {
      "max_size": "2GB",
      "uploaded_size": "3.2GB"
    }
  }
}
```

### Pagination Response
```json
{
  "success": true,
  "data": {
    "items": [...],
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 150,
      "total_pages": 8,
      "has_next": true,
      "has_previous": false
    }
  }
}
```

## Common Parameters

### Pagination
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20, max: 100)

### Filtering
- `status`: Filter by status (processing, completed, failed)
- `platform`: Filter by platform (youtube, tiktok, instagram)
- `date_from`: Start date (ISO 8601)
- `date_to`: End date (ISO 8601)

### Sorting
- `sort`: Sort field (upload_date, title, duration)
- `order`: Sort order (asc, desc)

## Rate Limits

| Endpoint Type | Limit | Window |
|---------------|-------|--------|
| Authentication | 10 requests | 1 minute |
| Upload | 5 uploads | 1 minute |
| Processing | 20 requests | 1 minute |
| General API | 100 requests | 1 minute |
| WebSocket | 1000 messages | 1 minute |

## Error Codes Quick Reference

| Code | Description | Action |
|------|-------------|--------|
| 400 | Bad Request | Check request format |
| 401 | Unauthorized | Refresh token |
| 403 | Forbidden | Check permissions |
| 404 | Not Found | Verify resource ID |
| 429 | Rate Limited | Wait and retry |
| 500 | Server Error | Check logs |

---

**Base URL**: http://localhost:8000/api/v1
**WebSocket**: ws://localhost:8000/ws
**Documentation**: http://localhost:8000/api/docs