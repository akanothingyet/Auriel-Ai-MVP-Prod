# Auriel AI Developer Guide

**Target Audience:** Developers joining the Auriel AI team  
**System Version:** MVP with 4 Working AI Systems  
**Getting Started Time:** 30 minutes to first video processing

## Quick Start

### Prerequisites Setup (5 minutes)
```bash
# 1. Clone the repository
git clone https://github.com/auriel-ai/auriel-ai-mvp.git
cd auriel-ai-mvp

# 2. Install Python dependencies
pip install -r config/requirements/requirements.txt

# 3. Install AI dependencies
pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cu118
pip install openai-whisper

# 4. Install FFmpeg (essential for video processing)
# Ubuntu/Debian:
sudo apt install ffmpeg
# macOS:
brew install ffmpeg
# Windows: Download from https://ffmpeg.org/
```

### Start Development Server (2 minutes)
```bash
# Start the backend API server
python src/backend/main.py

# Server starts on http://localhost:7777
# API documentation: http://localhost:7777/docs
# Health check: http://localhost:7777/health
```

### Test Video Processing (5 minutes)
```bash
# Upload a test video
curl -X POST -F "file=@test_video.mp4" http://localhost:7777/api/upload

# Check processing status
curl http://localhost:7777/api/processing/status/{job_id}

# View generated clips
curl http://localhost:7777/api/clips
```

## Development Environment Setup

### IDE Configuration

#### VS Code Setup
```json
// .vscode/settings.json
{
    "python.defaultInterpreterPath": "./venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "python.sortImports.args": ["--profile", "black"],
    "files.associations": {
        "*.py": "python"
    },
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": ["tests/"]
}
```

#### Recommended Extensions
- Python (Microsoft)
- Pylance (Microsoft) 
- Black Formatter (Microsoft)
- REST Client (humao.rest-client)
- Docker (Microsoft)

### Environment Variables
```bash
# Create development environment file
cp .env.example .env.development

# Essential variables for development
export AURIEL_ENV=development
export API_PORT=7777
export LOG_LEVEL=debug
export WHISPER_MODEL=base
export WHISPER_DEVICE=cuda  # or cpu
export STORAGE_PATH=./storage
```

### Development Dependencies
```bash
# Install development tools
pip install black pylint pytest pytest-asyncio httpx

# Install optional dependencies for enhanced development
pip install jupyter notebook ipython
pip install tensorboard  # For AI model monitoring
pip install locust       # For load testing
```

## Project Architecture

### Directory Structure
```
auriel-ai-mvp/
├── backend/                    # Backend application
│   ├── api/                   # FastAPI application
│   │   ├── main.py           # Main API server
│   │   └── endpoints/        # API endpoint definitions
│   ├── core/                 # Core services
│   │   ├── shared_whisper_service.py  # Whisper transcription
│   │   └── video_processor.py         # Video processing
│   ├── agents/               # AI agent implementations
│   │   └── ai_ml/           # AI/ML specific agents
│   └── services/            # Business logic services
├── frontend/                 # Next.js frontend (optional)
├── storage/                  # File storage
│   ├── uploads/             # Original video files
│   ├── clips/               # Generated clips
│   └── subtitles/           # Subtitle files
├── tests/                   # Test files
├── docs/                    # Documentation
└── scripts/                 # Utility scripts
```

### Core Components

#### 1. API Server (`backend/api/main.py`)
```python
# Main FastAPI application
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Auriel AI API",
    description="Video Intelligence Processing API",
    version="1.0.0"
)

# CORS configuration for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "ai_systems": {"total": 4}}
```

#### 2. Whisper Service (`backend/core/shared_whisper_service.py`)
```python
# Singleton service for Whisper transcription
class SharedWhisperService:
    _instance = None
    
    def __new__(cls):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_model(self, model_size="base", device="cuda"):
        """Load Whisper model with specified configuration"""
        self.model = whisper.load_model(model_size, device=device)
        self.is_loaded = True
    
    def transcribe_file(self, file_path, **kwargs):
        """Transcribe audio file and return segments"""
        if not self.is_loaded:
            self.load_model()
        
        result = self.model.transcribe(file_path, **kwargs)
        return result
```

