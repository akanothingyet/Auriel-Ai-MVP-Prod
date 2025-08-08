"""
Redis Connection Pool Manager for Auriel AI Production Cluster
Provides intelligent connection pooling, load balancing, and failover
for the 3-tier Redis architecture with high concurrency support.
"""

import redis
from redis.sentinel import Sentinel
from redis.connection import ConnectionPool
import time
import logging
import threading
import os
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import random
import hashlib
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# Check if Redis is enabled via environment variable - defaults to false for safety
REDIS_ENABLED = os.getenv('REDIS_ENABLED', 'false').lower() in ('true', '1', 'yes', 'on')


class DummyRedis:
    """Dummy Redis client for when Redis is disabled"""
    
    def __init__(self, *args, **kwargs):
        pass
    
    def ping(self):
        return True
    
    def get(self, key):
        return None
    
    def set(self, key, value, ex=None):
        return True
    
    def delete(self, *keys):
        return 0
    
    def exists(self, *keys):
        return 0
    
    def pipeline(self, transaction=True):
        return DummyPipeline()
    
    def pubsub(self):
        return DummyPubSub()
    
    def info(self):
        return {}
    
    def __getattr__(self, name):
        # Return a no-op function for any Redis method not explicitly defined
        return lambda *args, **kwargs: None


class DummyPipeline:
    """Dummy Redis pipeline for when Redis is disabled"""
    
    def __init__(self):
        pass
    
    def execute(self):
        return []
    
    def __getattr__(self, name):
        return lambda *args, **kwargs: self
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class DummyPubSub:
    """Dummy Redis pub/sub for when Redis is disabled"""
    
    def __init__(self):
        pass
    
    def subscribe(self, *channels):
        pass
    
    def unsubscribe(self, *channels):
        pass
    
    def get_message(self, timeout=None):
        return None
    
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class CacheTier(Enum):
    """Redis cache tiers for different workloads"""
    VIDEO = "video"      # Video processing cache - 8GB, Port 6380
    AI = "ai"           # AI model results cache - 6GB, Port 6381  
    SESSION = "session"  # Session/real-time cache - 2GB, Port 6382


@dataclass
class RedisInstanceConfig:
    """Configuration for a Redis instance"""
    host: str
    port: int
    password: str
    db: int = 0
    max_connections: int = 50
    retry_on_timeout: bool = True
    health_check_interval: int = 30
    socket_timeout: float = 5.0
    socket_connect_timeout: float = 5.0


@dataclass
class ConnectionPoolConfig:
    """Configuration for Redis connection pool"""
    tier: CacheTier
    master_config: RedisInstanceConfig
    replica_configs: List[RedisInstanceConfig]
    sentinel_configs: List[Tuple[str, int]]
    pool_size: int = 100
    max_overflow: int = 50
    recycle_time: int = 3600  # 1 hour
    pre_ping: bool = True
    retry_attempts: int = 3
    backoff_factor: float = 0.5


