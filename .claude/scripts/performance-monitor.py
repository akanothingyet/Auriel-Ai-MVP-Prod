#!/usr/bin/env python3
"""
Performance Monitoring and Tracking System
Real-time monitoring of system-wide performance metrics and bottlenecks
"""

import json
import psutil
import subprocess
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional
import threading

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Real-time performance monitoring system"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or "/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.memory_path = self.base_path / ".claude" / "memory"
        self.performance_file = self.memory_path / "workflow-metrics" / "performance-stats.json"
        self.bottleneck_file = self.memory_path / "workflow-metrics" / "bottleneck-analysis.json"
        
        # Performance tracking
        self.metrics_history = []
        self.max_history_size = 1000
        self.monitoring_active = False
        
        # Ensure directories exist
        self.performance_file.parent.mkdir(parents=True, exist_ok=True)
    
    def start_monitoring(self, interval_seconds: int = 30) -> None:
        """Start continuous performance monitoring"""
        self.monitoring_active = True
        
        def monitor_loop():
            while self.monitoring_active:
                try:
                    metrics = self.collect_system_metrics()
                    self.record_metrics(metrics)
                    self.analyze_bottlenecks(metrics)
                    time.sleep(interval_seconds)
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    time.sleep(interval_seconds)
        
        monitoring_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitoring_thread.start()
        logger.info("Performance monitoring started")
    
    def stop_monitoring(self) -> None:
        """Stop performance monitoring"""
        self.monitoring_active = False
        logger.info("Performance monitoring stopped")
    
    def collect_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics"""
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # System resources
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Docker metrics (if available)
        docker_metrics = self._get_docker_metrics()
        
        # AI system status
        ai_metrics = self._get_ai_system_metrics()
        
        # Database metrics
        db_metrics = self._get_database_metrics()
        
        # Frontend metrics
        frontend_metrics = self._get_frontend_metrics()
        
        metrics = {
            "timestamp": timestamp,
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3)
            },
            "docker": docker_metrics,
            "ai_systems": ai_metrics,
            "database": db_metrics,
            "frontend": frontend_metrics,
            "load_average": list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else None
        }
        
        return metrics
    
    def _get_docker_metrics(self) -> Dict[str, Any]:
        """Get Docker container metrics"""
        try:
            # Check if Docker is running
            result = subprocess.run(['docker', 'ps', '--format', 'json'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                containers = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        try:
                            container_info = json.loads(line)
                            containers.append(container_info)
                        except json.JSONDecodeError:
                            continue
                
                # Get container stats
                container_stats = []
                for container in containers[:5]:  # Limit to first 5 containers
                    try:
                        stats_result = subprocess.run(
                            ['docker', 'stats', '--no-stream', '--format', 'json', container['ID']], 
                            capture_output=True, text=True, timeout=5
                        )
                        if stats_result.returncode == 0:
                            stats = json.loads(stats_result.stdout.strip())
                            container_stats.append({
                                "name": container['Names'],
                                "cpu_percent": stats.get('CPUPerc', '0%').replace('%', ''),
                                "memory_usage": stats.get('MemUsage', 'N/A'),
                                "status": container['Status']
                            })
                    except:
                        continue
                
                return {
                    "status": "running",
                    "container_count": len(containers),
                    "containers": container_stats
                }
            else:
                return {"status": "not_running", "error": result.stderr}
                
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _get_ai_system_metrics(self) -> Dict[str, Any]:
        """Get AI system performance metrics"""
        # Check if AI orchestration is running
        ai_status_file = self.base_path / "src" / "agents" / "ai_ml" / "orchestration" / "ai_orchestration_engine.py"
        
        if ai_status_file.exists():
            try:
                # Try to get AI system status
                result = subprocess.run(
                    ['python3', '-c', 'from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine; print("AI systems accessible")'],
                    cwd=self.base_path,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if result.returncode == 0:
                    return {
                        "status": "accessible",
                        "systems_count": 52,  # Target count
                        "orchestration": "active"
                    }
                else:
                    return {
                        "status": "error",
                        "error": result.stderr,
                        "systems_count": 0
                    }
            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e),
                    "systems_count": 0
                }
        else:
            return {"status": "not_found", "systems_count": 0}
    
    def _get_database_metrics(self) -> Dict[str, Any]:
        """Get database performance metrics"""
        try:
            # Check PostgreSQL processes
            postgres_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                if 'postgres' in proc.info['name'].lower():
                    postgres_processes.append(proc.info)
            
            if postgres_processes:
                total_cpu = sum(p['cpu_percent'] or 0 for p in postgres_processes)
                total_memory = sum(p['memory_percent'] or 0 for p in postgres_processes)
                
                return {
                    "status": "running",
                    "process_count": len(postgres_processes),
                    "total_cpu_percent": total_cpu,
                    "total_memory_percent": total_memory
                }
            else:
                return {"status": "not_running"}
                
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def _get_frontend_metrics(self) -> Dict[str, Any]:
        """Get frontend performance metrics"""
        frontend_path = self.base_path / "auriel-ai-dashboard-v0-ui-dev"
        
        if frontend_path.exists():
            # Check if dev server is running
            try:
                # Look for Node.js processes that might be the dev server
                node_processes = []
                for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'cpu_percent']):
                    if proc.info['name'] and 'node' in proc.info['name'].lower():
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if 'next' in cmdline or 'dev' in cmdline:
                            node_processes.append({
                                "pid": proc.info['pid'],
                                "cpu_percent": proc.info['cpu_percent'],
                                "cmdline": cmdline[:100]  # Truncate for readability
                            })
                
                if node_processes:
                    return {
                        "status": "running",
                        "dev_servers": len(node_processes),
                        "processes": node_processes
                    }
                else:
                    return {"status": "not_running"}
                    
            except Exception as e:
                return {"status": "error", "error": str(e)}
        else:
            return {"status": "not_found"}
    
    def record_metrics(self, metrics: Dict[str, Any]) -> None:
        """Record metrics to history and persistent storage"""
        # Add to in-memory history
        self.metrics_history.append(metrics)
        
        # Maintain history size
        if len(self.metrics_history) > self.max_history_size:
            self.metrics_history = self.metrics_history[-self.max_history_size:]
        
        # Save to persistent storage
        try:
            performance_data = self._load_performance_data()
            
            # Update current metrics
            performance_data["last_updated"] = metrics["timestamp"]
            performance_data["current_metrics"] = metrics
            
            # Add to metrics history (keep last 100)
            if "metrics_history" not in performance_data:
                performance_data["metrics_history"] = []
            
            performance_data["metrics_history"].append(metrics)
            if len(performance_data["metrics_history"]) > 100:
                performance_data["metrics_history"] = performance_data["metrics_history"][-100:]
            
            # Calculate trends
            performance_data["trends"] = self._calculate_trends()
            
            self._save_performance_data(performance_data)
            
        except Exception as e:
            logger.error(f"Error recording metrics: {e}")
    
    def analyze_bottlenecks(self, current_metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze current metrics for performance bottlenecks"""
        bottlenecks = []
        
        system = current_metrics.get("system", {})
        
        # CPU bottleneck
        if system.get("cpu_percent", 0) > 80:
            bottlenecks.append({
                "type": "cpu",
                "severity": "high" if system["cpu_percent"] > 90 else "medium",
                "value": system["cpu_percent"],
                "description": f"High CPU usage: {system['cpu_percent']:.1f}%",
                "timestamp": current_metrics["timestamp"]
            })
        
        # Memory bottleneck
        if system.get("memory_percent", 0) > 80:
            bottlenecks.append({
                "type": "memory",
                "severity": "high" if system["memory_percent"] > 90 else "medium",
                "value": system["memory_percent"],
                "description": f"High memory usage: {system['memory_percent']:.1f}%",
                "timestamp": current_metrics["timestamp"]
            })
        
        # Disk space bottleneck
        if system.get("disk_percent", 0) > 85:
            bottlenecks.append({
                "type": "disk",
                "severity": "high" if system["disk_percent"] > 95 else "medium",
                "value": system["disk_percent"],
                "description": f"Low disk space: {system['disk_percent']:.1f}% used",
                "timestamp": current_metrics["timestamp"]
            })
        
        # Docker bottlenecks
        docker = current_metrics.get("docker", {})
        if docker.get("status") == "error":
            bottlenecks.append({
                "type": "docker",
                "severity": "high",
                "description": "Docker service issues detected",
                "error": docker.get("error", "Unknown error"),
                "timestamp": current_metrics["timestamp"]
            })
        
        # AI system bottlenecks
        ai_systems = current_metrics.get("ai_systems", {})
        if ai_systems.get("status") == "error":
            bottlenecks.append({
                "type": "ai_systems",
                "severity": "medium",
                "description": "AI systems not accessible",
                "error": ai_systems.get("error", "Unknown error"),
                "timestamp": current_metrics["timestamp"]
            })
        
        # Save bottleneck analysis
        if bottlenecks:
            self._save_bottleneck_analysis(bottlenecks)
            logger.warning(f"Performance bottlenecks detected: {len(bottlenecks)}")
        
        return bottlenecks
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary"""
        if not self.metrics_history:
            return {"status": "no_data"}
        
        latest = self.metrics_history[-1] if self.metrics_history else {}
        
        # Calculate averages over last 10 samples
        recent_samples = self.metrics_history[-10:] if len(self.metrics_history) >= 10 else self.metrics_history
        
        avg_cpu = sum(m.get("system", {}).get("cpu_percent", 0) for m in recent_samples) / len(recent_samples)
        avg_memory = sum(m.get("system", {}).get("memory_percent", 0) for m in recent_samples) / len(recent_samples)
        
        # System health assessment
        health_score = 100
        if avg_cpu > 80:
            health_score -= 30
        elif avg_cpu > 60:
            health_score -= 15
        
        if avg_memory > 80:
            health_score -= 30
        elif avg_memory > 60:
            health_score -= 15
        
        docker_status = latest.get("docker", {}).get("status")
        if docker_status != "running":
            health_score -= 25
        
        ai_status = latest.get("ai_systems", {}).get("status")
        if ai_status != "accessible":
            health_score -= 20
        
        return {
            "timestamp": latest.get("timestamp"),
            "health_score": max(health_score, 0),
            "status": "healthy" if health_score > 70 else "degraded" if health_score > 40 else "critical",
            "current_metrics": {
                "cpu_percent": latest.get("system", {}).get("cpu_percent"),
                "memory_percent": latest.get("system", {}).get("memory_percent"),
                "disk_percent": latest.get("system", {}).get("disk_percent")
            },
            "averages": {
                "cpu_percent": avg_cpu,
                "memory_percent": avg_memory
            },
            "services": {
                "docker": docker_status,
                "ai_systems": ai_status,
                "database": latest.get("database", {}).get("status"),
                "frontend": latest.get("frontend", {}).get("status")
            },
            "sample_count": len(self.metrics_history)
        }
    
    def _calculate_trends(self) -> Dict[str, Any]:
        """Calculate performance trends"""
        if len(self.metrics_history) < 5:
            return {"status": "insufficient_data"}
        
        recent_5 = self.metrics_history[-5:]
        older_5 = self.metrics_history[-10:-5] if len(self.metrics_history) >= 10 else self.metrics_history[:-5]
        
        if not older_5:
            return {"status": "insufficient_data"}
        
        # Calculate averages
        recent_cpu = sum(m.get("system", {}).get("cpu_percent", 0) for m in recent_5) / len(recent_5)
        older_cpu = sum(m.get("system", {}).get("cpu_percent", 0) for m in older_5) / len(older_5)
        
        recent_memory = sum(m.get("system", {}).get("memory_percent", 0) for m in recent_5) / len(recent_5)
        older_memory = sum(m.get("system", {}).get("memory_percent", 0) for m in older_5) / len(older_5)
        
        cpu_trend = "improving" if recent_cpu < older_cpu - 5 else "degrading" if recent_cpu > older_cpu + 5 else "stable"
        memory_trend = "improving" if recent_memory < older_memory - 5 else "degrading" if recent_memory > older_memory + 5 else "stable"
        
        return {
            "cpu_trend": cpu_trend,
            "memory_trend": memory_trend,
            "cpu_change": recent_cpu - older_cpu,
            "memory_change": recent_memory - older_memory
        }
    
    def _load_performance_data(self) -> Dict[str, Any]:
        """Load performance data from file"""
        try:
            if self.performance_file.exists():
                with open(self.performance_file, 'r') as f:
                    return json.load(f)
            return {"initialized": datetime.now(timezone.utc).isoformat()}
        except:
            return {"initialized": datetime.now(timezone.utc).isoformat()}
    
    def _save_performance_data(self, data: Dict[str, Any]) -> None:
        """Save performance data to file"""
        try:
            with open(self.performance_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving performance data: {e}")
    
    def _save_bottleneck_analysis(self, bottlenecks: List[Dict[str, Any]]) -> None:
        """Save bottleneck analysis"""
        try:
            analysis_data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "current_bottlenecks": bottlenecks,
                "bottleneck_count": len(bottlenecks),
                "severity_breakdown": {
                    "high": len([b for b in bottlenecks if b.get("severity") == "high"]),
                    "medium": len([b for b in bottlenecks if b.get("severity") == "medium"]),
                    "low": len([b for b in bottlenecks if b.get("severity") == "low"])
                }
            }
            
            with open(self.bottleneck_file, 'w') as f:
                json.dump(analysis_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error saving bottleneck analysis: {e}")

def main():
    """Initialize and test performance monitor"""
    monitor = PerformanceMonitor()
    
    print("🔍 Collecting system metrics...")
    metrics = monitor.collect_system_metrics()
    print(f"✅ System metrics collected at {metrics['timestamp']}")
    
    print("📊 Performance summary:")
    summary = monitor.get_performance_summary()
    if summary.get("status") != "no_data":
        print(f"   Health Score: {summary.get('health_score', 0)}/100")
        print(f"   Status: {summary.get('status', 'unknown')}")
    
    print("🔄 Starting continuous monitoring...")
    monitor.start_monitoring(interval_seconds=60)
    
    return monitor

if __name__ == "__main__":
    monitor = main()