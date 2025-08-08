#!/usr/bin/env python3
"""
Monitoring Dashboard Module for Executive Assistant
Provides real-time monitoring and metrics visualization
"""

import time
import threading
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict, deque
import json
from pathlib import Path

class MetricsCollector:
    """Collects and aggregates system metrics"""
    
    def __init__(self, window_size: int = 3600):
        self.window_size = window_size  # Default 1 hour window
        self.metrics = defaultdict(lambda: deque(maxlen=1000))
        self._lock = threading.Lock()
    
    def record(self, metric_name: str, value: float, timestamp: Optional[float] = None):
        """Record a metric value"""
        if timestamp is None:
            timestamp = time.time()
        
        with self._lock:
            self.metrics[metric_name].append({
                'value': value,
                'timestamp': timestamp
            })
    
    def get_metric(self, metric_name: str, duration: Optional[int] = None) -> List[Dict]:
        """Get metric data for a specific duration"""
        with self._lock:
            if metric_name not in self.metrics:
                return []
            
            if duration is None:
                return list(self.metrics[metric_name])
            
            cutoff = time.time() - duration
            return [m for m in self.metrics[metric_name] if m['timestamp'] > cutoff]
    
    def get_summary(self, metric_name: str) -> Dict[str, float]:
        """Get summary statistics for a metric"""
        data = self.get_metric(metric_name)
        if not data:
            return {'min': 0, 'max': 0, 'avg': 0, 'count': 0}
        
        values = [m['value'] for m in data]
        return {
            'min': min(values),
            'max': max(values),
            'avg': sum(values) / len(values),
            'count': len(values),
            'latest': values[-1] if values else 0
        }


class MonitoringDashboard:
    """Real-time monitoring dashboard for Executive Assistant system"""
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.metrics = MetricsCollector()
        self.log_dir = log_dir or Path("/tmp/executive_assistant/monitoring")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._running = False
        self._monitor_thread = None
        
        # System metrics to track
        self.tracked_metrics = {
            'task_processing_time': 'Average task processing duration',
            'task_queue_size': 'Current task queue size',
            'active_workers': 'Number of active worker threads',
            'memory_usage': 'System memory usage (MB)',
            'success_rate': 'Task success rate (%)',
            'throughput': 'Tasks processed per minute',
            'error_rate': 'Errors per minute',
            'agent_utilization': 'Agent utilization percentage'
        }
    
    def start(self):
        """Start the monitoring dashboard"""
        if self._running:
            return
        
        self._running = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
    
    def stop(self):
        """Stop the monitoring dashboard"""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=2)
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self._running:
            try:
                # Simulate system monitoring
                import psutil
                
                # Record memory usage
                process = psutil.Process()
                memory_mb = process.memory_info().rss / 1024 / 1024
                self.metrics.record('memory_usage', memory_mb)
                
                # Record CPU usage
                cpu_percent = process.cpu_percent(interval=0.1)
                self.metrics.record('cpu_usage', cpu_percent)
                
                time.sleep(5)  # Update every 5 seconds
                
            except Exception:
                pass  # Ignore errors in monitoring loop
    
    def record_task_completion(self, task_id: str, duration: float, success: bool):
        """Record task completion metrics"""
        self.metrics.record('task_processing_time', duration)
        self.metrics.record('task_completed', 1 if success else 0)
        
        # Update success rate
        recent_tasks = self.metrics.get_metric('task_completed', duration=300)  # Last 5 minutes
        if recent_tasks:
            success_count = sum(m['value'] for m in recent_tasks)
            success_rate = (success_count / len(recent_tasks)) * 100
            self.metrics.record('success_rate', success_rate)
    
    def update_queue_size(self, size: int):
        """Update task queue size metric"""
        self.metrics.record('task_queue_size', size)
    
    def update_active_workers(self, count: int):
        """Update active worker count"""
        self.metrics.record('active_workers', count)
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get all dashboard data for display"""
        dashboard = {
            'timestamp': datetime.now().isoformat(),
            'metrics': {},
            'alerts': []
        }
        
        # Collect all metrics
        for metric_name, description in self.tracked_metrics.items():
            summary = self.metrics.get_summary(metric_name)
            dashboard['metrics'][metric_name] = {
                'description': description,
                'current': summary.get('latest', 0),
                'min': summary.get('min', 0),
                'max': summary.get('max', 0),
                'avg': summary.get('avg', 0)
            }
        
        # Check for alerts
        if dashboard['metrics'].get('error_rate', {}).get('current', 0) > 10:
            dashboard['alerts'].append({
                'level': 'warning',
                'message': 'High error rate detected'
            })
        
        if dashboard['metrics'].get('task_queue_size', {}).get('current', 0) > 100:
            dashboard['alerts'].append({
                'level': 'warning',
                'message': 'Large task queue backlog'
            })
        
        return dashboard
    
    def save_snapshot(self):
        """Save current dashboard snapshot to file"""
        snapshot_file = self.log_dir / f"snapshot_{int(time.time())}.json"
        dashboard_data = self.get_dashboard_data()
        
        with open(snapshot_file, 'w') as f:
            json.dump(dashboard_data, f, indent=2)
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall system health status"""
        metrics = self.get_dashboard_data()['metrics']
        
        # Calculate health score
        health_score = 100
        
        # Deduct points for issues
        error_rate = metrics.get('error_rate', {}).get('current', 0)
        if error_rate > 5:
            health_score -= min(error_rate, 30)
        
        queue_size = metrics.get('task_queue_size', {}).get('current', 0)
        if queue_size > 50:
            health_score -= min(queue_size / 10, 20)
        
        success_rate = metrics.get('success_rate', {}).get('current', 100)
        if success_rate < 90:
            health_score -= (90 - success_rate)
        
        health_score = max(0, health_score)
        
        return {
            'score': health_score,
            'status': 'healthy' if health_score > 80 else 'degraded' if health_score > 60 else 'unhealthy',
            'metrics': metrics,
            'timestamp': datetime.now().isoformat()
        }


