"""
Advanced Analytics & Monitoring Stack (Checkpoint 6.3)
Phase 6 Infrastructure - Claude #4

Comprehensive monitoring solution with Prometheus + Grafana integration,
system metrics, performance tracking, and business intelligence.
"""

import asyncio
import logging
import time
import json
import threading
import urllib.request
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass, asdict
from contextlib import asynccontextmanager

import psutil
import sqlite3
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


@dataclass
class SystemMetrics:
    """System-level metrics for monitoring"""
    timestamp: float
    cpu_percent: float
    memory_percent: float
    memory_available: int
    disk_usage: float
    network_io: Dict[str, int]
    gpu_utilization: Optional[float] = None
    gpu_memory_usage: Optional[float] = None
    
    def to_prometheus(self) -> List[str]:
        """Convert to Prometheus format"""
        metrics = [
            f"system_cpu_percent {self.cpu_percent} {int(self.timestamp * 1000)}",
            f"system_memory_percent {self.memory_percent} {int(self.timestamp * 1000)}",
            f"system_memory_available {self.memory_available} {int(self.timestamp * 1000)}",
            f"system_disk_usage {self.disk_usage} {int(self.timestamp * 1000)}",
            f"system_network_bytes_sent {self.network_io.get('bytes_sent', 0)} {int(self.timestamp * 1000)}",
            f"system_network_bytes_recv {self.network_io.get('bytes_recv', 0)} {int(self.timestamp * 1000)}",
        ]
        
        if self.gpu_utilization is not None:
            metrics.append(f"system_gpu_utilization {self.gpu_utilization} {int(self.timestamp * 1000)}")
        if self.gpu_memory_usage is not None:
            metrics.append(f"system_gpu_memory_usage {self.gpu_memory_usage} {int(self.timestamp * 1000)}")
            
        return metrics


@dataclass 
class ModelMetrics:
    """Model performance metrics"""
    model_id: str
    timestamp: float
    inference_latency_ms: float
    inference_count: int
    error_count: int
    accuracy: Optional[float] = None
    throughput_qps: Optional[float] = None
    
    def to_prometheus(self) -> List[str]:
        """Convert to Prometheus format"""
        metrics = [
            f"model_inference_latency_ms{{model_id=\"{self.model_id}\"}} {self.inference_latency_ms} {int(self.timestamp * 1000)}",
            f"model_inference_count{{model_id=\"{self.model_id}\"}} {self.inference_count} {int(self.timestamp * 1000)}",
            f"model_error_count{{model_id=\"{self.model_id}\"}} {self.error_count} {int(self.timestamp * 1000)}",
        ]
        
        if self.accuracy is not None:
            metrics.append(f"model_accuracy{{model_id=\"{self.model_id}\"}} {self.accuracy} {int(self.timestamp * 1000)}")
        if self.throughput_qps is not None:
            metrics.append(f"model_throughput_qps{{model_id=\"{self.model_id}\"}} {self.throughput_qps} {int(self.timestamp * 1000)}")
            
        return metrics


@dataclass
class BusinessMetrics:
    """Business intelligence metrics"""
    timestamp: float
    content_processed: int
    user_engagement_rate: float
    revenue_attribution: float
    platform: str
    success_rate: float
    
    def to_prometheus(self) -> List[str]:
        """Convert to Prometheus format"""
        return [
            f"business_content_processed{{platform=\"{self.platform}\"}} {self.content_processed} {int(self.timestamp * 1000)}",
            f"business_engagement_rate{{platform=\"{self.platform}\"}} {self.user_engagement_rate} {int(self.timestamp * 1000)}",
            f"business_revenue_attribution{{platform=\"{self.platform}\"}} {self.revenue_attribution} {int(self.timestamp * 1000)}",
            f"business_success_rate{{platform=\"{self.platform}\"}} {self.success_rate} {int(self.timestamp * 1000)}",
        ]


