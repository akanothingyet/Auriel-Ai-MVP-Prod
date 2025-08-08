# Auriel AI - Clean Architecture Documentation

## Overview

Auriel AI is a professional video intelligence platform built with a clean, scalable architecture. The system currently operates 4 production-ready AI systems with a clear architectural path to expand to 52 specialized intelligence systems.

## Architecture Principles

### Core Design Principles
- **Separation of Concerns**: Frontend, backend, and AI systems are isolated
- **Interface-Based Design**: All AI systems implement consistent interfaces
- **Tier-Based Scaling**: Systems organized by maturity and dependencies
- **Microservices Ready**: Each AI system can be independently deployed
- **Production First**: Focus on working systems over theoretical capabilities

### Architectural Patterns
- **Monorepo Structure**: Unified codebase with clear module boundaries
- **Orchestrator Pattern**: Central coordination of AI system pipeline
- **Singleton Services**: Shared resource management for efficiency
- **Event-Driven Processing**: Real-time updates via WebSocket
- **Progressive Enhancement**: Start with 4 systems, scale to 52

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Clients                             │
│  (Web Dashboard, Mobile Apps, API Integrations)            │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                    API Gateway Layer                        │
│                  FastAPI Server (Port 7777)                 │
│         (REST API, WebSocket, File Streaming)              │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                 AI Orchestration Layer                      │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           AurielAIOrchestrator                       │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │  │
│  │  │Production  │  │   Tier 1   │  │  Tier 2-3  │    │  │
│  │  │ 4 Systems  │  │ 8 Systems  │  │ 40 Systems │    │  │
│  │  └────────────┘  └────────────┘  └────────────┘    │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                    AI Systems Layer                         │
│                                                             │
│  Production (4)           Development (48)                  │
│  ┌─────────────┐         ┌──────────────────┐             │
│  │  Whisper    │         │     Tier 1       │             │
│  │  Subtitles  │         │   Foundation     │             │
│  │  Clips      │         ├──────────────────┤             │
│  │  Video      │         │     Tier 2       │             │
│  └─────────────┘         │   Enhancement    │             │
│                          ├──────────────────┤             │
│                          │     Tier 3       │             │
│                          │    Advanced      │             │
│                          └──────────────────┘             │
└─────────────────┬───────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────────┐
│                   Infrastructure Layer                      │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │  Docker  │  │   Redis  │  │PostgreSQL│  │  MinIO   │  │
│  │          │  │   Cache  │  │    DB    │  │ Storage  │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Directory Structure

```
auriel-ai/
├── src/                          # Source code
│   ├── frontend/                 # Next.js web application
│   │   ├── app/                  # App router pages
│   │   ├── components/           # React components
│   │   ├── hooks/                # Custom React hooks
│   │   └── lib/                  # Utilities and helpers
│   │
│   ├── backend/                  # FastAPI server
│   │   ├── api/                  # API routes
│   │   ├── services/             # Business logic
│   │   ├── models/               # Data models
│   │   └── main.py               # Server entry point
│   │
│   └── ai-core/                  # AI Systems (52 total)
│       ├── __init__.py           # Base interfaces
│       ├── orchestrator.py       # System coordinator
│       ├── production/           # 4 Working Systems
│       │   ├── whisper/          # Transcription
│       │   ├── subtitles/        # Subtitle generation
│       │   ├── clips/            # Clip extraction
│       │   └── video/            # Video processing
│       └── development/          # 48 Future Systems
│           ├── tier-1/           # Foundation (8)
│           ├── tier-2/           # Enhancement (20)
│           └── tier-3/           # Advanced (20)
│
├── infrastructure/               # Deployment and DevOps
│   ├── docker/                   # Container configurations
│   ├── kubernetes/               # K8s manifests
│   └── scripts/                  # Deployment scripts
│
├── config/                       # Configuration files
│   ├── development/              # Dev environment
│   ├── staging/                  # Staging environment
│   └── production/               # Production environment
│
├── tests/                        # Test suites
│   ├── unit/                     # Unit tests
│   ├── integration/              # Integration tests
│   ├── e2e/                      # End-to-end tests
│   └── performance/              # Performance tests
│
└── docs/                         # Documentation
    ├── api/                      # API documentation
    ├── architecture/             # Architecture guides
    ├── deployment/               # Deployment procedures
    └── development/              # Developer guides
```

