"""
Phase 2 Integration Test Suite
Comprehensive tests for all Phase 2 features including collections, relationships, and extensions
"""

import pytest
import asyncio
import asyncpg
import aiohttp
from datetime import datetime, timedelta
import json
import uuid
from typing import Dict, List, Any
import numpy as np

# Test configuration
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/auriel_ai"
DIRECTUS_URL = "http://localhost:8055"
DIRECTUS_TOKEN = "your-directus-token"  # Replace with actual token


class TestPhase2Integration:
    """Integration tests for Phase 2 complete implementation"""
    
    @pytest.fixture(scope="class")
    async def db_pool(self):
        """Create database connection pool"""
        pool = await asyncpg.create_pool(DATABASE_URL, min_size=5, max_size=20)
        yield pool
        await pool.close()
    
    @pytest.fixture(scope="class")
    async def http_session(self):
        """Create HTTP session for Directus API"""
        session = aiohttp.ClientSession(
            headers={"Authorization": f"Bearer {DIRECTUS_TOKEN}"}
        )
        yield session
        await session.close()
    
    async def test_complete_video_analysis_workflow(self, db_pool, http_session):
        """Test complete video analysis workflow from upload to results"""
        async with db_pool.acquire() as conn:
            # 1. Create test user
            user_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO users (id, email, first_name, last_name, status)
                VALUES ($1, $2, $3, $4, 'active')
            """, user_id, "test@auriel.ai", "Test", "User")
            
            # 2. Create video project
            project_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO video_projects (
                    id, user_id, title, description, source_file_path,
                    video_metadata, status
                ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, 'processing')
            """, project_id, user_id, "Test Video Project",
                "Integration test video", "/test/video.mp4",
                json.dumps({
                    "duration": 120000,
                    "fps": 30,
                    "resolution": "1920x1080",
                    "bitrate": 5000000
                }))
            
            # 3. Create video segments
            segments = []
            segment_types = ['intro', 'main_content', 'highlight', 'outro']
            
            for i, seg_type in enumerate(segment_types):
                segment_id = str(uuid.uuid4())
                start_time = i * 30000
                end_time = (i + 1) * 30000
                
                await conn.execute("""
                    INSERT INTO video_segments (
                        id, video_project_id, segment_number, start_time_ms,
                        end_time_ms, segment_type, engagement_score
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                """, segment_id, project_id, i + 1, start_time,
                    end_time, seg_type, np.random.uniform(0.6, 0.95))
                
                segments.append(segment_id)
            
            # 4. Create scene analysis for each segment
            for segment_id in segments:
                for scene_num in range(1, 4):
                    scene_id = str(uuid.uuid4())
                    await conn.execute("""
                        INSERT INTO scene_analysis (
                            id, segment_id, scene_number, scene_type,
                            lighting_conditions, camera_movement, shot_type,
                            detected_faces, viral_potential_score
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    """, scene_id, segment_id, scene_num,
                        np.random.choice(['action', 'dialogue', 'montage']),
                        np.random.choice(['bright', 'natural', 'dark']),
                        np.random.choice(['static', 'pan', 'tracking']),
                        np.random.choice(['wide', 'medium', 'close-up']),
                        np.random.randint(0, 5),
                        np.random.uniform(0.5, 0.95))
            
            # 5. Create audio analysis
            audio_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO audio_analysis (
                    id, video_project_id, analysis_type, duration_ms,
                    audio_quality_score, speech_clarity_score,
                    music_match_score, language_detected
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, audio_id, project_id, 'full_video', 120000,
                0.92, 0.88, 0.85, 'en')
            
            # 6. Create pattern detections
            # First, create some patterns
            patterns = []
            pattern_types = [
                ('HOOK_001', 'Emotional Hook', 'engagement'),
                ('VISUAL_001', 'Fast Cuts', 'visual'),
                ('AUDIO_001', 'Beat Drop', 'audio')
            ]
            
            for code, name, category in pattern_types:
                pattern_id = str(uuid.uuid4())
                await conn.execute("""
                    INSERT INTO pattern_library (
                        id, pattern_code, pattern_name, pattern_category,
                        confidence_threshold, success_rate
                    ) VALUES ($1, $2, $3, $4, $5, $6)
                """, pattern_id, code, name, category, 0.75,
                    np.random.uniform(0.65, 0.90))
                patterns.append(pattern_id)
            
            # Detect patterns in video
            for pattern_id in patterns:
                for i in range(np.random.randint(1, 4)):
                    detection_id = str(uuid.uuid4())
                    start_ms = np.random.randint(0, 100000)
                    
                    await conn.execute("""
                        INSERT INTO pattern_detections (
                            id, pattern_id, video_project_id,
                            segment_id, start_time_ms, end_time_ms,
                            confidence_score, pattern_strength
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """, detection_id, pattern_id, project_id,
                        np.random.choice(segments), start_ms,
                        start_ms + np.random.randint(2000, 10000),
                        np.random.uniform(0.7, 0.95),
                        np.random.uniform(0.6, 0.90))
            
            # 7. Create AI analysis result
            analysis_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO ai_analysis (
                    id, video_id, analysis_type, confidence_score,
                    processing_time_ms, ai_model_version, status,
                    results
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb)
            """, analysis_id, project_id, 'comprehensive',
                0.89, 3500, 'v2.0.0', 'completed',
                json.dumps({
                    "viral_potential": 0.87,
                    "optimal_platforms": ["tiktok", "instagram"],
                    "recommended_edits": ["shorten_intro", "add_captions"],
                    "detected_patterns": ["HOOK_001", "VISUAL_001"]
                }))
            
            # 8. Verify complete workflow
            result = await conn.fetchrow("""
                SELECT 
                    vp.title,
                    COUNT(DISTINCT vs.id) as segment_count,
                    COUNT(DISTINCT sa.id) as scene_count,
                    COUNT(DISTINCT pd.id) as pattern_count,
                    EXISTS(SELECT 1 FROM audio_analysis WHERE video_project_id = vp.id) as has_audio,
                    EXISTS(SELECT 1 FROM ai_analysis WHERE video_id = vp.id) as has_ai_analysis
                FROM video_projects vp
                LEFT JOIN video_segments vs ON vs.video_project_id = vp.id
                LEFT JOIN scene_analysis sa ON sa.segment_id = vs.id
                LEFT JOIN pattern_detections pd ON pd.video_project_id = vp.id
                WHERE vp.id = $1
                GROUP BY vp.id, vp.title
            """, project_id)
            
            assert result['segment_count'] == 4
            assert result['scene_count'] == 12  # 4 segments * 3 scenes each
            assert result['pattern_count'] > 0
            assert result['has_audio'] is True
            assert result['has_ai_analysis'] is True
    
    async def test_ml_model_lifecycle(self, db_pool):
        """Test complete ML model lifecycle from creation to deployment"""
        async with db_pool.acquire() as conn:
            # 1. Create ML model
            model_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO ml_models (
                    id, model_code, model_name, intelligence_system,
                    model_type, architecture, version, status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, model_id, 'TEST_MODEL_001', 'Test Vision Model',
                'visual_intelligence', 'classification', 'cnn',
                '1.0.0', 'development')
            
            # 2. Create experiment
            experiment_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO model_experiments (
                    id, experiment_name, model_id, experiment_type,
                    hypothesis, primary_metric, experiment_status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, experiment_id, 'Hyperparameter Optimization',
                model_id, 'hyperparameter_tuning',
                'Increasing learning rate will improve convergence',
                'accuracy', 'created')
            
            # 3. Complete experiment
            await conn.execute("""
                UPDATE model_experiments
                SET experiment_status = 'completed',
                    best_score = 0.945,
                    baseline_score = 0.920,
                    improvement_percentage = 2.72,
                    results = $1::jsonb
                WHERE id = $2
            """, json.dumps({
                "best_params": {"learning_rate": 0.001, "batch_size": 32},
                "validation_accuracy": 0.945,
                "test_accuracy": 0.942
            }), experiment_id)
            
            # 4. Create model version
            version_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO model_versions (
                    id, model_id, version_number, version_tag,
                    training_duration_hours, performance_improvement,
                    is_current
                ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7)
            """, version_id, model_id, '1.0.0', 'stable',
                24.5, json.dumps({"accuracy": "+2.5%", "latency": "-15%"}),
                True)
            
            # 5. Deploy model
            deployment_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO model_deployments (
                    id, model_version_id, deployment_name, environment,
                    deployment_type, deployment_status, health_status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, deployment_id, version_id, 'Production Vision Model',
                'production', 'api', 'active', 'healthy')
            
            # 6. Log inference
            for i in range(10):
                inference_id = str(uuid.uuid4())
                await conn.execute("""
                    INSERT INTO model_inference_logs (
                        id, deployment_id, request_id, inference_time_ms,
                        status, confidence_scores
                    ) VALUES ($1, $2, $3, $4, $5, $6::jsonb)
                """, str(uuid.uuid4()), deployment_id, inference_id,
                    np.random.randint(20, 60), 'success',
                    json.dumps({"primary": 0.92, "secondary": 0.08}))
            
            # 7. Collect feedback
            feedback_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO model_feedback (
                    id, model_id, deployment_id, feedback_type,
                    feedback_source, rating, is_correct
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, feedback_id, model_id, deployment_id,
                'accuracy', 'user', 5, True)
            
            # 8. Generate performance summary
            await conn.execute("""
                INSERT INTO model_performance_summary (
                    id, model_id, deployment_id, summary_date,
                    total_inferences, successful_inferences,
                    average_latency_ms, accuracy_score
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, str(uuid.uuid4()), model_id, deployment_id,
                datetime.now().date(), 1000, 985, 35.5, 0.985)
            
            # Verify lifecycle
            result = await conn.fetchrow("""
                SELECT 
                    m.model_name,
                    m.status,
                    COUNT(DISTINCT mv.id) as version_count,
                    COUNT(DISTINCT md.id) as deployment_count,
                    COUNT(DISTINCT me.id) as experiment_count,
                    EXISTS(SELECT 1 FROM model_feedback WHERE model_id = m.id) as has_feedback
                FROM ml_models m
                LEFT JOIN model_versions mv ON mv.model_id = m.id
                LEFT JOIN model_deployments md ON md.model_version_id = mv.id
                LEFT JOIN model_experiments me ON me.model_id = m.id
                WHERE m.id = $1
                GROUP BY m.id, m.model_name, m.status
            """, model_id)
            
            assert result['version_count'] == 1
            assert result['deployment_count'] == 1
            assert result['experiment_count'] == 1
            assert result['has_feedback'] is True
    
    async def test_user_analytics_tracking(self, db_pool):
        """Test user analytics and behavior tracking"""
        async with db_pool.acquire() as conn:
            # Create test user
            user_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO users (id, email, first_name, last_name, status)
                VALUES ($1, $2, $3, $4, 'active')
            """, user_id, "analytics@test.com", "Analytics", "User")
            
            # Create session
            session_id = str(uuid.uuid4())
            
            # Track various events
            events = [
                ('page_view', 'navigation', 'view_dashboard', 'Dashboard'),
                ('video_upload', 'creation', 'upload_started', 'Upload Video'),
                ('clip_generation', 'creation', 'generate_clips', 'AI Generation'),
                ('export', 'export', 'export_clip', 'Export to TikTok')
            ]
            
            for event_type, category, action, label in events:
                await conn.execute("""
                    INSERT INTO user_analytics (
                        id, user_id, session_id, event_type, event_category,
                        event_action, event_label, device_type, country_code
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """, str(uuid.uuid4()), user_id, session_id,
                    event_type, category, action, label, 'desktop', 'US')
            
            # Create user preferences
            await conn.execute("""
                INSERT INTO user_preferences (
                    id, user_id, preference_category, theme,
                    ai_creativity_level, target_platforms
                ) VALUES ($1, $2, $3, $4, $5, $6::jsonb)
            """, str(uuid.uuid4()), user_id, 'ui', 'dark',
                8, json.dumps(["tiktok", "instagram"]))
            
            # Track content performance
            content_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO content_performance (
                    id, content_id, content_type, user_id, platform,
                    views_count, likes_count, engagement_rate, virality_score
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, str(uuid.uuid4()), content_id, 'generated_clip',
                user_id, 'tiktok', 150000, 12000, 8.0, 0.92)
            
            # Create feedback survey
            await conn.execute("""
                INSERT INTO feedback_surveys (
                    id, survey_type, user_id, session_id,
                    nps_score, satisfaction_score, general_comments
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, str(uuid.uuid4()), 'nps', user_id, session_id,
                9, 5, "Great AI capabilities!")
            
            # Verify analytics
            result = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT ua.event_type) as event_types,
                    EXISTS(SELECT 1 FROM user_preferences WHERE user_id = $1) as has_preferences,
                    EXISTS(SELECT 1 FROM content_performance WHERE user_id = $1) as has_content,
                    EXISTS(SELECT 1 FROM feedback_surveys WHERE user_id = $1) as has_feedback
                FROM user_analytics ua
                WHERE ua.user_id = $1
            """, user_id)
            
            assert result['event_types'] == 4
            assert result['has_preferences'] is True
            assert result['has_content'] is True
            assert result['has_feedback'] is True
    
    async def test_platform_optimization_monitoring(self, db_pool):
        """Test platform optimization and monitoring features"""
        async with db_pool.acquire() as conn:
            # 1. Create resource optimization entry
            opt_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO resource_optimization (
                    id, optimization_type, resource_category,
                    measurement_period, peak_usage, average_usage,
                    performance_score, cost_per_unit, total_cost
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, opt_id, 'compute', 'gpu', 'hour',
                85.5, 72.3, 0.88, 0.50, 36.15)
            
            # 2. Track platform health
            for service in ['api', 'ml_inference', 'video_processing']:
                await conn.execute("""
                    INSERT INTO platform_health_metrics (
                        id, metric_name, metric_category, service_name,
                        current_value, unit, health_status
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                """, str(uuid.uuid4()), f'{service}_response_time',
                    'performance', service,
                    np.random.uniform(20, 100), 'ms',
                    'healthy' if np.random.random() > 0.2 else 'warning')
            
            # 3. Create performance benchmark
            benchmark_id = str(uuid.uuid4())
            await conn.execute("""
                INSERT INTO performance_benchmarks (
                    id, benchmark_name, benchmark_category, benchmark_version,
                    execution_time_ms, throughput_value, throughput_unit,
                    accuracy_score, success_rate
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, benchmark_id, 'Vision Model Inference', 'ai_model', '2.0',
                35.5, 28.5, 'inferences/sec', 0.945, 0.985)
            
            # 4. Track optimization history
            await conn.execute("""
                INSERT INTO optimization_history (
                    id, optimization_id, action_taken, action_category,
                    improvement_percentage, monthly_savings
                ) VALUES ($1, $2, $3, $4, $5, $6)
            """, str(uuid.uuid4()), opt_id, 'Enabled GPU auto-scaling',
                'scaling', 15.5, 250.00)
            
            # 5. Monitor SLA
            await conn.execute("""
                INSERT INTO platform_sla_tracking (
                    id, service_name, sla_metric, sla_target, sla_unit,
                    measurement_period_start, measurement_period_end,
                    actual_value, sla_met
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """, str(uuid.uuid4()), 'api', 'uptime', 99.9, 'percentage',
                datetime.now() - timedelta(days=30), datetime.now(),
                99.95, True)
            
            # Verify monitoring
            result = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT service_name) as monitored_services,
                    AVG(CASE WHEN health_status = 'healthy' THEN 1 ELSE 0 END) as health_ratio
                FROM platform_health_metrics
            """)
            
            assert result['monitored_services'] >= 3
            assert result['health_ratio'] > 0.5


@pytest.mark.asyncio
class TestPhase2Performance:
    """Performance and load tests for Phase 2"""
    
    async def test_bulk_pattern_detection_performance(self, db_pool):
        """Test performance of bulk pattern detection operations"""
        async with db_pool.acquire() as conn:
            # Create test data
            project_id = str(uuid.uuid4())
            pattern_ids = []
            
            # Create patterns
            for i in range(50):
                pattern_id = str(uuid.uuid4())
                await conn.execute("""
                    INSERT INTO pattern_library (
                        id, pattern_code, pattern_name, pattern_category
                    ) VALUES ($1, $2, $3, $4)
                """, pattern_id, f'PERF_TEST_{i}', f'Performance Test {i}',
                    np.random.choice(['visual', 'audio', 'engagement']))
                pattern_ids.append(pattern_id)
            
            # Measure bulk detection insert
            import time
            detections = []
            for _ in range(1000):
                detections.append((
                    str(uuid.uuid4()),
                    np.random.choice(pattern_ids),
                    project_id,
                    np.random.randint(0, 120000),
                    np.random.randint(0, 120000),
                    np.random.uniform(0.7, 0.95)
                ))
            
            start_time = time.time()
            await conn.executemany("""
                INSERT INTO pattern_detections (
                    id, pattern_id, video_project_id,
                    start_time_ms, end_time_ms, confidence_score
                ) VALUES ($1, $2, $3, $4, $5, $6)
            """, detections)
            insert_time = time.time() - start_time
            
            # Test query performance
            start_time = time.time()
            results = await conn.fetch("""
                SELECT 
                    p.pattern_name,
                    COUNT(pd.id) as detection_count,
                    AVG(pd.confidence_score) as avg_confidence
                FROM pattern_detections pd
                JOIN pattern_library p ON pd.pattern_id = p.id
                WHERE pd.video_project_id = $1
                GROUP BY p.pattern_name
                ORDER BY detection_count DESC
            """, project_id)
            query_time = time.time() - start_time
            
            assert insert_time < 5.0  # Should insert 1000 records in under 5 seconds
            assert query_time < 0.5   # Should query aggregates in under 500ms
            assert len(results) > 0
    
    async def test_real_time_metrics_performance(self, db_pool):
        """Test real-time metrics update performance"""
        async with db_pool.acquire() as conn:
            # Simulate high-frequency metric updates
            import time
            metrics = []
            
            for i in range(100):
                metrics.append((
                    str(uuid.uuid4()),
                    f'metric_{i % 10}',
                    'performance',
                    f'service_{i % 5}',
                    np.random.uniform(0, 100),
                    'ms',
                    np.random.choice(['healthy', 'warning', 'critical'])
                ))
            
            start_time = time.time()
            await conn.executemany("""
                INSERT INTO platform_health_metrics (
                    id, metric_name, metric_category, service_name,
                    current_value, unit, health_status
                ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, metrics)
            
            # Test anomaly detection query
            anomaly_result = await conn.fetch("""
                WITH metric_stats AS (
                    SELECT 
                        metric_name,
                        AVG(current_value) as avg_value,
                        STDDEV(current_value) as std_dev
                    FROM platform_health_metrics
                    GROUP BY metric_name
                )
                SELECT 
                    phm.metric_name,
                    phm.current_value,
                    ms.avg_value,
                    ABS(phm.current_value - ms.avg_value) / NULLIF(ms.std_dev, 0) as z_score
                FROM platform_health_metrics phm
                JOIN metric_stats ms ON phm.metric_name = ms.metric_name
                WHERE ABS(phm.current_value - ms.avg_value) > 2 * ms.std_dev
            """)
            
            total_time = time.time() - start_time
            
            assert total_time < 1.0  # Should complete in under 1 second
            
            
if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])