# Auriel AI Team Onboarding Guide

## Welcome to Auriel AI! 🎬

This guide will help you get up to speed quickly with the Auriel AI platform - a professional video intelligence system that automatically extracts viral-worthy clips from videos using AI.

## Day 1: Environment Setup

### Prerequisites Checklist

Before diving in, ensure you have the following installed:

- [ ] **Python 3.8+** (3.9 recommended)
- [ ] **Node.js 16+** (for frontend development)  
- [ ] **Git** for version control
- [ ] **FFmpeg** for video processing
- [ ] **Code Editor** (VS Code recommended)
- [ ] **Terminal/Command Line** access

### Quick Environment Setup

#### 1. Clone Repository
```bash
# Clone the main repository
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# Verify repository structure
ls -la
# You should see: auriel_real_server.py, simplified_ai_orchestrator.py, requirements.txt
```

#### 2. Python Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Verify installation
python -c "import fastapi, uvicorn; print('✅ Core dependencies installed')"
```

#### 3. Frontend Setup (Optional)
```bash
# Navigate to frontend directory
cd frontend

# Install Node.js dependencies
npm install

# Build for production (optional)
npm run build

# Return to root directory
cd ..
```

#### 4. First Run Test
```bash
# Test the complete system
python auriel_real_server.py

# In another terminal, test health endpoint
curl http://localhost:7777/health

# If successful, you should see JSON response with "status": "healthy"
```

### Development Environment Setup

#### VS Code Extensions (Recommended)
```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.flake8", 
    "ms-python.black-formatter",
    "bradlc.vscode-tailwindcss",
    "esbenp.prettier-vscode",
    "ms-vscode.vscode-typescript-next"
  ]
}
```

#### Git Configuration
```bash
# Set up Git with your credentials
git config --global user.name "Your Name"
git config --global user.email "your.email@company.com"

# Set up Git hooks (optional)
cp .git-hooks/pre-commit .git/hooks/
chmod +x .git/hooks/pre-commit
```

## Day 2-3: System Architecture Understanding

### Core Components Overview

Auriel AI consists of 4 main layers:

1. **Frontend Layer** (Next.js + React)
2. **API Gateway** (FastAPI)
3. **AI Systems Layer** (4 core AI systems)
4. **Storage Layer** (Organized file system)

### Understanding the 4 AI Systems

#### 1. Whisper Transcription System
**Purpose**: Convert speech to text with word-level timing
**Key File**: `backend/core/shared_whisper_service.py`

```python
# Quick test of Whisper system
from backend.core.shared_whisper_service import get_shared_whisper_service

# Get service instance
whisper = get_shared_whisper_service()

# Check status
print(whisper.get_status())
```

#### 2. Subtitle Intelligence Engine  
**Purpose**: Generate karaoke-style subtitles optimized for social media
**Key File**: `backend/agents/ai_ml/subtitle_intelligence/subtitle_intelligence_engine.py`

**Features**:
- 2-3 word chunks for readability
- Yellow highlighting (#FFD700) for current word
- SRT and ASS format output

#### 3. Clip Extraction System
**Purpose**: Identify viral-worthy segments from video content
**Implementation**: Built into `simplified_ai_orchestrator.py`

**Algorithm**: Analyzes transcription segments for:
- Hook strength
- Engagement words
- Emotional intensity
- Information density

#### 4. Video Processing System
**Purpose**: Handle video operations (clip extraction, thumbnails, format conversion)
**Key File**: `backend/core/video_processor.py`

**Uses FFmpeg for**:
- Video format conversion
- Clip extraction and rendering
- Thumbnail generation
- Quality optimization

### Data Flow Understanding

```mermaid
graph LR
    A[Video Upload] --> B[Whisper Transcription]
    B --> C[Subtitle Generation]  
    C --> D[Clip Extraction]
    D --> E[Video Processing]
    E --> F[Clips Ready]
```

**Exercise**: Upload a test video and trace its path through the system:
```bash
# Start server
python auriel_real_server.py

# In browser, go to http://localhost:7777/upload
# Upload a short MP4 file and watch the processing logs
```

## Day 4-5: API Exploration

### Core API Endpoints

#### Upload and Processing
```bash
# 1. Upload a video
curl -X POST "http://localhost:7777/api/v1/storage/upload/direct" \
     -F "file=@test_video.mp4"

# Response includes upload_id - use this for next steps

# 2. Start AI analysis
curl -X POST "http://localhost:7777/api/v1/ai/analyze/UPLOAD_ID"

# Response includes job_id - use this to track progress

