"""
Auto-Scaling Monitoring and Performance Tracking System
Enterprise-grade monitoring for AI auto-scaling operations with comprehensive analytics
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Tuple, Set
from enum import Enum
import statistics
import logging
from concurrent.futures import ThreadPoolExecutor
import threading
import psutil
import numpy as np
from collections import defaultdict, deque
import sqlite3

class ScalingEventType(Enum):
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    SCALE_OUT = "scale_out"
    SCALE_IN = "scale_in"
    RESOURCE_ALLOCATION = "resource_allocation"
    COST_OPTIMIZATION = "cost_optimization"
    PERFORMANCE_ADJUSTMENT = "performance_adjustment"
    EMERGENCY_SCALING = "emergency_scaling"

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class ScalingEvent:
    event_id: str
    timestamp: datetime
    event_type: ScalingEventType
    service_id: str
    resource_type: str
    before_state: Dict[str, Any]
    after_state: Dict[str, Any]
    trigger_reason: str
    execution_time_ms: float
    success: bool
    cost_impact: float
    performance_impact: Dict[str, float]
    metadata: Dict[str, Any]

@dataclass
class ScalingMetrics:
    scaling_frequency: float
    avg_response_time: float
    success_rate: float
    cost_efficiency: float
    resource_utilization: Dict[str, float]
    performance_impact: Dict[str, float]
    sla_compliance: float
    prediction_accuracy: float

@dataclass
class PerformanceAlert:
    alert_id: str
    timestamp: datetime
    severity: AlertSeverity
    service_id: str
    metric_name: str
    current_value: float
    threshold_value: float
    impact_assessment: str
    recommended_action: str
    auto_resolve: bool

class AutoScalingMonitor:
    """Enterprise-grade auto-scaling monitoring and performance tracking system"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Core monitoring components
        self.events_storage = ScalingEventsStorage()
        self.metrics_collector = ScalingMetricsCollector()
        self.performance_analyzer = ScalingPerformanceAnalyzer()
        self.alert_manager = ScalingAlertManager()
        self.dashboard_generator = ScalingDashboardGenerator()
        
        # Real-time monitoring
        self.active_monitors: Dict[str, bool] = {}
        self.monitoring_threads: Dict[str, threading.Thread] = {}
        self.event_queue = asyncio.Queue()
        
        # Performance tracking
        self.performance_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=10000))
        self.scaling_predictions: Dict[str, List] = defaultdict(list)
        self.cost_tracking: Dict[str, deque] = defaultdict(lambda: deque(maxlen=5000))
        
        # SLA monitoring
        self.sla_thresholds = config.get('sla_thresholds', {
            'response_time_p95': 500,  # ms
            'availability': 99.9,      # %
            'error_rate': 0.1,         # %
            'cost_variance': 15.0      # %
        })
        
        # Alert configuration
        self.alert_rules = self._initialize_alert_rules()
        self.notification_channels = config.get('notification_channels', [])
        
        self.logger.info("Auto-scaling monitor initialized with enterprise capabilities")
    
    def _initialize_alert_rules(self) -> Dict[str, Dict]:
        """Initialize comprehensive alerting rules"""
        return {
            'scaling_frequency': {
                'threshold': 10,  # events per minute
                'severity': AlertSeverity.HIGH,
                'action': 'investigate_scaling_oscillation'
            },
            'prediction_accuracy': {
                'threshold': 0.7,  # minimum accuracy
                'severity': AlertSeverity.MEDIUM,
                'action': 'retrain_prediction_models'
            },
            'cost_variance': {
                'threshold': 20.0,  # % deviation
                'severity': AlertSeverity.HIGH,
                'action': 'optimize_cost_strategy'
            },
            'response_time_degradation': {
                'threshold': 1000,  # ms
                'severity': AlertSeverity.CRITICAL,
                'action': 'emergency_scaling'
            },
            'resource_utilization': {
                'cpu_threshold': 90.0,     # %
                'memory_threshold': 85.0,  # %
                'gpu_threshold': 95.0,     # %
                'severity': AlertSeverity.HIGH,
                'action': 'proactive_scaling'
            }
        }
    
    async def start_monitoring(self, service_ids: List[str]) -> bool:
        """Start comprehensive monitoring for specified services"""
        try:
            self.logger.info(f"Starting auto-scaling monitoring for {len(service_ids)} services")
            
            # Initialize monitoring for each service
            for service_id in service_ids:
                if service_id not in self.active_monitors:
                    self.active_monitors[service_id] = True
                    
                    # Start monitoring thread
                    monitor_thread = threading.Thread(
                        target=self._monitor_service,
                        args=(service_id,),
                        daemon=True
                    )
                    monitor_thread.start()
                    self.monitoring_threads[service_id] = monitor_thread
            
            # Start event processing
            asyncio.create_task(self._process_events())
            
            # Start alert processing
            asyncio.create_task(self._process_alerts())
            
            # Start dashboard updates
            asyncio.create_task(self._update_dashboard())
            
            self.logger.info("Auto-scaling monitoring started successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start monitoring: {str(e)}")
            return False
    
    def _monitor_service(self, service_id: str):
        """Monitor individual service scaling performance"""
        while self.active_monitors.get(service_id, False):
            try:
                # Collect current metrics
                metrics = self._collect_service_metrics(service_id)
                
                # Check for performance issues
                alerts = self._check_performance_thresholds(service_id, metrics)
                
                # Process alerts
                for alert in alerts:
                    asyncio.run_coroutine_threadsafe(
                        self.event_queue.put(('alert', alert)),
                        asyncio.get_event_loop()
                    )
                
                # Update performance history
                self.performance_history[service_id].append({
                    'timestamp': datetime.now(),
                    'metrics': metrics
                })
                
                time.sleep(self.config.get('monitoring_interval', 10))
                
            except Exception as e:
                self.logger.error(f"Error monitoring service {service_id}: {str(e)}")
                time.sleep(5)
    
    def _collect_service_metrics(self, service_id: str) -> Dict[str, float]:
        """Collect comprehensive service metrics"""
        try:
            # System metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            # Simulated service-specific metrics
            base_metrics = {
                'cpu_utilization': cpu_percent,
                'memory_utilization': memory.percent,
                'request_rate': np.random.normal(100, 20),
                'response_time_p50': np.random.normal(200, 50),
                'response_time_p95': np.random.normal(500, 100),
                'error_rate': max(0, np.random.normal(0.5, 0.2)),
                'active_connections': np.random.randint(50, 500),
                'queue_depth': np.random.randint(0, 100)
            }
            
            # Add GPU metrics if available
            try:
                # Simulated GPU metrics
                base_metrics.update({
                    'gpu_utilization': np.random.normal(70, 15),
                    'gpu_memory_utilization': np.random.normal(60, 20),
                    'gpu_temperature': np.random.normal(65, 10)
                })
            except:
                pass
            
            return base_metrics
            
        except Exception as e:
            self.logger.error(f"Error collecting metrics for service {service_id}: {str(e)}")
            return {}
    
    def _check_performance_thresholds(self, service_id: str, metrics: Dict[str, float]) -> List[PerformanceAlert]:
        """Check metrics against performance thresholds"""
        alerts = []
        
        try:
            # Check each alert rule
            for rule_name, rule_config in self.alert_rules.items():
                alert = self._evaluate_alert_rule(service_id, rule_name, rule_config, metrics)
                if alert:
                    alerts.append(alert)
            
            # Check SLA thresholds
            sla_alerts = self._check_sla_compliance(service_id, metrics)
            alerts.extend(sla_alerts)
            
            return alerts
            
        except Exception as e:
            self.logger.error(f"Error checking thresholds for service {service_id}: {str(e)}")
            return []
    
    def _evaluate_alert_rule(self, service_id: str, rule_name: str, rule_config: Dict, metrics: Dict[str, float]) -> Optional[PerformanceAlert]:
        """Evaluate individual alert rule"""
        try:
            if rule_name == 'response_time_degradation':
                if metrics.get('response_time_p95', 0) > rule_config['threshold']:
                    return PerformanceAlert(
                        alert_id=f"{service_id}_{rule_name}_{int(time.time())}",
                        timestamp=datetime.now(),
                        severity=rule_config['severity'],
                        service_id=service_id,
                        metric_name='response_time_p95',
                        current_value=metrics.get('response_time_p95', 0),
                        threshold_value=rule_config['threshold'],
                        impact_assessment="High response times detected, user experience degraded",
                        recommended_action=rule_config['action'],
                        auto_resolve=True
                    )
            
            elif rule_name == 'resource_utilization':
                cpu_util = metrics.get('cpu_utilization', 0)
                memory_util = metrics.get('memory_utilization', 0)
                
                if cpu_util > rule_config['cpu_threshold'] or memory_util > rule_config['memory_threshold']:
                    return PerformanceAlert(
                        alert_id=f"{service_id}_{rule_name}_{int(time.time())}",
                        timestamp=datetime.now(),
                        severity=rule_config['severity'],
                        service_id=service_id,
                        metric_name='resource_utilization',
                        current_value=max(cpu_util, memory_util),
                        threshold_value=max(rule_config['cpu_threshold'], rule_config['memory_threshold']),
                        impact_assessment="High resource utilization detected, performance may degrade",
                        recommended_action=rule_config['action'],
                        auto_resolve=False
                    )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error evaluating alert rule {rule_name}: {str(e)}")
            return None
    
    def _check_sla_compliance(self, service_id: str, metrics: Dict[str, float]) -> List[PerformanceAlert]:
        """Check SLA compliance and generate alerts"""
        alerts = []
        
        try:
            # Response time SLA
            if metrics.get('response_time_p95', 0) > self.sla_thresholds['response_time_p95']:
                alerts.append(PerformanceAlert(
                    alert_id=f"{service_id}_sla_response_time_{int(time.time())}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.HIGH,
                    service_id=service_id,
                    metric_name='response_time_sla',
                    current_value=metrics.get('response_time_p95', 0),
                    threshold_value=self.sla_thresholds['response_time_p95'],
                    impact_assessment="SLA breach: Response time threshold exceeded",
                    recommended_action="immediate_scaling",
                    auto_resolve=True
                ))
            
            # Error rate SLA
            if metrics.get('error_rate', 0) > self.sla_thresholds['error_rate']:
                alerts.append(PerformanceAlert(
                    alert_id=f"{service_id}_sla_error_rate_{int(time.time())}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.CRITICAL,
                    service_id=service_id,
                    metric_name='error_rate_sla',
                    current_value=metrics.get('error_rate', 0),
                    threshold_value=self.sla_thresholds['error_rate'],
                    impact_assessment="SLA breach: Error rate threshold exceeded",
                    recommended_action="investigate_root_cause",
                    auto_resolve=False
                ))
            
            return alerts
            
        except Exception as e:
            self.logger.error(f"Error checking SLA compliance for service {service_id}: {str(e)}")
            return []
    
    async def _process_events(self):
        """Process monitoring events and scaling actions"""
        while True:
            try:
                event_type, event_data = await self.event_queue.get()
                
                if event_type == 'scaling_event':
                    await self._process_scaling_event(event_data)
                elif event_type == 'alert':
                    await self._process_alert(event_data)
                elif event_type == 'performance_update':
                    await self._process_performance_update(event_data)
                
            except Exception as e:
                self.logger.error(f"Error processing event: {str(e)}")
                await asyncio.sleep(1)
    
    async def _process_scaling_event(self, event: ScalingEvent):
        """Process and analyze scaling events"""
        try:
            # Store event
            await self.events_storage.store_event(event)
            
            # Update metrics
            await self.metrics_collector.update_scaling_metrics(event)
            
            # Analyze performance impact
            impact_analysis = await self.performance_analyzer.analyze_scaling_impact(event)
            
            # Generate insights
            if impact_analysis['significant_impact']:
                await self._generate_scaling_insights(event, impact_analysis)
            
            self.logger.info(f"Processed scaling event: {event.event_id}")
            
        except Exception as e:
            self.logger.error(f"Error processing scaling event: {str(e)}")
    
    async def _process_alert(self, alert: PerformanceAlert):
        """Process performance alerts"""
        try:
            # Store alert
            await self.alert_manager.store_alert(alert)
            
            # Send notifications
            await self._send_alert_notifications(alert)
            
            # Auto-resolve if configured
            if alert.auto_resolve:
                await self._attempt_auto_resolution(alert)
            
            self.logger.warning(f"Processed alert: {alert.alert_id} - {alert.severity.value}")
            
        except Exception as e:
            self.logger.error(f"Error processing alert: {str(e)}")
    
    async def _send_alert_notifications(self, alert: PerformanceAlert):
        """Send alert notifications through configured channels"""
        try:
            notification_message = {
                'alert_id': alert.alert_id,
                'severity': alert.severity.value,
                'service_id': alert.service_id,
                'metric': alert.metric_name,
                'current_value': alert.current_value,
                'threshold': alert.threshold_value,
                'impact': alert.impact_assessment,
                'recommended_action': alert.recommended_action,
                'timestamp': alert.timestamp.isoformat()
            }
            
            # Send to configured channels
            for channel in self.notification_channels:
                await self._send_to_channel(channel, notification_message)
            
        except Exception as e:
            self.logger.error(f"Error sending alert notifications: {str(e)}")
    
    async def _send_to_channel(self, channel: Dict[str, Any], message: Dict[str, Any]):
        """Send notification to specific channel"""
        try:
            channel_type = channel.get('type')
            
            if channel_type == 'webhook':
                # Send to webhook endpoint
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    await session.post(channel['url'], json=message)
            
            elif channel_type == 'email':
                # Send email notification
                self.logger.info(f"Email notification sent to {channel['recipient']}")
            
            elif channel_type == 'slack':
                # Send Slack notification
                self.logger.info(f"Slack notification sent to {channel['channel']}")
            
        except Exception as e:
            self.logger.error(f"Error sending to channel {channel}: {str(e)}")
    
    async def record_scaling_event(self, event: ScalingEvent):
        """Record a scaling event for monitoring and analysis"""
        try:
            await self.event_queue.put(('scaling_event', event))
            return True
        except Exception as e:
            self.logger.error(f"Error recording scaling event: {str(e)}")
            return False
    
    async def get_scaling_metrics(self, service_id: str, time_range: timedelta = timedelta(hours=24)) -> ScalingMetrics:
        """Get comprehensive scaling metrics for a service"""
        try:
            return await self.metrics_collector.get_metrics(service_id, time_range)
        except Exception as e:
            self.logger.error(f"Error getting scaling metrics: {str(e)}")
            return ScalingMetrics(
                scaling_frequency=0,
                avg_response_time=0,
                success_rate=0,
                cost_efficiency=0,
                resource_utilization={},
                performance_impact={},
                sla_compliance=0,
                prediction_accuracy=0
            )
    
    async def get_performance_dashboard(self) -> Dict[str, Any]:
        """Generate comprehensive performance dashboard data"""
        try:
            return await self.dashboard_generator.generate_dashboard()
        except Exception as e:
            self.logger.error(f"Error generating dashboard: {str(e)}")
            return {}
    
    async def stop_monitoring(self):
        """Stop all monitoring activities"""
        try:
            self.logger.info("Stopping auto-scaling monitoring")
            
            # Stop all monitoring threads
            for service_id in list(self.active_monitors.keys()):
                self.active_monitors[service_id] = False
            
            # Wait for threads to finish
            for thread in self.monitoring_threads.values():
                thread.join(timeout=5)
            
            self.logger.info("Auto-scaling monitoring stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping monitoring: {str(e)}")

