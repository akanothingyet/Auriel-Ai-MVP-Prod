# Auriel AI API Reference

## Overview

The Auriel AI API provides comprehensive video processing capabilities through a RESTful interface with WebSocket support for real-time updates. All endpoints are served from the main FastAPI server running on port 7777.

## Base URL

```
http://localhost:7777
```

## Authentication

Currently, the API operates without authentication for development purposes. In production, implement proper authentication mechanisms.

## Content Types

- **Request**: `application/json`, `multipart/form-data` (for file uploads)
- **Response**: `application/json`
- **Video Streaming**: `video/mp4`, `video/webm`, etc.

---

## Core Endpoints

### System Status

#### GET /
Get basic system information and available endpoints.

**Response**
```json
{
  "message": "Auriel AI Real Server - WITH VISIBLE LOGS & ENHANCED AI",
  "status": "operational",
  "version": "3.1.0",
  "ai_systems": {
    "total": 4,
    "available": 4,
    "status": "ready",
    "real_ai_systems": 4,
    "mock_systems": 0,
    "real_ai_systems_list": [
      "whisper_transcription",
      "subtitle_generation", 
      "clip_extraction",
      "video_processing"
    ]
  },
  "endpoints": {
    "upload": "/upload",
    "clips": "/clips",
    "api_docs": "/docs",
    "health": "/health",
    "ai_status": "/api/v1/ai-systems/status"
  }
}
```

#### GET /health
Detailed health check with system metrics.

**Response**
```json
{
  "status": "healthy",
  "timestamp": "2023-12-08T10:30:00Z",
  "ai_systems": {
    "status": "ready",
    "available_systems": 4,
    "total_systems": 4
  },
  "enhanced_ai_status": {
    "total_systems": 4,
    "real_ai_systems": 4,
    "mock_systems": 0,
    "real_ai_systems_list": ["whisper_transcription", "subtitle_generation", "clip_extraction", "video_processing"]
  },
  "directories": {
    "uploads": 15,
    "clips": 45,
    "thumbnails": 12
  },
  "storage": {
    "uploads_tracked": 15,
    "active_jobs": 2
  }
}
```

### AI Systems Status

#### GET /api/v1/ai-systems/status
Get comprehensive status of all AI systems.

**Response**
```json
{
  "success": true,
  "timestamp": "2023-12-08T10:30:00Z",
  "overall_status": {
    "total_systems": 4,
    "systems_online": 4,
    "startup_complete": true,
    "health_status": "ready"
  },
  "enhanced_ai_status": {
    "implementation_type": "all_real_ai_systems",
    "real_ai_systems_count": 4,
    "mock_systems_count": 0,
    "real_ai_coverage_percentage": 100.0
  },
  "real_ai_integration": {
    "status": "enhanced_active_all_systems",
    "active_integrations": 4,
    "total_possible_integrations": 4,
    "active_ai_types": ["transcription", "subtitle_generation", "video_processing", "clip_extraction"],
    "systems_using_real_ai": 4,
    "systems_using_mock": 0
  }
}
```

---

## Video Upload & Processing

### Upload Video

#### POST /api/v1/storage/upload/direct
Upload a video file for processing.

**Request**
```bash
curl -X POST "http://localhost:7777/api/v1/storage/upload/direct" \
     -F "file=@video.mp4"
```

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| file | File | Yes | Video file (MP4, AVI, MOV, MKV, WebM, FLV, WMV, M4V) |

**Response (Success)**
```json
{
  "success": true,
  "upload_id": "upload_a1b2c3d4e5f6",
  "filename": "video.mp4",
  "storage_path": "20231208_143000_upload_a1b2c3d4e5f6_video.mp4",
  "file_size": 52428800,
  "video_hash": "a1b2c3d4e5f67890",
  "message": "Video uploaded successfully - ready for AI processing!"
}
```

**Response (Error)**
```json
{
  "detail": "Invalid file type. Allowed: .mp4, .avi, .mov, .mkv, .webm"
}
```

