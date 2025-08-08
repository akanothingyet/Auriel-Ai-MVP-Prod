#!/usr/bin/env python3
"""
Redis Security Enhancement and Authentication Management
Configures secure Redis authentication and access controls for AI systems
"""

import redis
import json
import time
import logging
import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import hashlib
import secrets

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class RedisSecurityConfig:
    """Redis security configuration"""
    instance_name: str
    port: int
    password: str
    max_clients: int
    timeout: int
    require_auth: bool = True
    acl_enabled: bool = False

class RedisSecurityEnhancer:
    """Enhance Redis security and access controls"""
    
    def __init__(self):
        self.base_password = "AurielRedis2024"
        self.instances = {
            "video": {"port": 6380, "max_clients": 200, "timeout": 30},
            "ai": {"port": 6381, "max_clients": 500, "timeout": 10},
            "session": {"port": 6382, "max_clients": 1000, "timeout": 5}
        }
        
    def generate_secure_passwords(self) -> Dict[str, str]:
        """Generate secure passwords for each Redis instance"""
        passwords = {}
        
        for instance_name in self.instances.keys():
            # Generate unique secure password for each instance
            base = f"{self.base_password}_{instance_name}"
            secure_hash = hashlib.sha256(base.encode()).hexdigest()[:16]
            random_suffix = secrets.token_hex(8)
            passwords[instance_name] = f"Auriel_{secure_hash}_{random_suffix}"
        
        return passwords
    
    def configure_redis_auth(self, instance_name: str, port: int, password: str) -> bool:
        """Configure authentication for a Redis instance"""
        try:
            # Connect to Redis instance
            conn = redis.Redis(
                host="localhost",
                port=port,
                decode_responses=True,
                socket_timeout=5
            )
            
            # Test if already secured
            try:
                conn.ping()
                current_auth = False
            except redis.AuthenticationError:
                current_auth = True
            except redis.ConnectionError:
                logger.error(f"Cannot connect to Redis instance {instance_name} on port {port}")
                return False
            
            # Configure authentication if not already set
            if not current_auth:
                try:
                    # Set password using CONFIG SET
                    conn.config_set("requirepass", password)
                    logger.info(f"Set password for Redis {instance_name}")
                    
                    # Test authentication with new password
                    auth_conn = redis.Redis(
                        host="localhost",
                        port=port,
                        password=password,
                        decode_responses=True
                    )
                    auth_conn.ping()
                    logger.info(f"Authentication verified for Redis {instance_name}")
                    
                except Exception as e:
                    logger.warning(f"Failed to set password for {instance_name}: {e}")
                    return False
            else:
                # Test with existing password
                try:
                    auth_conn = redis.Redis(
                        host="localhost",
                        port=port, 
                        password=password,
                        decode_responses=True
                    )
                    auth_conn.ping()
                    logger.info(f"Authentication already configured for Redis {instance_name}")
                except:
                    logger.warning(f"Authentication failed for {instance_name} with provided password")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to configure auth for {instance_name}: {e}")
            return False
    
    def configure_redis_security_settings(self, instance_name: str, port: int, password: str) -> bool:
        """Configure additional security settings for Redis instance"""
        try:
            conn = redis.Redis(
                host="localhost",
                port=port,
                password=password,
                decode_responses=True
            )
            
            config = self.instances[instance_name]
            
            # Set maximum clients
            conn.config_set("maxclients", config["max_clients"])
            
            # Set timeout
            conn.config_set("timeout", config["timeout"])
            
            # Disable dangerous commands
            dangerous_commands = [
                "FLUSHDB", "FLUSHALL", "CONFIG", "DEBUG", "EVAL", 
                "SCRIPT", "SHUTDOWN", "SLAVEOF", "REPLICAOF"
            ]
            
            for cmd in dangerous_commands:
                try:
                    conn.config_set(f"rename-command {cmd}", f"{cmd}_DISABLED_{secrets.token_hex(4)}")
                except:
                    # Command might already be renamed or not exist
                    pass
            
            # Set memory policies for different tiers
            if instance_name == "video":
                conn.config_set("maxmemory-policy", "allkeys-lru")
                conn.config_set("maxmemory", "8gb")
            elif instance_name == "ai":
                conn.config_set("maxmemory-policy", "allkeys-lfu")  # LFU for AI cache
                conn.config_set("maxmemory", "6gb")
            elif instance_name == "session":
                conn.config_set("maxmemory-policy", "volatile-ttl")  # TTL for sessions
                conn.config_set("maxmemory", "2gb")
            
            # Enable key expiration events for cache management
            conn.config_set("notify-keyspace-events", "Ex")
            
            logger.info(f"Configured security settings for Redis {instance_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to configure security settings for {instance_name}: {e}")
            return False
    
    def create_redis_acl_users(self, instance_name: str, port: int, password: str) -> bool:
        """Create ACL users for different AI system components"""
        try:
            conn = redis.Redis(
                host="localhost",
                port=port,
                password=password,
                decode_responses=True
            )
            
            # Check if ACLs are supported
            try:
                conn.acl_list()
                acl_supported = True
            except:
                logger.info(f"ACLs not supported or enabled for Redis {instance_name}")
                return True  # Not a failure, just not supported
            
            if acl_supported:
                # Create AI system user
                ai_user_password = f"AI_{secrets.token_hex(16)}"
                conn.acl_setuser(
                    f"ai_system_{instance_name}",
                    enabled=True,
                    passwords=[f"+{ai_user_password}"],
                    keys=["ai:*", "model:*", "features:*", "predictions:*"],
                    commands=["+get", "+set", "+del", "+exists", "+ttl", "+expire"]
                )
                
                # Create monitoring user
                monitor_user_password = f"MONITOR_{secrets.token_hex(16)}"
                conn.acl_setuser(
                    f"monitor_{instance_name}",
                    enabled=True,
                    passwords=[f"+{monitor_user_password}"],
                    keys=["*"],
                    commands=["+info", "+ping", "+client", "+memory"]
                )
                
                logger.info(f"Created ACL users for Redis {instance_name}")
                
                # Save ACL credentials
                acl_creds = {
                    f"ai_system_{instance_name}": ai_user_password,
                    f"monitor_{instance_name}": monitor_user_password
                }
                
                with open(f"/tmp/redis_{instance_name}_acl_credentials.json", "w") as f:
                    json.dump(acl_creds, f, indent=2)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to create ACL users for {instance_name}: {e}")
            return False
    
    def validate_security_configuration(self) -> Dict[str, Any]:
        """Validate security configuration for all Redis instances"""
        validation_results = {}
        
        for instance_name, config in self.instances.items():
            port = config["port"]
            
            try:
                # Test connection without password (should fail)
                conn_no_auth = redis.Redis(
                    host="localhost",
                    port=port,
                    decode_responses=True,
                    socket_timeout=2
                )
                
                try:
                    conn_no_auth.ping()
                    auth_required = False
                except redis.AuthenticationError:
                    auth_required = True
                except:
                    auth_required = "unknown"
                
                # Test connection with password
                conn_auth = redis.Redis(
                    host="localhost",
                    port=port,
                    password=self.base_password,
                    decode_responses=True,
                    socket_timeout=2
                )
                
                try:
                    conn_auth.ping()
                    info = conn_auth.info()
                    auth_working = True
                    
                    validation_results[instance_name] = {
                        "port": port,
                        "auth_required": auth_required,
                        "auth_working": auth_working,
                        "connected_clients": info.get("connected_clients", 0),
                        "max_clients": info.get("maxclients", "unknown"),
                        "memory_usage": info.get("used_memory_human", "0B"),
                        "security_status": "secure" if auth_required and auth_working else "insecure"
                    }
                    
                except Exception as e:
                    validation_results[instance_name] = {
                        "port": port,
                        "auth_required": auth_required,
                        "auth_working": False,
                        "error": str(e),
                        "security_status": "failed"
                    }
                
            except Exception as e:
                validation_results[instance_name] = {
                    "port": port,
                    "auth_required": "unknown",
                    "auth_working": False,
                    "error": str(e),
                    "security_status": "unreachable"
                }
        
        return validation_results
    
    def create_redis_monitoring_dashboard(self) -> bool:
        """Create Redis monitoring dashboard script"""
        dashboard_script = '''#!/usr/bin/env python3
"""
Redis Security and Performance Dashboard for Auriel AI
Real-time monitoring of Redis instances with security status
"""

import redis
import time
import json
from datetime import datetime
import os

class RedisMonitoringDashboard:
    def __init__(self):
        self.instances = {
            "video": {"port": 6380, "service": "Video Processing Cache"},
            "ai": {"port": 6381, "service": "AI Model Results Cache"},
            "session": {"port": 6382, "service": "Session Management Cache"}
        }
        self.password = "AurielRedis2024"
    
    def get_instance_status(self, name, config):
        """Get detailed status for Redis instance"""
        try:
            conn = redis.Redis(
                host="localhost",
                port=config["port"],
                password=self.password,
                decode_responses=True,
                socket_timeout=2
            )
            
            info = conn.info()
            
            return {
                "status": "healthy",
                "uptime": info.get("uptime_in_seconds", 0),
                "memory_usage": info.get("used_memory_human", "0B"),
                "memory_peak": info.get("used_memory_peak_human", "0B"),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands": info.get("total_commands_processed", 0),
                "ops_per_sec": info.get("instantaneous_ops_per_sec", 0),
                "hit_rate": self.calculate_hit_rate(conn),
                "keyspace_stats": self.get_keyspace_stats(conn),
                "role": info.get("role", "unknown"),
                "redis_version": info.get("redis_version", "unknown")
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    def calculate_hit_rate(self, conn):
        """Calculate cache hit rate"""
        try:
            info = conn.info()
            hits = info.get("keyspace_hits", 0)
            misses = info.get("keyspace_misses", 0)
            total = hits + misses
            return (hits / total * 100) if total > 0 else 0
        except:
            return 0
    
    def get_keyspace_stats(self, conn):
        """Get keyspace statistics"""
        try:
            info = conn.info()
            keyspace = {}
            for key, value in info.items():
                if key.startswith("db"):
                    keyspace[key] = value
            return keyspace
        except:
            return {}
    
    def display_dashboard(self):
        """Display real-time dashboard"""
        while True:
            os.system('clear' if os.name == 'posix' else 'cls')
            
            print("=" * 80)
            print("AURIEL AI REDIS CLUSTER MONITORING DASHBOARD")
            print("=" * 80)
            print(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            total_memory = 0
            total_clients = 0
            total_ops = 0
            healthy_count = 0
            
            for name, config in self.instances.items():
                status = self.get_instance_status(name, config)
                
                print(f"📊 {config['service']} (Port {config['port']})")
                print("-" * 50)
                
                if status["status"] == "healthy":
                    healthy_count += 1
                    print(f"Status: ✅ HEALTHY")
                    print(f"Uptime: {status['uptime']} seconds")
                    print(f"Memory Usage: {status['memory_usage']} (Peak: {status['memory_peak']})")
                    print(f"Connected Clients: {status['connected_clients']}")
                    print(f"Operations/sec: {status['ops_per_sec']}")
                    print(f"Cache Hit Rate: {status['hit_rate']:.1f}%")
                    print(f"Role: {status['role']}")
                    print(f"Redis Version: {status['redis_version']}")
                    
                    # Parse memory for totals
                    try:
                        mem_str = status['memory_usage'].replace('M', '').replace('K', '').replace('B', '')
                        if 'M' in status['memory_usage']:
                            total_memory += float(mem_str.split('M')[0])
                        elif 'K' in status['memory_usage']:
                            total_memory += float(mem_str.split('K')[0]) / 1024
                    except:
                        pass
                    
                    total_clients += status['connected_clients']
                    total_ops += status['ops_per_sec']
                    
                else:
                    print(f"Status: ❌ UNHEALTHY")
                    print(f"Error: {status.get('error', 'Unknown error')}")
                
                print()
            
            print("=" * 80)
            print("CLUSTER SUMMARY")
            print("=" * 80)
            print(f"Healthy Instances: {healthy_count}/{len(self.instances)}")
            print(f"Total Memory Usage: ~{total_memory:.1f}MB")
            print(f"Total Connected Clients: {total_clients}")
            print(f"Total Operations/sec: {total_ops}")
            print()
            print("Press Ctrl+C to exit")
            
            time.sleep(5)

if __name__ == "__main__":
    try:
        dashboard = RedisMonitoringDashboard()
        dashboard.display_dashboard()
    except KeyboardInterrupt:
        print("\\nDashboard stopped by user")
    except Exception as e:
        print(f"Dashboard error: {e}")
'''
        
        try:
            dashboard_path = "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/scripts/redis_monitoring_dashboard.py"
            with open(dashboard_path, 'w') as f:
                f.write(dashboard_script)
            
            logger.info(f"Created Redis monitoring dashboard at {dashboard_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create monitoring dashboard: {e}")
            return False
    
    def run_security_enhancement(self) -> Dict[str, Any]:
        """Run complete Redis security enhancement"""
        logger.info("Starting Redis security enhancement...")
        
        results = {
            "timestamp": time.time(),
            "security_steps": [],
            "validation": {},
            "success": False
        }
        
        # Step 1: Configure authentication for all instances
        auth_results = {}
        for instance_name, config in self.instances.items():
            auth_success = self.configure_redis_auth(
                instance_name, config["port"], self.base_password
            )
            auth_results[instance_name] = auth_success
        
        results["security_steps"].append({
            "step": "configure_authentication",
            "results": auth_results,
            "success": all(auth_results.values())
        })
        
        # Step 2: Configure security settings
        security_results = {}
        for instance_name, config in self.instances.items():
            security_success = self.configure_redis_security_settings(
                instance_name, config["port"], self.base_password
            )
            security_results[instance_name] = security_success
        
        results["security_steps"].append({
            "step": "configure_security_settings",
            "results": security_results,
            "success": all(security_results.values())
        })
        
        # Step 3: Create ACL users (optional)
        acl_results = {}
        for instance_name, config in self.instances.items():
            acl_success = self.create_redis_acl_users(
                instance_name, config["port"], self.base_password
            )
            acl_results[instance_name] = acl_success
        
        results["security_steps"].append({
            "step": "create_acl_users",
            "results": acl_results,
            "success": all(acl_results.values())
        })
        
        # Step 4: Create monitoring dashboard
        dashboard_created = self.create_redis_monitoring_dashboard()
        results["security_steps"].append({
            "step": "create_monitoring_dashboard",
            "success": dashboard_created
        })
        
        # Step 5: Validate security configuration
        validation = self.validate_security_configuration()
        results["validation"] = validation
        
        # Determine overall success
        all_secure = all(
            instance.get("security_status") == "secure" 
            for instance in validation.values()
        )
        
        results["success"] = all_secure
        results["summary"] = {
            "total_instances": len(self.instances),
            "secured_instances": sum(
                1 for instance in validation.values() 
                if instance.get("security_status") == "secure"
            ),
            "authentication_enabled": all(auth_results.values()),
            "security_settings_configured": all(security_results.values()),
            "monitoring_enabled": dashboard_created
        }
        
        return results

