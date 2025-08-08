# System Architecture

Technical documentation for Auriel AI's architecture, components, and data flow.

## Architecture Overview

Auriel AI is built as a modern microservices architecture with the following core principles:

- **Scalable**: Handles concurrent video processing across multiple users
- **Modular**: 52 independent AI systems working in orchestrated harmony  
- **Cross-Platform**: Native support for macOS, Linux, and Windows
- **Real-Time**: Live updates and collaboration features
- **AI-First**: Everything optimized for machine learning workflows

## Quick Navigation

- **[System Design](system-design.md)** - High-level architecture and data flow
- **[AI Systems](ai-systems.md)** - Details on all 52 AI intelligence systems  
- **[Database Schema](database.md)** - Data models and relationships

## Architecture Diagram

```mermaid
graph TB
    subgraph "User Interface Layer"
        A[Next.js Frontend] --> B[Directus CMS Admin]
        A --> C[Mobile Apps]
    end
    
    subgraph "API Gateway Layer"
        D[FastAPI Backend] --> E[Authentication Service]
        D --> F[Rate Limiting]
    end
    
    subgraph "Business Logic Layer"
        G[Video Processing Service] --> H[AI Orchestrator]
        H --> I[Clip Generation Service]
        I --> J[Export Service]
    end
    
    subgraph "AI Intelligence Layer"
        K[Video Analysis AI] --> L[Audio Intelligence AI]
        L --> M[Content Intelligence AI] 
        M --> N[Platform Optimization AI]
        N --> O[52 Total AI Systems]
    end
    
    subgraph "Data Layer"
        P[PostgreSQL Primary] --> Q[Redis Cache]
        Q --> R[File Storage]
        R --> S[Vector Database]
    end
    
    subgraph "Infrastructure Layer"  
        T[Docker Containers] --> U[Load Balancer]
        U --> V[Health Monitoring]
        V --> W[Log Aggregation]
    end
    
    A --> D
    D --> G
    G --> K
    K --> P
```

## Core Components

### Frontend Layer
- **Next.js Application** - Primary user interface
- **Directus Admin** - Content management interface  
- **Mobile Apps** - iOS/Android applications (future)

### Backend Services
- **FastAPI Server** - Main API gateway and business logic
- **Video Processing Engine** - FFmpeg-based video manipulation
- **AI Orchestrator** - Coordinates all 52 AI systems
- **Export Service** - Platform-specific clip generation

### AI Intelligence Systems (52 Total)
Organized into four main categories:

1. **Video Analysis (15 systems)**
   - Scene detection, object recognition, motion tracking
   - Face detection, emotion analysis, activity recognition

2. **Audio Intelligence (12 systems)**  
   - Speech recognition, music analysis, sound effects
   - Audio quality assessment, background noise detection

3. **Content Intelligence (15 systems)**
   - Viral prediction, trend analysis, engagement scoring
   - Topic classification, sentiment analysis, context understanding

4. **Platform Optimization (10 systems)**
   - Format optimization, caption generation, thumbnail creation
   - Platform-specific algorithm optimization

### Data Storage
- **PostgreSQL** - Primary relational database
- **Redis** - Caching and session storage
- **File System** - Video and clip storage
- **Vector Database** - AI embeddings and similarity search

## Data Flow

### Video Processing Pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant API as FastAPI
    participant VP as Video Processor
    participant AI as AI Orchestrator
    participant DB as Database
    
    U->>F: Upload Video
    F->>API: POST /videos/upload
    API->>VP: Store & Validate Video
    VP->>AI: Trigger AI Analysis
    
    loop 52 AI Systems
        AI->>AI: Analyze Video Segment
    end
    
    AI->>VP: Return Analysis Results
    VP->>VP: Generate Clips
    VP->>DB: Store Clips & Metadata
    DB->>API: Confirm Completion
    API->>F: Processing Complete
    F->>U: Show Generated Clips
```

### Real-Time Updates

```mermaid
sequenceDiagram
    participant U as User
    participant WS as WebSocket
    participant API as API Server
    participant AI as AI Systems
    
    U->>WS: Connect WebSocket
    WS->>API: Authenticate Connection
    API->>WS: Connection Confirmed
    
    loop Processing Updates
        AI->>API: Progress Update
        API->>WS: Broadcast Update
        WS->>U: Live Progress
    end
    
    AI->>API: Processing Complete
    API->>WS: Final Update
    WS->>U: Show Results