## Component Architecture

### Frontend (Next.js)
```typescript
// Component hierarchy
<App>
  <Providers>
    <Layout>
      <Dashboard>
        <UploadZone />
        <ProcessingStatus />
        <ClipsGallery />
        <ExportOptions />
      </Dashboard>
    </Layout>
  </Providers>
</App>
```

### Backend (FastAPI)
```python
# API structure
app = FastAPI()
├── /api/v1/
│   ├── /upload         # File upload endpoints
│   ├── /process        # AI processing endpoints
│   ├── /clips          # Clip management
│   ├── /export         # Export functionality
│   └── /health         # System health checks
└── /ws/                # WebSocket endpoints
    ├── /progress       # Processing progress
    └── /notifications  # Real-time updates
```

### AI Systems Interface
```python
# Base interface all AI systems implement
class BaseAISystem(ABC):
    @abstractmethod
    async def process(self, input_data: Dict) -> Dict:
        """Process input and return results"""
        
    @abstractmethod
    def get_info(self) -> SystemInfo:
        """Return system information"""
        
    @abstractmethod
    def health_check(self) -> HealthStatus:
        """Check system health"""
        
    @abstractmethod
    def get_metrics(self) -> SystemMetrics:
        """Return performance metrics"""
```

## AI Systems Organization

### Production Systems (Currently Active)
```
Production Systems (4)
├── 1. Whisper Transcription
│   └── OpenAI Whisper integration
├── 2. Subtitle Generation
│   └── Karaoke-style timing
├── 3. Clip Extraction
│   └── Viral content detection
└── 4. Video Processing
    └── FFmpeg integration
```

### Development Systems (Roadmap)
```
Development Systems (48)
├── Tier 1: Foundation (8 systems)
│   ├── Scene Detection
│   ├── Audio Analysis
│   ├── Emotion Recognition
│   ├── Object Detection
│   ├── Text Recognition
│   ├── Motion Analysis
│   ├── Color Analysis
│   └── Thumbnail Generation
│
├── Tier 2: Enhancement (20 systems)
│   ├── Content Intelligence
│   ├── Platform Optimization
│   ├── Engagement Analysis
│   └── Distribution Tools
│
└── Tier 3: Advanced (20 systems)
    ├── Deep Learning Models
    ├── Predictive Analytics
    ├── Quality Assurance
    └── Continuous Learning
```

## Data Flow Architecture

### Video Processing Pipeline
```
1. Upload       →  File stored in /storage/uploads/
2. Validation   →  Format and size verification
3. Queue        →  Job created in processing queue
4. Transcribe   →  Whisper extracts audio transcript
5. Analyze      →  AI systems process content
6. Generate     →  Clips and subtitles created
7. Store        →  Results saved to storage
8. Notify       →  WebSocket updates sent
9. Deliver      →  Content ready for export
```

### Real-Time Communication
```
Client ←→ WebSocket ←→ Server
         ↓
    Progress Updates
    Status Changes
    Completion Events
    Error Notifications
```

## Deployment Architecture

### Development Environment
```yaml
# Single node deployment
services:
  frontend:
    ports: ["3000:3000"]
  backend:
    ports: ["7777:7777"]
  redis:
    ports: ["6379:6379"]
  postgres:
    ports: ["5432:5432"]
```

### Production Environment
```yaml
# Multi-node deployment
services:
  load_balancer:
    replicas: 2
  api_gateway:
    replicas: 3
  ai_systems:
    replicas: varies by system
  database:
    replicas: 3 (primary + 2 replicas)
  cache:
    replicas: 3 (cluster mode)
```

