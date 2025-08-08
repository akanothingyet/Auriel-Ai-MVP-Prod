"""
Edge Function Latency Monitoring and SLA Tracking - Checkpoint 15.2.4
======================================================================

Implements comprehensive latency monitoring for all Edge Functions with SLA compliance
tracking, violation alerting, latency optimization recommendations, and SLA reporting
with performance guarantees.
"""

import asyncio
import logging
import time
import statistics
import json
from typing import Dict, Any, Optional, List, Tuple, Set, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import deque, defaultdict
import threading
import aiohttp
import requests
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class EdgeFunctionType(Enum):
    """Types of Edge Functions being monitored."""
    PREDICT_VIRAL_SCORE = "predict-viral-score"
    RECOGNIZE_PATTERNS = "recognize-patterns"
    MODERATE_CONTENT = "moderate-content"
    PROCESS_VIDEO = "process-video"
    ML_INFERENCE = "ml-inference"
    ADAPTIVE_LEARNING = "adaptive-learning"
    BATCH_PROCESS = "batch-process"
    AI_ANALYTICS = "ai-analytics"
    WEBHOOK_HANDLER = "webhook-handler"
    SCHEDULED_JOBS = "scheduled-jobs"
    MODEL_VERSIONING = "model-versioning"
    AI_MODEL_REGISTRY = "ai-model-registry"
    BATCH_INFERENCE = "batch-inference"


class SLAMetricType(Enum):
    """Types of SLA metrics being tracked."""
    RESPONSE_TIME = "response_time"
    AVAILABILITY = "availability"
    SUCCESS_RATE = "success_rate"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    UPTIME = "uptime"


class SLAViolationSeverity(Enum):
    """Severity levels for SLA violations."""
    INFO = "info"
    WARNING = "warning"
    MINOR = "minor"
    MAJOR = "major"
    CRITICAL = "critical"


class LatencyTier(Enum):
    """Latency performance tiers."""
    EXCELLENT = "excellent"    # < 500ms
    GOOD = "good"             # 500ms - 1s
    ACCEPTABLE = "acceptable"  # 1s - 2s
    POOR = "poor"             # 2s - 5s
    CRITICAL = "critical"     # > 5s


@dataclass
class SLATarget:
    """SLA target definition."""
    edge_function: EdgeFunctionType
    metric_type: SLAMetricType
    target_value: float
    warning_threshold: float
    critical_threshold: float
    measurement_window_minutes: int = 60
    unit: str = "ms"
    description: str = ""


@dataclass
class LatencyMeasurement:
    """Single latency measurement."""
    timestamp: datetime
    edge_function: EdgeFunctionType
    response_time_ms: float
    status_code: int
    success: bool
    error_message: Optional[str] = None
    request_size_bytes: Optional[int] = None
    response_size_bytes: Optional[int] = None
    user_agent: Optional[str] = None
    geographic_region: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SLAViolation:
    """SLA violation record."""
    violation_id: str
    timestamp: datetime
    edge_function: EdgeFunctionType
    metric_type: SLAMetricType
    severity: SLAViolationSeverity
    current_value: float
    target_value: float
    threshold_value: float
    duration_minutes: float
    impact_description: str
    remediation_steps: List[str] = field(default_factory=list)
    resolved: bool = False
    resolution_timestamp: Optional[datetime] = None
    resolution_notes: str = ""


@dataclass
class SLAPerformanceReport:
    """SLA performance report."""
    edge_function: EdgeFunctionType
    reporting_period_start: datetime
    reporting_period_end: datetime
    sla_compliance_percentage: float
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    max_response_time_ms: float
    availability_percentage: float
    uptime_minutes: float
    downtime_minutes: float
    violations: List[SLAViolation] = field(default_factory=list)
    performance_trend: str = "stable"  # improving, stable, degrading
    recommendations: List[str] = field(default_factory=list)


@dataclass
class HealthCheckResult:
    """Health check result for an Edge Function."""
    edge_function: EdgeFunctionType
    timestamp: datetime
    healthy: bool
    response_time_ms: float
    status_code: Optional[int] = None
    error_message: Optional[str] = None
    endpoint_url: str = ""


