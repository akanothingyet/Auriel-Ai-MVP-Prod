"""
AI Cost Tracking System for Auriel AI
Comprehensive cost tracking for all AI processing operations with optimization recommendations,
alerts, forecasting, budget management, and detailed reporting dashboards.
"""

import asyncio
import logging
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, NamedTuple
from dataclasses import dataclass, asdict
from pathlib import Path
import statistics
import math
from enum import Enum
import threading
import time

logger = logging.getLogger(__name__)

class CostCategory(Enum):
    """Cost categories for AI operations."""
    COMPUTE = "compute"
    STORAGE = "storage"
    NETWORK = "network"
    GPU = "gpu"
    EDGE_FUNCTIONS = "edge_functions"
    ML_INFERENCE = "ml_inference"
    TRAINING = "training"
    DATA_PROCESSING = "data_processing"

class AlertSeverity(Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TimeFrame(Enum):
    """Time frame options for cost analysis."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

@dataclass
class CostMetric:
    """Individual cost metric for AI operations."""
    timestamp: datetime
    category: CostCategory
    operation_type: str
    resource_usage: float
    unit_cost: float
    total_cost: float
    operation_id: Optional[str] = None
    edge_function: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class CostOptimizationRecommendation:
    """Cost optimization recommendation."""
    category: CostCategory
    title: str
    description: str
    potential_savings_percent: float
    potential_savings_amount: float
    implementation_effort: str  # LOW, MEDIUM, HIGH
    risk_level: str  # LOW, MEDIUM, HIGH
    implementation_steps: List[str]
    estimated_timeframe: str

@dataclass
class CostAlert:
    """Cost alert for budget overruns or anomalies."""
    id: str
    timestamp: datetime
    severity: AlertSeverity
    title: str
    description: str
    threshold_value: float
    actual_value: float
    category: CostCategory
    alert_type: str  # BUDGET_OVERRUN, ANOMALY, SPIKE, TREND
    resolved: bool = False
    resolution_notes: Optional[str] = None

@dataclass
class BudgetConfig:
    """Budget configuration for cost tracking."""
    category: CostCategory
    budget_amount: float
    time_frame: TimeFrame
    warning_threshold_percent: float = 80.0
    critical_threshold_percent: float = 95.0
    enabled: bool = True

@dataclass
class CostForecast:
    """Cost forecast prediction."""
    category: CostCategory
    time_frame: TimeFrame
    predicted_cost: float
    confidence_interval: Tuple[float, float]
    trend_direction: str  # INCREASING, DECREASING, STABLE
    forecast_accuracy: float
    factors: List[str]

class CostDatabase:
    """Database manager for cost tracking data."""
    
    def __init__(self, db_path: str = "cost_tracking.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize cost tracking database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cost_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    category TEXT,
                    operation_type TEXT,
                    resource_usage REAL,
                    unit_cost REAL,
                    total_cost REAL,
                    operation_id TEXT,
                    edge_function TEXT,
                    metadata TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cost_alerts (
                    id TEXT PRIMARY KEY,
                    timestamp DATETIME,
                    severity TEXT,
                    title TEXT,
                    description TEXT,
                    threshold_value REAL,
                    actual_value REAL,
                    category TEXT,
                    alert_type TEXT,
                    resolved BOOLEAN,
                    resolution_notes TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS budget_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT UNIQUE,
                    budget_amount REAL,
                    time_frame TEXT,
                    warning_threshold_percent REAL,
                    critical_threshold_percent REAL,
                    enabled BOOLEAN
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_cost_metrics_timestamp 
                ON cost_metrics(timestamp)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_cost_metrics_category 
                ON cost_metrics(category)
            """)
    
    def store_cost_metric(self, metric: CostMetric):
        """Store cost metric in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO cost_metrics 
                (timestamp, category, operation_type, resource_usage, unit_cost, 
                 total_cost, operation_id, edge_function, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.timestamp.isoformat(),
                metric.category.value,
                metric.operation_type,
                metric.resource_usage,
                metric.unit_cost,
                metric.total_cost,
                metric.operation_id,
                metric.edge_function,
                json.dumps(metric.metadata) if metric.metadata else None
            ))
    
    def store_cost_alert(self, alert: CostAlert):
        """Store cost alert in database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO cost_alerts 
                (id, timestamp, severity, title, description, threshold_value, 
                 actual_value, category, alert_type, resolved, resolution_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.id,
                alert.timestamp.isoformat(),
                alert.severity.value,
                alert.title,
                alert.description,
                alert.threshold_value,
                alert.actual_value,
                alert.category.value,
                alert.alert_type,
                alert.resolved,
                alert.resolution_notes
            ))
    
    def get_cost_metrics(self, 
                        start_time: datetime,
                        end_time: datetime,
                        category: Optional[CostCategory] = None) -> List[CostMetric]:
        """Retrieve cost metrics from database."""
        with sqlite3.connect(self.db_path) as conn:
            query = """
                SELECT timestamp, category, operation_type, resource_usage, 
                       unit_cost, total_cost, operation_id, edge_function, metadata
                FROM cost_metrics 
                WHERE timestamp BETWEEN ? AND ?
            """
            params = [start_time.isoformat(), end_time.isoformat()]
            
            if category:
                query += " AND category = ?"
                params.append(category.value)
            
            query += " ORDER BY timestamp"
            
            cursor = conn.execute(query, params)
            metrics = []
            
            for row in cursor.fetchall():
                metadata = json.loads(row[8]) if row[8] else None
                metrics.append(CostMetric(
                    timestamp=datetime.fromisoformat(row[0]),
                    category=CostCategory(row[1]),
                    operation_type=row[2],
                    resource_usage=row[3],
                    unit_cost=row[4],
                    total_cost=row[5],
                    operation_id=row[6],
                    edge_function=row[7],
                    metadata=metadata
                ))
            
            return metrics

