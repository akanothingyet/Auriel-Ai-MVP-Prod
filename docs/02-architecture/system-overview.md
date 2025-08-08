# Auriel AI MVP - Complete System Breakdown & Supabase Integration

## 🚀 Project Overview
**Auriel AI** is an AI-powered video editing assistant with 52 AI systems that learns from successful content to automatically create viral-worthy clips. It analyzes uploaded videos, extracts patterns from high-performing content, and generates platform-optimized clips.

## 🗄️ Supabase Configuration

### Database URL & Credentials
- **Project URL**: `https://ryaslcbcnlufyrrszusg.supabase.co`
- **Location**: `mcp-server/.env`
- **Tables**: 15 total (9 core + 6 AI-specific)

### Storage Buckets (5 Total)
1. `videos` - Original uploaded videos (private)
2. `clips` - Generated clips (public)
3. `thumbnails` - Video thumbnails (public)
4. `training-videos` - Viral content for learning (private)
5. `temp` - Temporary processing files (private)

## 📁 Critical File Locations

### MCP/Supabase Integration Files
```
auriel-ai-mvp/
├── mcp-server/
│   ├── server.js          # MCP server with 13 tools
│   ├── .env               # Supabase credentials
│   └── package.json       # Node dependencies
├── src/
│   └── core/
│       └── mcp_client.py  # Python MCP client (class: AurielMCPClient)
└── migration/
    ├── 01_create_schema.sql      # Core database schema
    ├── 02_rls_policies.sql       # Row-level security
    ├── 03_storage_policies.sql   # Storage access control
    ├── 04_ai_schema_updates.sql  # AI-specific tables
    └── 05_mcp_server_updates.js  # Additional MCP tools
```

## 🗃️ Database Schema

### Core Tables (9)
1. **users** - User accounts with UUID primary keys
2. **videos** - Main video storage and processing queue
3. **analysis_results** - AI analysis outputs (36 analyzer types)
4. **clips** - Generated clips with viral scores
5. **training_videos** - Successful videos for pattern learning
6. **learned_patterns** - Extracted patterns (30+ types)
7. **processing_queue** - Job management
8. **user_settings** - User preferences
9. **clip_performance** - Performance tracking

### AI-Specific Tables (6) - Added in migration
10. **performance_metrics** - Detailed clip analytics
11. **system_performance** - System-wide metrics
12. **viral_predictions** - AI viral predictions
13. **feature_store** - ML feature storage
14. **model_versions** - Model version control
15. **ab_test_results** - A/B testing data

## 🧠 MCP Tools Available (13 Total)

### Original Tools (8)
1. `upload_video_record` - Create video records
2. `get_training_videos` - Retrieve training videos
3. `save_analysis_results` - Store AI analysis
4. `update_video_status` - Update processing status
5. `get_training_video_details` - Detailed video info
6. `get_learned_patterns` - Retrieve patterns
7. `store_extracted_patterns` - Save patterns
8. `upload_training_video` - Add training videos

### New AI Tools (5) - Need to be added from migration/05_mcp_server_updates.js
9. `save_performance_metrics` - Track performance
10. `save_viral_prediction` - Store predictions
11. `store_features` - ML feature storage
12. `save_ab_test_result` - A/B test results
13. `track_system_performance` - System metrics

## 🤖 52 AI Systems Installation

### Installation Categories & Commands

**🎬 Video Analysis & Detection (12 Systems)**
```bash
pip install scenedetect[opencv]          # PySceneDetect
pip install yolox                        # YOLOX object detection
git clone https://github.com/ifzhang/ByteTrack.git  # ByteTrack
pip install mmaction2                    # MMAction2
pip install insightface                  # InsightFace
pip install deepface                     # DeepFace
pip install paddlepaddle paddleocr       # PaddleOCR
pip install opencv-python scikit-learn   # Custom OpenCV
pip install faiss-cpu                    # FAISS
pip install transformers                 # BERT & Transformers
```

