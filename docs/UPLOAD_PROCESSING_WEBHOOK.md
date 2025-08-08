# Upload to Processing Webhook Integration

This document describes the webhook mechanism that connects the Supabase storage upload system to the AI orchestrator for automatic video processing.

## Overview

When a video upload completes, the system automatically:
1. Triggers a webhook to the AI orchestrator
2. Creates a processing job with the uploaded video
3. Tracks the job progress in the database
4. Returns results when processing completes

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Supabase       │     │  Upload API      │     │ AI Orchestrator │
│  Storage        │────▶│  (Port 8000)     │────▶│ (Port 8002)     │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                               │                           │
                               ▼                           ▼
                        ┌──────────────────┐     ┌─────────────────┐
                        │  Processing      │     │  52 AI Systems  │
                        │  Jobs Table      │     │  Processing     │
                        └──────────────────┘     └─────────────────┘
```

## API Endpoints

### Upload Endpoints (Port 8000)

#### Initialize Upload
```http
POST /api/v1/storage/upload/init
{
    "filename": "video.mp4",
    "file_size": 10485760,
    "content_type": "video/mp4",
    "user_id": "user123",
    "target_platform": "tiktok",
    "target_duration": 30.0,
    "metadata": {}
}
```

#### Complete Upload
```http
POST /api/v1/storage/upload/complete/{upload_id}
```
This endpoint triggers the webhook to start processing.

#### Get Processing Status
```http
GET /api/v1/storage/upload/{upload_id}/processing
```
Returns:
```json
{
    "upload_id": "upload_abc123",
    "job_id": "job_xyz789",
    "processing_status": "analysis",
    "processing_progress": 45.0,
    "results_available": false
}
```

### AI Orchestrator Endpoints (Port 8002)

#### Health Check
```http
GET /health
```

#### Process Video
```http
POST /process
{
    "video_id": "upload_123",
    "video_url": "http://...",
    "user_id": "user123",
    "target_platform": "tiktok",
    "target_duration": 30.0,
    "processing_options": {}
}
```

#### Get Job Status
```http
GET /jobs/{job_id}
```

#### Get Job Results
```http
GET /jobs/{job_id}/results
```

## Database Schema

The `processing_jobs` table tracks all processing jobs:

```sql
CREATE TABLE processing_jobs (
    id UUID PRIMARY KEY,
    upload_id VARCHAR(255) UNIQUE,
    job_id VARCHAR(255) UNIQUE,
    user_id VARCHAR(255),
    storage_path TEXT,
    status VARCHAR(50),
    stage VARCHAR(50),
    progress FLOAT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    completed_at TIMESTAMP,
    metadata JSONB,
    results JSONB,
    error_message TEXT,
    processing_time_seconds FLOAT
);
```

## Webhook Flow

1. **Upload Completion**
   - User completes video upload via chunked upload or direct upload
   - Upload API marks upload as complete

2. **Webhook Trigger**
   - `trigger_video_processing()` function is called
   - Downloads video URL from Supabase storage
   - Calls AI orchestrator API with video details

3. **Job Creation**
   - AI orchestrator creates a processing job
   - Job ID is returned and stored with upload record
   - Database record created in `processing_jobs` table

4. **Processing**
   - AI orchestrator processes video through 52 AI systems
   - Progress updates are written to database
   - Stages: intake → analysis → clip_selection → optimization → completed

5. **Results**
   - Final results stored in database
   - Available via `/jobs/{job_id}/results` endpoint
   - User can download processed clips

## Error Handling

- If AI orchestrator is unavailable, upload status is set to `processing_failed`
- Errors are logged and stored in the upload session
- Database tracks all failures with error messages
- Retry mechanism can be implemented for failed jobs

## Configuration

Environment variables needed:
```bash
# Supabase
SUPABASE_URL=http://localhost:54321
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-key

# AI Orchestrator
AI_ORCHESTRATOR_URL=http://localhost:8002
```

## Testing

Run the test script to verify the integration:
```bash
python test_upload_webhook.py
```

This will:
1. Check AI orchestrator health
2. Initialize an upload session
3. Complete the upload (triggering webhook)
4. Monitor processing progress
5. Verify job completion

## Monitoring

Track webhook performance via:
- Upload session status tracking
- Processing job progress monitoring
- Database queries for job statistics
- AI orchestrator health checks

## Security

- All endpoints require authentication (JWT tokens)
- Row Level Security (RLS) ensures users only see their own jobs
- Service role has full access for system operations
- CORS configured for allowed origins only