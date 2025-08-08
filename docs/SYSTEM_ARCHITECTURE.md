# Auriel AI System Architecture

## Overview

Auriel AI is a professional video intelligence platform built with a simplified, production-ready architecture that focuses on reliability and performance. The system processes videos through 4 core AI systems to extract viral-worthy clips, generate subtitles, and provide insights.

## High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB[Web Browser]
        MOBILE[Mobile App]
        API_CLIENT[API Client]
    end

    subgraph "Frontend Layer"
        NEXTJS[Next.js Frontend<br/>Port 3000]
        WEBUI[Built-in Web UI<br/>Port 7777]
    end

    subgraph "API Gateway"
        FASTAPI[FastAPI Server<br/>Port 7777]
        WS[WebSocket Handler]
        CORS[CORS Middleware]
    end

    subgraph "Business Logic"
        ORCHESTRATOR[AI Orchestrator<br/>SimplifiedAIOrchestrator]
        JOB_MANAGER[Job Manager]
        PROGRESS[Progress Tracker]
    end

    subgraph "AI Systems Layer"
        WHISPER[Whisper Transcription<br/>OpenAI Whisper Base]
        SUBTITLE[Subtitle Intelligence<br/>Karaoke Engine]
        CLIP_EXTRACT[Clip Extraction<br/>Segment Analysis]
        VIDEO_PROC[Video Processing<br/>FFmpeg Integration]
    end

    subgraph "Storage Layer"
        UPLOADS[Uploads Storage<br/>/storage/uploads/]
        CLIPS[Clips Storage<br/>/storage/clips/]
        SUBTITLES[Subtitles Storage<br/>/storage/subtitles/]
        CACHE[Model Cache<br/>Whisper Models]
    end

    subgraph "Infrastructure"
        FILESYSTEM[File System]
        GPU[GPU Acceleration<br/>Optional CUDA]
        FFMPEG[FFmpeg Binary]
    end

    %% Client connections
    WEB --> NEXTJS
    WEB --> WEBUI
    MOBILE --> FASTAPI
    API_CLIENT --> FASTAPI

    %% Frontend to API
    NEXTJS --> FASTAPI
    WEBUI --> FASTAPI

    %% API processing
    FASTAPI --> ORCHESTRATOR
    FASTAPI --> WS
    WS --> PROGRESS

    %% Business logic
    ORCHESTRATOR --> JOB_MANAGER
    JOB_MANAGER --> PROGRESS
    ORCHESTRATOR --> WHISPER
    ORCHESTRATOR --> SUBTITLE
    ORCHESTRATOR --> CLIP_EXTRACT
    ORCHESTRATOR --> VIDEO_PROC

    %% AI to storage
    WHISPER --> CACHE
    VIDEO_PROC --> CLIPS
    SUBTITLE --> SUBTITLES
    FASTAPI --> UPLOADS

    %% Infrastructure dependencies
    VIDEO_PROC --> FFMPEG
    WHISPER --> GPU
    UPLOADS --> FILESYSTEM
    CLIPS --> FILESYSTEM
    SUBTITLES --> FILESYSTEM
```

## System Components

### 1. Frontend Layer

#### Next.js Frontend (Port 3000)
- **Purpose**: Modern React-based user interface for development and advanced features
- **Technology**: Next.js 15, TypeScript, Tailwind CSS, shadcn/ui
- **Features**:
  - Drag-and-drop video upload
  - Real-time progress tracking
  - Clips gallery with streaming
  - Responsive design
  - WebSocket integration

**Key Files**:
```
frontend/
├── app/
│   ├── page.tsx              # Main dashboard
│   ├── upload/page.tsx       # Upload interface
│   └── clips/page.tsx        # Clips gallery
├── components/
│   ├── providers.tsx         # React providers
│   └── ui/                   # shadcn/ui components
└── hooks/
    ├── use-clips.ts          # Clips data fetching
    └── use-toast.ts          # Toast notifications