## Development Workflows

### Adding a New AI System

#### Step 1: Create System Module
```python
# backend/agents/ai_ml/new_system/detector.py
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class NewSystemDetector:
    """New AI system for specific analysis"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.is_initialized = False
    
    def initialize(self):
        """Initialize the system (load models, etc.)"""
        try:
            # Load required models or initialize components
            self.is_initialized = True
            logger.info("New system initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize new system: {e}")
            raise
    
    def analyze(self, input_data: Any) -> Dict[str, Any]:
        """Main analysis function"""
        if not self.is_initialized:
            self.initialize()
        
        # Perform analysis
        result = {
            "analysis_type": "new_system",
            "confidence": 0.85,
            "results": {},
            "metadata": {
                "processing_time": 1.2,
                "model_version": "1.0"
            }
        }
        
        return result
```

#### Step 2: Add API Endpoint
```python
# backend/api/endpoints/new_system_api.py
from fastapi import APIRouter, HTTPException
from backend.agents.ai_ml.new_system.detector import NewSystemDetector

router = APIRouter(prefix="/api/new-system", tags=["New System"])
detector = NewSystemDetector()

@router.post("/analyze")
async def analyze_with_new_system(video_id: str):
    """Analyze video with new AI system"""
    try:
        # Get video data
        video_path = get_video_path(video_id)
        
        # Run analysis
        result = detector.analyze(video_path)
        
        return {
            "success": True,
            "video_id": video_id,
            "analysis": result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

#### Step 3: Integration Testing
```python
# tests/test_new_system.py
import pytest
from backend.agents.ai_ml.new_system.detector import NewSystemDetector

@pytest.fixture
def detector():
    return NewSystemDetector()

def test_system_initialization(detector):
    """Test system initializes correctly"""
    detector.initialize()
    assert detector.is_initialized is True

def test_analysis_functionality(detector):
    """Test analysis returns expected format"""
    result = detector.analyze("test_input")
    
    assert "analysis_type" in result
    assert "confidence" in result
    assert "results" in result
    assert result["confidence"] >= 0.0
    assert result["confidence"] <= 1.0

@pytest.mark.asyncio
async def test_api_endpoint():
    """Test API endpoint integration"""
    from httpx import AsyncClient
    from backend.api.main import app
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/new-system/analyze", 
                                   json={"video_id": "test-id"})
        assert response.status_code == 200
        assert "success" in response.json()
```

### Frontend Integration

#### React Component Example
```jsx
// frontend/components/VideoProcessor.jsx
import { useState } from 'react';

