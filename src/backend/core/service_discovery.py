"""Service discovery module for Auriel AI platform.

Provides automatic service URL resolution based on environment (Docker vs local).
"""

import os
import platform
from typing import Dict, Optional


def is_docker_environment() -> bool:
    """Detect if running inside Docker container."""
    try:
        # Check for Docker-specific files/env vars
        if os.getenv('DOCKER_CONTAINER') == 'true':
            return True
        if os.getenv('KUBERNETES_SERVICE_HOST'):
            return True
        if os.path.exists('/.dockerenv'):
            return True
        if os.getenv('NODE_ENV') == 'production':
            return True
        return False
    except Exception:
        return False


def get_service_url(service_name: str, default_port: Optional[int] = None) -> str:
    """Get service URL based on environment and service discovery.
    
    Args:
        service_name: Name of the service
        default_port: Default port for local development
        
    Returns:
        Complete service URL
    """
    is_docker = is_docker_environment()
    
    # Service mapping for Docker networking
    service_mapping = {
        'postgres': {
            'docker': 'postgres:5432',
            'local': f'localhost:{default_port or 5432}'
        },
        'pgbouncer': {
            'docker': 'pgbouncer:6432', 
            'local': f'localhost:{default_port or 6432}'
        },
        'redis-video': {
            'docker': 'redis-video-master:6380',
            'local': f'localhost:{default_port or 6380}'
        },
        'redis-ai': {
            'docker': 'redis-ai-master:6381',
            'local': f'localhost:{default_port or 6381}'
        },
        'redis-session': {
            'docker': 'redis-session-master:6382',
            'local': f'localhost:{default_port or 6382}'
        },
        'directus': {
            'docker': 'directus:8055',
            'local': f'localhost:{default_port or 8055}'
        },
        'kong': {
            'docker': 'kong:8000',
            'local': f'localhost:{default_port or 8000}'
        },
        'supabase-auth': {
            'docker': 'auth:9999',
            'local': f'localhost:{default_port or 9999}'
        },
        'supabase-rest': {
            'docker': 'rest:3000',
            'local': f'localhost:{default_port or 3000}'
        },
        'supabase-realtime': {
            'docker': 'realtime:4000',
            'local': f'localhost:{default_port or 4000}'
        },
        'supabase-storage': {
            'docker': 'storage:5000',
            'local': f'localhost:{default_port or 5002}'
        },
        'edge-runtime': {
            'docker': 'edge-runtime:9998',
            'local': f'localhost:{default_port or 9998}'
        },
        'ai-orchestrator': {
            'docker': 'ai-orchestrator:8000',
            'local': f'localhost:{default_port or 8001}'
        },
        'upload-handler': {
            'docker': 'upload-handler:3000',
            'local': f'localhost:{default_port or 3002}'
        },
        'video-queue-manager': {
            'docker': 'video-queue-manager:3000',
            'local': f'localhost:{default_port or 3003}'
        },
        'websocket-server': {
            'docker': 'websocket-server:3000',
            'local': f'localhost:{default_port or 3004}'
        }
    }
    
    # Check for explicit environment variable first
    env_var = f"{service_name.upper().replace('-', '_')}_URL"
    explicit_url = os.getenv(env_var)
    if explicit_url:
        return explicit_url
    
    # Use service mapping
    if service_name in service_mapping:
        host_port = service_mapping[service_name]['docker' if is_docker else 'local']
        return f"http://{host_port}"
    
    # Fallback to localhost with default or provided port
    port = default_port or 8000
    return f"http://localhost:{port}"


def get_database_url() -> str:
    """Get PostgreSQL database URL with proper connection pooling."""
    # Check for explicit DATABASE_URL first
    db_url = os.getenv('DATABASE_URL')
    if db_url:
        return db_url
    
    # Build URL from components
    is_docker = is_docker_environment()
    
    host = 'pgbouncer' if is_docker else 'localhost'
    port = 6432  # Always use pgBouncer for connection pooling
    db_name = os.getenv('DB_NAME', 'auriel_ai_db')
    user = os.getenv('DB_USER', 'postgres')
    password = os.getenv('DB_PASSWORD', '')
    
    return f"postgresql://{user}:{password}@{host}:{port}/{db_name}"


