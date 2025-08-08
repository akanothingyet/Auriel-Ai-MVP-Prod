"""
Comprehensive Testing Framework Configuration
Central pytest configuration for all Auriel AI tests
Phase 9.1 Implementation - Claude #4
"""

import pytest
import asyncio
import os
import tempfile
import shutil
import logging
import json
import time
from pathlib import Path
from typing import Dict, Any, Generator, AsyncGenerator
from datetime import datetime
import psycopg2
import redis
from unittest.mock import Mock, patch

# Setup logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_config():
    """Test configuration"""
    return {
        "database": {
            "host": os.getenv("TEST_POSTGRES_HOST", "localhost"),
            "port": int(os.getenv("TEST_POSTGRES_PORT", "5432")),
            "database": os.getenv("TEST_POSTGRES_DB", "auriel_ai_test_db"),
            "user": os.getenv("TEST_POSTGRES_USER", "postgres"),
            "password": os.getenv("TEST_POSTGRES_PASSWORD", "os.getenv('APP_SECRET')")
        },
        "redis": {
            "host": os.getenv("TEST_REDIS_HOST", "localhost"),
            "port": int(os.getenv("TEST_REDIS_PORT", "6379")),
            "db": int(os.getenv("TEST_REDIS_DB", "1"))  # Use separate DB for tests
        },
        "directus": {
            "url": os.getenv("TEST_DIRECTUS_URL", "http://localhost:8055"),
            "email": os.getenv("TEST_DIRECTUS_EMAIL", "admin@auriel.ai"),
            "password": os.getenv("TEST_DIRECTUS_PASSWORD", "os.getenv('APP_SECRET')")
        },
        "supabase": {
            "url": os.getenv("TEST_SUPABASE_URL", "http://localhost:54321"),
            "anon_key": os.getenv("TEST_SUPABASE_ANON_KEY", "test_key"),
            "service_role_key": os.getenv("TEST_SUPABASE_SERVICE_ROLE_KEY", "test_service_key")
        }
    }


@pytest.fixture(scope="session")
def temp_directory():
    """Create temporary directory for test files"""
    temp_dir = tempfile.mkdtemp(prefix="auriel_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="function")
def db_connection(test_config):
    """Database connection for tests"""
    conn = None
    try:
        conn = psycopg2.connect(**test_config["database"])
        conn.autocommit = False  # Use transactions
        yield conn
    except psycopg2.Error as e:
        pytest.skip(f"Database connection failed: {e}")
    finally:
        if conn:
            conn.rollback()
            conn.close()


@pytest.fixture(scope="function")
def db_cursor(db_connection):
    """Database cursor with automatic rollback"""
    cursor = db_connection.cursor()
    yield cursor
    cursor.close()
    db_connection.rollback()


@pytest.fixture(scope="function")
def redis_client(test_config):
    """Redis client for tests"""
    client = None
    try:
        client = redis.Redis(**test_config["redis"], decode_responses=True)
        client.ping()  # Test connection
        yield client
    except redis.ConnectionError:
        pytest.skip("Redis connection failed")
    finally:
        if client:
            client.flushdb()  # Clean up test database


@pytest.fixture(scope="function")
def mock_video_file(temp_directory):
    """Create mock video file for testing"""
    video_path = os.path.join(temp_directory, "test_video.mp4")
    with open(video_path, 'wb') as f:
        # Create minimal MP4 header for testing
        f.write(b'\x00\x00\x00\x20ftypmp41\x00\x00\x00\x00mp41isom')
        f.write(b'\x00' * 1000)  # Padding
    return video_path


@pytest.fixture(scope="function")
def mock_user_data():
    """Mock user data for testing"""
    return {
        "user_id": "test_user_123",
        "email": "test@auriel.ai",
        "roles": ["user"],
        "permissions": ["read", "write", "upload"],
        "tier": "pro",
        "created_at": datetime.now().isoformat()
    }


@pytest.fixture(scope="function")
def mock_video_metadata():
    """Mock video metadata for testing"""
    return {
        "video_id": "test_video_456",
        "title": "Test Video",
        "duration": 30.5,
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "codec": "h264",
        "bitrate": 5000000,
        "file_size": 15728640,
        "uploaded_at": datetime.now().isoformat()
    }


class TestDatabase:
    """Test database utilities"""
    
    def __init__(self, connection):
        self.conn = connection
        
    def create_test_table(self, table_name: str, schema: str):
        """Create test table"""
        cursor = self.conn.cursor()
        cursor.execute(f"CREATE TEMP TABLE {table_name} ({schema})")
        
    def insert_test_data(self, table_name: str, data: Dict[str, Any]):
        """Insert test data"""
        cursor = self.conn.cursor()
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        cursor.execute(
            f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})",
            list(data.values())
        )


@pytest.fixture(scope="function")
def test_db(db_connection):
    """Test database utilities"""
    return TestDatabase(db_connection)


class MockServices:
    """Mock external services for testing"""
    
    @staticmethod
    def mock_directus_response(data: Dict[str, Any]):
        """Mock Directus API response"""
        return Mock(
            status_code=200,
            json=Mock(return_value={"data": data})
        )
    
    @staticmethod
    def mock_supabase_response(data: Dict[str, Any]):
        """Mock Supabase API response"""
        return Mock(
            status_code=200,
            json=Mock(return_value=data)
        )
    
    @staticmethod
    def mock_gpu_info():
        """Mock GPU information"""
        return {
            "available": True,
            "name": "Mock GPU",
            "memory_total": 8192,
            "memory_free": 6144,
            "compute_capability": "7.5"
        }


