"""
System 49: Performance Analytics Engine
Analyzes system performance and generates analytics reports
"""

import pandas as pd
import numpy as np
import logging
import time
import psutil
from typing import List, Dict, Any, Optional
import yaml
import os
from datetime import datetime, timedelta
class PerformanceAnalyticsEngine:
    def __init__(self):
        self.system_id = "49"
        self.system_name = "Performance Analytics Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Performance tracking
        self.metrics_buffer = []
        self.system_metrics = {}
        self.start_time = time.time()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Analyze system performance and generate analytics reports.
        
        Args:
            video_path: Path to the video file (for context)
            **kwargs: Additional parameters including system performance data
            
        Returns:
            Dictionary containing performance analytics
        """
        try:
            metadata = kwargs.get('metadata', {})
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, kwargs.get('metadata'))
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary performance analytics processing."""
        # Collect current system metrics
        current_metrics = self._collect_system_metrics()
        
        # Analyze processing performance
        performance_analysis = self._analyze_processing_performance(metadata)
        
        # Generate resource utilization report
        resource_report = self._generate_resource_report()
        
        # Calculate performance scores
        performance_scores = self._calculate_performance_scores(current_metrics)
        
        # Generate recommendations
        recommendations = self._generate_performance_recommendations(performance_scores)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'current_metrics': current_metrics,
            'performance_analysis': performance_analysis,
            'resource_report': resource_report,
            'performance_scores': performance_scores,
            'recommendations': recommendations,
            'processing_time': time.time() - self.start_time,
            'status': 'success'
        }
        
        # Store metrics for trending analysis
        self._store_metrics(result)
        
        return result
    
    def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system performance metrics."""
        metrics = {}
        
        # CPU metrics
        metrics['cpu'] = {
            'usage_percent': psutil.cpu_percent(interval=1),
            'count': psutil.cpu_count(),
            'frequency': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
            'load_average': list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0, 0, 0]
        }
        
        # Memory metrics
        memory = psutil.virtual_memory()
        metrics['memory'] = {
            'total_gb': round(memory.total / (1024**3), 2),
            'available_gb': round(memory.available / (1024**3), 2),
            'used_gb': round(memory.used / (1024**3), 2),
            'usage_percent': memory.percent
        }
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        metrics['disk'] = {
            'total_gb': round(disk.total / (1024**3), 2),
            'used_gb': round(disk.used / (1024**3), 2),
            'free_gb': round(disk.free / (1024**3), 2),
            'usage_percent': round((disk.used / disk.total) * 100, 2)
        }
        
        # Process metrics
        process = psutil.Process()
        metrics['process'] = {
            'memory_mb': round(process.memory_info().rss / (1024**2), 2),
            'cpu_percent': process.cpu_percent(),
            'threads': process.num_threads(),
            'open_files': len(process.open_files()) if hasattr(process, 'open_files') else 0
        }
        
        # Network metrics (if available)
        try:
            network = psutil.net_io_counters()
            metrics['network'] = {
                'bytes_sent': network.bytes_sent,
                'bytes_recv': network.bytes_recv,
                'packets_sent': network.packets_sent,
                'packets_recv': network.packets_recv
            }
        except:
            metrics['network'] = None
        
        # GPU metrics (if available)
        metrics['gpu'] = self._get_gpu_metrics()
        
        return metrics
    
    def _get_gpu_metrics(self) -> Optional[Dict[str, Any]]:
        """Get GPU metrics if available."""
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                return {
                    'name': gpu.name,
                    'memory_total': gpu.memoryTotal,
                    'memory_used': gpu.memoryUsed,
                    'memory_free': gpu.memoryFree,
                    'utilization': gpu.load * 100,
                    'temperature': gpu.temperature
                }
        except:
            pass
        return None
    
    def _analyze_processing_performance(self, metadata: Dict = None) -> Dict[str, Any]:
        """Analyze processing performance across AI systems."""
        analysis = {
            'total_systems_active': 0,
            'avg_processing_time': 0.0,
            'bottleneck_systems': [],
            'efficiency_score': 0.0,
            'throughput_fps': 0.0
        }
        
        if metadata and 'system_performances' in metadata:
            performances = metadata['system_performances']
            
            processing_times = []
            bottlenecks = []
            
            for system_id, perf_data in performances.items():
                if 'processing_time' in perf_data:
                    processing_times.append(perf_data['processing_time'])
                    
                    # Identify bottlenecks (systems taking > 5 seconds)
                    if perf_data['processing_time'] > 5.0:
                        bottlenecks.append({
                            'system_id': system_id,
                            'processing_time': perf_data['processing_time']
                        })
            
            if processing_times:
                analysis['total_systems_active'] = len(processing_times)
                analysis['avg_processing_time'] = np.mean(processing_times)
                analysis['bottleneck_systems'] = sorted(bottlenecks, 
                                                       key=lambda x: x['processing_time'], 
                                                       reverse=True)
                
                # Calculate efficiency score (inverse of average processing time)
                analysis['efficiency_score'] = min(1.0, 10.0 / analysis['avg_processing_time']) if analysis['avg_processing_time'] > 0 else 1.0
                
                # Estimate throughput (videos per hour)
                analysis['throughput_fps'] = 3600.0 / analysis['avg_processing_time'] if analysis['avg_processing_time'] > 0 else 0
        
        return analysis
    
    def _generate_resource_report(self) -> Dict[str, Any]:
        """Generate comprehensive resource utilization report."""
        uptime = time.time() - self.start_time
        
        report = {
            'uptime_hours': round(uptime / 3600, 2),
            'resource_alerts': [],
            'optimization_opportunities': [],
            'capacity_status': 'optimal'
        }
        
        # Check for resource alerts
        current_metrics = self._collect_system_metrics()
        
        if current_metrics['memory']['usage_percent'] > 85:
            report['resource_alerts'].append('High memory usage detected')
            report['capacity_status'] = 'warning'
        
        if current_metrics['cpu']['usage_percent'] > 90:
            report['resource_alerts'].append('High CPU usage detected')
            report['capacity_status'] = 'critical'
        
        if current_metrics['disk']['usage_percent'] > 90:
            report['resource_alerts'].append('Low disk space available')
        
        # Optimization opportunities
        if current_metrics['memory']['usage_percent'] < 30:
            report['optimization_opportunities'].append('Memory underutilized - consider increasing batch sizes')
        
        if current_metrics['cpu']['usage_percent'] < 30:
            report['optimization_opportunities'].append('CPU underutilized - consider parallel processing')
        
        return report
    
    def _calculate_performance_scores(self, metrics: Dict[str, Any]) -> Dict[str, float]:
        """Calculate overall performance scores."""
        scores = {}
        
        # CPU performance score (inverse of usage, higher is better for headroom)
        cpu_usage = metrics['cpu']['usage_percent']
        scores['cpu_efficiency'] = max(0, (100 - cpu_usage) / 100)
        
        # Memory efficiency score
        memory_usage = metrics['memory']['usage_percent']
        scores['memory_efficiency'] = max(0, (100 - memory_usage) / 100)
        
        # Disk efficiency score
        disk_usage = metrics['disk']['usage_percent']
        scores['disk_efficiency'] = max(0, (100 - disk_usage) / 100)
        
        # Overall system health score
        scores['overall_health'] = (
            scores['cpu_efficiency'] * 0.4 +
            scores['memory_efficiency'] * 0.4 +
            scores['disk_efficiency'] * 0.2
        )
        
        return scores
    
    def _generate_performance_recommendations(self, scores: Dict[str, float]) -> List[str]:
        """Generate performance improvement recommendations."""
        recommendations = []
        
        if scores['cpu_efficiency'] < 0.3:
            recommendations.append("Consider CPU optimization or scaling up compute resources")
        
        if scores['memory_efficiency'] < 0.3:
            recommendations.append("Memory usage is high - consider memory optimization or increasing RAM")
        
        if scores['disk_efficiency'] < 0.3:
            recommendations.append("Disk space is low - consider cleanup or additional storage")
        
        if scores['overall_health'] > 0.8:
            recommendations.append("System performance is excellent - consider increasing workload capacity")
        elif scores['overall_health'] > 0.6:
            recommendations.append("System performance is good - monitor for trends")
        else:
            recommendations.append("System performance needs attention - review resource allocation")
        
        if not recommendations:
            recommendations.append("System performance is optimal")
        
        return recommendations
    
    def _store_metrics(self, result: Dict[str, Any]):
        """Store metrics for trending analysis."""
        metric_entry = {
            'timestamp': datetime.now().isoformat(),
            'cpu_usage': result['current_metrics']['cpu']['usage_percent'],
            'memory_usage': result['current_metrics']['memory']['usage_percent'],
            'performance_score': result['performance_scores']['overall_health']
        }
        
        self.metrics_buffer.append(metric_entry)
        
        # Keep only last 1000 entries
        if len(self.metrics_buffer) > 1000:
            self.metrics_buffer = self.metrics_buffer[-1000:]
    
    def get_performance_trends(self) -> Dict[str, Any]:
        """Get performance trends over time."""
        if len(self.metrics_buffer) < 2:
            return {'status': 'insufficient_data'}
        
        df = pd.DataFrame(self.metrics_buffer)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        trends = {
            'cpu_trend': 'stable',
            'memory_trend': 'stable',
            'performance_trend': 'stable',
            'data_points': len(df)
        }
        
        # Calculate trends (simple slope analysis)
        if len(df) >= 10:
            recent_df = df.tail(10)
            
            # CPU trend
            cpu_slope = np.polyfit(range(len(recent_df)), recent_df['cpu_usage'], 1)[0]
            if cpu_slope > 2:
                trends['cpu_trend'] = 'increasing'
            elif cpu_slope < -2:
                trends['cpu_trend'] = 'decreasing'
            
            # Memory trend
            memory_slope = np.polyfit(range(len(recent_df)), recent_df['memory_usage'], 1)[0]
            if memory_slope > 2:
                trends['memory_trend'] = 'increasing'
            elif memory_slope < -2:
                trends['memory_trend'] = 'decreasing'
            
            # Performance trend
            perf_slope = np.polyfit(range(len(recent_df)), recent_df['performance_score'], 1)[0]
            if perf_slope > 0.02:
                trends['performance_trend'] = 'improving'
            elif perf_slope < -0.02:
                trends['performance_trend'] = 'declining'
        
        return trends
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback performance analysis with basic metrics."""
        basic_metrics = {
            'cpu_usage': psutil.cpu_percent(),
            'memory_usage': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent if hasattr(psutil, 'disk_usage') else 0
        }
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'basic_metrics': basic_metrics,
            'status': 'fallback_mode',
            'processing_time': time.time() - self.start_time
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for performance analytics system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'metrics_buffer_size': len(self.metrics_buffer),
            'uptime_hours': round((time.time() - self.start_time) / 3600, 2)
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import psutil
            dependencies['psutil'] = True
        except ImportError:
            dependencies['psutil'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        return dependencies
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config.yaml is not found."""
        return {
            'system': {
                'id': '49',
                'name': 'Performance Analytics Engine',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'analytics': {
                'metrics_retention_hours': 24,
                'alert_thresholds': {
                    'cpu_usage': 90,
                    'memory_usage': 85,
                    'disk_usage': 90
                }
            },
            'reporting': {
                'auto_generate_reports': True,
                'report_interval_minutes': 60,
                'trend_analysis_window': 100
            },
            'processing': {
                'batch_size': 1,
                'timeout': 60,
                'max_retries': 3
            }
        }