**🎵 Audio Intelligence (10 Systems)**
```bash
pip install librosa                      # Librosa
pip install pyacoustid                   # Chromaprint
pip install webrtcvad pyAudioAnalysis    # WebRTC VAD
pip install openai-whisper               # OpenAI Whisper
pip install essentia                     # Essentia (AGPL license)
pip install demucs                       # Demucs
pip install pydub                        # PyDub
pip install soundfile scipy              # Audio processing
```

**📊 Content Intelligence & Prediction (10 Systems)**
```bash
pip install tensorflow xgboost           # Custom Ensemble
pip install prophet                      # Prophet
pip install open_clip_torch              # OpenCLIP
# Custom implementations for others
```

**✨ Content Creation & Enhancement (8 Systems)**
```bash
pip install transformers                 # Llama/Mistral
pip install diffusers                    # Stable Diffusion
pip install opencv-python                # OpenCV
pip install PyOpenColorIO                # Color grading
pip install ffmpeg-python moviepy        # Video editing
```

**🔍 Discovery & Optimization (6 Systems)**
```bash
pip install implicit                     # Recommendations
pip install scipy statsmodels            # Time series
# Custom implementations for others
```

**🛡️ Safety & Compliance (2 Systems)**
```bash
pip install nudenet transformers         # Content moderation
# Custom rules engine
```

**📈 Analytics & Testing (4 Systems)**
```bash
pip install prometheus-client grafana-api # Monitoring
pip install ray                          # Performance
pip install pytest                       # Testing
```

### Complete Installation Script
```bash
# Create a requirements.txt with all dependencies
pip install -r requirements_ai_complete.txt
```

## 📊 Viral Metrics & Customization

### Current Viral Score Calculation
Located in: `upload_training_video.py`

```python
def calculate_viral_score(views, likes, shares, platform):
    engagement_rate = ((likes + shares) / views * 100) if views > 0 else 0
    
    platform_multipliers = {
        'tiktok': 1.2,
        'instagram': 1.0,
        'youtube': 0.9,
        'twitter': 1.1,
        'linkedin': 0.8
    }
```

### SQL Customization for Viral Metrics

To modify viral scoring in SQL Editor:

```sql
-- 1. Add custom metrics columns to training_videos
ALTER TABLE training_videos ADD COLUMN IF NOT EXISTS 
    comments INTEGER DEFAULT 0,
    saves INTEGER DEFAULT 0,
    watch_time_seconds FLOAT DEFAULT 0,
    completion_rate FLOAT DEFAULT 0,
    click_through_rate FLOAT DEFAULT 0;

-- 2. Create a viral score calculation function
CREATE OR REPLACE FUNCTION calculate_viral_score(
    p_views INTEGER,
    p_likes INTEGER,
    p_shares INTEGER,
    p_comments INTEGER,
    p_saves INTEGER,
    p_completion_rate FLOAT,
    p_platform TEXT
) RETURNS FLOAT AS $$
DECLARE
    engagement_rate FLOAT;
    platform_multiplier FLOAT;
    viral_score FLOAT;
BEGIN
    -- Calculate engagement rate with custom weights
    engagement_rate := CASE 
        WHEN p_views > 0 THEN 
            ((p_likes * 1.0 + p_shares * 2.0 + p_comments * 1.5 + p_saves * 3.0) / p_views * 100)
        ELSE 0
    END;
    
    -- Platform-specific multipliers
    platform_multiplier := CASE p_platform
        WHEN 'tiktok' THEN 1.2
        WHEN 'instagram' THEN 1.0
        WHEN 'youtube' THEN 0.9
        WHEN 'twitter' THEN 1.1
        WHEN 'linkedin' THEN 0.8
        ELSE 1.0
    END;
    
    -- Calculate viral score with completion rate bonus
    viral_score := (engagement_rate * 10 * platform_multiplier) + (p_completion_rate * 20);
    
    -- View count bonus
    IF p_views > 1000000 THEN
        viral_score := viral_score * 1.5;
    ELSIF p_views > 100000 THEN
        viral_score := viral_score * 1.2;
    END IF;
    
    RETURN LEAST(100, viral_score);
END;
$$ LANGUAGE plpgsql;

-- 3. Create a view for viral analysis
CREATE OR REPLACE VIEW viral_content_analysis AS
SELECT 
    tv.*,
    calculate_viral_score(
        tv.views, 
        tv.likes, 
        tv.shares, 
        COALESCE((tv.performance_data->>'comments')::INTEGER, 0),
        COALESCE((tv.performance_data->>'saves')::INTEGER, 0),
        COALESCE((tv.performance_data->>'completion_rate')::FLOAT, 0),
        tv.platform
    ) as calculated_viral_score,
    CASE 
        WHEN tv.viral_score >= 80 THEN 'viral'
        WHEN tv.viral_score >= 60 THEN 'highly_engaging'
        WHEN tv.viral_score >= 40 THEN 'moderate'
        ELSE 'low_engagement'
    END as performance_tier
FROM training_videos tv;

-- 4. Pattern extraction based on viral tiers
CREATE OR REPLACE FUNCTION extract_viral_patterns()
RETURNS TABLE(
    pattern_type TEXT,
    platform TEXT,
    avg_viral_score FLOAT,
    common_elements JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'high_performance' as pattern_type,
        tv.platform,
        AVG(tv.viral_score) as avg_viral_score,
        jsonb_agg(DISTINCT tv.extracted_patterns) as common_elements
    FROM training_videos tv
    WHERE tv.viral_score >= 70
    GROUP BY tv.platform;
END;
$$ LANGUAGE plpgsql;
```

