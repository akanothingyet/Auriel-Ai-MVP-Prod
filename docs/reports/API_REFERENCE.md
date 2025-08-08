# Auriel AI API Reference

**Version:** MVP 1.0  
**Base URL:** `http://localhost:7777`  
**API Version:** v1

## Authentication

Currently, the API operates without authentication for development. Production deployment will require API keys or JWT tokens.

```http
# Future implementation
Authorization: Bearer <jwt_token>
X-API-Key: <api_key>
```

## Base Endpoints

### System Health

#### GET /health
Check system health and AI system status.

**Response:**
```json
{
  "status": "healthy",
  "ai_systems": {
    "total": 4,
    "real_ai_systems": 4,
    "mock_systems": 0
  },
  "features": [
    "SUPER VISIBLE LOGGING",
    "REAL-TIME PROGRESS", 
    "ACTUAL VIDEO PROCESSING",
    "GUARANTEED CLIP GENERATION"
  ],
  "timestamp": "2025-01-27T10:00:00Z"
}
```

#### GET /status
Detailed system status including AI systems availability.

**Response:**
```json
{
  "server_status": "running",
  "ai_systems": {
    "whisper_transcription": "active",
    "subtitle_generation": "active", 
    "clip_extraction": "active",
    "video_processing": "active"
  },
  "storage": {
    "uploads_directory": "/storage/uploads",
    "clips_directory": "/storage/clips",
    "subtitles_directory": "/storage/subtitles"
  },
  "performance": {
    "active_jobs": 0,
    "completed_jobs": 42,
    "average_processing_time": "4.2 minutes"
  }
}
```

## Video Management

### POST /api/upload
Upload a video file for processing.

**Request:**
```http
POST /api/upload
Content-Type: multipart/form-data

file: <video_file>
title: "Video Title" (optional)
description: "Video description" (optional)
```

**Response (Success):**
```json
{
  "success": true,
  "upload_id": "uuid-string",
  "filename": "video.mp4",
  "size": 52428800,
  "message": "Upload successful, processing started",
  "processing_job_id": "uuid-string",
  "estimated_completion": "2025-01-27T10:05:00Z"
}
```

**Response (Error):**
```json
{
  "success": false,
  "error": "File too large",
  "max_size": "10GB",
  "received_size": "12GB"
}
```

### GET /api/videos/{video_id}
Get details about a specific video and its processing status.

**Response:**
```json
{
  "id": "uuid-string",
  "filename": "video.mp4", 
  "title": "Video Title",
  "status": "processing", // "uploaded" | "processing" | "completed" | "failed"
  "upload_time": "2025-01-27T10:00:00Z",
  "file_info": {
    "size": 52428800,
    "duration": 120.5,
    "resolution": "1920x1080",
    "fps": 30,
    "format": "mp4",
    "codec": "h264"
  },
  "processing": {
    "progress": 75,
    "current_stage": "clip_extraction",
    "stages_completed": ["transcription", "subtitle_generation"],
    "estimated_completion": "2025-01-27T10:05:00Z"
  }
}
```

### GET /api/videos
List all uploaded videos.

**Query Parameters:**
- `limit` (optional): Number of videos to return (default: 20, max: 100)
- `offset` (optional): Number of videos to skip (default: 0)
- `status` (optional): Filter by status ("uploaded", "processing", "completed", "failed")

**Response:**
```json
{
  "videos": [
    {
      "id": "uuid-string",
      "filename": "video1.mp4",
      "title": "First Video",
      "status": "completed",
      "upload_time": "2025-01-27T09:30:00Z",
      "duration": 120.5
    },
    {
      "id": "uuid-string-2", 
      "filename": "video2.mp4",
      "title": "Second Video",
      "status": "processing",
      "upload_time": "2025-01-27T10:00:00Z",
      "duration": 95.2
    }
  ],
  "pagination": {
    "total": 42,
    "limit": 20,
    "offset": 0,
    "has_more": true
  }
}
```

## Clip Management

### GET /api/clips
Get all generated clips across all videos.

**Query Parameters:**
- `video_id` (optional): Filter clips by video
- `min_score` (optional): Minimum viral score (0.0 - 1.0)
- `limit` (optional): Number of clips to return (default: 20)

