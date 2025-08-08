# Auriel AI - Professional Video Intelligence Platform

AI-powered video content optimization platform that automatically analyzes videos using **4 working AI systems** to identify and extract viral-worthy clips. Designed to scale to 52 AI systems for complete video intelligence.

## 📋 Documentation

### Core Documentation
- **[System Status](docs/reports/SYSTEM_STATUS.md)** - Current system capabilities and roadmap
- **[API Reference](docs/reports/API_REFERENCE.md)** - Complete API documentation
- **[52 Systems Roadmap](docs/reports/52_SYSTEMS_ROADMAP.md)** - Implementation plan for all AI systems
- **[Deployment Guide](docs/reports/DEPLOYMENT_GUIDE.md)** - Production deployment instructions

### Developer Resources
- **[Developer Guide](docs/reports/DEVELOPER_GUIDE.md)** - Getting started for developers
- **[Working Systems Documentation](docs/reports/WORKING_SYSTEMS_DOCUMENTATION.md)** - Detailed docs for 4 working systems
- **[Production Runbook](docs/reports/PRODUCTION_RUNBOOK.md)** - Operations and troubleshooting guide

## 🏗️ System Architecture

```
auriel-ai/
├── src/                          # Source code
│   ├── frontend/                 # Next.js web application
│   │   ├── app/                  # App router pages
│   │   ├── components/           # React components
│   │   ├── hooks/                # Custom React hooks
│   │   ├── public/               # Static assets
│   │   ├── styles/               # CSS and styling
│   │   └── types/                # TypeScript definitions
│   │
│   ├── backend/                  # FastAPI server
│   │   ├── api/                  # API routes
│   │   ├── services/             # Business logic
│   │   ├── models/               # Data models
│   │   ├── database/             # Database configurations
│   │   ├── uploads/              # File upload handling
│   │   └── main.py               # Server entry point
│   │
│   └── ai-core/                  # AI Systems (52 total)
│       ├── orchestrator.py       # System coordinator
│       ├── production/           # 4 Working Systems
│       │   ├── whisper/          # Transcription system
│       │   ├── subtitles/        # Subtitle generation
│       │   ├── clips/            # Clip extraction
│       │   └── video/            # Video processing
│       └── development/          # 48 Future Systems
│
├── infrastructure/               # Deployment and DevOps
│   ├── docker/                   # Container configurations
│   ├── scripts/                  # Deployment scripts
│   └── third-party/              # External services
│       ├── supabase/             # Database & auth platform
│       ├── directus/             # Control plane interface
│       └── mcp-server/           # Claude integration
│
├── config/                       # Configuration files
│   ├── database/                 # DB initialization scripts
│   ├── requirements/             # Python dependencies
│   ├── development/              # Dev environment configs
│   └── production/               # Production environment
│
├── tests/                        # Test suites
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   └── e2e/                      # End-to-end tests
│
└── docs/                         # Documentation
    ├── reports/                  # Project reports
    ├── architecture/             # Architecture guides
    ├── development/              # Developer guides
    └── deployment/               # Deployment procedures
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+** (3.9+ recommended)
- **Node.js 16+** (for frontend development)
- **FFmpeg** (for video processing)

### One-Command Start

**Windows:**
```bash
git clone <repo-url>
cd auriel-ai-mvp
start.bat
```

**macOS/Linux:**
```bash
git clone <repo-url>
cd auriel-ai-mvp
chmod +x start.sh && ./start.sh
```

### Manual Setup

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install AI dependencies
pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/cu118
pip install openai-whisper

# 3. Install FFmpeg (required for video processing)
# Ubuntu/Debian: sudo apt install ffmpeg
# macOS: brew install ffmpeg
# Windows: Download from https://ffmpeg.org/

# 4. Start the backend server
python src/backend/main.py

# 5. Optional: Start frontend
cd src/frontend && npm install && npm run dev
```

### Access Points

After starting, you can access:

- **Main API Server**: http://localhost:7777
- **API Documentation**: http://localhost:7777/docs
- **Health Check**: http://localhost:7777/health
- **System Status**: http://localhost:7777/status
- **Frontend** (if running): http://localhost:3000

## 🧩 Core Components

### Main Server (`auriel_real_server.py`)
- **Framework**: FastAPI with WebSocket support
- **Port**: 7777 (configurable)
- **Features**: 
  - Video upload with drag-and-drop
  - Real-time processing progress
  - Built-in web interface
  - REST API with OpenAPI docs
  - WebSocket streaming for live updates

### AI Orchestrator (`simplified_ai_orchestrator.py`)
- **Systems**: 4 working AI systems (simplified from 52)
  1. **Whisper Transcription** - Audio-to-text using OpenAI Whisper
  2. **Subtitle Generation** - Karaoke-style subtitles with timing
  3. **Clip Extraction** - Viral clip detection and generation
  4. **Video Processing** - FFmpeg-based video manipulation
