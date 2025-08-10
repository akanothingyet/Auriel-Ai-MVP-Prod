"""
Centralized Service Configuration for Auriel AI
=============================================

Provides environment-based service discovery and configuration management
for all AI systems integration.
"""

import os
from typing import Dict, Any, Optional
from dataclasses import dataclass
from pathlib import Path

@dataclass
class ServiceEndpoint:
    """Service endpoint configuration"""
    host: str
    port: int
    protocol: str = "http"
    path: str = ""
    
    @property
    def url(self) -> str:
        """Get full service URL"""
        base_url = f"{self.protocol}://{self.host}:{self.port}"
        return f"{base_url}{self.path}" if self.path else base_url
    
    def health_check_url(self) -> str:
        """Get health check endpoint"""
        return f"{self.url}/health"


class ServiceConfig:
    """Centralized service configuration manager"""
    
    def __init__(self):
        self.services = self._load_service_endpoints()
        self.timeouts = self._load_timeout_config()
        self.retry_config = self._load_retry_config()
    
    def _load_service_endpoints(self) -> Dict[str, ServiceEndpoint]:
        """Load service endpoints from environment variables"""
        return {
            # AI Processing Services
            "ai_orchestrator": ServiceEndpoint(
                host=os.getenv('AI_ORCHESTRATOR_HOST', 'ai-orchestrator'),
                port=int(os.getenv('AI_ORCHESTRATOR_PORT', '8000')),
                protocol=os.getenv('AI_ORCHESTRATOR_PROTOCOL', 'http')
            ),
            "whisper_service": ServiceEndpoint(
                host=os.getenv('WHISPER_SERVICE_HOST', 'ai-orchestrator'),
                port=int(os.getenv('WHISPER_SERVICE_PORT', '8000')),
                path="/api/transcription"
            ),
            "scene_detection": ServiceEndpoint(
                host=os.getenv('SCENE_DETECTION_HOST', 'ai-orchestrator'),
                port=int(os.getenv('SCENE_DETECTION_PORT', '8000')),
                path="/api/scene-detection"
            ),
            "clip_extraction": ServiceEndpoint(
                host=os.getenv('CLIP_EXTRACTION_HOST', 'ai-orchestrator'),
                port=int(os.getenv('CLIP_EXTRACTION_PORT', '8000')),
                path="/api/clip-extraction"
            ),
            "subtitle_generation": ServiceEndpoint(
                host=os.getenv('SUBTITLE_GENERATION_HOST', 'ai-orchestrator'),
                port=int(os.getenv('SUBTITLE_GENERATION_PORT', '8000')),
                path="/api/subtitles"
            ),
            "video_processing": ServiceEndpoint(
                host=os.getenv('VIDEO_PROCESSING_HOST', 'ai-orchestrator'),
                port=int(os.getenv('VIDEO_PROCESSING_PORT', '8000')),
                path="/api/video-processing"
            ),
            
            # Infrastructure Services
            "postgres": ServiceEndpoint(
                host=os.getenv('POSTGRES_HOST', 'postgres'),
                port=int(os.getenv('POSTGRES_PORT', '5432'))
            ),
            "redis_ai": ServiceEndpoint(
                host=os.getenv('REDIS_AI_HOST', 'redis-ai-master'),
                port=int(os.getenv('REDIS_AI_PORT', '6381'))
            ),
            "redis_video": ServiceEndpoint(
                host=os.getenv('REDIS_VIDEO_HOST', 'redis-video-master'),
                port=int(os.getenv('REDIS_VIDEO_PORT', '6380'))
            ),
            "redis_session": ServiceEndpoint(
                host=os.getenv('REDIS_SESSION_HOST', 'redis-session-master'),
                port=int(os.getenv('REDIS_SESSION_PORT', '6382'))
            ),
            
            # Supabase Services
            "supabase_auth": ServiceEndpoint(
                host=os.getenv('SUPABASE_AUTH_HOST', 'auth'),
                port=int(os.getenv('SUPABASE_AUTH_PORT', '9999'))
            ),
            "supabase_storage": ServiceEndpoint(
                host=os.getenv('SUPABASE_STORAGE_HOST', 'storage'),
                port=int(os.getenv('SUPABASE_STORAGE_PORT', '5002'))
            ),
            "supabase_realtime": ServiceEndpoint(
                host=os.getenv('SUPABASE_REALTIME_HOST', 'realtime'),
                port=int(os.getenv('SUPABASE_REALTIME_PORT', '4000'))
            ),
            
            # Control Plane Services
            "directus": ServiceEndpoint(
                host=os.getenv('DIRECTUS_HOST', 'directus'),
                port=int(os.getenv('DIRECTUS_PORT', '8055'))
            ),
            "kong": ServiceEndpoint(
                host=os.getenv('KONG_HOST', 'kong'),
                port=int(os.getenv('KONG_PORT', '8000'))
            )
        }
    
    def _load_timeout_config(self) -> Dict[str, int]:
        """Load timeout configuration"""
        return {
            "connection": int(os.getenv('SERVICE_CONNECTION_TIMEOUT', '30')),
            "read": int(os.getenv('SERVICE_READ_TIMEOUT', '300')),  # 5 minutes for AI processing
            "write": int(os.getenv('SERVICE_WRITE_TIMEOUT', '60')),
            "health_check": int(os.getenv('SERVICE_HEALTH_CHECK_TIMEOUT', '10'))
        }
    
    def _load_retry_config(self) -> Dict[str, Any]:
        """Load retry configuration"""
        return {
            "max_retries": int(os.getenv('SERVICE_MAX_RETRIES', '3')),
            "backoff_factor": float(os.getenv('SERVICE_BACKOFF_FACTOR', '1.5')),
            "retry_on_status": [500, 502, 503, 504, 429],
            "retry_on_exceptions": ["ConnectionError", "TimeoutError", "ConnectTimeout"]
        }
    
    def get_service_url(self, service_name: str) -> str:
        """Get service URL by name"""
        if service_name not in self.services:
            raise ValueError(f"Unknown service: {service_name}")
        return self.services[service_name].url
    
    def get_service(self, service_name: str) -> ServiceEndpoint:
        """Get service endpoint configuration"""
        if service_name not in self.services:
            raise ValueError(f"Unknown service: {service_name}")
        return self.services[service_name]
    
    def get_database_url(self) -> str:
        """Get PostgreSQL database URL"""
        postgres = self.services["postgres"]
        db_name = os.getenv('POSTGRES_DB', 'auriel_ai_db')
        db_user = os.getenv('POSTGRES_USER', 'postgres')
        db_password = os.getenv('DB_PASSWORD', 'postgres')
        return f"postgresql://{db_user}:{db_password}@{postgres.host}:{postgres.port}/{db_name}"
    
    def get_redis_url(self, redis_type: str = "ai") -> str:
        """Get Redis URL by type (ai, video, session)"""
        service_name = f"redis_{redis_type}"
        if service_name not in self.services:
            raise ValueError(f"Unknown Redis type: {redis_type}")
        
        redis_service = self.services[service_name]
        redis_password = os.getenv('REDIS_PASSWORD', 'AurielRedis2024')
        return f"redis://:{redis_password}@{redis_service.host}:{redis_service.port}"
    
    def get_all_services(self) -> Dict[str, str]:
        """Get all service URLs"""
        return {name: service.url for name, service in self.services.items()}


# Global service configuration instance
_service_config: Optional[ServiceConfig] = None

def get_service_config() -> ServiceConfig:
    """Get global service configuration instance"""
    global _service_config
    if _service_config is None:
        _service_config = ServiceConfig()
    return _service_config


def get_service_url(service_name: str) -> str:
    """Convenience function to get service URL"""
    return get_service_config().get_service_url(service_name)


def get_database_url() -> str:
    """Convenience function to get database URL"""
    return get_service_config().get_database_url()


def get_redis_url(redis_type: str = "ai") -> str:
    """Convenience function to get Redis URL"""
    return get_service_config().get_redis_url(redis_type)