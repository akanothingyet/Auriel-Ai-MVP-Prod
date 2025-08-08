"""
Phase 2 Collections Test Suite
Tests all 22+ collections created in Phase 2.1 and their relationships
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
import json
import uuid
from typing import Dict, List, Any

import asyncpg
from faker import Faker

# Test configuration
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/auriel_ai"
fake = Faker()


class TestPhase2Collections:
    """Comprehensive tests for Phase 2 collections"""
    
    @pytest.fixture(scope="class")
    async def db_pool(self):
        """Create database connection pool"""
        pool = await asyncpg.create_pool(DATABASE_URL, min_size=5, max_size=20)
        yield pool
        await pool.close()
    
    @pytest.fixture(scope="function")
    async def db_conn(self, db_pool):
        """Get database connection from pool"""
        async with db_pool.acquire() as conn:
            # Start transaction for test isolation
            tr = conn.transaction()
            await tr.start()
            yield conn
            # Rollback to keep tests isolated
            await tr.rollback()
    
    @pytest.fixture
    async def test_user(self, db_conn):
        """Create a test user"""
        user_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO users (id, email, first_name, last_name, status)
            VALUES ($1, $2, $3, $4, 'active')
        """, user_id, fake.email(), fake.first_name(), fake.last_name())
        return user_id
    
    @pytest.fixture
    async def test_video_project(self, db_conn, test_user):
        """Create a test video project"""
        project_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO video_projects (
                id, user_id, title, description, source_file_path,
                video_metadata, status
            ) VALUES ($1, $2, $3, $4, $5, $6, 'active')
        """, project_id, test_user, fake.sentence(), fake.text(),
            f"/videos/{fake.file_name(extension='mp4')}",
            json.dumps({"duration": 120000, "fps": 30, "resolution": "1920x1080"}))
        return project_id
    
    # ==================== Video Analysis Collections Tests ====================
    
    async def test_video_segments_creation(self, db_conn, test_video_project):
        """Test video_segments table creation and operations"""
        segment_id = str(uuid.uuid4())
        
        # Insert test segment
        await db_conn.execute("""
            INSERT INTO video_segments (
                id, video_project_id, segment_number, start_time_ms, end_time_ms,
                segment_type, engagement_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, segment_id, test_video_project, 1, 0, 5000, 'intro', 0.85)
        
        # Verify insertion
        result = await db_conn.fetchrow("""
            SELECT * FROM video_segments WHERE id = $1
        """, segment_id)
        
        assert result is not None
        assert result['segment_type'] == 'intro'
        assert result['engagement_score'] == Decimal('0.85')
        assert result['duration_ms'] == 5000  # Generated column
    
    async def test_scene_analysis_creation(self, db_conn, test_video_project):
        """Test scene_analysis table creation"""
        # Create segment first
        segment_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO video_segments (
                id, video_project_id, segment_number, start_time_ms, end_time_ms,
                segment_type
            ) VALUES ($1, $2, 1, 0, 5000, 'main_content')
        """, segment_id, test_video_project)
        
        # Create scene analysis
        scene_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO scene_analysis (
                id, segment_id, scene_number, scene_type, lighting_conditions,
                camera_movement, shot_type, detected_faces, viral_potential_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        """, scene_id, segment_id, 1, 'action', 'bright', 'tracking',
            'medium', 3, 0.92)
        
        result = await db_conn.fetchrow("""
            SELECT * FROM scene_analysis WHERE id = $1
        """, scene_id)
        
        assert result['scene_type'] == 'action'
        assert result['detected_faces'] == 3
    
    async def test_audio_analysis_creation(self, db_conn, test_video_project):
        """Test audio_analysis table creation"""
        audio_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO audio_analysis (
                id, video_project_id, analysis_type, duration_ms,
                audio_quality_score, speech_clarity_score, language_detected
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, audio_id, test_video_project, 'full_video', 120000,
            0.95, 0.88, 'en')
        
        result = await db_conn.fetchrow("""
            SELECT * FROM audio_analysis WHERE id = $1
        """, audio_id)
        
        assert result['language_detected'] == 'en'
        assert result['audio_quality_score'] == Decimal('0.95')
    
    # ==================== Pattern Recognition Collections Tests ====================
    
    async def test_pattern_library_creation(self, db_conn):
        """Test pattern_library table creation"""
        pattern_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO pattern_library (
                id, pattern_code, pattern_name, pattern_category,
                description, confidence_threshold, success_rate
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, pattern_id, 'VIRAL_HOOK_001', 'Emotional Hook Opening',
            'engagement', 'Strong emotional appeal in first 3 seconds',
            0.80, 0.73)
        
        result = await db_conn.fetchrow("""
            SELECT * FROM pattern_library WHERE id = $1
        """, pattern_id)
        
        assert result['pattern_code'] == 'VIRAL_HOOK_001'
        assert result['is_active'] is True  # Default value
    
    async def test_pattern_detections(self, db_conn, test_video_project):
        """Test pattern detection recording"""
        # Create pattern first
        pattern_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO pattern_library (
                id, pattern_code, pattern_name, pattern_category
            ) VALUES ($1, $2, $3, $4)
        """, pattern_id, 'TEST_PATTERN_001', 'Test Pattern', 'visual')
        
        # Record detection
        detection_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO pattern_detections (
                id, pattern_id, video_project_id, start_time_ms, end_time_ms,
                confidence_score, pattern_strength
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, detection_id, pattern_id, test_video_project, 1000, 3000,
            0.91, 0.85)
        
        # Check if pattern usage count was incremented
        pattern = await db_conn.fetchrow("""
            SELECT usage_count FROM pattern_library WHERE id = $1
        """, pattern_id)
        
        assert pattern['usage_count'] == 1  # Trigger should increment
    
    # ==================== ML Model Management Tests ====================
    
    async def test_ml_models_creation(self, db_conn):
        """Test ML models registry"""
        model_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO ml_models (
                id, model_code, model_name, intelligence_system,
                model_type, version, status
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, model_id, 'VISION_ANALYZER_V2', 'Vision Analysis Model v2',
            'visual_intelligence', 'classification', '2.0.0', 'production')
        
        result = await db_conn.fetchrow("""
            SELECT * FROM ml_models WHERE id = $1
        """, model_id)
        
        assert result['status'] == 'production'
        assert result['is_active'] is True
    
    async def test_model_versions(self, db_conn):
        """Test model version tracking"""
        # Create model
        model_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO ml_models (
                id, model_code, model_name, intelligence_system,
                model_type, version
            ) VALUES ($1, $2, $3, $4, $5, $6)
        """, model_id, 'TEST_MODEL', 'Test Model', 'test_system',
            'classification', '1.0.0')
        
        # Create version
        version_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO model_versions (
                id, model_id, version_number, version_tag,
                training_duration_hours, is_current
            ) VALUES ($1, $2, $3, $4, $5, $6)
        """, version_id, model_id, '1.0.0', 'stable', 24.5, True)
        
        result = await db_conn.fetchrow("""
            SELECT * FROM model_versions WHERE id = $1
        """, version_id)
        
        assert result['version_tag'] == 'stable'
        assert result['is_current'] is True
    
    # ==================== User Analytics Tests ====================
    
    async def test_user_analytics_creation(self, db_conn, test_user):
        """Test user analytics event tracking"""
        event_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO user_analytics (
                id, user_id, session_id, event_type, event_category,
                event_action, device_type, country_code
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        """, event_id, test_user, session_id, 'video_upload',
            'creation', 'upload_started', 'desktop', 'US')
        
        result = await db_conn.fetchrow("""
            SELECT * FROM user_analytics WHERE id = $1
        """, event_id)
        
        assert result['event_type'] == 'video_upload'
        assert result['device_type'] == 'desktop'
    
    async def test_content_performance(self, db_conn, test_user):
        """Test content performance tracking"""
        content_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO content_performance (
                id, content_id, content_type, user_id, platform,
                views_count, engagement_rate, virality_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        """, str(uuid.uuid4()), content_id, 'generated_clip',
            test_user, 'tiktok', 150000, 12.5, 0.89)
        
        result = await db_conn.fetchrow("""
            SELECT * FROM content_performance WHERE content_id = $1
        """, content_id)
        
        assert result['platform'] == 'tiktok'
        assert result['views_count'] == 150000
    
    # ==================== Platform Optimization Tests ====================
    
    async def test_resource_optimization(self, db_conn):
        """Test resource optimization tracking"""
        opt_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO resource_optimization (
                id, optimization_type, resource_category, measurement_period,
                peak_usage, average_usage, performance_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, opt_id, 'compute', 'gpu', 'hour', 85.5, 72.3, 0.88)
        
        result = await db_conn.fetchrow("""
            SELECT * FROM resource_optimization WHERE id = $1
        """, opt_id)
        
        assert result['resource_category'] == 'gpu'
        assert float(result['average_usage']) == 72.3
    
    async def test_platform_health_metrics(self, db_conn):
        """Test platform health metrics"""
        metric_id = str(uuid.uuid4())
        
        await db_conn.execute("""
            INSERT INTO platform_health_metrics (
                id, metric_name, metric_category, service_name,
                current_value, unit, health_status
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, metric_id, 'api_response_time', 'performance',
            'inference_api', 45.2, 'ms', 'healthy')
        
        result = await db_conn.fetchrow("""
            SELECT * FROM platform_health_metrics WHERE id = $1
        """, metric_id)
        
        assert result['health_status'] == 'healthy'
        assert float(result['current_value']) == 45.2
    
    # ==================== Integration Tests ====================
    
    async def test_cross_table_relationships(self, db_conn, test_user, test_video_project):
        """Test relationships between tables work correctly"""
        # Create pattern
        pattern_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO pattern_library (
                id, pattern_code, pattern_name, pattern_category
            ) VALUES ($1, $2, $3, $4)
        """, pattern_id, 'INT_TEST_001', 'Integration Test Pattern', 'composite')
        
        # Create video segment
        segment_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO video_segments (
                id, video_project_id, segment_number, start_time_ms, end_time_ms,
                segment_type
            ) VALUES ($1, $2, 1, 0, 10000, 'main_content')
        """, segment_id, test_video_project)
        
        # Create pattern detection linking them
        detection_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO pattern_detections (
                id, pattern_id, video_project_id, segment_id,
                start_time_ms, end_time_ms, confidence_score
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, detection_id, pattern_id, test_video_project, segment_id,
            2000, 4000, 0.88)
        
        # Query joined data
        result = await db_conn.fetchrow("""
            SELECT 
                pd.confidence_score,
                p.pattern_name,
                vs.segment_type,
                vp.title as project_title
            FROM pattern_detections pd
            JOIN pattern_library p ON pd.pattern_id = p.id
            JOIN video_segments vs ON pd.segment_id = vs.id
            JOIN video_projects vp ON pd.video_project_id = vp.id
            WHERE pd.id = $1
        """, detection_id)
        
        assert result is not None
        assert result['pattern_name'] == 'Integration Test Pattern'
        assert result['segment_type'] == 'main_content'
    
    async def test_cascade_deletions(self, db_conn, test_user, test_video_project):
        """Test cascade deletions work properly"""
        # Create video segment
        segment_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO video_segments (
                id, video_project_id, segment_number, start_time_ms, end_time_ms,
                segment_type
            ) VALUES ($1, $2, 1, 0, 5000, 'test')
        """, segment_id, test_video_project)
        
        # Create scene analysis for segment
        scene_id = str(uuid.uuid4())
        await db_conn.execute("""
            INSERT INTO scene_analysis (
                id, segment_id, scene_number, scene_type
            ) VALUES ($1, $2, 1, 'test')
        """, scene_id, segment_id)
        
        # Delete video project (should cascade)
        await db_conn.execute("""
            DELETE FROM video_projects WHERE id = $1
        """, test_video_project)
        
        # Verify cascaded deletions
        segment_count = await db_conn.fetchval("""
            SELECT COUNT(*) FROM video_segments WHERE id = $1
        """, segment_id)
        
        scene_count = await db_conn.fetchval("""
            SELECT COUNT(*) FROM scene_analysis WHERE id = $1
        """, scene_id)
        
        assert segment_count == 0
        assert scene_count == 0
    
    # ==================== Performance Tests ====================
    
    async def test_index_performance(self, db_conn, test_user):
        """Test that indexes improve query performance"""
        # Insert many analytics events
        events = []
        for i in range(1000):
            events.append((
                str(uuid.uuid4()),
                test_user,
                str(uuid.uuid4()),  # session_id
                fake.random_element(['page_view', 'video_upload', 'clip_generation']),
                fake.random_element(['navigation', 'creation', 'analysis']),
                fake.random_element(['desktop', 'mobile', 'tablet']),
                fake.country_code()
            ))
        
        await db_conn.executemany("""
            INSERT INTO user_analytics (
                id, user_id, session_id, event_type, event_category,
                device_type, country_code
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        """, events)
        
        # Test indexed query performance
        import time
        
        start_time = time.time()
        result = await db_conn.fetch("""
            SELECT * FROM user_analytics 
            WHERE user_id = $1 AND event_type = 'video_upload'
        """, test_user)
        indexed_time = time.time() - start_time
        
        assert indexed_time < 0.1  # Should be very fast with indexes
        assert len(result) > 0
    
    # ==================== Data Validation Tests ====================
    
    async def test_constraint_validation(self, db_conn, test_video_project):
        """Test that constraints are properly enforced"""
        segment_id = str(uuid.uuid4())
        
        # Test invalid engagement score
        with pytest.raises(asyncpg.CheckViolationError):
            await db_conn.execute("""
                INSERT INTO video_segments (
                    id, video_project_id, segment_number, start_time_ms, 
                    end_time_ms, segment_type, engagement_score
                ) VALUES ($1, $2, 1, 0, 5000, 'test', 1.5)
            """, segment_id, test_video_project)
        
        # Test invalid time range
        with pytest.raises(asyncpg.CheckViolationError):
            await db_conn.execute("""
                INSERT INTO video_segments (
                    id, video_project_id, segment_number, start_time_ms, 
                    end_time_ms, segment_type
                ) VALUES ($1, $2, 1, 5000, 3000, 'test')
            """, segment_id, test_video_project)
    
    async def test_unique_constraints(self, db_conn):
        """Test unique constraints work properly"""
        pattern_code = 'UNIQUE_TEST_001'
        
        # Insert first pattern
        await db_conn.execute("""
            INSERT INTO pattern_library (
                id, pattern_code, pattern_name, pattern_category
            ) VALUES ($1, $2, $3, $4)
        """, str(uuid.uuid4()), pattern_code, 'Test Pattern 1', 'visual')
        
        # Try to insert duplicate code
        with pytest.raises(asyncpg.UniqueViolationError):
            await db_conn.execute("""
                INSERT INTO pattern_library (
                    id, pattern_code, pattern_name, pattern_category
                ) VALUES ($1, $2, $3, $4)
            """, str(uuid.uuid4()), pattern_code, 'Test Pattern 2', 'visual')


# Run specific test categories
@pytest.mark.asyncio
class TestPhase2Execution:
    """Test the execution and application of Phase 2 schema"""
    
    async def test_apply_schema_script(self):
        """Test that the schema application script runs without errors"""
        import subprocess
        
        result = subprocess.run([
            'psql', DATABASE_URL, '-f', 
            'directus/schema/phase2/apply_phase2_collections.sql'
        ], capture_output=True, text=True)
        
        assert result.returncode == 0, f"Schema application failed: {result.stderr}"
    
    async def test_all_tables_created(self):
        """Verify all expected tables were created"""
        conn = await asyncpg.connect(DATABASE_URL)
        
        expected_tables = [
            # Video Analysis (5)
            'video_segments', 'scene_analysis', 'audio_analysis',
            'motion_analysis', 'content_moderation',
            # Pattern Recognition (5)
            'pattern_library', 'pattern_detections', 'pattern_combinations',
            'pattern_learning', 'pattern_relationships',
            # ML Model Management (7)
            'ml_models', 'model_versions', 'model_deployments',
            'model_experiments', 'model_inference_logs', 'model_feedback',
            'model_performance_summary',
            # User Feedback & Analytics (4)
            'user_analytics', 'content_performance', 'user_preferences',
            'feedback_surveys',
            # Platform Optimization (5)
            'resource_optimization', 'platform_health_metrics',
            'performance_benchmarks', 'optimization_history',
            'platform_sla_tracking'
        ]
        
        result = await conn.fetch("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname = 'public' 
            AND tablename = ANY($1::text[])
        """, expected_tables)
        
        created_tables = [row['tablename'] for row in result]
        missing_tables = set(expected_tables) - set(created_tables)
        
        await conn.close()
        
        assert len(missing_tables) == 0, f"Missing tables: {missing_tables}"
        assert len(created_tables) == len(expected_tables)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])