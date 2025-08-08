# 🔌 Auriel AI API Reference

Complete API documentation for the Auriel AI platform, including REST endpoints, GraphQL queries, and WebSocket events.

## 📋 Table of Contents

1. [Authentication](#authentication)
2. [REST API Endpoints](#rest-api-endpoints)
3. [GraphQL API](#graphql-api)
4. [WebSocket Events](#websocket-events)
5. [MCP Tools](#mcp-tools)
6. [Error Handling](#error-handling)

## 🔐 Authentication

### API Key Authentication

**Header Format:**
```http
X-API-Key: your-api-key-here
```

**Example Request:**
```bash
curl -X GET http://localhost:8055/items/videos \
  -H "X-API-Key: your-api-key-here"
```

### JWT Authentication

**Login Endpoint:**
```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "data": {
    "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh_token": "DCmTgpbNGhiNDc1NTM1NjQ...",
    "expires": 900000
  }
}
```

**Using JWT:**
```http
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

## 📡 REST API Endpoints

### Videos

#### Upload Video
```http
POST /files
Content-Type: multipart/form-data

file: (binary)
title: "My Video"
description: "Video description"
```

**Response:**
```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "filename_disk": "550e8400-e29b-41d4-a716-446655440000.mp4",
    "filename_download": "my-video.mp4",
    "title": "My Video",
    "type": "video/mp4",
    "filesize": "105600000",
    "uploaded_on": "2024-01-15T10:30:00Z"
  }
}
```

#### Get Videos
```http
GET /items/videos

Query Parameters:
- limit: Number of results (default: 20)
- offset: Pagination offset
- filter: JSON filter object
- sort: Sort field and direction
```

**Example with Filters:**
```bash
curl -X GET "http://localhost:8055/items/videos?\
filter[status][_eq]=processed&\
sort=-created_at&\
limit=10" \
  -H "X-API-Key: your-api-key"
```

#### Get Single Video
```http
GET /items/videos/{id}
```

**Response:**
```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Golf Trick Shot",
    "duration": 120,
    "status": "processed",
    "clips": [
      {
        "id": "clip-uuid-1",
        "platform": "tiktok",
        "viral_score": 87
      }
    ]
  }
}
```

### Clips

#### Generate Clips
```http
POST /video-processing/generate-clips
Content-Type: application/json

{
  "video_id": "550e8400-e29b-41d4-a716-446655440000",
  "platforms": ["tiktok", "youtube", "instagram"],
  "options": {
    "quality": "high",
    "auto_optimize": true
  }
}
```

**Response:**
```json
{
  "data": {
    "job_id": "job-550e8400",
    "status": "processing",
    "estimated_time": 300,
    "queue_position": 2
  }
}
```

#### Get Clips
```http
GET /items/clips?filter[video_id][_eq]={video_id}
```

**Response:**
```json
{
  "data": [
    {
      "id": "clip-550e8400-1",
      "video_id": "550e8400-e29b-41d4-a716-446655440000",
      "platform": "tiktok",
      "duration": 30,
      "viral_score": 87,
      "start_time": 15,
      "end_time": 45,
      "file_url": "/clips/clip-550e8400-1.mp4",
      "metadata": {
        "hooks_detected": 3,
        "energy_level": "high",
        "trending_audio": true
      }
    }
  ]
}
```

### AI Analysis

#### Analyze Video
```http
POST /ai/analyze
Content-Type: application/json

{
  "video_id": "550e8400-e29b-41d4-a716-446655440000",
  "analysis_types": [
    "scene_detection",
    "object_recognition",
    "emotion_analysis",
    "viral_prediction"
  ]
}
```

**Response:**
```json
{
  "data": {
    "analysis_id": "analysis-550e8400",
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "results": {
      "scene_detection": {
        "scenes": 12,
        "transitions": 11,
        "key_moments": [15, 32, 45, 78]
      },
      "object_recognition": {
        "objects": ["golf_club", "ball", "person", "grass"],
        "confidence": 0.92
      },
      "emotion_analysis": {
        "dominant_emotion": "excitement",
        "emotion_timeline": [...]
      },
      "viral_prediction": {
        "score": 87,
        "factors": {
          "hook_quality": 0.9,
          "pacing": 0.85,
          "trend_alignment": 0.88
        }
      }
    }
  }
}
```

### Processing Jobs

#### Get Job Status
```http
GET /jobs/{job_id}
```

**Response:**
```json
{
  "data": {
    "id": "job-550e8400",
    "type": "clip_generation",
    "status": "processing",
    "progress": 65,
    "started_at": "2024-01-15T10:35:00Z",
    "estimated_completion": "2024-01-15T10:40:00Z",
    "results": null
  }
}
```

#### Cancel Job
```http
POST /jobs/{job_id}/cancel
```

### Platform Settings

#### Get Platform Requirements
```http
GET /platforms
```

**Response:**
```json
{
  "data": [
    {
      "id": "tiktok",
      "name": "TikTok",
      "video_requirements": {
        "aspect_ratio": "9:16",
        "min_duration": 15,
        "max_duration": 60,
        "max_filesize": "287MB",
        "formats": ["mp4", "mov"]
      }
    },
    {
      "id": "youtube_shorts",
      "name": "YouTube Shorts",
      "video_requirements": {
        "aspect_ratio": "9:16",
        "max_duration": 60,
        "formats": ["mp4"]
      }
    }
  ]
}
```

## 📊 GraphQL API

### Schema Overview

```graphql
type Query {
  videos(limit: Int, offset: Int, filter: VideoFilter): [Video]
  video(id: ID!): Video
  clips(video_id: ID!): [Clip]
  analysis(video_id: ID!): Analysis
}

type Mutation {
  uploadVideo(file: Upload!, title: String): Video
  generateClips(video_id: ID!, platforms: [String]): Job
  updateClip(id: ID!, data: ClipUpdate): Clip
}

type Subscription {
  jobProgress(job_id: ID!): JobProgress
  videoProcessed(user_id: ID!): Video
}
```

### Example Queries

**Get Video with Clips:**
```graphql
query GetVideoWithClips($id: ID!) {
  video(id: $id) {
    id
    title
    duration
    clips {
      id
      platform
      viral_score
      file_url
    }
  }
}
```

**Subscribe to Job Progress:**
```graphql
subscription JobProgress($jobId: ID!) {
  jobProgress(job_id: $jobId) {
    status
    progress
    message
    result
  }
}
```

## 🔄 WebSocket Events

### Connection
```javascript
const ws = new WebSocket('ws://localhost:8055/websocket');

ws.on('open', () => {
  ws.send(JSON.stringify({
    type: 'auth',
    token: 'your-jwt-token'
  }));
});
```

### Event Types

**Processing Updates:**
```javascript
// Server → Client
{
  "type": "processing.update",
  "data": {
    "job_id": "job-550e8400",
    "progress": 75,
    "status": "analyzing_audio"
  }
}
```

**Clip Generated:**
```javascript
// Server → Client
{
  "type": "clip.generated",
  "data": {
    "clip_id": "clip-550e8400-1",
    "video_id": "550e8400-e29b-41d4-a716-446655440000",
    "platform": "tiktok",
    "viral_score": 87
  }
}
```

## 🛠️ MCP Tools

### Available Tools

#### 1. Database Operations
```javascript
// Get video by ID
{
  "tool": "getVideo",
  "params": {
    "id": "550e8400-e29b-41d4-a716-446655440000"
  }
}

// Create clip record
{
  "tool": "createClip",
  "params": {
    "video_id": "550e8400",
    "platform": "tiktok",
    "start_time": 15,
    "end_time": 45
  }
}
```

#### 2. AI Processing
```javascript
// Run viral prediction
{
  "tool": "predictViralScore",
  "params": {
    "video_id": "550e8400",
    "features": ["hook", "pacing", "trends"]
  }
}
```

#### 3. File Operations
```javascript
// Upload to storage
{
  "tool": "uploadToStorage",
  "params": {
    "bucket": "clips",
    "file_path": "/tmp/clip.mp4",
    "metadata": {
      "platform": "tiktok"
    }
  }
}
```

## ❌ Error Handling

### Error Response Format
```json
{
  "errors": [
    {
      "message": "Video not found",
      "extensions": {
        "code": "ITEM_NOT_FOUND",
        "status": 404,
        "field": "video_id"
      }
    }
  ]
}
```

### Common Error Codes

| Code | Status | Description |
|------|--------|-------------|
| `INVALID_REQUEST` | 400 | Malformed request |
| `UNAUTHORIZED` | 401 | Missing or invalid auth |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `ITEM_NOT_FOUND` | 404 | Resource not found |
| `VALIDATION_ERROR` | 422 | Invalid input data |
| `RATE_LIMITED` | 429 | Too many requests |
| `SERVER_ERROR` | 500 | Internal server error |

### Rate Limiting

**Headers:**
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642082400
```

**Rate Limit Exceeded:**
```json
{
  "errors": [{
    "message": "Rate limit exceeded",
    "extensions": {
      "code": "RATE_LIMITED",
      "retry_after": 300
    }
  }]
}
```

## 📝 Code Examples

### Python Client
```python
import requests

class AurielClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "http://localhost:8055"
        
    def upload_video(self, file_path):
        with open(file_path, 'rb') as f:
            response = requests.post(
                f"{self.base_url}/files",
                headers={"X-API-Key": self.api_key},
                files={"file": f}
            )
        return response.json()
    
    def generate_clips(self, video_id, platforms):
        response = requests.post(
            f"{self.base_url}/video-processing/generate-clips",
            headers={
                "X-API-Key": self.api_key,
                "Content-Type": "application/json"
            },
            json={
                "video_id": video_id,
                "platforms": platforms
            }
        )
        return response.json()
```

### JavaScript/TypeScript Client
```typescript
class AurielClient {
  constructor(private apiKey: string) {}
  
  async uploadVideo(file: File): Promise<Video> {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch('/files', {
      method: 'POST',
      headers: {
        'X-API-Key': this.apiKey
      },
      body: formData
    });
    
    return response.json();
  }
  
  subscribeToProgress(jobId: string) {
    const ws = new WebSocket('ws://localhost:8055/websocket');
    
    ws.on('message', (data) => {
      const event = JSON.parse(data);
      if (event.type === 'processing.update' && 
          event.data.job_id === jobId) {
        console.log(`Progress: ${event.data.progress}%`);
      }
    });
  }
}
```

---

**Need more examples?** Check our [API Examples](https://github.com/auriel-ai/api-examples) repository.