class CostForecaster:
    """Advanced cost forecasting system."""
    
    def __init__(self, cost_db: CostDatabase):
        self.cost_db = cost_db
    
    def generate_forecast(self, 
                         category: CostCategory,
                         time_frame: TimeFrame,
                         forecast_periods: int = 30) -> CostForecast:
        """Generate cost forecast using historical data."""
        # Get historical data for analysis
        end_time = datetime.now()
        
        # Get different amounts of history based on forecast timeframe
        if time_frame == TimeFrame.HOURLY:
            start_time = end_time - timedelta(days=7)
        elif time_frame == TimeFrame.DAILY:
            start_time = end_time - timedelta(days=90)
        elif time_frame == TimeFrame.WEEKLY:
            start_time = end_time - timedelta(days=365)
        else:
            start_time = end_time - timedelta(days=730)
        
        metrics = self.cost_db.get_cost_metrics(start_time, end_time, category)
        
        if not metrics:
            return CostForecast(
                category=category,
                time_frame=time_frame,
                predicted_cost=0.0,
                confidence_interval=(0.0, 0.0),
                trend_direction="STABLE",
                forecast_accuracy=0.0,
                factors=["No historical data available"]
            )
        
        # Aggregate costs by time period
        costs_by_period = self._aggregate_costs_by_period(metrics, time_frame)
        
        if len(costs_by_period) < 3:
            # Not enough data for meaningful forecast
            avg_cost = sum(costs_by_period) / len(costs_by_period) if costs_by_period else 0.0
            return CostForecast(
                category=category,
                time_frame=time_frame,
                predicted_cost=avg_cost,
                confidence_interval=(avg_cost * 0.8, avg_cost * 1.2),
                trend_direction="STABLE",
                forecast_accuracy=0.5,
                factors=["Insufficient historical data for accurate forecasting"]
            )
        
        # Perform time series analysis
        forecast_result = self._perform_time_series_forecast(costs_by_period, forecast_periods)
        
        return forecast_result
    
    def _aggregate_costs_by_period(self, metrics: List[CostMetric], time_frame: TimeFrame) -> List[float]:
        """Aggregate costs by specified time period."""
        cost_dict = {}
        
        for metric in metrics:
            if time_frame == TimeFrame.HOURLY:
                period_key = metric.timestamp.strftime("%Y-%m-%d-%H")
            elif time_frame == TimeFrame.DAILY:
                period_key = metric.timestamp.strftime("%Y-%m-%d")
            elif time_frame == TimeFrame.WEEKLY:
                # Get week number
                year, week, _ = metric.timestamp.isocalendar()
                period_key = f"{year}-W{week:02d}"
            elif time_frame == TimeFrame.MONTHLY:
                period_key = metric.timestamp.strftime("%Y-%m")
            else:
                period_key = metric.timestamp.strftime("%Y")
            
            if period_key not in cost_dict:
                cost_dict[period_key] = 0.0
            cost_dict[period_key] += metric.total_cost
        
        # Return costs in chronological order
        return [cost_dict[key] for key in sorted(cost_dict.keys())]
    
    def _perform_time_series_forecast(self, historical_costs: List[float], forecast_periods: int) -> CostForecast:
        """Perform time series forecasting using simple linear regression and moving averages."""
        if len(historical_costs) < 3:
            avg_cost = sum(historical_costs) / len(historical_costs)
            return CostForecast(
                category=CostCategory.COMPUTE,
                time_frame=TimeFrame.DAILY,
                predicted_cost=avg_cost,
                confidence_interval=(avg_cost * 0.9, avg_cost * 1.1),
                trend_direction="STABLE",
                forecast_accuracy=0.6,
                factors=["Limited data for trend analysis"]
            )
        
        # Calculate moving averages
        ma_short = statistics.mean(historical_costs[-7:]) if len(historical_costs) >= 7 else statistics.mean(historical_costs)
        ma_long = statistics.mean(historical_costs[-30:]) if len(historical_costs) >= 30 else statistics.mean(historical_costs)
        
        # Linear trend analysis
        x_values = list(range(len(historical_costs)))
        y_values = historical_costs
        
        n = len(x_values)
        sum_x = sum(x_values)
        sum_y = sum(y_values)
        sum_xy = sum(x * y for x, y in zip(x_values, y_values))
        sum_x2 = sum(x * x for x in x_values)
        
        # Linear regression: y = mx + b
        if n * sum_x2 - sum_x * sum_x != 0:
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            intercept = (sum_y - slope * sum_x) / n
        else:
            slope = 0
            intercept = statistics.mean(y_values)
        
        # Predict future cost
        future_x = len(historical_costs) + forecast_periods // 2
        predicted_cost = slope * future_x + intercept
        
        # Determine trend direction
        if abs(slope) < 0.01:
            trend_direction = "STABLE"
        elif slope > 0:
            trend_direction = "INCREASING"
        else:
            trend_direction = "DECREASING"
        
        # Calculate confidence interval based on historical variance
        variance = statistics.variance(historical_costs) if len(historical_costs) > 1 else 0
        std_dev = math.sqrt(variance)
        confidence_interval = (
            max(0, predicted_cost - 1.96 * std_dev),
            predicted_cost + 1.96 * std_dev
        )
        
        # Calculate forecast accuracy based on recent trend consistency
        recent_trend_accuracy = self._calculate_trend_accuracy(historical_costs)
        
        # Identify key factors
        factors = self._identify_cost_factors(historical_costs, slope, ma_short, ma_long)
        
        return CostForecast(
            category=CostCategory.COMPUTE,
            time_frame=TimeFrame.DAILY,
            predicted_cost=max(0, predicted_cost),
            confidence_interval=confidence_interval,
            trend_direction=trend_direction,
            forecast_accuracy=recent_trend_accuracy,
            factors=factors
        )
    
    def _calculate_trend_accuracy(self, historical_costs: List[float]) -> float:
        """Calculate accuracy of trend prediction based on historical consistency."""
        if len(historical_costs) < 5:
            return 0.5
        
        # Calculate how consistent the trend has been
        recent_costs = historical_costs[-10:]
        differences = [recent_costs[i] - recent_costs[i-1] for i in range(1, len(recent_costs))]
        
        if not differences:
            return 0.5
        
        # Check consistency of direction
        positive_changes = sum(1 for d in differences if d > 0)
        negative_changes = sum(1 for d in differences if d < 0)
        stable_changes = sum(1 for d in differences if abs(d) < 0.01)
        
        total_changes = len(differences)
        
        # Higher consistency = higher accuracy
        max_consistency = max(positive_changes, negative_changes, stable_changes)
        consistency_ratio = max_consistency / total_changes
        
        # Scale to 0.4-0.9 range (realistic forecast accuracy)
        return 0.4 + (consistency_ratio * 0.5)
    
    def _identify_cost_factors(self, historical_costs: List[float], slope: float, ma_short: float, ma_long: float) -> List[str]:
        """Identify factors affecting cost trends."""
        factors = []
        
        if abs(slope) < 0.01:
            factors.append("Stable cost pattern with minimal variation")
        elif slope > 0.1:
            factors.append("Strong increasing cost trend detected")
        elif slope > 0:
            factors.append("Moderate increasing cost trend")
        elif slope < -0.1:
            factors.append("Strong decreasing cost trend detected")
        else:
            factors.append("Moderate decreasing cost trend")
        
        if ma_short > ma_long * 1.1:
            factors.append("Recent costs higher than long-term average")
        elif ma_short < ma_long * 0.9:
            factors.append("Recent costs lower than long-term average")
        
        # Analyze volatility
        if len(historical_costs) > 1:
            variance = statistics.variance(historical_costs)
            if variance > statistics.mean(historical_costs):
                factors.append("High cost volatility observed")
            elif variance < statistics.mean(historical_costs) * 0.1:
                factors.append("Low cost volatility - predictable pattern")
        
        return factors

