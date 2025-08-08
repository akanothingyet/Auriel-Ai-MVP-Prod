# MCP-Supabase Architecture Flow

## System Architecture
```
┌─────────────────────────────────────────────────────────────────┐
│                        AURIEL AI MVP                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Frontend/UI                    Python Backend                   │
│  ┌─────────┐                   ┌─────────────┐                 │
│  │ Future  │                   │   52 AI     │                 │
│  │   UI    │                   │  Systems    │                 │
│  └─────────┘                   └──────┬──────┘                 │
│                                       │                         │
│                               ┌───────┴────────┐                │
│                               │  MCP Client    │                │
│                               │ (Python)       │                │
│                               └───────┬────────┘                │
│                                       │                         │
│                                    stdio                        │
│                                       │                         │
│                               ┌───────┴────────┐                │
│                               │  MCP Server    │                │
│                               │  (Node.js)     │                │
│                               └───────┬────────┘                │
└───────────────────────────────────────┼─────────────────────────┘
                                        │
                                     HTTPS
                                        │
┌───────────────────────────────────────┴─────────────────────────┐
│                          SUPABASE PRO                            │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────┐         ┌─────────────────┐               │
│  │   PostgreSQL    │         │     Storage     │               │
│  │                 │         │                 │               │
│  │  15 Tables:     │         │  5 Buckets:     │               │
│  │  - videos       │         │  - videos       │               │
│  │  - clips        │         │  - clips        │               │
│  │  - training_    │         │  - thumbnails   │               │
│  │    videos       │         │  - training-    │               │
│  │  - learned_     │         │    videos       │               │
│  │    patterns     │         │  - temp         │               │
│  │  + 11 more      │         │                 │               │
│  └─────────────────┘         └─────────────────┘               │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Video Upload Flow
```
User → Python Script → MCP Client → MCP Server → Supabase DB
         ↓
    upload_video.py
         ↓
    AurielMCPClient.upload_video_record()
         ↓
    Node.js processes request
         ↓
    INSERT INTO videos
```

### 2. Pattern Learning Flow
```
Training Video → Extract Patterns → Store Patterns → Apply to New Videos
      ↓               ↓                  ↓                ↓
training_videos → AI Analysis → learned_patterns → clip generation
```

### 3. AI Processing Flow
```
Video → Scene Detection → Object Detection → Audio Analysis → Pattern Matching
  ↓           ↓                ↓                 ↓               ↓
videos → analysis_results (multiple entries) → learned_patterns → clips
```

## MCP Tools Mapping

| Tool Name | Database Operation | Table |
|-----------|-------------------|--------|
| upload_video_record | INSERT | videos |
| get_training_videos | SELECT | training_videos |
| save_analysis_results | INSERT | analysis_results |
| update_video_status | UPDATE | videos |
| get_learned_patterns | SELECT | learned_patterns |
| store_extracted_patterns | INSERT | learned_patterns |
| upload_training_video | INSERT | training_videos |
| save_performance_metrics | INSERT | performance_metrics |
| save_viral_prediction | INSERT | viral_predictions |
| store_features | INSERT | feature_store |
| save_ab_test_result | INSERT | ab_test_results |
| track_system_performance | INSERT | system_performance |

## File System Structure
```
auriel-ai-mvp/
├── mcp-server/
│   ├── server.js          ← MCP Server (13 tools)
│   ├── .env              ← Supabase credentials
│   └── package.json
├── src/
│   ├── core/
│   │   └── mcp_client.py ← Python MCP Client
│   ├── agents/
│   │   └── ai_ml/        ← 52 AI Systems
│   └── video_processing/
│       ├── ai_learning_integration.py
│       ├── training_video_processor.py
│       └── learning_pipeline_integration.py
├── migration/
│   ├── 01_create_schema.sql
│   ├── 02_rls_policies.sql
│   ├── 03_storage_policies.sql
│   ├── 04_ai_schema_updates.sql     ← AI tables
│   └── 05_mcp_server_updates.js     ← New tools
├── upload_video.py
├── upload_training_video.py
├── batch_upload_videos.py
└── requirements_ai_complete.txt     ← All AI deps
```

## Pattern Types (30+)
- Visual: hook, color_scheme, composition, movement
- Audio: music_hook, voice_style, sound_effect, beat_pattern
- Emotional: emotional_arc, peak_emotion, sentiment_flow
- Engagement: hook_pattern, retention_pattern, viral_moment
- Advanced: music_movement_sync, speech_emotion, failure_pattern

## Analyzer Types (36)
Original 16 + 20 new AI analyzers including:
- audio_intelligence
- brand_consistency
- caption_generation
- face_emotion_intelligence
- viral_predictor
- trend_forecasting
- And more...