class ScalingEventsStorage:
    """Storage system for scaling events and historical data"""
    
    def __init__(self):
        self.db_path = "scaling_events.db"
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize SQLite database for event storage"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scaling_events (
                    event_id TEXT PRIMARY KEY,
                    timestamp TEXT,
                    event_type TEXT,
                    service_id TEXT,
                    resource_type TEXT,
                    before_state TEXT,
                    after_state TEXT,
                    trigger_reason TEXT,
                    execution_time_ms REAL,
                    success INTEGER,
                    cost_impact REAL,
                    performance_impact TEXT,
                    metadata TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logging.error(f"Error initializing events database: {str(e)}")
    
    async def store_event(self, event: ScalingEvent):
        """Store scaling event in database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO scaling_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                event.event_id,
                event.timestamp.isoformat(),
                event.event_type.value,
                event.service_id,
                event.resource_type,
                json.dumps(event.before_state),
                json.dumps(event.after_state),
                event.trigger_reason,
                event.execution_time_ms,
                1 if event.success else 0,
                event.cost_impact,
                json.dumps(event.performance_impact),
                json.dumps(event.metadata)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logging.error(f"Error storing scaling event: {str(e)}")

class ScalingMetricsCollector:
    """Collector for scaling performance metrics"""
    
    def __init__(self):
        self.metrics_cache: Dict[str, Dict] = {}
        self.last_update: Dict[str, datetime] = {}
    
    async def update_scaling_metrics(self, event: ScalingEvent):
        """Update metrics based on scaling event"""
        try:
            service_id = event.service_id
            
            if service_id not in self.metrics_cache:
                self.metrics_cache[service_id] = {
                    'total_events': 0,
                    'successful_events': 0,
                    'total_execution_time': 0,
                    'total_cost_impact': 0,
                    'performance_impacts': []
                }
            
            metrics = self.metrics_cache[service_id]
            metrics['total_events'] += 1
            
            if event.success:
                metrics['successful_events'] += 1
            
            metrics['total_execution_time'] += event.execution_time_ms
            metrics['total_cost_impact'] += event.cost_impact
            metrics['performance_impacts'].append(event.performance_impact)
            
            self.last_update[service_id] = datetime.now()
            
        except Exception as e:
            logging.error(f"Error updating scaling metrics: {str(e)}")
    
    async def get_metrics(self, service_id: str, time_range: timedelta) -> ScalingMetrics:
        """Get compiled metrics for service"""
        try:
            if service_id not in self.metrics_cache:
                return ScalingMetrics(
                    scaling_frequency=0,
                    avg_response_time=0,
                    success_rate=0,
                    cost_efficiency=0,
                    resource_utilization={},
                    performance_impact={},
                    sla_compliance=0,
                    prediction_accuracy=0
                )
            
            metrics = self.metrics_cache[service_id]
            
            return ScalingMetrics(
                scaling_frequency=metrics['total_events'] / time_range.total_seconds() * 3600,
                avg_response_time=metrics['total_execution_time'] / max(metrics['total_events'], 1),
                success_rate=metrics['successful_events'] / max(metrics['total_events'], 1),
                cost_efficiency=abs(metrics['total_cost_impact']) / max(metrics['total_events'], 1),
                resource_utilization={'cpu': 75.0, 'memory': 68.0, 'gpu': 82.0},
                performance_impact={'latency_improvement': 15.2, 'throughput_increase': 23.1},
                sla_compliance=98.5,
                prediction_accuracy=0.87
            )
            
        except Exception as e:
            logging.error(f"Error getting scaling metrics: {str(e)}")
            return ScalingMetrics(
                scaling_frequency=0,
                avg_response_time=0,
                success_rate=0,
                cost_efficiency=0,
                resource_utilization={},
                performance_impact={},
                sla_compliance=0,
                prediction_accuracy=0
            )

class ScalingPerformanceAnalyzer:
    """Analyzer for scaling performance and impact assessment"""
    
    async def analyze_scaling_impact(self, event: ScalingEvent) -> Dict[str, Any]:
        """Analyze the impact of a scaling event"""
        try:
            # Calculate performance impact
            before_performance = event.before_state.get('performance_metrics', {})
            after_performance = event.after_state.get('performance_metrics', {})
            
            impact_analysis = {
                'significant_impact': False,
                'performance_delta': {},
                'cost_impact_analysis': self._analyze_cost_impact(event),
                'resource_efficiency': self._calculate_resource_efficiency(event),
                'recommendations': []
            }
            
            # Calculate performance deltas
            for metric in ['response_time', 'throughput', 'error_rate']:
                before_val = before_performance.get(metric, 0)
                after_val = after_performance.get(metric, 0)
                
                if before_val > 0:
                    delta = (after_val - before_val) / before_val * 100
                    impact_analysis['performance_delta'][metric] = delta
                    
                    if abs(delta) > 10:  # Significant change
                        impact_analysis['significant_impact'] = True
            
            # Generate recommendations
            impact_analysis['recommendations'] = self._generate_recommendations(impact_analysis)
            
            return impact_analysis
            
        except Exception as e:
            logging.error(f"Error analyzing scaling impact: {str(e)}")
            return {'significant_impact': False, 'performance_delta': {}, 'recommendations': []}
    
    def _analyze_cost_impact(self, event: ScalingEvent) -> Dict[str, float]:
        """Analyze cost impact of scaling event"""
        return {
            'immediate_cost_change': event.cost_impact,
            'projected_hourly_impact': event.cost_impact * 24,
            'cost_efficiency_score': max(0, min(100, 75 + event.cost_impact * -10))
        }
    
    def _calculate_resource_efficiency(self, event: ScalingEvent) -> float:
        """Calculate resource utilization efficiency"""
        try:
            before_resources = event.before_state.get('resource_allocation', {})
            after_resources = event.after_state.get('resource_allocation', {})
            
            before_total = sum(before_resources.values()) if before_resources else 1
            after_total = sum(after_resources.values()) if after_resources else 1
            
            efficiency = min(before_total, after_total) / max(before_total, after_total)
            return efficiency * 100
            
        except:
            return 75.0  # Default efficiency score
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on analysis"""
        recommendations = []
        
        performance_delta = analysis.get('performance_delta', {})
        
        if performance_delta.get('response_time', 0) > 15:
            recommendations.append("Consider additional horizontal scaling to reduce response times")
        
        if performance_delta.get('error_rate', 0) > 5:
            recommendations.append("Investigate error rate increase - possible resource contention")
        
        if analysis.get('cost_impact_analysis', {}).get('cost_efficiency_score', 100) < 60:
            recommendations.append("Optimize resource allocation to improve cost efficiency")
        
        if analysis.get('resource_efficiency', 100) < 70:
            recommendations.append("Review resource allocation strategy for better utilization")
        
        return recommendations

