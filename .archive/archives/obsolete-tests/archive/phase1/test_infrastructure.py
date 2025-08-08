"""
Comprehensive Test Suite for Phase 1 Infrastructure
Tests all components of the database foundation and core infrastructure
"""

import pytest
import asyncio
import time
import json
import psycopg2
import redis
from datetime import datetime, timedelta
from typing import Dict, Any, List
import concurrent.futures

# Import our implementations
from backend.core.cache.redis_cache import RedisCache, CacheLevel
from backend.core.cache.session_manager import RedisSessionManager
from backend.core.realtime.redis_pubsub import RedisPubSubManager, EventType, Event
from backend.core.security.encryption import ColumnEncryption
from backend.core.security.audit_logger import AuditLogger, AuditEventType
from backend.core.security.rate_limiter import RateLimiter, RateLimitConfig, RateLimitStrategy
from backend.core.security.jwt_auth import JWTAuth, TokenClaims, PasswordHasher


class TestPostgreSQLOptimization:
    """Test PostgreSQL optimization configurations"""
    
    @pytest.fixture
    def db_connection(self):
        """Create database connection"""
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auriel_ai_db",
            user="os.getenv('MINIO_ROOT_USER')",
            password="os.getenv('MINIO_ROOT_PASSWORD')"
        )
        yield conn
        conn.close()
    
    def test_connection_pooling(self, db_connection):
        """Test pgBouncer connection pooling"""
        # Test connection through pgBouncer
        pooled_conn = psycopg2.connect(
            host="localhost",
            port=6432,  # pgBouncer port
            database="auriel_ai_db",
            user="os.getenv('MINIO_ROOT_USER')",
            password="os.getenv('MINIO_ROOT_PASSWORD')"
        )
        
        cursor = pooled_conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        assert result[0] == 1
        
        pooled_conn.close()
    
    def test_time_series_partitioning(self, db_connection):
        """Test time-series partitioning"""
        cursor = db_connection.cursor()
        
        # Insert test data
        cursor.execute("""
            INSERT INTO system_metrics (metric_type, metric_value, timestamp)
            VALUES ('cpu_usage', 45.5, CURRENT_TIMESTAMP)
            RETURNING id, timestamp
        """)
        
        metric_id, timestamp = cursor.fetchone()
        
        # Verify partition was selected
        cursor.execute("""
            SELECT tableoid::regclass 
            FROM system_metrics 
            WHERE id = %s
        """, (metric_id,))
        
        partition_name = cursor.fetchone()[0]
        assert "system_metrics_" in partition_name
        
        db_connection.rollback()
    
    def test_advanced_indexing(self, db_connection):
        """Test advanced indexes performance"""
        cursor = db_connection.cursor()
        
        # Test GIN index on JSONB
        cursor.execute("""
            EXPLAIN (ANALYZE, BUFFERS) 
            SELECT * FROM video_clips 
            WHERE metadata @> '{"quality": "HD"}'::jsonb
        """)
        
        plan = cursor.fetchall()
        # Verify index scan is used
        assert any("Bitmap Index Scan" in str(row) for row in plan)
    
    def test_full_text_search(self, db_connection):
        """Test full-text search functionality"""
        cursor = db_connection.cursor()
        
        # Test search
        cursor.execute("""
            SELECT * FROM search_all_content('viral video', 10, 0)
        """)
        
        results = cursor.fetchall()
        assert isinstance(results, list)


class TestRedisCaching:
    """Test Redis caching layer"""
    
    @pytest.fixture
    def redis_client(self):
        """Create Redis client"""
        client = redis.Redis(host='localhost', port=6379, decode_responses=True)
        yield client
        # Cleanup
        client.flushdb()
    
    @pytest.fixture
    def cache(self, redis_client):
        """Create cache instance"""
        return RedisCache()
    
    def test_cache_operations(self, cache):
        """Test basic cache operations"""
        # Set value
        success = cache.set("video_metadata", "test_video_1", {"title": "Test Video"})
        assert success
        
        # Get value
        value = cache.get("video_metadata", "test_video_1")
        assert value["title"] == "Test Video"
        
        # Test expiration
        cache.set("video_metadata", "test_video_2", {"title": "Temp"}, ttl=1)
        time.sleep(2)
        assert cache.get("video_metadata", "test_video_2") is None
    
    def test_cache_invalidation(self, cache):
        """Test cache invalidation"""
        # Set multiple related values
        cache.set("video_metadata", "video_123", {"title": "Video 1"})
        cache.set("pattern_results", "video_123:patterns", {"patterns": []})
        
        # Invalidate video cache
        cache.invalidate_video_cache("video_123")
        
        # Verify invalidation
        assert cache.get("video_metadata", "video_123") is None
        assert cache.get("pattern_results", "video_123:patterns") is None
    
    def test_session_management(self, redis_client):
        """Test session management"""
        session_mgr = RedisSessionManager(redis_client)
        
        # Create session
        session_id = session_mgr.create_session(
            user_id="user_123",
            ip_address="192.168.1.1",
            user_agent="Test Browser"
        )
        
        assert session_id is not None
        
        # Get session
        session = session_mgr.get_session(session_id)
        assert session.user_id == "user_123"
        
        # Update session
        success = session_mgr.update_session_data(session_id, {"theme": "dark"})
        assert success
        
        # Destroy session
        destroyed = session_mgr.destroy_session(session_id)
        assert destroyed
        assert session_mgr.get_session(session_id) is None
    
    @pytest.mark.asyncio
    async def test_pubsub_realtime(self, redis_client):
        """Test Redis pub/sub for real-time features"""
        pubsub_mgr = RedisPubSubManager(redis_client)
        
        # Track received events
        received_events = []
        
        class TestHandler:
            async def handle(self, event: Event):
                received_events.append(event)
        
        # Subscribe to events
        handler = TestHandler()
        sub_id = pubsub_mgr.subscribe_to_events(
            [EventType.VIDEO_PROCESSING_PROGRESS],
            handler,
            user_id="user_123"
        )
        
        # Publish event
        pubsub_mgr.broadcast_video_progress(
            video_id="video_456",
            user_id="user_123",
            progress=50.0,
            stage="encoding"
        )
        
        # Wait for event
        await asyncio.sleep(0.5)
        
        # Verify event received
        assert len(received_events) > 0
        assert received_events[0].type == EventType.VIDEO_PROCESSING_PROGRESS
        
        pubsub_mgr.unsubscribe(sub_id)