```

#### Built-in Web UI (Port 7777)
- **Purpose**: Embedded HTML interface served directly by FastAPI
- **Technology**: Vanilla HTML/CSS/JavaScript
- **Features**:
  - Self-contained upload interface
  - Real-time processing logs
  - Clips gallery with video player
  - No external dependencies

### 2. API Gateway Layer

#### FastAPI Server (Port 7777)
- **Purpose**: Main application server handling all requests
- **Technology**: FastAPI, Uvicorn, Python 3.8+
- **Features**:
  - RESTful API endpoints
  - WebSocket real-time updates
  - File upload handling
  - Video streaming with range support
  - CORS middleware for development

**Core Routes**:
```python
# Main server file: auriel_real_server.py

# Upload & Processing
POST /api/v1/storage/upload/direct
POST /api/v1/ai/analyze/{upload_id}
GET  /api/v1/ai/job/{job_id}

# Clips & Streaming
GET  /api/v1/clips
GET  /api/v1/clip/stream/{clip_id}
GET  /api/v1/video/stream/{upload_id}

# WebSocket endpoints
WS   /ws/processing-updates/{upload_id}
WS   /ws/upload-progress/{upload_id}
```

### 3. Business Logic Layer

#### AI Orchestrator
- **File**: `simplified_ai_orchestrator.py`
- **Purpose**: Coordinates all AI systems and manages processing pipeline
- **Pattern**: Singleton with lazy loading
- **Features**:
  - 4 working AI systems management
  - Progress callback system
  - Error handling and fallbacks
  - Resource optimization

**Core Methods**:
```python
class SimplifiedAIOrchestrator:
    async def process_video_with_progress(video_path, user_id, progress_callback)
    def get_system_status() -> Dict[str, Any]
    def health_check() -> Dict[str, Any]
    async def startup_sequence()
```

#### Job Manager
- **Purpose**: Tracks video processing jobs and their status
- **Storage**: In-memory (production should use Redis/Database)
- **Features**:
  - Job creation and tracking
  - Progress monitoring
  - WebSocket notification dispatch
  - Error state management

### 4. AI Systems Layer

All AI systems use real AI processing - no mocks or placeholders.

#### Whisper Transcription System
- **File**: `backend/core/shared_whisper_service.py`
- **Technology**: OpenAI Whisper
- **Pattern**: Singleton service
- **Features**:
  - Word-level timing accuracy
  - GPU acceleration with CPU fallback
  - Lazy loading for memory optimization
  - Multiple model sizes (tiny → large)

```python
class SharedWhisperService:
    def initialize(model_size="base", device=None)
    def transcribe(audio_path, **kwargs)
    def get_status() -> Dict[str, Any]
```

**Model Options**:
- `tiny`: 39MB, fastest, good quality
- `base`: 74MB, balanced performance (default)
- `small`: 244MB, higher accuracy
- `medium`: 769MB, better for complex audio
- `large`: 1550MB, highest accuracy

#### Subtitle Intelligence Engine
- **File**: `backend/agents/ai_ml/subtitle_intelligence/subtitle_intelligence_engine.py`
- **Purpose**: Generate karaoke-style subtitles optimized for social media
- **Features**:
  - 2-3 word chunks for readability
  - Yellow highlighting (#FFD700) for current word
  - SRT and ASS format output
  - Word-level timing synchronization

**Output Format**:
```srt
1
00:00:00,000 --> 00:00:02,500
Hello and welcome

2
00:00:02,500 --> 00:00:05,000
to this video
```

#### Clip Extraction System
- **Purpose**: Identify viral-worthy segments from video content
- **Algorithm**: Transcription-based segmentation analysis
- **Features**:
  - Confidence scoring (0.0 → 1.0)
  - Duration optimization for social platforms
  - Multiple clip types (viral, educational, highlights)
  - Segment boundary detection

**Clip Metadata**:
```json
{
  "clip_id": "clip_1",
  "start_time": 5.0,
  "end_time": 15.0,
  "duration": 10.0,
  "score": 0.92,
  "type": "viral",
  "reason": "Strong hook with engaging content"
}
```

#### Video Processing System
- **File**: `backend/core/video_processor.py`
- **Technology**: FFmpeg integration
- **Features**:
  - Multi-format support (MP4, AVI, MOV, MKV, WebM)
  - Quality preservation
  - Thumbnail generation
  - Clip rendering and export

### 5. Storage Layer

#### File System Organization
```
storage/
├── uploads/           # Original uploaded videos
│   └── timestamp_uploadid_filename.mp4
├── clips/             # Generated clips
│   ├── clipid_shorts.mp4
│   └── clipid.srt
├── subtitles/         # Subtitle files
│   ├── videoid.srt
│   └── videoid.ass
└── thumbnails/        # Video thumbnails
    └── videoid_thumb.jpg
