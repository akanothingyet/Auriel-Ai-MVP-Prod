# Video Processing API Endpoints

Complete documentation for video processing endpoints in the Auriel AI system.

## Overview

The Video Processing API provides comprehensive video analysis through all 52 AI intelligence systems. This includes intake analysis, face/emotion detection, clip selection, and platform optimization.

## Base URL

```
https://api.auriel.ai/v1/video
```

## Authentication

All endpoints require Bearer token authentication:

```http
Authorization: Bearer YOUR_API_TOKEN
```

## Endpoints

### 1. Process Video (Full Pipeline)

**Endpoint:** `POST /process/full-pipeline`

**Description:** Process a video through the complete AI pipeline including all 52 intelligence systems.

**Request:**
```http
POST /api/v1/video/process/full-pipeline
Content-Type: multipart/form-data
Authorization: Bearer YOUR_TOKEN

video_file: (binary file)
target_platform: "tiktok" | "youtube_shorts" | "instagram_reels" | "youtube" | "twitter"
target_duration: 30
processing_options: '{"quality":"high","speed":"normal"}'
```

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_file | File | Yes | Video file to process (max 2GB) |
| target_platform | String | No | Target platform for optimization |
| target_duration | Number | No | Target clip duration in seconds |
| processing_options | JSON String | No | Additional processing options |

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

**Example cURL:**
```bash
curl -X POST https://api.auriel.ai/v1/video/process/full-pipeline \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: multipart/form-data" \
  -F "video_file=@your-video.mp4" \
  -F "target_platform=tiktok" \
  -F "target_duration=15" \
  -F 'processing_options={"quality":"high","speed":"normal"}'
```

### 2. Get Job Status

**Endpoint:** `GET /status/{job_id}`

**Description:** Monitor the real-time status of a video processing job.

**Request:**
```http
GET /api/v1/video/status/{job_id}
Authorization: Bearer YOUR_TOKEN
```

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| job_id | UUID | Yes | Job ID returned from processing endpoint |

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

**Status Values:**
- `initializing` - Job is being set up
- `intake` - Video intake and analysis
- `face_emotion` - Face and emotion detection
- `clip_selection` - AI clip selection process
- `finalizing` - Final processing and optimization
- `completed` - Processing finished successfully
- `failed` - Processing failed with error

### 3. Get Processing Results

**Endpoint:** `GET /results/{job_id}`

**Description:** Retrieve complete analysis results once processing is finished.

**Request:**
```http
GET /api/v1/video/results/{job_id}
Authorization: Bearer YOUR_TOKEN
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
        "detected_scenes": 12,
        "quality_score": 0.89
      },
      "face_emotion_analysis": {
        "faces_detected": 3,
        "primary_emotions": ["joy", "surprise", "excitement"],
        "emotion_timeline": [
          {
            "timestamp": 15.2,
            "emotion": "joy",
            "confidence": 0.92,
            "face_count": 2
          }
        ],
        "emotional_peaks": [23.1, 45.6, 78.9]
      },
      "clip_selection": {
        "total_clips_analyzed": 24,
        "selected_clips": [
          {
            "clip_id": "clip_001",
            "start_time": 15.3,
            "end_time": 30.8,
            "duration": 15.5,
            "viral_score": 0.92,
            "hook_strength": 0.95,
            "engagement_prediction": 0.87,
            "platform_fit": {
              "tiktok": 0.98,
              "instagram_reels": 0.89,
              "youtube_shorts": 0.85
            },
            "key_features": [
              "Strong opening hook",
              "Emotional peak at 18s",
              "Clear call-to-action"
            ]
          }
        ]
      },
      "final_recommendations": {
        "best_clips": ["clip_001", "clip_003", "clip_007"],
        "optimization_suggestions": [
          "Add trending music to clip_001 for TikTok",
          "Consider text overlay for context in clip_003",
          "Crop to 9:16 aspect ratio for mobile optimization"
        ],
        "platform_specific_tips": {
          "tiktok": "Use trending hashtags: #viral #fyp #trending",
          "instagram": "Post during peak hours (7-9 PM EST)",
          "youtube": "Include compelling thumbnail with text overlay"
        }
      }
    },
    "summary": {
      "total_clips_found": 8,
      "viral_potential_score": 0.87,
      "confidence_score": 0.91,
      "platform_optimized": true,
      "processing_method": "full_ai_pipeline",
      "ai_systems_used": 52
    }
  }
}
```

### 4. Quick Intake Analysis

**Endpoint:** `POST /analyze/intake`