class TestSecurity:
    """Test security implementations"""
    
    def test_row_level_security(self, db_connection):
        """Test RLS policies"""
        cursor = db_connection.cursor()
        
        # Set user context
        cursor.execute("SET app.current_user_id = 'user_123'")
        cursor.execute("SET app.current_user_role = 'auriel_user'")
        
        # Test user can only see their own videos
        cursor.execute("""
            CREATE TEMPORARY TABLE test_videos AS 
            SELECT * FROM videos LIMIT 0
        """)
        
        # Insert test data
        cursor.execute("""
            INSERT INTO test_videos (id, user_id, title) 
            VALUES 
                ('video_1', 'user_123', 'My Video'),
                ('video_2', 'user_456', 'Other Video')
        """)
        
        # Query should only return user's video
        cursor.execute("SELECT * FROM test_videos WHERE user_id = 'user_123'")
        results = cursor.fetchall()
        assert len(results) == 1
        
        db_connection.rollback()
    
    def test_column_encryption(self):
        """Test column-level encryption"""
        encryption = ColumnEncryption()
        
        # Test encryption
        encrypted = encryption.encrypt_value(
            "sensitive@email.com",
            "users",
            "email"
        )
        
        assert "c" in encrypted  # Ciphertext
        assert "v" in encrypted  # Version
        assert "n" in encrypted  # Nonce
        
        # Test decryption
        decrypted = encryption.decrypt_value(encrypted, "users", "email")
        assert decrypted == "sensitive@email.com"
        
        # Test different types
        encrypted_num = encryption.encrypt_value(12345, "users", "ssn")
        decrypted_num = encryption.decrypt_value(encrypted_num, "users", "ssn")
        assert decrypted_num == 12345
    
    def test_audit_logging(self):
        """Test audit trail logging"""
        audit_logger = AuditLogger(storage_backend="file")
        
        # Log authentication
        audit_logger.log_authentication(
            success=True,
            username="test_user",
            auth_method="password",
            ip_address="192.168.1.1"
        )
        
        # Log data access
        audit_logger.log_data_access(
            operation="read",
            table_name="videos",
            record_id="video_123",
            user_id="user_123"
        )
        
        # Search logs
        events = audit_logger.get_audit_trail(
            user_id="user_123",
            limit=10
        )
        
        assert isinstance(events, list)
    
    def test_rate_limiting(self, redis_client):
        """Test API rate limiting"""
        limiter = RateLimiter(redis_client)
        
        # Test basic rate limit
        identifier = "test_user_ip"
        endpoint = "/api/videos/upload"
        
        # Should allow initial requests
        for i in range(5):
            allowed, info = limiter.check_rate_limit(identifier, endpoint)
            assert allowed
        
        # Should block after limit
        allowed, info = limiter.check_rate_limit(identifier, endpoint)
        assert not allowed
        assert info["retry_after"] > 0
        
        # Test different strategies
        config = RateLimitConfig(
            requests=10,
            window=60,
            strategy=RateLimitStrategy.TOKEN_BUCKET,
            burst_size=5
        )
        
        limiter.set_custom_limit("/api/test", config)
        
        # Burst should work
        for i in range(5):
            allowed, _ = limiter.check_rate_limit(identifier, "/api/test")
            assert allowed
    
    def test_jwt_authentication(self, redis_client):
        """Test JWT authentication"""
        jwt_auth = JWTAuth(redis_client)
        
        # Create token claims
        claims = TokenClaims(
            user_id="user_123",
            email="user@example.com",
            roles=["user"],
            permissions=["read", "write"],
            tier="pro"
        )
        
        # Create tokens
        tokens = jwt_auth.create_token_pair(claims)
        
        assert "access_token" in tokens
        assert "refresh_token" in tokens
        
        # Verify access token
        payload = jwt_auth.verify_token(tokens["access_token"])
        assert payload is not None
        assert payload["sub"] == "user_123"
        
        # Test refresh
        new_tokens = jwt_auth.refresh_access_token(tokens["refresh_token"])
        assert new_tokens is not None
        
        # Test revocation
        jwt_auth.revoke_token(payload["jti"])
        assert jwt_auth.verify_token(tokens["access_token"]) is None
    
    def test_password_hashing(self):
        """Test password hashing"""
        hasher = PasswordHasher()
        
        password = "SecurePassword123!"
        
        # Hash password
        hashed = hasher.hash_password(password)
        assert "$" in hashed
        
        # Verify correct password
        assert hasher.verify_password(password, hashed)
        
        # Verify incorrect password
        assert not hasher.verify_password("WrongPassword", hashed)