# 3. Check processing status
curl "http://localhost:7777/api/v1/ai/job/JOB_ID"

# 4. List generated clips
curl "http://localhost:7777/api/v1/clips"
```

#### System Status
```bash
# Basic health check
curl "http://localhost:7777/health"

# Detailed AI systems status  
curl "http://localhost:7777/api/v1/ai-systems/status"
```

### WebSocket API

Understanding real-time updates:

```javascript
// Connect to processing updates
const ws = new WebSocket('ws://localhost:7777/ws/processing-updates/UPLOAD_ID');

ws.onmessage = function(event) {
    const update = JSON.parse(event.data);
    console.log('Processing update:', update);
    // Update UI based on progress
};
```

**Exercise**: Use the interactive API docs at http://localhost:7777/docs to explore all endpoints.

## Week 2: Development Workflows

### Code Organization

#### Backend Structure
```
backend/
├── core/                    # Shared services
│   ├── shared_whisper_service.py
│   └── video_processor.py
├── agents/ai_ml/           # AI intelligence systems  
├── api/                    # API endpoints
├── integrations/           # External service integrations
└── services/              # Business logic services
```

#### Frontend Structure  
```
frontend/
├── app/                   # Next.js app router
│   ├── page.tsx          # Dashboard
│   ├── upload/page.tsx   # Upload interface
│   └── clips/page.tsx    # Clips gallery
├── components/           # Reusable UI components
├── hooks/               # Custom React hooks
└── lib/                 # Utilities and API clients
```

### Development Best Practices

#### Python Code Standards
```python
# Example: Proper function documentation
async def process_video_with_progress(
    self, 
    video_path: str, 
    user_id: str, 
    progress_callback: Optional[Callable] = None
) -> Dict[str, Any]:
    """
    Process video through all AI systems with progress tracking.
    
    Args:
        video_path: Path to video file
        user_id: User identifier for tracking
        progress_callback: Optional callback for progress updates
        
    Returns:
        Dict containing processing results and metadata
        
    Raises:
        ProcessingError: If video processing fails
        ValidationError: If video format is invalid
    """
    # Implementation here
```

#### Error Handling Patterns
```python
# Proper error handling with fallbacks
try:
    result = await ai_system.process(data)
except CUDAOutOfMemoryError:
    # Fallback to CPU processing
    result = await ai_system.process(data, device='cpu')
except ModelNotFoundError:
    # Fallback to smaller model
    result = await ai_system.process(data, model_size='tiny')
except Exception as e:
    logger.error(f"Processing failed: {e}")
    raise ProcessingError(f"AI processing failed: {str(e)}")
```

#### React Component Standards
```tsx
// Example: Well-structured React component
interface ClipCardProps {
  clip: Clip;
  onPlay?: (clip: Clip) => void;
  onDownload?: (clip: Clip) => void;
}

export function ClipCard({ clip, onPlay, onDownload }: ClipCardProps) {
  const [isLoading, setIsLoading] = useState(false);
  
  const handlePlay = useCallback(() => {
    onPlay?.(clip);
  }, [clip, onPlay]);
  
  return (
    <div className="clip-card">
      {/* Component implementation */}
    </div>
  );
}
```

### Testing Workflows

#### Running Tests
```bash
# Python tests
python -m pytest tests/ -v

# Frontend tests  
cd frontend && npm test

# Integration tests
python test_complete_pipeline.py
```

#### Writing Tests
```python
# Example: Unit test for AI system
import pytest
from backend.core.shared_whisper_service import SharedWhisperService

class TestWhisperService:
    def setup_method(self):
        self.whisper_service = SharedWhisperService()
        
    def test_service_initialization(self):
        """Test Whisper service initialization"""
        status = self.whisper_service.get_status()
        assert status['available'] is not None
        
    @pytest.mark.asyncio
    async def test_transcription_basic(self):
        """Test basic transcription functionality"""
        # Test with mock audio file
        result = await self.whisper_service.transcribe('test_audio.wav')
        assert result is not None
        assert 'segments' in result
```

## Week 3: Advanced Topics

### Performance Optimization

#### Memory Management
```python
# Monitor memory usage during development
import psutil
import os

def log_memory_usage(context=""):
    """Log current memory usage"""
    process = psutil.Process(os.getpid())
    memory_mb = process.memory_info().rss / 1024 / 1024
    print(f"Memory usage {context}: {memory_mb:.1f} MB")