### Scaling Strategy
```
Horizontal Scaling:
├── API Servers: Auto-scale 3-10 instances
├── AI Systems: Independent scaling per system
├── Database: Read replicas for queries
└── Storage: Distributed object storage

Vertical Scaling:
├── GPU Nodes: For AI processing
├── Memory: For caching and models
└── CPU: For concurrent processing
```

## Security Architecture

### API Security
- JWT-based authentication
- Rate limiting per endpoint
- Input validation and sanitization
- CORS configuration for origins

### Data Security
- Encryption at rest for storage
- TLS for data in transit
- Secure file upload validation
- Path traversal prevention

### Infrastructure Security
- Container security scanning
- Network segmentation
- Secret management
- Audit logging

## Performance Architecture

### Optimization Strategies
```
1. Caching
   ├── Redis for session data
   ├── Model caching in memory
   └── CDN for static assets

2. Async Processing
   ├── Background job queues
   ├── Parallel AI processing
   └── Non-blocking I/O

3. Resource Management
   ├── Connection pooling
   ├── Memory limits
   └── CPU throttling
```

### Performance Targets
- API Response: < 100ms
- Video Processing: < 5 minutes
- Concurrent Users: 1000+
- System Uptime: 99.9%

## Monitoring Architecture

### Metrics Collection
```
Application Metrics:
├── Request rates
├── Response times
├── Error rates
└── Queue lengths

System Metrics:
├── CPU utilization
├── Memory usage
├── Disk I/O
└── Network traffic

Business Metrics:
├── Videos processed
├── Clips generated
├── User engagement
└── System accuracy
```

### Health Checks
```python
GET /health
{
  "status": "healthy",
  "systems": {
    "whisper": "operational",
    "subtitles": "operational",
    "clips": "operational",
    "video": "operational"
  },
  "metrics": {
    "uptime": "99.9%",
    "queue": 5,
    "memory": "45%",
    "cpu": "30%"
  }
}
```

## Integration Points

### External Services
- **Storage**: S3-compatible object storage
- **CDN**: CloudFront/Cloudflare for streaming
- **Analytics**: Google Analytics/Mixpanel
- **Monitoring**: Prometheus/Grafana
- **Logging**: ELK Stack

### API Integrations
- **Social Platforms**: Direct publishing APIs
- **Cloud Services**: AWS/GCP/Azure
- **AI Services**: OpenAI, Anthropic
- **Payment**: Stripe for billing
- **Email**: SendGrid for notifications

## Development Workflow

### Code Organization
```
Feature Development:
├── Create feature branch
├── Implement in appropriate tier
├── Add tests (unit + integration)
├── Update documentation
├── Submit for review
└── Deploy to staging → production
```

### Testing Strategy
```
Test Pyramid:
├── Unit Tests (70%)
│   └── Individual components
├── Integration Tests (20%)
│   └── System interactions
└── E2E Tests (10%)
    └── User workflows
```

## Future Architecture Considerations

### Planned Enhancements
- **GraphQL API**: For flexible queries
- **Event Sourcing**: For audit trails
- **CQRS Pattern**: For read/write separation
- **Service Mesh**: For microservices communication
- **Edge Computing**: For global distribution

### Technology Roadmap
- **Current**: Monolith with modular design
- **Next**: Microservices for AI systems
- **Future**: Serverless for elastic scaling
- **Vision**: Edge AI processing

## Conclusion

This clean architecture provides:
- **Clear separation** between presentation, business logic, and AI systems
- **Scalable design** from 4 to 52 AI systems
- **Production readiness** with monitoring, security, and performance
- **Future flexibility** for technology evolution
- **Team efficiency** through consistent patterns and documentation

The architecture supports both current production needs with 4 working AI systems and provides a clear path to expand to the full 52-system vision through systematic, tier-based development.