- **Features**: Real AI integration (no mocks), visible logging

### Frontend (`frontend/`)
- **Framework**: Next.js 15 with App Router
- **Styling**: Tailwind CSS + shadcn/ui components
- **Features**: 
  - Video upload interface
  - Clip management dashboard
  - Real-time processing updates
  - Karaoke subtitle display

### Backend Modules (`backend/`)
- **Core Services**: Shared Whisper service, video processor
- **AI Agents**: Subtitle intelligence, clip analysis
- **Utilities**: File handling, storage management

## 🛠️ Available Scripts

### Development
```bash
# Start main server only (recommended)
python src/backend/main.py

# Start with frontend (dual process)
python src/backend/main.py     # Terminal 1
cd src/frontend && npm run dev # Terminal 2

# Quick system test
python tests/test_complete_pipeline.py
```

### Frontend Only (Optional)
```bash
cd src/frontend
npm run dev          # Development server
npm run build        # Production build
npm run start        # Production server
npm run lint         # Code linting
```

## 🔧 Configuration

### Environment Variables

Create `.env` file in project root:
```bash
# Server Configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=7777
LOG_LEVEL=INFO

# AI Configuration
WHISPER_MODEL_SIZE=base          # tiny, base, small, medium, large
WHISPER_DEVICE=auto              # auto, cpu, cuda
MAX_UPLOAD_SIZE=10737418240      # 10GB in bytes

# Storage Configuration
STORAGE_ROOT=./storage           # Custom storage path
```

### Frontend Configuration

Create `src/frontend/.env.local`:
```bash
NEXT_PUBLIC_AI_SERVER_URL=http://localhost:7777
```

## 🎯 Key Features

### Video Processing Pipeline
1. **Upload** → Drag-drop video files (MP4, AVI, MOV, MKV, WebM)
2. **Transcription** → OpenAI Whisper audio-to-text
3. **Analysis** → AI systems analyze content for viral potential
4. **Clip Generation** → Automatic creation of optimized clips
5. **Export** → Download clips with subtitles

### Real-Time Features
- **WebSocket Updates** - Live progress during processing
- **Visible Logging** - Clear, colored console output
- **Progress Tracking** - System-by-system completion status
- **Error Handling** - Graceful failure recovery

### File Management
- **Automatic Storage** - Organized directory structure
- **File Tracking** - Upload IDs and job management
- **Cleanup Tools** - Remove old files and logs
- **Backup Ready** - Simple storage structure

## 🚢 Deployment

### Development
```bash
# Single process (fastest)
python src/backend/main.py

# Full development setup
python src/backend/main.py &      # Background
cd src/frontend && npm run dev    # Foreground
```

### Production
```bash
# Install production dependencies
pip install -r config/requirements/requirements.txt

# Build frontend (optional)
cd src/frontend && npm run build && cd ../..

# Start production server
python src/backend/main.py

# Or use process manager
supervisorctl start auriel-backend
```

### Docker (Future)
```bash
# Build and run (coming soon)
docker-compose up -d
```

## 📈 System Status

### Current Implementation: 4 Working AI Systems
- ✅ **Whisper Transcription System** - High-accuracy speech-to-text with 95%+ accuracy
- ✅ **Subtitle Generation System** - Karaoke-style subtitles with word-level timing
- ✅ **Clip Extraction System** - AI-powered viral segment detection
- ✅ **Video Processing System** - FFmpeg-based video manipulation and optimization

### Future Implementation: 48 Additional Systems
- 📋 **Tier 1 - Foundation** (8 systems): Scene detection, object recognition, motion tracking
- 📋 **Tier 2 - Enhancement** (20 systems): Advanced audio/visual analysis, optimization
- 📋 **Tier 3 - Intelligence** (20 systems): Viral prediction, platform-specific optimization

**Complete roadmap:** See [52 Systems Roadmap](docs/reports/52_SYSTEMS_ROADMAP.md)

### Core API Endpoints
- ✅ `POST /api/upload` - Video upload with processing
- ✅ `GET /api/videos/{video_id}` - Video details and status
- ✅ `GET /api/clips` - List generated clips
- ✅ `GET /api/transcription/{video_id}` - Get transcription
- ✅ `GET /api/subtitles/{video_id}` - Get subtitle files
- ✅ `GET /health` - System health check

**Complete API documentation:** See [API Reference](docs/reports/API_REFERENCE.md)

## 🧪 Testing

```bash
# Complete pipeline test
python tests/test_complete_pipeline.py

# Individual component tests
python -m pytest tests/

# Manual API testing
curl http://localhost:7777/health
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and type checking
5. Submit a pull request

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

## 🆘 Support

- **Issues**: GitHub Issues
- **Documentation**: `/docs` folder
- **API Docs**: http://localhost:7777/docs (when backend is running)

---

**Built with ❤️ for the Auriel AI team**