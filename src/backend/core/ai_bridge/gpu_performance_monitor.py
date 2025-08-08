"""
GPU Performance Monitoring System for Auriel AI
Comprehensive GPU performance tracking, analytics, and optimization recommendations

Phase 15.4.4: GPU Performance Monitoring and Optimization
- Build GPU performance monitoring and optimization
- Create real-time GPU metrics collection and analysis
- Implement performance trend analysis and alerting
- Generate performance optimization recommendations
"""

import asyncio
import json
import logging
import sqlite3
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Callable
import statistics
import math

# GPU monitoring imports (with fallbacks)
try:
    import pynvml
    NVML_AVAILABLE = True
    try:
        pynvml.nvmlInit()
    except:
        NVML_AVAILABLE = False
except ImportError:
    NVML_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


class PerformanceMetricType(Enum):
    """Types of performance metrics"""
    UTILIZATION = "utilization"
    MEMORY_USAGE = "memory_usage"
    TEMPERATURE = "temperature"
    POWER_CONSUMPTION = "power_consumption"
    THROUGHPUT = "throughput"
    LATENCY = "latency"
    ERROR_RATE = "error_rate"
    EFFICIENCY = "efficiency"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PerformanceTrend(Enum):
    """Performance trend directions"""
    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"
    VOLATILE = "volatile"
    UNKNOWN = "unknown"


@dataclass
class PerformanceMetric:
    """Performance metric data point"""
    metric_id: str
    device_id: str
    metric_type: PerformanceMetricType
    value: float
    unit: str
    timestamp: datetime
    context: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['metric_type'] = self.metric_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PerformanceMetric':
        """Create from dictionary"""
        data['metric_type'] = PerformanceMetricType(data['metric_type'])
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


@dataclass
class PerformanceAlert:
    """Performance alert"""
    alert_id: str
    device_id: str
    metric_type: PerformanceMetricType
    severity: AlertSeverity
    title: str
    description: str
    threshold_value: float
    current_value: float
    triggered_at: datetime
    resolved_at: Optional[datetime]
    auto_resolved: bool
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['metric_type'] = self.metric_type.value
        data['severity'] = self.severity.value
        data['triggered_at'] = self.triggered_at.isoformat()
        data['resolved_at'] = self.resolved_at.isoformat() if self.resolved_at else None
        return data


@dataclass
class PerformanceReport:
    """Performance analysis report"""
    report_id: str
    device_id: str
    period_start: datetime
    period_end: datetime
    metrics_summary: Dict[str, Any]
    trends: Dict[str, PerformanceTrend]
    alerts_count: Dict[str, int]
    performance_score: float
    recommendations: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['period_start'] = self.period_start.isoformat()
        data['period_end'] = self.period_end.isoformat()
        data['trends'] = {k: v.value for k, v in self.trends.items()}
        return data