**Error Codes**
- `400` - Bad request (invalid file type, no file provided)
- `413` - File too large (>10GB)
- `500` - Server error during upload

### Start AI Analysis

#### POST /api/v1/ai/analyze/{upload_id}
Start AI analysis on uploaded video.

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| upload_id | string | Yes | Upload ID from upload response |

**Request**
```bash
curl -X POST "http://localhost:7777/api/v1/ai/analyze/upload_a1b2c3d4e5f6"
```

**Response**
```json
{
  "success": true,
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600",
  "upload_id": "upload_a1b2c3d4e5f6",
  "status": "queued",
  "message": "Simplified AI analysis started - all 4 systems using real AI!",
  "estimated_time": "15-30 seconds",
  "systems_count": 4,
  "real_ai_systems": 4,
  "mock_systems": 0,
  "progress_tracking": "REAL-TIME WITH VISIBLE LOGS"
}
```

### Job Status

#### GET /api/v1/ai/job/{job_id}
Get processing job status and progress.

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| job_id | string | Yes | Job ID from analysis response |

**Request**
```bash
curl "http://localhost:7777/api/v1/ai/job/ai_job_upload_a1b2c3d4e5f6_1699437600"
```

**Response (Processing)**
```json
{
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600",
  "status": "processing",
  "progress": 75.0,
  "current_system": "Clip Extraction",
  "systems_completed": 3,
  "total_systems": 4,
  "clips_generated": 0,
  "created_at": "2023-12-08T10:30:00Z",
  "filename": "video.mp4",
  "results": null,
  "error": null,
  "logs": [
    {
      "timestamp": "2023-12-08T10:30:15Z",
      "message": "[25.0%] Whisper Transcription | 1/4 | 0 clips"
    },
    {
      "timestamp": "2023-12-08T10:30:30Z", 
      "message": "[50.0%] Subtitle Generation | 2/4 | 0 clips"
    },
    {
      "timestamp": "2023-12-08T10:30:45Z",
      "message": "[75.0%] Clip Extraction | 3/4 | 0 clips"
    }
  ]
}
```

**Response (Completed)**
```json
{
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600",
  "status": "completed",
  "progress": 100.0,
  "current_system": "Processing Complete",
  "systems_completed": 4,
  "total_systems": 4,
  "clips_generated": 3,
  "created_at": "2023-12-08T10:30:00Z",
  "filename": "video.mp4",
  "results": {
    "success": true,
    "systems_processed": 4,
    "clips_generated": 3,
    "processing_time": 28.5,
    "video_hash": "a1b2c3d4e5f67890"
  },
  "error": null
}
```

**Status Values**
- `queued` - Job created, waiting to start
- `processing` - Currently processing
- `completed` - Successfully completed
- `failed` - Processing failed

---

## Clips Management

### List All Clips

#### GET /api/v1/clips
Get all generated video clips.

**Request**
```bash
curl "http://localhost:7777/api/v1/clips"
```

**Response**
```json
{
  "clips": [
    {
      "id": "clip_1",
      "clip_id": "clip_1",
      "start_time": 5.0,
      "end_time": 15.0,
      "duration": 10.0,
      "score": 0.92,
      "type": "viral",
      "reason": "Strong hook with engaging content - perfect for social media",
      "video_name": "Sample Video for Testing",
      "created_at": "2023-12-08T10:30:00Z",
      "location": "storage",
      "file_path": "/storage/clips/clip_1_shorts.mp4",
      "subtitles_generated": true
    }
  ],
  "total": 3,
  "storage_locations": {
    "new_storage": 2,
    "legacy": 1,
    "orchestrator": 0,
    "mock": 0
  }
}
```

### Stream Video Clip

#### GET /api/v1/clip/stream/{clip_id}
Stream a generated video clip.

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| clip_id | string | Yes | Clip ID from clips list |

**Request**
```bash
curl "http://localhost:7777/api/v1/clip/stream/clip_1" \
     -H "Range: bytes=0-" > clip_1.mp4
```

