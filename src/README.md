# Auriel AI Source Code Structure

## Overview

The `/src/` directory contains the main application code for Auriel AI, organized into three primary components:

- **Frontend**: Next.js web application
- **Backend**: FastAPI server and business logic  
- **AI Core**: AI systems orchestrator and intelligence engines

## Directory Structure

```
src/
├── frontend/                    # Next.js Web Application
│   └── [Next.js app structure]
├── backend/                     # FastAPI Server
│   ├── main.py                 # Server entry point
│   ├── api/                    # REST API endpoints
│   ├── services/               # Business logic services
│   └── models/                 # Data models and schemas
└── ai-core/                    # AI Intelligence Systems
    ├── orchestrator.py         # Central AI coordinator
    ├── production/             # 4 Working AI Systems
    │   ├── whisper/            # Speech-to-text transcription
    │   ├── subtitles/          # Subtitle generation engine
    │   ├── video/              # Video processing system
    │   └── clips/              # Clip extraction system
    └── development/            # 48 Future AI Systems
        ├── tier-1/             # Foundation systems (8)
        ├── tier-2/             # Enhancement systems (20)
        └── tier-3/             # Advanced systems (20)
```

## Components Overview

### Frontend (`src/frontend/`)
**Status**: Scaffolded structure, ready for Next.js implementation

The frontend application provides the user interface for:
- Video upload and management
- Clip preview and selection
- Real-time processing status
- Export and sharing features

**Technology Stack**:
- Next.js 15 with App Router
- Tailwind CSS for styling
- shadcn/ui component library
- TypeScript for type safety

### Backend (`src/backend/`)
**Status**: Basic FastAPI structure with main server entry point

The backend server handles:
- REST API endpoints
- Video file processing coordination
- AI system orchestration
- Database operations
- WebSocket real-time updates

**Key Files**:
- `main.py` - FastAPI application entry point
- `api/` - REST endpoint definitions
- `services/` - Business logic and processing
- `models/` - Data schemas and validation

### AI Core (`src/ai-core/`)
**Status**: 4 production systems working, 48 development placeholders

The AI core manages all intelligence systems:

#### Production Systems (4 Active)
1. **Whisper System** (`production/whisper/`)
   - OpenAI Whisper integration
   - Shared service for memory efficiency
   - Multi-language transcription support
   - Word-level timing data

2. **Subtitle System** (`production/subtitles/`)
   - Intelligent subtitle generation
   - Karaoke-style word timing
   - Multiple format support (SRT, VTT, ASS)
   - Auto-formatting and optimization

3. **Video System** (`production/video/`)
   - Video processing and manipulation
   - Format conversion and optimization
   - Thumbnail generation
   - Quality assessment

4. **Clip System** (`production/clips/`)
   - Viral segment detection
   - Automated clip extraction
   - Quality scoring
   - Platform-specific optimization

#### Development Systems (48 Planned)
- **Tier 1** (8 systems): Foundation AI capabilities
- **Tier 2** (20 systems): Enhanced processing features  
- **Tier 3** (20 systems): Advanced intelligence systems

See [52 Systems Roadmap](../docs/reports/52_SYSTEMS_ROADMAP.md) for complete development plan.

## Getting Started

### Development Setup
```bash
# Navigate to source directory
cd src/

# Backend development
cd backend/
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py

# Frontend development (in new terminal)
cd frontend/
npm install
npm run dev
```

### Running AI Systems
```bash
# Test AI orchestrator
cd src/ai-core/
python -c "from orchestrator import get_orchestrator; print(get_orchestrator().get_system_health())"

# Test individual systems
python -c "from production.whisper.shared_whisper_service import get_shared_whisper_service; print(get_shared_whisper_service().get_status())"
```

## Development Priorities

### Phase 1: Core Infrastructure (In Progress)
- ✅ AI Core orchestrator architecture
- ✅ 4 production AI systems functional
- 🔄 Backend API endpoint implementation
- 🔄 Frontend React component development

### Phase 2: Integration & Testing
- 📋 Full API integration with AI systems
- 📋 Frontend-backend WebSocket connections
- 📋 End-to-end workflow testing
- 📋 Performance optimization

### Phase 3: Scaling Preparation  
- 📋 Additional AI system development (Tier 1)
- 📋 Load balancing and caching
- 📋 Production deployment preparation
- 📋 Monitoring and observability

## Working vs Placeholder Code

### Working Code (Production Ready)
- `ai-core/orchestrator.py` - Full AI coordination system
- `ai-core/production/whisper/` - Complete Whisper integration
- `ai-core/production/subtitles/` - Subtitle intelligence engine
- `backend/main.py` - FastAPI server structure

### Placeholder Code (Needs Development)
- `frontend/` - Awaiting Next.js implementation
- `backend/api/` - API endpoint stubs
- `backend/services/` - Business logic placeholders
- `ai-core/production/video/` - Video processing implementation needed
- `ai-core/production/clips/` - Clip extraction implementation needed  
- `ai-core/development/` - All 48 future systems

## Integration Points

### Backend ↔ AI Core
- Orchestrator provides unified interface
- Async processing with progress callbacks
- Health monitoring and metrics collection
- Graceful error handling and fallbacks

### Frontend ↔ Backend
- REST API for CRUD operations
- WebSocket for real-time updates
- File upload with progress tracking
- Authentication and session management

### System Communication
- Event-driven architecture
- Message queuing for heavy processing
- Caching layer for performance
- Distributed logging and monitoring

## Next Steps for Development Team

1. **Review Current Structure**: Understand the clean separation between working and placeholder code
2. **Focus on Production Systems**: Enhance the 4 working AI systems first
3. **Build API Layer**: Connect AI core to REST endpoints
4. **Develop Frontend**: Create user interface using existing backend structure
5. **Plan Tier 1 Systems**: Begin development of next 8 AI systems

## Documentation References

- [API Reference](../docs/reports/API_REFERENCE.md) - Complete endpoint documentation
- [Working Systems Documentation](../docs/reports/WORKING_SYSTEMS_DOCUMENTATION.md) - Detailed AI system docs
- [Developer Guide](../docs/reports/DEVELOPER_GUIDE.md) - Development workflow and standards
- [Deployment Guide](../docs/reports/DEPLOYMENT_GUIDE.md) - Production deployment procedures