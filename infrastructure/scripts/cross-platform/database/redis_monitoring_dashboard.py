#!/usr/bin/env python3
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
        print("\nDashboard stopped by user")
    except Exception as e:
        print(f"Dashboard error: {e}")
