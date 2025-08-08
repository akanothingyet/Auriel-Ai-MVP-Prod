#!/usr/bin/env python3
"""
Redis Cluster Recovery and Connectivity Repair for Auriel AI
Automatically diagnoses and fixes Redis connectivity issues
"""

import redis
import json
import time
import logging
import subprocess
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import os
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class RedisInstanceStatus:
    """Status of a Redis instance"""
    name: str
    host: str
    port: int
    is_running: bool
    is_accessible: bool
    error_message: Optional[str] = None
    memory_usage: Optional[int] = None
    connected_clients: Optional[int] = None
    role: Optional[str] = None

class RedisClusterRecovery:
    """Redis cluster recovery and repair system"""
    
    # Expected Redis instances for Auriel AI
    REDIS_INSTANCES = {
        "redis-video-master": {"host": "localhost", "port": 6380, "service": "video processing"},
        "redis-ai-master": {"host": "localhost", "port": 6381, "service": "AI model caching"},
        "redis-session-master": {"host": "localhost", "port": 6382, "service": "session management"},
        "redis-main": {"host": "localhost", "port": 6379, "service": "general cache"}
    }
    
    def __init__(self, password: str = "AurielRedis2024"):
        self.password = password
        self.docker_compose_path = "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp"
        
    def check_docker_services(self) -> Dict[str, bool]:
        """Check if Redis Docker services are running"""
        try:
            result = subprocess.run(
                ["docker", "ps", "--format", "table {{.Names}}\t{{.Status}}"],
                capture_output=True, text=True, cwd=self.docker_compose_path
            )
            
            running_services = {}
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            
            redis_services = []
            for line in lines:
                if 'redis' in line.lower():
                    service_name = line.split('\t')[0]
                    status = line.split('\t')[1]
                    redis_services.append(f"{service_name}: {status}")
                    running_services[service_name] = "Up" in status
            
            logger.info(f"Found Redis services: {redis_services}")
            return running_services
            
        except Exception as e:
            logger.error(f"Failed to check Docker services: {e}")
            return {}
    
    def diagnose_redis_instance(self, name: str, host: str, port: int) -> RedisInstanceStatus:
        """Diagnose a single Redis instance"""
        logger.info(f"Diagnosing Redis instance {name} at {host}:{port}")
        
        try:
            # Try connecting without password first
            conn = redis.Redis(
                host=host, port=port, db=0,
                socket_connect_timeout=3,
                socket_timeout=3,
                decode_responses=True
            )
            conn.ping()
            
            # Get basic info
            info = conn.info()
            return RedisInstanceStatus(
                name=name,
                host=host,
                port=port,
                is_running=True,
                is_accessible=True,
                memory_usage=info.get('used_memory', 0),
                connected_clients=info.get('connected_clients', 0),
                role=info.get('role', 'unknown')
            )
            
        except redis.AuthenticationError:
            # Try with password
            try:
                conn = redis.Redis(
                    host=host, port=port, db=0, password=self.password,
                    socket_connect_timeout=3,
                    socket_timeout=3,
                    decode_responses=True
                )
                conn.ping()
                
                info = conn.info()
                return RedisInstanceStatus(
                    name=name,
                    host=host,
                    port=port,
                    is_running=True,
                    is_accessible=True,
                    memory_usage=info.get('used_memory', 0),
                    connected_clients=info.get('connected_clients', 0),
                    role=info.get('role', 'unknown')
                )
                
            except Exception as e:
                return RedisInstanceStatus(
                    name=name,
                    host=host,
                    port=port,
                    is_running=True,
                    is_accessible=False,
                    error_message=f"Authentication failed: {e}"
                )
                
        except redis.ConnectionError as e:
            return RedisInstanceStatus(
                name=name,
                host=host,
                port=port,
                is_running=False,
                is_accessible=False,
                error_message=f"Connection failed: {e}"
            )
            
        except Exception as e:
            return RedisInstanceStatus(
                name=name,
                host=host,
                port=port,
                is_running=False,
                is_accessible=False,
                error_message=f"Unknown error: {e}"
            )
    
    def fix_redis_configuration(self) -> bool:
        """Fix Redis configuration issues"""
        logger.info("Fixing Redis configuration...")
        
        try:
            # Update Redis cache connection mapping
            cache_file = "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/src/core/cache/redis_cache.py"
            if os.path.exists(cache_file):
                with open(cache_file, 'r') as f:
                    content = f.read()
                
                # Fix Redis instance configurations
                updated_content = content.replace(
                    'REDIS_INSTANCES = {\n        "master": {"host": "redis-master", "port": 6379, "db": 0},\n        "video": {"host": "redis-video-cache", "port": 6380, "db": 0},\n        "ai": {"host": "redis-ai-cache", "port": 6381, "db": 0},\n        "session": {"host": "redis-session", "port": 6382, "db": 0}\n    }',
                    'REDIS_INSTANCES = {\n        "master": {"host": "localhost", "port": 6379, "db": 0},\n        "video": {"host": "localhost", "port": 6380, "db": 0},\n        "ai": {"host": "localhost", "port": 6381, "db": 0},\n        "session": {"host": "localhost", "port": 6382, "db": 0}\n    }'
                )
                
                with open(cache_file, 'w') as f:
                    f.write(updated_content)
                
                logger.info("Updated Redis cache configuration")
                return True
                
        except Exception as e:
            logger.error(f"Failed to fix Redis configuration: {e}")
            return False
    
    def fix_connection_pool_config(self) -> bool:
        """Fix Redis connection pool configuration"""
        logger.info("Fixing Redis connection pool configuration...")
        
        try:
            pool_file = "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/src/core/cache/redis_connection_pool.py"
            if os.path.exists(pool_file):
                with open(pool_file, 'r') as f:
                    content = f.read()
                
                # Fix host configurations to use localhost
                updated_content = content.replace('"redis-video-master"', '"localhost"')
                updated_content = updated_content.replace('"redis-ai-master"', '"localhost"')
                updated_content = updated_content.replace('"redis-session-master"', '"localhost"')
                updated_content = updated_content.replace('"redis-video-replica1"', '"localhost"')
                updated_content = updated_content.replace('"redis-ai-replica1"', '"localhost"')
                updated_content = updated_content.replace('"redis-session-replica1"', '"localhost"')
                
                with open(pool_file, 'w') as f:
                    f.write(updated_content)
                
                logger.info("Updated Redis connection pool configuration")
                return True
                
        except Exception as e:
            logger.error(f"Failed to fix connection pool configuration: {e}")
            return False
    
    def restart_redis_services(self) -> bool:
        """Restart Redis Docker services"""
        logger.info("Restarting Redis services...")
        
        try:
            # Find and restart Redis containers
            redis_containers = [
                "redis-video-master", "redis-ai-master", "redis-session-master"
            ]
            
            for container in redis_containers:
                try:
                    subprocess.run(
                        ["docker", "restart", container], 
                        capture_output=True, check=True,
                        cwd=self.docker_compose_path
                    )
                    logger.info(f"Restarted {container}")
                except subprocess.CalledProcessError as e:
                    logger.warning(f"Failed to restart {container}: {e}")
            
            # Wait for services to start
            time.sleep(10)
            return True
            
        except Exception as e:
            logger.error(f"Failed to restart Redis services: {e}")
            return False
    
    def create_redis_health_checker(self) -> bool:
        """Create Redis health monitoring service"""
        logger.info("Creating Redis health monitoring service...")
        
        health_script = '''#!/usr/bin/env python3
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
'''
        
        try:
            health_script_path = "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/redis_continuous_monitor.py"
            with open(health_script_path, 'w') as f:
                f.write(health_script)
            
            os.chmod(health_script_path, 0o755)
            logger.info(f"Created Redis health monitor at {health_script_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create health monitor: {e}")
            return False
    
    def test_ai_system_connectivity(self) -> Dict[str, Any]:
        """Test Redis connectivity from AI system perspective"""
        logger.info("Testing AI system Redis connectivity...")
        
        results = {}
        
        # Test video cache connection
        try:
            video_redis = redis.Redis(
                host="localhost", port=6380, 
                password=self.password, decode_responses=True
            )
            video_redis.ping()
            
            # Test set/get operations
            test_key = "test:video:connectivity"
            test_value = {"test": "data", "timestamp": time.time()}
            video_redis.setex(test_key, 60, json.dumps(test_value))
            retrieved = json.loads(video_redis.get(test_key))
            
            results["video_cache"] = {
                "status": "working",
                "test_passed": retrieved["test"] == "data"
            }
            
        except Exception as e:
            results["video_cache"] = {
                "status": "failed",
                "error": str(e)
            }
        
        # Test AI cache connection
        try:
            ai_redis = redis.Redis(
                host="localhost", port=6381,
                password=self.password, decode_responses=True
            )
            ai_redis.ping()
            
            # Test AI model result caching
            test_key = "test:ai:model_result"
            test_value = {
                "model_id": "test_model",
                "prediction": [0.1, 0.9],
                "confidence": 0.95
            }
            ai_redis.setex(test_key, 60, json.dumps(test_value))
            retrieved = json.loads(ai_redis.get(test_key))
            
            results["ai_cache"] = {
                "status": "working",
                "test_passed": retrieved["confidence"] == 0.95
            }
            
        except Exception as e:
            results["ai_cache"] = {
                "status": "failed", 
                "error": str(e)
            }
        
        # Test session cache connection
        try:
            session_redis = redis.Redis(
                host="localhost", port=6382,
                password=self.password, decode_responses=True
            )
            session_redis.ping()
            
            # Test session data
            test_key = "test:session:user123"
            test_value = {
                "user_id": "123",
                "session_id": "test_session",
                "authenticated": True
            }
            session_redis.setex(test_key, 60, json.dumps(test_value))
            retrieved = json.loads(session_redis.get(test_key))
            
            results["session_cache"] = {
                "status": "working",
                "test_passed": retrieved["authenticated"] == True
            }
            
        except Exception as e:
            results["session_cache"] = {
                "status": "failed",
                "error": str(e)
            }
        
        return results
    
    def run_full_recovery(self) -> Dict[str, Any]:
        """Run complete Redis cluster recovery process"""
        logger.info("Starting Redis cluster recovery process...")
        
        recovery_results = {
            "timestamp": time.time(),
            "steps": [],
            "success": False
        }
        
        # Step 1: Check Docker services
        docker_status = self.check_docker_services()
        recovery_results["steps"].append({
            "step": "check_docker_services",
            "status": "completed",
            "details": docker_status
        })
        
        # Step 2: Diagnose all Redis instances
        diagnoses = {}
        for name, config in self.REDIS_INSTANCES.items():
            diagnosis = self.diagnose_redis_instance(name, config["host"], config["port"])
            diagnoses[name] = diagnosis
        
        recovery_results["steps"].append({
            "step": "diagnose_instances",
            "status": "completed",
            "details": {name: {
                "accessible": d.is_accessible,
                "error": d.error_message
            } for name, d in diagnoses.items()}
        })
        
        # Step 3: Fix configurations
        config_fixed = self.fix_redis_configuration()
        pool_fixed = self.fix_connection_pool_config()
        
        recovery_results["steps"].append({
            "step": "fix_configurations",
            "status": "completed" if config_fixed and pool_fixed else "partial",
            "details": {
                "cache_config": config_fixed,
                "pool_config": pool_fixed
            }
        })
        
        # Step 4: Restart services if needed
        unhealthy_instances = [name for name, d in diagnoses.items() if not d.is_accessible]
        if unhealthy_instances:
            restart_success = self.restart_redis_services()
            recovery_results["steps"].append({
                "step": "restart_services",
                "status": "completed" if restart_success else "failed",
                "details": {"restarted": unhealthy_instances}
            })
        
        # Step 5: Test AI system connectivity
        connectivity_test = self.test_ai_system_connectivity()
        recovery_results["steps"].append({
            "step": "test_ai_connectivity",
            "status": "completed",
            "details": connectivity_test
        })
        
        # Step 6: Create health monitoring
        health_monitor_created = self.create_redis_health_checker()
        recovery_results["steps"].append({
            "step": "create_health_monitor",
            "status": "completed" if health_monitor_created else "failed"
        })
        
        # Determine overall success
        all_working = all(
            result["status"] == "working" 
            for result in connectivity_test.values()
        )
        
        recovery_results["success"] = all_working
        recovery_results["summary"] = {
            "total_instances": len(self.REDIS_INSTANCES),
            "accessible_instances": sum(1 for d in diagnoses.values() if d.is_accessible),
            "ai_systems_connected": all_working
        }
        
        return recovery_results

def main():
    """Run Redis cluster recovery"""
    recovery = RedisClusterRecovery()
    results = recovery.run_full_recovery()
    
    # Save results
    with open("/tmp/redis_recovery_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    # Print summary
    print(f"\n{'='*60}")
    print("REDIS CLUSTER RECOVERY RESULTS")
    print(f"{'='*60}")
    print(f"Success: {'✅ YES' if results['success'] else '❌ NO'}")
    print(f"Accessible Instances: {results['summary']['accessible_instances']}/{results['summary']['total_instances']}")
    print(f"AI Systems Connected: {'✅ YES' if results['summary']['ai_systems_connected'] else '❌ NO'}")
    
    print(f"\nSteps Completed:")
    for step in results["steps"]:
        status_emoji = "✅" if step["status"] == "completed" else "⚠️" if step["status"] == "partial" else "❌"
        print(f"  {status_emoji} {step['step']}")
    
    if results["success"]:
        print(f"\n🎉 Redis cluster recovery completed successfully!")
        print(f"All AI systems should now have Redis connectivity.")
    else:
        print(f"\n⚠️ Some issues remain. Check logs for details.")
    
    print(f"\nDetailed results saved to: /tmp/redis_recovery_results.json")

if __name__ == "__main__":
    main()