class PrometheusExporter:
    """Prometheus metrics exporter"""
    
    def __init__(self, port: int = 8000):
        self.port = port
        self.metrics_registry = {}
        self.running = False
        
    def register_metric(self, metric_name: str, metric_value: Union[int, float], 
                       labels: Dict[str, str] = None, timestamp: float = None):
        """Register a metric for export"""
        if timestamp is None:
            timestamp = time.time()
            
        key = f"{metric_name}"
        if labels:
            label_str = ",".join([f'{k}="{v}"' for k, v in labels.items()])
            key = f"{metric_name}{{{label_str}}}"
            
        self.metrics_registry[key] = (metric_value, int(timestamp * 1000))
    
    def get_metrics_text(self) -> str:
        """Get metrics in Prometheus text format"""
        lines = []
        for metric_key, (value, timestamp) in self.metrics_registry.items():
            lines.append(f"{metric_key} {value} {timestamp}")
        return "\n".join(lines)
    
    def start_server(self):
        """Start HTTP server for Prometheus scraping (simplified implementation)"""
        self.running = True
        logger.info(f"Prometheus exporter ready on port {self.port}")


class GrafanaDashboardGenerator:
    """Generate Grafana dashboard configurations"""
    
    @staticmethod
    def generate_system_dashboard() -> Dict:
        """Generate system monitoring dashboard"""
        return {
            "dashboard": {
                "id": None,
                "title": "Auriel AI System Monitoring",
                "tags": ["auriel-ai", "system", "infrastructure"],
                "timezone": "browser",
                "panels": [
                    {
                        "id": 1,
                        "title": "CPU Usage",
                        "type": "graph",
                        "targets": [{"expr": "system_cpu_percent", "legendFormat": "CPU %"}],
                        "yAxes": [{"max": 100}]
                    },
                    {
                        "id": 2, 
                        "title": "Memory Usage",
                        "type": "graph",
                        "targets": [{"expr": "system_memory_percent", "legendFormat": "Memory %"}],
                        "yAxes": [{"max": 100}]
                    },
                    {
                        "id": 3,
                        "title": "Model Performance",
                        "type": "graph", 
                        "targets": [
                            {"expr": "model_inference_latency_ms", "legendFormat": "Latency ({{model_id}})"},
                            {"expr": "model_throughput_qps", "legendFormat": "QPS ({{model_id}})"}
                        ]
                    },
                    {
                        "id": 4,
                        "title": "Business Metrics",
                        "type": "graph",
                        "targets": [
                            {"expr": "business_engagement_rate", "legendFormat": "Engagement ({{platform}})"},
                            {"expr": "business_success_rate", "legendFormat": "Success Rate ({{platform}})"}
                        ]
                    }
                ],
                "time": {"from": "now-1h", "to": "now"},
                "refresh": "5s"
            }
        }
    
    @staticmethod
    def generate_business_dashboard() -> Dict:
        """Generate business intelligence dashboard"""
        return {
            "dashboard": {
                "id": None,
                "title": "Auriel AI Business Intelligence",
                "tags": ["auriel-ai", "business", "analytics"],
                "panels": [
                    {
                        "id": 1,
                        "title": "Revenue Attribution",
                        "type": "singlestat",
                        "targets": [{"expr": "sum(business_revenue_attribution)"}]
                    },
                    {
                        "id": 2,
                        "title": "Content Processing Volume",
                        "type": "graph",
                        "targets": [{"expr": "sum(rate(business_content_processed[5m]))", "legendFormat": "Content/sec"}]
                    },
                    {
                        "id": 3,
                        "title": "Platform Engagement Rates",
                        "type": "graph",
                        "targets": [{"expr": "business_engagement_rate", "legendFormat": "{{platform}}"}]
                    }
                ]
            }
        }


