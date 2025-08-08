# Auriel AI Project Structure Documentation

## Overview

This document describes the final project structure after reorganization to match the clean architecture defined in `ARCHITECTURE.md`. The reorganization was completed on August 8, 2025, and follows industry best practices for large-scale applications.

## Directory Structure

```
auriel-ai/
├── src/                          # Source code
│   ├── frontend/                 # Next.js web application
│   │   ├── app/                  # App router pages
│   │   │   ├── app/              # Main application pages
│   │   │   │   ├── page.tsx      # Main dashboard page
│   │   │   │   ├── layout.tsx    # Application layout
│   │   │   │   └── globals.css   # Global styles
│   │   │   └── ...               # Other pages
│   │   ├── components/           # React components
│   │   │   ├── ui/               # shadcn/ui components
│   │   │   ├── dashboard/        # Dashboard-specific components
│   │   │   ├── *.tsx             # Feature components
│   │   │   └── ...               # Component library
│   │   ├── hooks/                # Custom React hooks
│   │   │   ├── use-toast.ts      # Toast notifications
│   │   │   ├── use-mobile.tsx    # Mobile detection
│   │   │   └── use-collaboration.ts # Collaboration features
│   │   ├── public/               # Static assets
│   │   │   ├── placeholder-*.jpg # Placeholder images
│   │   │   └── *.svg             # Vector graphics
│   │   ├── styles/               # CSS and styling
│   │   │   └── globals.css       # Global CSS styles
│   │   └── types/                # TypeScript definitions
│   │       └── index.ts          # Type definitions
│   │
│   ├── backend/                  # FastAPI server
│   │   ├── api/                  # API routes
│   │   ├── services/             # Business logic
│   │   ├── models/               # Data models
│   │   ├── database/             # Database configurations
│   │   │   ├── database/         # SQL scripts and configs
│   │   │   │   ├── init.sql      # Database initialization
│   │   │   │   └── *.sql         # Schema and migration files
│   │   │   └── ...               # Database utilities
│   │   ├── uploads/              # File upload handling
│   │   │   ├── *.srt             # Subtitle files
│   │   │   ├── *.txt             # Upload metadata
│   │   │   └── ...               # User uploads
│   │   └── main.py               # Server entry point
│   │
│   └── ai-core/                  # AI Systems (52 total)
│       ├── __init__.py           # Base interfaces and types
│       ├── orchestrator.py       # System coordinator
│       ├── production/           # 4 Working Systems
│       │   ├── whisper/          # Transcription system
│       │   ├── subtitles/        # Subtitle generation
│       │   ├── clips/            # Clip extraction
│       │   └── video/            # Video processing
│       └── development/          # 48 Future Systems
│           ├── tier-1/           # Foundation (8 systems)
│           ├── tier-2/           # Enhancement (20 systems)
│           └── tier-3/           # Advanced (20 systems)
│
├── infrastructure/               # Deployment and DevOps
│   ├── docker/                   # Container configurations
│   │   ├── Dockerfile            # Multi-stage builds
│   │   ├── docker-compose.yml    # Service orchestration
│   │   └── ...                   # Container configs
│   ├── kubernetes/               # K8s manifests (future)
│   ├── scripts/                  # Deployment scripts
│   │   ├── *.js                  # Node.js utilities
│   │   ├── *.sh                  # Shell scripts
│   │   └── ...                   # Automation tools
│   └── third-party/              # External services
│       ├── supabase/             # Database & auth platform
│       │   ├── migrations/       # Database migrations
│       │   ├── functions/        # Edge functions
│       │   ├── storage/          # Storage configuration
│       │   ├── config.toml       # Supabase configuration
│       │   └── ...               # Platform configs
│       ├── directus/             # Control plane interface
│       │   ├── extensions/       # Custom extensions
│       │   ├── flows/            # Automation workflows
│       │   ├── config/           # Interface configurations
│       │   └── scripts/          # Setup and maintenance
│       └── mcp-server/           # Claude integration
│           ├── server-*.js       # MCP server implementations
│           ├── test-*.js         # Integration tests
│           ├── utils/            # Utility functions
│           ├── package.json      # Dependencies
│           └── *.md              # Documentation
│
├── config/                       # Configuration files
│   ├── database/                 # DB initialization scripts
│   │   └── init-scripts/         # Database setup scripts
│   │       └── 01-init-users.sql # User table initialization
│   ├── requirements/             # Python dependencies
│   │   └── requirements/         # Nested requirements
│   │       └── gui.txt           # GUI-specific requirements
│   ├── development/              # Dev environment configs
│   │   └── __init__.py           # Python module marker
│   ├── production/               # Production environment
│   │   └── __init__.py           # Python module marker
│   ├── config.schema.json        # Configuration schema
│   ├── validate-security.sh      # Security validation
│   └── README.md                 # Configuration guide
│
├── tests/                        # Test suites
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   ├── e2e/                      # End-to-end tests
│   ├── fixtures/                 # Test data
│   ├── *.sh                      # Test scripts
│   ├── *.json                    # Test reports
│   └── *.md                      # Test documentation
│
├── docs/                         # Documentation
│   ├── reports/                  # Project reports
│   │   ├── SYSTEM_STATUS.md      # Current system status
│   │   ├── API_REFERENCE.md      # API documentation
│   │   ├── DEPLOYMENT_GUIDE.md   # Deployment procedures
│   │   ├── DEVELOPER_GUIDE.md    # Developer onboarding
│   │   ├── 52_SYSTEMS_ROADMAP.md # AI systems roadmap
│   │   └── ...                   # All project reports
│   ├── architecture/             # Architecture guides
│   ├── development/              # Developer guides
│   ├── deployment/               # Deployment procedures
│   ├── *.md                      # Documentation files
│   ├── *.html                    # Interactive documentation
│   ├── *.png                     # Diagrams and images
│   └── __init__.py               # Python module marker
│
├── project-plans/                # Project planning documents
│   ├── projectplan-*.md          # Individual project plans
│   └── README.md                 # Planning documentation
│
├── flows/                        # Workflow definitions
│   ├── *-001_*.json              # Numbered workflow files
│   └── ...                       # Automation flows
│
├── clips/                        # Generated video clips (runtime)
├── scripts/                      # Utility scripts
├── frontend/                     # Legacy frontend directory (preserved)
├── important-config-backup/      # Configuration backups
│
└── [Root Files]                  # Project root files
    ├── README.md                 # Project overview
    ├── ARCHITECTURE.md           # System architecture
    ├── CLAUDE.md                 # Claude integration guide
    ├── LICENSE                   # Project license
    ├── package.json              # Node.js dependencies
    ├── tsconfig.json             # TypeScript configuration
    ├── requirements.txt          # Python dependencies
    ├── start.sh / start.bat      # Quick start scripts
    └── ...                       # Other root configs
```

