# 🏗️ Auriel AI Architecture

This section provides a comprehensive overview of the Auriel AI system architecture, including all components, data flows, and integration points.

## 📋 Table of Contents

1. [System Overview](#system-overview)
2. [Core Components](#core-components)
3. [Data Architecture](#data-architecture)
4. [AI Systems](#ai-systems)
5. [Integration Patterns](#integration-patterns)
6. [Security Architecture](#security-architecture)

## 🎯 System Overview

Auriel AI is built on a microservices architecture that combines:
- **Content Management** (Directus CMS)
- **Real-time Features** (Supabase)
- **AI Processing** (52 integrated systems)
- **Video Processing** (FFmpeg-based pipeline)
- **Caching & Queuing** (Redis)

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Client Applications                       │
│        (Web Dashboard, API Clients, Mobile Apps)            │
└─────────────────────────────────┬───────────────────────────┘
                                  │
┌─────────────────────────────────┴───────────────────────────┐
│                        API Gateway                           │
│                   (Kong / Nginx Reverse Proxy)              │
└─────────────────────────────────┬───────────────────────────┘
                                  │
┌─────────────────────────────────┴───────────────────────────┐
│                    Application Layer                         │
├─────────────────────────────────────────────────────────────┤
│  Directus CMS          │    Supabase Services              │
│  - Content Management  │    - Authentication               │
│  - Admin Interface     │    - Real-time Subscriptions      │
│  - Workflow Engine     │    - Storage Management           │
│  - Custom Extensions   │    - Edge Functions               │
├─────────────────────────────────────────────────────────────┤
│                    MCP Server                               │
│            (Model Context Protocol)                         │
│    - AI Coordination   - Tool Management                    │
└─────────────────────────────────┬───────────────────────────┘
                                  │
┌─────────────────────────────────┴───────────────────────────┐
│                    AI Processing Layer                       │
│                    (52 AI Systems)                          │
├─────────────────────────────────────────────────────────────┤
│  Video Analysis  │  Audio Intel  │  Content Intel          │
│  - Scene Detection│  - Music Analysis│  - Viral Prediction │
│  - Object Tracking│  - Speech Recog  │  - Trend Analysis   │
│  - Motion Analysis│  - Sound Effects │  - Optimization     │
└─────────────────────────────────┬───────────────────────────┘
                                  │
┌─────────────────────────────────┴───────────────────────────┐
│                      Data Layer                              │
├─────────────────────────────────────────────────────────────┤
│         PostgreSQL              │         Redis             │
│  - User Data                   │  - Session Cache          │
│  - Video Metadata              │  - Processing Queue       │
│  - AI Results                  │  - Real-time Data        │
│  - System Configuration        │  - Performance Cache      │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Core Components

### 1. Directus CMS (Port 8055)
**Purpose**: Content management and admin interface
- Visual content editor
- User management
- Workflow automation
- File management
- API generation

**Key Features**:
- 26 custom collections
- 5 workflow extensions
- Visual editor interface
- Role-based access control

### 2. PostgreSQL Database (Port 5432)
**Purpose**: Primary data storage
- All application data
- User information
- Video metadata
- AI processing results
- System configuration

**Database**: `auriel_ai_db`
**Schemas**:
- `public` - Directus and application data
- `auth` - Supabase authentication
- `storage` - File metadata
- `realtime` - Real-time configuration

### 3. Redis Cache (Port 6379)
**Purpose**: Performance optimization and queuing
- Session management
- API response caching
- Job queue management
- Real-time pub/sub
- Performance metrics

### 4. MCP Server (Port 3001)
**Purpose**: AI system coordination
- Bridges Python AI systems with Node.js services
- Manages AI tool execution
- Handles async processing
- Provides unified API

**Tools Available**:
- Database operations (13 tools)
- File management
- AI processing coordination
- Result aggregation

### 5. Supabase Services
**Purpose**: Real-time and edge features
- JWT authentication
- Real-time subscriptions
- File storage (5 buckets)
- Edge function execution
- Row-level security

## 📊 Data Architecture

### Database Schema Overview

**Core Tables** (9):
- `users` - User accounts and profiles
- `videos` - Uploaded video metadata
- `clips` - Generated clip information
- `platforms` - Social media platforms
- `processing_jobs` - Job queue and status
- `viral_scores` - Prediction results
- `exports` - Export history
- `teams` - Team collaboration
- `settings` - System configuration

**AI Tables** (6):
- `ai_analysis_results` - Analysis output
- `pattern_library` - Learned patterns
- `training_data` - ML training sets
- `model_versions` - AI model tracking
- `performance_metrics` - Model performance
- `optimization_rules` - Platform rules

### Storage Architecture

**Buckets**:
1. `videos` - Original uploads
2. `clips` - Generated clips
3. `thumbnails` - Preview images
4. `exports` - Final exports
5. `temp` - Processing files

## 🤖 AI Systems Architecture

### Categories (52 Total Systems)

#### 1. Video Analysis & Detection (12 systems)
- Scene boundary detection
- Object recognition and tracking
- Face detection and emotion analysis
- Motion pattern analysis
- Visual quality assessment
- Color grading analysis

#### 2. Audio Intelligence (10 systems)
- Music beat detection
- Speech recognition
- Sound effect identification
- Audio quality analysis
- Silence detection
- Audio-visual synchronization

#### 3. Content Intelligence & Prediction (10 systems)
- Viral potential scoring
- Trend analysis
- Audience targeting
- Engagement prediction
- Content categorization
- Hashtag generation

#### 4. Content Creation & Enhancement (8 systems)
- Clip boundary optimization
- Transition generation
- Caption creation
- Thumbnail selection
- Visual effects suggestions
- Audio enhancement

#### 5. Discovery & Optimization (6 systems)
- Pattern recognition
- A/B testing framework
- Performance analytics
- Recommendation engine
- Content clustering
- Cross-platform optimization

#### 6. Safety & Compliance (2 systems)
- Content moderation
- Copyright detection

#### 7. Analytics & Testing (4 systems)
- Performance tracking
- User behavior analysis
- Conversion tracking
- ROI calculation

## 🔌 Integration Patterns

### MCP Integration Flow
```
Python AI System → MCP Client → MCP Server → Database/Services
                                     ↓
                              Tool Execution
                                     ↓
                              Result Return → AI System
```

### Event-Driven Architecture
- Video upload triggers processing workflow
- AI completion triggers next stage
- Clip generation triggers optimization
- Export completion triggers notification

### API Patterns
- RESTful APIs via Directus
- GraphQL subscriptions via Supabase
- WebSocket connections for real-time
- Webhook notifications for events

## 🔐 Security Architecture

### Authentication Layers
1. **Directus Auth** - Admin users
2. **Supabase Auth** - API clients
3. **JWT Tokens** - Service communication
4. **API Keys** - External integrations

### Data Protection
- Encryption at rest (PostgreSQL)
- Encryption in transit (TLS)
- Row-level security (Supabase)
- Role-based access (Directus)

### Security Features
- Rate limiting
- Input validation
- SQL injection prevention
- XSS protection
- CORS configuration

## 📚 Related Documentation

- [Database Schema Details](database-schema.md)
- [AI Systems Complete Guide](ai-systems-complete.md)
- [MCP Integration Guide](mcp-integration.md)
- [Directus Configuration](directus-integration.md)
- [Security Best Practices](../06-security/README.md)

---

**Next**: Deep dive into specific components or proceed to [Development Guide](../03-development/README.md)