class LatencyAnalyzer:
    """Analyzes latency patterns and trends."""
    
    def analyze_latency_distribution(self, measurements: List[LatencyMeasurement]) -> Dict[str, Any]:
        """Analyze latency distribution and patterns."""
        if not measurements:
            return {}
        
        latencies = [m.response_time_ms for m in measurements]
        
        analysis = {
            "count": len(latencies),
            "mean": statistics.mean(latencies),
            "median": statistics.median(latencies),
            "std_dev": statistics.stdev(latencies) if len(latencies) > 1 else 0.0,
            "min": min(latencies),
            "max": max(latencies),
            "p50": statistics.median(latencies),
            "p95": self._percentile(latencies, 0.95),
            "p99": self._percentile(latencies, 0.99),
            "p99_9": self._percentile(latencies, 0.999)
        }
        
        # Latency tier distribution
        tier_counts = {tier.value: 0 for tier in LatencyTier}
        for latency in latencies:
            tier = self._classify_latency(latency)
            tier_counts[tier.value] += 1
        
        analysis["tier_distribution"] = tier_counts
        analysis["tier_percentages"] = {
            tier: (count / len(latencies)) * 100 
            for tier, count in tier_counts.items()
        }
        
        # Trend analysis
        if len(measurements) >= 10:
            analysis["trend"] = self._analyze_latency_trend(measurements)
        
        return analysis
    
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def _classify_latency(self, latency_ms: float) -> LatencyTier:
        """Classify latency into performance tier."""
        if latency_ms < 500:
            return LatencyTier.EXCELLENT
        elif latency_ms < 1000:
            return LatencyTier.GOOD
        elif latency_ms < 2000:
            return LatencyTier.ACCEPTABLE
        elif latency_ms < 5000:
            return LatencyTier.POOR
        else:
            return LatencyTier.CRITICAL
    
    def _analyze_latency_trend(self, measurements: List[LatencyMeasurement]) -> Dict[str, Any]:
        """Analyze latency trend over time."""
        if len(measurements) < 10:
            return {"direction": "insufficient_data"}
        
        # Sort by timestamp
        sorted_measurements = sorted(measurements, key=lambda x: x.timestamp)
        
        # Calculate moving averages
        window_size = min(10, len(sorted_measurements) // 2)
        recent_avg = statistics.mean([m.response_time_ms for m in sorted_measurements[-window_size:]])
        earlier_avg = statistics.mean([m.response_time_ms for m in sorted_measurements[:window_size]])
        
        change_percent = ((recent_avg - earlier_avg) / earlier_avg) * 100 if earlier_avg != 0 else 0
        
        # Determine trend direction
        if abs(change_percent) < 5:
            direction = "stable"
        elif change_percent > 5:
            direction = "degrading"
        else:
            direction = "improving"
        
        return {
            "direction": direction,
            "change_percent": change_percent,
            "recent_avg_ms": recent_avg,
            "earlier_avg_ms": earlier_avg,
            "data_points": len(sorted_measurements)
        }


class SLAComplianceTracker:
    """Tracks SLA compliance for Edge Functions."""
    
    def __init__(self):
        self.sla_targets: Dict[str, SLATarget] = {}
        self.violations: deque[SLAViolation] = deque(maxlen=10000)
        self.active_violations: Dict[str, SLAViolation] = {}
        self.compliance_history: Dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=1440))  # 24h at 1min intervals
        
        self._initialize_default_sla_targets()
    
    def _initialize_default_sla_targets(self):
        """Initialize default SLA targets for all Edge Functions."""
        
        # Standard SLA targets based on function type
        sla_configs = {
            EdgeFunctionType.PREDICT_VIRAL_SCORE: {
                "response_time": (2000, 2500, 5000),  # target, warning, critical in ms
                "availability": (99.5, 99.0, 95.0),   # percentages
                "success_rate": (99.0, 98.0, 95.0)
            },
            EdgeFunctionType.RECOGNIZE_PATTERNS: {
                "response_time": (3000, 4000, 8000),
                "availability": (99.0, 98.5, 95.0),
                "success_rate": (98.5, 97.0, 94.0)
            },
            EdgeFunctionType.MODERATE_CONTENT: {
                "response_time": (1000, 1500, 3000),  # Faster for safety-critical
                "availability": (99.9, 99.5, 99.0),
                "success_rate": (99.5, 99.0, 98.0)
            },
            EdgeFunctionType.PROCESS_VIDEO: {
                "response_time": (10000, 15000, 30000),  # Longer for heavy processing
                "availability": (99.0, 98.0, 95.0),
                "success_rate": (98.0, 96.0, 92.0)
            },
            EdgeFunctionType.ML_INFERENCE: {
                "response_time": (1500, 2000, 4000),
                "availability": (99.5, 99.0, 97.0),
                "success_rate": (99.0, 98.0, 95.0)
            }
        }
        
        # Create SLA targets
        for func_type, config in sla_configs.items():
            # Response time SLA
            rt_target, rt_warning, rt_critical = config["response_time"]
            self.register_sla_target(SLATarget(
                edge_function=func_type,
                metric_type=SLAMetricType.RESPONSE_TIME,
                target_value=rt_target,
                warning_threshold=rt_warning,
                critical_threshold=rt_critical,
                unit="ms",
                description=f"Response time SLA for {func_type.value}"
            ))
            
            # Availability SLA
            av_target, av_warning, av_critical = config["availability"]
            self.register_sla_target(SLATarget(
                edge_function=func_type,
                metric_type=SLAMetricType.AVAILABILITY,
                target_value=av_target,
                warning_threshold=av_warning,
                critical_threshold=av_critical,
                unit="%",
                description=f"Availability SLA for {func_type.value}"
            ))
            
            # Success rate SLA
            sr_target, sr_warning, sr_critical = config["success_rate"]
            self.register_sla_target(SLATarget(
                edge_function=func_type,
                metric_type=SLAMetricType.SUCCESS_RATE,
                target_value=sr_target,
                warning_threshold=sr_warning,
                critical_threshold=sr_critical,
                unit="%",
                description=f"Success rate SLA for {func_type.value}"
            ))
    
    def register_sla_target(self, target: SLATarget):
        """Register an SLA target."""
        key = f"{target.edge_function.value}:{target.metric_type.value}"
        self.sla_targets[key] = target
        logger.info(f"Registered SLA target: {key} = {target.target_value}{target.unit}")
    
    def check_sla_compliance(self, 
                           edge_function: EdgeFunctionType,
                           measurements: List[LatencyMeasurement],
                           window_minutes: int = 60) -> Dict[SLAMetricType, Dict[str, Any]]:
        """Check SLA compliance for an Edge Function."""
        compliance_results = {}
        
        if not measurements:
            return compliance_results
        
        # Filter measurements to time window
        cutoff_time = datetime.now() - timedelta(minutes=window_minutes)
        recent_measurements = [m for m in measurements if m.timestamp >= cutoff_time]
        
        if not recent_measurements:
            return compliance_results
        
        # Check response time SLA
        response_time_compliance = self._check_response_time_sla(edge_function, recent_measurements)
        if response_time_compliance:
            compliance_results[SLAMetricType.RESPONSE_TIME] = response_time_compliance
        
        # Check availability SLA
        availability_compliance = self._check_availability_sla(edge_function, recent_measurements)
        if availability_compliance:
            compliance_results[SLAMetricType.AVAILABILITY] = availability_compliance
        
        # Check success rate SLA
        success_rate_compliance = self._check_success_rate_sla(edge_function, recent_measurements)
        if success_rate_compliance:
            compliance_results[SLAMetricType.SUCCESS_RATE] = success_rate_compliance
        
        return compliance_results
    
    def _check_response_time_sla(self, 
                               edge_function: EdgeFunctionType,
                               measurements: List[LatencyMeasurement]) -> Optional[Dict[str, Any]]:
        """Check response time SLA compliance."""
        sla_key = f"{edge_function.value}:{SLAMetricType.RESPONSE_TIME.value}"
        sla_target = self.sla_targets.get(sla_key)
        
        if not sla_target:
            return None
        
        latencies = [m.response_time_ms for m in measurements]
        
        # Calculate metrics
        avg_latency = statistics.mean(latencies)
        p95_latency = self._percentile(latencies, 0.95)
        p99_latency = self._percentile(latencies, 0.99)
        
        # Check compliance (using P95 as primary metric)
        target_met = p95_latency <= sla_target.target_value
        warning_exceeded = p95_latency > sla_target.warning_threshold
        critical_exceeded = p95_latency > sla_target.critical_threshold
        
        # Determine compliance status
        if critical_exceeded:
            status = "critical_violation"
            severity = SLAViolationSeverity.CRITICAL
        elif warning_exceeded:
            status = "warning_violation"
            severity = SLAViolationSeverity.WARNING
        elif target_met:
            status = "compliant"
            severity = None
        else:
            status = "minor_violation"
            severity = SLAViolationSeverity.MINOR
        
        # Create violation if needed
        if severity:
            self._create_violation(edge_function, SLAMetricType.RESPONSE_TIME, 
                                 p95_latency, sla_target, severity)
        
        return {
            "status": status,
            "target_value": sla_target.target_value,
            "current_value": p95_latency,
            "avg_latency": avg_latency,
            "p95_latency": p95_latency,
            "p99_latency": p99_latency,
            "compliance_percentage": (len([l for l in latencies if l <= sla_target.target_value]) / len(latencies)) * 100,
            "measurements_count": len(measurements)
        }
    
    def _check_availability_sla(self,
                              edge_function: EdgeFunctionType,
                              measurements: List[LatencyMeasurement]) -> Optional[Dict[str, Any]]:
        """Check availability SLA compliance."""
        sla_key = f"{edge_function.value}:{SLAMetricType.AVAILABILITY.value}"
        sla_target = self.sla_targets.get(sla_key)
        
        if not sla_target:
            return None
        
        total_requests = len(measurements)
        successful_requests = len([m for m in measurements if m.success])
        availability_percentage = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
        
        # Check compliance
        target_met = availability_percentage >= sla_target.target_value
        warning_exceeded = availability_percentage < sla_target.warning_threshold
        critical_exceeded = availability_percentage < sla_target.critical_threshold
        
        # Determine status and severity
        if critical_exceeded:
            status = "critical_violation"
            severity = SLAViolationSeverity.CRITICAL
        elif warning_exceeded:
            status = "warning_violation"
            severity = SLAViolationSeverity.WARNING
        elif target_met:
            status = "compliant"
            severity = None
        else:
            status = "minor_violation"
            severity = SLAViolationSeverity.MINOR
        
        # Create violation if needed
        if severity:
            self._create_violation(edge_function, SLAMetricType.AVAILABILITY,
                                 availability_percentage, sla_target, severity)
        
        return {
            "status": status,
            "target_value": sla_target.target_value,
            "current_value": availability_percentage,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": total_requests - successful_requests,
            "measurements_count": len(measurements)
        }
    
    def _check_success_rate_sla(self,
                              edge_function: EdgeFunctionType,
                              measurements: List[LatencyMeasurement]) -> Optional[Dict[str, Any]]:
        """Check success rate SLA compliance."""
        sla_key = f"{edge_function.value}:{SLAMetricType.SUCCESS_RATE.value}"
        sla_target = self.sla_targets.get(sla_key)
        
        if not sla_target:
            return None
        
        total_requests = len(measurements)
        successful_requests = len([m for m in measurements if m.success and 200 <= m.status_code < 300])
        success_rate_percentage = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
        
        # Check compliance
        target_met = success_rate_percentage >= sla_target.target_value
        warning_exceeded = success_rate_percentage < sla_target.warning_threshold
        critical_exceeded = success_rate_percentage < sla_target.critical_threshold
        
        # Determine status and severity
        if critical_exceeded:
            status = "critical_violation"
            severity = SLAViolationSeverity.CRITICAL
        elif warning_exceeded:
            status = "warning_violation"
            severity = SLAViolationSeverity.WARNING
        elif target_met:
            status = "compliant"
            severity = None
        else:
            status = "minor_violation"
            severity = SLAViolationSeverity.MINOR
        
        # Create violation if needed
        if severity:
            self._create_violation(edge_function, SLAMetricType.SUCCESS_RATE,
                                 success_rate_percentage, sla_target, severity)
        
        return {
            "status": status,
            "target_value": sla_target.target_value,
            "current_value": success_rate_percentage,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "error_requests": total_requests - successful_requests,
            "measurements_count": len(measurements)
        }
    
    def _create_violation(self,
                        edge_function: EdgeFunctionType,
                        metric_type: SLAMetricType,
                        current_value: float,
                        sla_target: SLATarget,
                        severity: SLAViolationSeverity):
        """Create an SLA violation record."""
        violation_id = f"{edge_function.value}:{metric_type.value}:{int(time.time())}"
        
        # Check if we already have an active violation for this metric
        active_key = f"{edge_function.value}:{metric_type.value}"
        if active_key in self.active_violations:
            # Update existing violation
            existing_violation = self.active_violations[active_key]
            existing_violation.current_value = current_value
            existing_violation.severity = severity
            existing_violation.duration_minutes = (datetime.now() - existing_violation.timestamp).total_seconds() / 60
            return
        
        violation = SLAViolation(
            violation_id=violation_id,
            timestamp=datetime.now(),
            edge_function=edge_function,
            metric_type=metric_type,
            severity=severity,
            current_value=current_value,
            target_value=sla_target.target_value,
            threshold_value=sla_target.warning_threshold if severity == SLAViolationSeverity.WARNING else sla_target.critical_threshold,
            duration_minutes=0.0,
            impact_description=self._generate_impact_description(edge_function, metric_type, severity),
            remediation_steps=self._generate_remediation_steps(edge_function, metric_type, severity)
        )
        
        self.violations.append(violation)
        self.active_violations[active_key] = violation
        
        logger.warning(f"SLA violation detected: {violation_id} - {violation.impact_description}")
    
    def _generate_impact_description(self,
                                   edge_function: EdgeFunctionType,
                                   metric_type: SLAMetricType,
                                   severity: SLAViolationSeverity) -> str:
        """Generate impact description for violation."""
        impact_templates = {
            SLAMetricType.RESPONSE_TIME: {
                SLAViolationSeverity.WARNING: f"{edge_function.value} response times above warning threshold - user experience may be degraded",
                SLAViolationSeverity.CRITICAL: f"{edge_function.value} response times critically high - significant user impact expected"
            },
            SLAMetricType.AVAILABILITY: {
                SLAViolationSeverity.WARNING: f"{edge_function.value} availability below target - some requests may be failing",
                SLAViolationSeverity.CRITICAL: f"{edge_function.value} availability critically low - service disruption in progress"
            },
            SLAMetricType.SUCCESS_RATE: {
                SLAViolationSeverity.WARNING: f"{edge_function.value} success rate below target - increased error rate detected",
                SLAViolationSeverity.CRITICAL: f"{edge_function.value} success rate critically low - widespread failures occurring"
            }
        }
        
        return impact_templates.get(metric_type, {}).get(severity, f"SLA violation for {edge_function.value} {metric_type.value}")
    
    def _generate_remediation_steps(self,
                                  edge_function: EdgeFunctionType,
                                  metric_type: SLAMetricType,
                                  severity: SLAViolationSeverity) -> List[str]:
        """Generate remediation steps for violation."""
        remediation_map = {
            SLAMetricType.RESPONSE_TIME: [
                "Check system resource utilization (CPU, memory, GPU)",
                "Review recent deployments for performance regressions",
                "Scale up Edge Function instances if needed",
                "Optimize AI model inference pipeline",
                "Check for database or external service latency",
                "Enable caching if not already active"
            ],
            SLAMetricType.AVAILABILITY: [
                "Check Edge Function health and error logs",
                "Verify underlying infrastructure status",
                "Check for deployment or configuration issues",
                "Scale up redundancy and failover mechanisms",
                "Review network connectivity and DNS resolution"
            ],
            SLAMetricType.SUCCESS_RATE: [
                "Investigate error patterns in logs",
                "Check input validation and data quality",
                "Verify AI model integrity and version",
                "Review authentication and authorization issues",
                "Check for rate limiting or quota violations"
            ]
        }
        
        base_steps = remediation_map.get(metric_type, ["Investigate the issue and check system health"])
        
        if severity == SLAViolationSeverity.CRITICAL:
            base_steps.insert(0, "URGENT: Immediate attention required - consider emergency procedures")
        
        return base_steps
    
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile value."""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def resolve_violation(self, violation_id: str, resolution_notes: str = ""):
        """Mark a violation as resolved."""
        # Find and resolve the violation
        for violation in self.violations:
            if violation.violation_id == violation_id:
                violation.resolved = True
                violation.resolution_timestamp = datetime.now()
                violation.resolution_notes = resolution_notes
                
                # Remove from active violations
                active_key = f"{violation.edge_function.value}:{violation.metric_type.value}"
                if active_key in self.active_violations:
                    del self.active_violations[active_key]
                
                logger.info(f"SLA violation resolved: {violation_id}")
                break
    
    def get_active_violations(self) -> List[SLAViolation]:
        """Get all active violations."""
        return list(self.active_violations.values())
    
    def get_violation_history(self, hours: int = 24) -> List[SLAViolation]:
        """Get violation history for specified time period."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [v for v in self.violations if v.timestamp >= cutoff_time]


