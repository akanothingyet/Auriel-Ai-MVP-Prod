# Development Guide

Complete guide for developing with and contributing to Auriel AI.

## Development Environment Setup

### Prerequisites
- **Python**: 3.11 or higher
- **Node.js**: 20 or higher  
- **Docker**: Docker Desktop 4.15+
- **Git**: Latest version
- **FFmpeg**: Latest version
- **IDE**: VS Code recommended with extensions

### Quick Development Setup

```bash
# 1. Clone the repository
git clone https://github.com/your-org/auriel-ai-mvp.git
cd auriel-ai-mvp

# 2. Install dependencies
npm install
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env with your configuration

# 4. Start development services
npm run dev
```

### Manual Setup

#### 1. Install Dependencies
```bash
# Root dependencies (monorepo)
npm install

# Python dependencies  
pip install -r requirements.txt

# Install FFmpeg
brew install ffmpeg  # macOS
sudo apt install ffmpeg  # Linux
# Windows: Download from ffmpeg.org
```

#### 2. Environment Configuration
Create `.env` file in root:
```env
# Development Configuration
NODE_ENV=development
API_PORT=7777
FRONTEND_PORT=3000
DIRECTUS_PORT=8055

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=auriel_ai_dev
POSTGRES_USER=auriel_dev
POSTGRES_PASSWORD=dev_password

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=dev_redis

# AI Services
WHISPER_MODEL=base
ENABLE_GPU=true
AI_PROCESSING_TIMEOUT=300

# Storage
UPLOAD_DIR=./storage/uploads
CLIPS_DIR=./storage/clips
TEMP_DIR=./storage/temp

# API Keys (for development)
OPENAI_API_KEY=sk-your-dev-key
ANTHROPIC_API_KEY=sk-ant-your-dev-key
```

#### 3. Start Development Services

**All Services (Recommended)**
```bash
npm run dev
```

**Individual Services**
```bash
# Frontend only (Next.js)
npm run dev:frontend

# Backend API only
npm run dev:backend  

# AI services only
npm run dev:ai

# Directus CMS only
npm run dev:directus
```

## Project Architecture

### Monorepo Structure
```
auriel-ai-mvp/
├── apps/
│   ├── frontend/          # Next.js application
│   ├── backend/           # FastAPI server
│   ├── ai-services/       # AI orchestrator
│   └── directus/          # CMS configuration
├── packages/
│   ├── shared/            # Shared types & utilities
│   ├── ui-components/     # React component library
│   └── api-client/        # API client library
├── infrastructure/
│   ├── docker/            # Docker configurations
│   └── scripts/           # Build & deploy scripts
├── docs/                  # Documentation
└── tests/                 # Test suites
```

### Core Components

#### Frontend (Next.js 15)
- **Location**: `apps/frontend/`
- **Port**: 3000
- **Features**: Video upload, clip management, team collaboration
- **Tech Stack**: Next.js, Tailwind CSS, shadcn/ui, TypeScript

#### Backend API (FastAPI)
- **Location**: `apps/backend/`
- **Port**: 7777
- **Features**: Video processing, AI coordination, file management
- **Tech Stack**: FastAPI, SQLAlchemy, Pydantic, Python 3.11+

#### AI Services
- **Location**: `apps/ai-services/`
- **Features**: 52 AI systems for video analysis and clip generation
- **Systems**: Whisper, computer vision, viral prediction, content optimization

#### Directus CMS
- **Location**: `apps/directus/`
- **Port**: 8055
- **Features**: Content management, visual editor, user management
- **Database**: PostgreSQL with Redis caching

## Development Workflow

### 1. Feature Development

#### Create Feature Branch
```bash
git checkout -b feature/video-processing-enhancement
```

#### Development Process
1. **Write Tests First** (TDD approach)
2. **Implement Feature** 
3. **Update Documentation**
4. **Test Thoroughly**
5. **Submit Pull Request**

#### Code Quality Standards
```bash
# Linting & Formatting
npm run lint
npm run format

# Type Checking
npm run type-check

# Testing
npm run test
npm run test:e2e

# Build Check
npm run build
```

### 2. AI System Development

#### Adding New AI Systems

**1. Create AI System Class**
```python
# apps/ai-services/systems/my_new_system.py
from .base import BaseAISystem

class MyNewAISystem(BaseAISystem):
    def __init__(self):
        self.name = "My New System"
        self.version = "1.0.0"
        
    async def analyze(self, video_data):
        """Analyze video and return insights"""
        # Implementation here
        return {
            "confidence": 0.95,
            "insights": {...}
        }
```

**2. Register System**
```python
# apps/ai-services/registry.py
from .systems.my_new_system import MyNewAISystem

AI_SYSTEMS = [
    # ... existing systems
    MyNewAISystem(),
]
```

**3. Add Tests**
```python
# tests/ai_systems/test_my_new_system.py
import pytest
from apps.ai_services.systems.my_new_system import MyNewAISystem

@pytest.mark.asyncio
async def test_my_new_system():
    system = MyNewAISystem()
    result = await system.analyze(test_video_data)
    assert result["confidence"] > 0.8
```

