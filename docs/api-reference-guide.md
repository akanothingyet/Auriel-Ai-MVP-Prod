# Auriel AI MVP API Reference Guide

## Overview

The Auriel AI MVP provides a comprehensive REST API and WebSocket interface for video processing, analysis, and optimization. The API is designed with security, performance, and scalability in mind, supporting all 52 AI intelligence systems.

## API Architecture

### Base URLs
- **Development**: `http://localhost:8000/api/v1`
- **Production**: `https://your-domain.com/api/v1`
- **WebSocket**: `ws://localhost:8000/ws` or `wss://your-domain.com/ws`

### Authentication
All API endpoints require authentication using JWT tokens or API keys.

```http
Authorization: Bearer <jwt_token>
# OR
X-API-Key: <api_key>
```

### Rate Limiting
- **Standard endpoints**: 100 requests/minute per user
- **Upload endpoints**: 10 requests/minute per user
- **Batch operations**: 5 requests/minute per user

## Core API Endpoints

### 1. Video Management API

#### Upload Video
**POST** `/video/upload`

Upload a video file for processing through the AI pipeline.

**Request**:
```http
POST /api/v1/video/upload
Content-Type: multipart/form-data
Authorization: Bearer <token>

video_file: <file>
title: "My Video Title"
description: "Video description"
target_platform: "youtube" | "tiktok" | "instagram" | "facebook"
processing_options: '{"analyze_audio": true, "detect_faces": true}'
```

**Response**:
```json
{
  "success": true,
  "data": {
    "video_id": "uuid-string",
    "upload_status": "completed",
    "file_info": {
      "filename": "video.mp4",
      "size_bytes": 104857600,
      "duration_seconds": 120,
      "resolution": "1920x1080",
      "format": "mp4",
      "codec": "h264"
    },
    "processing_job_id": "uuid-string"
  },
  "message": "Video uploaded successfully"
}
```

#### Get Video Details
**GET** `/video/{video_id}`

Retrieve detailed information about a specific video.

**Response**:
```json
{
  "success": true,
  "data": {
    "id": "uuid-string",
    "title": "My Video Title",
    "description": "Video description",
    "status": "processing" | "completed" | "failed",
    "upload_date": "2024-01-24T10:00:00Z",
    "duration_seconds": 120,
    "resolution": "1920x1080",
    "file_size": 104857600,
    "thumbnail_url": "https://cdn.example.com/thumb.jpg",
    "processing_progress": 75,
    "ai_analysis": {
      "engagement_score": 0.85,
      "viral_potential": 0.72,
      "quality_score": 0.91,
      "detected_objects": ["person", "car", "building"],
      "dominant_emotions": ["happy", "excited"],
      "scene_count": 8
    }
  }
}
```

#### List Videos
**GET** `/video/list`

Get a paginated list of user's videos with filtering options.

**Query Parameters**:
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20, max: 100)
- `status`: Filter by status (`processing`, `completed`, `failed`)
- `platform`: Filter by target platform
- `sort`: Sort field (`upload_date`, `title`, `duration`)
- `order`: Sort order (`asc`, `desc`)

**Response**:
```json
{
  "success": true,
  "data": {
    "videos": [...],
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 150,
      "total_pages": 8
    }
  }
}
```

### 2. Video Processing API

#### Process Video (Full Pipeline)
**POST** `/video/process/full-pipeline`

Process video through all AI systems in the pipeline.

**Request**:
```json
{
  "video_id": "uuid-string",
  "processing_options": {
    "analyze_audio": true,
    "detect_faces": true,
    "extract_clips": true,
    "optimize_for_platform": "youtube",
    "target_duration": 60,
    "generate_thumbnails": true,
    "analyze_engagement": true
  },
  "priority": "high" | "medium" | "low"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "job_id": "uuid-string",
    "estimated_completion": "2024-01-24T10:15:00Z",
    "processing_stages": [
      {
        "stage": "video_intake",
        "status": "completed",
        "duration_ms": 2500
      },
      {
        "stage": "face_emotion_analysis",  
        "status": "in_progress",
        "progress": 45
      },
      {
        "stage": "clip_selection",
        "status": "pending"
      }
    ]
  }
}
```

#### Get Processing Status
**GET** `/video/process/status/{job_id}`

Check the status of a video processing job.

**Response**:
```json
{
  "success": true,
  "data": {
    "job_id": "uuid-string",
    "status": "in_progress" | "completed" | "failed",
    "progress": 75,
    "current_stage": "clip_selection",
    "estimated_completion": "2024-01-24T10:15:00Z",
    "results": {
      "engagement_score": 0.85,
      "recommended_clips": [
        {
          "start_time": 15.5,
          "end_time": 75.2,
          "confidence": 0.92,
          "reason": "High engagement potential"
        }
      ]
    }
  }
}
```

### 3. AI Analysis API

#### Face & Emotion Analysis
**POST** `/analysis/face-emotion`

Analyze faces and emotions in a video.

