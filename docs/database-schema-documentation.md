# Auriel AI MVP Database Schema Documentation

## Overview

The Auriel AI MVP database is designed as a comprehensive video processing and analysis platform supporting 52 AI intelligence systems. The schema is architected using a dual-plane approach:

- **Control Plane (Directus)**: User interfaces, content management, workflow orchestration
- **Data Engine (Supabase)**: High-performance data processing, ML operations, real-time features

## Architecture Principles

### Data Sovereignty
- All components deployable locally
- No external dependencies required
- Complete control over data and operations
- Air-gapped operation capability

### Performance Optimization
- Sub-100ms query response times for 95% of queries
- Support for 10K+ videos/hour processing
- Real-time processing capabilities
- Advanced indexing and partitioning strategies

### Scalability & Reliability
- 99.9% uptime SLA
- Support for 10-15 concurrent users
- Horizontal scaling capabilities
- Comprehensive audit trails

## Core Database Collections

### 1. Video Management Collections

#### videos
**Purpose**: Central video registry and metadata storage
```sql
id                  UUID PRIMARY KEY
title               VARCHAR(255) NOT NULL
description         TEXT
file_path           VARCHAR(500) NOT NULL
file_size           BIGINT
duration_seconds    INTEGER
resolution_width    INTEGER
resolution_height   INTEGER
frame_rate          DECIMAL(5,2)
bitrate             INTEGER
codec               VARCHAR(50)
format              VARCHAR(20)
thumbnail_path      VARCHAR(500)
status              job_status DEFAULT 'pending'
uploaded_by         UUID REFERENCES users(id)
upload_date         TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
processing_started  TIMESTAMPTZ
processing_completed TIMESTAMPTZ
metadata            JSONB DEFAULT '{}'
```

**Key Features**:
- Comprehensive video metadata tracking
- Processing status management
- Support for various video formats and codecs
- Flexible metadata storage via JSONB

**Indexes**:
- Primary key on `id`
- Status-based queries on `status`
- User-based queries on `uploaded_by`
- Date-range queries on `upload_date`

#### video_segments
**Purpose**: Temporal segmentation for granular video analysis
```sql
id                    UUID PRIMARY KEY
video_id              UUID REFERENCES videos(id)
segment_number        INTEGER NOT NULL
start_time_ms         INTEGER NOT NULL
end_time_ms           INTEGER NOT NULL
duration_ms           INTEGER (computed)
segment_type          VARCHAR(50) -- 'intro', 'main_content', 'outro'
content_classification JSONB DEFAULT '{}'
visual_features       JSONB DEFAULT '{}'
audio_features        JSONB DEFAULT '{}'
engagement_score      DECIMAL(3,2) CHECK (0 <= engagement_score <= 1)
thumbnail_path        VARCHAR(500)
keyframe_paths        JSONB DEFAULT '[]'
```

**Key Features**:
- Hierarchical video segmentation
- Multi-modal feature extraction (visual, audio)
- Engagement scoring for segment optimization
- Keyframe extraction for quick previews

#### scene_analysis
**Purpose**: Deep scene-level analysis for video understanding
```sql
id                   UUID PRIMARY KEY
segment_id           UUID REFERENCES video_segments(id)
scene_number         INTEGER NOT NULL
scene_type           VARCHAR(100) -- 'action', 'dialogue', 'montage'
dominant_colors      JSONB DEFAULT '[]'
lighting_conditions  VARCHAR(50) -- 'bright', 'dark', 'natural'
camera_movement      VARCHAR(50) -- 'static', 'pan', 'zoom'
shot_type           VARCHAR(50) -- 'wide', 'medium', 'close-up'
detected_objects    JSONB DEFAULT '[]'
detected_faces      INTEGER DEFAULT 0
emotion_analysis    JSONB DEFAULT '{}'
text_overlays       JSONB DEFAULT '[]'
viral_potential_score DECIMAL(3,2) CHECK (0 <= viral_potential_score <= 1)
```

