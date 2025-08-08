# Auriel AI Development Guide

## Quick Start

### Prerequisites
- Python 3.9+ 
- Node.js 18+
- FFmpeg
- Git

### Windows Setup
```bash
# Clone repository
git clone https://github.com/hudsonmolthan/auriel-ai-mvp-huddy.git
cd auriel-ai-mvp-huddy

# Quick start
start.bat
```

### macOS/Linux Setup
```bash
# Clone repository
git clone https://github.com/hudsonmolthan/auriel-ai-mvp-huddy.git
cd auriel-ai-mvp-huddy

# Quick start
chmod +x start.sh
./start.sh
```

## Manual Setup

### 1. Install Dependencies

```bash
# Root dependencies (monorepo)
npm install

# Python dependencies
pip install -r requirements.txt
```

### 2. Environment Variables

Create `.env` file in root:
```env
# API Configuration
API_PORT=7777
FRONTEND_PORT=3000

# AI Services
WHISPER_MODEL=base
ENABLE_GPU=false

# Storage
UPLOAD_DIR=./storage/uploads
CLIPS_DIR=./storage/clips
```

### 3. Start Services

#### All Services (Development)
```bash
npm run dev
```

#### Individual Services
```bash
# Frontend only
npm run dev:frontend

# Backend only  
npm run dev:backend

# AI services only
npm run dev:ai
```

## Project Structure

```
auriel-ai/
├── apps/
│   ├── frontend/        # Next.js app (port 3000)
│   ├── backend/         # FastAPI server (port 7777)
│   └── ai-services/     # AI orchestrator
├── packages/
│   ├── shared/          # Shared types & utilities
│   └── ui-components/   # Reusable React components
├── infrastructure/
│   ├── docker/          # Docker configurations
│   └── scripts/         # Platform-specific scripts
│       ├── windows/     # .bat and .ps1 scripts
│       └── unix/        # .sh scripts
└── docs/               # Documentation
```

## Development Workflow

### 1. Frontend Development
- Located in `/apps/frontend`
- Hot reload enabled
- Access at http://localhost:3000

### 2. Backend Development
- Located in `/apps/backend`
- Auto-reload with uvicorn
- API docs at http://localhost:7777/docs

### 3. AI Services
- Located in `/apps/ai-services`
- 4 core systems: Whisper, Subtitles, Clips, Video Processing
- Shared service pattern for memory efficiency

## Cross-Platform Notes

### Windows Developers
- Use `.bat` scripts in `/infrastructure/scripts/windows/`
- PowerShell scripts available for advanced operations
- Git Bash recommended for Unix command compatibility

### macOS/Linux Developers
- Use `.sh` scripts in `/infrastructure/scripts/unix/`
- Native terminal commands work directly
- Homebrew recommended for dependency management

## Common Tasks

### Running Tests
```bash
npm run test
```

### Building for Production
```bash
npm run build
```

### Linting & Formatting
```bash
npm run lint
npm run format
```

## Troubleshooting

### Port Already in Use
- Frontend: Change port in `apps/frontend/package.json`
- Backend: Change port in `apps/backend/.env`

### FFmpeg Not Found
- Windows: Download from https://ffmpeg.org/download.html
- macOS: `brew install ffmpeg`
- Linux: `sudo apt-get install ffmpeg`

### Python Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

## Docker Development

### Start with Docker
```bash
cd infrastructure/docker
docker-compose up
```

### Access Services
- Frontend: http://localhost:3000
- Backend: http://localhost:7777
- API Docs: http://localhost:7777/docs

## Next Steps
- See [API_REFERENCE.md](./API_REFERENCE.md) for API documentation
- See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for production deployment
- See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for common issues