class EdgeFunctionHealthChecker:
    """Health checker for Edge Functions."""
    
    def __init__(self, base_url: str = "https://your-project.supabase.co/functions/v1"):
        self.base_url = base_url
        self.health_endpoints = self._initialize_health_endpoints()
        self.health_history: Dict[str, deque[HealthCheckResult]] = defaultdict(lambda: deque(maxlen=1440))  # 24h
    
    def _initialize_health_endpoints(self) -> Dict[EdgeFunctionType, str]:
        """Initialize health check endpoints for all Edge Functions."""
        return {
            EdgeFunctionType.PREDICT_VIRAL_SCORE: "/predict-viral-score",
            EdgeFunctionType.RECOGNIZE_PATTERNS: "/recognize-patterns",
            EdgeFunctionType.MODERATE_CONTENT: "/moderate-content",
            EdgeFunctionType.PROCESS_VIDEO: "/process-video",
            EdgeFunctionType.ML_INFERENCE: "/ml-inference",
            EdgeFunctionType.ADAPTIVE_LEARNING: "/adaptive-learning",
            EdgeFunctionType.BATCH_PROCESS: "/batch-process",
            EdgeFunctionType.AI_ANALYTICS: "/ai-analytics",
            EdgeFunctionType.WEBHOOK_HANDLER: "/webhook-handler",
            EdgeFunctionType.SCHEDULED_JOBS: "/scheduled-jobs",
            EdgeFunctionType.MODEL_VERSIONING: "/model-versioning",
            EdgeFunctionType.AI_MODEL_REGISTRY: "/ai-model-registry",
            EdgeFunctionType.BATCH_INFERENCE: "/batch-inference"
        }
    
    async def check_health(self, edge_function: EdgeFunctionType) -> HealthCheckResult:
        """Perform health check for a specific Edge Function."""
        endpoint = self.health_endpoints.get(edge_function)
        if not endpoint:
            return HealthCheckResult(
                edge_function=edge_function,
                timestamp=datetime.now(),
                healthy=False,
                response_time_ms=0,
                error_message="No health endpoint configured"
            )
        
        url = urljoin(self.base_url, endpoint)
        start_time = time.time()
        
        try:
            # Create a simple health check payload
            health_payload = {
                "health_check": True,
                "timestamp": datetime.now().isoformat()
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                async with session.post(url, json=health_payload) as response:
                    response_time_ms = (time.time() - start_time) * 1000
                    
                    healthy = 200 <= response.status < 300
                    error_message = None if healthy else f"HTTP {response.status}"
                    
                    result = HealthCheckResult(
                        edge_function=edge_function,
                        timestamp=datetime.now(),
                        healthy=healthy,
                        response_time_ms=response_time_ms,
                        status_code=response.status,
                        error_message=error_message,
                        endpoint_url=url
                    )
                    
                    # Store in history
                    self.health_history[edge_function.value].append(result)
                    
                    return result
        
        except asyncio.TimeoutError:
            response_time_ms = (time.time() - start_time) * 1000
            result = HealthCheckResult(
                edge_function=edge_function,
                timestamp=datetime.now(),
                healthy=False,
                response_time_ms=response_time_ms,
                error_message="Request timeout",
                endpoint_url=url
            )
            self.health_history[edge_function.value].append(result)
            return result
        
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            result = HealthCheckResult(
                edge_function=edge_function,
                timestamp=datetime.now(),
                healthy=False,
                response_time_ms=response_time_ms,
                error_message=str(e),
                endpoint_url=url
            )
            self.health_history[edge_function.value].append(result)
            return result
    
    async def check_all_functions(self) -> Dict[EdgeFunctionType, HealthCheckResult]:
        """Check health of all Edge Functions."""
        results = {}
        
        tasks = []
        for edge_function in EdgeFunctionType:
            tasks.append(self.check_health(edge_function))
        
        health_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, edge_function in enumerate(EdgeFunctionType):
            result = health_results[i]
            if isinstance(result, Exception):
                result = HealthCheckResult(
                    edge_function=edge_function,
                    timestamp=datetime.now(),
                    healthy=False,
                    response_time_ms=0,
                    error_message=str(result)
                )
            results[edge_function] = result
        
        return results
    
    def get_health_history(self, edge_function: EdgeFunctionType, hours: int = 24) -> List[HealthCheckResult]:
        """Get health check history for an Edge Function."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [
            result for result in self.health_history[edge_function.value]
            if result.timestamp >= cutoff_time
        ]


class EdgeFunctionSLAMonitor:
    """Comprehensive Edge Function latency monitoring and SLA tracking system."""
    
    def __init__(self, base_url: str = "https://your-project.supabase.co/functions/v1"):
        self.latency_analyzer = LatencyAnalyzer()
        self.sla_tracker = SLAComplianceTracker()
        self.health_checker = EdgeFunctionHealthChecker(base_url)
        
        # Data storage
        self.latency_measurements: Dict[str, deque[LatencyMeasurement]] = defaultdict(lambda: deque(maxlen=10000))
        self.performance_reports: Dict[str, deque[SLAPerformanceReport]] = defaultdict(lambda: deque(maxlen=744))  # 31 days
        
        # Monitoring state
        self.monitoring_active = False
        self.monitor_task = None
        self.alert_callbacks: List[Callable[[SLAViolation], None]] = []
        
        logger.info("Edge Function SLA Monitor initialized")
    
    async def start_monitoring(self, health_check_interval_minutes: int = 5):
        """Start SLA monitoring."""
        self.monitoring_active = True
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    await self._perform_monitoring_cycle()
                    await asyncio.sleep(health_check_interval_minutes * 60)
                except Exception as e:
                    logger.error(f"Error in SLA monitoring cycle: {e}")
                    await asyncio.sleep(health_check_interval_minutes * 60)
        
        self.monitor_task = asyncio.create_task(monitor_loop())
        logger.info("Started Edge Function SLA monitoring")
    
    def stop_monitoring(self):
        """Stop SLA monitoring."""
        self.monitoring_active = False
        if self.monitor_task:
            self.monitor_task.cancel()
        logger.info("Stopped Edge Function SLA monitoring")
    
    def record_latency_measurement(self, measurement: LatencyMeasurement):
        """Record a latency measurement."""
        key = measurement.edge_function.value
        self.latency_measurements[key].append(measurement)
        
        # Log significant latencies
        if measurement.response_time_ms > 5000:  # > 5 seconds
            logger.warning(f"High latency detected: {measurement.edge_function.value} took {measurement.response_time_ms:.0f}ms")
    
    async def _perform_monitoring_cycle(self):
        """Perform one complete monitoring cycle."""
        # Health checks
        health_results = await self.health_checker.check_all_functions()
        
        # Convert health checks to latency measurements
        for edge_function, health_result in health_results.items():
            measurement = LatencyMeasurement(
                timestamp=health_result.timestamp,
                edge_function=edge_function,
                response_time_ms=health_result.response_time_ms,
                status_code=health_result.status_code or 0,
                success=health_result.healthy,
                error_message=health_result.error_message
            )
            self.record_latency_measurement(measurement)
        
        # Check SLA compliance
        for edge_function in EdgeFunctionType:
            await self._check_function_sla_compliance(edge_function)
    
    async def _check_function_sla_compliance(self, edge_function: EdgeFunctionType):
        """Check SLA compliance for a specific Edge Function."""
        measurements = list(self.latency_measurements[edge_function.value])
        
        if not measurements:
            return
        
        # Check compliance
        compliance_results = self.sla_tracker.check_sla_compliance(edge_function, measurements)
        
        # Log violations
        for metric_type, compliance_data in compliance_results.items():
            if compliance_data["status"] != "compliant":
                logger.warning(f"SLA compliance issue: {edge_function.value} {metric_type.value} - {compliance_data['status']}")
    
    def get_sla_performance_report(self,
                                 edge_function: EdgeFunctionType,
                                 hours: int = 24) -> SLAPerformanceReport:
        """Generate SLA performance report for an Edge Function."""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # Get measurements for time period
        all_measurements = list(self.latency_measurements[edge_function.value])
        period_measurements = [m for m in all_measurements if start_time <= m.timestamp <= end_time]
        
        if not period_measurements:
            return SLAPerformanceReport(
                edge_function=edge_function,
                reporting_period_start=start_time,
                reporting_period_end=end_time,
                sla_compliance_percentage=0.0,
                total_requests=0,
                successful_requests=0,
                failed_requests=0,
                average_response_time_ms=0.0,
                p95_response_time_ms=0.0,
                p99_response_time_ms=0.0,
                max_response_time_ms=0.0,
                availability_percentage=0.0,
                uptime_minutes=0.0,
                downtime_minutes=hours * 60
            )
        
        # Calculate metrics
        total_requests = len(period_measurements)
        successful_requests = len([m for m in period_measurements if m.success])
        failed_requests = total_requests - successful_requests
        
        latencies = [m.response_time_ms for m in period_measurements]
        average_response_time = statistics.mean(latencies)
        p95_response_time = self.latency_analyzer._percentile(latencies, 0.95)
        p99_response_time = self.latency_analyzer._percentile(latencies, 0.99)
        max_response_time = max(latencies)
        
        availability_percentage = (successful_requests / total_requests) * 100
        uptime_minutes = (successful_requests / total_requests) * hours * 60
        downtime_minutes = hours * 60 - uptime_minutes
        
        # Get SLA compliance
        compliance_results = self.sla_tracker.check_sla_compliance(edge_function, period_measurements, window_minutes=hours*60)
        
        # Calculate overall SLA compliance
        sla_compliance_scores = []
        for metric_type, compliance_data in compliance_results.items():
            if compliance_data["status"] == "compliant":
                sla_compliance_scores.append(100.0)
            else:
                # Calculate partial compliance based on how close to target
                current = compliance_data["current_value"]
                target = compliance_data["target_value"]
                
                if metric_type == SLAMetricType.RESPONSE_TIME:
                    # Lower is better for response time
                    compliance_score = max(0, 100 - ((current - target) / target * 100))
                else:
                    # Higher is better for availability/success rate
                    compliance_score = (current / target * 100) if target > 0 else 0
                
                sla_compliance_scores.append(max(0, min(100, compliance_score)))
        
        overall_sla_compliance = statistics.mean(sla_compliance_scores) if sla_compliance_scores else 0.0
        
        # Get violations
        violations = self.sla_tracker.get_violation_history(hours)
        function_violations = [v for v in violations if v.edge_function == edge_function]
        
        # Analyze performance trend
        trend_analysis = self.latency_analyzer.analyze_latency_distribution(period_measurements)
        performance_trend = trend_analysis.get("trend", {}).get("direction", "stable")
        
        # Generate recommendations
        recommendations = self._generate_performance_recommendations(
            edge_function, compliance_results, trend_analysis, function_violations
        )
        
        return SLAPerformanceReport(
            edge_function=edge_function,
            reporting_period_start=start_time,
            reporting_period_end=end_time,
            sla_compliance_percentage=overall_sla_compliance,
            total_requests=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            average_response_time_ms=average_response_time,
            p95_response_time_ms=p95_response_time,
            p99_response_time_ms=p99_response_time,
            max_response_time_ms=max_response_time,
            availability_percentage=availability_percentage,
            uptime_minutes=uptime_minutes,
            downtime_minutes=downtime_minutes,
            violations=function_violations,
            performance_trend=performance_trend,
            recommendations=recommendations
        )
    
    def _generate_performance_recommendations(self,
                                            edge_function: EdgeFunctionType,
                                            compliance_results: Dict[SLAMetricType, Dict[str, Any]],
                                            trend_analysis: Dict[str, Any],
                                            violations: List[SLAViolation]) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []
        
        # Response time recommendations
        rt_compliance = compliance_results.get(SLAMetricType.RESPONSE_TIME)
        if rt_compliance and rt_compliance["status"] != "compliant":
            recommendations.append(f"Optimize response time for {edge_function.value} - currently {rt_compliance['current_value']:.0f}ms")
            
            if rt_compliance["p99_latency"] > rt_compliance["current_value"] * 2:
                recommendations.append("High tail latency detected - investigate outliers and optimize worst-case performance")
        
        # Availability recommendations
        av_compliance = compliance_results.get(SLAMetricType.AVAILABILITY)
        if av_compliance and av_compliance["status"] != "compliant":
            recommendations.append(f"Improve availability for {edge_function.value} - currently {av_compliance['current_value']:.1f}%")
            
            if av_compliance["failed_requests"] > 10:
                recommendations.append("High failure rate detected - review error logs and implement retry mechanisms")
        
        # Trend-based recommendations
        if trend_analysis.get("trend", {}).get("direction") == "degrading":
            recommendations.append("Performance degradation trend detected - proactive optimization recommended")
        
        # Violation-based recommendations
        critical_violations = [v for v in violations if v.severity == SLAViolationSeverity.CRITICAL]
        if critical_violations:
            recommendations.append("Critical SLA violations detected - immediate action required")
        
        # Tier-based recommendations
        tier_dist = trend_analysis.get("tier_percentages", {})
        if tier_dist.get(LatencyTier.CRITICAL.value, 0) > 5:  # > 5% critical latency
            recommendations.append("High percentage of critical latency requests - scale resources or optimize algorithms")
        
        return recommendations[:5]  # Limit to top 5 recommendations
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive SLA dashboard data."""
        dashboard_data = {
            "overall_status": self._calculate_overall_sla_status(),
            "edge_functions": {},
            "active_violations": len(self.sla_tracker.get_active_violations()),
            "total_functions_monitored": len(EdgeFunctionType),
            "last_updated": datetime.now().isoformat()
        }
        
        # Get data for each Edge Function
        for edge_function in EdgeFunctionType:
            report = self.get_sla_performance_report(edge_function, hours=1)  # Last hour
            
            dashboard_data["edge_functions"][edge_function.value] = {
                "sla_compliance": report.sla_compliance_percentage,
                "availability": report.availability_percentage,
                "avg_response_time": report.average_response_time_ms,
                "p95_response_time": report.p95_response_time_ms,
                "total_requests": report.total_requests,
                "failed_requests": report.failed_requests,
                "performance_trend": report.performance_trend,
                "violations_count": len(report.violations),
                "health_status": self._determine_function_health_status(report)
            }
        
        return dashboard_data
    
    def _calculate_overall_sla_status(self) -> str:
        """Calculate overall SLA status across all Edge Functions."""
        active_violations = self.sla_tracker.get_active_violations()
        
        critical_violations = [v for v in active_violations if v.severity == SLAViolationSeverity.CRITICAL]
        if critical_violations:
            return "critical"
        
        major_violations = [v for v in active_violations if v.severity == SLAViolationSeverity.MAJOR]
        if major_violations:
            return "degraded"
        
        warning_violations = [v for v in active_violations if v.severity == SLAViolationSeverity.WARNING]
        if warning_violations:
            return "warning"
        
        return "healthy"
    
    def _determine_function_health_status(self, report: SLAPerformanceReport) -> str:
        """Determine health status for a specific function."""
        if report.sla_compliance_percentage < 95:
            return "critical"
        elif report.sla_compliance_percentage < 98:
            return "warning"
        elif report.availability_percentage < 99:
            return "warning"
        elif report.p95_response_time_ms > 5000:
            return "warning"
        else:
            return "healthy"
    
    def register_violation_callback(self, callback: Callable[[SLAViolation], None]):
        """Register callback for SLA violations."""
        self.alert_callbacks.append(callback)
    
    def get_latency_analysis(self, edge_function: EdgeFunctionType, hours: int = 24) -> Dict[str, Any]:
        """Get detailed latency analysis for an Edge Function."""
        measurements = list(self.latency_measurements[edge_function.value])
        
        # Filter by time window
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_measurements = [m for m in measurements if m.timestamp >= cutoff_time]
        
        if not recent_measurements:
            return {}
        
        return self.latency_analyzer.analyze_latency_distribution(recent_measurements)


# Global Edge Function SLA monitor
global_edge_function_sla_monitor = EdgeFunctionSLAMonitor()