**Description:** Run only intake analysis for faster preliminary results without full processing.

**Request:**
```http
POST /api/v1/video/analyze/intake
Content-Type: multipart/form-data
Authorization: Bearer YOUR_TOKEN

video_file: (binary file)
```

**Response:**
```json
{
  "success": true,
  "message": "Intake analysis completed",
  "data": {
    "video_id": "video_123",
    "analysis": {
      "duration": 120.5,
      "resolution": "1920x1080",
      "fps": 30,
      "filesize": "45MB",
      "codec": "h264",
      "audio_codec": "aac",
      "bitrate": "5000kbps",
      "aspect_ratio": "16:9",
      "color_profile": "sRGB"
    },
    "quality_metrics": {
      "overall_score": 0.85,
      "video_quality": 0.89,
      "audio_quality": 0.82,
      "stability": 0.91,
      "lighting": 0.78
    },
    "processing_recommendations": [
      "Video quality is excellent for processing",
      "Consider audio enhancement for better results",
      "Optimal length for clip extraction"
    ],
    "estimated_clip_potential": {
      "high_potential_segments": 6,
      "medium_potential_segments": 12,
      "processing_time_estimate": "15-20 minutes"
    }
  }
}
```

### 5. Get System Status

**Endpoint:** `GET /system/status`

**Description:** Check AI system health and processing capabilities.

**Request:**
```http
GET /api/v1/video/system/status
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "success": true,
  "data": {
    "system_status": {
      "overall_health": "healthy",
      "active_systems": 52,
      "processing_capacity": "85%",
      "queue_length": 12,
      "average_processing_time": "18 minutes"
    },
    "health_check": {
      "ai_orchestrator": "online",
      "clip_selector": "online",
      "face_emotion_analyzer": "online",
      "visual_learning_system": "online",
      "database": "online",
      "storage": "online"
    },
    "capabilities": {
      "max_video_size": "2GB",
      "supported_formats": ["mp4", "mov", "avi", "mkv"],
      "supported_codecs": ["h264", "h265", "vp9"],
      "max_concurrent_jobs": 10,
      "ai_systems_available": 52
    },
    "performance_metrics": {
      "jobs_processed_today": 156,
      "average_success_rate": "98.2%",
      "average_clip_quality": 0.89,
      "system_uptime": "99.7%"
    }
  }
}
```

### 6. List Active Jobs

**Endpoint:** `GET /jobs/active`

**Description:** Get all active processing jobs for the authenticated user.

**Request:**
```http
GET /api/v1/video/jobs/active
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "success": true,
  "data": {
    "active_jobs": [
      {
        "job_id": "123e4567-e89b-12d3-a456-426614174000",
        "video_id": "video_user123_1234567890",
        "status": "processing",
        "progress": 65,
        "created_at": "2024-01-27T10:30:00Z",
        "current_stage": "clip_selection",
        "estimated_completion": "2024-01-27T11:00:00Z"
      }
    ],
    "total_active": 1,
    "queue_position": 2,
    "estimated_wait_time": "5 minutes"
  }
}
```

### 7. Cancel Processing Job

**Endpoint:** `DELETE /jobs/{job_id}/cancel`

**Description:** Cancel an active video processing job.

**Request:**
```http
DELETE /api/v1/video/jobs/{job_id}/cancel
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "success": true,
  "message": "Job cancelled successfully",
  "data": {
    "job_id": "123e4567-e89b-12d3-a456-426614174000",
    "status": "cancelled",
    "cancelled_at": "2024-01-27T10:45:00Z",
    "refund_issued": true
  }
}
```

## WebSocket Support

For real-time processing updates, connect to the WebSocket endpoint returned in the initial processing response:

```javascript
const ws = new WebSocket('wss://api.auriel.ai/v1/video/ws/YOUR_JOB_ID');

ws.onopen = () => {
  console.log('Connected to processing updates');
};

ws.onmessage = (event) => {
  const update = JSON.parse(event.data);
  console.log(`Progress: ${update.progress}% - ${update.stage}`);
  
  if (update.type === 'clip_found') {
    console.log('New clip discovered:', update.clip);
  }
  
  if (update.type === 'processing_complete') {
    console.log('Processing finished!', update.results);
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};
```

## Error Codes

| Code | Description |
|------|-------------|
| `VIDEO_TOO_LARGE` | Video file exceeds 2GB limit |
| `UNSUPPORTED_FORMAT` | Video format not supported |
| `PROCESSING_FAILED` | AI processing encountered an error |
| `JOB_NOT_FOUND` | Job ID does not exist |
| `INSUFFICIENT_CREDITS` | Account lacks processing credits |
| `QUEUE_FULL` | Processing queue is at capacity |