```

**Storage Features**:
- **Organized Structure**: Automatic directory creation
- **Naming Convention**: Timestamp-based with unique IDs
- **Backward Compatibility**: Legacy `/clips/` directory support
- **File Validation**: Type checking and sanitization
- **Size Limits**: Configurable upload limits (default 10GB)

### 6. Infrastructure Layer

#### FFmpeg Integration
- **Purpose**: Video processing and format conversion
- **Requirements**: System-installed FFmpeg binary
- **Operations**:
  - Video format conversion
  - Clip extraction and rendering
  - Thumbnail generation
  - Audio extraction for transcription

#### GPU Acceleration
- **Optional**: CUDA-enabled GPU for Whisper acceleration
- **Fallback**: Automatic CPU mode if GPU unavailable
- **Benefits**: 3-5x performance improvement for transcription
- **Memory**: Requires 2-8GB VRAM depending on model size

## Data Flow Architecture

### Video Processing Pipeline

```mermaid
sequenceDiagram
    participant Client
    participant FastAPI
    participant Orchestrator
    participant Whisper
    participant SubtitleEngine
    participant ClipExtractor
    participant VideoProcessor
    participant Storage

    Client->>FastAPI: Upload video file
    FastAPI->>Storage: Save to /uploads/
    FastAPI-->>Client: Return upload_id

    Client->>FastAPI: Start analysis (upload_id)
    FastAPI->>Orchestrator: Create processing job
    Orchestrator-->>FastAPI: Return job_id
    FastAPI-->>Client: Job started

    Orchestrator->>Whisper: Transcribe audio
    Whisper-->>Orchestrator: Return segments with timing
    
    Orchestrator->>SubtitleEngine: Generate karaoke subtitles
    SubtitleEngine->>Storage: Save SRT/ASS files
    SubtitleEngine-->>Orchestrator: Subtitle metadata

    Orchestrator->>ClipExtractor: Identify viral segments
    ClipExtractor-->>Orchestrator: Return clip candidates

    Orchestrator->>VideoProcessor: Render video clips
    VideoProcessor->>Storage: Save clips to /clips/
    VideoProcessor-->>Orchestrator: Processing complete

    Orchestrator-->>FastAPI: Job completed
    FastAPI-->>Client: Processing finished (WebSocket)
```

### Real-time Communication

```mermaid
graph LR
    subgraph "Client Side"
        WEB_CLIENT[Web Client]
        WS_CLIENT[WebSocket Client]
    end

    subgraph "Server Side"
        WS_MANAGER[WebSocket Manager]
        PROGRESS_TRACKER[Progress Tracker]
        JOB_PROCESSOR[Job Processor]
    end

    WS_CLIENT --> WS_MANAGER
    JOB_PROCESSOR --> PROGRESS_TRACKER
    PROGRESS_TRACKER --> WS_MANAGER
    WS_MANAGER --> WS_CLIENT

    WS_CLIENT -.->|Connection Types| WS_MANAGER
    note1["/ws/processing-updates/{upload_id}"]
    note2["/ws/processing-updates/general"]
    note3["/ws/upload-progress/{upload_id}"]