## Key Design Decisions

### Separation of Concerns
- **src/**: All source code organized by layer (frontend, backend, ai-core)
- **infrastructure/**: All deployment, DevOps, and external service configs
- **config/**: Environment-specific configurations and setup scripts
- **tests/**: Comprehensive test suites with clear categories
- **docs/**: All documentation with logical categorization

### Scalability Considerations
- **AI Systems**: Organized in tiers for systematic expansion from 4 to 52 systems
- **Third-party Services**: Isolated configurations for easy service swapping
- **Environment Configs**: Clear separation of dev, staging, and production settings
- **Test Organization**: Structured for both unit and integration testing at scale

### Maintainability Features
- **Clear Module Boundaries**: Each directory has a single responsibility
- **Consistent Naming**: Standardized naming conventions throughout
- **Documentation Co-location**: Related docs near the code they document
- **Configuration Management**: Centralized config with environment isolation

## Import Path Updates

### Python Imports
```python
# OLD (before reorganization)
from backend.api.main import app
from backend.services.video_processor import VideoProcessor

# NEW (after reorganization)
from src.backend.api.main import app
from src.backend.services.video_processor import VideoProcessor
```

### Frontend Imports
```typescript
// OLD (before reorganization)
import Component from '../components/Component'
import { useHook } from '../hooks/useHook'

// NEW (after reorganization)
import Component from '../components/Component'  // Relative paths unchanged
import { useHook } from '../hooks/useHook'      // Within frontend structure
```

### Configuration Files
```bash
# OLD (before reorganization)
pip install -r requirements.txt

# NEW (after reorganization)  
pip install -r config/requirements/requirements.txt
```

## Development Workflow

### Starting the Application
```bash
# Backend server
python src/backend/main.py

# Frontend development
cd src/frontend && npm run dev

# Tests
python -m pytest tests/
```

### Adding New Features
1. **Frontend Components**: Add to `src/frontend/components/`
2. **Backend APIs**: Add to `src/backend/api/`
3. **AI Systems**: Add to `src/ai-core/production/` or `development/`
4. **Tests**: Add to appropriate `tests/` subdirectory
5. **Documentation**: Update relevant docs in `docs/`

### Configuration Management
- **Development**: Use configs from `config/development/`
- **Production**: Use configs from `config/production/`
- **Database**: Initialize with scripts from `config/database/init-scripts/`
- **Third-party**: Configure services in `infrastructure/third-party/`

## Migration Benefits

### Before Reorganization
- 29 documentation files cluttering root directory
- Mixed frontend/backend files at root level
- Inconsistent configuration locations
- Difficult to navigate for new developers

### After Reorganization
- Clean root directory with only essential files
- Clear separation of concerns by directory
- Consistent configuration management
- Professional structure following industry standards
- Easy navigation and onboarding for developers
- Scalable architecture for 52 AI systems

## File Location Reference

### Commonly Accessed Files
- **Main Server**: `src/backend/main.py`
- **Frontend Entry**: `src/frontend/app/app/page.tsx`
- **API Documentation**: `docs/reports/API_REFERENCE.md`
- **System Status**: `docs/reports/SYSTEM_STATUS.md`
- **Docker Config**: `infrastructure/docker/docker-compose.yml`
- **Database Init**: `config/database/init-scripts/01-init-users.sql`

### Configuration Files
- **Python Dependencies**: `config/requirements/requirements.txt`
- **Frontend Config**: `src/frontend/package.json`
- **TypeScript**: `tsconfig.json`
- **Supabase**: `infrastructure/third-party/supabase/config.toml`
- **Directus**: `infrastructure/third-party/directus/config/`

### Documentation Locations
- **Project Reports**: `docs/reports/`
- **Architecture Guides**: `docs/architecture/`
- **Development Guides**: `docs/development/`
- **Deployment Procedures**: `docs/deployment/`

## Next Steps

1. **Update IDE Configurations**: Adjust project settings for new structure
2. **Update CI/CD**: Modify GitHub Actions for new paths
3. **Update Documentation**: Continue updating any hardcoded paths
4. **Test All Paths**: Verify all imports and references work correctly
5. **Team Onboarding**: Update team documentation with new structure

This structure provides a solid foundation for scaling Auriel AI from 4 to 52 AI systems while maintaining clean, professional organization that follows industry best practices.