class CostOptimizer:
    """AI cost optimization recommendation engine."""
    
    def __init__(self, cost_db: CostDatabase):
        self.cost_db = cost_db
    
    def generate_optimization_recommendations(self, 
                                           time_frame: TimeFrame = TimeFrame.MONTHLY) -> List[CostOptimizationRecommendation]:
        """Generate cost optimization recommendations based on usage patterns."""
        recommendations = []
        
        # Get recent cost data
        end_time = datetime.now()
        if time_frame == TimeFrame.MONTHLY:
            start_time = end_time - timedelta(days=30)
        elif time_frame == TimeFrame.WEEKLY:
            start_time = end_time - timedelta(days=7)
        else:
            start_time = end_time - timedelta(days=1)
        
        # Analyze by category
        for category in CostCategory:
            metrics = self.cost_db.get_cost_metrics(start_time, end_time, category)
            if metrics:
                category_recommendations = self._analyze_category_costs(category, metrics)
                recommendations.extend(category_recommendations)
        
        return sorted(recommendations, key=lambda x: x.potential_savings_amount, reverse=True)
    
    def _analyze_category_costs(self, category: CostCategory, metrics: List[CostMetric]) -> List[CostOptimizationRecommendation]:
        """Analyze costs for specific category and generate recommendations."""
        recommendations = []
        
        total_cost = sum(m.total_cost for m in metrics)
        
        if category == CostCategory.GPU:
            recommendations.extend(self._analyze_gpu_costs(metrics, total_cost))
        elif category == CostCategory.EDGE_FUNCTIONS:
            recommendations.extend(self._analyze_edge_function_costs(metrics, total_cost))
        elif category == CostCategory.STORAGE:
            recommendations.extend(self._analyze_storage_costs(metrics, total_cost))
        elif category == CostCategory.COMPUTE:
            recommendations.extend(self._analyze_compute_costs(metrics, total_cost))
        
        return recommendations
    
    def _analyze_gpu_costs(self, metrics: List[CostMetric], total_cost: float) -> List[CostOptimizationRecommendation]:
        """Analyze GPU costs and generate optimization recommendations."""
        recommendations = []
        
        # Check GPU utilization patterns
        low_utilization_count = sum(1 for m in metrics if m.resource_usage < 30.0)
        
        if low_utilization_count > len(metrics) * 0.3:  # More than 30% low utilization
            recommendations.append(CostOptimizationRecommendation(
                category=CostCategory.GPU,
                title="Optimize GPU Instance Sizing",
                description="Significant periods of low GPU utilization detected. Consider downsizing GPU instances or implementing auto-scaling.",
                potential_savings_percent=25.0,
                potential_savings_amount=total_cost * 0.25,
                implementation_effort="MEDIUM",
                risk_level="LOW",
                implementation_steps=[
                    "Analyze detailed GPU utilization patterns",
                    "Identify peak usage periods",
                    "Configure auto-scaling policies",
                    "Test with smaller GPU instances",
                    "Monitor performance impact"
                ],
                estimated_timeframe="2-3 weeks"
            ))
        
        # Check for batch processing opportunities
        operation_types = set(m.operation_type for m in metrics)
        if len(operation_types) > 5:  # Many different operation types
            recommendations.append(CostOptimizationRecommendation(
                category=CostCategory.GPU,
                title="Implement GPU Resource Pooling",
                description="Multiple operation types detected. Implementing GPU resource pooling could improve utilization and reduce costs.",
                potential_savings_percent=15.0,
                potential_savings_amount=total_cost * 0.15,
                implementation_effort="HIGH",
                risk_level="MEDIUM",
                implementation_steps=[
                    "Design GPU resource pool architecture",
                    "Implement job queuing system",
                    "Create resource allocation algorithms",
                    "Test with production workloads",
                    "Deploy gradually with monitoring"
                ],
                estimated_timeframe="4-6 weeks"
            ))
        
        return recommendations
    
    def _analyze_edge_function_costs(self, metrics: List[CostMetric], total_cost: float) -> List[CostOptimizationRecommendation]:
        """Analyze Edge Function costs and generate optimization recommendations."""
        recommendations = []
        
        # Analyze execution patterns
        edge_functions = {}
        for metric in metrics:
            ef = metric.edge_function or "unknown"
            if ef not in edge_functions:
                edge_functions[ef] = []
            edge_functions[ef].append(metric)
        
        # Check for frequently called functions
        for ef_name, ef_metrics in edge_functions.items():
            if len(ef_metrics) > 1000:  # High volume function
                avg_cost = statistics.mean(m.total_cost for m in ef_metrics)
                if avg_cost > 0.01:  # Relatively expensive per call
                    recommendations.append(CostOptimizationRecommendation(
                        category=CostCategory.EDGE_FUNCTIONS,
                        title=f"Optimize {ef_name} Edge Function",
                        description=f"High-volume, expensive Edge Function detected. Optimization could yield significant savings.",
                        potential_savings_percent=20.0,
                        potential_savings_amount=sum(m.total_cost for m in ef_metrics) * 0.20,
                        implementation_effort="MEDIUM",
                        risk_level="LOW",
                        implementation_steps=[
                            f"Profile {ef_name} function performance",
                            "Identify performance bottlenecks",
                            "Implement caching strategies",
                            "Optimize database queries",
                            "Test and deploy optimizations"
                        ],
                        estimated_timeframe="1-2 weeks"
                    ))
        
        return recommendations
    
    def _analyze_storage_costs(self, metrics: List[CostMetric], total_cost: float) -> List[CostOptimizationRecommendation]:
        """Analyze storage costs and generate optimization recommendations."""
        recommendations = []
        
        # Check for high storage usage
        if total_cost > 100:  # Significant storage costs
            recommendations.append(CostOptimizationRecommendation(
                category=CostCategory.STORAGE,
                title="Implement Storage Lifecycle Management",
                description="High storage costs detected. Implementing automated lifecycle policies could reduce costs.",
                potential_savings_percent=30.0,
                potential_savings_amount=total_cost * 0.30,
                implementation_effort="LOW",
                risk_level="LOW",
                implementation_steps=[
                    "Audit current storage usage",
                    "Define data retention policies",
                    "Implement automated archiving",
                    "Set up storage class transitions",
                    "Monitor cost impact"
                ],
                estimated_timeframe="1 week"
            ))
        
        return recommendations
    
    def _analyze_compute_costs(self, metrics: List[CostMetric], total_cost: float) -> List[CostOptimizationRecommendation]:
        """Analyze compute costs and generate optimization recommendations."""
        recommendations = []
        
        # Check utilization patterns
        avg_utilization = statistics.mean(m.resource_usage for m in metrics)
        
        if avg_utilization < 50:  # Low average utilization
            recommendations.append(CostOptimizationRecommendation(
                category=CostCategory.COMPUTE,
                title="Right-size Compute Resources",
                description="Low average compute utilization detected. Right-sizing instances could reduce costs.",
                potential_savings_percent=25.0,
                potential_savings_amount=total_cost * 0.25,
                implementation_effort="MEDIUM",
                risk_level="LOW",
                implementation_steps=[
                    "Analyze detailed compute utilization",
                    "Identify right-sizing opportunities",
                    "Test with smaller instance types",
                    "Implement auto-scaling policies",
                    "Monitor performance metrics"
                ],
                estimated_timeframe="2-3 weeks"
            ))
        
        return recommendations