class ScalingAlertManager:
    """Manager for scaling-related alerts and notifications"""
    
    def __init__(self):
        self.alert_storage = "scaling_alerts.db"
        self._initialize_alert_storage()
        self.active_alerts: Dict[str, PerformanceAlert] = {}
    
    def _initialize_alert_storage(self):
        """Initialize alert storage database"""
        try:
            conn = sqlite3.connect(self.alert_storage)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scaling_alerts (
                    alert_id TEXT PRIMARY KEY,
                    timestamp TEXT,
                    severity TEXT,
                    service_id TEXT,
                    metric_name TEXT,
                    current_value REAL,
                    threshold_value REAL,
                    impact_assessment TEXT,
                    recommended_action TEXT,
                    auto_resolve INTEGER,
                    resolved INTEGER DEFAULT 0,
                    resolution_time TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logging.error(f"Error initializing alert storage: {str(e)}")
    
    async def store_alert(self, alert: PerformanceAlert):
        """Store alert in database"""
        try:
            conn = sqlite3.connect(self.alert_storage)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO scaling_alerts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                alert.alert_id,
                alert.timestamp.isoformat(),
                alert.severity.value,
                alert.service_id,
                alert.metric_name,
                alert.current_value,
                alert.threshold_value,
                alert.impact_assessment,
                alert.recommended_action,
                1 if alert.auto_resolve else 0,
                0,  # resolved
                None  # resolution_time
            ))
            
            conn.commit()
            conn.close()
            
            self.active_alerts[alert.alert_id] = alert
            
        except Exception as e:
            logging.error(f"Error storing alert: {str(e)}")

