"""
Resource Monitoring and Automatic Scaling System
Comprehensive monitoring system for resource utilization with automatic scaling capabilities
"""

import asyncio
import logging
import time
import psutil
import GPUtil
import redis
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from collections import deque, defaultdict
import signal
import sys
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ResourceMetrics:
    """Resource utilization metrics"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    gpu_utilization: List[float]
    gpu_memory_usage: List[float]
    active_processes: int
    network_io: Dict[str, float]
    disk_io: Dict[str, float]
    load_average: List[float]
    temperature: Dict[str, float]

@dataclass
class SystemCapacity:
    """System capacity and thresholds"""
    max_cpu_percent: float = 85.0
    max_memory_percent: float = 80.0
    max_gpu_utilization: float = 90.0
    max_gpu_memory: float = 85.0
    max_disk_usage: float = 90.0
    warning_cpu_percent: float = 70.0
    warning_memory_percent: float = 65.0
    warning_gpu_utilization: float = 75.0
    critical_temperature: float = 80.0
    max_concurrent_batches: int = 5
    max_videos_per_batch: int = 10

@dataclass
class ScalingAction:
    """Scaling action definition"""
    action_type: str  # 'scale_up', 'scale_down', 'throttle', 'alert'
    resource_type: str  # 'cpu', 'memory', 'gpu', 'batch'
    severity: str  # 'low', 'medium', 'high', 'critical'
    recommendation: str
    auto_execute: bool = False
    timestamp: datetime = None

class ResourceMonitor:
    """Comprehensive resource monitoring system with automatic scaling"""
    
    def __init__(self, 
                 redis_config: Dict[str, Any] = None,
                 db_config: Dict[str, Any] = None,
                 monitoring_interval: int = 5,
                 history_size: int = 1000):
        """
        Initialize resource monitor
        
        Args:
            redis_config: Redis connection configuration
            db_config: Database connection configuration
            monitoring_interval: Monitoring interval in seconds
            history_size: Number of historical metrics to keep
        """
        self.monitoring_interval = monitoring_interval
        self.history_size = history_size
        self.is_monitoring = False
        self.monitor_thread = None
        
        # System capacity and thresholds
        self.capacity = SystemCapacity()
        
        # Metrics history
        self.metrics_history = deque(maxlen=history_size)
        self.scaling_history = deque(maxlen=100)
        
        # Performance tracking
        self.performance_metrics = {
            'batch_throughput': deque(maxlen=100),
            'average_processing_time': deque(maxlen=100),
            'error_rates': deque(maxlen=100),
            'resource_efficiency': deque(maxlen=100)
        }
        
        # Active resource tracking
        self.active_batches = {}
        self.resource_allocations = {}
        self.scaling_actions = []
        
        # Alerting system
        self.alert_thresholds = {
            'cpu_critical': 90.0,
            'memory_critical': 85.0,
            'gpu_critical': 95.0,
            'temperature_critical': 85.0,
            'disk_critical': 95.0
        }
        
        self.alert_cooldown = {}  # Prevent alert spam
        self.cooldown_duration = 300  # 5 minutes
        
        # Initialize connections
        self._init_redis_connection(redis_config)
        self._init_db_connection(db_config)
        
        # Thread pool for async operations
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Graceful shutdown handling
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("Resource Monitor initialized successfully")
    
    def _init_redis_connection(self, config: Dict[str, Any]):
        """Initialize Redis connection for caching and pub/sub"""
        try:
            redis_config = config or {
                'host': os.getenv('REDIS_HOST', 'localhost'),
                'port': int(os.getenv('REDIS_PORT', 6379)),
                'db': int(os.getenv('REDIS_DB', 0)),
                'decode_responses': True
            }
            
            self.redis_client = redis.Redis(**redis_config)
            self.redis_client.ping()
            logger.info("Redis connection established successfully")
            
        except Exception as e:
            logger.warning(f"Redis connection failed: {str(e)}")
            self.redis_client = None
    
    def _init_db_connection(self, config: Dict[str, Any]):
        """Initialize database connection for storing metrics"""
        try:
            db_config = config or {
                'host': os.getenv('DB_HOST', 'localhost'),
                'port': int(os.getenv('DB_PORT', 5432)),
                'database': os.getenv('DB_NAME', 'auriel_ai'),
                'user': os.getenv('DB_USER', 'postgres'),
                'password': os.getenv('DB_PASSWORD', 'password')
            }
            
            self.db_connection = psycopg2.connect(**db_config)
            self.db_connection.autocommit = True
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.warning(f"Database connection failed: {str(e)}")
            self.db_connection = None
    
    def _signal_handler(self, signum, frame):
        """Handle graceful shutdown"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop_monitoring()
        sys.exit(0)
    
    def collect_system_metrics(self) -> ResourceMetrics:
        """Collect comprehensive system resource metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else [0, 0, 0]
            
            # Memory metrics
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            disk_usage_percent = disk.percent
            
            # Network I/O
            network_io = psutil.net_io_counters()._asdict()
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()._asdict()
            
            # Process count
            active_processes = len(psutil.pids())
            
            # GPU metrics
            gpu_utilization = []
            gpu_memory_usage = []
            try:
                gpus = GPUtil.getGPUs()
                for gpu in gpus:
                    gpu_utilization.append(gpu.load * 100)
                    gpu_memory_usage.append(gpu.memoryUtil * 100)
            except Exception as e:
                logger.debug(f"GPU metrics collection failed: {str(e)}")
            
            # Temperature monitoring
            temperature = {}
            try:
                temps = psutil.sensors_temperatures()
                for name, entries in temps.items():
                    temperature[name] = [entry.current for entry in entries]
            except Exception as e:
                logger.debug(f"Temperature monitoring failed: {str(e)}")
            
            return ResourceMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory_percent,
                disk_usage_percent=disk_usage_percent,
                gpu_utilization=gpu_utilization,
                gpu_memory_usage=gpu_memory_usage,
                active_processes=active_processes,
                network_io=network_io,
                disk_io=disk_io,
                load_average=list(load_avg),
                temperature=temperature
            )
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {str(e)}")
            return None
    
    def analyze_resource_utilization(self, metrics: ResourceMetrics) -> List[ScalingAction]:
        """Analyze resource utilization and recommend scaling actions"""
        actions = []
        
        try:
            # CPU analysis
            if metrics.cpu_percent > self.capacity.max_cpu_percent:
                actions.append(ScalingAction(
                    action_type='throttle',
                    resource_type='cpu',
                    severity='high',
                    recommendation=f'CPU utilization at {metrics.cpu_percent:.1f}% - throttle batch processing',
                    auto_execute=True,
                    timestamp=datetime.now()
                ))
            elif metrics.cpu_percent > self.capacity.warning_cpu_percent:
                actions.append(ScalingAction(
                    action_type='alert',
                    resource_type='cpu',
                    severity='medium',
                    recommendation=f'CPU utilization at {metrics.cpu_percent:.1f}% - monitor closely',
                    auto_execute=False,
                    timestamp=datetime.now()
                ))
            
            # Memory analysis
            if metrics.memory_percent > self.capacity.max_memory_percent:
                actions.append(ScalingAction(
                    action_type='scale_down',
                    resource_type='memory',
                    severity='high',
                    recommendation=f'Memory usage at {metrics.memory_percent:.1f}% - reduce concurrent processing',
                    auto_execute=True,
                    timestamp=datetime.now()
                ))
            elif metrics.memory_percent > self.capacity.warning_memory_percent:
                actions.append(ScalingAction(
                    action_type='alert',
                    resource_type='memory',
                    severity='medium',
                    recommendation=f'Memory usage at {metrics.memory_percent:.1f}% - consider optimization',
                    auto_execute=False,
                    timestamp=datetime.now()
                ))
            
            # GPU analysis
            if metrics.gpu_utilization:
                max_gpu_util = max(metrics.gpu_utilization)
                if max_gpu_util > self.capacity.max_gpu_utilization:
                    actions.append(ScalingAction(
                        action_type='throttle',
                        resource_type='gpu',
                        severity='high',
                        recommendation=f'GPU utilization at {max_gpu_util:.1f}% - throttle AI processing',
                        auto_execute=True,
                        timestamp=datetime.now()
                    ))
                elif max_gpu_util > self.capacity.warning_gpu_utilization:
                    actions.append(ScalingAction(
                        action_type='alert',
                        resource_type='gpu',
                        severity='medium',
                        recommendation=f'GPU utilization at {max_gpu_util:.1f}% - monitor performance',
                        auto_execute=False,
                        timestamp=datetime.now()
                    ))
            
            # Temperature analysis
            if metrics.temperature:
                for component, temps in metrics.temperature.items():
                    if isinstance(temps, list):
                        max_temp = max(temps) if temps else 0
                    else:
                        max_temp = temps
                    
                    if max_temp > self.capacity.critical_temperature:
                        actions.append(ScalingAction(
                            action_type='throttle',
                            resource_type='temperature',
                            severity='critical',
                            recommendation=f'{component} temperature at {max_temp:.1f}°C - immediate throttling required',
                            auto_execute=True,
                            timestamp=datetime.now()
                        ))
            
            # Disk space analysis
            if metrics.disk_usage_percent > self.capacity.max_disk_usage:
                actions.append(ScalingAction(
                    action_type='alert',
                    resource_type='disk',
                    severity='critical',
                    recommendation=f'Disk usage at {metrics.disk_usage_percent:.1f}% - cleanup required',
                    auto_execute=False,
                    timestamp=datetime.now()
                ))
            
            return actions
            
        except Exception as e:
            logger.error(f"Error analyzing resource utilization: {str(e)}")
            return []
    
    def execute_scaling_action(self, action: ScalingAction) -> bool:
        """Execute automatic scaling actions"""
        try:
            if not action.auto_execute:
                logger.info(f"Manual action required: {action.recommendation}")
                return False
            
            logger.info(f"Executing scaling action: {action.action_type} for {action.resource_type}")
            
            if action.action_type == 'throttle':
                return self._execute_throttling(action)
            elif action.action_type == 'scale_down':
                return self._execute_scale_down(action)
            elif action.action_type == 'scale_up':
                return self._execute_scale_up(action)
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing scaling action: {str(e)}")
            return False
    
    def _execute_throttling(self, action: ScalingAction) -> bool:
        """Execute throttling actions"""
        try:
            if self.redis_client:
                # Set throttling flags in Redis
                throttle_key = f"throttle:{action.resource_type}"
                throttle_data = {
                    'active': True,
                    'severity': action.severity,
                    'timestamp': action.timestamp.isoformat(),
                    'recommendation': action.recommendation
                }
                
                self.redis_client.setex(
                    throttle_key, 
                    300,  # 5 minutes
                    json.dumps(throttle_data)
                )
                
                # Publish throttling event
                self.redis_client.publish('resource_events', json.dumps({
                    'type': 'throttling',
                    'resource': action.resource_type,
                    'severity': action.severity,
                    'timestamp': action.timestamp.isoformat()
                }))
            
            logger.info(f"Throttling activated for {action.resource_type}")
            return True
            
        except Exception as e:
            logger.error(f"Error executing throttling: {str(e)}")
            return False
    
    def _execute_scale_down(self, action: ScalingAction) -> bool:
        """Execute scale-down actions"""
        try:
            if self.redis_client:
                # Reduce concurrent processing limits
                if action.resource_type == 'memory':
                    current_limit = int(self.redis_client.get('batch_concurrent_limit') or self.capacity.max_concurrent_batches)
                    new_limit = max(1, current_limit - 1)
                    self.redis_client.set('batch_concurrent_limit', new_limit)
                    
                    logger.info(f"Reduced concurrent batch limit from {current_limit} to {new_limit}")
                
                # Publish scaling event
                self.redis_client.publish('resource_events', json.dumps({
                    'type': 'scale_down',
                    'resource': action.resource_type,
                    'severity': action.severity,
                    'timestamp': action.timestamp.isoformat()
                }))
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing scale down: {str(e)}")
            return False
    
    def _execute_scale_up(self, action: ScalingAction) -> bool:
        """Execute scale-up actions"""
        try:
            if self.redis_client:
                # Increase concurrent processing limits if resources allow
                if action.resource_type in ['cpu', 'memory']:
                    current_limit = int(self.redis_client.get('batch_concurrent_limit') or 1)
                    new_limit = min(self.capacity.max_concurrent_batches, current_limit + 1)
                    
                    if new_limit > current_limit:
                        self.redis_client.set('batch_concurrent_limit', new_limit)
                        logger.info(f"Increased concurrent batch limit from {current_limit} to {new_limit}")
                
                # Publish scaling event
                self.redis_client.publish('resource_events', json.dumps({
                    'type': 'scale_up',
                    'resource': action.resource_type,
                    'severity': action.severity,
                    'timestamp': action.timestamp.isoformat()
                }))
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing scale up: {str(e)}")
            return False
    
    def store_metrics(self, metrics: ResourceMetrics):
        """Store metrics in database and cache"""
        try:
            # Store in database
            if self.db_connection:
                with self.db_connection.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        INSERT INTO system_metrics 
                        (timestamp, cpu_percent, memory_percent, disk_usage_percent, 
                         gpu_utilization, gpu_memory_usage, active_processes,
                         network_io, disk_io, load_average, temperature)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        metrics.timestamp,
                        metrics.cpu_percent,
                        metrics.memory_percent,
                        metrics.disk_usage_percent,
                        json.dumps(metrics.gpu_utilization),
                        json.dumps(metrics.gpu_memory_usage),
                        metrics.active_processes,
                        json.dumps(metrics.network_io),
                        json.dumps(metrics.disk_io),
                        json.dumps(metrics.load_average),
                        json.dumps(metrics.temperature)
                    ))
            
            # Store in Redis cache
            if self.redis_client:
                metrics_key = f"metrics:{int(metrics.timestamp.timestamp())}"
                self.redis_client.setex(
                    metrics_key,
                    3600,  # 1 hour
                    json.dumps(asdict(metrics), default=str)
                )
                
                # Update latest metrics
                self.redis_client.set('latest_metrics', json.dumps(asdict(metrics), default=str))
            
            # Add to history
            self.metrics_history.append(metrics)
            
        except Exception as e:
            logger.error(f"Error storing metrics: {str(e)}")
    
    def get_system_health_score(self) -> Dict[str, Any]:
        """Calculate overall system health score"""
        try:
            if not self.metrics_history:
                return {'score': 0, 'status': 'unknown', 'factors': {}}
            
            latest_metrics = self.metrics_history[-1]
            
            # Calculate individual component scores (0-100)
            cpu_score = max(0, 100 - latest_metrics.cpu_percent)
            memory_score = max(0, 100 - latest_metrics.memory_percent)
            disk_score = max(0, 100 - latest_metrics.disk_usage_percent)
            
            gpu_score = 100
            if latest_metrics.gpu_utilization:
                avg_gpu_util = np.mean(latest_metrics.gpu_utilization)
                gpu_score = max(0, 100 - avg_gpu_util)
            
            # Temperature score
            temp_score = 100
            if latest_metrics.temperature:
                all_temps = []
                for temps in latest_metrics.temperature.values():
                    if isinstance(temps, list):
                        all_temps.extend(temps)
                    else:
                        all_temps.append(temps)
                
                if all_temps:
                    max_temp = max(all_temps)
                    temp_score = max(0, 100 - (max_temp / self.capacity.critical_temperature) * 100)
            
            # Calculate weighted overall score
            weights = {
                'cpu': 0.25,
                'memory': 0.25,
                'gpu': 0.25,
                'disk': 0.15,
                'temperature': 0.10
            }
            
            overall_score = (
                cpu_score * weights['cpu'] +
                memory_score * weights['memory'] +
                gpu_score * weights['gpu'] +
                disk_score * weights['disk'] +
                temp_score * weights['temperature']
            )
            
            # Determine status
            if overall_score >= 80:
                status = 'excellent'
            elif overall_score >= 60:
                status = 'good'
            elif overall_score >= 40:
                status = 'warning'
            else:
                status = 'critical'
            
            return {
                'score': round(overall_score, 1),
                'status': status,
                'factors': {
                    'cpu': round(cpu_score, 1),
                    'memory': round(memory_score, 1),
                    'gpu': round(gpu_score, 1),
                    'disk': round(disk_score, 1),
                    'temperature': round(temp_score, 1)
                },
                'timestamp': latest_metrics.timestamp.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error calculating health score: {str(e)}")
            return {'score': 0, 'status': 'error', 'factors': {}}
    
    def predict_capacity_needs(self) -> Dict[str, Any]:
        """Predict future capacity needs based on trends"""
        try:
            if len(self.metrics_history) < 10:
                return {'prediction': 'insufficient_data', 'confidence': 0}
            
            # Get recent metrics (last 30 minutes)
            recent_metrics = list(self.metrics_history)[-min(30, len(self.metrics_history)):]
            
            # Calculate trends
            cpu_trend = np.polyfit(range(len(recent_metrics)), 
                                 [m.cpu_percent for m in recent_metrics], 1)[0]
            memory_trend = np.polyfit(range(len(recent_metrics)), 
                                    [m.memory_percent for m in recent_metrics], 1)[0]
            
            gpu_trend = 0
            if recent_metrics[0].gpu_utilization:
                gpu_values = [np.mean(m.gpu_utilization) if m.gpu_utilization else 0 
                            for m in recent_metrics]
                gpu_trend = np.polyfit(range(len(gpu_values)), gpu_values, 1)[0]
            
            # Predict future values (next 15 minutes)
            prediction_steps = 15  # 15 monitoring intervals
            
            future_cpu = recent_metrics[-1].cpu_percent + (cpu_trend * prediction_steps)
            future_memory = recent_metrics[-1].memory_percent + (memory_trend * prediction_steps)
            future_gpu = (np.mean(recent_metrics[-1].gpu_utilization) if recent_metrics[-1].gpu_utilization else 0) + (gpu_trend * prediction_steps)
            
            # Determine capacity recommendations
            recommendations = []
            
            if future_cpu > self.capacity.warning_cpu_percent:
                recommendations.append({
                    'resource': 'cpu',
                    'action': 'scale_up' if future_cpu > self.capacity.max_cpu_percent else 'monitor',
                    'predicted_value': round(future_cpu, 1),
                    'confidence': min(90, len(recent_metrics) * 3)
                })
            
            if future_memory > self.capacity.warning_memory_percent:
                recommendations.append({
                    'resource': 'memory',
                    'action': 'scale_up' if future_memory > self.capacity.max_memory_percent else 'monitor',
                    'predicted_value': round(future_memory, 1),
                    'confidence': min(90, len(recent_metrics) * 3)
                })
            
            if future_gpu > self.capacity.warning_gpu_utilization:
                recommendations.append({
                    'resource': 'gpu',
                    'action': 'scale_up' if future_gpu > self.capacity.max_gpu_utilization else 'monitor',
                    'predicted_value': round(future_gpu, 1),
                    'confidence': min(90, len(recent_metrics) * 3)
                })
            
            return {
                'prediction': 'stable' if not recommendations else 'scaling_needed',
                'recommendations': recommendations,
                'confidence': min(90, len(recent_metrics) * 3),
                'trends': {
                    'cpu': round(cpu_trend, 3),
                    'memory': round(memory_trend, 3),
                    'gpu': round(gpu_trend, 3)
                }
            }
            
        except Exception as e:
            logger.error(f"Error predicting capacity needs: {str(e)}")
            return {'prediction': 'error', 'confidence': 0}
    
    async def monitoring_loop(self):
        """Main monitoring loop"""
        logger.info(f"Starting resource monitoring loop (interval: {self.monitoring_interval}s)")
        
        while self.is_monitoring:
            try:
                # Collect metrics
                metrics = self.collect_system_metrics()
                if not metrics:
                    await asyncio.sleep(self.monitoring_interval)
                    continue
                
                # Store metrics
                self.store_metrics(metrics)
                
                # Analyze and take actions
                scaling_actions = self.analyze_resource_utilization(metrics)
                
                for action in scaling_actions:
                    # Check alert cooldown
                    cooldown_key = f"{action.resource_type}_{action.severity}"
                    last_alert = self.alert_cooldown.get(cooldown_key, 0)
                    
                    if time.time() - last_alert > self.cooldown_duration:
                        # Execute action
                        success = self.execute_scaling_action(action)
                        
                        if success:
                            self.scaling_history.append(action)
                            self.alert_cooldown[cooldown_key] = time.time()
                            
                            # Log scaling action
                            logger.info(f"Scaling action executed: {action.recommendation}")
                
                # Update system health
                health_score = self.get_system_health_score()
                if self.redis_client:
                    self.redis_client.set('system_health', json.dumps(health_score))
                
                # Predict capacity needs
                capacity_prediction = self.predict_capacity_needs()
                if self.redis_client:
                    self.redis_client.set('capacity_prediction', json.dumps(capacity_prediction))
                
                await asyncio.sleep(self.monitoring_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {str(e)}")
                await asyncio.sleep(self.monitoring_interval)
    
    def start_monitoring(self):
        """Start the resource monitoring system"""
        if self.is_monitoring:
            logger.warning("Monitoring is already running")
            return
        
        self.is_monitoring = True
        
        # Start monitoring in separate thread
        def run_monitoring():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.monitoring_loop())
        
        self.monitor_thread = threading.Thread(target=run_monitoring, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Resource monitoring started successfully")
    
    def stop_monitoring(self):
        """Stop the resource monitoring system"""
        self.is_monitoring = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=10)
        
        # Close connections
        if self.db_connection:
            self.db_connection.close()
        
        if self.redis_client:
            self.redis_client.close()
        
        self.executor.shutdown(wait=True)
        
        logger.info("Resource monitoring stopped successfully")
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current monitoring status and recent metrics"""
        try:
            latest_metrics = self.metrics_history[-1] if self.metrics_history else None
            health_score = self.get_system_health_score()
            capacity_prediction = self.predict_capacity_needs()
            
            return {
                'monitoring_active': self.is_monitoring,
                'latest_metrics': asdict(latest_metrics) if latest_metrics else None,
                'health_score': health_score,
                'capacity_prediction': capacity_prediction,
                'active_alerts': len([a for a in self.scaling_history if a.severity in ['high', 'critical']]),
                'recent_actions': [asdict(a) for a in list(self.scaling_history)[-5:]],
                'system_capacity': asdict(self.capacity)
            }
            
        except Exception as e:
            logger.error(f"Error getting current status: {str(e)}")
            return {'error': str(e)}

# Resource monitoring instance
resource_monitor = ResourceMonitor()

def main():
    """Main function for standalone execution"""
    try:
        # Start monitoring
        resource_monitor.start_monitoring()
        
        # Keep running
        while True:
            time.sleep(60)
            status = resource_monitor.get_current_status()
            logger.info(f"System Health: {status.get('health_score', {}).get('score', 'N/A')}")
            
    except KeyboardInterrupt:
        logger.info("Shutting down resource monitor...")
        resource_monitor.stop_monitoring()

if __name__ == "__main__":
    main()