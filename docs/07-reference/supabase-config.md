# Supabase Configuration Summary for Auriel AI

## 🔑 Connection Details
- **Project URL**: `https://ryaslcbcnlufyrrszusg.supabase.co`
- **Credentials Location**: `mcp-server/.env`
- **Connection Method**: MCP (Model Context Protocol) Server

## 📊 Database Structure

### Tables (15 Total)

**Core Tables (9):**
1. `users` - User accounts
2. `videos` - Videos for processing
3. `analysis_results` - AI analysis outputs
4. `clips` - Generated clips
5. `training_videos` - Viral content for learning
6. `learned_patterns` - Extracted patterns
7. `processing_queue` - Job queue
8. `user_settings` - User preferences
9. `clip_performance` - Performance metrics

**AI Tables (6):**
10. `performance_metrics` - Detailed analytics
11. `system_performance` - System metrics
12. `viral_predictions` - AI predictions
13. `feature_store` - ML features
14. `model_versions` - Model tracking
15. `ab_test_results` - A/B testing

### Key Columns to Remember

**training_videos:**
- `video_url` (required)
- `viral_score` (0-100)
- `engagement_rate` (percentage)
- `performance_data` (JSONB)
- `extracted_patterns` (JSONB)

**learned_patterns:**
- `pattern_type` (30+ types)
- `pattern_data` (JSONB)
- `success_rate` (0-1)
- `metadata` (JSONB)

## 🗂️ Storage Buckets (5)
1. `videos` - Private, original videos
2. `clips` - Public, generated clips
3. `thumbnails` - Public, video thumbnails
4. `training-videos` - Private, viral content
5. `temp` - Private, temporary files

## 🔧 MCP Tools Available

**Video Operations:**
- `upload_video_record`
- `update_video_status`
- `get_training_videos`
- `upload_training_video`

**AI Operations:**
- `save_analysis_results`
- `get_learned_patterns`
- `store_extracted_patterns`

**To Be Added:**
- `save_performance_metrics`
- `save_viral_prediction`
- `store_features`
- `save_ab_test_result`
- `track_system_performance`

## 🎯 Pattern Types (30+)
```
'hook', 'transition', 'audio', 'visual', 'text',
'duration', 'color', 'emotion', 'pacing', 'style',
'engagement', 'viral', 'platform_specific', 'timing',
'visual_hook', 'color_scheme', 'composition', 'movement',
'music_hook', 'voice_style', 'sound_effect', 'beat_pattern',
'emotional_arc', 'peak_emotion', 'sentiment_flow',
'hook_pattern', 'retention_pattern', 'viral_moment',
'music_movement_sync', 'speech_emotion', 'temporal',
'failure_pattern', 'success_pattern', 'trend_alignment'
```

## 🔍 Analyzer Types (36)
```
'scene_detector', 'face_recognition', 'audio_analyzer',
'motion_tracker', 'emotion_detector', 'text_extractor',
'color_analyzer', 'object_detector', 'trend_analyzer',
'music_matcher', 'speech_analyzer', 'action_detector',
'viral_predictor', 'edit_suggester', 'quality_scorer',
'export_optimizer', 'audio_intelligence', 'audio_source_separation',
'brand_consistency', 'caption_generation', 'color_grading_intelligence',
'contextual_transcription', 'duration_intelligence', 'face_emotion_intelligence',
'hashtag_intelligence', 'intelligent_effects', 'loop_optimization',
'multi_modal_understanding', 'object_tracking', 'platform_intelligence',
'quality_prediction', 'scene_motion_intelligence', 'thumbnail_intelligence',
'transcription_intelligence', 'trend_forecasting', 'visual_learning'
```

## 🔐 Security
- Row Level Security (RLS) enabled on all tables
- Users can only access their own data
- Storage policies restrict file access by user
- Service role key for backend operations

## 📈 Custom Viral Scoring

**Quick SQL Template:**
```sql
CREATE OR REPLACE FUNCTION calculate_viral_score(
    views INT, likes INT, shares INT, platform TEXT
) RETURNS FLOAT AS $$
BEGIN
    -- Your formula here
    RETURN ((likes + shares * 2) / GREATEST(views, 1) * 100);
END;
$$ LANGUAGE plpgsql;
```

## 🚀 Quick Commands

**Check Connection:**
```bash
python test_simple_connection.py
```

**View in Supabase:**
1. Table Editor → View all data
2. SQL Editor → Run custom queries
3. Storage → Manage files
4. Logs → Monitor activity

## 💾 Data Flow
```
Python Script → MCP Client → MCP Server → Supabase
     ↓              ↓            ↓           ↓
upload_video → call_tool → server.js → PostgreSQL
```

This Supabase instance is configured for enterprise-scale AI video processing with comprehensive analytics and learning capabilities.