## 🔧 Key Integration Points

### 1. Video Processing Pipeline
```
User Upload → MCP Client → Supabase DB → AI Processing → Pattern Extraction → Clip Generation
```

### 2. Learning Pipeline
```
Training Videos → Pattern Extraction → Pattern Database → AI Model Updates → Improved Predictions
```

### 3. File Processing Flow
- **Input**: `src/video_processing/input/handler.py`
- **AI Analysis**: `src/agents/ai_ml/` (52 systems)
- **Pattern Learning**: `src/video_processing/learning_pipeline_integration.py`
- **Output**: Generated clips in Supabase storage

## 📝 Important Scripts

### Testing & Verification
- `test_simple_connection.py` - Test MCP connection
- `test_ai_windows.py` - Test AI integration (requires numpy)
- `add_test_video.py` - Add test training video

### Video Upload Scripts
- `upload_video.py` - Upload single video for processing
- `upload_training_video.py` - Upload viral content for learning
- `batch_upload_videos.py` - Batch upload from folder

## 🚨 Critical Notes

1. **User ID**: Currently using test UUID: `123e4567-e89b-12d3-a456-426614174000`
2. **File Storage**: Database records created, actual file upload to Supabase storage needs implementation
3. **AI Processing**: Requires installation of AI libraries to function
4. **Pattern Types**: 30+ types defined, expandable via SQL
5. **Analyzer Types**: 36 types supported, expandable via SQL

## 🔄 Next Steps for Full Implementation

1. **Install AI Libraries**: Run all pip install commands or create comprehensive requirements.txt
2. **Update MCP Server**: Add the 5 new tools from migration file
3. **Implement File Upload**: Connect to Supabase storage for actual video files
4. **Start AI Pipeline**: Run the processing pipeline to analyze videos
5. **Custom Metrics**: Modify SQL functions for your viral scoring needs

## 🎯 System Capabilities When Fully Deployed

- Process 1000s of videos daily
- Extract patterns from viral content
- Generate platform-optimized clips
- A/B test different approaches
- Continuously learn and improve
- Track performance across platforms
- Predict viral potential before posting

This system is designed to be the most comprehensive AI-powered video optimization platform, learning from success to create success.