**Key Features**:
- Comprehensive scene understanding
- Object and face detection
- Emotion analysis capabilities
- Viral potential scoring
- Text overlay detection

### 2. Pattern Recognition Collections

#### pattern_templates
**Purpose**: Reusable pattern definitions for content optimization
```sql
id                  UUID PRIMARY KEY
name                VARCHAR(255) NOT NULL
description         TEXT
pattern_type        VARCHAR(100) -- 'viral_hook', 'engagement_boost', 'retention'
template_data       JSONB NOT NULL
success_metrics     JSONB DEFAULT '{}'
usage_count         INTEGER DEFAULT 0
effectiveness_score DECIMAL(3,2) CHECK (0 <= effectiveness_score <= 1)
created_by          UUID REFERENCES users(id)
is_active           BOOLEAN DEFAULT true
```

#### pattern_matches
**Purpose**: Track pattern occurrences in video content
```sql
id                  UUID PRIMARY KEY
video_id            UUID REFERENCES videos(id)
pattern_id          UUID REFERENCES pattern_templates(id)
match_confidence    DECIMAL(3,2) CHECK (0 <= match_confidence <= 1)
start_time_ms       INTEGER
end_time_ms         INTEGER
match_data          JSONB DEFAULT '{}'
performance_impact  JSONB DEFAULT '{}'
```

#### viral_patterns
**Purpose**: Specialized viral content pattern analysis
```sql
id                  UUID PRIMARY KEY
pattern_id          UUID REFERENCES pattern_templates(id)
hook_type           VARCHAR(100) -- 'question', 'statement', 'visual_surprise'
optimal_duration    INTEGER -- in milliseconds
best_placement      VARCHAR(50) -- 'opening', 'middle', 'closing'
platform_effectiveness JSONB DEFAULT '{}'
demographic_performance JSONB DEFAULT '{}'
seasonal_trends     JSONB DEFAULT '{}'
```

### 3. ML Model Management Collections

#### ml_models
**Purpose**: Central registry for all ML models in the system
```sql
id                  UUID PRIMARY KEY
name                VARCHAR(255) NOT NULL
version             VARCHAR(50) NOT NULL
model_type          VARCHAR(100) -- 'classification', 'regression', 'detection'
framework           VARCHAR(50) -- 'tensorflow', 'pytorch', 'scikit-learn'
model_file_path     VARCHAR(500)
config_file_path    VARCHAR(500)
performance_metrics JSONB DEFAULT '{}'
training_dataset_id UUID REFERENCES datasets(id)
deployment_status   VARCHAR(50) DEFAULT 'development'
created_by          UUID REFERENCES users(id)
created_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
last_trained        TIMESTAMPTZ
is_active           BOOLEAN DEFAULT false
```

#### model_predictions
**Purpose**: Store and track model prediction results
```sql
id                  UUID PRIMARY KEY
model_id            UUID REFERENCES ml_models(id)
video_id            UUID REFERENCES videos(id)
prediction_type     VARCHAR(100) -- 'engagement', 'quality', 'viral_potential'
prediction_data     JSONB NOT NULL
confidence_score    DECIMAL(3,2) CHECK (0 <= confidence_score <= 1)
predicted_at        TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
actual_outcome      JSONB DEFAULT '{}'
prediction_accuracy DECIMAL(3,2)
```

#### model_training_runs
**Purpose**: Track model training history and experiments
```sql
id                  UUID PRIMARY KEY
model_id            UUID REFERENCES ml_models(id)
training_dataset_id UUID REFERENCES datasets(id)
hyperparameters     JSONB DEFAULT '{}'
training_metrics    JSONB DEFAULT '{}'
validation_metrics  JSONB DEFAULT '{}'
training_duration   INTEGER -- in seconds
started_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
completed_at        TIMESTAMPTZ
training_status     job_status DEFAULT 'pending'
artifacts_path      VARCHAR(500)
```

