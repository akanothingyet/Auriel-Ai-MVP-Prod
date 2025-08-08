#!/usr/bin/env python3
"""
Continuous Redis Health Monitor for Auriel AI
"""
import redis
import time
import logging
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_redis_health():
    """Check health of all Redis instances"""
    instances = {
        "video": {"host": "localhost", "port": 6380},
        "ai": {"host": "localhost", "port": 6381},
        "session": {"host": "localhost", "port": 6382}
    }
    
    health_status = {}
    
    for name, config in instances.items():
        try:
            conn = redis.Redis(
                host=config["host"],
                port=config["port"],
                password="AurielRedis2024",
                socket_timeout=2,
                decode_responses=True
            )
            conn.ping()
            info = conn.info()
            
            health_status[name] = {
                "status": "healthy",
                "memory_usage": info.get("used_memory_human", "0B"),
                "connected_clients": info.get("connected_clients", 0),
                "ops_per_sec": info.get("instantaneous_ops_per_sec", 0),
                "uptime": info.get("uptime_in_seconds", 0)
            }
            logger.info(f"Redis {name} is healthy: {health_status[name]}")
            
        except Exception as e:
            health_status[name] = {
                "status": "unhealthy",
                "error": str(e)
            }
            logger.error(f"Redis {name} is unhealthy: {e}")
    
    return health_status

if __name__ == "__main__":
    while True:
        try:
            health = check_redis_health()
            
            # Save health report
            with open("/tmp/redis_health_continuous.json", "w") as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "instances": health
                }, f, indent=2)
            
            # Sleep for 30 seconds
            time.sleep(30)
            
        except KeyboardInterrupt:
            logger.info("Health monitoring stopped")
            break
        except Exception as e:
            logger.error(f"Health monitoring error: {e}")
            time.sleep(60)