**Request**:
```json
{
  "video_id": "uuid-string",
  "options": {
    "detect_faces": true,
    "analyze_emotions": true,
    "track_across_frames": true,
    "extract_demographics": false
  }
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "analysis_id": "uuid-string",
    "total_faces_detected": 3,
    "face_analysis": [
      {
        "face_id": "face_1",
        "confidence": 0.95,
        "bounding_box": {
          "x": 100, "y": 150,
          "width": 80, "height": 100
        },
        "emotions": {
          "happy": 0.85,
          "surprised": 0.10,
          "neutral": 0.05
        },
        "demographics": {
          "age_range": "25-35",
          "gender": "female"
        },
        "timeline": [
          {
            "timestamp": 5.2,
            "emotions": {"happy": 0.90}
          }
        ]
      }
    ]
  }
}
```

#### Pattern Recognition
**POST** `/analysis/patterns`

Detect viral patterns and optimization opportunities.

**Request**:
```json
{
  "video_id": "uuid-string", 
  "pattern_types": ["viral_hooks", "engagement_boosters", "retention_patterns"],
  "platform": "youtube"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "patterns_found": [
      {
        "pattern_id": "uuid-string",
        "pattern_type": "viral_hook",
        "confidence": 0.88,
        "location": {
          "start_time": 2.1,
          "end_time": 8.5
        },
        "description": "Question-based opening hook",
        "effectiveness_score": 0.91,
        "recommendations": [
          "Move hook 1.5 seconds earlier",
          "Increase visual emphasis"
        ]
      }
    ],
    "optimization_score": 0.75,
    "platform_readiness": {
      "youtube": 0.85,
      "tiktok": 0.62,
      "instagram": 0.78
    }
  }
}
```

#### Clip Selection
**POST** `/analysis/clip-selection`

Generate optimized video clips based on AI analysis.

**Request**:
```json
{
  "video_id": "uuid-string",
  "target_platform": "tiktok",
  "target_duration": 60,
  "clip_count": 3,
  "optimization_criteria": {
    "prioritize_engagement": 0.8,
    "prioritize_retention": 0.6,
    "include_hooks": true,
    "maintain_narrative": true
  }
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "recommended_clips": [
      {
        "clip_id": "uuid-string",
        "start_time": 15.2,
        "end_time": 75.8,
        "duration": 60.6,
        "confidence": 0.92,
        "engagement_score": 0.88,
        "viral_potential": 0.75,
        "optimization_reasons": [
          "Contains high-engagement segment",
          "Includes viral hook at beginning",
          "Strong emotional arc"
        ],
        "preview_url": "https://cdn.example.com/clip_preview.mp4"
      }
    ]
  }
}
```

### 4. Batch Processing API

#### Create Batch Job
**POST** `/batch/create`

Create a batch processing job for multiple videos.

**Request**:
```json
{
  "job_name": "Weekly Content Batch",
  "video_ids": ["uuid-1", "uuid-2", "uuid-3"],
  "processing_options": {
    "analyze_engagement": true,
    "generate_clips": true,
    "optimize_for_platforms": ["youtube", "tiktok"]
  },
  "priority": "medium"
}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "batch_job_id": "uuid-string",
    "status": "queued",
    "total_videos": 3,
    "estimated_completion": "2024-01-24T12:00:00Z"
  }
}
```

#### Get Batch Status
**GET** `/batch/status/{batch_job_id}`

Check the status of a batch processing job.

**Response**:
```json
{
  "success": true,
  "data": {
    "batch_job_id": "uuid-string",
    "status": "in_progress",
    "progress": {
      "total_items": 3,
      "completed": 1,
      "in_progress": 1,
      "failed": 0
    },
    "estimated_completion": "2024-01-24T11:45:00Z",
    "results": [
      {
        "video_id": "uuid-1",
        "status": "completed",
        "processing_time_ms": 45000
      }
    ]
  }
}
```

### 5. Analytics & Feedback API

#### Get Video Analytics
**GET** `/analytics/video/{video_id}`

Retrieve comprehensive analytics for a video.

**Response**:
```json
{
  "success": true,
  "data": {
    "video_id": "uuid-string",
    "performance_metrics": {
      "views": 15420,
      "likes": 1205,
      "shares": 89,
      "comments": 234,
      "engagement_rate": 0.084,
      "watch_time_avg": 47.3,
      "retention_curve": [0.95, 0.87, 0.78, 0.65, 0.52]
    },
    "platform_performance": {
      "youtube": {
        "views": 8500,
        "engagement_rate": 0.076
      },
      "tiktok": {
        "views": 6920,
        "engagement_rate": 0.094
      }
    },
    "audience_insights": {
      "demographics": {
        "age_groups": {
          "18-24": 0.35,
          "25-34": 0.42,
          "35-44": 0.23
        },
        "gender": {
          "male": 0.58,
          "female": 0.42
        }
      },
      "geographic_distribution": {
        "US": 0.45,
        "UK": 0.12,
        "CA": 0.08
      }
    }
  }
}
```

#### Submit User Feedback
**POST** `/feedback/submit`

Submit user feedback on video content or system performance.

