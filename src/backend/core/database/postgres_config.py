"""
PostgreSQL Database Configuration for Auriel AI
Provides connection management and configuration for PostgreSQL database
"""

import os
import logging
import json
from typing import Dict, Any, Optional
from urllib.parse import urlparse
import psycopg2
from psycopg2 import sql
from psycopg2.pool import ThreadedConnectionPool
from psycopg2.extras import Json
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class PostgreSQLConfig:
    """PostgreSQL database configuration and connection management"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize PostgreSQL configuration"""
        self.config = config or self._load_default_config()
        self.connection_pool = None
        self._initialize_connection_pool()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default PostgreSQL configuration with 4GB optimization"""
        return {
            'host': os.getenv('POSTGRES_HOST', 'localhost'),
            'port': int(os.getenv('POSTGRES_PORT', 5432)),
            'database': os.getenv('POSTGRES_DB', 'auriel_ai_db'),
            'user': os.getenv('POSTGRES_USER', 'hudsonmolthan'),
            'password': os.getenv('POSTGRES_PASSWORD', ''),
            'min_connections': int(os.getenv('POSTGRES_MIN_CONNECTIONS', 5)),
            'max_connections': int(os.getenv('POSTGRES_MAX_CONNECTIONS', 50)),  # Optimized for 4GB
            'sslmode': os.getenv('POSTGRES_SSLMODE', 'prefer'),
            'connect_timeout': int(os.getenv('POSTGRES_CONNECT_TIMEOUT', 5)),
            'application_name': 'auriel_ai_production',
            'options': '-c shared_preload_libraries=pg_stat_statements,auto_explain',
        }
    
    def _initialize_connection_pool(self):
        """Initialize the connection pool"""
        try:
            self.connection_pool = ThreadedConnectionPool(
                minconn=self.config['min_connections'],
                maxconn=self.config['max_connections'],
                host=self.config['host'],
                port=self.config['port'],
                database=self.config['database'],
                user=self.config['user'],
                password=self.config['password'],
                sslmode=self.config['sslmode'],
                connect_timeout=self.config['connect_timeout']
            )
            logger.info(f"PostgreSQL connection pool initialized with {self.config['max_connections']} max connections")
        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL connection pool: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """Get a connection from the pool"""
        if not self.connection_pool:
            raise RuntimeError("Connection pool not initialized")
        
        conn = None
        try:
            conn = self.connection_pool.getconn()
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database connection error: {e}")
            raise
        finally:
            if conn:
                self.connection_pool.putconn(conn)
    
    @contextmanager
    def get_cursor(self, commit=True):
        """Get a cursor with automatic connection management"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                try:
                    yield cursor
                    if commit:
                        conn.commit()
                except Exception as e:
                    conn.rollback()
                    raise
    
    def execute_query(self, query: str, params: tuple = None) -> list:
        """Execute a SELECT query and return results"""
        with self.get_cursor(commit=False) as cursor:
            cursor.execute(query, params or ())
            return cursor.fetchall()
    
    def execute_command(self, command: str, params: tuple = None) -> int:
        """Execute an INSERT/UPDATE/DELETE command and return affected rows"""
        with self.get_cursor() as cursor:
            cursor.execute(command, params or ())
            return cursor.rowcount
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_cursor(commit=False) as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                return result[0] == 1
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information"""
        try:
            with self.get_cursor(commit=False) as cursor:
                # Get PostgreSQL version
                cursor.execute("SELECT version()")
                pg_version = cursor.fetchone()[0]
                
                # Get database size
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size(current_database()))
                """)
                db_size = cursor.fetchone()[0]
                
                # Get table count
                cursor.execute("""
                    SELECT COUNT(*) FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """)
                table_count = cursor.fetchone()[0]
                
                # Get connection count
                cursor.execute("""
                    SELECT COUNT(*) FROM pg_stat_activity 
                    WHERE datname = current_database()
                """)
                connection_count = cursor.fetchone()[0]
                
                return {
                    'postgresql_version': pg_version,
                    'database_size': db_size,
                    'table_count': table_count,
                    'active_connections': connection_count,
                    'pool_min_connections': self.config['min_connections'],
                    'pool_max_connections': self.config['max_connections']
                }
        except Exception as e:
            logger.error(f"Failed to get database info: {e}")
            return {}
    
    def create_tables_if_not_exist(self, schema_file: str):
        """Create tables from schema file if they don't exist"""
        try:
            with open(schema_file, 'r') as f:
                schema_sql = f.read()
            
            with self.get_cursor() as cursor:
                cursor.execute(schema_sql)
                logger.info("Database schema applied successfully")
        except Exception as e:
            logger.error(f"Failed to apply database schema: {e}")
            raise
    
    def close_pool(self):
        """Close the connection pool"""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("PostgreSQL connection pool closed")