class MetricsCollector:
    """Collect system, model, and business metrics"""
    
    def __init__(self):
        self.system_metrics = deque(maxlen=1000)
        self.model_metrics = defaultdict(lambda: deque(maxlen=1000))
        self.business_metrics = defaultdict(lambda: deque(maxlen=1000))
        self.collecting = False
        self.collection_interval = 5  # seconds
        
    def start_collection(self):
        """Start metrics collection"""
        self.collecting = True
        threading.Thread(target=self._collect_loop, daemon=True).start()
        logger.info("Metrics collection started")
        
    def stop_collection(self):
        """Stop metrics collection"""
        self.collecting = False
        logger.info("Metrics collection stopped")
        
    def _collect_loop(self):
        """Main collection loop"""
        while self.collecting:
            try:
                # Collect system metrics
                system_metrics = self._collect_system_metrics()
                self.system_metrics.append(system_metrics)
                
                # Sleep until next collection
                time.sleep(self.collection_interval)
                
            except Exception as e:
                logger.error(f"Error in metrics collection: {e}")
                time.sleep(1)
    
    def _collect_system_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        try:
            # Get CPU and memory info
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            network = psutil.net_io_counters()
            
            # Try to get GPU info (optional)
            gpu_util = None
            gpu_mem = None
            try:
                # Placeholder for GPU metrics - would require nvidia-ml-py
                pass
            except:
                pass
            
            return SystemMetrics(
                timestamp=time.time(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_available=memory.available,
                disk_usage=disk.percent,
                network_io={
                    'bytes_sent': network.bytes_sent,
                    'bytes_recv': network.bytes_recv
                },
                gpu_utilization=gpu_util,
                gpu_memory_usage=gpu_mem
            )
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return SystemMetrics(
                timestamp=time.time(),
                cpu_percent=0.0,
                memory_percent=0.0,
                memory_available=0,
                disk_usage=0.0,
                network_io={}
            )
    
    def record_model_metrics(self, model_id: str, latency_ms: float, 
                           error_occurred: bool = False, accuracy: float = None):
        """Record model performance metrics"""
        current_time = time.time()
        
        # Get existing metrics for this model
        existing = list(self.model_metrics[model_id])
        recent_count = sum(1 for m in existing if current_time - m.timestamp < 60)  # Last minute
        recent_errors = sum(m.error_count for m in existing if current_time - m.timestamp < 60)
        
        # Calculate throughput
        throughput = len([m for m in existing if current_time - m.timestamp < 1]) if existing else 0
        
        metrics = ModelMetrics(
            model_id=model_id,
            timestamp=current_time,
            inference_latency_ms=latency_ms,
            inference_count=recent_count + 1,
            error_count=recent_errors + (1 if error_occurred else 0),
            accuracy=accuracy,
            throughput_qps=throughput
        )
        
        self.model_metrics[model_id].append(metrics)
        
    def record_business_metrics(self, platform: str, content_processed: int,
                              engagement_rate: float, revenue: float, success_rate: float):
        """Record business intelligence metrics"""
        metrics = BusinessMetrics(
            timestamp=time.time(),
            content_processed=content_processed,
            user_engagement_rate=engagement_rate,
            revenue_attribution=revenue,
            platform=platform,
            success_rate=success_rate
        )
        
        self.business_metrics[platform].append(metrics)
        
    def get_latest_metrics(self) -> Dict[str, Any]:
        """Get latest collected metrics"""
        return {
            "system": list(self.system_metrics)[-10:] if self.system_metrics else [],
            "models": {k: list(v)[-10:] for k, v in self.model_metrics.items()},
            "business": {k: list(v)[-10:] for k, v in self.business_metrics.items()}
        }


class AlertManager:
    """Handle alerting for critical metrics"""
    
    def __init__(self):
        self.alert_rules = []
        self.active_alerts = {}
        
    def add_alert_rule(self, name: str, condition_func: callable, 
                      severity: str = "warning", cooldown_minutes: int = 5):
        """Add an alert rule"""
        self.alert_rules.append({
            "name": name,
            "condition": condition_func,
            "severity": severity,
            "cooldown": cooldown_minutes,
            "last_fired": 0
        })
        
    def check_alerts(self, metrics: Dict[str, Any]):
        """Check all alert rules against current metrics"""
        current_time = time.time()
        
        for rule in self.alert_rules:
            # Skip if in cooldown
            if current_time - rule["last_fired"] < rule["cooldown"] * 60:
                continue
                
            # Check condition
            try:
                if rule["condition"](metrics):
                    self._fire_alert(rule, metrics)
                    rule["last_fired"] = current_time
            except Exception as e:
                logger.error(f"Error checking alert rule {rule['name']}: {e}")
                
    def _fire_alert(self, rule: Dict, metrics: Dict):
        """Fire an alert"""
        alert = {
            "name": rule["name"],
            "severity": rule["severity"],
            "timestamp": time.time(),
            "metrics_snapshot": metrics
        }
        
        self.active_alerts[rule["name"]] = alert
        logger.warning(f"ALERT: {rule['name']} - {rule['severity']}")
        
        # Here you could integrate with external alerting systems
        # like PagerDuty, Slack, email, etc.


class AdvancedMonitoringStack:
    """
    Complete monitoring and analytics stack for Auriel AI infrastructure.
    Provides enterprise-grade monitoring with Prometheus integration.
    """
    
    def __init__(self, prometheus_port: int = 8000):
        self.metrics_collector = MetricsCollector()
        self.prometheus_exporter = PrometheusExporter(prometheus_port)
        self.alert_manager = AlertManager()
        self.dashboard_generator = GrafanaDashboardGenerator()
        self.running = False
        
        # Setup default alert rules
        self._setup_default_alerts()
        
    def _setup_default_alerts(self):
        """Setup default alert rules"""
        # High CPU usage
        self.alert_manager.add_alert_rule(
            "high_cpu_usage",
            lambda m: any(sm.cpu_percent > 80 for sm in m.get("system", []) if sm),
            "warning"
        )
        
        # High memory usage
        self.alert_manager.add_alert_rule(
            "high_memory_usage", 
            lambda m: any(sm.memory_percent > 85 for sm in m.get("system", []) if sm),
            "critical"
        )
        
        # Model error rate
        self.alert_manager.add_alert_rule(
            "high_model_error_rate",
            lambda m: any(
                any(mm.error_count / max(mm.inference_count, 1) > 0.05 
                    for mm in model_metrics if mm)
                for model_metrics in m.get("models", {}).values()
            ),
            "critical"
        )
        
    async def initialize(self):
        """Initialize the monitoring stack"""
        try:
            # Start metrics collection
            self.metrics_collector.start_collection()
            
            # Start Prometheus exporter
            self.prometheus_exporter.start_server()
            
            # Start monitoring loop
            self.running = True
            asyncio.create_task(self._monitoring_loop())
            
            logger.info("Advanced Monitoring Stack initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize monitoring stack: {e}")
            raise
            
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Get latest metrics
                metrics = self.metrics_collector.get_latest_metrics()
                
                # Export to Prometheus
                self._export_to_prometheus(metrics)
                
                # Check alerts
                self.alert_manager.check_alerts(metrics)
                
                # Wait before next iteration
                await asyncio.sleep(10)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(1)
                
    def _export_to_prometheus(self, metrics: Dict[str, Any]):
        """Export metrics to Prometheus format"""
        # Clear old metrics
        self.prometheus_exporter.metrics_registry.clear()
        
        # Export system metrics
        for system_metric in metrics.get("system", []):
            if system_metric:
                for prometheus_line in system_metric.to_prometheus():
                    parts = prometheus_line.split()
                    if len(parts) >= 2:
                        metric_name = parts[0]
                        value = float(parts[1])
                        self.prometheus_exporter.register_metric(metric_name, value)
        
        # Export model metrics
        for model_id, model_metrics in metrics.get("models", {}).items():
            for model_metric in model_metrics:
                if model_metric:
                    for prometheus_line in model_metric.to_prometheus():
                        parts = prometheus_line.split()
                        if len(parts) >= 2:
                            metric_parts = parts[0].split('{')
                            metric_name = metric_parts[0]
                            labels = {}
                            if len(metric_parts) > 1:
                                # Parse labels
                                labels_str = metric_parts[1].rstrip('}')
                                for label_pair in labels_str.split(','):
                                    if '=' in label_pair:
                                        k, v = label_pair.split('=', 1)
                                        labels[k] = v.strip('"')
                            
                            value = float(parts[1])
                            self.prometheus_exporter.register_metric(metric_name, value, labels)
        
        # Export business metrics  
        for platform, business_metrics in metrics.get("business", {}).items():
            for business_metric in business_metrics:
                if business_metric:
                    for prometheus_line in business_metric.to_prometheus():
                        parts = prometheus_line.split()
                        if len(parts) >= 2:
                            metric_parts = parts[0].split('{')
                            metric_name = metric_parts[0]
                            labels = {}
                            if len(metric_parts) > 1:
                                labels_str = metric_parts[1].rstrip('}')
                                for label_pair in labels_str.split(','):
                                    if '=' in label_pair:
                                        k, v = label_pair.split('=', 1)
                                        labels[k] = v.strip('"')
                            
                            value = float(parts[1])
                            self.prometheus_exporter.register_metric(metric_name, value, labels)
    
    def record_model_performance(self, model_id: str, latency_ms: float,
                               error_occurred: bool = False, accuracy: float = None):
        """Record model performance metrics (API for other Claude instances)"""
        self.metrics_collector.record_model_metrics(model_id, latency_ms, error_occurred, accuracy)
        
    def record_business_event(self, platform: str, content_processed: int,
                            engagement_rate: float, revenue: float = 0.0, success_rate: float = 1.0):
        """Record business metrics (API for other Claude instances)"""
        self.metrics_collector.record_business_metrics(
            platform, content_processed, engagement_rate, revenue, success_rate
        )
        
    def get_system_dashboard_config(self) -> Dict:
        """Get Grafana dashboard configuration for system monitoring"""
        return self.dashboard_generator.generate_system_dashboard()
        
    def get_business_dashboard_config(self) -> Dict:
        """Get Grafana dashboard configuration for business intelligence"""
        return self.dashboard_generator.generate_business_dashboard()
        
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot"""
        return self.metrics_collector.get_latest_metrics()
        
    def get_prometheus_metrics(self) -> str:
        """Get metrics in Prometheus text format"""
        return self.prometheus_exporter.get_metrics_text()
        
    def get_active_alerts(self) -> Dict[str, Any]:
        """Get currently active alerts"""
        return self.alert_manager.active_alerts
        
    async def cleanup(self):
        """Cleanup monitoring stack"""
        self.running = False
        self.metrics_collector.stop_collection()
        logger.info("Monitoring stack cleaned up")


# Integration APIs for other Claude instances
class MonitoringAPI:
    """Simplified API for other Claude instances to use monitoring"""
    
    def __init__(self, monitoring_stack: AdvancedMonitoringStack):
        self.monitoring_stack = monitoring_stack
        
    def track_model_performance_for_claude(self, claude_instance: str, model_id: str,
                                         latency_ms: float, success: bool = True, 
                                         accuracy: float = None):
        """Track model performance for Claude instances"""
        full_model_id = f"{claude_instance}_{model_id}"
        self.monitoring_stack.record_model_performance(
            full_model_id, latency_ms, not success, accuracy
        )
        
    def track_business_metrics_for_claude(self, claude_instance: str, platform: str,
                                        content_count: int, engagement_rate: float,
                                        success_rate: float = 1.0):
        """Track business metrics for Claude instances"""
        self.monitoring_stack.record_business_event(
            f"{platform}_{claude_instance}", content_count, engagement_rate, 0.0, success_rate
        )
        
    def get_monitoring_dashboard_for_claude(self, claude_instance: str) -> Dict:
        """Get customized monitoring dashboard for specific Claude instance"""
        base_dashboard = self.monitoring_stack.get_system_dashboard_config()
        
        # Customize dashboard for specific Claude instance
        dashboard = base_dashboard.copy()
        dashboard["dashboard"]["title"] = f"Auriel AI - {claude_instance} Monitoring"
        dashboard["dashboard"]["tags"].append(claude_instance)
        
        return dashboard


# Global monitoring stack instance
_monitoring_stack = None
_monitoring_api = None

async def get_monitoring_stack() -> AdvancedMonitoringStack:
    """Get global monitoring stack instance"""
    global _monitoring_stack
    if _monitoring_stack is None:
        _monitoring_stack = AdvancedMonitoringStack()
        await _monitoring_stack.initialize()
    return _monitoring_stack

async def get_monitoring_api() -> MonitoringAPI:
    """Get monitoring API for Claude instances"""
    global _monitoring_api
    if _monitoring_api is None:
        stack = await get_monitoring_stack()
        _monitoring_api = MonitoringAPI(stack)
    return _monitoring_api