# Auriel AI Web Interface

## Overview

The web interface provides a browser-based UI for uploading videos and viewing generated viral clips. It's built with FastAPI serving HTML templates and includes a comprehensive dashboard for video processing.

## Quick Start

### 1. Test the Setup
```bash
python test_web_interface.py
```

### 2. Install Dependencies (if needed)
```bash
pip install fastapi uvicorn jinja2 aiofiles python-multipart httpx
```

### 3. Start the Server
```bash
cd backend/api
python main.py
```

### 4. Access the Interface
- **Main Upload Interface**: http://localhost:8000/upload
- **Dashboard**: http://localhost:8000/dashboard  
- **Web Interface**: http://localhost:8000/web
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Features

### Upload Page
- **Drag & Drop Upload**: Drag video files directly to the upload area
- **File Selection**: Click to browse and select video files
- **Supported Formats**: MP4, AVI, MOV, MKV, WMV, FLV, WebM
- **Progress Tracking**: Real-time upload and processing progress
- **File Size Limit**: Up to 10GB per file

### Processing Dashboard
- **System Health**: Live status of database, GPU, AI models, and learning systems
- **Processing Status**: Real-time updates on video analysis progress
- **Multiple Tabs**: Upload, Pattern Library, Settings, Batch Processing

### Generated Clips View
- **Viral Score**: AI-calculated viral potential for each clip
- **Platform Optimization**: Scores for TikTok, YouTube Shorts, Instagram Reels
- **Detected Patterns**: AI-identified viral patterns in each clip
- **Viral Phrases**: Key phrases that drive engagement
- **Download Buttons**: Direct download of generated clips

### Pattern Library
- **Browse Patterns**: View all viral patterns in the database
- **Search & Filter**: Find patterns by type (engagement, emotion, visual, audio)
- **Success Rates**: See performance metrics for each pattern
- **Usage Statistics**: Track how often patterns are used

### Settings Panel
- **Processing Options**: GPU acceleration, quality settings
- **Platform Preferences**: Select target platforms for optimization
- **Learning System**: Configure auto-learning and model updates

## API Integration

The web interface uses these API endpoints:

### Upload & Storage
- `POST /api/v1/storage/upload/direct` - Direct file upload
- `GET /api/v1/storage/upload/{upload_id}/processing` - Processing status

### Clips & Results  
- `GET /api/v1/clips/{job_id}` - Retrieve generated clips
- `GET /api/v1/export/clips/{job_id}/{clip_id}` - Download specific clip

### System
- `GET /health` - System health status
- `GET /docs` - API documentation

## File Structure

```
backend/
├── api/
│   ├── main.py                 # FastAPI app with web routes
│   ├── endpoints/
│   │   ├── supabase_upload.py  # Upload handling
│   │   ├── clips_retrieval.py  # Clips API
│   │   └── export_clips.py     # Download functionality
│   └── websocket_server.py     # Real-time updates
├── gui/
│   └── templates/
│       └── index.html          # Main web interface
```

## Current Status

✅ **Working Features:**
- Web interface serves at multiple URLs
- Upload form with drag & drop
- Real-time processing status
- Demo clips display
- System health dashboard
- Pattern library browser
- Settings configuration

🔄 **In Development:**
- Full AI processing pipeline integration
- Real clip generation and download
- WebSocket real-time updates
- Progress tracking system

## Troubleshooting

### Import Errors
If you see import errors, make sure you're running from the project root:
```bash
cd /path/to/auriel-ai-mvp
python backend/api/main.py
```

### Port Already in Use
If port 8000 is busy, you can specify a different port:
```bash
python backend/api/main.py --port 8001
```

### Templates Not Found
Ensure the templates directory exists:
```bash
ls -la backend/gui/templates/index.html
```

## Next Steps

1. **Complete AI Integration**: Connect with the full AI processing pipeline
2. **Add Video Player**: Embed video players for generated clips
3. **Real-time Updates**: Implement WebSocket updates for live progress
4. **User Authentication**: Add login/signup functionality
5. **Batch Processing**: Enable multiple file uploads
6. **Export Options**: Add platform-specific export formats

## Demo Mode

The current interface includes demo data to showcase functionality:
- Sample viral scores and patterns
- Mock processing progress
- Example clips with viral analysis
- Demo health metrics

This allows you to see the full interface even while the AI systems are being integrated.