**Response:**
```json
{
  "clips": [
    {
      "id": "clip-uuid-1",
      "video_id": "uuid-string", 
      "title": "Viral Moment 1",
      "start_time": 45.2,
      "end_time": 60.8,
      "duration": 15.6,
      "score": 0.89,
      "tags": ["engaging", "high-energy", "trending"],
      "file_path": "/storage/clips/clip-uuid-1.mp4",
      "subtitle_file": "/storage/clips/clip-uuid-1.srt",
      "thumbnail": "/storage/clips/clip-uuid-1-thumb.jpg",
      "created_at": "2025-01-27T10:03:00Z"
    }
  ],
  "total_clips": 12,
  "average_score": 0.76
}
```

### GET /api/clips/{clip_id}
Get detailed information about a specific clip.

**Response:**
```json
{
  "id": "clip-uuid-1",
  "video_id": "uuid-string",
  "title": "Viral Moment 1", 
  "description": "High-energy segment with trending content",
  "start_time": 45.2,
  "end_time": 60.8,
  "duration": 15.6,
  "score": 0.89,
  "analysis": {
    "viral_potential": 0.89,
    "engagement_factors": [
      "High motion activity",
      "Clear speech patterns", 
      "Optimal duration for social media"
    ],
    "recommended_platforms": ["TikTok", "Instagram Reels", "YouTube Shorts"]
  },
  "files": {
    "video": "/storage/clips/clip-uuid-1.mp4",
    "subtitles": "/storage/clips/clip-uuid-1.srt",
    "karaoke_subtitles": "/storage/clips/clip-uuid-1.ass",
    "thumbnail": "/storage/clips/clip-uuid-1-thumb.jpg"
  },
  "metadata": {
    "resolution": "1920x1080",
    "fps": 30,
    "bitrate": "2000kbps",
    "file_size": 15728640
  }
}
```

## Transcription & Subtitles

### GET /api/transcription/{video_id}
Get the full transcription for a video.

**Response:**
```json
{
  "video_id": "uuid-string",
  "transcription": {
    "full_text": "Complete transcription text here...",
    "language": "en",
    "confidence": 0.92,
    "segments": [
      {
        "start": 0.0,
        "end": 4.5,
        "text": "Hello everyone, welcome to my video",
        "confidence": 0.95
      },
      {
        "start": 4.5,
        "end": 8.2, 
        "text": "Today we're going to discuss something amazing",
        "confidence": 0.89
      }
    ]
  },
  "processing_time": "45.2 seconds",
  "created_at": "2025-01-27T10:02:00Z"
}
```

### GET /api/subtitles/{video_id}
Get subtitle files for a video.

**Query Parameters:**
- `format` (optional): "srt" or "ass" (default: "srt")
- `style` (optional): "standard" or "karaoke" (default: "standard")

**Response:**
```json
{
  "video_id": "uuid-string",
  "subtitle_files": {
    "srt": "/storage/subtitles/uuid-string.srt",
    "ass_standard": "/storage/subtitles/uuid-string.ass",
    "ass_karaoke": "/storage/subtitles/uuid-string-karaoke.ass"
  },
  "download_urls": {
    "srt": "http://localhost:7777/download/subtitles/uuid-string.srt",
    "ass": "http://localhost:7777/download/subtitles/uuid-string.ass"
  },
  "metadata": {
    "total_segments": 45,
    "duration": "2:05",
    "language": "en"
  }
}
```

## File Downloads

### GET /download/clips/{clip_id}.mp4
Download a generated clip file.

**Response:** Binary video file with appropriate headers.

### GET /download/subtitles/{video_id}.srt
Download subtitle files in SRT format.

**Response:** Plain text SRT file.

### GET /download/subtitles/{video_id}.ass  
Download subtitle files in ASS format (with karaoke styling).

**Response:** Plain text ASS file.

## Processing Status

### GET /api/processing/status/{job_id}
Get real-time processing status for a specific job.

**Response:**
```json
{
  "job_id": "uuid-string",
  "video_id": "uuid-string",
  "status": "processing", 
  "progress": 75,
  "current_stage": "clip_extraction",
  "stages": {
    "upload": "completed",
    "validation": "completed", 
    "transcription": "completed",
    "subtitle_generation": "completed",
    "clip_extraction": "in_progress",
    "finalization": "pending"
  },
  "elapsed_time": "3.2 minutes",
  "estimated_remaining": "1.3 minutes",
  "last_updated": "2025-01-27T10:03:30Z"
}
```