**Response**
- Content-Type: `video/mp4`
- Status: `200 OK` (full file) or `206 Partial Content` (range request)
- Headers: `Accept-Ranges: bytes`, `Cache-Control: public, max-age=3600`

### Download Subtitle File

#### GET /api/v1/clip/subtitle/{clip_id}
Download subtitle file for a clip.

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| clip_id | string | Yes | Clip ID from clips list |

**Request**
```bash
curl "http://localhost:7777/api/v1/clip/subtitle/clip_1" \
     -o clip_1.srt
```

**Response**
- Content-Type: `text/plain`
- Content-Disposition: `attachment; filename=clip_1.srt`
- Body: SRT format subtitle file

**Example SRT Content**
```srt
1
00:00:00,000 --> 00:00:02,500
Hello and welcome

2 
00:00:02,500 --> 00:00:05,000
to this video
```

### Stream Original Video

#### GET /api/v1/video/stream/{upload_id}
Stream the original uploaded video.

**Parameters**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| upload_id | string | Yes | Upload ID from upload response |

**Request**
```bash
curl "http://localhost:7777/api/v1/video/stream/upload_a1b2c3d4e5f6" \
     -H "Range: bytes=0-1023" > sample.mp4
```

**Response**
- Content-Type: `video/mp4` (or original format)
- Status: `200 OK` or `206 Partial Content`
- Filename: Original upload filename

---

## WebSocket API

### Processing Updates

#### WS /ws/processing-updates/{upload_id}
Real-time processing updates for a specific upload.

**Connection**
```javascript
const ws = new WebSocket('ws://localhost:7777/ws/processing-updates/upload_a1b2c3d4e5f6');

ws.onmessage = function(event) {
    const update = JSON.parse(event.data);
    console.log('Processing update:', update);
};
```

**Message Format**
```json
{
  "type": "processing_update",
  "upload_id": "upload_a1b2c3d4e5f6",
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600",
  "status": "processing",
  "progress": 75.0,
  "current_system": "Clip Extraction", 
  "systems_completed": 3,
  "total_systems": 4,
  "clips_generated": 0,
  "timestamp": "2023-12-08T10:30:45Z"
}
```

**Completion Message**
```json
{
  "type": "processing_complete",
  "upload_id": "upload_a1b2c3d4e5f6",
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600",
  "status": "completed",
  "progress": 100.0,
  "clips_generated": 3,
  "processing_time": 28.5,
  "timestamp": "2023-12-08T10:31:00Z"
}
```

**Error Message**
```json
{
  "type": "processing_error",
  "upload_id": "upload_a1b2c3d4e5f6",
  "job_id": "ai_job_upload_a1b2c3d4e5f6_1699437600", 
  "status": "failed",
  "error": "Video processing failed: insufficient memory",
  "timestamp": "2023-12-08T10:30:45Z"
}
```

### General System Updates

#### WS /ws/processing-updates/general
System-wide status updates.

**Connection**
```javascript
const ws = new WebSocket('ws://localhost:7777/ws/processing-updates/general');
```

**Message Format**
```json
{
  "type": "system_status",
  "active_uploads": 5,
  "active_jobs": 2,
  "timestamp": "2023-12-08T10:30:00Z"
}
```

### Upload Progress

#### WS /ws/upload-progress/{upload_id}
Real-time upload progress tracking.

**Message Format**
```json
{
  "type": "upload_progress",
  "upload_id": "upload_a1b2c3d4e5f6",
  "status": "uploading",
  "timestamp": "2023-12-08T10:30:00Z"
}
```

---

## Web Interface Endpoints

### Upload Page

#### GET /upload
HTML upload interface with real-time progress.

**Response**
- Content-Type: `text/html`
- Interactive upload form with drag-and-drop
- Real-time progress tracking
- WebSocket integration for updates

### Clips Gallery

#### GET /clips
HTML clips gallery interface.

**Response**
- Content-Type: `text/html`
- Grid layout of generated clips
- Video player integration
- Download links for clips and subtitles

---

## Error Handling

### Standard Error Response