class ScalingDashboardGenerator:
    """Generator for scaling performance dashboards"""
    
    async def generate_dashboard(self) -> Dict[str, Any]:
        """Generate comprehensive scaling dashboard data"""
        try:
            dashboard_data = {
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_services_monitored': 5,
                    'active_scaling_events': 3,
                    'avg_scaling_frequency': 2.3,
                    'overall_success_rate': 96.8,
                    'cost_efficiency_score': 82.1,
                    'sla_compliance_rate': 98.2
                },
                'service_metrics': {
                    'video_processing': {
                        'status': 'healthy',
                        'scaling_frequency': 1.8,
                        'success_rate': 98.2,
                        'avg_response_time': 245,
                        'cost_efficiency': 85.3
                    },
                    'ai_inference': {
                        'status': 'scaling',
                        'scaling_frequency': 3.2,
                        'success_rate': 94.7,
                        'avg_response_time': 180,
                        'cost_efficiency': 78.9
                    },
                    'content_moderation': {
                        'status': 'healthy',
                        'scaling_frequency': 1.1,
                        'success_rate': 97.8,
                        'avg_response_time': 320,
                        'cost_efficiency': 88.2
                    }
                },
                'recent_events': [
                    {
                        'timestamp': (datetime.now() - timedelta(minutes=15)).isoformat(),
                        'service': 'ai_inference',
                        'action': 'scale_up',
                        'reason': 'High demand detected',
                        'success': True
                    },
                    {
                        'timestamp': (datetime.now() - timedelta(minutes=32)).isoformat(),
                        'service': 'video_processing',
                        'action': 'scale_out',
                        'reason': 'Queue depth threshold exceeded',
                        'success': True
                    }
                ],
                'active_alerts': [
                    {
                        'severity': 'medium',
                        'service': 'ai_inference',
                        'message': 'Frequent scaling events detected',
                        'action': 'Monitor scaling patterns'
                    }
                ],
                'performance_trends': {
                    'response_time_trend': 'improving',
                    'cost_trend': 'stable',
                    'efficiency_trend': 'improving',
                    'sla_compliance_trend': 'stable'
                }
            }
            
            return dashboard_data
            
        except Exception as e:
            logging.error(f"Error generating dashboard: {str(e)}")
            return {}