def get_redis_url(cluster_type: str = 'ai') -> str:
    """Get Redis URL for specific cluster type.
    
    Args:
        cluster_type: Type of Redis cluster ('video', 'ai', 'session')
        
    Returns:
        Redis connection URL
    """
    # Check for explicit REDIS_URL first
    redis_url = os.getenv('REDIS_URL')
    if redis_url and cluster_type == 'ai':  # Default cluster
        return redis_url
    
    # Build URL from service discovery
    service_name = f'redis-{cluster_type}'
    host_port = get_service_url(service_name).replace('http://', '')
    password = os.getenv('REDIS_PASSWORD', 'AurielRedis2024')
    
    return f"redis://:{password}@{host_port}"


def get_supabase_config() -> Dict[str, str]:
    """Get Supabase service configuration."""
    is_docker = is_docker_environment()
    
    return {
        'url': get_service_url('kong'),  # Kong gateway acts as Supabase entry point
        'anon_key': os.getenv('SUPABASE_ANON_KEY', ''),
        'service_role_key': os.getenv('SUPABASE_SERVICE_ROLE_KEY', ''),
        'auth_url': get_service_url('supabase-auth'),
        'rest_url': get_service_url('supabase-rest'),
        'realtime_url': get_service_url('supabase-realtime'),
        'storage_url': get_service_url('supabase-storage'),
        'edge_runtime_url': get_service_url('edge-runtime')
    }


def get_all_service_urls() -> Dict[str, str]:
    """Get all service URLs for health checking and monitoring."""
    services = [
        'postgres', 'pgbouncer', 'redis-video', 'redis-ai', 'redis-session',
        'directus', 'kong', 'supabase-auth', 'supabase-rest', 'supabase-realtime',
        'supabase-storage', 'edge-runtime', 'ai-orchestrator', 'upload-handler',
        'video-queue-manager', 'websocket-server'
    ]
    
    return {service: get_service_url(service) for service in services}


def validate_service_connectivity() -> Dict[str, bool]:
    """Validate connectivity to all services."""
    import requests
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    def check_service(name: str, url: str) -> tuple[str, bool]:
        try:
            # Add health endpoint check
            health_url = f"{url}/health" if not url.endswith('/health') else url
            response = requests.get(health_url, timeout=5)
            return name, response.status_code == 200
        except Exception:
            # Try basic connectivity
            try:
                response = requests.get(url, timeout=2)
                return name, response.status_code < 500
            except Exception:
                return name, False
    
    services = get_all_service_urls()
    results = {}
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        future_to_service = {
            executor.submit(check_service, name, url): name 
            for name, url in services.items()
        }
        
        for future in as_completed(future_to_service):
            name, is_healthy = future.result()
            results[name] = is_healthy
    
    return results


# Environment-specific configurations
def get_ai_orchestrator_config() -> Dict[str, str]:
    """Get AI Orchestrator service configuration."""
    return {
        'url': get_service_url('ai-orchestrator'),
        'postgres_url': get_database_url(),
        'redis_url': get_redis_url('ai'),
        'max_concurrent_jobs': os.getenv('MAX_CONCURRENT_JOBS', '4'),
        'chunk_size': os.getenv('CHUNK_SIZE', '104857600'),  # 100MB
        'gpu_memory_fraction': os.getenv('GPU_MEMORY_FRACTION', '0.8')
    }


def get_mcp_server_config() -> Dict[str, str]:
    """Get MCP Server configuration for local Supabase instance."""
    supabase_config = get_supabase_config()
    
    return {
        'supabase_url': supabase_config['url'],
        'supabase_service_role_key': supabase_config['service_role_key'],
        'postgres_url': get_database_url(),
        'redis_url': get_redis_url('session')
    }