# Use in development to identify memory leaks
log_memory_usage("before processing")
result = await process_video(video_path)
log_memory_usage("after processing")
```

#### Whisper Model Optimization
```python
# Different model sizes for different needs
WHISPER_CONFIGS = {
    'development': {'model_size': 'tiny', 'device': 'cpu'},
    'testing': {'model_size': 'base', 'device': 'auto'},
    'production': {'model_size': 'base', 'device': 'cuda'},
    'high_accuracy': {'model_size': 'large', 'device': 'cuda'}
}

# Use appropriate config
config = WHISPER_CONFIGS.get(environment, WHISPER_CONFIGS['development'])
whisper_service.initialize(**config)
```

### WebSocket Implementation

#### Backend WebSocket Handler
```python
# Example: Custom WebSocket message handler
class CustomWebSocketManager:
    def __init__(self):
        self.connections = {}
        
    async def handle_progress_update(self, job_id: str, progress_data: dict):
        """Send progress update to connected clients"""
        message = {
            'type': 'progress_update',
            'job_id': job_id,
            'data': progress_data,
            'timestamp': datetime.now().isoformat()
        }
        
        # Send to specific job subscribers
        if job_id in self.connections:
            for websocket in self.connections[job_id]:
                try:
                    await websocket.send_json(message)
                except ConnectionClosed:
                    # Handle disconnected clients
                    self.connections[job_id].remove(websocket)
```

#### Frontend WebSocket Hook
```typescript
// Example: Custom React hook for WebSocket
export function useProcessingUpdates(jobId: string) {
  const [progress, setProgress] = useState<ProcessingProgress | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    if (!jobId) return;
    
    const ws = new WebSocket(`ws://localhost:7777/ws/processing-updates/${jobId}`);
    
    ws.onmessage = (event) => {
      const update = JSON.parse(event.data);
      setProgress(update);
    };
    
    ws.onerror = (error) => {
      setError('WebSocket connection failed');
    };
    
    return () => ws.close();
  }, [jobId]);
  
  return { progress, error };
}
```

### Database Integration (Future)

Understanding the planned database architecture:

```sql
-- Example: Future database schema
CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_size BIGINT NOT NULL,
    duration FLOAT,
    uploaded_at TIMESTAMP DEFAULT NOW(),
    processed_at TIMESTAMP,
    status VARCHAR(50) DEFAULT 'uploaded'
);