### 3. API Development

#### Adding New Endpoints

**1. Define Pydantic Models**
```python
# apps/backend/models/video.py
from pydantic import BaseModel
from typing import Optional

class VideoProcessRequest(BaseModel):
    video_url: str
    processing_options: Optional[dict] = {}
```

**2. Create API Route**
```python
# apps/backend/routes/videos.py
from fastapi import APIRouter
from ..models.video import VideoProcessRequest

router = APIRouter(prefix="/api/v1/videos")

@router.post("/process")
async def process_video(request: VideoProcessRequest):
    """Process video and generate clips"""
    # Implementation
    return {"status": "processing", "job_id": "..."}
```

**3. Add to Main App**
```python
# apps/backend/main.py
from .routes.videos import router as video_router

app.include_router(video_router)
```

### 4. Frontend Development

#### Component Development
```tsx
// apps/frontend/components/VideoUpload.tsx
import { useState } from 'react'
import { useToast } from '@/hooks/use-toast'

export function VideoUpload() {
  const [uploading, setUploading] = useState(false)
  const { toast } = useToast()

  const handleUpload = async (file: File) => {
    setUploading(true)
    try {
      const response = await uploadVideo(file)
      toast({ title: "Video uploaded successfully" })
    } catch (error) {
      toast({ title: "Upload failed", variant: "destructive" })
    } finally {
      setUploading(false)
    }
  }

  return (
    // Component JSX
  )
}
```

#### Page Development
```tsx
// apps/frontend/app/videos/page.tsx
import { VideoUpload } from '@/components/VideoUpload'
import { VideoList } from '@/components/VideoList'

export default function VideosPage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">Videos</h1>
      <VideoUpload />
      <VideoList />
    </div>
  )
}
```

## Testing

### Running Tests

```bash
# All tests
npm run test

# Frontend tests
npm run test:frontend

# Backend tests  
npm run test:backend

# AI system tests
npm run test:ai

# End-to-end tests
npm run test:e2e

# Watch mode (development)
npm run test:watch
```

### Writing Tests

#### Frontend Tests (Jest + React Testing Library)
```tsx
// apps/frontend/__tests__/VideoUpload.test.tsx
import { render, screen, fireEvent } from '@testing-library/react'
import { VideoUpload } from '../components/VideoUpload'

describe('VideoUpload', () => {
  it('should upload video successfully', async () => {
    render(<VideoUpload />)
    
    const fileInput = screen.getByLabelText(/upload video/i)
    const testFile = new File(['video'], 'test.mp4', { type: 'video/mp4' })
    
    fireEvent.change(fileInput, { target: { files: [testFile] } })
    
    // Assert expected behavior
    expect(screen.getByText(/uploading/i)).toBeInTheDocument()
  })
})
```

#### Backend Tests (pytest)
```python
# apps/backend/tests/test_video_processing.py
import pytest
from fastapi.testclient import TestClient
from ..main import app

client = TestClient(app)

def test_process_video():
    response = client.post(
        "/api/v1/videos/process",
        json={"video_url": "https://example.com/test.mp4"}
    )
    assert response.status_code == 200
    assert "job_id" in response.json()
```

## Video Processing Workflow

### Understanding the Pipeline

1. **Upload** → Video file uploaded via API or web interface
2. **Validation** → File format, size, duration checks  
3. **AI Analysis** → 52 AI systems analyze the video
4. **Clip Selection** → AI identifies viral-worthy segments
5. **Processing** → Generate clips with platform optimization
6. **Export** → Clips available for download/publishing

### Processing a Video Programmatically

```python
# Example: Process video via Python API
import requests

# Upload video
with open('my_video.mp4', 'rb') as f:
    response = requests.post(
        'http://localhost:7777/api/v1/videos/upload',
        files={'video': f}
    )
    
video_id = response.json()['video_id']

# Start processing
requests.post(f'http://localhost:7777/api/v1/videos/{video_id}/process')

# Check status
status_response = requests.get(f'http://localhost:7777/api/v1/videos/{video_id}/status')
print(status_response.json())
```

### Custom Processing Options

```python
# Advanced processing options
processing_options = {
    "clip_duration": {"min": 15, "max": 60},
    "viral_threshold": 0.7,
    "platforms": ["tiktok", "youtube_shorts", "instagram_reels"],
    "custom_prompts": ["funny moments", "educational content"],
    "audio_enhancement": True,
    "subtitle_generation": True
}

requests.post(
    f'http://localhost:7777/api/v1/videos/{video_id}/process',
    json={"options": processing_options}
)
```

## Database Development

### Schema Management

#### Migrations
```bash
# Create new migration
npx directus database migrate:make add_video_metadata

# Run migrations
npx directus database migrate:latest

# Rollback migration
npx directus database migrate:down
```

