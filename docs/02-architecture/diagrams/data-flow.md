# Data Flow Architecture

This diagram illustrates the complete data flow through the Auriel AI system, from video upload to clip generation and publishing.

```mermaid
sequenceDiagram
    participant User as User
    participant UI as Web Dashboard
    participant Kong as API Gateway
    participant Auth as Supabase Auth
    participant DB as PostgreSQL
    participant MCP as MCP Server
    participant AI as AI Systems
    participant Storage as File Storage
    participant Queue as Processing Queue
    participant Realtime as Realtime Engine

    %% Video Upload Flow
    Note over User,Realtime: Video Upload & Processing Pipeline

    User->>UI: Upload Video File
    UI->>Kong: POST /upload with auth token
    Kong->>Auth: Validate JWT token
    Auth-->>Kong: Token valid
    Kong->>Storage: Store video file
    Storage-->>Kong: File URL + metadata
    Kong->>MCP: upload_video_record()
    MCP->>DB: INSERT INTO videos
    DB-->>MCP: video_id
    MCP-->>Kong: Success response
    Kong-->>UI: Upload confirmation
    UI-->>User: Upload success + processing started

    %% Queue Processing
    Kong->>Queue: Add processing job
    Queue->>AI: Process video (52 systems)
    
    %% AI Analysis Pipeline
    Note over AI,DB: AI Analysis & Pattern Extraction
    
    AI->>AI: Scene Detection (System 1)
    AI->>AI: Object Detection (System 2)
    AI->>AI: Motion Tracking (System 3)
    AI->>AI: Audio Analysis (Systems 17-26)
    AI->>AI: Content Intelligence (Systems 27-36)
    
    AI->>MCP: save_analysis_results()
    MCP->>DB: INSERT INTO analysis_results
    AI->>MCP: update_video_status('processing')
    MCP->>DB: UPDATE videos SET status
    
    %% Real-time Updates
    DB->>Realtime: Database change trigger
    Realtime->>UI: WebSocket update
    UI-->>User: Processing progress update

    %% Pattern Learning Flow
    Note over AI,DB: Pattern Learning & Viral Prediction
    
    AI->>MCP: get_training_videos()
    MCP->>DB: SELECT FROM training_videos
    DB-->>MCP: Viral video patterns
    MCP-->>AI: Pattern data
    
    AI->>AI: Extract patterns from new video
    AI->>AI: Compare with viral patterns
    AI->>AI: Generate viral score prediction
    
    AI->>MCP: save_viral_prediction()
    MCP->>DB: INSERT INTO viral_predictions
    AI->>MCP: store_extracted_patterns()
    MCP->>DB: INSERT INTO learned_patterns

    %% Clip Generation Flow
    Note over AI,Storage: Intelligent Clip Generation
    
    AI->>AI: Identify high-potential segments
    AI->>AI: Apply platform-specific optimization
    AI->>AI: Generate multiple clip variations
    
    AI->>Storage: Store generated clips
    Storage-->>AI: Clip URLs
    AI->>MCP: Create clip records
    MCP->>DB: INSERT INTO clips
    
    %% Completion & Notification
    AI->>MCP: update_video_status('completed')
    MCP->>DB: UPDATE videos SET status
    DB->>Realtime: Status change trigger
    Realtime->>UI: Clips ready notification
    UI-->>User: Processing complete + clips available

    %% Performance Tracking
    Note over User,DB: Performance Tracking Pipeline
    
    User->>UI: Download/publish clips
    UI->>Kong: Track clip interaction
    Kong->>MCP: save_performance_metrics()
    MCP->>DB: INSERT INTO performance_metrics
    
    %% Learning Feedback Loop
    DB->>AI: Performance data
    AI->>AI: Update prediction models
    AI->>MCP: store_features() for ML
    MCP->>DB: INSERT INTO feature_store
```

## Data Flow Stages

### 1. Upload & Ingestion
```mermaid
graph LR
    A[User Upload] --> B[File Validation]
    B --> C[Storage Service]
    C --> D[Database Record]
    D --> E[Processing Queue]
    
    style A fill:#e3f2fd
    style E fill:#f3e5f5
```

### 2. AI Processing Pipeline
```mermaid
graph TD
    A[Video File] --> B[Scene Detection]
    A --> C[Object Detection]
    A --> D[Motion Tracking]
    A --> E[Audio Analysis]
    
    B --> F[Pattern Extraction]
    C --> F
    D --> F
    E --> F
    
    F --> G[Viral Prediction]
    G --> H[Clip Generation]
    H --> I[Platform Optimization]
    
    style A fill:#fff3e0
    style I fill:#e8f5e8
```

### 3. Learning & Optimization Loop
```mermaid
graph TB
    A[New Video] --> B[AI Analysis]
    B --> C[Pattern Extraction]
    C --> D[Compare with Training Data]
    D --> E[Update Models]
    E --> F[Improved Predictions]
    F --> G[Better Clip Generation]
    G --> H[Performance Tracking]
    H --> I[Feedback to Models]
    I --> E
    
    style A fill:#e1f5fe
    style H fill:#fce4ec
```

## Key Data Entities

### Video Processing Data
- **videos**: Core video metadata and processing status
- **analysis_results**: Output from 52 AI systems
- **clips**: Generated video clips with platform optimization
- **processing_queue**: Job management and status tracking

### Learning & Intelligence Data
- **training_videos**: High-performing content for pattern learning
- **learned_patterns**: Extracted patterns from successful videos
- **viral_predictions**: AI-generated viral potential scores
- **feature_store**: Machine learning features for model training

### Performance & Analytics Data
- **performance_metrics**: Detailed engagement and performance data
- **system_performance**: System-wide performance tracking
- **ab_test_results**: A/B testing results for optimization

## Real-time Data Flow

### WebSocket Events
1. **upload.progress**: File upload progress updates
2. **processing.status**: AI processing stage updates
3. **clips.ready**: Clip generation completion
4. **performance.update**: Real-time engagement metrics

### Database Triggers
1. **video_status_change**: Triggers real-time UI updates
2. **clip_generated**: Notifies users of new clips
3. **pattern_learned**: Updates AI model training data
4. **performance_threshold**: Alerts for viral content detection

## Data Security & Privacy

### Authentication Flow
- JWT tokens for API access
- Row-level security (RLS) policies
- User-specific data isolation
- Audit logging for all operations

### Data Encryption
- At-rest encryption for database
- In-transit encryption for all API calls
- Secure file storage with access controls
- Encrypted backup and recovery

## Performance Considerations

### Throughput Metrics
- **Video Processing**: 10-50 concurrent videos
- **Database Operations**: 1000+ queries/second
- **Real-time Updates**: <100ms latency
- **File Storage**: 5GB per video with CDN delivery

### Optimization Strategies
- Connection pooling for database access
- Redis caching for frequently accessed data
- Async processing for AI operations
- CDN distribution for global access