**Request**:
```json
{
  "video_id": "uuid-string",
  "feedback_type": "rating" | "comment" | "suggestion",
  "rating": 4,
  "comment": "Great analysis, but could be faster",
  "category": "performance",
  "metadata": {
    "user_agent": "Mozilla/5.0...",
    "platform": "web"
  }
}
```

### 6. Platform Integration API

#### Platform Configuration
**GET** `/platform/config/{platform_name}`

Get platform-specific configuration and optimization settings.

**Response**:
```json
{
  "success": true,
  "data": {
    "platform": "youtube",
    "video_specs": {
      "max_duration": 900,
      "recommended_resolution": "1920x1080",
      "aspect_ratios": ["16:9", "9:16"],
      "max_file_size": 128000000
    },
    "optimization_rules": {
      "hook_duration": 3.0,
      "retention_targets": [0.9, 0.7, 0.5],
      "thumbnail_requirements": {
        "resolution": "1280x720",
        "format": "jpg"
      }
    }
  }
}
```

## WebSocket API

### Real-time Processing Updates

Connect to WebSocket for real-time processing updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/processing');

ws.on('message', (data) => {
  const update = JSON.parse(data);
  console.log('Processing update:', update);
});

// Example message format:
{
  "type": "processing_update",
  "job_id": "uuid-string",
  "stage": "face_emotion_analysis", 
  "progress": 45,
  "estimated_completion": "2024-01-24T10:15:00Z"
}
```

### Live Analytics

Subscribe to live analytics updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/analytics');

ws.send(JSON.stringify({
  "action": "subscribe",
  "video_id": "uuid-string"
}));

// Analytics updates:
{
  "type": "analytics_update",
  "video_id": "uuid-string", 
  "metrics": {
    "current_views": 1542,
    "engagement_rate": 0.084
  }
}
```

## Supabase Edge Functions

### ML Inference Function
**POST** `/functions/v1/ml-inference`

Real-time ML model inference for video analysis.

**Request**:
```json
{
  "model_type": "engagement_prediction",
  "input_data": {
    "video_features": [...],
    "metadata": {...}
  }
}
```

### Webhook Handler
**POST** `/functions/v1/webhook-handler`

Handle webhooks from external platforms (YouTube, TikTok, etc.).

**Request Headers**:
```
X-Webhook-Source: youtube
X-Webhook-Signature: sha256=...
```

### Scheduled Jobs Function
**POST** `/functions/v1/scheduled-jobs`

Execute scheduled maintenance and analytics aggregation tasks.

## Error Handling

### Standard Error Response Format
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid video format",
    "details": {
      "field": "video_file",
      "expected": "mp4, mov, avi",
      "received": "gif"
    }
  },
  "request_id": "uuid-string"
}
```

### Common Error Codes
- `AUTHENTICATION_REQUIRED`: Missing or invalid authentication
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `VALIDATION_ERROR`: Invalid request data
- `RESOURCE_NOT_FOUND`: Requested resource doesn't exist
- `PROCESSING_ERROR`: Error during video processing
- `INSUFFICIENT_QUOTA`: Account limits exceeded
- `INTERNAL_SERVER_ERROR`: Unexpected server error

## SDKs and Libraries

### Python SDK
```python
from auriel_ai import AurielClient

client = AurielClient(api_key="your-api-key")

# Upload and process video
result = client.videos.upload(
    file_path="video.mp4",
    title="My Video",
    process_options={"analyze_engagement": True}
)

# Get processing status
status = client.processing.get_status(result.job_id)
```

### JavaScript SDK
```javascript
import { AurielAI } from '@auriel-ai/sdk';

const client = new AurielAI({ apiKey: 'your-api-key' });

// Upload video
const result = await client.videos.upload({
  file: videoFile,
  title: 'My Video',
  processOptions: { analyzeEngagement: true }
});

// Subscribe to updates
client.processing.subscribe(result.jobId, (update) => {
  console.log('Progress:', update.progress);
});
```

## Rate Limits & Quotas

### API Rate Limits
- **Standard endpoints**: 100 requests/minute
- **Upload endpoints**: 10 requests/minute
- **Batch operations**: 5 requests/minute

### Processing Quotas
- **Free tier**: 10 videos/month, 60 minutes total
- **Pro tier**: 1000 videos/month, 50GB total
- **Enterprise**: Custom limits

### File Size Limits
- **Maximum file size**: 5GB per video
- **Supported formats**: MP4, MOV, AVI, MKV, WEBM
- **Maximum resolution**: 4K (3840x2160)

## Security

### API Security Features
- JWT-based authentication
- Rate limiting per user/IP
- Request signing for webhooks
- Input validation and sanitization
- CORS protection
- SSL/TLS encryption

### Data Privacy
- All video data encrypted at rest
- Automatic data deletion after 90 days (configurable)
- GDPR/CCPA compliance
- User data export capabilities
- Audit logging for all operations

---

*This API reference is automatically generated from the OpenAPI specification. For the most up-to-date information, refer to the interactive API documentation at `/docs`.*