### GET /api/processing/queue
Get information about the processing queue.

**Response:**
```json
{
  "queue_status": {
    "active_jobs": 2,
    "queued_jobs": 1,
    "completed_today": 15,
    "failed_today": 1
  },
  "active_jobs": [
    {
      "job_id": "uuid-1",
      "video_id": "video-uuid-1",
      "started_at": "2025-01-27T10:00:00Z",
      "progress": 75,
      "stage": "clip_extraction"
    },
    {
      "job_id": "uuid-2", 
      "video_id": "video-uuid-2",
      "started_at": "2025-01-27T10:02:00Z",
      "progress": 25,
      "stage": "transcription"
    }
  ],
  "estimated_queue_time": "8.5 minutes"
}
```

## AI Systems Status

### GET /api/ai-systems/status
Get the status of all AI intelligence systems.

**Response:**
```json
{
  "total_systems": 52,
  "active_systems": 4,
  "systems": {
    "whisper_transcription": {
      "status": "active",
      "model": "openai/whisper-base",
      "gpu_enabled": true,
      "last_used": "2025-01-27T10:01:00Z",
      "success_rate": 0.98
    },
    "subtitle_generation": {
      "status": "active", 
      "features": ["standard", "karaoke", "timing_optimization"],
      "last_used": "2025-01-27T10:02:15Z",
      "success_rate": 0.95
    },
    "clip_extraction": {
      "status": "active",
      "algorithm": "content_analysis_v1",
      "last_used": "2025-01-27T10:03:45Z", 
      "success_rate": 0.87
    },
    "video_processing": {
      "status": "active",
      "supported_formats": ["mp4", "avi", "mov", "mkv"],
      "ffmpeg_version": "4.4.2",
      "last_used": "2025-01-27T10:00:30Z"
    }
  },
  "planned_systems": {
    "scene_detector": "planned_tier_1",
    "object_detector": "planned_tier_1",
    "motion_tracker": "planned_tier_1"
    // ... additional 45 systems
  }
}
```

## Error Handling

### Standard Error Response Format
```json
{
  "success": false,
  "error": {
    "code": "VIDEO_TOO_LARGE",
    "message": "Video file exceeds maximum size limit",
    "details": {
      "max_size": "10GB",
      "received_size": "12GB"
    }
  },
  "timestamp": "2025-01-27T10:00:00Z"
}
```

### Common Error Codes
- `VIDEO_TOO_LARGE`: File exceeds size limit
- `UNSUPPORTED_FORMAT`: Video format not supported
- `PROCESSING_FAILED`: AI processing encountered an error
- `VIDEO_NOT_FOUND`: Requested video does not exist
- `CLIP_NOT_FOUND`: Requested clip does not exist
- `TRANSCRIPTION_FAILED`: Speech-to-text processing failed
- `SYSTEM_OVERLOAD`: Too many concurrent processing jobs

## Rate Limiting

Current system operates without rate limiting for development. Production implementation will include:

- **Upload endpoints**: 10 requests/hour per IP
- **Processing endpoints**: 100 requests/hour per IP  
- **Download endpoints**: 1000 requests/hour per IP

## WebSocket API (Future)

Real-time updates for processing status will be available via WebSocket connection:

```javascript
// Future implementation
const ws = new WebSocket('ws://localhost:7777/ws');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  // Real-time processing updates
};
```

## Example Workflows

### Complete Video Processing Workflow
```bash
# 1. Upload video
curl -X POST -F "file=@video.mp4" http://localhost:7777/api/upload

# 2. Check processing status  
curl http://localhost:7777/api/processing/status/{job_id}

# 3. Get generated clips
curl http://localhost:7777/api/clips?video_id={video_id}

# 4. Download clip
curl -O http://localhost:7777/download/clips/{clip_id}.mp4

# 5. Download subtitles
curl -O http://localhost:7777/download/subtitles/{video_id}.srt
```

---

**Note**: This API reference reflects the current MVP implementation with 4 working AI systems. Additional endpoints and functionality will be added as the system scales to the complete 52-system architecture.