#### Custom Collections
```javascript
// directus/collections/viral_scores.js
export default {
  collection: 'viral_scores',
  fields: [
    {
      field: 'id',
      type: 'integer',
      meta: { primary_key: true, auto_increment: true }
    },
    {
      field: 'video_id',
      type: 'uuid',
      meta: { required: true }
    },
    {
      field: 'score',
      type: 'float',
      meta: { required: true }
    }
  ]
}
```

## Team Workflows

### Branch Strategy
- **main** - Production-ready code
- **develop** - Integration branch  
- **feature/\*** - Feature development
- **hotfix/\*** - Critical fixes
- **release/\*** - Release preparation

### Code Review Process
1. Create feature branch from `develop`
2. Develop feature with tests
3. Create pull request to `develop`
4. Code review and approval required
5. Automated tests must pass
6. Merge to `develop`

### Release Process
1. Create release branch from `develop`
2. Final testing and bug fixes
3. Update version and changelog
4. Merge to `main` and tag release
5. Deploy to production
6. Merge back to `develop`

## API Integration

### Authentication
```typescript
// API client with authentication
const apiClient = new AurielAPIClient({
  baseURL: 'http://localhost:7777',
  apiKey: process.env.AURIEL_API_KEY
})

// Upload and process video
const video = await apiClient.videos.upload(fileBuffer)
const processing = await apiClient.videos.process(video.id)
```

### WebSocket Integration
```typescript
// Real-time updates
const ws = new WebSocket('ws://localhost:3001')

ws.on('processing_update', (data) => {
  console.log(`Video ${data.video_id}: ${data.status}`)
})

ws.on('clip_generated', (data) => {
  console.log(`New clip generated: ${data.clip_id}`)
})
```

## Performance Optimization

### Development Tips

#### Frontend Performance
- Use React.memo for expensive components
- Implement virtualization for large video lists
- Optimize images with Next.js Image component
- Use dynamic imports for code splitting

#### Backend Performance  
- Use async/await for I/O operations
- Implement caching with Redis
- Use database indexing appropriately
- Profile with FastAPI profiling middleware

#### AI Performance
- Batch process multiple videos when possible
- Use GPU acceleration when available  
- Implement model caching
- Optimize model loading

## Debugging

### Frontend Debugging
```bash
# Debug build issues
npm run build -- --debug

# Debug runtime issues  
npm run dev -- --debug

# Debug specific component
NEXT_PUBLIC_DEBUG=VideoUpload npm run dev
```

### Backend Debugging
```bash
# Debug with pdb
python -m pdb apps/backend/main.py

# Debug with logging
DEBUG=true python apps/backend/main.py

# Profile performance
python -m cProfile apps/backend/main.py
```

### AI System Debugging
```python
# Debug AI processing
import logging
logging.basicConfig(level=logging.DEBUG)

# Test specific AI system
python -m apps.ai_services.systems.whisper_system test_video.mp4
```

## Contributing Guidelines

### Code Style
- **Python**: Black formatting, flake8 linting
- **TypeScript**: Prettier formatting, ESLint
- **Imports**: Absolute imports preferred
- **Comments**: JSDoc/Sphinx style documentation

### Commit Messages
```
type(scope): description

feat(api): add video processing endpoint
fix(frontend): resolve upload progress bar issue  
docs(guides): update development setup instructions
test(ai): add unit tests for whisper system
```

### Pull Request Template
- Clear description of changes
- Link to related issues
- Screenshots for UI changes
- Test plan and results
- Breaking changes noted

## Troubleshooting Development Issues

### Common Issues

#### Port Conflicts
```bash
# Find process using port
lsof -i :3000  # macOS/Linux
netstat -ano | findstr :3000  # Windows

# Kill process
kill -9 <PID>
```

#### Database Connection Issues
```bash
# Check PostgreSQL status
docker ps | grep postgres

# Connect to database
psql postgresql://auriel_dev:dev_password@localhost:5432/auriel_ai_dev

# Reset database
docker-compose down -v
docker-compose up -d
```

#### Python Import Errors
```bash
# Reinstall in development mode
pip install -e .

# Clear Python cache
find . -name "*.pyc" -delete
find . -name "__pycache__" -type d -exec rm -rf {} +
```

#### FFmpeg Issues
```bash
# Test FFmpeg
ffmpeg -version

# Install/reinstall
brew reinstall ffmpeg  # macOS
sudo apt update && sudo apt install ffmpeg  # Linux
```

### Getting Help

- **GitHub Discussions** - Community support
- **Internal Slack** - Team communication  
- **Documentation Issues** - Report doc problems
- **Stack Overflow** - General programming questions

## Next Steps

- **[Deployment Guide](deployment.md)** - Deploy to production
- **[API Reference](../03-api/reference.md)** - Complete API documentation
- **[Architecture Overview](../04-architecture/system-design.md)** - System architecture
- **[Operations Guide](../05-operations/README.md)** - Production operations

---

**Ready to start developing?** Create your first feature branch and dive in!