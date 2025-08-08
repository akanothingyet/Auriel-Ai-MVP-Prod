# Auriel AI API Reference

Complete API documentation for the Auriel AI Professional Video Intelligence Platform.

## Overview

The Auriel AI API provides programmatic access to our advanced video analysis and clip generation platform. Our system uses 52 AI intelligence systems to automatically identify and extract viral-worthy clips from your videos, with comprehensive feedback and performance tracking capabilities.

## Quick Links

- **[OpenAPI Specification](./openapi.yaml)** - Complete API specification
- **[Video Processing Endpoints](./endpoints/video-processing.md)** - Core video processing API
- **[Feedback Endpoints](./endpoints/feedback.md)** - Performance tracking and learning
- **[Error Codes Reference](./error-codes.md)** - Complete error code documentation
- **[Authentication Guide](./authentication.md)** - Detailed authentication setup

## Base URLs

```
Production: https://api.auriel.ai/v1
Staging: https://staging-api.auriel.ai/v1
Development: http://localhost:8000
```

## Authentication

All API requests require Bearer token authentication:

```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  https://api.auriel.ai/v1/video/system/status
```

### Getting an API Key

1. Log in to your Auriel AI dashboard
2. Navigate to Settings → API Keys  
3. Click "Generate New Key"
4. Copy your key immediately (it won't be shown again)
5. Test your key with the system status endpoint

## Rate Limiting

API rate limits depend on your subscription tier:

| Tier | Requests/Hour | Concurrent Jobs | Video Size Limit | AI Systems |
|------|---------------|-----------------|------------------|------------|
| Free | 10 | 1 | 100MB | Core (12) |
| Standard | 100 | 3 | 500MB | Enhanced (32) |
| Professional | 1,000 | 10 | 2GB | Complete (52) |
| Enterprise | Custom | Custom | Custom | Custom |

Rate limit headers are included in all responses:
- `X-RateLimit-Limit`: Maximum requests per hour
- `X-RateLimit-Remaining`: Requests remaining  
- `X-RateLimit-Reset`: Unix timestamp when limit resets
- `X-RateLimit-Tier`: Your current subscription tier

## API Endpoint Categories

### Core Endpoints

| Category | Description | Documentation |
|----------|-------------|----------------|
| **Video Processing** | Complete AI pipeline processing | [View Details](./endpoints/video-processing.md) |
| **Clip Selection** | AI-powered clip detection and optimization | [View Details](./endpoints/clip-selection.md) |
| **Visual Learning** | Quality optimization and performance prediction | [View Details](./endpoints/visual-learning.md) |
| **Feedback** | Performance tracking and learning system | [View Details](./endpoints/feedback.md) |

### Specialized Endpoints

| Category | Description | Base Path |
|----------|-------------|-----------|
| **Video Intake** | Initial video analysis and metadata | `/video-intake` |
| **Face Emotion Analysis** | Facial detection and emotion recognition | `/face-emotion` |
| **Transcription** | Audio transcription and analysis | `/transcription` |
| **Platform Intelligence** | Platform-specific optimization | `/platform-intelligence` |
| **Monitoring** | System health and metrics | `/monitoring` |
| **Edge Functions** | Supabase-compatible serverless functions | `/functions/v1` |

### Quick Start Examples

#### Process a Video
```bash
# Upload and process video through complete AI pipeline
curl -X POST https://api.auriel.ai/v1/video/process/full-pipeline \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "video_file=@your-video.mp4" \
  -F "target_platform=tiktok" \
  -F "target_duration=15"
```

#### Check Processing Status
```bash
# Monitor job progress
curl -X GET https://api.auriel.ai/v1/video/status/{job_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Get Results
```bash
# Retrieve processing results
curl -X GET https://api.auriel.ai/v1/video/results/{job_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### Submit Feedback
```bash
# Rate a clip for learning system
curl -X POST https://api.auriel.ai/api/feedback/ratings/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"video_clip_id": "clip-id", "rating": 8}'
```

## Detailed Endpoint Examples

### Video Processing Pipeline

Process a video through all 52 AI systems for comprehensive analysis and clip extraction.

**Request:**
```bash
curl -X POST https://api.auriel.ai/v1/video/process/full-pipeline \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "video_file=@your-video.mp4" \
  -F "target_platform=tiktok" \
  -F "target_duration=15" \
  -F 'processing_options={"quality":"high","speed":"normal"}'
```

**Response:**
```json
{
  "success": true,
  "message": "Video processing started successfully",
  "data": {
    "job_id": "123e4567-e89b-12d3-a456-426614174000",
    "video_id": "video_user123_1234567890",
    "estimated_completion_minutes": 30,
    "processing_stages": [
      "Video intake and metadata analysis",
      "Face and emotion detection",
      "Intelligent clip selection",
      "Platform optimization",
      "Final recommendations"
    ],
    "status_endpoint": "/api/v1/video/status/123e4567-e89b-12d3-a456-426614174000",
    "websocket_endpoint": "/api/v1/video/ws/123e4567-e89b-12d3-a456-426614174000"
  }
}
```

#### Get Job Status
`GET /video/status/{job_id}`

Monitor the real-time status of your video processing job.

**Request:**
```bash
curl -X GET https://api.auriel.ai/v1/video/status/123e4567-e89b-12d3-a456-426614174000 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
{
  "success": true,
  "data": {
    "job_id": "123e4567-e89b-12d3-a456-426614174000",
    "video_id": "video_user123_1234567890",
    "status": "clip_selection",
    "progress_percentage": 65,
    "current_stage": "Analyzing emotional peaks and engagement patterns",
    "start_time": "2024-01-27T10:30:00Z",
    "estimated_completion": "2024-01-27T11:00:00Z",
    "error_message": null,
    "results_ready": false
  }
}
```

#### Get Processing Results
`GET /video/results/{job_id}`

Retrieve the complete analysis results once processing is finished.

**Request:**
```bash
curl -X GET https://api.auriel.ai/v1/video/results/123e4567-e89b-12d3-a456-426614174000 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
{
  "success": true,
  "data": {
    "job_id": "123e4567-e89b-12d3-a456-426614174000",
    "video_id": "video_user123_1234567890",
    "processing_time_seconds": 1823,
    "results": {
      "intake_analysis": {
        "duration": 180.5,
        "resolution": "1920x1080",
        "fps": 30,
        "audio_tracks": 1,
        "detected_scenes": 12
      },
      "face_emotion_analysis": {
        "faces_detected": 3,
        "primary_emotions": ["joy", "surprise", "excitement"],
        "emotion_timeline": [...]
      },
      "clip_selection": {
        "selected_clips": [
          {
            "clip_id": "clip_001",
            "start_time": 15.3,
            "end_time": 30.8,
            "viral_score": 0.92,
            "hook_strength": 0.95,
            "platform_fit": {
              "tiktok": 0.98,
              "instagram_reels": 0.89,
              "youtube_shorts": 0.85
            }
          }
        ]
      },
      "final_recommendations": {
        "best_clips": ["clip_001", "clip_003", "clip_007"],
        "optimization_suggestions": [
          "Add trending music to clip_001 for TikTok",
          "Consider text overlay for context in clip_003"
        ]
      }
    },
    "summary": {
      "total_clips_found": 8,
      "viral_potential_score": 0.87,
      "confidence_score": 0.91,
      "platform_optimized": true
    }
  }
}
```

### Clip Selection

#### Analyze Video for Clips
`POST /clips/analyze`

Quick clip analysis without full pipeline processing.

**Request:**
```bash
curl -X POST https://api.auriel.ai/v1/clips/analyze \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "video_file=@your-video.mp4" \
  -F "target_platform=youtube_shorts" \
  -F "target_duration=30" \
  -F "max_clips=3"
```

**Response:**
```json
{
  "success": true,
  "message": "Successfully analyzed video and selected 3 clips",
  "data": {
    "clips": [
      {
        "start_time": 12.5,
        "end_time": 42.5,
        "duration": 30.0,
        "score": 0.89,
        "confidence": 0.92,
        "suggestions": [
          "Strong hook in first 3 seconds",
          "Perfect length for YouTube Shorts",
          "Consider adding captions for accessibility"
        ],
        "metadata": {
          "platform": "youtube_shorts",
          "strategy": "story_arc_detection"
        }
      }
    ],
    "analysis_summary": {
      "total_segments_analyzed": 24,
      "selection_criteria_used": ["hook_strength", "story_coherence", "emotion_peaks"],
      "processing_method": "gpu_accelerated"
    },
    "confidence_score": 0.91,
    "processing_time": 45.2
  }
}
```

#### Get Supported Platforms
`GET /clips/platforms`

Get list of all supported platforms and their optimal settings.

**Request:**
```bash
curl -X GET https://api.auriel.ai/v1/clips/platforms \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
{
  "success": true,
  "data": {
    "tiktok": {
      "name": "TikTok",
      "optimal_duration": 15.0,
      "max_duration": 60.0,
      "aspect_ratio": "9:16",
      "features": ["hooks", "trending_audio", "quick_cuts"]
    },
    "youtube_shorts": {
      "name": "YouTube Shorts",
      "optimal_duration": 30.0,
      "max_duration": 60.0,
      "aspect_ratio": "9:16",
      "features": ["story_arc", "hooks", "clear_audio"]
    },
    "instagram_reels": {
      "name": "Instagram Reels",
      "optimal_duration": 20.0,
      "max_duration": 90.0,
      "aspect_ratio": "9:16",
      "features": ["visual_appeal", "music_sync", "hooks"]
    }
  }
}
```

### Visual Learning System

#### Analyze with Visual Learning
`POST /visual-learning/analyze`

Use the advanced Visual Learning System for quality optimization and performance prediction.

**Request:**
```bash
curl -X POST https://api.auriel.ai/v1/visual-learning/analyze \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "video_file=@your-video.mp4" \
  -F "platform=tiktok" \
  -F "content_type=entertainment" \
  -F "optimization_level=standard" \
  -F "apply_optimizations=true"
```

**Response:**
```json
{
  "success": true,
  "session_id": "vl_session_abc123",
  "analysis_summary": {
    "visual_quality_score": 0.85,
    "platform_fit_score": 0.92,
    "predicted_engagement": 0.88,
    "optimization_potential": 0.15
  },
  "optimization_recommendations": [
    {
      "type": "color_grading",
      "impact": "high",
      "description": "Enhance color vibrancy for mobile viewing"
    },
    {
      "type": "pacing",
      "impact": "medium",
      "description": "Increase cut frequency in first 5 seconds"
    }
  ],
  "performance_insights": {
    "predicted_view_duration": 12.3,
    "predicted_completion_rate": 0.76,
    "viral_probability": 0.68
  },
  "processing_time": 23.5,
  "optimized_video_url": "https://cdn.auriel.ai/optimized/vl_session_abc123.mp4"
}
```

### Feedback System

#### Submit Rating
`POST /feedback/ratings/submit`

Submit user ratings for clips to improve AI learning.

**Request:**
```bash
curl -X POST https://api.auriel.ai/v1/feedback/ratings/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
    "rating": 8,
    "user_id": "user123",
    "comments": "Great hook but needs better ending",
    "tags": ["engaging", "needs_work"]
  }'
```

**Response:**
```json
{
  "success": true,
  "rating_id": "rating_789xyz"
}
```

#### Get Performance Trends
`GET /feedback/trends/{video_clip_id}`

Analyze performance trends for your clips across platforms.

**Request:**
```bash
curl -X GET "https://api.auriel.ai/v1/feedback/trends/550e8400-e29b-41d4-a716-446655440000?time_range=week&platforms=tiktok,instagram" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "trends": {
    "views": {
      "current": 125000,
      "previous": 95000,
      "change_percentage": 31.6,
      "trend": "increasing"
    },
    "engagement_rate": {
      "current": 0.082,
      "previous": 0.071,
      "change_percentage": 15.5,
      "trend": "increasing"
    }
  },
  "insights": [
    "Strong performance on TikTok after adding trending audio",
    "Instagram Reels showing steady growth",
    "Peak engagement times: 7-9 PM EST"
  ],
  "anomalies": []
}
```

## WebSocket Support

For real-time updates during processing, connect to our WebSocket endpoint:

```javascript
const ws = new WebSocket('wss://api.auriel.ai/v1/video/ws/YOUR_JOB_ID');

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  console.log(`Progress: ${update.progress}% - ${update.stage}`);
};
```

## Error Handling

All endpoints return consistent error responses:

```json
{
  "error": "Detailed error message",
  "code": "ERROR_CODE",
  "details": {
    "field": "Additional context"
  }
}
```

Common error codes:
- `AUTH_REQUIRED`: Missing or invalid authentication
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INVALID_PARAMETER`: Request validation failed
- `PROCESSING_ERROR`: Error during video processing
- `NOT_FOUND`: Resource not found
- `INTERNAL_ERROR`: Server error

## Code Examples

### Python
```python
import requests

# Upload and process video
with open('video.mp4', 'rb') as f:
    response = requests.post(
        'https://api.auriel.ai/v1/video/process/full-pipeline',
        headers={'Authorization': 'Bearer YOUR_TOKEN'},
        files={'video_file': f},
        data={
            'target_platform': 'tiktok',
            'target_duration': 15
        }
    )
    
job_data = response.json()
job_id = job_data['data']['job_id']

# Check status
status_response = requests.get(
    f'https://api.auriel.ai/v1/video/status/{job_id}',
    headers={'Authorization': 'Bearer YOUR_TOKEN'}
)
```

### JavaScript/Node.js
```javascript
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

// Upload and process video
const form = new FormData();
form.append('video_file', fs.createReadStream('video.mp4'));
form.append('target_platform', 'youtube_shorts');
form.append('target_duration', '30');

const response = await axios.post(
  'https://api.auriel.ai/v1/video/process/full-pipeline',
  form,
  {
    headers: {
      'Authorization': 'Bearer YOUR_TOKEN',
      ...form.getHeaders()
    }
  }
);

const jobId = response.data.data.job_id;

// Check status
const statusResponse = await axios.get(
  `https://api.auriel.ai/v1/video/status/${jobId}`,
  {
    headers: {
      'Authorization': 'Bearer YOUR_TOKEN'
    }
  }
);
```

### cURL
```bash
# Upload and process video
curl -X POST https://api.auriel.ai/v1/video/process/full-pipeline \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "video_file=@video.mp4" \
  -F "target_platform=instagram_reels" \
  -F "target_duration=20" \
  | jq -r '.data.job_id' > job_id.txt

# Check status
JOB_ID=$(cat job_id.txt)
curl -X GET "https://api.auriel.ai/v1/video/status/$JOB_ID" \
  -H "Authorization: Bearer YOUR_TOKEN" | jq
```

## Best Practices

1. **Optimize Video Files**: Compress videos before upload to reduce processing time
2. **Use Webhooks**: Set up webhooks for job completion instead of polling
3. **Batch Processing**: Use batch endpoints for multiple videos
4. **Cache Results**: Store processing results to avoid redundant API calls
5. **Handle Errors Gracefully**: Implement exponential backoff for retries
6. **Monitor Rate Limits**: Check rate limit headers and plan accordingly

## SDK Support

Official SDKs are available for:
- Python: `pip install auriel-ai`
- Node.js: `npm install @auriel-ai/sdk`
- Go: `go get github.com/auriel-ai/go-sdk`
- Ruby: `gem install auriel-ai`

## Support

- Documentation: https://docs.auriel.ai
- API Status: https://status.auriel.ai
- Support Email: api-support@auriel.ai
- Discord Community: https://discord.gg/auriel-ai

## Changelog

### v1.0.0 (2024-01-27)
- Initial public API release
- Full video processing pipeline
- Clip selection endpoints
- Visual learning system
- Feedback and rating system
- WebSocket support for real-time updates