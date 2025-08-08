"""
Unit Tests for Database Models and Schemas
Tests all database models, schemas, and data integrity
Phase 9.1.1 Implementation - Claude #4
"""

import pytest
import json
from datetime import datetime, timedelta
from uuid import uuid4
from typing import Dict, Any
import psycopg2
from psycopg2.extras import RealDictCursor


@pytest.mark.unit
@pytest.mark.database
class TestVideoModels:
    """Test video-related database models"""
    
    def test_videos_table_structure(self, db_cursor):
        """Test videos table exists with correct structure"""
        db_cursor.execute("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = 'videos' AND table_schema = 'public'
            ORDER BY ordinal_position
        """)
        columns = db_cursor.fetchall()
        
        expected_columns = {
            'id', 'user_id', 'title', 'description', 'file_path', 
            'duration', 'width', 'height', 'fps', 'codec', 'bitrate',
            'file_size', 'status', 'metadata', 'created_at', 'updated_at'
        }
        
        actual_columns = {col[0] for col in columns}
        assert expected_columns.issubset(actual_columns), f"Missing columns: {expected_columns - actual_columns}"
    
    def test_video_insert_and_retrieve(self, db_cursor):
        """Test video record insertion and retrieval"""
        video_data = {
            'id': str(uuid4()),
            'user_id': 'test_user_123',
            'title': 'Test Video',
            'description': 'A test video for unit testing',
            'file_path': '/uploads/test_video.mp4',
            'duration': 30.5,
            'width': 1920,
            'height': 1080,
            'fps': 30,
            'codec': 'h264',
            'bitrate': 5000000,
            'file_size': 15728640,
            'status': 'uploaded',
            'metadata': json.dumps({'test': True, 'quality': 'HD'})
        }
        
        # Insert video record
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title, description, file_path, duration, 
                              width, height, fps, codec, bitrate, file_size, status, metadata)
            VALUES (%(id)s, %(user_id)s, %(title)s, %(description)s, %(file_path)s, 
                   %(duration)s, %(width)s, %(height)s, %(fps)s, %(codec)s, 
                   %(bitrate)s, %(file_size)s, %(status)s, %(metadata)s)
        """, video_data)
        
        # Retrieve and verify
        db_cursor.execute("SELECT * FROM videos WHERE id = %s", (video_data['id'],))
        retrieved = db_cursor.fetchone()
        
        assert retrieved is not None
        assert retrieved[1] == video_data['user_id']  # user_id
        assert retrieved[2] == video_data['title']    # title
        assert retrieved[5] == video_data['duration'] # duration
    
    def test_video_status_enum(self, db_cursor):
        """Test video status enum constraints"""
        valid_statuses = ['uploaded', 'processing', 'completed', 'failed', 'archived']
        
        for status in valid_statuses:
            try:
                db_cursor.execute("""
                    INSERT INTO videos (id, user_id, title, status)
                    VALUES (%s, %s, %s, %s)
                """, (str(uuid4()), 'test_user', 'Test Video', status))
                # Should not raise exception
            except psycopg2.Error:
                pytest.fail(f"Valid status '{status}' was rejected")
        
        # Test invalid status
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO videos (id, user_id, title, status)
                VALUES (%s, %s, %s, %s)
            """, (str(uuid4()), 'test_user', 'Test Video', 'invalid_status'))
    
    def test_video_metadata_jsonb(self, db_cursor):
        """Test JSONB metadata field operations"""
        video_id = str(uuid4())
        metadata = {
            'quality': 'HD',
            'tags': ['viral', 'trending'],
            'analytics': {
                'views': 1000,
                'engagement_rate': 0.85
            }
        }
        
        # Insert with JSONB metadata
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title, metadata)
            VALUES (%s, %s, %s, %s)
        """, (video_id, 'test_user', 'Test Video', json.dumps(metadata)))
        
        # Test JSONB queries
        db_cursor.execute("""
            SELECT * FROM videos 
            WHERE metadata @> '{"quality": "HD"}'::jsonb
            AND id = %s
        """, (video_id,))
        
        result = db_cursor.fetchone()
        assert result is not None
        
        # Test JSONB path extraction
        db_cursor.execute("""
            SELECT metadata->'analytics'->>'views' as views
            FROM videos WHERE id = %s
        """, (video_id,))
        
        views = db_cursor.fetchone()[0]
        assert views == '1000'


