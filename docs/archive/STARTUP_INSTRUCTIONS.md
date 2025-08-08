# Auriel AI - Complete Startup Instructions

## Prerequisites

Before starting, ensure you have:
- Python 3.8 or higher installed
- FFmpeg installed and in PATH (for video processing)
- Git installed
- At least 8GB RAM (16GB recommended)
- 10GB free disk space

## Quick Start (Windows CMD)

### Option 1: Simple Backend Server Only

```cmd
# Navigate to the project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# Install Python dependencies if not already done
pip install -r requirements.txt

# Start the enhanced server with real subtitle processing
python auriel_real_server.py
```

The server will start on `http://localhost:8000`
- Upload page: `http://localhost:8000/upload`
- Clips gallery: `http://localhost:8000/clips`
- API docs: `http://localhost:8000/docs`

### Option 2: Full System with Docker (Recommended)

```cmd
# Navigate to the project directory
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"

# Start all services with Docker Compose
docker-compose up -d

# Wait for services to be healthy (about 2-3 minutes)
docker-compose ps

# Then start the AI server
python auriel_real_server.py
```

### Option 3: Development Mode with Frontend

```cmd
# Terminal 1 - Backend Server
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
python auriel_real_server.py

# Terminal 2 - Frontend (in a new CMD window)
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\frontend"
npm install  # Only needed first time
npm run dev
```

Frontend will be available at `http://localhost:3000`

## What's Fixed

✅ **Real Subtitle Processing**: The subtitle AI now uses real Whisper transcription instead of mock data
✅ **Subtitle Burning**: Subtitles are properly burned into video clips with correct timing
✅ **Word-Level Highlighting**: The subtitle system supports word-by-word yellow highlighting
✅ **Integration**: The AI orchestrator properly connects to the real transcription engine

## Verifying Everything Works

1. **Check Server Health**:
   ```
   curl http://localhost:8000/health
   ```

2. **Test Video Upload**:
   - Go to `http://localhost:8000/upload`
   - Upload a video file
   - Click "Analyze with 52 AI Systems"
   - Watch the real-time progress logs

3. **Verify Subtitles**:
   - After processing completes, go to `http://localhost:8000/clips`
   - Play the generated clips
   - You should see real subtitles from your video (not mock text)

4. **Test Subtitle Pipeline**:
   ```cmd
   python test_subtitle_pipeline.py
   ```

## Troubleshooting

### If Whisper model download fails:
```cmd
# Pre-download Whisper model
python -c "import whisper; whisper.load_model('base')"
```

### If FFmpeg is not found:
1. Download FFmpeg from https://ffmpeg.org/download.html
2. Extract to a folder (e.g., `C:\ffmpeg`)
3. Add to PATH: `C:\ffmpeg\bin`
4. Restart CMD

### If port 8000 is already in use:
```cmd
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual number)
taskkill /PID [PID] /F
```

### If you see import errors:
```cmd
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## Environment Variables (Optional)

Create a `.env` file for custom configuration:
```
# Whisper model size (tiny, base, small, medium, large)
WHISPER_MODEL=base

# Max file upload size (in MB)
MAX_UPLOAD_SIZE=500

# Enable GPU acceleration (if available)
USE_GPU=true

# Redis URL (if using external Redis)
REDIS_URL=redis://localhost:6379
```

## Production Deployment

For production deployment:
1. Use a proper database instead of in-memory storage
2. Set up Redis for caching
3. Configure proper authentication
4. Use HTTPS with SSL certificates
5. Set up monitoring and logging
6. Use a process manager like PM2 or systemd

## API Testing

You can test the API directly:

```cmd
# Upload a video
curl -X POST "http://localhost:8000/api/v1/storage/upload/direct" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_video.mp4"

# Start AI analysis (replace UPLOAD_ID)
curl -X POST "http://localhost:8000/api/v1/ai/analyze/UPLOAD_ID" \
  -H "accept: application/json"

# Check job status (replace JOB_ID)
curl -X GET "http://localhost:8000/api/v1/ai/job/JOB_ID" \
  -H "accept: application/json"
```

## Next Steps

1. Upload and process your videos
2. The system will now generate real subtitles from your video content
3. Clips will have properly synchronized subtitles burned in
4. The subtitle overlay system supports word-by-word highlighting

Enjoy using Auriel AI with real subtitle processing! 🎉