# Auriel AI System Architecture

**Last Updated**: January 27, 2025  
**Version**: 1.0  
**Type**: Technical Architecture Documentation

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Principles](#architecture-principles)
3. [System Components](#system-components)
4. [Data Flow Architecture](#data-flow-architecture)
5. [AI Systems Architecture](#ai-systems-architecture)
6. [Infrastructure Architecture](#infrastructure-architecture)
7. [Security Architecture](#security-architecture)
8. [Integration Points](#integration-points)
9. [Scalability Design](#scalability-design)
10. [Technology Stack](#technology-stack)

## System Overview

Auriel AI is a comprehensive video intelligence platform that processes videos through 52 AI systems to automatically identify and extract viral-worthy clips. The platform uses a microservices architecture with real-time processing capabilities.

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                           │
│                    (Next.js + React + TypeScript)               │
└─────────────────┬───────────────────────────────┬───────────────┘
                  │                               │
┌─────────────────▼─────────────┐ ┌───────────────▼───────────────┐
│         API Gateway           │ │      WebSocket Server         │
│         (Kong 3.4)            │ │    (Real-time Updates)        │
└─────────────────┬─────────────┘ └───────────────┬───────────────┘
                  │                               │
┌─────────────────▼───────────────────────────────▼───────────────┐
│                      Application Layer                           │
├─────────────────┬─────────────┬─────────────┬─────────────────┤
│   Directus CMS  │  AI Bridge   │   Worker    │  Edge Functions │
│   (Port 8055)   │  (Port 8001) │  Services   │   (Supabase)    │
└─────────────────┴─────────────┴─────────────┴─────────────────┘
                  │                               │
┌─────────────────▼───────────────────────────────▼───────────────┐
│                       Data Layer                                 │
├─────────────────────────┬───────────────────────────────────────┤
│    PostgreSQL 15        │           Redis 7                     │
│  (Primary Database)     │      (Cache & Queue)                  │
└─────────────────────────┴───────────────────────────────────────┘
```

## Architecture Principles

### 1. Microservices Architecture
- **Service Independence**: Each service can be developed, deployed, and scaled independently
- **API-First Design**: All services communicate through well-defined APIs
- **Container-Based**: All services run in Docker containers for consistency

### 2. Event-Driven Processing
- **Asynchronous Communication**: Services communicate through events and message queues
- **Real-time Updates**: WebSocket connections for live status updates
- **Event Sourcing**: All state changes are captured as events

### 3. Security by Design
- **Zero Trust**: Never trust, always verify
- **Defense in Depth**: Multiple security layers
- **Encryption Everywhere**: Data encrypted in transit and at rest

### 4. Scalability First
- **Horizontal Scaling**: Services can scale out based on load
- **Stateless Services**: No service maintains session state
- **Load Balancing**: Automatic distribution of requests

## System Components

### Frontend Layer

```typescript
// Next.js 15 Application Structure
├── app/
│   ├── (dashboard)/
│   │   ├── projects/
│   │   ├── editor/
│   │   └── analytics/
│   ├── (auth)/
│   │   ├── login/
│   │   └── register/
│   └── api/
│       └── [...routes]
├── components/
│   ├── ui/           // shadcn/ui components
│   ├── features/     // Feature-specific components
│   └── layouts/      // Layout components
└── lib/
    ├── api/          // API client
    ├── hooks/        // Custom React hooks
    └── utils/        // Utility functions
```

### Backend Services

#### 1. Directus CMS (Control Plane)
- **Purpose**: Content management and workflow orchestration
- **Port**: 8055
- **Features**:
  - Visual data editor
  - User management
  - Workflow automation
  - Webhook integration

#### 2. AI Orchestration Service
- **Purpose**: Coordinate 52 AI intelligence systems
- **Port**: 8001
- **Architecture**:

```python
class AIOrchestrationEngine:
    def __init__(self):
        self.ai_systems = {
            'viral_prediction': ViralPredictionEngine(),
            'face_emotion': FaceEmotionSystem(),
            'scene_detection': SceneDetectionSystem(),
            # ... 49 more systems
        }
        
    async def process_video(self, video_id: str):
        # Parallel processing of AI systems
        tasks = []
        for system_name, system in self.ai_systems.items():
            task = asyncio.create_task(
                system.analyze(video_id)
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        return self.aggregate_results(results)
```

#### 3. Video Processing Pipeline

```
Video Upload → Validation → Queue → Processing → AI Analysis → Results
     │             │          │         │            │           │
     ▼             ▼          ▼         ▼            ▼           ▼
  S3/Local    Format Check  Redis   FFmpeg     52 AI Systems  Database
```

### Data Layer

#### PostgreSQL Schema

```sql
-- Core tables with partitioning
CREATE TABLE videos (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    title TEXT NOT NULL,
    file_path TEXT NOT NULL,
    processing_status VARCHAR(50),
    upload_date TIMESTAMP,
    metadata JSONB
) PARTITION BY RANGE (upload_date);

-- AI results table
CREATE TABLE ai_analysis_results (
    id UUID PRIMARY KEY,
    video_id UUID REFERENCES videos(id),
    analysis_type VARCHAR(100),
    results JSONB,
    confidence_score FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Clips table
CREATE TABLE clips (
    id UUID PRIMARY KEY,
    video_id UUID REFERENCES videos(id),
    start_time FLOAT,
    end_time FLOAT,
    viral_score FLOAT,
    platform_optimizations JSONB
);
```

## Data Flow Architecture

### Video Processing Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API Gateway
    participant D as Directus
    participant Q as Redis Queue
    participant W as Worker
    participant AI as AI Systems
    participant DB as PostgreSQL
    
    U->>F: Upload Video
    F->>A: POST /api/videos/upload
    A->>D: Create video record
    D->>DB: Insert video metadata
    D->>Q: Queue processing job
    W->>Q: Poll for jobs
    W->>AI: Process video
    AI->>DB: Store results
    AI->>W: Return analysis
    W->>D: Update status
    D->>F: WebSocket update
    F->>U: Show results
```

## AI Systems Architecture

### 52 Intelligence Systems

The platform integrates 52 specialized AI systems organized into categories:

#### Core Intelligence (10 systems)
1. **Viral Prediction Engine** - Predicts viral potential
2. **Pattern Recognition** - Identifies successful content patterns
3. **Emotion Analysis** - Detects emotional peaks
4. **Scene Detection** - Identifies scene changes
5. **Audio Analysis** - Music and speech detection
6. **Motion Tracking** - Tracks movement and action
7. **Face Recognition** - Identifies and tracks faces
8. **Object Detection** - Recognizes objects and products
9. **Text Recognition** - OCR and text analysis
10. **Quality Assessment** - Technical quality evaluation

#### Platform-Specific (15 systems)
- TikTok Optimization
- YouTube Shorts Analyzer
- Instagram Reels Optimizer
- Twitter/X Video Analyzer
- LinkedIn Video Optimizer
- And 10 more...

#### Content Intelligence (15 systems)
- Trend Detection
- Hashtag Recommendation
- Caption Generation
- Hook Detection
- Call-to-Action Identification
- And 10 more...

#### Advanced Analytics (12 systems)
- Engagement Prediction
- Audience Demographics
- Competitor Analysis
- Performance Forecasting
- And 8 more...

## Infrastructure Architecture

### Container Orchestration

```yaml
# Docker Compose Service Architecture
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: auriel_ai_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
      
  directus:
    image: directus/directus:10.8
    depends_on:
      - postgres
    environment:
      DB_CLIENT: pg
      DB_CONNECTION_STRING: postgres://postgres:${DB_PASSWORD}@postgres:5432/auriel_ai_db
      
  ai-orchestration:
    build: ./services/ai-orchestration
    depends_on:
      - postgres
      - redis
    environment:
      DATABASE_URL: ${DATABASE_URL}
      REDIS_URL: redis://redis:6379
    deploy:
      replicas: 3
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

### Monitoring Stack

```yaml
monitoring:
  prometheus:
    ports: 9090
    scrape_interval: 15s
    
  grafana:
    ports: 3001
    dashboards:
      - system-metrics
      - ai-performance
      - api-latency
      - error-rates
      
  loki:
    ports: 3100
    log_aggregation: true
    
  alertmanager:
    ports: 9093
    alerts:
      - high-error-rate
      - low-gpu-utilization
      - database-latency
```

## Security Architecture

See [Security Documentation](../06-security/SECURITY.md) for detailed security architecture.

### Key Security Layers

1. **Network Security**
   - CloudFlare WAF
   - DDoS Protection
   - SSL/TLS Everywhere

2. **Application Security**
   - JWT Authentication
   - Role-Based Access Control
   - Input Validation

3. **Data Security**
   - Encryption at Rest
   - Encryption in Transit
   - Key Management

4. **AI Security**
   - Adversarial Detection
   - Model Protection
   - Input Sanitization

## Integration Points

### External Services

```javascript
// Service Integration Configuration
const integrations = {
  storage: {
    primary: 'local',
    backup: 's3',
    cdn: 'cloudflare'
  },
  
  ai_services: {
    internal: ['all_52_systems'],
    external: ['openai', 'anthropic'] // For specific tasks
  },
  
  monitoring: {
    metrics: 'prometheus',
    logs: 'loki',
    traces: 'jaeger',
    errors: 'sentry'
  },
  
  notifications: {
    email: 'sendgrid',
    sms: 'twilio',
    push: 'firebase'
  }
};
```

### MCP (Model Context Protocol) Integration

```typescript
// MCP Server for AI model management
interface MCPServer {
  models: {
    register(model: AIModel): void;
    get(modelId: string): AIModel;
    update(modelId: string, config: ModelConfig): void;
  };
  
  tools: {
    videoAnalysis: MCPTool;
    clipGeneration: MCPTool;
    viralPrediction: MCPTool;
  };
}
```

## Scalability Design

### Horizontal Scaling Strategy

```
Load Balancer (Kong)
       │
       ├── API Servers (3-10 instances)
       │
       ├── AI Workers (5-20 instances)
       │
       ├── Video Processors (3-10 instances)
       │
       └── WebSocket Servers (2-5 instances)
```

### Database Scaling

1. **Read Replicas**: 3 read replicas for query distribution
2. **Connection Pooling**: PgBouncer for connection management
3. **Partitioning**: Time-based partitioning for videos table
4. **Caching**: Redis cache layer for frequent queries

### Performance Targets

- **API Response Time**: <200ms (P95)
- **Video Processing**: <5 minutes for 10-minute video
- **Concurrent Users**: 1000+ simultaneous users
- **Throughput**: 100+ videos processed per hour

## Technology Stack

### Core Technologies

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| Frontend | Next.js | 15 | React framework |
| UI Components | shadcn/ui | Latest | Component library |
| Styling | Tailwind CSS | 3.4 | Utility CSS |
| Backend | Python | 3.11 | AI/ML services |
| Backend | Node.js | 20 | API services |
| Database | PostgreSQL | 15 | Primary database |
| Cache | Redis | 7 | Caching & queues |
| Search | Elasticsearch | 8 | Full-text search |
| Container | Docker | 24 | Containerization |
| Orchestration | Docker Compose | 2.20 | Local orchestration |
| API Gateway | Kong | 3.4 | API management |
| CMS | Directus | 10.8 | Content management |
| Edge Functions | Supabase | Latest | Serverless functions |

### AI/ML Stack

| Purpose | Technology | Use Case |
|---------|------------|----------|
| Deep Learning | PyTorch | Neural networks |
| Computer Vision | OpenCV | Video processing |
| NLP | Transformers | Text analysis |
| Face Recognition | face_recognition | Face detection |
| Audio Analysis | librosa | Audio processing |
| Object Detection | YOLO | Object recognition |
| GPU Acceleration | CUDA/Metal | Hardware acceleration |

---

*For implementation details, see [Development Guide](../03-development/README.md). For deployment instructions, see [Deployment Guide](../04-deployment/README.md).*