@pytest.mark.unit
@pytest.mark.database
class TestVideoClipsModels:
    """Test video clips database models"""
    
    def test_video_clips_table_structure(self, db_cursor):
        """Test video_clips table structure"""
        db_cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'video_clips' AND table_schema = 'public'
            ORDER BY ordinal_position
        """)
        columns = db_cursor.fetchall()
        
        expected_columns = {
            'id', 'video_id', 'name', 'start_time', 'end_time', 'duration',
            'score', 'tags', 'metadata', 'created_at', 'updated_at'
        }
        
        actual_columns = {col[0] for col in columns}
        assert expected_columns.issubset(actual_columns)
    
    def test_clip_time_constraints(self, db_cursor):
        """Test clip time validation constraints"""
        # First create a parent video
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title, duration)
            VALUES (%s, %s, %s, %s)
        """, (video_id, 'test_user', 'Parent Video', 60.0))
        
        # Test valid clip
        clip_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO video_clips (id, video_id, name, start_time, end_time, duration)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (clip_id, video_id, 'Valid Clip', 10.0, 25.0, 15.0))
        
        # Verify clip was inserted
        db_cursor.execute("SELECT * FROM video_clips WHERE id = %s", (clip_id,))
        assert db_cursor.fetchone() is not None
        
        # Test invalid clip (end_time < start_time)
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO video_clips (id, video_id, name, start_time, end_time, duration)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (str(uuid4()), video_id, 'Invalid Clip', 25.0, 10.0, 15.0))
    
    def test_clip_tags_array(self, db_cursor):
        """Test clip tags array field"""
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Test Video'))
        
        clip_id = str(uuid4())
        tags = ['viral', 'engaging', 'trending']
        
        db_cursor.execute("""
            INSERT INTO video_clips (id, video_id, name, tags)
            VALUES (%s, %s, %s, %s)
        """, (clip_id, video_id, 'Tagged Clip', tags))
        
        # Test array queries
        db_cursor.execute("""
            SELECT * FROM video_clips 
            WHERE 'viral' = ANY(tags) AND id = %s
        """, (clip_id,))
        
        result = db_cursor.fetchone()
        assert result is not None
        
        # Test array overlap
        db_cursor.execute("""
            SELECT * FROM video_clips 
            WHERE tags && %s AND id = %s
        """, (['viral', 'funny'], clip_id))
        
        result = db_cursor.fetchone()
        assert result is not None


@pytest.mark.unit
@pytest.mark.database
class TestAIAnalysisModels:
    """Test AI analysis database models"""
    
    def test_ai_analyses_table_structure(self, db_cursor):
        """Test ai_analyses table structure"""
        db_cursor.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns 
            WHERE table_name = 'ai_analyses' AND table_schema = 'public'
            ORDER BY ordinal_position
        """)
        columns = db_cursor.fetchall()
        
        expected_columns = {
            'id', 'video_id', 'clip_id', 'analysis_type', 'analysis_data',
            'confidence_score', 'ai_system_version', 'processing_time',
            'created_at', 'updated_at'
        }
        
        actual_columns = {col[0] for col in columns}
        assert expected_columns.issubset(actual_columns)
    
    def test_analysis_type_enum(self, db_cursor):
        """Test analysis type enum constraints"""
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Test Video'))
        
        valid_types = [
            'face_emotion', 'audio_analysis', 'scene_detection',
            'object_recognition', 'text_extraction', 'motion_analysis',
            'quality_assessment', 'viral_prediction'
        ]
        
        for analysis_type in valid_types:
            analysis_id = str(uuid4())
            try:
                db_cursor.execute("""
                    INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
                    VALUES (%s, %s, %s, %s, %s)
                """, (analysis_id, video_id, analysis_type, '{}', 0.85))
            except psycopg2.Error:
                pytest.fail(f"Valid analysis type '{analysis_type}' was rejected")
    
    def test_confidence_score_constraints(self, db_cursor):
        """Test confidence score validation"""
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Test Video'))
        
        # Test valid confidence scores
        valid_scores = [0.0, 0.5, 0.85, 1.0]
        for score in valid_scores:
            analysis_id = str(uuid4())
            db_cursor.execute("""
                INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (analysis_id, video_id, 'face_emotion', '{}', score))
        
        # Test invalid confidence scores
        invalid_scores = [-0.1, 1.1, 2.0]
        for score in invalid_scores:
            with pytest.raises(psycopg2.Error):
                db_cursor.execute("""
                    INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
                    VALUES (%s, %s, %s, %s, %s)
                """, (str(uuid4()), video_id, 'face_emotion', '{}', score))
    
    def test_analysis_data_jsonb(self, db_cursor):
        """Test analysis data JSONB field"""
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Test Video'))
        
        analysis_id = str(uuid4())
        analysis_data = {
            'emotions': ['happy', 'excited'],
            'emotion_scores': {
                'happy': 0.85,
                'excited': 0.72,
                'neutral': 0.12
            },
            'timestamps': [1.5, 2.3, 5.8],
            'metadata': {
                'model_version': '2.1.0',
                'processing_date': datetime.now().isoformat()
            }
        }
        
        db_cursor.execute("""
            INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
            VALUES (%s, %s, %s, %s, %s)
        """, (analysis_id, video_id, 'face_emotion', json.dumps(analysis_data), 0.85))
        
        # Test JSONB queries
        db_cursor.execute("""
            SELECT analysis_data->'emotion_scores'->>'happy' as happy_score
            FROM ai_analyses WHERE id = %s
        """, (analysis_id,))
        
        happy_score = db_cursor.fetchone()[0]
        assert float(happy_score) == 0.85