class GPUPerformanceMonitor:
    """GPU Performance Monitoring System"""
    
    def __init__(self, db_path: str = "gpu_performance_monitor.db"):
        self.db_path = db_path
        self.devices: Dict[str, Dict[str, Any]] = {}
        self.metrics_buffer: deque = deque(maxlen=10000)
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_callbacks: List[Callable] = []
        self.monitoring_active = False
        self.lock = threading.RLock()
        
        # Configuration
        self.config = {
            'monitoring_interval': 10,  # seconds
            'metrics_retention_days': 30,
            'alert_thresholds': {
                PerformanceMetricType.UTILIZATION: {
                    'low_warning': 95.0,
                    'high_warning': 98.0,
                    'critical': 99.0
                },
                PerformanceMetricType.TEMPERATURE: {
                    'low_warning': 75.0,
                    'high_warning': 80.0,
                    'critical': 85.0
                },
                PerformanceMetricType.MEMORY_USAGE: {
                    'low_warning': 85.0,
                    'high_warning': 90.0,
                    'critical': 95.0
                },
                PerformanceMetricType.POWER_CONSUMPTION: {
                    'low_warning': 90.0,  # % of power limit
                    'high_warning': 95.0,
                    'critical': 98.0
                },
                PerformanceMetricType.ERROR_RATE: {
                    'low_warning': 1.0,  # errors per minute
                    'high_warning': 5.0,
                    'critical': 10.0
                }
            },
            'trend_analysis_window': 3600,  # seconds (1 hour)
            'performance_baseline_days': 7,
            'auto_alert_resolution': True,
            'alert_cooldown_minutes': 15
        }
        
        self._init_database()
        self._discover_devices()
        self._start_monitoring()
        
        self.logger = logging.getLogger(__name__)
    
    def _init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS gpu_devices (
                    device_id TEXT PRIMARY KEY,
                    device_info TEXT NOT NULL,
                    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    metric_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    context TEXT,
                    FOREIGN KEY (device_id) REFERENCES gpu_devices (device_id)
                );
                
                CREATE TABLE IF NOT EXISTS performance_alerts (
                    alert_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    alert_data TEXT NOT NULL,
                    triggered_at TIMESTAMP NOT NULL,
                    resolved_at TIMESTAMP,
                    FOREIGN KEY (device_id) REFERENCES gpu_devices (device_id)
                );
                
                CREATE TABLE IF NOT EXISTS performance_reports (
                    report_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    report_data TEXT NOT NULL,
                    period_start TIMESTAMP NOT NULL,
                    period_end TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (device_id) REFERENCES gpu_devices (device_id)
                );
                
                CREATE TABLE IF NOT EXISTS performance_baselines (
                    baseline_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    baseline_value REAL NOT NULL,
                    confidence_interval REAL NOT NULL,
                    calculated_at TIMESTAMP NOT NULL,
                    sample_size INTEGER NOT NULL,
                    FOREIGN KEY (device_id) REFERENCES gpu_devices (device_id)
                );
                
                CREATE INDEX IF NOT EXISTS idx_metrics_device_time ON performance_metrics(device_id, timestamp);
                CREATE INDEX IF NOT EXISTS idx_metrics_type_time ON performance_metrics(metric_type, timestamp);
                CREATE INDEX IF NOT EXISTS idx_alerts_device_time ON performance_alerts(device_id, triggered_at);
                CREATE INDEX IF NOT EXISTS idx_reports_device_period ON performance_reports(device_id, period_start, period_end);
                CREATE INDEX IF NOT EXISTS idx_baselines_device_type ON performance_baselines(device_id, metric_type);
            """)
    
    def _discover_devices(self):
        """Discover GPU devices"""
        discovered_devices = {}
        
        # NVIDIA GPUs
        if NVML_AVAILABLE:
            try:
                device_count = pynvml.nvmlDeviceGetCount()
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
                    memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    
                    # Get additional device info
                    try:
                        power_limit = pynvml.nvmlDeviceGetPowerManagementLimitConstraints(handle)[1] // 1000
                    except:
                        power_limit = 300
                    
                    try:
                        max_clock_graphics = pynvml.nvmlDeviceGetMaxClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS)
                    except:
                        max_clock_graphics = 0
                    
                    try:
                        max_clock_memory = pynvml.nvmlDeviceGetMaxClockInfo(handle, pynvml.NVML_CLOCK_MEM)
                    except:
                        max_clock_memory = 0
                    
                    device_info = {
                        'device_id': f"nvidia-{i}",
                        'name': name,
                        'type': 'nvidia',
                        'memory_total': memory_info.total,
                        'power_limit': power_limit,
                        'max_clock_graphics': max_clock_graphics,
                        'max_clock_memory': max_clock_memory,
                        'nvml_handle': handle
                    }
                    
                    discovered_devices[f"nvidia-{i}"] = device_info
                    
            except Exception as e:
                self.logger.warning(f"NVML device discovery failed: {e}")
        
        # Fallback virtual device for testing
        if not discovered_devices:
            discovered_devices["virtual-0"] = {
                'device_id': 'virtual-0',
                'name': 'Virtual GPU',
                'type': 'virtual',
                'memory_total': 4 * 1024 * 1024 * 1024,  # 4GB
                'power_limit': 100,
                'max_clock_graphics': 1500,
                'max_clock_memory': 6000
            }
        
        # Store discovered devices
        self.devices = discovered_devices
        
        with sqlite3.connect(self.db_path) as conn:
            for device_id, device_info in discovered_devices.items():
                # Remove non-serializable items
                serializable_info = {k: v for k, v in device_info.items() if k != 'nvml_handle'}
                
                conn.execute("""
                    INSERT OR REPLACE INTO gpu_devices (device_id, device_info, last_seen)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                """, (device_id, json.dumps(serializable_info)))
        
        self.logger.info(f"Discovered {len(discovered_devices)} GPU devices for monitoring")
    
    def _start_monitoring(self):
        """Start background monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            threading.Thread(target=self._monitoring_loop, daemon=True).start()
            threading.Thread(target=self._analysis_loop, daemon=True).start()
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                self._collect_performance_metrics()
                self._check_alert_conditions()
                time.sleep(self.config['monitoring_interval'])
            except Exception as e:
                self.logger.error(f"Performance monitoring error: {e}")
                time.sleep(60)
    
    def _analysis_loop(self):
        """Background analysis loop"""
        while self.monitoring_active:
            try:
                self._analyze_performance_trends()
                self._update_performance_baselines()
                self._cleanup_old_data()
                time.sleep(300)  # Run every 5 minutes
            except Exception as e:
                self.logger.error(f"Performance analysis error: {e}")
                time.sleep(300)
    
    def _collect_performance_metrics(self):
        """Collect performance metrics from all devices"""
        current_time = datetime.now()
        
        for device_id, device_info in self.devices.items():
            try:
                metrics = self._collect_device_metrics(device_id, device_info)
                
                for metric in metrics:
                    # Store in buffer
                    self.metrics_buffer.append(metric)
                    
                    # Store in database
                    self._store_metric(metric)
                    
            except Exception as e:
                self.logger.error(f"Failed to collect metrics for {device_id}: {e}")
    
    def _collect_device_metrics(self, device_id: str, device_info: Dict[str, Any]) -> List[PerformanceMetric]:
        """Collect metrics for a specific device"""
        metrics = []
        current_time = datetime.now()
        
        if device_info['type'] == 'nvidia' and NVML_AVAILABLE:
            try:
                handle = device_info.get('nvml_handle')
                if not handle:
                    # Re-get handle if not cached
                    device_index = int(device_id.split('-')[1])
                    handle = pynvml.nvmlDeviceGetHandleByIndex(device_index)
                
                # GPU Utilization
                util_rates = pynvml.nvmlDeviceGetUtilizationRates(handle)
                metrics.append(PerformanceMetric(
                    metric_id=f"{device_id}_util_{int(current_time.timestamp())}",
                    device_id=device_id,
                    metric_type=PerformanceMetricType.UTILIZATION,
                    value=float(util_rates.gpu),
                    unit="percent",
                    timestamp=current_time,
                    context={'memory_util': util_rates.memory}
                ))
                
                # Memory Usage
                memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                memory_usage_percent = (memory_info.used / memory_info.total) * 100
                metrics.append(PerformanceMetric(
                    metric_id=f"{device_id}_mem_{int(current_time.timestamp())}",
                    device_id=device_id,
                    metric_type=PerformanceMetricType.MEMORY_USAGE,
                    value=memory_usage_percent,
                    unit="percent",
                    timestamp=current_time,
                    context={
                        'used_bytes': memory_info.used,
                        'total_bytes': memory_info.total,
                        'free_bytes': memory_info.free
                    }
                ))
                
                # Temperature
                try:
                    temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    metrics.append(PerformanceMetric(
                        metric_id=f"{device_id}_temp_{int(current_time.timestamp())}",
                        device_id=device_id,
                        metric_type=PerformanceMetricType.TEMPERATURE,
                        value=float(temperature),
                        unit="celsius",
                        timestamp=current_time,
                        context={}
                    ))
                except:
                    pass
                
                # Power Consumption
                try:
                    power_draw = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                    power_limit = device_info.get('power_limit', 300)
                    power_usage_percent = (power_draw / power_limit) * 100
                    
                    metrics.append(PerformanceMetric(
                        metric_id=f"{device_id}_power_{int(current_time.timestamp())}",
                        device_id=device_id,
                        metric_type=PerformanceMetricType.POWER_CONSUMPTION,
                        value=power_usage_percent,
                        unit="percent",
                        timestamp=current_time,
                        context={
                            'power_draw_watts': power_draw,
                            'power_limit_watts': power_limit
                        }
                    ))
                except:
                    pass
                
                # Clock Speeds and Efficiency
                try:
                    graphics_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS)
                    memory_clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_MEM)
                    
                    # Calculate efficiency (utilization per power consumption)
                    if power_draw > 0:
                        efficiency = util_rates.gpu / power_draw
                        metrics.append(PerformanceMetric(
                            metric_id=f"{device_id}_eff_{int(current_time.timestamp())}",
                            device_id=device_id,
                            metric_type=PerformanceMetricType.EFFICIENCY,
                            value=efficiency,
                            unit="util_per_watt",
                            timestamp=current_time,
                            context={
                                'graphics_clock': graphics_clock,
                                'memory_clock': memory_clock
                            }
                        ))
                except:
                    pass
                
            except Exception as e:
                self.logger.error(f"NVML metrics collection failed for {device_id}: {e}")
        
        elif device_info['type'] == 'virtual':
            # Simulate metrics for virtual device
            import random
            
            # Simulated utilization with some realistic patterns
            base_util = 30 + 40 * math.sin(time.time() / 300)  # 30-70% with 5min cycle
            utilization = max(0, min(100, base_util + random.gauss(0, 10)))
            
            metrics.append(PerformanceMetric(
                metric_id=f"{device_id}_util_{int(current_time.timestamp())}",
                device_id=device_id,
                metric_type=PerformanceMetricType.UTILIZATION,
                value=utilization,
                unit="percent",
                timestamp=current_time,
                context={'simulated': True}
            ))
            
            # Simulated memory usage
            memory_usage = max(10, min(95, 50 + utilization * 0.3 + random.gauss(0, 5)))
            metrics.append(PerformanceMetric(
                metric_id=f"{device_id}_mem_{int(current_time.timestamp())}",
                device_id=device_id,
                metric_type=PerformanceMetricType.MEMORY_USAGE,
                value=memory_usage,
                unit="percent",
                timestamp=current_time,
                context={'simulated': True}
            ))
            
            # Simulated temperature
            temperature = 35 + utilization * 0.3 + random.gauss(0, 2)
            metrics.append(PerformanceMetric(
                metric_id=f"{device_id}_temp_{int(current_time.timestamp())}",
                device_id=device_id,
                metric_type=PerformanceMetricType.TEMPERATURE,
                value=temperature,
                unit="celsius",
                timestamp=current_time,
                context={'simulated': True}
            ))
            
            # Simulated power consumption
            power_usage = 20 + utilization * 0.6 + random.gauss(0, 3)
            metrics.append(PerformanceMetric(
                metric_id=f"{device_id}_power_{int(current_time.timestamp())}",
                device_id=device_id,
                metric_type=PerformanceMetricType.POWER_CONSUMPTION,
                value=power_usage,
                unit="percent",
                timestamp=current_time,
                context={'simulated': True}
            ))
            
            # Simulated efficiency
            efficiency = utilization / max(1, power_usage)
            metrics.append(PerformanceMetric(
                metric_id=f"{device_id}_eff_{int(current_time.timestamp())}",
                device_id=device_id,
                metric_type=PerformanceMetricType.EFFICIENCY,
                value=efficiency,
                unit="util_per_watt",
                timestamp=current_time,
                context={'simulated': True}
            ))
        
        return metrics
    
    def _store_metric(self, metric: PerformanceMetric):
        """Store metric in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_metrics 
                (metric_id, device_id, metric_type, value, unit, timestamp, context)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.metric_id, metric.device_id, metric.metric_type.value,
                metric.value, metric.unit, metric.timestamp.isoformat(),
                json.dumps(metric.context)
            ))
    
    def _check_alert_conditions(self):
        """Check for alert conditions"""
        current_time = datetime.now()
        
        # Get recent metrics for each device
        for device_id in self.devices.keys():
            recent_metrics = self._get_recent_metrics(device_id, minutes=5)
            
            for metric_type, thresholds in self.config['alert_thresholds'].items():
                # Get recent values for this metric type
                values = [m.value for m in recent_metrics if m.metric_type == metric_type]
                
                if not values:
                    continue
                
                # Use average of recent values
                current_value = statistics.mean(values)
                
                # Check thresholds
                alert_severity = None
                threshold_value = None
                
                if current_value >= thresholds.get('critical', float('inf')):
                    alert_severity = AlertSeverity.CRITICAL
                    threshold_value = thresholds['critical']
                elif current_value >= thresholds.get('high_warning', float('inf')):
                    alert_severity = AlertSeverity.HIGH
                    threshold_value = thresholds['high_warning']
                elif current_value >= thresholds.get('low_warning', float('inf')):
                    alert_severity = AlertSeverity.MEDIUM
                    threshold_value = thresholds['low_warning']
                
                if alert_severity:
                    self._trigger_alert(device_id, metric_type, alert_severity, 
                                      threshold_value, current_value, current_time)
                else:
                    # Check if we should resolve existing alerts
                    self._check_alert_resolution(device_id, metric_type, current_value, current_time)
    
    def _trigger_alert(self, device_id: str, metric_type: PerformanceMetricType,
                      severity: AlertSeverity, threshold_value: float,
                      current_value: float, timestamp: datetime):
        """Trigger a performance alert"""
        alert_key = f"{device_id}_{metric_type.value}"
        
        # Check cooldown period
        if alert_key in self.active_alerts:
            last_alert = self.active_alerts[alert_key]
            if (timestamp - last_alert.triggered_at).total_seconds() < self.config['alert_cooldown_minutes'] * 60:
                return  # Still in cooldown
        
        # Create alert
        alert_id = f"alert_{device_id}_{metric_type.value}_{int(timestamp.timestamp())}"
        
        alert = PerformanceAlert(
            alert_id=alert_id,
            device_id=device_id,
            metric_type=metric_type,
            severity=severity,
            title=f"{metric_type.value.title()} Alert",
            description=f"{metric_type.value.title()} on {device_id} is {current_value:.1f} (threshold: {threshold_value})",
            threshold_value=threshold_value,
            current_value=current_value,
            triggered_at=timestamp,
            resolved_at=None,
            auto_resolved=False
        )
        
        self.active_alerts[alert_key] = alert
        
        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_alerts (alert_id, device_id, alert_data, triggered_at)
                VALUES (?, ?, ?, ?)
            """, (alert_id, device_id, json.dumps(alert.to_dict()), timestamp.isoformat()))
        
        # Notify callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
        
        self.logger.warning(f"Performance alert triggered: {alert.title} - {alert.description}")
    
    def _check_alert_resolution(self, device_id: str, metric_type: PerformanceMetricType,
                               current_value: float, timestamp: datetime):
        """Check if alerts should be resolved"""
        alert_key = f"{device_id}_{metric_type.value}"
        
        if alert_key not in self.active_alerts:
            return
        
        alert = self.active_alerts[alert_key]
        thresholds = self.config['alert_thresholds'].get(metric_type, {})
        
        # Check if value has improved enough to resolve alert
        resolution_threshold = alert.threshold_value * 0.9  # 10% below threshold
        
        if current_value < resolution_threshold:
            # Resolve alert
            alert.resolved_at = timestamp
            alert.auto_resolved = True
            
            # Update database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE performance_alerts 
                    SET alert_data = ?, resolved_at = ?
                    WHERE alert_id = ?
                """, (json.dumps(alert.to_dict()), timestamp.isoformat(), alert.alert_id))
            
            # Remove from active alerts
            del self.active_alerts[alert_key]
            
            self.logger.info(f"Performance alert resolved: {alert.title}")
    
    def _get_recent_metrics(self, device_id: str, minutes: int = 60) -> List[PerformanceMetric]:
        """Get recent metrics for a device"""
        since_time = datetime.now() - timedelta(minutes=minutes)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT metric_id, device_id, metric_type, value, unit, timestamp, context
                FROM performance_metrics
                WHERE device_id = ? AND timestamp > ?
                ORDER BY timestamp DESC
            """, (device_id, since_time.isoformat()))
            
            metrics = []
            for row in cursor.fetchall():
                metric = PerformanceMetric(
                    metric_id=row[0],
                    device_id=row[1],
                    metric_type=PerformanceMetricType(row[2]),
                    value=row[3],
                    unit=row[4],
                    timestamp=datetime.fromisoformat(row[5]),
                    context=json.loads(row[6]) if row[6] else {}
                )
                metrics.append(metric)
            
            return metrics
    
    def _analyze_performance_trends(self):
        """Analyze performance trends"""
        current_time = datetime.now()
        window_start = current_time - timedelta(seconds=self.config['trend_analysis_window'])
        
        for device_id in self.devices.keys():
            device_trends = {}
            
            for metric_type in PerformanceMetricType:
                trend = self._calculate_metric_trend(device_id, metric_type, window_start, current_time)
                device_trends[metric_type.value] = trend
                
            # Store trends (could be added to database if needed)
            self.logger.debug(f"Performance trends for {device_id}: {device_trends}")
    
    def _calculate_metric_trend(self, device_id: str, metric_type: PerformanceMetricType,
                               start_time: datetime, end_time: datetime) -> PerformanceTrend:
        """Calculate trend for a specific metric"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT value, timestamp FROM performance_metrics
                WHERE device_id = ? AND metric_type = ? 
                AND timestamp BETWEEN ? AND ?
                ORDER BY timestamp ASC
            """, (device_id, metric_type.value, start_time.isoformat(), end_time.isoformat()))
            
            data_points = cursor.fetchall()
            
        if len(data_points) < 3:
            return PerformanceTrend.UNKNOWN
        
        values = [point[0] for point in data_points]
        
        # Calculate trend using linear regression
        n = len(values)
        x = list(range(n))
        
        # Calculate slope
        sum_x = sum(x)
        sum_y = sum(values)
        sum_xy = sum(x[i] * values[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        
        # Calculate volatility
        mean_value = statistics.mean(values)
        volatility = statistics.stdev(values) / mean_value if mean_value != 0 else 0
        
        # Determine trend
        if volatility > 0.2:  # High volatility
            return PerformanceTrend.VOLATILE
        elif slope > 0.1:  # Positive trend
            return PerformanceTrend.IMPROVING if metric_type == PerformanceMetricType.EFFICIENCY else PerformanceTrend.DEGRADING
        elif slope < -0.1:  # Negative trend
            return PerformanceTrend.DEGRADING if metric_type == PerformanceMetricType.EFFICIENCY else PerformanceTrend.IMPROVING
        else:
            return PerformanceTrend.STABLE
    
    def _update_performance_baselines(self):
        """Update performance baselines"""
        baseline_window = datetime.now() - timedelta(days=self.config['performance_baseline_days'])
        
        for device_id in self.devices.keys():
            for metric_type in PerformanceMetricType:
                self._calculate_baseline(device_id, metric_type, baseline_window)
    
    def _calculate_baseline(self, device_id: str, metric_type: PerformanceMetricType, since_time: datetime):
        """Calculate baseline for a specific metric"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT value FROM performance_metrics
                WHERE device_id = ? AND metric_type = ? AND timestamp > ?
            """, (device_id, metric_type.value, since_time.isoformat()))
            
            values = [row[0] for row in cursor.fetchall()]
            
        if len(values) < 10:  # Need minimum samples
            return
        
        baseline_value = statistics.mean(values)
        confidence_interval = statistics.stdev(values) * 1.96 / math.sqrt(len(values))  # 95% CI
        
        baseline_id = f"{device_id}_{metric_type.value}_baseline"
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO performance_baselines
                (baseline_id, device_id, metric_type, baseline_value, confidence_interval, 
                 calculated_at, sample_size)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (baseline_id, device_id, metric_type.value, baseline_value,
                 confidence_interval, datetime.now().isoformat(), len(values)))
    
    def _cleanup_old_data(self):
        """Clean up old performance data"""
        cutoff_date = datetime.now() - timedelta(days=self.config['metrics_retention_days'])
        
        with sqlite3.connect(self.db_path) as conn:
            # Clean up old metrics
            conn.execute("""
                DELETE FROM performance_metrics WHERE timestamp < ?
            """, (cutoff_date.isoformat(),))
            
            # Clean up resolved alerts older than 7 days
            alert_cutoff = datetime.now() - timedelta(days=7)
            conn.execute("""
                DELETE FROM performance_alerts 
                WHERE resolved_at IS NOT NULL AND resolved_at < ?
            """, (alert_cutoff.isoformat(),))
    
    def add_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Add alert callback function"""
        self.alert_callbacks.append(callback)
    
    def get_performance_summary(self, device_id: Optional[str] = None, 
                               hours: int = 24) -> Dict[str, Any]:
        """Get performance summary"""
        since_time = datetime.now() - timedelta(hours=hours)
        devices_to_analyze = [device_id] if device_id else list(self.devices.keys())
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'period_hours': hours,
            'devices': {}
        }
        
        for dev_id in devices_to_analyze:
            device_summary = {
                'device_info': self.devices[dev_id],
                'metrics': {},
                'alerts': {
                    'active': 0,
                    'resolved': 0,
                    'by_severity': defaultdict(int)
                },
                'performance_score': 0.0
            }
            
            # Get metrics summary
            for metric_type in PerformanceMetricType:
                metrics = self._get_metric_statistics(dev_id, metric_type, since_time)
                if metrics:
                    device_summary['metrics'][metric_type.value] = metrics
            
            # Get alerts summary
            alerts_summary = self._get_alerts_summary(dev_id, since_time)
            device_summary['alerts'] = alerts_summary
            
            # Calculate performance score
            device_summary['performance_score'] = self._calculate_performance_score(dev_id, since_time)
            
            summary['devices'][dev_id] = device_summary
        
        return summary
    
    def _get_metric_statistics(self, device_id: str, metric_type: PerformanceMetricType,
                              since_time: datetime) -> Dict[str, Any]:
        """Get statistics for a specific metric"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT value FROM performance_metrics
                WHERE device_id = ? AND metric_type = ? AND timestamp > ?
                ORDER BY timestamp ASC
            """, (device_id, metric_type.value, since_time.isoformat()))
            
            values = [row[0] for row in cursor.fetchall()]
            
        if not values:
            return None
        
        return {
            'count': len(values),
            'mean': statistics.mean(values),
            'median': statistics.median(values),
            'min': min(values),
            'max': max(values),
            'std_dev': statistics.stdev(values) if len(values) > 1 else 0,
            'current': values[-1] if values else None,
            'trend': self._calculate_metric_trend(device_id, metric_type, since_time, datetime.now()).value
        }
    
    def _get_alerts_summary(self, device_id: str, since_time: datetime) -> Dict[str, Any]:
        """Get alerts summary for device"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT alert_data FROM performance_alerts
                WHERE device_id = ? AND triggered_at > ?
            """, (device_id, since_time.isoformat()))
            
            alerts_data = [json.loads(row[0]) for row in cursor.fetchall()]
        
        summary = {
            'total': len(alerts_data),
            'active': 0,
            'resolved': 0,
            'by_severity': defaultdict(int)
        }
        
        for alert_data in alerts_data:
            if alert_data.get('resolved_at'):
                summary['resolved'] += 1
            else:
                summary['active'] += 1
            
            severity = alert_data.get('severity', 'unknown')
            summary['by_severity'][severity] += 1
        
        return dict(summary)
    
    def _calculate_performance_score(self, device_id: str, since_time: datetime) -> float:
        """Calculate overall performance score (0-100)"""
        score = 100.0
        
        # Get recent metrics
        recent_metrics = self._get_recent_metrics(device_id, minutes=60)
        
        if not recent_metrics:
            return 50.0  # Default score if no data
        
        # Group metrics by type
        metrics_by_type = defaultdict(list)
        for metric in recent_metrics:
            metrics_by_type[metric.metric_type].append(metric.value)
        
        # Score based on different factors
        
        # Utilization efficiency (prefer 60-80% utilization)
        if PerformanceMetricType.UTILIZATION in metrics_by_type:
            avg_util = statistics.mean(metrics_by_type[PerformanceMetricType.UTILIZATION])
            if avg_util < 30:
                score -= (30 - avg_util) * 0.5  # Underutilization penalty
            elif avg_util > 90:
                score -= (avg_util - 90) * 1.0  # Overutilization penalty
        
        # Temperature penalty
        if PerformanceMetricType.TEMPERATURE in metrics_by_type:
            avg_temp = statistics.mean(metrics_by_type[PerformanceMetricType.TEMPERATURE])
            if avg_temp > 75:
                score -= (avg_temp - 75) * 2.0
        
        # Memory usage penalty
        if PerformanceMetricType.MEMORY_USAGE in metrics_by_type:
            avg_mem = statistics.mean(metrics_by_type[PerformanceMetricType.MEMORY_USAGE])
            if avg_mem > 85:
                score -= (avg_mem - 85) * 1.5
        
        # Power efficiency bonus
        if PerformanceMetricType.EFFICIENCY in metrics_by_type:
            avg_eff = statistics.mean(metrics_by_type[PerformanceMetricType.EFFICIENCY])
            score += min(10, avg_eff * 2)  # Bonus for high efficiency
        
        # Alert penalties
        active_alerts = len([a for a in self.active_alerts.values() if a.device_id == device_id])
        score -= active_alerts * 5  # 5 points per active alert
        
        return max(0.0, min(100.0, score))
    
    def generate_performance_report(self, device_id: str, hours: int = 24) -> PerformanceReport:
        """Generate detailed performance report"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # Get metrics summary
        metrics_summary = {}
        trends = {}
        
        for metric_type in PerformanceMetricType:
            stats = self._get_metric_statistics(device_id, metric_type, start_time)
            if stats:
                metrics_summary[metric_type.value] = stats
                trends[metric_type.value] = PerformanceTrend(stats['trend'])
        
        # Get alerts summary
        alerts_summary = self._get_alerts_summary(device_id, start_time)
        alerts_count = {
            'total': alerts_summary['total'],
            'active': alerts_summary['active'],
            'resolved': alerts_summary['resolved']
        }
        
        # Calculate performance score
        performance_score = self._calculate_performance_score(device_id, start_time)
        
        # Generate recommendations
        recommendations = self._generate_performance_recommendations(device_id, metrics_summary, alerts_summary)
        
        report = PerformanceReport(
            report_id=f"report_{device_id}_{int(end_time.timestamp())}",
            device_id=device_id,
            period_start=start_time,
            period_end=end_time,
            metrics_summary=metrics_summary,
            trends=trends,
            alerts_count=alerts_count,
            performance_score=performance_score,
            recommendations=recommendations
        )
        
        # Store report
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO performance_reports 
                (report_id, device_id, report_data, period_start, period_end)
                VALUES (?, ?, ?, ?, ?)
            """, (report.report_id, device_id, json.dumps(report.to_dict()),
                 start_time.isoformat(), end_time.isoformat()))
        
        return report
    
    def _generate_performance_recommendations(self, device_id: str, 
                                            metrics_summary: Dict[str, Any],
                                            alerts_summary: Dict[str, Any]) -> List[str]:
        """Generate performance recommendations"""
        recommendations = []
        
        # Utilization recommendations
        util_stats = metrics_summary.get('utilization')
        if util_stats:
            if util_stats['mean'] < 30:
                recommendations.append("GPU utilization is low - consider consolidating workloads or implementing auto-scaling")
            elif util_stats['mean'] > 85:
                recommendations.append("GPU utilization is high - consider load balancing or adding additional GPU resources")
        
        # Temperature recommendations
        temp_stats = metrics_summary.get('temperature')
        if temp_stats:
            if temp_stats['mean'] > 75:
                recommendations.append("GPU temperature is elevated - check cooling system and consider thermal throttling prevention")
        
        # Memory recommendations
        mem_stats = metrics_summary.get('memory_usage')
        if mem_stats:
            if mem_stats['mean'] > 85:
                recommendations.append("GPU memory usage is high - consider memory optimization or increasing available memory")
        
        # Power recommendations
        power_stats = metrics_summary.get('power_consumption')
        if power_stats:
            if power_stats['mean'] > 90:
                recommendations.append("Power consumption is near limit - consider power limit adjustment or workload optimization")
        
        # Alert-based recommendations
        if alerts_summary.get('active', 0) > 0:
            recommendations.append("Active performance alerts detected - review alert details and implement corrective actions")
        
        # Trend-based recommendations
        for metric_name, stats in metrics_summary.items():
            if stats.get('trend') == 'degrading':
                recommendations.append(f"{metric_name.title()} performance is degrading - investigate root cause and implement corrective measures")
        
        return recommendations
    
    def get_active_alerts(self, device_id: Optional[str] = None) -> List[PerformanceAlert]:
        """Get active alerts"""
        if device_id:
            return [alert for alert in self.active_alerts.values() if alert.device_id == device_id]
        else:
            return list(self.active_alerts.values())
    
    def shutdown(self):
        """Shutdown performance monitor"""
        self.monitoring_active = False
        self.logger.info("GPU Performance Monitor shutdown complete")


# Example usage and testing
if __name__ == "__main__":
    # Initialize performance monitor
    monitor = GPUPerformanceMonitor()
    
    # Add alert callback
    def alert_handler(alert: PerformanceAlert):
        print(f"ALERT: {alert.title} - {alert.description}")
    
    monitor.add_alert_callback(alert_handler)
    
    try:
        # Let it run for a bit to collect metrics
        time.sleep(30)
        
        # Get performance summary
        summary = monitor.get_performance_summary(hours=1)
        print(f"Performance summary: {json.dumps(summary, indent=2)}")
        
        # Generate report for first device
        if summary['devices']:
            device_id = next(iter(summary['devices']))
            report = monitor.generate_performance_report(device_id, hours=1)
            print(f"Performance report: {json.dumps(report.to_dict(), indent=2)}")
        
        # Check active alerts
        alerts = monitor.get_active_alerts()
        print(f"Active alerts: {len(alerts)}")
        
    finally:
        monitor.shutdown()