### 4. User Feedback & Analytics Collections

#### user_feedback
**Purpose**: Collect and manage user feedback on video content
```sql
id                  UUID PRIMARY KEY
video_id            UUID REFERENCES videos(id)
user_id             UUID REFERENCES users(id)
feedback_type       VARCHAR(50) -- 'rating', 'comment', 'suggestion'
rating_value        INTEGER CHECK (1 <= rating_value <= 5)
feedback_text       TEXT
feedback_category   VARCHAR(100) -- 'quality', 'content', 'technical'
is_anonymous        BOOLEAN DEFAULT false
metadata            JSONB DEFAULT '{}'
created_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
processed           BOOLEAN DEFAULT false
```

#### analytics_events
**Purpose**: Track user interactions and system events
```sql
id                  UUID PRIMARY KEY
event_type          VARCHAR(100) NOT NULL -- 'video_view', 'click', 'upload'
user_id             UUID REFERENCES users(id)
video_id            UUID REFERENCES videos(id)
session_id          VARCHAR(255)
event_data          JSONB DEFAULT '{}'
timestamp           TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
user_agent          TEXT
ip_address          INET
referrer            VARCHAR(500)
platform            VARCHAR(50) -- 'web', 'mobile', 'desktop'
```

#### content_performance
**Purpose**: Aggregate content performance metrics
```sql
id                  UUID PRIMARY KEY
video_id            UUID REFERENCES videos(id)
platform            VARCHAR(50) -- 'youtube', 'tiktok', 'instagram'
views_count         BIGINT DEFAULT 0
likes_count         INTEGER DEFAULT 0
shares_count        INTEGER DEFAULT 0
comments_count      INTEGER DEFAULT 0
engagement_rate     DECIMAL(5,2)
watch_time_avg      INTEGER -- in seconds
retention_curve     JSONB DEFAULT '[]'
demographic_data    JSONB DEFAULT '{}'
performance_score   DECIMAL(3,2) CHECK (0 <= performance_score <= 1)
last_updated        TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
```

### 5. Platform Optimization Collections

#### platform_configs
**Purpose**: Platform-specific optimization settings
```sql
id                  UUID PRIMARY KEY
platform_name       VARCHAR(100) NOT NULL -- 'youtube', 'tiktok', 'instagram'
config_type         VARCHAR(100) -- 'video_specs', 'optimization_rules'
config_data         JSONB NOT NULL
is_active           BOOLEAN DEFAULT true
priority_order      INTEGER DEFAULT 1
created_by          UUID REFERENCES users(id)
created_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
updated_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
```

#### optimization_results
**Purpose**: Track optimization outcomes and effectiveness
```sql
id                  UUID PRIMARY KEY
video_id            UUID REFERENCES videos(id)
platform_config_id  UUID REFERENCES platform_configs(id)
optimization_type   VARCHAR(100) -- 'aspect_ratio', 'duration', 'thumbnail'
original_value      JSONB DEFAULT '{}'
optimized_value     JSONB DEFAULT '{}'
performance_before  JSONB DEFAULT '{}'
performance_after   JSONB DEFAULT '{}'
improvement_score   DECIMAL(3,2)
applied_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
```

#### batch_jobs
**Purpose**: Manage batch processing operations
```sql
id                  UUID PRIMARY KEY
job_name            VARCHAR(255) NOT NULL
job_type            VARCHAR(100) -- 'batch_upload', 'bulk_optimization'
input_parameters    JSONB DEFAULT '{}'
total_items         INTEGER DEFAULT 0
processed_items     INTEGER DEFAULT 0
failed_items        INTEGER DEFAULT 0
status              job_status DEFAULT 'pending'
priority            job_priority DEFAULT 'medium'
created_by          UUID REFERENCES users(id)
created_at          TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
started_at          TIMESTAMPTZ
completed_at        TIMESTAMPTZ
error_log           JSONB DEFAULT '[]'
result_summary      JSONB DEFAULT '{}'
```