def main():
    """Run Redis security enhancement"""
    enhancer = RedisSecurityEnhancer()
    results = enhancer.run_security_enhancement()
    
    # Save results
    with open("/tmp/redis_security_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    # Print summary
    print(f"\n{'='*60}")
    print("REDIS SECURITY ENHANCEMENT RESULTS")
    print(f"{'='*60}")
    print(f"Success: {'✅ YES' if results['success'] else '❌ NO'}")
    print(f"Secured Instances: {results['summary']['secured_instances']}/{results['summary']['total_instances']}")
    print(f"Authentication Enabled: {'✅ YES' if results['summary']['authentication_enabled'] else '❌ NO'}")
    print(f"Security Settings Configured: {'✅ YES' if results['summary']['security_settings_configured'] else '❌ NO'}")
    print(f"Monitoring Enabled: {'✅ YES' if results['summary']['monitoring_enabled'] else '❌ NO'}")
    
    print(f"\nInstance Security Status:")
    for instance_name, status in results["validation"].items():
        security_emoji = "🔒" if status.get("security_status") == "secure" else "🔓"
        print(f"  {security_emoji} {instance_name}: {status.get('security_status', 'unknown')}")
    
    if results["success"]:
        print(f"\n🔐 Redis security enhancement completed successfully!")
        print(f"All instances are now secured with authentication and proper configuration.")
        print(f"\nTo monitor Redis cluster, run:")
        print(f"python3 scripts/redis_monitoring_dashboard.py")
    else:
        print(f"\n⚠️ Some security configurations failed. Check logs for details.")
    
    print(f"\nDetailed results saved to: /tmp/redis_security_results.json")

if __name__ == "__main__":
    main()