class CostAlertManager:
    """Alert management for cost monitoring."""
    
    def __init__(self, cost_db: CostDatabase):
        self.cost_db = cost_db
        self.budget_configs: Dict[CostCategory, BudgetConfig] = {}
        self.alert_callbacks: List[callable] = []
    
    def set_budget(self, budget_config: BudgetConfig):
        """Set budget configuration for a category."""
        self.budget_configs[budget_config.category] = budget_config
        
        # Store in database
        with sqlite3.connect(self.cost_db.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO budget_configs 
                (category, budget_amount, time_frame, warning_threshold_percent, 
                 critical_threshold_percent, enabled)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                budget_config.category.value,
                budget_config.budget_amount,
                budget_config.time_frame.value,
                budget_config.warning_threshold_percent,
                budget_config.critical_threshold_percent,
                budget_config.enabled
            ))
    
    def check_budgets(self) -> List[CostAlert]:
        """Check all budgets and generate alerts if needed."""
        alerts = []
        
        for category, budget_config in self.budget_configs.items():
            if not budget_config.enabled:
                continue
            
            # Calculate current spending for the time frame
            current_spending = self._calculate_current_spending(category, budget_config.time_frame)
            
            # Check thresholds
            warning_threshold = budget_config.budget_amount * (budget_config.warning_threshold_percent / 100)
            critical_threshold = budget_config.budget_amount * (budget_config.critical_threshold_percent / 100)
            
            if current_spending >= critical_threshold:
                alert = CostAlert(
                    id=f"budget_critical_{category.value}_{datetime.now().strftime('%Y%m%d')}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.CRITICAL,
                    title=f"Critical Budget Alert - {category.value.title()}",
                    description=f"Critical budget threshold exceeded for {category.value}. "
                              f"Current spending: ${current_spending:.2f}, Budget: ${budget_config.budget_amount:.2f}",
                    threshold_value=critical_threshold,
                    actual_value=current_spending,
                    category=category,
                    alert_type="BUDGET_OVERRUN"
                )
                alerts.append(alert)
                self.cost_db.store_cost_alert(alert)
                
            elif current_spending >= warning_threshold:
                alert = CostAlert(
                    id=f"budget_warning_{category.value}_{datetime.now().strftime('%Y%m%d')}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.HIGH,
                    title=f"Budget Warning - {category.value.title()}",
                    description=f"Budget warning threshold reached for {category.value}. "
                              f"Current spending: ${current_spending:.2f}, Budget: ${budget_config.budget_amount:.2f}",
                    threshold_value=warning_threshold,
                    actual_value=current_spending,
                    category=category,
                    alert_type="BUDGET_OVERRUN"
                )
                alerts.append(alert)
                self.cost_db.store_cost_alert(alert)
        
        return alerts
    
    def _calculate_current_spending(self, category: CostCategory, time_frame: TimeFrame) -> float:
        """Calculate current spending for category in specified time frame."""
        end_time = datetime.now()
        
        if time_frame == TimeFrame.DAILY:
            start_time = end_time.replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_frame == TimeFrame.WEEKLY:
            # Start of current week (Monday)
            start_time = end_time - timedelta(days=end_time.weekday())
            start_time = start_time.replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_frame == TimeFrame.MONTHLY:
            start_time = end_time.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif time_frame == TimeFrame.QUARTERLY:
            quarter_start_month = ((end_time.month - 1) // 3) * 3 + 1
            start_time = end_time.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:  # YEARLY
            start_time = end_time.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        
        metrics = self.cost_db.get_cost_metrics(start_time, end_time, category)
        return sum(m.total_cost for m in metrics)
    
    def detect_cost_anomalies(self) -> List[CostAlert]:
        """Detect cost anomalies using statistical analysis."""
        alerts = []
        
        for category in CostCategory:
            alerts.extend(self._detect_category_anomalies(category))
        
        return alerts
    
    def _detect_category_anomalies(self, category: CostCategory) -> List[CostAlert]:
        """Detect anomalies for specific cost category."""
        alerts = []
        
        # Get recent data for analysis
        end_time = datetime.now()
        start_time = end_time - timedelta(days=30)
        
        metrics = self.cost_db.get_cost_metrics(start_time, end_time, category)
        
        if len(metrics) < 10:  # Need sufficient data for anomaly detection
            return alerts
        
        # Aggregate daily costs
        daily_costs = {}
        for metric in metrics:
            day_key = metric.timestamp.strftime("%Y-%m-%d")
            if day_key not in daily_costs:
                daily_costs[day_key] = 0.0
            daily_costs[day_key] += metric.total_cost
        
        cost_values = list(daily_costs.values())
        
        if len(cost_values) < 7:
            return alerts
        
        # Calculate statistical thresholds
        mean_cost = statistics.mean(cost_values)
        std_dev = statistics.stdev(cost_values) if len(cost_values) > 1 else 0
        
        # Check recent costs against thresholds
        recent_costs = cost_values[-3:]  # Last 3 days
        
        for i, cost in enumerate(recent_costs):
            # Anomaly if cost is more than 2 standard deviations from mean
            if std_dev > 0 and abs(cost - mean_cost) > 2 * std_dev:
                alert_id = f"anomaly_{category.value}_{datetime.now().strftime('%Y%m%d')}_{i}"
                
                if cost > mean_cost + 2 * std_dev:
                    alert = CostAlert(
                        id=alert_id,
                        timestamp=datetime.now(),
                        severity=AlertSeverity.HIGH,
                        title=f"Cost Spike Detected - {category.value.title()}",
                        description=f"Unusually high cost detected for {category.value}. "
                                  f"Cost: ${cost:.2f}, Expected: ${mean_cost:.2f} ± ${std_dev:.2f}",
                        threshold_value=mean_cost + 2 * std_dev,
                        actual_value=cost,
                        category=category,
                        alert_type="SPIKE"
                    )
                else:
                    alert = CostAlert(
                        id=alert_id,
                        timestamp=datetime.now(),
                        severity=AlertSeverity.MEDIUM,
                        title=f"Cost Drop Detected - {category.value.title()}",
                        description=f"Unusually low cost detected for {category.value}. "
                                  f"Cost: ${cost:.2f}, Expected: ${mean_cost:.2f} ± ${std_dev:.2f}",
                        threshold_value=mean_cost - 2 * std_dev,
                        actual_value=cost,
                        category=category,
                        alert_type="ANOMALY"
                    )
                
                alerts.append(alert)
                self.cost_db.store_cost_alert(alert)
        
        return alerts

class AICostTracker:
    """Main AI cost tracking system orchestrator."""
    
    def __init__(self, db_path: str = "ai_cost_tracking.db"):
        self.cost_db = CostDatabase(db_path)
        self.forecaster = CostForecaster(self.cost_db)
        self.optimizer = CostOptimizer(self.cost_db)
        self.alert_manager = CostAlertManager(self.cost_db)
        
        # Cost tracking configuration
        self.enabled = False
        self.tracking_thread: Optional[threading.Thread] = None
        self.stop_tracking = False
        
        # Default unit costs (can be configured)
        self.unit_costs = {
            CostCategory.COMPUTE: 0.05,  # $0.05 per CPU hour
            CostCategory.GPU: 2.50,      # $2.50 per GPU hour
            CostCategory.STORAGE: 0.02,  # $0.02 per GB/month
            CostCategory.NETWORK: 0.09,  # $0.09 per GB transfer
            CostCategory.EDGE_FUNCTIONS: 0.0000002,  # $0.0000002 per request
            CostCategory.ML_INFERENCE: 0.001,       # $0.001 per inference
            CostCategory.TRAINING: 5.00,             # $5.00 per training hour
            CostCategory.DATA_PROCESSING: 0.10      # $0.10 per processing unit
        }
        
        logger.info("AI Cost Tracker initialized")
    
    def start_tracking(self):
        """Start automatic cost tracking."""
        if self.enabled:
            logger.warning("Cost tracking already enabled")
            return
        
        self.enabled = True
        self.stop_tracking = False
        
        # Start background tracking thread
        self.tracking_thread = threading.Thread(target=self._tracking_loop, daemon=True)
        self.tracking_thread.start()
        
        logger.info("AI cost tracking started")
    
    def stop_tracking(self):
        """Stop automatic cost tracking."""
        self.enabled = False
        self.stop_tracking = True
        
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join(timeout=5)
        
        logger.info("AI cost tracking stopped")
    
    def _tracking_loop(self):
        """Background tracking loop."""
        while not self.stop_tracking:
            try:
                # Check budgets and detect anomalies
                budget_alerts = self.alert_manager.check_budgets()
                anomaly_alerts = self.alert_manager.detect_cost_anomalies()
                
                if budget_alerts or anomaly_alerts:
                    logger.info(f"Generated {len(budget_alerts)} budget alerts and {len(anomaly_alerts)} anomaly alerts")
                
                # Sleep for 5 minutes before next check
                time.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in cost tracking loop: {e}")
                time.sleep(60)  # Sleep for 1 minute on error
    
    def track_operation_cost(self, 
                           category: CostCategory,
                           operation_type: str,
                           resource_usage: float,
                           operation_id: Optional[str] = None,
                           edge_function: Optional[str] = None,
                           metadata: Optional[Dict[str, Any]] = None):
        """Track cost for a specific AI operation."""
        unit_cost = self.unit_costs.get(category, 0.0)
        total_cost = resource_usage * unit_cost
        
        metric = CostMetric(
            timestamp=datetime.now(),
            category=category,
            operation_type=operation_type,
            resource_usage=resource_usage,
            unit_cost=unit_cost,
            total_cost=total_cost,
            operation_id=operation_id,
            edge_function=edge_function,
            metadata=metadata
        )
        
        self.cost_db.store_cost_metric(metric)
        logger.debug(f"Tracked cost: {category.value} - ${total_cost:.4f}")
    
    def get_cost_summary(self, 
                        time_frame: TimeFrame = TimeFrame.MONTHLY,
                        category: Optional[CostCategory] = None) -> Dict[str, Any]:
        """Get comprehensive cost summary."""
        end_time = datetime.now()
        
        if time_frame == TimeFrame.DAILY:
            start_time = end_time - timedelta(days=1)
        elif time_frame == TimeFrame.WEEKLY:
            start_time = end_time - timedelta(days=7)
        elif time_frame == TimeFrame.MONTHLY:
            start_time = end_time - timedelta(days=30)
        elif time_frame == TimeFrame.QUARTERLY:
            start_time = end_time - timedelta(days=90)
        else:  # YEARLY
            start_time = end_time - timedelta(days=365)
        
        metrics = self.cost_db.get_cost_metrics(start_time, end_time, category)
        
        if not metrics:
            return {
                "time_frame": time_frame.value,
                "category": category.value if category else "all",
                "total_cost": 0.0,
                "metrics": []
            }
        
        # Calculate totals by category
        category_totals = {}
        for metric in metrics:
            cat = metric.category.value
            if cat not in category_totals:
                category_totals[cat] = 0.0
            category_totals[cat] += metric.total_cost
        
        total_cost = sum(category_totals.values())
        
        # Calculate daily breakdown
        daily_costs = {}
        for metric in metrics:
            day_key = metric.timestamp.strftime("%Y-%m-%d")
            if day_key not in daily_costs:
                daily_costs[day_key] = 0.0
            daily_costs[day_key] += metric.total_cost
        
        return {
            "time_frame": time_frame.value,
            "category": category.value if category else "all",
            "total_cost": total_cost,
            "category_breakdown": category_totals,
            "daily_breakdown": daily_costs,
            "average_daily_cost": total_cost / max(1, len(daily_costs)),
            "metric_count": len(metrics),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat()
        }
    
    def get_optimization_recommendations(self) -> List[CostOptimizationRecommendation]:
        """Get cost optimization recommendations."""
        return self.optimizer.generate_optimization_recommendations()
    
    def get_cost_forecast(self, 
                         category: CostCategory,
                         time_frame: TimeFrame = TimeFrame.DAILY) -> CostForecast:
        """Get cost forecast for specific category."""
        return self.forecaster.generate_forecast(category, time_frame)
    
    def set_budget(self, 
                  category: CostCategory,
                  budget_amount: float,
                  time_frame: TimeFrame = TimeFrame.MONTHLY,
                  warning_threshold: float = 80.0,
                  critical_threshold: float = 95.0):
        """Set budget for cost category."""
        budget_config = BudgetConfig(
            category=category,
            budget_amount=budget_amount,
            time_frame=time_frame,
            warning_threshold_percent=warning_threshold,
            critical_threshold_percent=critical_threshold,
            enabled=True
        )
        
        self.alert_manager.set_budget(budget_config)
        logger.info(f"Budget set for {category.value}: ${budget_amount} per {time_frame.value}")
    
    def get_cost_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive data for cost dashboard."""
        dashboard_data = {
            "summary": {},
            "forecasts": {},
            "recommendations": [],
            "alerts": [],
            "trends": {}
        }
        
        # Get summary for different time frames
        for time_frame in [TimeFrame.DAILY, TimeFrame.WEEKLY, TimeFrame.MONTHLY]:
            dashboard_data["summary"][time_frame.value] = self.get_cost_summary(time_frame)
        
        # Get forecasts for each category
        for category in CostCategory:
            try:
                forecast = self.get_cost_forecast(category, TimeFrame.DAILY)
                dashboard_data["forecasts"][category.value] = asdict(forecast)
            except Exception as e:
                logger.warning(f"Failed to generate forecast for {category.value}: {e}")
        
        # Get optimization recommendations
        dashboard_data["recommendations"] = [
            asdict(rec) for rec in self.get_optimization_recommendations()
        ]
        
        # Get recent alerts
        dashboard_data["alerts"] = [
            asdict(alert) for alert in self.alert_manager.check_budgets()
        ]
        
        return dashboard_data
    
    def export_cost_data(self, 
                        start_time: datetime,
                        end_time: datetime,
                        format: str = "json") -> str:
        """Export cost data in specified format."""
        metrics = self.cost_db.get_cost_metrics(start_time, end_time)
        
        if format.lower() == "json":
            data = {
                "export_timestamp": datetime.now().isoformat(),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "metrics": [asdict(metric) for metric in metrics]
            }
            return json.dumps(data, indent=2, default=str)
        
        elif format.lower() == "csv":
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow([
                "timestamp", "category", "operation_type", "resource_usage",
                "unit_cost", "total_cost", "operation_id", "edge_function"
            ])
            
            # Write data
            for metric in metrics:
                writer.writerow([
                    metric.timestamp.isoformat(),
                    metric.category.value,
                    metric.operation_type,
                    metric.resource_usage,
                    metric.unit_cost,
                    metric.total_cost,
                    metric.operation_id or "",
                    metric.edge_function or ""
                ])
            
            return output.getvalue()
        
        else:
            raise ValueError(f"Unsupported export format: {format}")

# Usage example and test functions
def test_cost_tracker():
    """Test the AI cost tracking system."""
    tracker = AICostTracker("test_cost_tracking.db")
    
    # Set budgets
    tracker.set_budget(CostCategory.GPU, 1000.0, TimeFrame.MONTHLY, 80.0, 95.0)
    tracker.set_budget(CostCategory.EDGE_FUNCTIONS, 500.0, TimeFrame.MONTHLY, 75.0, 90.0)
    
    # Track some operations
    tracker.track_operation_cost(
        CostCategory.GPU, "video_processing", 2.5, 
        operation_id="op_001", edge_function="process-video"
    )
    
    tracker.track_operation_cost(
        CostCategory.EDGE_FUNCTIONS, "viral_prediction", 1.0,
        operation_id="op_002", edge_function="predict-viral-score"
    )
    
    # Get summary
    summary = tracker.get_cost_summary(TimeFrame.DAILY)
    print(f"Daily cost summary: {summary}")
    
    # Get recommendations
    recommendations = tracker.get_optimization_recommendations()
    print(f"Found {len(recommendations)} optimization recommendations")
    
    # Get forecast
    forecast = tracker.get_cost_forecast(CostCategory.GPU)
    print(f"GPU cost forecast: ${forecast.predicted_cost:.2f}")
    
    # Get dashboard data
    dashboard_data = tracker.get_cost_dashboard_data()
    print(f"Dashboard data keys: {list(dashboard_data.keys())}")
    
    return tracker

if __name__ == "__main__":
    # Run test
    test_tracker = test_cost_tracker()
    print("AI Cost Tracker test completed successfully!")