class AurielAIDatabase:
    """High-level database interface for Auriel AI operations"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize Auriel AI database interface"""
        self.postgres = PostgreSQLConfig(config)
    
    def create_video_project(self, name: str, description: str = None, 
                           user_id: str = None, metadata: Dict = None) -> str:
        """Create a new video project and return its ID"""
        query = """
            INSERT INTO video_projects (name, description, user_id, metadata)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (name, description, user_id, Json(metadata or {})))
            return cursor.fetchone()[0]
    
    def add_video_clip(self, project_id: str, name: str, file_path: str,
                      file_size: int = None, duration: float = None,
                      resolution: str = None, fps: float = None,
                      format: str = None, metadata: Dict = None) -> str:
        """Add a video clip to a project and return its ID"""
        query = """
            INSERT INTO video_clips (project_id, name, file_path, file_size, 
                                   duration, resolution, fps, format, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (
                project_id, name, file_path, file_size, duration,
                resolution, fps, format, Json(metadata or {})
            ))
            return cursor.fetchone()[0]
    
    def save_ai_analysis(self, clip_id: str, analysis_type: str,
                        analysis_data: Dict, confidence_score: float = None,
                        ai_system_version: str = None) -> str:
        """Save AI analysis results and return the ID"""
        query = """
            INSERT INTO ai_analysis_results (clip_id, analysis_type, analysis_data,
                                           confidence_score, ai_system_version)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (
                clip_id, analysis_type, Json(analysis_data),
                confidence_score, ai_system_version
            ))
            return cursor.fetchone()[0]
    
    def save_viral_prediction(self, clip_id: str, platform: str, viral_score: float,
                            predicted_views: int = None, predicted_engagement_rate: float = None,
                            factors: Dict = None) -> str:
        """Save viral prediction results and return the ID"""
        query = """
            INSERT INTO viral_predictions (clip_id, platform, viral_score,
                                         predicted_views, predicted_engagement_rate, factors)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (
                clip_id, platform, viral_score,
                predicted_views, predicted_engagement_rate, Json(factors or {})
            ))
            return cursor.fetchone()[0]
    
    def create_processing_job(self, job_type: str, input_data: Dict) -> str:
        """Create a new processing job and return its ID"""
        query = """
            INSERT INTO processing_jobs (job_type, input_data)
            VALUES (%s, %s)
            RETURNING id
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (job_type, Json(input_data)))
            return cursor.fetchone()[0]
    
    def update_job_status(self, job_id: str, status: str, progress_percent: int = None,
                         output_data: Dict = None, error_message: str = None):
        """Update processing job status"""
        if status == 'running' and progress_percent is None:
            progress_percent = 0
        elif status == 'completed' and progress_percent is None:
            progress_percent = 100
        
        query = """
            UPDATE processing_jobs 
            SET status = %s, progress_percent = %s, output_data = %s, error_message = %s,
                started_at = CASE WHEN status = 'pending' AND %s = 'running' THEN NOW() ELSE started_at END,
                completed_at = CASE WHEN %s IN ('completed', 'failed') THEN NOW() ELSE completed_at END
            WHERE id = %s
        """
        with self.postgres.get_cursor() as cursor:
            cursor.execute(query, (
                status, progress_percent, Json(output_data) if output_data else None, error_message,
                status, status, job_id
            ))
    
    def get_project_clips(self, project_id: str) -> list:
        """Get all clips for a project"""
        query = """
            SELECT id, name, file_path, file_size, duration, resolution, fps, format, metadata, created_at
            FROM video_clips
            WHERE project_id = %s
            ORDER BY created_at DESC
        """
        return self.postgres.execute_query(query, (project_id,))
    
    def get_clip_analysis(self, clip_id: str, analysis_type: str = None) -> list:
        """Get AI analysis results for a clip"""
        if analysis_type:
            query = """
                SELECT analysis_type, analysis_data, confidence_score, ai_system_version, created_at
                FROM ai_analysis_results
                WHERE clip_id = %s AND analysis_type = %s
                ORDER BY created_at DESC
            """
            params = (clip_id, analysis_type)
        else:
            query = """
                SELECT analysis_type, analysis_data, confidence_score, ai_system_version, created_at
                FROM ai_analysis_results
                WHERE clip_id = %s
                ORDER BY created_at DESC
            """
            params = (clip_id,)
        
        return self.postgres.execute_query(query, params)
    
    def get_platform_config(self, platform: str) -> Dict:
        """Get platform configuration"""
        query = "SELECT config FROM platform_configs WHERE platform = %s AND active = true"
        result = self.postgres.execute_query(query, (platform,))
        return result[0][0] if result else {}
    
    def test_connection(self) -> bool:
        """Test database connection"""
        return self.postgres.test_connection()
    
    def get_database_status(self) -> Dict[str, Any]:
        """Get comprehensive database status"""
        return self.postgres.get_database_info()
    
    def close(self):
        """Close database connections"""
        self.postgres.close_pool()


# Global database instance
db = None

def get_database() -> AurielAIDatabase:
    """Get the global database instance"""
    global db
    if db is None:
        db = AurielAIDatabase()
    return db

def close_database():
    """Close the global database instance"""
    global db
    if db:
        db.close()
        db = None