@pytest.fixture(scope="function")
def mock_services():
    """Mock services for testing"""
    return MockServices()


@pytest.fixture(scope="function")
def performance_timer():
    """Performance timing utility"""
    class PerformanceTimer:
        def __init__(self):
            self.start_time = None
            self.end_time = None
            
        def start(self):
            self.start_time = time.perf_counter()
            
        def stop(self):
            self.end_time = time.perf_counter()
            
        @property
        def elapsed(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return None
            
        def assert_under(self, max_seconds: float):
            """Assert operation completed under time limit"""
            assert self.elapsed is not None, "Timer not stopped"
            assert self.elapsed < max_seconds, f"Operation took {self.elapsed:.3f}s, expected under {max_seconds}s"
    
    return PerformanceTimer()


# Test markers
def pytest_configure(config):
    """Configure pytest markers"""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "performance: Performance tests")
    config.addinivalue_line("markers", "load: Load tests")
    config.addinivalue_line("markers", "security: Security tests")
    config.addinivalue_line("markers", "database: Database tests")
    config.addinivalue_line("markers", "api: API tests")
    config.addinivalue_line("markers", "ml: Machine learning tests")
    config.addinivalue_line("markers", "slow: Slow running tests")


# Pytest hooks
def pytest_collection_modifyitems(config, items):
    """Modify test collection"""
    # Add markers based on test location
    for item in items:
        # Add markers based on path
        if "unit" in str(item.fspath):
            item.add_marker(pytest.mark.unit)
        elif "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif "performance" in str(item.fspath):
            item.add_marker(pytest.mark.performance)
        
        # Add database marker for database tests
        if "database" in str(item.fspath) or "db_" in item.name:
            item.add_marker(pytest.mark.database)
        
        # Add API marker for API tests
        if "api" in str(item.fspath) or "endpoint" in str(item.fspath):
            item.add_marker(pytest.mark.api)
        
        # Add ML marker for ML tests
        if "ai_ml" in str(item.fspath) or "ml_" in item.name:
            item.add_marker(pytest.mark.ml)


@pytest.fixture(autouse=True)
def test_environment_setup():
    """Setup test environment"""
    # Set test environment variables
    os.environ['TESTING'] = 'true'
    os.environ['LOG_LEVEL'] = 'DEBUG'
    
    yield
    
    # Cleanup after test
    if 'TESTING' in os.environ:
        del os.environ['TESTING']


class TestReporter:
    """Test result reporter"""
    
    def __init__(self):
        self.results = []
        
    def record_result(self, test_name: str, passed: bool, duration: float, details: Dict[str, Any] = None):
        """Record test result"""
        self.results.append({
            "test_name": test_name,
            "passed": passed,
            "duration": duration,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        })
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate test report"""
        total_tests = len(self.results)
        passed_tests = sum(1 for r in self.results if r["passed"])
        total_duration = sum(r["duration"] for r in self.results)
        
        return {
            "summary": {
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": total_tests - passed_tests,
                "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0,
                "total_duration": total_duration
            },
            "results": self.results
        }


@pytest.fixture(scope="session")
def test_reporter():
    """Test reporter for collecting results"""
    return TestReporter()


# Performance benchmarks
PERFORMANCE_BENCHMARKS = {
    "database_query": 0.1,      # 100ms
    "cache_operation": 0.01,    # 10ms
    "api_response": 0.5,        # 500ms
    "file_upload": 5.0,         # 5 seconds
    "video_processing": 30.0,   # 30 seconds
}


@pytest.fixture(scope="session")
def performance_benchmarks():
    """Performance benchmarks for testing"""
    return PERFORMANCE_BENCHMARKS


# Test data factories
class TestDataFactory:
    """Factory for creating test data"""
    
    @staticmethod
    def create_video_record(**kwargs):
        """Create video record for testing"""
        defaults = {
            "id": "test_video_123",
            "user_id": "test_user_456",
            "title": "Test Video",
            "description": "A test video for unit testing",
            "duration": 30.0,
            "status": "uploaded",
            "created_at": datetime.now(),
            "metadata": {"test": True}
        }
        defaults.update(kwargs)
        return defaults
    
    @staticmethod
    def create_clip_record(**kwargs):
        """Create clip record for testing"""
        defaults = {
            "id": "test_clip_789",
            "video_id": "test_video_123",
            "start_time": 0.0,
            "end_time": 15.0,
            "score": 0.85,
            "tags": ["viral", "engaging"],
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return defaults
    
    @staticmethod
    def create_analysis_record(**kwargs):
        """Create analysis record for testing"""
        defaults = {
            "id": "test_analysis_321",
            "video_id": "test_video_123",
            "analysis_type": "face_emotion",
            "results": {"emotions": ["happy", "excited"]},
            "confidence": 0.92,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return defaults


@pytest.fixture(scope="function")
def test_data_factory():
    """Test data factory"""
    return TestDataFactory()


# Error simulation utilities
class ErrorSimulator:
    """Simulate various error conditions for testing"""
    
    @staticmethod
    def database_error():
        """Simulate database error"""
        return psycopg2.Error("Simulated database error")
    
    @staticmethod
    def network_error():
        """Simulate network error"""
        from requests.exceptions import ConnectionError
        return ConnectionError("Simulated network error")
    
    @staticmethod
    def timeout_error():
        """Simulate timeout error"""
        from requests.exceptions import Timeout
        return Timeout("Simulated timeout error")


@pytest.fixture(scope="function") 
def error_simulator():
    """Error simulator for testing error handling"""
    return ErrorSimulator()