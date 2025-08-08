"""
Comprehensive AI Operations Dashboard for Auriel AI
Unified dashboard for monitoring all AI operations with real-time status indicators,
health scores, operational insights, recommendations, and role-based access control.
"""

import asyncio
import logging
import json
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, NamedTuple, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import statistics
import math
from enum import Enum
import threading
from collections import defaultdict, deque
import hashlib
import secrets

# Import other monitoring components
from .ai_cost_tracker import AICostTracker, CostCategory, TimeFrame
from .ai_drift_monitor import AIDriftMonitor, DriftType, DriftSeverity, AlertSeverity
from .ai_resource_monitor import AIResourceMonitor
from .edge_function_sla_monitor import EdgeFunctionSLAMonitor

logger = logging.getLogger(__name__)

class DashboardRole(Enum):
    """User roles for dashboard access control."""
    ADMIN = "admin"
    ML_ENGINEER = "ml_engineer"
    DATA_SCIENTIST = "data_scientist"
    OPERATIONS = "operations"
    VIEWER = "viewer"

class HealthStatus(Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

class ComponentType(Enum):
    """Types of AI components being monitored."""
    EDGE_FUNCTION = "edge_function"
    AI_MODEL = "ai_model"
    DATA_PIPELINE = "data_pipeline"
    INFRASTRUCTURE = "infrastructure"
    STORAGE = "storage"

@dataclass
class HealthScore:
    """Health score for AI components."""
    component_id: str
    component_type: ComponentType
    overall_score: float  # 0.0 to 1.0
    performance_score: float
    reliability_score: float
    cost_efficiency_score: float
    drift_score: float
    last_updated: datetime
    status: HealthStatus
    issues: List[str]
    recommendations: List[str]

@dataclass
class OperationalInsight:
    """Operational insight for AI systems."""
    id: str
    timestamp: datetime
    category: str  # performance, cost, reliability, drift
    title: str
    description: str
    severity: str
    affected_components: List[str]
    recommended_actions: List[str]
    impact_assessment: Dict[str, Any]
    auto_resolvable: bool

@dataclass
class DashboardAlert:
    """Dashboard alert for operational issues."""
    id: str
    timestamp: datetime
    severity: AlertSeverity
    component_id: str
    component_type: ComponentType
    title: str
    description: str
    category: str
    threshold_value: Optional[float]
    actual_value: Optional[float]
    acknowledged: bool = False
    resolved: bool = False
    resolution_notes: Optional[str] = None

@dataclass
class UserPreferences:
    """User dashboard preferences."""
    user_id: str
    role: DashboardRole
    preferred_time_zone: str
    refresh_interval: int  # seconds
    visible_components: List[str]
    alert_preferences: Dict[str, bool]
    dashboard_layout: Dict[str, Any]

class DashboardDatabase:
    """Database manager for dashboard data."""
    
    def __init__(self, db_path: str = "dashboard.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize dashboard database."""
        with sqlite3.connect(self.db_path) as conn:
            # Health scores table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS health_scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    component_id TEXT,
                    component_type TEXT,
                    overall_score REAL,
                    performance_score REAL,
                    reliability_score REAL,
                    cost_efficiency_score REAL,
                    drift_score REAL,
                    last_updated DATETIME,
                    status TEXT,
                    issues TEXT,
                    recommendations TEXT
                )
            """)
            
            # Operational insights table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS operational_insights (
                    id TEXT PRIMARY KEY,
                    timestamp DATETIME,
                    category TEXT,
                    title TEXT,
                    description TEXT,
                    severity TEXT,
                    affected_components TEXT,
                    recommended_actions TEXT,
                    impact_assessment TEXT,
                    auto_resolvable BOOLEAN
                )
            """)
            
            # Dashboard alerts table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dashboard_alerts (
                    id TEXT PRIMARY KEY,
                    timestamp DATETIME,
                    severity TEXT,
                    component_id TEXT,
                    component_type TEXT,
                    title TEXT,
                    description TEXT,
                    category TEXT,
                    threshold_value REAL,
                    actual_value REAL,
                    acknowledged BOOLEAN,
                    resolved BOOLEAN,
                    resolution_notes TEXT
                )
            """)
            
            # User preferences table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id TEXT PRIMARY KEY,
                    role TEXT,
                    preferred_time_zone TEXT,
                    refresh_interval INTEGER,
                    visible_components TEXT,
                    alert_preferences TEXT,
                    dashboard_layout TEXT
                )
            """)
            
            # User sessions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    role TEXT,
                    created_at DATETIME,
                    last_activity DATETIME,
                    expires_at DATETIME,
                    active BOOLEAN
                )
            """)
            
            # Create indexes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_health_scores_component ON health_scores(component_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_insights_timestamp ON operational_insights(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_component ON dashboard_alerts(component_id)")

class HealthScoreCalculator:
    """Calculate health scores for AI components."""
    
    def __init__(self,
                 cost_tracker: AICostTracker,
                 drift_monitor: AIDriftMonitor,
                 resource_monitor: AIResourceMonitor,
                 sla_monitor: EdgeFunctionSLAMonitor):
        self.cost_tracker = cost_tracker
        self.drift_monitor = drift_monitor
        self.resource_monitor = resource_monitor
        self.sla_monitor = sla_monitor
    
    def calculate_component_health(self, component_id: str, component_type: ComponentType) -> HealthScore:
        """Calculate comprehensive health score for a component."""
        # Initialize scores
        performance_score = 1.0
        reliability_score = 1.0
        cost_efficiency_score = 1.0
        drift_score = 1.0
        issues = []
        recommendations = []
        
        try:
            if component_type == ComponentType.EDGE_FUNCTION:
                performance_score, reliability_score, perf_issues, perf_recommendations = self._calculate_edge_function_scores(component_id)
                issues.extend(perf_issues)
                recommendations.extend(perf_recommendations)
            
            elif component_type == ComponentType.AI_MODEL:
                drift_score, drift_issues, drift_recommendations = self._calculate_model_drift_score(component_id)
                issues.extend(drift_issues)
                recommendations.extend(drift_recommendations)
            
            # Calculate cost efficiency for all components
            cost_efficiency_score, cost_issues, cost_recommendations = self._calculate_cost_efficiency_score(component_id)
            issues.extend(cost_issues)
            recommendations.extend(cost_recommendations)
            
            # Calculate overall score (weighted average)
            weights = {
                'performance': 0.3,
                'reliability': 0.3,
                'cost_efficiency': 0.2,
                'drift': 0.2
            }
            
            overall_score = (
                weights['performance'] * performance_score +
                weights['reliability'] * reliability_score +
                weights['cost_efficiency'] * cost_efficiency_score +
                weights['drift'] * drift_score
            )
            
            # Determine status
            if overall_score >= 0.8:
                status = HealthStatus.HEALTHY
            elif overall_score >= 0.6:
                status = HealthStatus.WARNING
            else:
                status = HealthStatus.CRITICAL
            
            return HealthScore(
                component_id=component_id,
                component_type=component_type,
                overall_score=overall_score,
                performance_score=performance_score,
                reliability_score=reliability_score,
                cost_efficiency_score=cost_efficiency_score,
                drift_score=drift_score,
                last_updated=datetime.now(),
                status=status,
                issues=list(set(issues)),  # Remove duplicates
                recommendations=list(set(recommendations))
            )
            
        except Exception as e:
            logger.error(f"Failed to calculate health score for {component_id}: {e}")
            return HealthScore(
                component_id=component_id,
                component_type=component_type,
                overall_score=0.0,
                performance_score=0.0,
                reliability_score=0.0,
                cost_efficiency_score=0.0,
                drift_score=0.0,
                last_updated=datetime.now(),
                status=HealthStatus.UNKNOWN,
                issues=[f"Health calculation failed: {str(e)}"],
                recommendations=["Check component configuration and monitoring setup"]
            )
    
    def _calculate_edge_function_scores(self, function_name: str) -> Tuple[float, float, List[str], List[str]]:
        """Calculate performance and reliability scores for Edge Functions."""
        try:
            # Get SLA metrics from SLA monitor
            sla_data = self.sla_monitor.get_function_sla_status(function_name)
            
            performance_score = 1.0
            reliability_score = 1.0
            issues = []
            recommendations = []
            
            if sla_data:
                # Performance score based on response time
                avg_latency = sla_data.get('avg_latency_ms', 0)
                if avg_latency > 2000:  # > 2 seconds
                    performance_score = 0.3
                    issues.append(f"High latency: {avg_latency:.0f}ms")
                    recommendations.append("Optimize function code and reduce external dependencies")
                elif avg_latency > 1000:  # > 1 second
                    performance_score = 0.6
                    issues.append(f"Moderate latency: {avg_latency:.0f}ms")
                    recommendations.append("Review function performance and consider optimization")
                elif avg_latency > 500:  # > 500ms
                    performance_score = 0.8
                
                # Reliability score based on success rate
                success_rate = sla_data.get('success_rate', 100)
                if success_rate < 95:
                    reliability_score = 0.4
                    issues.append(f"Low success rate: {success_rate:.1f}%")
                    recommendations.append("Investigate and fix function errors")
                elif success_rate < 98:
                    reliability_score = 0.7
                    issues.append(f"Moderate success rate: {success_rate:.1f}%")
                    recommendations.append("Review error patterns and improve error handling")
                elif success_rate < 99.5:
                    reliability_score = 0.9
            
            return performance_score, reliability_score, issues, recommendations
            
        except Exception as e:
            logger.warning(f"Failed to calculate Edge Function scores for {function_name}: {e}")
            return 0.5, 0.5, ["Failed to retrieve SLA metrics"], ["Check SLA monitoring configuration"]
    
    def _calculate_model_drift_score(self, model_id: str) -> Tuple[float, List[str], List[str]]:
        """Calculate drift score for AI models."""
        try:
            # Get drift data from drift monitor
            drift_data = self.drift_monitor.get_drift_dashboard_data(model_id)
            
            drift_score = 1.0
            issues = []
            recommendations = []
            
            if drift_data and drift_data.get('summary', {}).get(model_id):
                model_summary = drift_data['summary'][model_id]
                
                # Check critical alerts
                critical_alerts = model_summary.get('critical_alerts', 0)
                if critical_alerts > 0:
                    drift_score = 0.2
                    issues.append(f"{critical_alerts} critical drift alerts")
                    recommendations.append("Immediate model retraining required")
                
                # Check total drift alerts
                total_alerts = model_summary.get('total_drift_alerts', 0)
                if total_alerts > 5:
                    drift_score = min(drift_score, 0.5)
                    issues.append(f"{total_alerts} drift alerts in monitoring period")
                    recommendations.append("Plan model retraining")
                elif total_alerts > 2:
                    drift_score = min(drift_score, 0.8)
                    issues.append(f"{total_alerts} drift alerts detected")
                    recommendations.append("Monitor model performance closely")
                
                # Check drift trend
                drift_trend = model_summary.get('drift_trend', 'stable')
                if drift_trend == 'increasing':
                    drift_score = min(drift_score, 0.7)
                    issues.append("Increasing drift trend detected")
                    recommendations.append("Review data sources and model assumptions")
            
            return drift_score, issues, recommendations
            
        except Exception as e:
            logger.warning(f"Failed to calculate drift score for {model_id}: {e}")
            return 0.5, ["Failed to retrieve drift metrics"], ["Check drift monitoring configuration"]
    
    def _calculate_cost_efficiency_score(self, component_id: str) -> Tuple[float, List[str], List[str]]:
        """Calculate cost efficiency score for components."""
        try:
            # Get cost data from cost tracker
            cost_summary = self.cost_tracker.get_cost_summary(TimeFrame.WEEKLY)
            
            cost_efficiency_score = 1.0
            issues = []
            recommendations = []
            
            # Check if cost is increasing rapidly
            daily_costs = cost_summary.get('daily_breakdown', {})
            if len(daily_costs) >= 7:
                recent_costs = list(daily_costs.values())[-3:]  # Last 3 days
                older_costs = list(daily_costs.values())[-7:-3]  # Previous 4 days
                
                if recent_costs and older_costs:
                    recent_avg = statistics.mean(recent_costs)
                    older_avg = statistics.mean(older_costs)
                    
                    if recent_avg > older_avg * 1.5:  # 50% increase
                        cost_efficiency_score = 0.4
                        issues.append("Rapid cost increase detected")
                        recommendations.append("Review resource utilization and optimize costs")
                    elif recent_avg > older_avg * 1.2:  # 20% increase
                        cost_efficiency_score = 0.7
                        issues.append("Moderate cost increase detected")
                        recommendations.append("Monitor cost trends and consider optimization")
            
            # Get optimization recommendations
            optimization_recs = self.cost_tracker.get_optimization_recommendations()
            high_impact_recs = [r for r in optimization_recs if r.potential_savings_percent > 20]
            
            if high_impact_recs:
                cost_efficiency_score = min(cost_efficiency_score, 0.6)
                issues.append(f"{len(high_impact_recs)} high-impact cost optimization opportunities")
                recommendations.extend([r.title for r in high_impact_recs[:3]])  # Top 3
            
            return cost_efficiency_score, issues, recommendations
            
        except Exception as e:
            logger.warning(f"Failed to calculate cost efficiency score for {component_id}: {e}")
            return 0.5, ["Failed to retrieve cost metrics"], ["Check cost tracking configuration"]

class InsightsEngine:
    """Generate operational insights for AI systems."""
    
    def __init__(self, dashboard_db: DashboardDatabase):
        self.dashboard_db = dashboard_db
    
    def generate_insights(self, health_scores: Dict[str, HealthScore]) -> List[OperationalInsight]:
        """Generate operational insights based on health scores and patterns."""
        insights = []
        
        # System-wide insights
        insights.extend(self._analyze_system_trends(health_scores))
        
        # Component-specific insights
        insights.extend(self._analyze_component_patterns(health_scores))
        
        # Cross-component insights
        insights.extend(self._analyze_cross_component_issues(health_scores))
        
        # Store insights in database
        for insight in insights:
            self._store_insight(insight)
        
        return insights
    
    def _analyze_system_trends(self, health_scores: Dict[str, HealthScore]) -> List[OperationalInsight]:
        """Analyze system-wide trends."""
        insights = []
        
        if not health_scores:
            return insights
        
        # Overall system health
        overall_scores = [score.overall_score for score in health_scores.values()]
        avg_health = statistics.mean(overall_scores)
        
        if avg_health < 0.6:
            insights.append(OperationalInsight(
                id=f"system_health_{int(datetime.now().timestamp())}",
                timestamp=datetime.now(),
                category="reliability",
                title="System Health Below Threshold",
                description=f"Overall system health is {avg_health:.2f}, below the recommended 0.6 threshold.",
                severity="high",
                affected_components=list(health_scores.keys()),
                recommended_actions=[
                    "Review critical issues across all components",
                    "Prioritize fixes for lowest-scoring components",
                    "Consider scaling up resources temporarily"
                ],
                impact_assessment={
                    "user_impact": "high",
                    "business_impact": "medium",
                    "estimated_resolution_time": "2-4 hours"
                },
                auto_resolvable=False
            ))
        
        # Performance trends
        performance_scores = [score.performance_score for score in health_scores.values()]
        low_performance_count = sum(1 for score in performance_scores if score < 0.7)
        
        if low_performance_count > len(performance_scores) * 0.3:  # More than 30%
            insights.append(OperationalInsight(
                id=f"performance_trend_{int(datetime.now().timestamp())}",
                timestamp=datetime.now(),
                category="performance",
                title="Widespread Performance Issues",
                description=f"{low_performance_count} out of {len(performance_scores)} components showing poor performance.",
                severity="medium",
                affected_components=[
                    comp_id for comp_id, score in health_scores.items() 
                    if score.performance_score < 0.7
                ],
                recommended_actions=[
                    "Investigate infrastructure bottlenecks",
                    "Review resource allocation",
                    "Check for external dependencies issues"
                ],
                impact_assessment={
                    "user_impact": "medium",
                    "business_impact": "medium",
                    "estimated_resolution_time": "1-2 hours"
                },
                auto_resolvable=False
            ))
        
        return insights
    
    def _analyze_component_patterns(self, health_scores: Dict[str, HealthScore]) -> List[OperationalInsight]:
        """Analyze individual component patterns."""
        insights = []
        
        for component_id, health_score in health_scores.items():
            # Critical components
            if health_score.overall_score < 0.4:
                insights.append(OperationalInsight(
                    id=f"critical_component_{component_id}_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    category="reliability",
                    title=f"Critical Component Health: {component_id}",
                    description=f"Component {component_id} has critically low health score: {health_score.overall_score:.2f}",
                    severity="critical",
                    affected_components=[component_id],
                    recommended_actions=health_score.recommendations[:3],  # Top 3 recommendations
                    impact_assessment={
                        "user_impact": "high",
                        "business_impact": "high",
                        "estimated_resolution_time": "immediate"
                    },
                    auto_resolvable=False
                ))
            
            # Drift-specific insights
            if health_score.component_type == ComponentType.AI_MODEL and health_score.drift_score < 0.5:
                insights.append(OperationalInsight(
                    id=f"model_drift_{component_id}_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    category="drift",
                    title=f"Model Drift Detected: {component_id}",
                    description=f"Model {component_id} showing significant drift (score: {health_score.drift_score:.2f})",
                    severity="high",
                    affected_components=[component_id],
                    recommended_actions=[
                        "Schedule model retraining",
                        "Investigate data source changes",
                        "Review model performance metrics"
                    ],
                    impact_assessment={
                        "user_impact": "medium",
                        "business_impact": "high",
                        "estimated_resolution_time": "4-8 hours"
                    },
                    auto_resolvable=False
                ))
        
        return insights
    
    def _analyze_cross_component_issues(self, health_scores: Dict[str, HealthScore]) -> List[OperationalInsight]:
        """Analyze issues that affect multiple components."""
        insights = []
        
        # Group by component type
        edge_functions = {k: v for k, v in health_scores.items() if v.component_type == ComponentType.EDGE_FUNCTION}
        ai_models = {k: v for k, v in health_scores.items() if v.component_type == ComponentType.AI_MODEL}
        
        # Check if multiple Edge Functions have issues
        if len(edge_functions) > 1:
            poor_performance_efs = [
                comp_id for comp_id, score in edge_functions.items()
                if score.performance_score < 0.6
            ]
            
            if len(poor_performance_efs) >= 2:
                insights.append(OperationalInsight(
                    id=f"multiple_ef_issues_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    category="infrastructure",
                    title="Multiple Edge Functions Performance Issues",
                    description=f"{len(poor_performance_efs)} Edge Functions experiencing performance issues simultaneously",
                    severity="high",
                    affected_components=poor_performance_efs,
                    recommended_actions=[
                        "Check Supabase Edge Function infrastructure",
                        "Review database connection pooling",
                        "Monitor network latency",
                        "Check resource allocation"
                    ],
                    impact_assessment={
                        "user_impact": "high",
                        "business_impact": "high",
                        "estimated_resolution_time": "1-3 hours"
                    },
                    auto_resolvable=False
                ))
        
        # Check if multiple AI models have drift
        if len(ai_models) > 1:
            drifted_models = [
                comp_id for comp_id, score in ai_models.items()
                if score.drift_score < 0.7
            ]
            
            if len(drifted_models) >= 2:
                insights.append(OperationalInsight(
                    id=f"multiple_model_drift_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    category="drift",
                    title="Multiple Models Showing Drift",
                    description=f"{len(drifted_models)} AI models showing drift patterns simultaneously",
                    severity="medium",
                    affected_components=drifted_models,
                    recommended_actions=[
                        "Investigate common data source changes",
                        "Review data pipeline modifications",
                        "Check for systematic bias in new data",
                        "Plan coordinated retraining schedule"
                    ],
                    impact_assessment={
                        "user_impact": "medium",
                        "business_impact": "high",
                        "estimated_resolution_time": "1-2 days"
                    },
                    auto_resolvable=False
                ))
        
        return insights
    
    def _store_insight(self, insight: OperationalInsight):
        """Store insight in database."""
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO operational_insights 
                (id, timestamp, category, title, description, severity, 
                 affected_components, recommended_actions, impact_assessment, auto_resolvable)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                insight.id,
                insight.timestamp.isoformat(),
                insight.category,
                insight.title,
                insight.description,
                insight.severity,
                json.dumps(insight.affected_components),
                json.dumps(insight.recommended_actions),
                json.dumps(insight.impact_assessment),
                insight.auto_resolvable
            ))

class AlertAggregator:
    """Aggregate alerts from various monitoring systems."""
    
    def __init__(self, dashboard_db: DashboardDatabase):
        self.dashboard_db = dashboard_db
    
    def aggregate_alerts(self,
                        cost_tracker: AICostTracker,
                        drift_monitor: AIDriftMonitor,
                        resource_monitor: AIResourceMonitor,
                        sla_monitor: EdgeFunctionSLAMonitor) -> List[DashboardAlert]:
        """Aggregate alerts from all monitoring systems."""
        alerts = []
        
        # Get cost alerts
        try:
            cost_dashboard_data = cost_tracker.get_cost_dashboard_data()
            for alert_data in cost_dashboard_data.get('alerts', []):
                alert = DashboardAlert(
                    id=f"cost_{alert_data.get('id', int(datetime.now().timestamp()))}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.WARNING,
                    component_id="cost_system",
                    component_type=ComponentType.INFRASTRUCTURE,
                    title=f"Cost Alert: {alert_data.get('title', 'Budget threshold reached')}",
                    description=alert_data.get('description', ''),
                    category="cost",
                    threshold_value=alert_data.get('threshold_value'),
                    actual_value=alert_data.get('actual_value')
                )
                alerts.append(alert)
                self._store_alert(alert)
        except Exception as e:
            logger.warning(f"Failed to get cost alerts: {e}")
        
        # Get drift alerts
        try:
            drift_dashboard_data = drift_monitor.get_drift_dashboard_data()
            for alert_data in drift_dashboard_data.get('active_alerts', []):
                alert = DashboardAlert(
                    id=f"drift_{alert_data.get('id', int(datetime.now().timestamp()))}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.ERROR,
                    component_id=alert_data.get('model_id', 'unknown'),
                    component_type=ComponentType.AI_MODEL,
                    title=f"Drift Alert: {alert_data.get('title', 'Model drift detected')}",
                    description=alert_data.get('description', ''),
                    category="drift",
                    threshold_value=None,
                    actual_value=None
                )
                alerts.append(alert)
                self._store_alert(alert)
        except Exception as e:
            logger.warning(f"Failed to get drift alerts: {e}")
        
        # Get resource alerts
        try:
            resource_data = resource_monitor.get_dashboard_data()
            resource_usage = resource_data.get('current_snapshot', {})
            
            # Check CPU usage
            cpu_percent = resource_usage.get('cpu_percent', 0)
            if cpu_percent > 80:
                alert = DashboardAlert(
                    id=f"resource_cpu_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.WARNING if cpu_percent < 90 else AlertSeverity.ERROR,
                    component_id="system_cpu",
                    component_type=ComponentType.INFRASTRUCTURE,
                    title="High CPU Usage",
                    description=f"CPU usage is at {cpu_percent:.1f}%",
                    category="resource",
                    threshold_value=80.0,
                    actual_value=cpu_percent
                )
                alerts.append(alert)
                self._store_alert(alert)
            
            # Check memory usage
            memory_percent = resource_usage.get('memory_percent', 0)
            if memory_percent > 85:
                alert = DashboardAlert(
                    id=f"resource_memory_{int(datetime.now().timestamp())}",
                    timestamp=datetime.now(),
                    severity=AlertSeverity.WARNING if memory_percent < 95 else AlertSeverity.CRITICAL,
                    component_id="system_memory",
                    component_type=ComponentType.INFRASTRUCTURE,
                    title="High Memory Usage",
                    description=f"Memory usage is at {memory_percent:.1f}%",
                    category="resource",
                    threshold_value=85.0,
                    actual_value=memory_percent
                )
                alerts.append(alert)
                self._store_alert(alert)
        except Exception as e:
            logger.warning(f"Failed to get resource alerts: {e}")
        
        return alerts
    
    def _store_alert(self, alert: DashboardAlert):
        """Store alert in database."""
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO dashboard_alerts 
                (id, timestamp, severity, component_id, component_type, title, description, 
                 category, threshold_value, actual_value, acknowledged, resolved, resolution_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert.id,
                alert.timestamp.isoformat(),
                alert.severity.value,
                alert.component_id,
                alert.component_type.value,
                alert.title,
                alert.description,
                alert.category,
                alert.threshold_value,
                alert.actual_value,
                alert.acknowledged,
                alert.resolved,
                alert.resolution_notes
            ))

class AccessControlManager:
    """Manage user access and permissions for the dashboard."""
    
    def __init__(self, dashboard_db: DashboardDatabase):
        self.dashboard_db = dashboard_db
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        
        # Initialize default admin user
        self._create_default_admin()
    
    def _create_default_admin(self):
        """Create default admin user."""
        default_admin = UserPreferences(
            user_id="admin",
            role=DashboardRole.ADMIN,
            preferred_time_zone="UTC",
            refresh_interval=30,
            visible_components=["all"],
            alert_preferences={
                "cost": True,
                "drift": True,
                "performance": True,
                "resource": True
            },
            dashboard_layout={
                "layout": "default",
                "widgets": ["health_overview", "alerts", "insights", "metrics"]
            }
        )
        
        self.store_user_preferences(default_admin)
    
    def create_session(self, user_id: str, role: DashboardRole) -> str:
        """Create new user session."""
        session_id = secrets.token_urlsafe(32)
        
        session_data = {
            "user_id": user_id,
            "role": role,
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=8)  # 8 hour sessions
        }
        
        self.active_sessions[session_id] = session_data
        
        # Store in database
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            conn.execute("""
                INSERT INTO user_sessions 
                (session_id, user_id, role, created_at, last_activity, expires_at, active)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                user_id,
                role.value,
                session_data["created_at"].isoformat(),
                session_data["last_activity"].isoformat(),
                session_data["expires_at"].isoformat(),
                True
            ))
        
        return session_id
    
    def validate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Validate session and return user info."""
        if session_id not in self.active_sessions:
            return None
        
        session = self.active_sessions[session_id]
        
        # Check if session expired
        if datetime.now() > session["expires_at"]:
            del self.active_sessions[session_id]
            return None
        
        # Update last activity
        session["last_activity"] = datetime.now()
        
        return session
    
    def check_permission(self, session_id: str, required_permission: str) -> bool:
        """Check if user has required permission."""
        session = self.validate_session(session_id)
        if not session:
            return False
        
        role = DashboardRole(session["role"])
        
        # Permission matrix
        permissions = {
            DashboardRole.ADMIN: ["read", "write", "delete", "manage_users", "system_config"],
            DashboardRole.ML_ENGINEER: ["read", "write", "model_management"],
            DashboardRole.DATA_SCIENTIST: ["read", "model_analysis"],
            DashboardRole.OPERATIONS: ["read", "alert_management"],
            DashboardRole.VIEWER: ["read"]
        }
        
        return required_permission in permissions.get(role, [])
    
    def store_user_preferences(self, preferences: UserPreferences):
        """Store user preferences."""
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_preferences 
                (user_id, role, preferred_time_zone, refresh_interval, 
                 visible_components, alert_preferences, dashboard_layout)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                preferences.user_id,
                preferences.role.value,
                preferences.preferred_time_zone,
                preferences.refresh_interval,
                json.dumps(preferences.visible_components),
                json.dumps(preferences.alert_preferences),
                json.dumps(preferences.dashboard_layout)
            ))
    
    def get_user_preferences(self, user_id: str) -> Optional[UserPreferences]:
        """Get user preferences."""
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            cursor = conn.execute("""
                SELECT role, preferred_time_zone, refresh_interval, 
                       visible_components, alert_preferences, dashboard_layout
                FROM user_preferences WHERE user_id = ?
            """, (user_id,))
            
            row = cursor.fetchone()
            if row:
                return UserPreferences(
                    user_id=user_id,
                    role=DashboardRole(row[0]),
                    preferred_time_zone=row[1],
                    refresh_interval=row[2],
                    visible_components=json.loads(row[3]),
                    alert_preferences=json.loads(row[4]),
                    dashboard_layout=json.loads(row[5])
                )
        
        return None

class AIOperationsDashboard:
    """Main AI Operations Dashboard orchestrator."""
    
    def __init__(self, 
                 cost_tracker: AICostTracker,
                 drift_monitor: AIDriftMonitor,
                 resource_monitor: AIResourceMonitor,
                 sla_monitor: EdgeFunctionSLAMonitor,
                 db_path: str = "ai_operations_dashboard.db"):
        
        # Initialize components
        self.dashboard_db = DashboardDatabase(db_path)
        self.cost_tracker = cost_tracker
        self.drift_monitor = drift_monitor
        self.resource_monitor = resource_monitor
        self.sla_monitor = sla_monitor
        
        # Initialize subsystems
        self.health_calculator = HealthScoreCalculator(
            cost_tracker, drift_monitor, resource_monitor, sla_monitor
        )
        self.insights_engine = InsightsEngine(self.dashboard_db)
        self.alert_aggregator = AlertAggregator(self.dashboard_db)
        self.access_control = AccessControlManager(self.dashboard_db)
        
        # Dashboard state
        self.enabled = False
        self.update_thread: Optional[threading.Thread] = None
        self.stop_updates = False
        self.last_update = datetime.now()
        
        # Component registry
        self.registered_components = {
            # Edge Functions
            "predict-viral-score": ComponentType.EDGE_FUNCTION,
            "recognize-patterns": ComponentType.EDGE_FUNCTION,
            "moderate-content": ComponentType.EDGE_FUNCTION,
            "process-video": ComponentType.EDGE_FUNCTION,
            "ml-inference": ComponentType.EDGE_FUNCTION,
            "adaptive-learning": ComponentType.EDGE_FUNCTION,
            "batch-process": ComponentType.EDGE_FUNCTION,
            "webhook-handler": ComponentType.EDGE_FUNCTION,
            "scheduled-jobs": ComponentType.EDGE_FUNCTION,
            
            # AI Models
            "viral_prediction_model": ComponentType.AI_MODEL,
            "content_moderation_model": ComponentType.AI_MODEL,
            "pattern_recognition_model": ComponentType.AI_MODEL,
            "video_processing_model": ComponentType.AI_MODEL,
            "audio_intelligence_model": ComponentType.AI_MODEL,
            "face_emotion_model": ComponentType.AI_MODEL
        }
        
        # Cache for dashboard data
        self.dashboard_cache = {}
        self.cache_ttl = 60  # 1 minute cache
        
        logger.info("AI Operations Dashboard initialized")
    
    def start_dashboard(self):
        """Start dashboard monitoring and updates."""
        if self.enabled:
            logger.warning("Dashboard already running")
            return
        
        self.enabled = True
        self.stop_updates = False
        
        # Start background update thread
        self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self.update_thread.start()
        
        logger.info("AI Operations Dashboard started")
    
    def stop_dashboard(self):
        """Stop dashboard monitoring and updates."""
        self.enabled = False
        self.stop_updates = True
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=10)
        
        logger.info("AI Operations Dashboard stopped")
    
    def _update_loop(self):
        """Background loop for updating dashboard data."""
        while not self.stop_updates:
            try:
                self._update_dashboard_data()
                time.sleep(30)  # Update every 30 seconds
            except Exception as e:
                logger.error(f"Error in dashboard update loop: {e}")
                time.sleep(60)  # Sleep longer on error
    
    def _update_dashboard_data(self):
        """Update all dashboard data."""
        # Calculate health scores for all components
        health_scores = {}
        for component_id, component_type in self.registered_components.items():
            try:
                health_score = self.health_calculator.calculate_component_health(
                    component_id, component_type
                )
                health_scores[component_id] = health_score
                
                # Store in database
                self._store_health_score(health_score)
                
            except Exception as e:
                logger.warning(f"Failed to calculate health for {component_id}: {e}")
        
        # Generate insights
        insights = self.insights_engine.generate_insights(health_scores)
        
        # Aggregate alerts
        alerts = self.alert_aggregator.aggregate_alerts(
            self.cost_tracker, self.drift_monitor, 
            self.resource_monitor, self.sla_monitor
        )
        
        # Update cache
        self.dashboard_cache = {
            "health_scores": health_scores,
            "insights": insights,
            "alerts": alerts,
            "last_update": datetime.now()
        }
        
        self.last_update = datetime.now()
    
    def _store_health_score(self, health_score: HealthScore):
        """Store health score in database."""
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            conn.execute("""
                INSERT INTO health_scores 
                (component_id, component_type, overall_score, performance_score, 
                 reliability_score, cost_efficiency_score, drift_score, last_updated, 
                 status, issues, recommendations)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                health_score.component_id,
                health_score.component_type.value,
                health_score.overall_score,
                health_score.performance_score,
                health_score.reliability_score,
                health_score.cost_efficiency_score,
                health_score.drift_score,
                health_score.last_updated.isoformat(),
                health_score.status.value,
                json.dumps(health_score.issues),
                json.dumps(health_score.recommendations)
            ))
    
    def get_dashboard_data(self, session_id: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Get comprehensive dashboard data for authenticated user."""
        # Validate session
        session = self.access_control.validate_session(session_id)
        if not session:
            raise PermissionError("Invalid session")
        
        # Check read permission
        if not self.access_control.check_permission(session_id, "read"):
            raise PermissionError("Insufficient permissions")
        
        # Get user preferences
        user_prefs = self.access_control.get_user_preferences(session["user_id"])
        
        # Check if cache is fresh
        if (datetime.now() - self.last_update).seconds < self.cache_ttl and self.dashboard_cache:
            dashboard_data = self.dashboard_cache.copy()
        else:
            self._update_dashboard_data()
            dashboard_data = self.dashboard_cache.copy()
        
        # Filter data based on user preferences and role
        filtered_data = self._filter_dashboard_data(dashboard_data, user_prefs, filters)
        
        # Add metadata
        filtered_data["metadata"] = {
            "last_update": self.last_update.isoformat(),
            "user_role": session["role"],
            "refresh_interval": user_prefs.refresh_interval if user_prefs else 30,
            "total_components": len(self.registered_components),
            "active_components": len([
                h for h in dashboard_data.get("health_scores", {}).values()
                if h.status != HealthStatus.UNKNOWN
            ])
        }
        
        return filtered_data
    
    def _filter_dashboard_data(self, 
                             data: Dict[str, Any], 
                             user_prefs: Optional[UserPreferences],
                             filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Filter dashboard data based on user preferences and filters."""
        filtered_data = data.copy()
        
        # Apply user visibility preferences
        if user_prefs and user_prefs.visible_components != ["all"]:
            visible_components = set(user_prefs.visible_components)
            
            # Filter health scores
            if "health_scores" in filtered_data:
                filtered_data["health_scores"] = {
                    k: v for k, v in filtered_data["health_scores"].items()
                    if k in visible_components
                }
            
            # Filter insights
            if "insights" in filtered_data:
                filtered_data["insights"] = [
                    insight for insight in filtered_data["insights"]
                    if any(comp in visible_components for comp in insight.affected_components)
                ]
        
        # Apply additional filters
        if filters:
            # Filter by component type
            if "component_type" in filters:
                component_type = ComponentType(filters["component_type"])
                if "health_scores" in filtered_data:
                    filtered_data["health_scores"] = {
                        k: v for k, v in filtered_data["health_scores"].items()
                        if v.component_type == component_type
                    }
            
            # Filter by health status
            if "health_status" in filters:
                health_status = HealthStatus(filters["health_status"])
                if "health_scores" in filtered_data:
                    filtered_data["health_scores"] = {
                        k: v for k, v in filtered_data["health_scores"].items()
                        if v.status == health_status
                    }
            
            # Filter alerts by severity
            if "alert_severity" in filters:
                alert_severity = AlertSeverity(filters["alert_severity"])
                if "alerts" in filtered_data:
                    filtered_data["alerts"] = [
                        alert for alert in filtered_data["alerts"]
                        if alert.severity == alert_severity
                    ]
        
        return filtered_data
    
    def get_component_details(self, session_id: str, component_id: str) -> Dict[str, Any]:
        """Get detailed information for a specific component."""
        # Validate session and permissions
        session = self.access_control.validate_session(session_id)
        if not session or not self.access_control.check_permission(session_id, "read"):
            raise PermissionError("Insufficient permissions")
        
        if component_id not in self.registered_components:
            raise ValueError(f"Component {component_id} not found")
        
        component_type = self.registered_components[component_id]
        
        # Get health score
        health_score = self.health_calculator.calculate_component_health(component_id, component_type)
        
        # Get component-specific data
        component_data = {
            "component_id": component_id,
            "component_type": component_type.value,
            "health_score": asdict(health_score),
            "detailed_metrics": {},
            "recent_alerts": [],
            "historical_trends": {}
        }
        
        # Add component-specific metrics
        if component_type == ComponentType.EDGE_FUNCTION:
            try:
                sla_data = self.sla_monitor.get_function_sla_status(component_id)
                component_data["detailed_metrics"]["sla"] = sla_data
            except Exception as e:
                logger.warning(f"Failed to get SLA data for {component_id}: {e}")
        
        elif component_type == ComponentType.AI_MODEL:
            try:
                drift_data = self.drift_monitor.get_drift_dashboard_data(component_id)
                component_data["detailed_metrics"]["drift"] = drift_data
            except Exception as e:
                logger.warning(f"Failed to get drift data for {component_id}: {e}")
        
        # Get recent alerts for this component
        with sqlite3.connect(self.dashboard_db.db_path) as conn:
            cursor = conn.execute("""
                SELECT title, description, severity, timestamp, category
                FROM dashboard_alerts 
                WHERE component_id = ? 
                ORDER BY timestamp DESC 
                LIMIT 10
            """, (component_id,))
            
            component_data["recent_alerts"] = [
                {
                    "title": row[0],
                    "description": row[1],
                    "severity": row[2],
                    "timestamp": row[3],
                    "category": row[4]
                }
                for row in cursor.fetchall()
            ]
        
        return component_data
    
    def acknowledge_alert(self, session_id: str, alert_id: str, notes: Optional[str] = None) -> bool:
        """Acknowledge an alert."""
        # Validate session and permissions
        session = self.access_control.validate_session(session_id)
        if not session or not self.access_control.check_permission(session_id, "alert_management"):
            raise PermissionError("Insufficient permissions")
        
        try:
            with sqlite3.connect(self.dashboard_db.db_path) as conn:
                conn.execute("""
                    UPDATE dashboard_alerts 
                    SET acknowledged = ?, resolution_notes = ?
                    WHERE id = ?
                """, (True, notes, alert_id))
                
                return conn.total_changes > 0
        except Exception as e:
            logger.error(f"Failed to acknowledge alert {alert_id}: {e}")
            return False
    
    def resolve_alert(self, session_id: str, alert_id: str, resolution_notes: str) -> bool:
        """Resolve an alert."""
        # Validate session and permissions
        session = self.access_control.validate_session(session_id)
        if not session or not self.access_control.check_permission(session_id, "alert_management"):
            raise PermissionError("Insufficient permissions")
        
        try:
            with sqlite3.connect(self.dashboard_db.db_path) as conn:
                conn.execute("""
                    UPDATE dashboard_alerts 
                    SET resolved = ?, acknowledged = ?, resolution_notes = ?
                    WHERE id = ?
                """, (True, True, resolution_notes, alert_id))
                
                return conn.total_changes > 0
        except Exception as e:
            logger.error(f"Failed to resolve alert {alert_id}: {e}")
            return False
    
    def get_system_overview(self, session_id: str) -> Dict[str, Any]:
        """Get high-level system overview."""
        # Validate session
        session = self.access_control.validate_session(session_id)
        if not session or not self.access_control.check_permission(session_id, "read"):
            raise PermissionError("Insufficient permissions")
        
        # Get dashboard data
        dashboard_data = self.get_dashboard_data(session_id)
        health_scores = dashboard_data.get("health_scores", {})
        alerts = dashboard_data.get("alerts", [])
        insights = dashboard_data.get("insights", [])
        
        # Calculate overview metrics
        total_components = len(health_scores)
        healthy_components = len([h for h in health_scores.values() if h.status == HealthStatus.HEALTHY])
        warning_components = len([h for h in health_scores.values() if h.status == HealthStatus.WARNING])
        critical_components = len([h for h in health_scores.values() if h.status == HealthStatus.CRITICAL])
        
        active_alerts = len([a for a in alerts if not a.resolved])
        critical_alerts = len([a for a in alerts if a.severity == AlertSeverity.CRITICAL and not a.resolved])
        
        # Calculate overall system health
        if health_scores:
            avg_health = statistics.mean(h.overall_score for h in health_scores.values())
            system_status = HealthStatus.HEALTHY if avg_health >= 0.8 else \
                           HealthStatus.WARNING if avg_health >= 0.6 else \
                           HealthStatus.CRITICAL
        else:
            avg_health = 0.0
            system_status = HealthStatus.UNKNOWN
        
        overview = {
            "system_health": {
                "overall_score": avg_health,
                "status": system_status.value,
                "total_components": total_components,
                "healthy_components": healthy_components,
                "warning_components": warning_components,
                "critical_components": critical_components
            },
            "alerts_summary": {
                "total_active": active_alerts,
                "critical": critical_alerts,
                "high": len([a for a in alerts if a.severity == AlertSeverity.ERROR and not a.resolved]),
                "medium": len([a for a in alerts if a.severity == AlertSeverity.WARNING and not a.resolved]),
                "low": len([a for a in alerts if a.severity == AlertSeverity.INFO and not a.resolved])
            },
            "insights_summary": {
                "total": len(insights),
                "critical": len([i for i in insights if i.severity == "critical"]),
                "high": len([i for i in insights if i.severity == "high"]),
                "medium": len([i for i in insights if i.severity == "medium"])
            },
            "top_issues": [
                {
                    "component": comp_id,
                    "issue": h.issues[0] if h.issues else "No specific issues",
                    "score": h.overall_score
                }
                for comp_id, h in sorted(health_scores.items(), key=lambda x: x[1].overall_score)[:5]
                if h.overall_score < 0.8
            ],
            "recent_activity": {
                "last_update": dashboard_data.get("metadata", {}).get("last_update"),
                "monitoring_active": self.enabled
            }
        }
        
        return overview

# Usage example and test functions
def test_dashboard():
    """Test the AI Operations Dashboard."""
    # Initialize monitoring components (mocked for testing)
    cost_tracker = AICostTracker("test_cost.db")
    drift_monitor = AIDriftMonitor("test_drift.db")
    resource_monitor = AIResourceMonitor()
    sla_monitor = EdgeFunctionSLAMonitor()
    
    # Initialize dashboard
    dashboard = AIOperationsDashboard(
        cost_tracker, drift_monitor, resource_monitor, sla_monitor,
        "test_dashboard.db"
    )
    
    # Start dashboard
    dashboard.start_dashboard()
    
    # Create test session
    session_id = dashboard.access_control.create_session("test_user", DashboardRole.ADMIN)
    
    # Get dashboard data
    dashboard_data = dashboard.get_dashboard_data(session_id)
    print(f"Dashboard data keys: {list(dashboard_data.keys())}")
    
    # Get system overview
    overview = dashboard.get_system_overview(session_id)
    print(f"System health score: {overview['system_health']['overall_score']:.2f}")
    
    # Get component details
    if dashboard.registered_components:
        first_component = list(dashboard.registered_components.keys())[0]
        details = dashboard.get_component_details(session_id, first_component)
        print(f"Component {first_component} health: {details['health_score']['overall_score']:.2f}")
    
    # Stop dashboard
    dashboard.stop_dashboard()
    
    return dashboard

if __name__ == "__main__":
    # Run test
    test_dashboard_instance = test_dashboard()
    print("AI Operations Dashboard test completed successfully!")