```

## Technology Stack

### Frontend Technologies
- **Framework**: Next.js 15 with App Router
- **Styling**: Tailwind CSS + shadcn/ui components
- **State Management**: Zustand + React Query
- **Real-time**: WebSocket + Socket.io
- **Language**: TypeScript

### Backend Technologies  
- **API Framework**: FastAPI (Python 3.11+)
- **ORM**: SQLAlchemy 2.0 with async support
- **Validation**: Pydantic v2
- **Task Queue**: Celery + Redis
- **File Processing**: FFmpeg + opencv-python

### AI & Machine Learning
- **Deep Learning**: PyTorch 2.0
- **Computer Vision**: OpenCV, YOLO, MediaPipe
- **NLP**: Transformers, spaCy, NLTK
- **Speech**: Whisper, SpeechRecognition
- **Custom Models**: TensorFlow Lite for mobile

### Database & Storage
- **Primary Database**: PostgreSQL 15
- **Caching**: Redis 7.0
- **File Storage**: Local filesystem (production: S3/MinIO)
- **Search**: Elasticsearch (optional)

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Orchestration**: Docker Swarm (production: Kubernetes)
- **Monitoring**: Prometheus + Grafana
- **Logging**: ELK Stack (Elasticsearch, Logstash, Kibana)

## Scalability Architecture

### Horizontal Scaling
- **API Servers**: Load-balanced FastAPI instances
- **AI Processing**: Distributed across multiple GPU nodes
- **Database**: Read replicas for query distribution
- **File Storage**: Distributed storage with CDN

### Performance Optimization
- **Caching Strategy**: Multi-layer Redis caching
- **Database Optimization**: Indexed queries, connection pooling
- **Video Processing**: GPU acceleration when available
- **API Response**: Async processing with background tasks

### Resource Management
- **Memory**: Intelligent memory management for AI models
- **CPU**: Optimized for multi-core processing
- **GPU**: Dynamic GPU allocation for AI workloads
- **Storage**: Automated cleanup of temporary files

## Security Architecture

### Authentication & Authorization
- **API Authentication**: JWT tokens with refresh mechanism
- **User Management**: Role-based access control (RBAC)
- **Team Permissions**: Granular permissions for collaboration
- **API Keys**: Scoped API keys for integrations

### Data Security
- **Encryption**: AES-256 encryption at rest
- **Transport Security**: TLS 1.3 for all communications
- **File Security**: Signed URLs for secure file access
- **Database Security**: Encrypted connections + row-level security

### Privacy & Compliance
- **Data Processing**: GDPR-compliant data handling
- **Video Privacy**: Automatic PII detection and blurring
- **Audit Logging**: Complete audit trail for all operations
- **Data Retention**: Configurable retention policies

## Development Architecture

### Monorepo Structure
```
auriel-ai-mvp/
├── apps/
│   ├── frontend/          # Next.js application
│   ├── backend/           # FastAPI server
│   ├── ai-services/       # AI orchestrator
│   └── directus/          # CMS configuration
├── packages/
│   ├── shared/            # Shared utilities
│   ├── ui-components/     # React components
│   └── api-client/        # API client library
└── infrastructure/
    ├── docker/            # Container configurations
    └── scripts/           # Build & deployment scripts
```

### Development Workflow
- **Local Development**: Docker Compose for full stack
- **Testing**: Comprehensive test suite with CI/CD
- **Code Quality**: ESLint, Prettier, Black formatting
- **Documentation**: Auto-generated API docs + manual guides

## Deployment Architecture

### Development Environment
- **Local**: Docker Compose with hot reload
- **Database**: Local PostgreSQL + Redis containers
- **AI Processing**: CPU-based processing for development
- **File Storage**: Local filesystem

### Production Environment  
- **Container Platform**: Kubernetes or Docker Swarm
- **Database**: Managed PostgreSQL with read replicas
- **Caching**: Redis cluster for high availability
- **File Storage**: S3-compatible object storage with CDN
- **AI Processing**: GPU-enabled nodes for faster processing

### Monitoring & Observability
- **Health Checks**: Kubernetes liveness/readiness probes
- **Metrics**: Prometheus metrics with Grafana dashboards  
- **Logging**: Centralized logging with log aggregation
- **Alerting**: PagerDuty/Slack integration for critical alerts

## Performance Characteristics

### Processing Times
- **Video Upload**: < 30 seconds for 500MB video
- **AI Analysis**: 30-90 seconds per minute of video  
- **Clip Generation**: 10-30 seconds per clip
- **API Response**: < 100ms for database queries

### Throughput
- **Concurrent Users**: 100+ simultaneous users
- **Video Processing**: 10+ videos processing simultaneously
- **API Requests**: 1000+ requests per second
- **File Uploads**: 50+ GB/hour upload capacity

### Resource Usage
- **Memory**: 16-32GB for full system
- **CPU**: 8+ cores recommended
- **GPU**: Optional but significantly improves AI processing
- **Storage**: ~5x video size for processing workspace

## Future Architecture

### Planned Enhancements
- **Microservices**: Split into smaller, independent services
- **Cloud Native**: Kubernetes-first deployment strategy
- **Edge Computing**: Process videos closer to users
- **Real-time Streaming**: Live video processing capabilities

### AI System Evolution
- **Custom Models**: Train models on user content for better personalization
- **Federated Learning**: Improve models without centralized data
- **Edge AI**: Run some AI processing on user devices
- **Real-time Analysis**: Analyze live streams and video calls

---

**Ready to dive deeper?** → [System Design](system-design.md) | [AI Systems](ai-systems.md) | [Database Schema](database.md)