```

## Security Architecture

### Input Validation
- **File Type Validation**: Whitelist of allowed video formats
- **File Size Limits**: Configurable maximum upload size
- **Path Sanitization**: Secure filename handling
- **Content Validation**: Basic file header checking

### API Security
- **CORS Configuration**: Development-friendly, production-ready
- **Request Validation**: Pydantic models for all endpoints
- **Error Handling**: No sensitive information exposure
- **Rate Limiting**: Planned for production deployment

### File Access Control
- **Organized Storage**: Predictable directory structure
- **Access Patterns**: Controlled file serving through API
- **Streaming Security**: Range request validation
- **Path Traversal Prevention**: Secure path resolution

## Performance Architecture

### Memory Management
- **Whisper Singleton**: Single model instance shared across requests
- **Lazy Loading**: Models loaded only when needed
- **Memory Cleanup**: Automatic cache clearing after processing
- **GPU Memory**: CUDA cache management for GPU acceleration

### Processing Optimization
- **Async Processing**: Non-blocking video processing
- **Progress Callbacks**: Real-time status updates
- **Error Recovery**: Fallback mechanisms for system failures
- **Resource Limits**: Configurable processing constraints

### Caching Strategy
- **Model Cache**: Whisper models cached in memory
- **File System Cache**: Organized storage for quick access
- **HTTP Caching**: Static assets and video streaming
- **WebSocket State**: Connection state management

## Scalability Considerations

### Current Architecture (Single Node)
- **Concurrent Uploads**: Multiple simultaneous uploads supported
- **Processing Queue**: In-memory job queue management
- **WebSocket Scaling**: Per-connection state tracking
- **Storage Scaling**: File system based storage

### Production Scaling Options
- **Database Integration**: PostgreSQL for job/metadata storage
- **Redis Queue**: Distributed job processing
- **Load Balancer**: Multiple server instances
- **CDN Integration**: Video streaming optimization
- **Microservices**: Service decomposition for larger scale

### Resource Requirements

**Development Environment**:
- **CPU**: 2-4 cores
- **Memory**: 4-8GB RAM
- **Storage**: 10-50GB
- **Network**: Local development

**Production Environment**:
- **CPU**: 8+ cores
- **Memory**: 16-32GB RAM
- **GPU**: Optional 4-8GB VRAM
- **Storage**: 500GB-2TB SSD
- **Network**: High bandwidth for video streaming

## Deployment Architecture

### Development Deployment
```bash
# Single command startup
python start_complete_system.py

# Or separate processes
python auriel_real_server.py &
cd frontend && npm run dev
```

### Production Deployment Options

#### Docker Deployment
```dockerfile
# Backend container
FROM python:3.9-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 7777
CMD ["python", "auriel_real_server.py"]

# Frontend container (optional)
FROM node:18-slim
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
EXPOSE 3000
CMD ["npm", "start"]
```

#### Process Management
```bash
# Using supervisor for production
[program:auriel-backend]
command=python auriel_real_server.py
directory=/path/to/auriel-ai
autostart=true
autorestart=true
user=auriel
```

## Monitoring and Observability

### Health Checks
- **System Health**: `/health` endpoint with detailed metrics
- **AI Systems Status**: `/api/v1/ai-systems/status` comprehensive status
- **Resource Monitoring**: Memory, disk, and processing metrics

### Logging Architecture
```python
# Structured logging with multiple outputs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),  # Console
        logging.FileHandler('auriel_real_server.log')  # File
    ]
)
```

### Performance Metrics
- **Processing Time**: Per-video and per-system timing
- **Success Rate**: Job completion statistics
- **Resource Usage**: CPU, memory, and GPU utilization
- **Throughput**: Videos processed per hour

## Error Handling and Recovery

### Error Categories
1. **Upload Errors**: File validation, size limits, format issues
2. **Processing Errors**: AI system failures, timeout issues
3. **Storage Errors**: Disk space, permission problems
4. **Network Errors**: WebSocket disconnections, client timeouts

### Recovery Strategies
- **Automatic Retry**: Failed jobs automatically retried
- **Fallback Systems**: CPU fallback for GPU failures
- **Graceful Degradation**: Partial results when possible
- **Error Notification**: Real-time error reporting via WebSocket

## Future Architecture Improvements

### Planned Enhancements
1. **Database Integration**: PostgreSQL for persistence
2. **Microservices**: Service decomposition for scaling
3. **API Authentication**: JWT-based security
4. **Advanced AI**: Additional intelligence systems
5. **Multi-tenant**: Support for multiple organizations

### Technology Roadmap
- **Queue System**: Redis/RabbitMQ for distributed processing  
- **Container Orchestration**: Kubernetes deployment
- **CDN Integration**: Global video streaming
- **Analytics**: Advanced usage and performance analytics
- **ML Pipeline**: Continuous model improvement

---

This architecture provides a solid foundation for professional video intelligence processing while maintaining simplicity and reliability. The system is designed to scale from development to production environments with minimal configuration changes.