# Global dashboard instance
_dashboard_instance = None

def get_dashboard() -> MonitoringDashboard:
    """Get or create the global dashboard instance"""
    global _dashboard_instance
    if _dashboard_instance is None:
        _dashboard_instance = MonitoringDashboard()
        _dashboard_instance.start()
    return _dashboard_instance


def format_dashboard_output(dashboard_data: Dict[str, Any]) -> str:
    """Format dashboard data for console output"""
    lines = [
        "=" * 60,
        "Executive Assistant Monitoring Dashboard",
        "=" * 60,
        f"Timestamp: {dashboard_data['timestamp']}",
        ""
    ]
    
    # Format metrics
    lines.append("System Metrics:")
    lines.append("-" * 40)
    
    for metric_name, data in dashboard_data['metrics'].items():
        lines.append(f"{data['description']}:")
        lines.append(f"  Current: {data['current']:.2f}")
        lines.append(f"  Avg: {data['avg']:.2f} (Min: {data['min']:.2f}, Max: {data['max']:.2f})")
        lines.append("")
    
    # Format alerts
    if dashboard_data['alerts']:
        lines.append("Active Alerts:")
        lines.append("-" * 40)
        for alert in dashboard_data['alerts']:
            lines.append(f"[{alert['level'].upper()}] {alert['message']}")
    
    return "\n".join(lines)


if __name__ == "__main__":
    # Test the monitoring dashboard
    dashboard = get_dashboard()
    
    # Simulate some metrics
    import random
    
    for i in range(10):
        dashboard.record_task_completion(
            f"task_{i}",
            random.uniform(0.1, 2.0),
            random.random() > 0.1
        )
        dashboard.update_queue_size(random.randint(0, 50))
        dashboard.update_active_workers(random.randint(1, 8))
        time.sleep(0.1)
    
    # Display dashboard
    print(format_dashboard_output(dashboard.get_dashboard_data()))
    
    # Get health status
    health = dashboard.get_health_status()
    print(f"\nSystem Health: {health['status']} (Score: {health['score']})")