export default function VideoProcessor() {
    const [file, setFile] = useState(null);
    const [processing, setProcessing] = useState(false);
    const [results, setResults] = useState(null);

    const handleUpload = async () => {
        if (!file) return;

        setProcessing(true);
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('http://localhost:7777/api/upload', {
                method: 'POST',
                body: formData,
            });

            const data = await response.json();
            if (data.success) {
                // Poll for results
                pollForResults(data.upload_id);
            }
        } catch (error) {
            console.error('Upload failed:', error);
        } finally {
            setProcessing(false);
        }
    };

    const pollForResults = async (uploadId) => {
        const interval = setInterval(async () => {
            try {
                const response = await fetch(`http://localhost:7777/api/clips?video_id=${uploadId}`);
                const data = await response.json();
                
                if (data.clips && data.clips.length > 0) {
                    setResults(data);
                    clearInterval(interval);
                }
            } catch (error) {
                console.error('Polling error:', error);
                clearInterval(interval);
            }
        }, 2000);
    };

    return (
        <div className="video-processor">
            <input 
                type="file" 
                accept="video/*" 
                onChange={(e) => setFile(e.target.files[0])}
            />
            <button onClick={handleUpload} disabled={!file || processing}>
                {processing ? 'Processing...' : 'Upload Video'}
            </button>
            
            {results && (
                <div className="results">
                    <h3>Generated Clips:</h3>
                    {results.clips.map(clip => (
                        <div key={clip.id} className="clip-item">
                            <h4>{clip.title}</h4>
                            <p>Score: {clip.score}</p>
                            <video controls src={clip.file_path} width="300" />
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
```

## Testing Strategy

### Unit Testing
```python
# tests/test_whisper_service.py
import pytest
from backend.core.shared_whisper_service import SharedWhisperService

def test_whisper_singleton():
    """Test Whisper service maintains singleton pattern"""
    service1 = SharedWhisperService()
    service2 = SharedWhisperService()
    assert service1 is service2

def test_transcription_output_format():
    """Test transcription returns expected format"""
    service = SharedWhisperService()
    # Using a known test audio file
    result = service.transcribe_file("tests/fixtures/test_audio.wav")
    
    assert "text" in result
    assert "segments" in result
    assert isinstance(result["segments"], list)
    
    if result["segments"]:
        segment = result["segments"][0]
        assert "start" in segment
        assert "end" in segment
        assert "text" in segment
```

### Integration Testing
```python
# tests/test_complete_workflow.py
import pytest
import asyncio
from httpx import AsyncClient
from backend.api.main import app

@pytest.mark.asyncio
async def test_complete_video_processing():
    """Test end-to-end video processing workflow"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        
        # Upload video
        with open("tests/fixtures/test_video.mp4", "rb") as video_file:
            response = await client.post(
                "/api/upload",
                files={"file": video_file}
            )
        
        assert response.status_code == 200
        upload_data = response.json()
        video_id = upload_data["upload_id"]
        
        # Wait for processing (with timeout)
        for _ in range(30):  # 30 second timeout
            response = await client.get(f"/api/videos/{video_id}")
            video_data = response.json()
            
            if video_data["status"] == "completed":
                break
            await asyncio.sleep(1)
        
        assert video_data["status"] == "completed"
        
        # Check clips were generated
        response = await client.get(f"/api/clips?video_id={video_id}")
        clips_data = response.json()
        
        assert len(clips_data["clips"]) > 0
        assert clips_data["clips"][0]["viral_score"] > 0
```

### Performance Testing
```python
# tests/test_performance.py
import time
import pytest
from backend.core.shared_whisper_service import SharedWhisperService

def test_whisper_performance():
    """Test Whisper transcription performance"""
    service = SharedWhisperService()
    
    start_time = time.time()
    result = service.transcribe_file("tests/fixtures/60_second_audio.wav")
    processing_time = time.time() - start_time
    
    # Should process faster than real-time on base model
    assert processing_time < 60  # Less than audio length
    assert len(result["text"]) > 0
    
    # Test accuracy with known text
    expected_words = ["hello", "world", "test"]
    transcribed_text = result["text"].lower()
    
    accuracy = sum(1 for word in expected_words if word in transcribed_text)
    accuracy_rate = accuracy / len(expected_words)
    
    assert accuracy_rate > 0.8  # 80% word accuracy
```

## Debugging & Troubleshooting

### Logging Configuration
```python
# backend/core/logging_config.py
import logging
import sys
from datetime import datetime

def setup_logging(log_level="INFO"):
    """Configure application logging"""
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    # File handler
    file_handler = logging.FileHandler(
        f'logs/auriel_{datetime.now().strftime("%Y%m%d")}.log'
    )
    file_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Specific logger configurations
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("ffmpeg").setLevel(logging.ERROR)
```

### Debug Mode Setup
```python
# Run API in debug mode
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=7777,
        reload=True,  # Auto-reload on code changes
        debug=True,   # Enable debug mode
        log_level="debug"
    )
```

### Common Issues & Solutions

#### CUDA Out of Memory
```python
# Reduce Whisper model size
whisper_service.load_model(model_size="small", device="cuda")

# Or switch to CPU
whisper_service.load_model(model_size="base", device="cpu")

# Monitor GPU memory
import torch
print(f"GPU Memory: {torch.cuda.memory_allocated()}")
```

#### FFmpeg Errors
```python
# Check FFmpeg installation
import subprocess
result = subprocess.run(["ffmpeg", "-version"], capture_output=True)
print(result.stdout.decode())

# Fallback processing without GPU acceleration
ffmpeg_cmd = ["ffmpeg", "-i", input_file, "-c:v", "libx264", output_file]
```

#### File Upload Issues
```python
# Check file permissions
import os
upload_dir = "./storage/uploads"
if not os.path.exists(upload_dir):
    os.makedirs(upload_dir, mode=0o755)

# Validate file size before processing
MAX_FILE_SIZE = 10 * 1024 * 1024 * 1024  # 10GB
if os.path.getsize(file_path) > MAX_FILE_SIZE:
    raise ValueError(f"File too large: {file_path}")
```

## Code Style & Standards

### Python Code Style
```python
# Follow Black formatting standards
# Install: pip install black
# Format: black backend/

# Type hints for better code documentation
from typing import List, Dict, Optional, Union

def process_video(
    video_path: str, 
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Union[str, int, float]]:
    """Process video with type hints"""
    pass

# Docstring standards (Google style)
def analyze_content(segments: List[Dict]) -> float:
    """Analyze content segments for viral potential.
    
    Args:
        segments: List of transcription segments with timing info
        
    Returns:
        Viral score between 0.0 and 1.0
        
    Raises:
        ValueError: If segments are empty or invalid
    """
    pass
```

### Error Handling Standards
```python
# Custom exceptions for better error handling
class AurielError(Exception):
    """Base exception for Auriel AI"""
    pass

class VideoProcessingError(AurielError):
    """Raised when video processing fails"""
    pass

class AISystemError(AurielError):
    """Raised when AI system fails"""
    pass

# Use proper exception handling
try:
    result = whisper_service.transcribe_file(audio_path)
except Exception as e:
    logger.error(f"Transcription failed: {e}")
    raise AISystemError(f"Whisper transcription failed: {e}")
```

## Performance Optimization

### Async/Await Best Practices
```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Use async for I/O operations
async def process_multiple_videos(video_paths: List[str]):
    """Process multiple videos concurrently"""
    tasks = [process_single_video(path) for path in video_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results

# Use thread pool for CPU-intensive tasks
async def transcribe_with_thread_pool(audio_path: str):
    """Run CPU-intensive transcription in thread pool"""
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        result = await loop.run_in_executor(
            executor, 
            whisper_service.transcribe_file, 
            audio_path
        )
    return result
```

### Memory Management
```python
# Clear models when not in use
def cleanup_resources():
    """Clean up memory when processing complete"""
    whisper_service.unload_model()
    torch.cuda.empty_cache() if torch.cuda.is_available() else None

# Use context managers for resource management
from contextlib import contextmanager

@contextmanager
def whisper_context(model_size="base"):
    """Context manager for Whisper service"""
    service = SharedWhisperService()
    service.load_model(model_size)
    try:
        yield service
    finally:
        service.unload_model()

# Usage
with whisper_context("small") as whisper:
    result = whisper.transcribe_file(audio_path)
```

## Contribution Guidelines

### Pull Request Process
1. **Create Feature Branch**: `git checkout -b feature/new-ai-system`
2. **Write Tests**: Add comprehensive tests for new functionality
3. **Update Documentation**: Update relevant documentation files
4. **Run Quality Checks**: Ensure code passes linting and formatting
5. **Submit PR**: Include clear description of changes

### Code Review Checklist
- [ ] Code follows project style guidelines
- [ ] All tests pass (unit and integration)
- [ ] Documentation updated
- [ ] Performance impact considered
- [ ] Error handling implemented
- [ ] Logging added for debugging
- [ ] Security implications reviewed

### Development Scripts
```bash
# Run all tests
pytest tests/ -v

# Code formatting
black backend/ tests/
isort backend/ tests/

# Type checking
mypy backend/

# Performance profiling
python -m cProfile -o profile.stats backend/api/main.py

# Load testing
locust -f tests/load_test.py --host=http://localhost:7777
```

This developer guide provides everything needed to start contributing to Auriel AI effectively. The focus is on practical examples, clear workflows, and best practices that enable rapid development while maintaining code quality.