# Auriel AI Client Setup Guide

## Overview

This guide explains how to set up and use the Auriel AI client library that connects the frontend to all backend services.

## Architecture

```
Frontend (Next.js) 
    ↓
@/lib/auriel-client.ts
    ↓
┌─────────────────┬──────────────────┬─────────────────┐
│ Supabase        │ WebSocket Server │ AI Server       │
│ Edge Functions  │ (Port 3004)      │ (Port 8000)     │
│ (Port 54321)    │                  │                 │
└─────────────────┴──────────────────┴─────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
# Root directory (for WebSocket server)
npm install

# Frontend directory
cd auriel-ai-dashboard-v0-ui-dev
npm install
```

### 2. Start All Services

```bash
# From root directory
./start-auriel-services.sh
```

This will start:
- Supabase (http://localhost:54321)
- WebSocket Server (ws://localhost:3004)
- AI Processing Server (http://localhost:8000)
- Frontend (http://localhost:3000)

### 3. Environment Variables

Create `.env.local` in the frontend directory:

```env
NEXT_PUBLIC_SUPABASE_URL=http://localhost:54321
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0
NEXT_PUBLIC_AI_SERVER_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:3004
```

## Client Library Usage

### Import the Client

```typescript
import { videoService, aiSystemManager, exportService, collaborationService } from '@/lib/auriel-client'
```

### Upload Videos

```typescript
// Single file upload (small files)
const video = await videoService.uploadVideo(file, userId, (progress) => {
  console.log(`Upload progress: ${progress}%`)
})

// The upload will automatically:
// 1. Use chunked upload for files > 100MB
// 2. Send real-time progress updates via WebSocket
// 3. Start AI processing after upload
```

### Monitor Processing

```typescript
// Subscribe to real-time updates
const unsubscribe = videoService.subscribeToUpdates((data) => {
  switch(data.type) {
    case 'upload_progress':
      console.log(`Upload ${data.uploadId}: ${data.progress}%`)
      break
    case 'ai_analysis':
      console.log(`AI Analysis: ${data.analysis}`)
      break
    case 'processing_update':
      console.log(`Processing ${data.stage}: ${data.progress}%`)
      break
  }
})

// Get processing status
const status = await videoService.getProcessingStatus(jobId)
console.log(`Current stage: ${status.currentStage}`)
console.log(`Progress: ${status.progress}%`)
```

### Get Video Clips

```typescript
// Get AI-generated clips
const clips = await videoService.getClips(videoId)

// Export clips for specific platforms
const exportId = await exportService.createExportJob(clips, {
  platform: 'tiktok',
  quality: 'high',
  watermark: true
})
```

### AI System Management

```typescript
// Get all AI systems status
const systems = await aiSystemManager.getSystems()

// Enable/disable specific systems
await aiSystemManager.toggleSystem('viral_intelligence', true)

// Get system analytics
const analytics = await aiSystemManager.getAnalytics()
```

## API Endpoints

### Video Upload
- `POST /api/upload/single` - Single file upload
- `POST /api/upload/initialize` - Initialize chunked upload
- `POST /api/upload/chunk/:uploadId` - Upload chunk
- `GET /api/upload/:uploadId/status` - Get upload status

### Video Processing
- `POST /api/process/video` - Start video processing
- `GET /api/jobs/:jobId/status` - Get job status
- `GET /api/jobs/:jobId/results` - Get processing results

### Edge Functions (Supabase)
- `/functions/v1/process-video` - Process video through AI
- `/functions/v1/clip-generator` - Generate clips
- `/functions/v1/export-manager` - Export clips
- `/functions/v1/ai-model-registry` - AI system management

### WebSocket Events
- `upload_progress` - Upload progress updates
- `ai_analysis` - AI analysis results
- `processing_update` - Processing stage updates
- `collaboration:<videoId>` - Team collaboration events

## Video Processing Flow

1. **Upload Phase**
   - File validation
   - Chunked upload for large files
   - Real-time progress tracking

2. **AI Processing Phase**
   - Intake analysis (20%)
   - Clip selection (50%)
   - Platform optimization (80%)
   - Complete (100%)

3. **Export Phase**
   - Platform-specific formatting
   - Quality optimization
   - Download/publish

## Troubleshooting

### Port Conflicts
If you see port conflicts, the startup script will automatically kill existing processes.

### WebSocket Connection Issues
- Ensure WebSocket server is running on port 3004
- Check browser console for connection errors
- Verify CORS settings in WebSocket server

### AI Server Issues
- Check AI server logs: `tail -f video_processing_server.log`
- Ensure Python dependencies are installed: `pip install -r requirements.txt`
- Verify FFmpeg is installed: `ffmpeg -version`

### Supabase Issues
- Check Supabase status: `supabase status`
- Reset database: `supabase db reset`
- View logs: `supabase logs`

## Development

### Run Individual Services

```bash
# WebSocket server only
npm run websocket:start

# AI server only
python video_processing_server.py

# Frontend only
cd auriel-ai-dashboard-v0-ui-dev
npm run dev

# Supabase only
supabase start
```

### Testing

```bash
# Test video upload
python simple_upload_test.py

# Test WebSocket connection
node test-websocket-connection.js

# Test Edge Functions
supabase functions serve
```

## Production Deployment

1. Update environment variables for production URLs
2. Deploy Edge Functions: `supabase functions deploy`
3. Deploy AI server with proper scaling
4. Use production WebSocket server (consider Socket.io for better reliability)
5. Enable HTTPS/WSS for secure connections

## Support

For issues or questions:
1. Check the logs in each service
2. Review the API documentation at http://localhost:8000/docs
3. Check Supabase dashboard at http://localhost:54321