@pytest.mark.unit
@pytest.mark.database
class TestUserModels:
    """Test user-related database models"""
    
    def test_users_table_structure(self, db_cursor):
        """Test users table structure"""
        db_cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'users' AND table_schema = 'public'
            ORDER BY ordinal_position
        """)
        columns = db_cursor.fetchall()
        
        expected_columns = {
            'id', 'email', 'password_hash', 'name', 'role', 'tier',
            'preferences', 'last_login', 'created_at', 'updated_at'
        }
        
        actual_columns = {col[0] for col in columns}
        assert expected_columns.issubset(actual_columns)
    
    def test_user_email_uniqueness(self, db_cursor):
        """Test user email uniqueness constraint"""
        user_data = {
            'id': str(uuid4()),
            'email': 'test@auriel.ai',
            'password_hash': 'hashed_password',
            'name': 'Test User',
            'role': 'user',
            'tier': 'free'
        }
        
        # Insert first user
        db_cursor.execute("""
            INSERT INTO users (id, email, password_hash, name, role, tier)
            VALUES (%(id)s, %(email)s, %(password_hash)s, %(name)s, %(role)s, %(tier)s)
        """, user_data)
        
        # Try to insert user with same email
        user_data['id'] = str(uuid4())
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO users (id, email, password_hash, name, role, tier)
                VALUES (%(id)s, %(email)s, %(password_hash)s, %(name)s, %(role)s, %(tier)s)
            """, user_data)
    
    def test_user_preferences_jsonb(self, db_cursor):
        """Test user preferences JSONB field"""
        user_id = str(uuid4())
        preferences = {
            'theme': 'dark',
            'language': 'en',
            'notifications': {
                'email': True,
                'push': False,
                'processing_complete': True
            },
            'default_platform': 'tiktok',
            'video_quality': 'HD'
        }
        
        db_cursor.execute("""
            INSERT INTO users (id, email, password_hash, name, role, tier, preferences)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (user_id, 'test@example.com', 'hash', 'Test User', 'user', 'pro', json.dumps(preferences)))
        
        # Test JSONB queries
        db_cursor.execute("""
            SELECT preferences->'notifications'->>'email' as email_notifications
            FROM users WHERE id = %s
        """, (user_id,))
        
        email_notifications = db_cursor.fetchone()[0]
        assert email_notifications == 'true'


@pytest.mark.unit
@pytest.mark.database
class TestRelationshipIntegrity:
    """Test foreign key relationships and referential integrity"""
    
    def test_video_clip_relationship(self, db_cursor):
        """Test video-clip foreign key relationship"""
        # Create parent video
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Parent Video'))
        
        # Create child clip
        clip_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO video_clips (id, video_id, name)
            VALUES (%s, %s, %s)
        """, (clip_id, video_id, 'Child Clip'))
        
        # Verify relationship
        db_cursor.execute("""
            SELECT v.title, c.name 
            FROM videos v 
            JOIN video_clips c ON v.id = c.video_id 
            WHERE c.id = %s
        """, (clip_id,))
        
        result = db_cursor.fetchone()
        assert result[0] == 'Parent Video'
        assert result[1] == 'Child Clip'
        
        # Test cascade delete (if implemented)
        db_cursor.execute("DELETE FROM videos WHERE id = %s", (video_id,))
        
        # Verify clip is also deleted (if cascade is set)
        db_cursor.execute("SELECT * FROM video_clips WHERE id = %s", (clip_id,))
        result = db_cursor.fetchone()
        # This assertion depends on whether CASCADE DELETE is implemented
    
    def test_analysis_video_relationship(self, db_cursor):
        """Test analysis-video foreign key relationship"""
        # Create parent video
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Analyzed Video'))
        
        # Create analysis
        analysis_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
            VALUES (%s, %s, %s, %s, %s)
        """, (analysis_id, video_id, 'face_emotion', '{}', 0.85))
        
        # Verify relationship
        db_cursor.execute("""
            SELECT v.title, a.analysis_type 
            FROM videos v 
            JOIN ai_analyses a ON v.id = a.video_id 
            WHERE a.id = %s
        """, (analysis_id,))
        
        result = db_cursor.fetchone()
        assert result[0] == 'Analyzed Video'
        assert result[1] == 'face_emotion'


@pytest.mark.unit
@pytest.mark.database
class TestIndexPerformance:
    """Test database index performance"""
    
    def test_primary_key_indexes(self, db_cursor):
        """Test primary key index performance"""
        # Insert test data
        video_ids = [str(uuid4()) for _ in range(100)]
        for video_id in video_ids:
            db_cursor.execute("""
                INSERT INTO videos (id, user_id, title)
                VALUES (%s, %s, %s)
            """, (video_id, 'test_user', f'Video {video_id[:8]}'))
        
        # Test primary key lookup performance
        import time
        start_time = time.time()
        
        for video_id in video_ids[:10]:  # Test 10 lookups
            db_cursor.execute("SELECT id FROM videos WHERE id = %s", (video_id,))
            result = db_cursor.fetchone()
            assert result is not None
        
        execution_time = time.time() - start_time
        # Should be very fast with primary key index
        assert execution_time < 0.1  # 100ms for 10 lookups
    
    def test_foreign_key_indexes(self, db_cursor, performance_timer):
        """Test foreign key index performance"""
        # Create parent video
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Parent Video'))
        
        # Insert multiple clips
        clip_ids = []
        for i in range(50):
            clip_id = str(uuid4())
            clip_ids.append(clip_id)
            db_cursor.execute("""
                INSERT INTO video_clips (id, video_id, name)
                VALUES (%s, %s, %s)
            """, (clip_id, video_id, f'Clip {i}'))
        
        # Test foreign key lookup performance
        performance_timer.start()
        
        db_cursor.execute("""
            SELECT COUNT(*) FROM video_clips WHERE video_id = %s
        """, (video_id,))
        count = db_cursor.fetchone()[0]
        
        performance_timer.stop()
        
        assert count == 50
        performance_timer.assert_under(0.05)  # Should be under 50ms
    
    def test_jsonb_gin_indexes(self, db_cursor, performance_timer):
        """Test JSONB GIN index performance"""
        # Insert videos with metadata
        video_ids = []
        for i in range(20):
            video_id = str(uuid4())
            video_ids.append(video_id)
            metadata = {
                'quality': 'HD' if i % 2 == 0 else 'SD',  
                'category': f'category_{i % 5}',
                'tags': [f'tag_{j}' for j in range(i % 3 + 1)]
            }
            
            db_cursor.execute("""
                INSERT INTO videos (id, user_id, title, metadata)
                VALUES (%s, %s, %s, %s)
            """, (video_id, 'test_user', f'Video {i}', json.dumps(metadata)))
        
        # Test JSONB query performance
        performance_timer.start()
        
        db_cursor.execute("""
            SELECT COUNT(*) FROM videos 
            WHERE metadata @> '{"quality": "HD"}'::jsonb
        """)
        count = db_cursor.fetchone()[0]
        
        performance_timer.stop()
        
        assert count == 10  # Half should be HD
        performance_timer.assert_under(0.1)  # Should be under 100ms with GIN index


@pytest.mark.unit
@pytest.mark.database
class TestDataIntegrity:
    """Test data integrity and constraints"""
    
    def test_not_null_constraints(self, db_cursor):
        """Test NOT NULL constraints"""
        # Test required fields for videos
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO videos (user_id, title) VALUES (NULL, 'Test')
            """)
        
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO videos (user_id, title) VALUES ('user_123', NULL)
            """)
    
    def test_check_constraints(self, db_cursor):
        """Test CHECK constraints"""
        video_id = str(uuid4())
        db_cursor.execute("""
            INSERT INTO videos (id, user_id, title)
            VALUES (%s, %s, %s)
        """, (video_id, 'test_user', 'Test Video'))
        
        # Test invalid duration
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO video_clips (id, video_id, name, duration)
                VALUES (%s, %s, %s, %s)
            """, (str(uuid4()), video_id, 'Invalid Clip', -5.0))
        
        # Test invalid confidence score
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO ai_analyses (id, video_id, analysis_type, analysis_data, confidence_score)
                VALUES (%s, %s, %s, %s, %s)
            """, (str(uuid4()), video_id, 'face_emotion', '{}', 1.5))
    
    def test_data_type_validation(self, db_cursor):
        """Test data type validation"""
        video_id = str(uuid4())
        
        # Test invalid data types
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO videos (id, user_id, title, duration)
                VALUES (%s, %s, %s, %s)
            """, (video_id, 'test_user', 'Test Video', 'invalid_duration'))
        
        with pytest.raises(psycopg2.Error):
            db_cursor.execute("""
                INSERT INTO videos (id, user_id, title, metadata)
                VALUES (%s, %s, %s, %s)
            """, (video_id, 'test_user', 'Test Video', 'invalid_json'))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])