CREATE TABLE clips (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id UUID REFERENCES videos(id),
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    duration FLOAT GENERATED ALWAYS AS (end_time - start_time) STORED,
    viral_score FLOAT,
    clip_type VARCHAR(50),
    file_path TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Week 4: Deployment and Operations

### Local Development Deployment

#### Environment Variables
```bash
# Create .env file for local development
cat > .env << EOF
# Development settings
ENVIRONMENT=development
WHISPER_MODEL_SIZE=base
WHISPER_DEVICE=auto
LOG_LEVEL=DEBUG
MAX_UPLOAD_SIZE=10737418240

# Storage settings
STORAGE_ROOT=./storage
TEMP_DIR=./temp

# Server settings
SERVER_HOST=0.0.0.0
SERVER_PORT=7777
FRONTEND_PORT=3000
EOF
```

#### Docker Development Setup
```dockerfile
# Dockerfile.dev - Development container
FROM python:3.9-slim

# Install system dependencies
RUN apt-get update && apt-get install -y ffmpeg git

# Set up working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy source code
COPY . .

# Development command
CMD ["python", "auriel_real_server.py"]
```

```yaml
# docker-compose.dev.yml - Development services
version: '3.8'
services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.dev
    volumes:
      - .:/app
      - ./storage:/app/storage
    ports:
      - "7777:7777"
    environment:
      - ENVIRONMENT=development
      - LOG_LEVEL=DEBUG
    
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    volumes:
      - ./frontend:/app
      - /app/node_modules
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:7777
```

### Production Deployment Basics

#### Process Management
```bash
# Using supervisor for production
sudo tee /etc/supervisor/conf.d/auriel.conf << EOF
[program:auriel-backend]
command=/opt/auriel-ai/venv/bin/python auriel_real_server.py
directory=/opt/auriel-ai
user=auriel
autostart=true
autorestart=true
startsecs=10
stdout_logfile=/var/log/auriel/backend.log
stderr_logfile=/var/log/auriel/backend_error.log
environment=PYTHONPATH="/opt/auriel-ai"
EOF

# Start service
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start auriel-backend
```

#### Health Monitoring Script
```bash
#!/bin/bash
# monitor.sh - Simple health monitoring for development

HEALTH_URL="http://localhost:7777/health"
LOG_FILE="./logs/monitor.log"

check_health() {
    if curl -f -s "$HEALTH_URL" >/dev/null; then
        echo "$(date): Service healthy" >> "$LOG_FILE"
    else
        echo "$(date): Service unhealthy - check logs" >> "$LOG_FILE"
        # Restart during development
        pkill -f "auriel_real_server.py"
        sleep 2
        python auriel_real_server.py &
    fi
}

check_health
```

## Ongoing Learning Resources

### Documentation Navigation

#### Essential Reading Order
1. **[README.md](../README.md)** - Project overview and quick start
2. **[API_REFERENCE.md](./API_REFERENCE.md)** - Complete API documentation  
3. **[SYSTEM_ARCHITECTURE.md](./SYSTEM_ARCHITECTURE.md)** - System design and components
4. **[AI_SYSTEMS_GUIDE.md](./AI_SYSTEMS_GUIDE.md)** - AI systems implementation details
5. **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Production deployment procedures
6. **[OPERATIONS_GUIDE.md](./OPERATIONS_GUIDE.md)** - Monitoring and maintenance

#### Code Deep Dives
```bash
# Key files to understand in order:
1. auriel_real_server.py              # Main server and API endpoints
2. simplified_ai_orchestrator.py      # AI systems orchestration
3. backend/core/shared_whisper_service.py  # Whisper integration
4. frontend/app/page.tsx              # Main dashboard component
5. frontend/hooks/use-clips.ts        # Clips data management
```

### Development Tools

#### Debugging Tools
```python
# Add to development environment
import logging
import pdb

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Use debugger
def debug_processing(video_path):
    pdb.set_trace()  # Breakpoint here
    result = process_video(video_path)
    return result
```

#### Performance Profiling
```python
# Profile video processing performance
import cProfile
import pstats

def profile_video_processing():
    profiler = cProfile.Profile()
    profiler.enable()
    
    # Your processing code here
    result = process_video("test_video.mp4")
    
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(10)  # Top 10 functions
```

### Common Gotchas and Solutions

#### Issue: Whisper Model Loading Fails
```python
# Solution: Check CUDA availability and fallback
def safe_whisper_init():
    try:
        # Try GPU first
        whisper.initialize("base", "cuda")
    except Exception as e:
        print(f"GPU initialization failed: {e}")
        # Fallback to CPU
        whisper.initialize("base", "cpu")
```

#### Issue: Frontend Can't Connect to Backend
```javascript
// Check API base URL configuration
const API_BASE_URL = process.env.NODE_ENV === 'development' 
    ? 'http://localhost:7777' 
    : 'https://api.yourproductiondomain.com';
```

#### Issue: FFmpeg Not Found
```bash
# Verify FFmpeg installation
which ffmpeg
ffmpeg -version

# On macOS, install with Homebrew
brew install ffmpeg

# On Ubuntu/Debian
sudo apt install ffmpeg
```

### Team Communication

#### Code Review Checklist
- [ ] Code follows Python/TypeScript style guidelines
- [ ] Functions are properly documented
- [ ] Error handling is implemented
- [ ] Tests are included for new features
- [ ] Performance impact is considered
- [ ] Security implications are reviewed

#### Git Workflow
```bash
# Standard development workflow
git checkout main
git pull origin main
git checkout -b feature/your-feature-name

# Make your changes
git add .
git commit -m "feat: add description of your feature"
git push origin feature/your-feature-name

# Create pull request for review
```

## Quick Reference

### Common Commands
```bash
# Start development server
python auriel_real_server.py

# Run tests
python -m pytest tests/ -v

# Check system health
curl http://localhost:7777/health

# View real-time logs
tail -f auriel_real_server.log

# Kill server process
pkill -f "auriel_real_server.py"

# Clean storage (development)
rm -rf storage/uploads/* storage/clips/*
```

### Environment Variables Reference
| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_MODEL_SIZE` | base | Whisper model size (tiny/base/small/medium/large) |
| `WHISPER_DEVICE` | auto | Processing device (auto/cpu/cuda) |
| `LOG_LEVEL` | INFO | Logging level (DEBUG/INFO/WARNING/ERROR) |
| `MAX_UPLOAD_SIZE` | 10GB | Maximum video upload size |
| `SERVER_PORT` | 7777 | Backend server port |

### Support Resources

- **Team Chat**: [Your team communication platform]
- **Issue Tracking**: [GitHub Issues/Jira]
- **Code Repository**: [GitHub/GitLab URL]
- **Deployment Docs**: [Internal deployment docs]
- **API Documentation**: http://localhost:7777/docs (when server is running)

---

**Welcome to the team! 🚀**

This guide should get you productive quickly. Don't hesitate to ask questions - we're here to help you succeed with Auriel AI!