## Database Relationships

### Hierarchical Structure
```
videos (1) → (∞) video_segments → (∞) scene_analysis
      (1) → (∞) pattern_matches
      (1) → (∞) model_predictions
      (1) → (∞) user_feedback
      (1) → (∞) analytics_events
      (1) → (∞) content_performance
```

### Cross-Reference Relationships
```
users (1) → (∞) videos [uploaded_by]
     (1) → (∞) user_feedback
     (1) → (∞) ml_models [created_by]
     (1) → (∞) pattern_templates [created_by]

ml_models (1) → (∞) model_predictions
         (1) → (∞) model_training_runs

pattern_templates (1) → (∞) pattern_matches
                 (1) → (∞) viral_patterns

platform_configs (1) → (∞) optimization_results
```

## Performance Optimization Features

### Indexing Strategy
1. **Primary Keys**: UUID-based for distributed system compatibility
2. **Foreign Keys**: All relationships properly indexed
3. **Query Optimization**: Indexes on frequently queried columns
4. **Composite Indexes**: Multi-column indexes for complex queries
5. **Partial Indexes**: Conditional indexes for filtered queries

### Partitioning Strategy
1. **Time-Based Partitioning**: Analytics events partitioned by timestamp
2. **Hash Partitioning**: Large tables partitioned by hash for even distribution
3. **Range Partitioning**: Video data partitioned by upload date

### Caching Layers
1. **Query Result Caching**: Redis-based query result caching
2. **Computed Field Caching**: Pre-calculated metrics caching
3. **API Response Caching**: Full API response caching
4. **Static Asset Caching**: Media file caching strategy

## Security & Compliance

### Row Level Security (RLS)
- User-based data access control
- Role-based permissions system
- Multi-tenant data isolation
- Audit trail maintenance

### Encryption
- Column-level encryption for sensitive data
- At-rest encryption for all data
- In-transit encryption for data transfer
- Key management system integration

### Audit Trails
- Complete change tracking
- User action logging
- System event monitoring
- Compliance reporting capabilities

## Data Quality Framework

### Validation Rules
- Data type validation
- Business rule validation
- Referential integrity checks
- Custom validation functions

### Consistency Checks
- Cross-table consistency validation
- Temporal consistency verification
- Logical relationship validation
- Data synchronization monitoring

### Monitoring & Alerting
- Real-time data quality monitoring
- Automated anomaly detection
- Performance degradation alerts
- Data integrity notifications

## Integration Capabilities

### Real-time Features
- WebSocket connections for live updates
- Real-time subscriptions on all tables
- Presence tracking for collaborative features
- Broadcast channels for system-wide notifications

### API Endpoints
- RESTful API for all collections
- GraphQL support for complex queries
- Webhook integration for external systems
- Rate limiting and authentication

### ML Integration
- Model serving infrastructure
- Feature store integration
- Experiment tracking capabilities
- A/B testing framework support

## Success Metrics

### Performance Targets
- **Query Response Time**: Sub-100ms for 95% of queries
- **Processing Throughput**: 10K+ videos/hour
- **Uptime SLA**: 99.9% availability
- **Concurrent Users**: Support for 10-15 users

### Data Quality Metrics
- **Data Completeness**: 99.5% of required fields populated
- **Data Accuracy**: 99% accuracy for automated classifications
- **Data Consistency**: 100% referential integrity maintained
- **Processing Success Rate**: 99.9% successful job completion

### Scalability Metrics
- **Storage Capacity**: Support for petabyte-scale data
- **Horizontal Scaling**: Linear performance scaling
- **Resource Utilization**: <80% average system utilization
- **Response Time Consistency**: <5% variance in response times

---

*This documentation is automatically maintained and reflects the current production schema. For implementation details, see the technical reference guides and API documentation.*