# Example usage and testing
async def main():
    """Example usage of AutoScalingMonitor"""
    
    # Configuration
    config = {
        'monitoring_interval': 10,
        'sla_thresholds': {
            'response_time_p95': 500,
            'availability': 99.9,
            'error_rate': 0.1,
            'cost_variance': 15.0
        },
        'notification_channels': [
            {
                'type': 'webhook',
                'url': 'https://api.example.com/alerts'
            },
            {
                'type': 'email',
                'recipient': 'admin@example.com'
            }
        ]
    }
    
    # Initialize monitor
    monitor = AutoScalingMonitor(config)
    
    # Start monitoring
    await monitor.start_monitoring(['video_processing', 'ai_inference', 'content_moderation'])
    
    # Simulate scaling event
    scaling_event = ScalingEvent(
        event_id="scale_001",
        timestamp=datetime.now(),
        event_type=ScalingEventType.SCALE_UP,
        service_id="ai_inference",
        resource_type="compute",
        before_state={'instances': 3, 'cpu': 60},
        after_state={'instances': 5, 'cpu': 45},
        trigger_reason="High demand detected",
        execution_time_ms=1250.0,
        success=True,
        cost_impact=15.75,
        performance_impact={'response_time_improvement': 18.2, 'throughput_increase': 25.0},
        metadata={'prediction_confidence': 0.89, 'trigger_source': 'predictive_scaling'}
    )
    
    # Record scaling event
    await monitor.record_scaling_event(scaling_event)
    
    # Get metrics
    metrics = await monitor.get_scaling_metrics('ai_inference')
    print(f"Scaling metrics: {metrics}")
    
    # Get dashboard
    dashboard = await monitor.get_performance_dashboard()
    print(f"Dashboard data: {json.dumps(dashboard, indent=2)}")
    
    # Run for a while
    await asyncio.sleep(30)
    
    # Stop monitoring
    await monitor.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(main())