## Rate Limits

- **Standard Tier:** 10 videos per hour
- **Professional Tier:** 50 videos per hour  
- **Enterprise Tier:** Custom limits

## Best Practices

1. **Pre-validate videos** using the intake analysis endpoint
2. **Use WebSocket connections** for real-time updates instead of polling
3. **Implement exponential backoff** for retry logic
4. **Cache results** to avoid reprocessing identical content
5. **Monitor processing credits** to avoid interruptions
6. **Use appropriate target_platform** for optimal results

## Code Examples

### Python Example
```python
import requests
import websocket
import json

class AurielVideoProcessor:
    def __init__(self, api_token):
        self.api_token = api_token
        self.base_url = "https://api.auriel.ai/v1/video"
        
    def process_video(self, video_path, platform="tiktok", duration=30):
        """Process video through full AI pipeline"""
        with open(video_path, 'rb') as f:
            response = requests.post(
                f"{self.base_url}/process/full-pipeline",
                headers={"Authorization": f"Bearer {self.api_token}"},
                files={"video_file": f},
                data={
                    "target_platform": platform,
                    "target_duration": duration
                }
            )
        return response.json()
    
    def get_job_status(self, job_id):
        """Check processing status"""
        response = requests.get(
            f"{self.base_url}/status/{job_id}",
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()
    
    def get_results(self, job_id):
        """Get processing results"""
        response = requests.get(
            f"{self.base_url}/results/{job_id}",
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()

# Usage
processor = AurielVideoProcessor("your-api-token")

# Start processing
result = processor.process_video("video.mp4", "tiktok", 15)
job_id = result["data"]["job_id"]

# Check status
status = processor.get_job_status(job_id)
print(f"Status: {status['data']['status']}")

# Get results when complete
if status["data"]["results_ready"]:
    results = processor.get_results(job_id)
    clips = results["data"]["results"]["clip_selection"]["selected_clips"]
    print(f"Found {len(clips)} viral clips!")
```

### Node.js Example
```javascript
const axios = require('axios');
const WebSocket = require('ws');
const FormData = require('form-data');
const fs = require('fs');

class AurielVideoProcessor {
  constructor(apiToken) {
    this.apiToken = apiToken;
    this.baseUrl = 'https://api.auriel.ai/v1/video';
  }

  async processVideo(videoPath, platform = 'tiktok', duration = 30) {
    const form = new FormData();
    form.append('video_file', fs.createReadStream(videoPath));
    form.append('target_platform', platform);
    form.append('target_duration', duration);

    const response = await axios.post(`${this.baseUrl}/process/full-pipeline`, form, {
      headers: {
        'Authorization': `Bearer ${this.apiToken}`,
        ...form.getHeaders()
      }
    });
    return response.data;
  }

  async getJobStatus(jobId) {
    const response = await axios.get(`${this.baseUrl}/status/${jobId}`, {
      headers: { 'Authorization': `Bearer ${this.apiToken}` }
    });
    return response.data;
  }

  subscribeToUpdates(jobId, callback) {
    const ws = new WebSocket(`wss://api.auriel.ai/v1/video/ws/${jobId}`);
    
    ws.on('message', (data) => {
      const update = JSON.parse(data);
      callback(update);
    });

    return ws;
  }
}

// Usage
const processor = new AurielVideoProcessor('your-api-token');

async function processVideoExample() {
  try {
    // Start processing
    const result = await processor.processVideo('video.mp4', 'tiktok', 15);
    const jobId = result.data.job_id;
    
    // Subscribe to real-time updates
    const ws = processor.subscribeToUpdates(jobId, (update) => {
      console.log(`Progress: ${update.progress}% - ${update.stage}`);
      
      if (update.type === 'processing_complete') {
        console.log('Processing complete!');
        ws.close();
      }
    });
    
  } catch (error) {
    console.error('Processing failed:', error.response?.data || error.message);
  }
}

processVideoExample();
```

## Support

For additional help with video processing endpoints:

- **Documentation:** [https://docs.auriel.ai/video-processing](https://docs.auriel.ai/video-processing)
- **API Status:** [https://status.auriel.ai](https://status.auriel.ai)
- **Support Email:** [video-api@auriel.ai](mailto:video-api@auriel.ai)
- **Discord Community:** [https://discord.gg/auriel-ai](https://discord.gg/auriel-ai)