```json
{
  "detail": "Error description",
  "error_code": "SPECIFIC_ERROR_CODE",
  "timestamp": "2023-12-08T10:30:00Z"
}
```

### Common Error Codes

| Status | Code | Description | Solution |
|--------|------|-------------|----------|
| 400 | `INVALID_FILE_TYPE` | Unsupported video format | Use MP4, AVI, MOV, MKV, WebM |
| 400 | `NO_FILE_PROVIDED` | No file in request | Include file in multipart form |
| 404 | `UPLOAD_NOT_FOUND` | Invalid upload ID | Check upload ID from upload response |
| 404 | `JOB_NOT_FOUND` | Invalid job ID | Check job ID from analysis response |
| 404 | `CLIP_NOT_FOUND` | Invalid clip ID | Check clip ID from clips list |
| 413 | `FILE_TOO_LARGE` | File exceeds size limit | Reduce file size or split video |
| 503 | `AI_SYSTEMS_NOT_READY` | AI systems not initialized | Wait for system startup or restart |

### Rate Limiting

The API currently has no rate limiting but will implement the following in production:

- **Upload**: 10 uploads per hour per IP
- **Processing**: 5 concurrent jobs per IP  
- **Streaming**: 100 requests per minute per IP
- **WebSocket**: 10 concurrent connections per IP

---

## SDKs and Client Libraries

### JavaScript/TypeScript Example

```javascript
class AurielClient {
  constructor(baseUrl = 'http://localhost:7777') {
    this.baseUrl = baseUrl;
  }

  async uploadVideo(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch(`${this.baseUrl}/api/v1/storage/upload/direct`, {
      method: 'POST',
      body: formData
    });
    
    return await response.json();
  }

  async startAnalysis(uploadId) {
    const response = await fetch(`${this.baseUrl}/api/v1/ai/analyze/${uploadId}`, {
      method: 'POST'
    });
    
    return await response.json();
  }

  async getJobStatus(jobId) {
    const response = await fetch(`${this.baseUrl}/api/v1/ai/job/${jobId}`);
    return await response.json();
  }

  async getClips() {
    const response = await fetch(`${this.baseUrl}/api/v1/clips`);
    return await response.json();
  }

  connectProcessingUpdates(uploadId, callback) {
    const ws = new WebSocket(`ws://${this.baseUrl.replace('http://', '')}/ws/processing-updates/${uploadId}`);
    ws.onmessage = (event) => callback(JSON.parse(event.data));
    return ws;
  }
}
```

### Python Example

```python
import requests
import websocket
import json

class AurielClient:
    def __init__(self, base_url="http://localhost:7777"):
        self.base_url = base_url
    
    def upload_video(self, file_path):
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{self.base_url}/api/v1/storage/upload/direct", 
                                   files=files)
        return response.json()
    
    def start_analysis(self, upload_id):
        response = requests.post(f"{self.base_url}/api/v1/ai/analyze/{upload_id}")
        return response.json()
    
    def get_job_status(self, job_id):
        response = requests.get(f"{self.base_url}/api/v1/ai/job/{job_id}")
        return response.json()
    
    def get_clips(self):
        response = requests.get(f"{self.base_url}/api/v1/clips")
        return response.json()
```

---

## Interactive API Documentation

The Auriel AI server provides interactive API documentation via FastAPI:

- **Swagger UI**: http://localhost:7777/docs
- **ReDoc**: http://localhost:7777/redoc

These interfaces allow you to:
- Explore all available endpoints
- Test API calls directly from the browser
- View request/response schemas
- Download OpenAPI specification

---

## Changelog

### Version 3.1.0
- Simplified AI orchestrator (4 working systems)
- Enhanced WebSocket real-time updates
- Improved error handling and logging
- Added karaoke subtitle generation
- Optimized for production deployment

### Version 3.0.0
- Complete system redesign
- Real AI integration (no mocks)
- FastAPI backend with WebSocket support
- Next.js frontend integration
- Organized storage system

---

For more detailed examples and integration guides, see the [Development Documentation](03-development/api-reference.md).