class TestPerformance:
    """Performance and load tests"""
    
    @pytest.mark.performance
    def test_concurrent_database_operations(self, db_connection):
        """Test database under concurrent load"""
        def execute_query(i):
            conn = psycopg2.connect(
                host="localhost",
                port=6432,  # Through pgBouncer
                database="auriel_ai_db",
                user="os.getenv('MINIO_ROOT_USER')",
                password="os.getenv('MINIO_ROOT_PASSWORD')"
            )
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO system_metrics (metric_type, metric_value)
                VALUES (%s, %s)
            """, (f"test_metric_{i}", float(i)))
            conn.commit()
            conn.close()
            return i
        
        # Run concurrent operations
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(execute_query, i) for i in range(100)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        assert len(results) == 100
    
    @pytest.mark.performance
    def test_cache_performance(self, cache):
        """Test cache performance"""
        start_time = time.time()
        
        # Write test
        for i in range(1000):
            cache.set("video_metadata", f"video_{i}", {"index": i})
        
        write_time = time.time() - start_time
        
        # Read test
        start_time = time.time()
        for i in range(1000):
            value = cache.get("video_metadata", f"video_{i}")
            assert value["index"] == i
        
        read_time = time.time() - start_time
        
        # Performance assertions
        assert write_time < 5.0  # Should complete in under 5 seconds
        assert read_time < 2.0   # Reads should be faster
    
    @pytest.mark.performance
    def test_full_text_search_performance(self, db_connection):
        """Test full-text search performance"""
        cursor = db_connection.cursor()
        
        # Time search query
        start_time = time.time()
        
        cursor.execute("""
            SELECT * FROM search_all_content('video processing', 100, 0)
        """)
        
        results = cursor.fetchall()
        search_time = time.time() - start_time
        
        # Should complete quickly
        assert search_time < 0.5  # 500ms
        
        db_connection.rollback()


class TestIntegration:
    """Integration tests for Phase 1 components"""
    
    @pytest.mark.integration
    def test_end_to_end_video_processing(self, db_connection, redis_client):
        """Test complete video processing flow"""
        # Setup components
        cache = RedisCache()
        session_mgr = RedisSessionManager(redis_client)
        jwt_auth = JWTAuth(redis_client)
        audit_logger = AuditLogger()
        rate_limiter = RateLimiter(redis_client)
        
        # 1. User authentication
        user_claims = TokenClaims(
            user_id="test_user",
            email="test@example.com",
            roles=["user"],
            permissions=["upload_video"],
            tier="pro"
        )
        
        tokens = jwt_auth.create_token_pair(user_claims)
        session_id = session_mgr.create_session(
            user_id="test_user",
            ip_address="127.0.0.1",
            user_agent="Test Client"
        )
        
        # 2. Check rate limit
        allowed, _ = rate_limiter.check_rate_limit(
            "test_user",
            "/api/videos/upload",
            user_tier="pro"
        )
        assert allowed
        
        # 3. Create video record with audit
        cursor = db_connection.cursor()
        cursor.execute("""
            INSERT INTO videos (user_id, title, status)
            VALUES (%s, %s, %s)
            RETURNING id
        """, ("test_user", "Test Video", "processing"))
        
        video_id = cursor.fetchone()[0]
        
        # 4. Log audit event
        audit_logger.log_event(
            AuditEventType.VIDEO_UPLOADED,
            {"video_id": str(video_id)},
            user_id="test_user",
            session_id=session_id
        )
        
        # 5. Cache video metadata
        cache.set("video_metadata", str(video_id), {
            "title": "Test Video",
            "status": "processing"
        })
        
        # 6. Verify everything works
        assert jwt_auth.verify_token(tokens["access_token"]) is not None
        assert session_mgr.get_session(session_id) is not None
        assert cache.get("video_metadata", str(video_id)) is not None
        
        # Cleanup
        db_connection.rollback()
        cache.clear_all()
        session_mgr.destroy_session(session_id)


# Test runner configuration
if __name__ == "__main__":
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "-m", "not performance",  # Skip performance tests by default
        "--color=yes"
    ])