class RedisConnectionPool:
    """
    Advanced Redis connection pool with intelligent routing, 
    load balancing, and high availability for AI workloads.
    """
    
    # Production connection pool configurations
    POOL_CONFIGS = {
        CacheTier.VIDEO: ConnectionPoolConfig(
            tier=CacheTier.VIDEO,
            master_config=RedisInstanceConfig(
                host="localhost",
                port=6380,
                password="${REDIS_PASSWORD}",
                max_connections=200,  # High for video processing
                socket_timeout=10.0,  # Longer for large video data
                socket_connect_timeout=5.0
            ),
            replica_configs=[
                RedisInstanceConfig(
                    host="localhost",
                    port=6380,
                    password="${REDIS_PASSWORD}",
                    max_connections=150
                ),
                RedisInstanceConfig(
                    host="redis-video-replica2", 
                    port=6380,
                    password="${REDIS_PASSWORD}",
                    max_connections=150
                )
            ],
            sentinel_configs=[
                ("redis-sentinel1", 26379),
                ("redis-sentinel2", 26379),
                ("redis-sentinel3", 26379)
            ],
            pool_size=200,
            max_overflow=100,
            recycle_time=7200  # 2 hours for video data
        ),
        
        CacheTier.AI: ConnectionPoolConfig(
            tier=CacheTier.AI,
            master_config=RedisInstanceConfig(
                host="localhost",
                port=6381,
                password="${REDIS_PASSWORD}",
                max_connections=500,  # Very high for 52 AI systems
                socket_timeout=3.0,   # Fast for AI inference
                socket_connect_timeout=2.0
            ),
            replica_configs=[
                RedisInstanceConfig(
                    host="localhost",
                    port=6381,
                    password="${REDIS_PASSWORD}",
                    max_connections=400
                ),
                RedisInstanceConfig(
                    host="redis-ai-replica2",
                    port=6381, 
                    password="${REDIS_PASSWORD}",
                    max_connections=400
                )
            ],
            sentinel_configs=[
                ("redis-sentinel1", 26379),
                ("redis-sentinel2", 26379),
                ("redis-sentinel3", 26379)
            ],
            pool_size=500,
            max_overflow=200,
            recycle_time=3600  # 1 hour for AI predictions
        ),
        
        CacheTier.SESSION: ConnectionPoolConfig(
            tier=CacheTier.SESSION,
            master_config=RedisInstanceConfig(
                host="localhost",
                port=6382,
                password="${REDIS_PASSWORD}",
                max_connections=1000,  # Highest for user sessions
                socket_timeout=1.0,    # Fastest for real-time
                socket_connect_timeout=1.0
            ),
            replica_configs=[
                RedisInstanceConfig(
                    host="localhost",
                    port=6382,
                    password="${REDIS_PASSWORD}",
                    max_connections=500
                ),
                RedisInstanceConfig(
                    host="redis-session-replica2",
                    port=6382,
                    password="${REDIS_PASSWORD}",
                    max_connections=500
                )
            ],
            sentinel_configs=[
                ("redis-sentinel1", 26379),
                ("redis-sentinel2", 26379), 
                ("redis-sentinel3", 26379)
            ],
            pool_size=1000,
            max_overflow=500,
            recycle_time=1800  # 30 minutes for sessions
        )
    }
    
    def __init__(self, redis_password: str = "AurielRedis2024", 
                 sentinel_password: str = "AurielSentinel2024"):
        """Initialize Redis connection pools for all tiers"""
        
        self.redis_enabled = REDIS_ENABLED
        self.redis_password = redis_password
        self.sentinel_password = sentinel_password
        
        # Connection pools for each tier
        self.pools: Dict[CacheTier, Dict[str, ConnectionPool]] = {}
        self.sentinels: Dict[CacheTier, Sentinel] = {}
        
        # Connection statistics
        self.stats = {
            "connections_created": 0,
            "connections_reused": 0,
            "failovers": 0,
            "errors": 0,
            "tier_usage": {tier: 0 for tier in CacheTier}
        }
        
        # Health monitoring
        self.health_status = {tier: True for tier in CacheTier}
        self.last_health_check = {tier: 0 for tier in CacheTier}
        
        # Thread safety
        self._lock = threading.RLock()
        
        if not self.redis_enabled:
            logger.info("Redis is disabled via REDIS_ENABLED environment variable. Using dummy Redis client.")
            # Set all tiers as healthy but non-functional
            for tier in CacheTier:
                self.health_status[tier] = True
            return
        
        # Initialize all connection pools
        try:
            self._initialize_pools()
            
            # Only start health monitoring if we have at least one healthy tier
            if any(self.health_status.values()):
                self._start_health_monitoring()
            else:
                logger.warning("No healthy Redis tiers available, disabling Redis")
                self.redis_enabled = False
                
        except Exception as e:
            logger.error(f"Failed to initialize Redis connection pools: {e}")
            logger.warning("Disabling Redis due to initialization failure")
            self.redis_enabled = False
            # Set all tiers as unhealthy but don't fail
            for tier in CacheTier:
                self.health_status[tier] = False
    
    def _initialize_pools(self):
        """Initialize connection pools for all Redis tiers"""
        
        # Skip initialization if Redis is disabled
        if not self.redis_enabled:
            logger.info("Skipping Redis pool initialization (Redis disabled)")
            return
        
        for tier in CacheTier:
            config = self.POOL_CONFIGS[tier]
            
            try:
                # Create connection pools
                self.pools[tier] = {}
                
                # Test basic connectivity before creating full pools
                test_connection = redis.Redis(
                    host=config.master_config.host,
                    port=config.master_config.port,
                    password=self.redis_password,
                    db=config.master_config.db,
                    socket_timeout=2.0,
                    socket_connect_timeout=2.0,
                    retry_on_timeout=False
                )
                
                # Quick ping test to verify connectivity
                test_connection.ping()
                test_connection.close()
                
                # Initialize Sentinel for high availability (optional)
                try:
                    sentinel_list = [(host, port) for host, port in config.sentinel_configs]
                    sentinel = Sentinel(
                        sentinel_list,
                        sentinel_kwargs={
                            'password': self.sentinel_password,
                            'socket_timeout': 2.0,
                            'socket_connect_timeout': 2.0
                        }
                    )
                    self.sentinels[tier] = sentinel
                    logger.debug(f"Sentinel initialized for {tier.value} tier")
                except Exception as sentinel_error:
                    logger.warning(f"Sentinel initialization failed for {tier.value}: {sentinel_error}")
                    # Continue without sentinel
                
                # Master pool
                master_pool = ConnectionPool(
                    host=config.master_config.host,
                    port=config.master_config.port,
                    password=self.redis_password,
                    db=config.master_config.db,
                    max_connections=config.pool_size,
                    retry_on_timeout=config.master_config.retry_on_timeout,
                    socket_timeout=config.master_config.socket_timeout,
                    socket_connect_timeout=config.master_config.socket_connect_timeout,
                    health_check_interval=config.master_config.health_check_interval
                )
                self.pools[tier]['master'] = master_pool
                
                # Replica pools (optional)
                for i, replica_config in enumerate(config.replica_configs):
                    try:
                        replica_pool = ConnectionPool(
                            host=replica_config.host,
                            port=replica_config.port,
                            password=self.redis_password,
                            db=replica_config.db,
                            max_connections=replica_config.max_connections,
                            retry_on_timeout=replica_config.retry_on_timeout,
                            socket_timeout=replica_config.socket_timeout,
                            socket_connect_timeout=replica_config.socket_connect_timeout,
                            health_check_interval=replica_config.health_check_interval
                        )
                        self.pools[tier][f'replica_{i+1}'] = replica_pool
                    except Exception as replica_error:
                        logger.warning(f"Failed to initialize replica {i+1} for {tier.value}: {replica_error}")
                        # Continue without this replica
                
                # Mark tier as healthy
                self.health_status[tier] = True
                logger.info(f"Successfully initialized connection pools for {tier.value} tier")
                
            except Exception as e:
                logger.warning(f"Failed to initialize {tier.value} tier pools: {e}")
                self.health_status[tier] = False
                # Don't disable all of Redis if just one tier fails
                logger.info(f"Tier {tier.value} will use dummy Redis client")
    
    def get_connection(self, tier: CacheTier, operation: str = "read", 
                      key: Optional[str] = None) -> redis.Redis:
        """
        Get optimal Redis connection based on tier, operation type, and load balancing
        
        Args:
            tier: Cache tier (VIDEO, AI, SESSION)
            operation: Type of operation ("read", "write", "pubsub")
            key: Optional key for consistent hashing
            
        Returns:
            Redis connection instance (or DummyRedis if Redis is disabled)
        """
        
        # Return dummy client if Redis is disabled globally
        if not self.redis_enabled:
            return DummyRedis()
        
        # Return dummy client if this specific tier is unhealthy
        if not self.health_status.get(tier, False):
            logger.debug(f"Tier {tier.value} is unhealthy, returning dummy Redis client")
            return DummyRedis()
        
        with self._lock:
            # Update usage statistics
            self.stats["tier_usage"][tier] += 1
            
            try:
                # Route based on operation type
                if operation == "write" or operation == "pubsub":
                    # Always use master for writes and pub/sub
                    connection = self._get_master_connection(tier)
                else:
                    # Use load balancing for reads
                    connection = self._get_read_connection(tier, key)
                
                self.stats["connections_reused"] += 1
                return connection
                
            except Exception as e:
                self.stats["errors"] += 1
                logger.warning(f"Failed to get connection for {tier.value}: {e}")
                
                # Mark tier as unhealthy
                self.health_status[tier] = False
                
                # Fallback to master if not already tried
                if operation != "write" and operation != "pubsub":
                    try:
                        logger.debug(f"Attempting master fallback for {tier.value}")
                        return self._get_master_connection(tier)
                    except Exception as fallback_error:
                        logger.warning(f"Master fallback failed for {tier.value}: {fallback_error}")
                
                # Return dummy client as final fallback
                logger.info(f"Returning dummy Redis client for {tier.value} due to connection failures")
                return DummyRedis()
    
    def _get_master_connection(self, tier: CacheTier) -> redis.Redis:
        """Get connection to master instance"""
        
        if tier not in self.pools or 'master' not in self.pools[tier]:
            raise Exception(f"Master pool not available for tier {tier.value}")
        
        pool = self.pools[tier]['master']
        connection = redis.Redis(connection_pool=pool)
        
        # Test connection
        connection.ping()
        return connection
    
    def _get_read_connection(self, tier: CacheTier, key: Optional[str] = None) -> redis.Redis:
        """Get optimally routed read connection with load balancing"""
        
        if tier not in self.pools:
            raise Exception(f"No pools available for tier {tier.value}")
        
        # Get available replica pools
        available_replicas = []
        for pool_name, pool in self.pools[tier].items():
            if 'replica' in pool_name:
                try:
                    # Quick health check
                    test_conn = redis.Redis(connection_pool=pool)
                    test_conn.ping()
                    test_conn.close()  # Close test connection
                    available_replicas.append(pool_name)
                except Exception as e:
                    logger.debug(f"Replica {pool_name} unhealthy for {tier.value}: {e}")
        
        if not available_replicas:
            # Fallback to master if no replicas available
            logger.debug(f"No healthy replicas for {tier.value}, using master")
            return self._get_master_connection(tier)
        
        # Choose replica based on load balancing strategy
        if key:
            # Consistent hashing for cache locality
            hash_value = int(hashlib.md5(key.encode()).hexdigest(), 16)
            replica_index = hash_value % len(available_replicas)
            chosen_replica = available_replicas[replica_index]
        else:
            # Round-robin for general reads
            replica_index = self.stats["tier_usage"][tier] % len(available_replicas)
            chosen_replica = available_replicas[replica_index]
        
        pool = self.pools[tier][chosen_replica]
        connection = redis.Redis(connection_pool=pool)
        
        return connection
    
    def _start_health_monitoring(self):
        """Start background health monitoring for all tiers"""
        
        # Skip health monitoring if Redis is disabled
        if not self.redis_enabled:
            logger.info("Redis health monitoring skipped (Redis disabled)")
            return
        
        def health_monitor():
            while True:
                try:
                    for tier in CacheTier:
                        self._check_tier_health(tier)
                    time.sleep(30)  # Check every 30 seconds
                except Exception as e:
                    logger.error(f"Health monitoring error: {e}")
                    time.sleep(60)  # Longer delay on error
        
        monitor_thread = threading.Thread(target=health_monitor, daemon=True)
        monitor_thread.start()
        logger.info("Started Redis health monitoring")
    
    def _check_tier_health(self, tier: CacheTier):
        """Check health of specific tier and update status"""
        
        # Skip health checks if Redis is disabled
        if not self.redis_enabled:
            self.health_status[tier] = True
            self.last_health_check[tier] = time.time()
            return
        
        try:
            # Test master connection
            master_pool = self.pools[tier]['master']
            master_conn = redis.Redis(connection_pool=master_pool)
            master_conn.ping()
            
            # Test at least one replica
            replica_healthy = False
            for pool_name, pool in self.pools[tier].items():
                if 'replica' in pool_name:
                    try:
                        replica_conn = redis.Redis(connection_pool=pool)
                        replica_conn.ping()
                        replica_healthy = True
                        break
                    except:
                        continue
            
            # Update health status
            previous_status = self.health_status[tier]
            self.health_status[tier] = True
            self.last_health_check[tier] = time.time()
            
            if not previous_status:
                logger.info(f"Tier {tier.value} recovered and healthy")
                
        except Exception as e:
            self.health_status[tier] = False
            logger.warning(f"Tier {tier.value} health check failed: {e}")
    
    @contextmanager
    def get_pipeline(self, tier: CacheTier, transaction: bool = True):
        """Get Redis pipeline for batch operations"""
        
        connection = self.get_connection(tier, operation="write")
        pipeline = connection.pipeline(transaction=transaction)
        
        try:
            yield pipeline
        finally:
            # Execute pipeline if not already executed
            try:
                pipeline.execute()
            except:
                pass  # Pipeline may have been executed already
    
    def get_pubsub(self, tier: CacheTier):
        """Get pub/sub connection for real-time features"""
        
        connection = self.get_connection(tier, operation="pubsub")
        return connection.pubsub()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics"""
        
        pool_stats = {}
        
        for tier in CacheTier:
            tier_stats = {
                "healthy": self.health_status.get(tier, False),
                "last_health_check": self.last_health_check.get(tier, 0),
                "pools": {}
            }
            
            # Only get pool stats if pools exist for this tier
            if tier in self.pools:
                for pool_name, pool in self.pools[tier].items():
                    try:
                        tier_stats["pools"][pool_name] = {
                            "created_connections": getattr(pool, 'created_connections', 0),
                            "available_connections": len(getattr(pool, '_available_connections', [])),
                            "in_use_connections": len(getattr(pool, '_in_use_connections', []))
                        }
                    except Exception as e:
                        tier_stats["pools"][pool_name] = {
                            "error": str(e),
                            "status": "unavailable"
                        }
            
            pool_stats[tier.value] = tier_stats
        
        return {
            "redis_enabled": self.redis_enabled,
            "global_stats": self.stats,
            "tier_stats": pool_stats
        }
    
    def close_all_pools(self):
        """Close all connection pools gracefully"""
        
        with self._lock:
            for tier in CacheTier:
                if tier in self.pools:
                    for pool_name, pool in self.pools[tier].items():
                        try:
                            pool.disconnect()
                            logger.info(f"Closed {pool_name} pool for {tier.value}")
                        except Exception as e:
                            logger.warning(f"Error closing {pool_name} pool: {e}")
            
            # Clear pools dictionary
            self.pools.clear()
            logger.info("All Redis connection pools closed")


# Global connection pool instance - lazy initialization
_redis_pool_manager: Optional[RedisConnectionPool] = None
_pool_lock = threading.Lock()


def get_redis_pool_manager() -> RedisConnectionPool:
    """
    Get the global Redis pool manager instance with lazy initialization.
    Only creates the connection pool when first accessed.
    """
    global _redis_pool_manager
    
    if _redis_pool_manager is None:
        with _pool_lock:
            # Double-check locking pattern
            if _redis_pool_manager is None:
                try:
                    _redis_pool_manager = RedisConnectionPool()
                    logger.info("Redis pool manager initialized on first access")
                except Exception as e:
                    logger.error(f"Failed to initialize Redis pool manager: {e}")
                    # Create a disabled pool manager as fallback
                    _redis_pool_manager = RedisConnectionPool()
                    _redis_pool_manager.redis_enabled = False
                    logger.warning("Created disabled Redis pool manager as fallback")
    
    return _redis_pool_manager


# Convenience functions for easy access
def get_video_cache_connection(operation: str = "read", key: Optional[str] = None) -> redis.Redis:
    """Get connection to video processing cache"""
    return get_redis_pool_manager().get_connection(CacheTier.VIDEO, operation, key)


def get_ai_cache_connection(operation: str = "read", key: Optional[str] = None) -> redis.Redis:
    """Get connection to AI model results cache"""
    return get_redis_pool_manager().get_connection(CacheTier.AI, operation, key)


def get_session_cache_connection(operation: str = "read", key: Optional[str] = None) -> redis.Redis:
    """Get connection to session/real-time cache"""
    return get_redis_pool_manager().get_connection(CacheTier.SESSION, operation, key)


def get_cache_stats() -> Dict[str, Any]:
    """Get comprehensive cache statistics"""
    return get_redis_pool_manager().get_stats()


def is_redis_available() -> bool:
    """Check if Redis is available and enabled"""
    try:
        pool_manager = get_redis_pool_manager()
        return pool_manager.redis_enabled and any(pool_manager.health_status.values())
    except Exception:
        return False