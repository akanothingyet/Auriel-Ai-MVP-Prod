# System Overview Architecture

This diagram shows the high-level system architecture of Auriel AI MVP, including all major components and their interactions.

```mermaid
graph TB
    %% User Layer
    subgraph "User Interface Layer"
        UI[Web Dashboard<br/>Next.js + shadcn/ui]
        MOBILE[Mobile Interface<br/>React Native]
        API_CLIENT[API Clients<br/>REST + GraphQL]
    end

    %% Control Plane
    subgraph "Control Plane"
        DIRECTUS[Directus CMS<br/>Content Management<br/>:8055]
        VISUAL_EDITOR[Visual Editor<br/>Drag & Drop Interface]
        ADMIN_PANEL[Admin Dashboard<br/>System Management]
    end

    %% API Gateway & Auth
    subgraph "API Gateway & Authentication"
        KONG[Kong API Gateway<br/>:54321]
        AUTH[Supabase Auth<br/>GoTrue :9999]
        POSTGREST[PostgREST<br/>Auto API Generation]
    end

    %% Data Processing Layer
    subgraph "Data Processing & Storage"
        POSTGRES[(PostgreSQL 15<br/>Primary Database<br/>:5432)]
        REDIS[(Redis Cache<br/>Session & Queue<br/>:6379)]
        STORAGE[Supabase Storage<br/>File Management<br/>5GB Limit]
        REALTIME[Realtime Engine<br/>WebSocket Updates<br/>:4000]
    end

    %% AI Processing Layer
    subgraph "AI Intelligence Systems"
        VIDEO_AI[Video Analysis<br/>12 Systems]
        AUDIO_AI[Audio Intelligence<br/>10 Systems]
        CONTENT_AI[Content Intelligence<br/>10 Systems]
        CREATION_AI[Content Creation<br/>8 Systems]
        DISCOVERY_AI[Discovery & Optimization<br/>6 Systems]
        SAFETY_AI[Safety & Compliance<br/>2 Systems]
        ANALYTICS_AI[Analytics & Testing<br/>4 Systems]
    end

    %% MCP Integration
    subgraph "MCP Integration Layer"
        MCP_SERVER[MCP Server<br/>13 Tools<br/>Node.js]
        MCP_CLIENT[MCP Client<br/>Python Integration]
        EDGE_FUNCTIONS[Edge Functions<br/>Processing Hooks]
    end

    %% External Services
    subgraph "External Integration"
        PLATFORMS[Social Platforms<br/>TikTok, Instagram, YouTube]
        CDN[Content Delivery<br/>Global Distribution]
        MONITORING[Monitoring Stack<br/>Prometheus + Grafana]
    end

    %% User Flow Connections
    UI --> KONG
    MOBILE --> KONG
    API_CLIENT --> KONG
    
    %% Control Plane Connections
    DIRECTUS --> POSTGRES
    VISUAL_EDITOR --> DIRECTUS
    ADMIN_PANEL --> DIRECTUS
    
    %% API Gateway Flow
    KONG --> AUTH
    KONG --> POSTGREST
    KONG --> REALTIME
    KONG --> STORAGE
    
    %% Authentication Flow
    AUTH --> POSTGRES
    POSTGREST --> POSTGRES
    
    %% Data Layer Connections
    POSTGRES --> REDIS
    REALTIME --> POSTGRES
    STORAGE --> POSTGRES
    
    %% AI Processing Flow
    MCP_SERVER --> VIDEO_AI
    MCP_SERVER --> AUDIO_AI
    MCP_SERVER --> CONTENT_AI
    MCP_SERVER --> CREATION_AI
    MCP_SERVER --> DISCOVERY_AI
    MCP_SERVER --> SAFETY_AI
    MCP_SERVER --> ANALYTICS_AI
    
    %% MCP Integration
    MCP_CLIENT --> MCP_SERVER
    MCP_SERVER --> POSTGRES
    EDGE_FUNCTIONS --> MCP_SERVER
    
    %% External Connections
    STORAGE --> CDN
    ANALYTICS_AI --> PLATFORMS
    MONITORING --> POSTGRES
    MONITORING --> REDIS

    %% Styling
    classDef userLayer fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef controlPlane fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
    classDef apiGateway fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
    classDef dataLayer fill:#fff3e0,stroke:#e65100,stroke-width:2px
    classDef aiSystems fill:#fce4ec,stroke:#880e4f,stroke-width:2px
    classDef mcpLayer fill:#e0f2f1,stroke:#004d40,stroke-width:2px
    classDef external fill:#f5f5f5,stroke:#424242,stroke-width:2px

    class UI,MOBILE,API_CLIENT userLayer
    class DIRECTUS,VISUAL_EDITOR,ADMIN_PANEL controlPlane
    class KONG,AUTH,POSTGREST apiGateway
    class POSTGRES,REDIS,STORAGE,REALTIME dataLayer
    class VIDEO_AI,AUDIO_AI,CONTENT_AI,CREATION_AI,DISCOVERY_AI,SAFETY_AI,ANALYTICS_AI aiSystems
    class MCP_SERVER,MCP_CLIENT,EDGE_FUNCTIONS mcpLayer
    class PLATFORMS,CDN,MONITORING external
```

## Key Components

### User Interface Layer
- **Web Dashboard**: Next.js application with shadcn/ui components
- **Mobile Interface**: React Native for mobile access
- **API Clients**: REST and GraphQL clients for third-party integrations

### Control Plane
- **Directus CMS**: Content management and admin interface
- **Visual Editor**: Drag-and-drop interface for content creation
- **Admin Panel**: System management and configuration

### API Gateway & Authentication
- **Kong**: API gateway handling routing, rate limiting, and security
- **Supabase Auth**: Authentication and authorization using GoTrue
- **PostgREST**: Automatic REST API generation from PostgreSQL schema

### Data Processing & Storage
- **PostgreSQL 15**: Primary database with 15 tables for core functionality
- **Redis**: Caching layer for sessions and job queues
- **Supabase Storage**: File storage with 5GB limit for videos
- **Realtime Engine**: WebSocket-based real-time updates

### AI Intelligence Systems (52 Total)
- **Video Analysis**: 12 systems for scene detection, object recognition, motion tracking
- **Audio Intelligence**: 10 systems for speech, music, and sound analysis
- **Content Intelligence**: 10 systems for viral prediction and content optimization
- **Content Creation**: 8 systems for automated editing and enhancement
- **Discovery & Optimization**: 6 systems for platform-specific optimization
- **Safety & Compliance**: 2 systems for content moderation
- **Analytics & Testing**: 4 systems for performance tracking and A/B testing

### MCP Integration Layer
- **MCP Server**: 13 tools for database integration and AI processing
- **MCP Client**: Python client for AI system communication
- **Edge Functions**: Processing hooks and automated workflows

### External Integration
- **Social Platforms**: Integration with TikTok, Instagram, YouTube APIs
- **CDN**: Global content delivery network
- **Monitoring**: Prometheus and Grafana for system observability

## Architecture Principles

1. **Microservices**: Loosely coupled services with clear boundaries
2. **Event-Driven**: Real-time updates through WebSocket connections
3. **API-First**: All functionality exposed through REST and GraphQL APIs
4. **Scalable**: Horizontal scaling capabilities for AI processing
5. **Secure**: Multi-layer authentication and authorization
6. **Observable**: Comprehensive monitoring and logging