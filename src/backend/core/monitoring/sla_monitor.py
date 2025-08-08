#!/usr/bin/env python3
"""
Auriel AI SLA Monitoring System
Comprehensive SLA tracking, compliance monitoring, and breach detection
"""

import asyncio
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import aiohttp
import redis.asyncio as redis

logger = logging.getLogger(__name__)

class SLAStatus(Enum):
    """SLA compliance status"""
    COMPLIANT = "compliant"
    WARNING = "warning"
    BREACH = "breach"
    CRITICAL = "critical"

class SLAMetricType(Enum):
    """Types of SLA metrics"""
    AVAILABILITY = "availability"
    RESPONSE_TIME = "response_time"
    ERROR_RATE = "error_rate"
    THROUGHPUT = "throughput"
    UPTIME = "uptime"

@dataclass
class SLATarget:
    """SLA target definition"""
    name: str
    metric_type: SLAMetricType
    target_value: float
    comparison: str  # 'gte', 'lte', 'eq'
    measurement_window: str  # '1h', '24h', '7d', '30d'
    warning_threshold: float  # Percentage of target that triggers warning
    critical_threshold: float  # Percentage of target that triggers critical
    description: str

@dataclass
class SLAMeasurement:
    """SLA measurement result"""
    timestamp: datetime
    sla_name: str
    measured_value: float
    target_value: float
    compliance_percentage: float
    status: SLAStatus
    measurement_window: str
    breach_duration: Optional[int]  # Minutes of breach
    
@dataclass
class SLABreachAlert:
    """SLA breach alert"""
    timestamp: datetime
    sla_name: str
    severity: str
    measured_value: float
    target_value: float
    breach_percentage: float
    duration_minutes: int
    description: str
    impact_assessment: str
    recommended_actions: List[str]

@dataclass
class SLAReport:
    """Comprehensive SLA report"""
    report_period: str
    generated_at: datetime
    overall_compliance: float
    sla_measurements: Dict[str, SLAMeasurement]
    breach_summary: Dict[str, int]
    compliance_trends: Dict[str, List[float]]
    improvement_recommendations: List[str]

class SLAMonitor:
    """Advanced SLA monitoring and compliance tracking system"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.prometheus_url = prometheus_url
        self.redis_client: Optional[redis.Redis] = None
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Define Auriel AI SLA targets
        self.sla_targets = {
            "system_availability": SLATarget(
                name="system_availability",
                metric_type=SLAMetricType.AVAILABILITY,
                target_value=99.9,  # 99.9% availability
                comparison="gte",
                measurement_window="24h",
                warning_threshold=99.5,  # Warning at 99.5%
                critical_threshold=99.0,  # Critical at 99.0%
                description="Overall system availability SLA"
            ),
            "api_response_time": SLATarget(
                name="api_response_time",
                metric_type=SLAMetricType.RESPONSE_TIME,
                target_value=2.0,  # 2 seconds max response time (95th percentile)
                comparison="lte",
                measurement_window="1h",
                warning_threshold=1.5,  # Warning at 1.5s
                critical_threshold=3.0,  # Critical at 3s
                description="API response time SLA (95th percentile)"
            ),
            "error_rate": SLATarget(
                name="error_rate",
                metric_type=SLAMetricType.ERROR_RATE,
                target_value=1.0,  # Max 1% error rate
                comparison="lte",
                measurement_window="1h",
                warning_threshold=0.5,  # Warning at 0.5%
                critical_threshold=2.0,  # Critical at 2%
                description="Application error rate SLA"
            ),
            "video_processing_sla": SLATarget(
                name="video_processing_sla",
                metric_type=SLAMetricType.THROUGHPUT,
                target_value=100.0,  # Min 100 videos/hour processing rate
                comparison="gte",
                measurement_window="1h",
                warning_threshold=80.0,  # Warning at 80/hour
                critical_threshold=50.0,  # Critical at 50/hour
                description="Video processing throughput SLA"
            ),
            "database_availability": SLATarget(
                name="database_availability",
                metric_type=SLAMetricType.UPTIME,
                target_value=99.95,  # 99.95% database uptime
                comparison="gte",
                measurement_window="24h",
                warning_threshold=99.9,
                critical_threshold=99.5,
                description="Database uptime SLA"
            ),
            "ml_inference_response": SLATarget(
                name="ml_inference_response",
                metric_type=SLAMetricType.RESPONSE_TIME,
                target_value=5.0,  # Max 5 seconds for ML inference
                comparison="lte",
                measurement_window="1h",
                warning_threshold=3.0,
                critical_threshold=8.0,
                description="ML inference response time SLA"
            )
        }
        
        # SLA breach tracking
        self.breach_history: Dict[str, List[SLABreachAlert]] = {}
        self.compliance_history: Dict[str, List[Tuple[datetime, float]]] = {}
    
    async def initialize(self):
        """Initialize the SLA monitor"""
        try:
            self.redis_client = redis.Redis(
                host='redis-node-1',
                port=6379,
                decode_responses=True
            )
            await self.redis_client.ping()
            
            self.session = aiohttp.ClientSession()
            
            # Initialize breach tracking
            for sla_name in self.sla_targets.keys():
                self.breach_history[sla_name] = []
                self.compliance_history[sla_name] = []
            
            logger.info("SLA monitor initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize SLA monitor: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()
        if self.redis_client:
            await self.redis_client.close()
    
    async def query_prometheus(self, query: str) -> Optional[float]:
        """Query Prometheus for a single metric value"""
        if not self.session:
            raise RuntimeError("Session not initialized")
        
        try:
            async with self.session.get(
                f"{self.prometheus_url}/api/v1/query",
                params={"query": query}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "success" and data["data"]["result"]:
                        return float(data["data"]["result"][0]["value"][1])
                    else:
                        return None
                else:
                    logger.error(f"Prometheus query failed: {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}")
            return None
    
    async def query_prometheus_range(self, query: str, hours: int) -> List[Tuple[datetime, float]]:
        """Query Prometheus for time series data"""
        if not self.session:
            raise RuntimeError("Session not initialized")
        
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        try:
            async with self.session.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params={
                    "query": query,
                    "start": start_time.timestamp(),
                    "end": end_time.timestamp(),
                    "step": "5m"
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "success" and data["data"]["result"]:
                        values = data["data"]["result"][0]["values"]
                        return [(datetime.fromtimestamp(float(ts)), float(value)) 
                               for ts, value in values]
                    else:
                        return []
                else:
                    logger.error(f"Prometheus range query failed: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error querying Prometheus range: {e}")
            return []
    
    def get_prometheus_query_for_sla(self, sla_target: SLATarget) -> str:
        """Get the appropriate Prometheus query for an SLA target"""
        queries = {
            "system_availability": "availability:critical_services:up",
            "api_response_time": "nginx:response_time:p95",
            "error_rate": "error:error_ratio:5m * 100",  # Convert to percentage
            "video_processing_sla": "auriel:video_processing_rate:5m * 60",  # Convert to per hour
            "database_availability": "up{job=\"postgres\"}",
            "ml_inference_response": "auriel:ml_inference_latency:p95"
        }
        
        return queries.get(sla_target.name, "up")
    
    def calculate_compliance_percentage(self, measured_value: float, target: SLATarget) -> float:
        """Calculate compliance percentage for an SLA measurement"""
        if target.comparison == "gte":
            # Higher is better (availability, throughput)
            if measured_value >= target.target_value:
                return 100.0
            else:
                return (measured_value / target.target_value) * 100.0
        
        elif target.comparison == "lte":
            # Lower is better (response time, error rate)
            if measured_value <= target.target_value:
                return 100.0
            else:
                # Calculate how much over the target we are
                excess = measured_value - target.target_value
                return max(0.0, 100.0 - (excess / target.target_value) * 100.0)
        
        elif target.comparison == "eq":
            # Exact match
            tolerance = target.target_value * 0.05  # 5% tolerance
            if abs(measured_value - target.target_value) <= tolerance:
                return 100.0
            else:
                deviation = abs(measured_value - target.target_value)
                return max(0.0, 100.0 - (deviation / target.target_value) * 100.0)
        
        return 0.0
    
    def determine_sla_status(self, compliance_percentage: float, target: SLATarget) -> SLAStatus:
        """Determine SLA status based on compliance percentage"""
        if target.comparison == "gte":
            # For availability/throughput metrics
            if compliance_percentage >= 100.0:
                return SLAStatus.COMPLIANT
            elif compliance_percentage >= (target.warning_threshold / target.target_value) * 100:
                return SLAStatus.WARNING
            elif compliance_percentage >= (target.critical_threshold / target.target_value) * 100:
                return SLAStatus.BREACH
            else:
                return SLAStatus.CRITICAL
        
        elif target.comparison == "lte":
            # For response time/error rate metrics
            target_compliance = (target.target_value - target.warning_threshold) / target.target_value * 100
            critical_compliance = (target.target_value - target.critical_threshold) / target.target_value * 100
            
            if compliance_percentage >= 100.0:
                return SLAStatus.COMPLIANT
            elif compliance_percentage >= target_compliance:
                return SLAStatus.WARNING
            elif compliance_percentage >= critical_compliance:
                return SLAStatus.BREACH
            else:
                return SLAStatus.CRITICAL
        
        return SLAStatus.BREACH
    
    def parse_measurement_window(self, window: str) -> int:
        """Parse measurement window string to hours"""
        if window.endswith('h'):
            return int(window[:-1])
        elif window.endswith('d'):
            return int(window[:-1]) * 24
        elif window.endswith('m'):
            return int(window[:-1]) // 60
        else:
            return 1  # Default to 1 hour
    
    async def measure_sla_compliance(self, sla_name: str) -> Optional[SLAMeasurement]:
        """Measure compliance for a specific SLA"""
        if sla_name not in self.sla_targets:
            logger.error(f"Unknown SLA: {sla_name}")
            return None
        
        target = self.sla_targets[sla_name]
        query = self.get_prometheus_query_for_sla(target)
        
        # Get measurement window in hours
        window_hours = self.parse_measurement_window(target.measurement_window)
        
        try:
            if window_hours <= 1:
                # For short windows, use instant query
                measured_value = await self.query_prometheus(query)
            else:
                # For longer windows, use range query and calculate average
                time_series = await self.query_prometheus_range(query, window_hours)
                if time_series:
                    values = [value for _, value in time_series]
                    if target.metric_type == SLAMetricType.AVAILABILITY:
                        # For availability, calculate uptime percentage
                        measured_value = (sum(1 for v in values if v >= 0.5) / len(values)) * 100
                    else:
                        # For other metrics, use average
                        measured_value = sum(values) / len(values)
                else:
                    measured_value = None
            
            if measured_value is None:
                logger.warning(f"No data available for SLA: {sla_name}")
                return None
            
            # Calculate compliance
            compliance_percentage = self.calculate_compliance_percentage(measured_value, target)
            status = self.determine_sla_status(compliance_percentage, target)
            
            # Calculate breach duration if applicable
            breach_duration = None
            if status in [SLAStatus.BREACH, SLAStatus.CRITICAL]:
                breach_duration = await self.calculate_breach_duration(sla_name, target)
            
            measurement = SLAMeasurement(
                timestamp=datetime.now(),
                sla_name=sla_name,
                measured_value=measured_value,
                target_value=target.target_value,
                compliance_percentage=compliance_percentage,
                status=status,
                measurement_window=target.measurement_window,
                breach_duration=breach_duration
            )
            
            # Store compliance history
            self.compliance_history[sla_name].append((datetime.now(), compliance_percentage))
            
            # Keep only last 7 days of history
            cutoff_time = datetime.now() - timedelta(days=7)
            self.compliance_history[sla_name] = [
                (ts, val) for ts, val in self.compliance_history[sla_name] 
                if ts >= cutoff_time
            ]
            
            return measurement
        
        except Exception as e:
            logger.error(f"Error measuring SLA compliance for {sla_name}: {e}")
            return None
    
    async def calculate_breach_duration(self, sla_name: str, target: SLATarget) -> int:
        """Calculate how long an SLA has been in breach (in minutes)"""
        try:
            query = self.get_prometheus_query_for_sla(target)
            
            # Look back up to 24 hours to find when breach started
            time_series = await self.query_prometheus_range(query, 24)
            
            if not time_series:
                return 0
            
            breach_start = None
            current_time = datetime.now()
            
            # Find the start of the current breach period
            for timestamp, value in reversed(time_series):
                compliance = self.calculate_compliance_percentage(value, target)
                status = self.determine_sla_status(compliance, target)
                
                if status in [SLAStatus.BREACH, SLAStatus.CRITICAL]:
                    breach_start = timestamp
                else:
                    break
            
            if breach_start:
                return int((current_time - breach_start).total_seconds() / 60)
            else:
                return 0
        
        except Exception as e:
            logger.error(f"Error calculating breach duration for {sla_name}: {e}")
            return 0
    
    async def check_all_slas(self) -> Dict[str, SLAMeasurement]:
        """Check compliance for all SLAs"""
        measurements = {}
        
        # Check all SLAs in parallel
        tasks = []
        for sla_name in self.sla_targets.keys():
            task = self.measure_sla_compliance(sla_name)
            tasks.append((sla_name, task))
        
        # Wait for all measurements
        for sla_name, task in tasks:
            try:
                measurement = await task
                if measurement:
                    measurements[sla_name] = measurement
                    
                    # Generate alerts for breaches
                    if measurement.status in [SLAStatus.BREACH, SLAStatus.CRITICAL]:
                        alert = await self.generate_breach_alert(measurement)
                        if alert:
                            self.breach_history[sla_name].append(alert)
                            await self.send_breach_notification(alert)
            
            except Exception as e:
                logger.error(f"Error checking SLA {sla_name}: {e}")
        
        return measurements
    
    async def generate_breach_alert(self, measurement: SLAMeasurement) -> Optional[SLABreachAlert]:
        """Generate a breach alert for an SLA measurement"""
        try:
            target = self.sla_targets[measurement.sla_name]
            
            # Determine severity
            if measurement.status == SLAStatus.CRITICAL:
                severity = "critical"
            elif measurement.status == SLAStatus.BREACH:
                severity = "high"
            else:
                severity = "medium"
            
            # Calculate breach percentage
            breach_percentage = 100.0 - measurement.compliance_percentage
            
            # Generate impact assessment
            impact_assessment = self.assess_breach_impact(measurement.sla_name, measurement.status)
            
            # Generate recommended actions
            recommended_actions = self.generate_breach_recommendations(measurement.sla_name, measurement.status)
            
            alert = SLABreachAlert(
                timestamp=measurement.timestamp,
                sla_name=measurement.sla_name,
                severity=severity,
                measured_value=measurement.measured_value,
                target_value=measurement.target_value,
                breach_percentage=breach_percentage,
                duration_minutes=measurement.breach_duration or 0,
                description=f"SLA breach detected: {target.description}",
                impact_assessment=impact_assessment,
                recommended_actions=recommended_actions
            )
            
            return alert
        
        except Exception as e:
            logger.error(f"Error generating breach alert: {e}")
            return None
    
    def assess_breach_impact(self, sla_name: str, status: SLAStatus) -> str:
        """Assess the impact of an SLA breach"""
        impact_map = {
            "system_availability": {
                SLAStatus.BREACH: "Service degradation affecting user experience",
                SLAStatus.CRITICAL: "Severe service disruption with significant user impact"
            },
            "api_response_time": {
                SLAStatus.BREACH: "Slow API responses affecting user experience",
                SLAStatus.CRITICAL: "Unacceptable API response times causing user frustration"
            },
            "error_rate": {
                SLAStatus.BREACH: "Elevated error rate impacting service reliability",
                SLAStatus.CRITICAL: "High error rate causing service instability"
            },
            "video_processing_sla": {
                SLAStatus.BREACH: "Reduced video processing throughput affecting workflow",
                SLAStatus.CRITICAL: "Severely limited video processing capability"
            },
            "database_availability": {
                SLAStatus.BREACH: "Database connectivity issues affecting operations",
                SLAStatus.CRITICAL: "Database unavailability causing service outage"
            },
            "ml_inference_response": {
                SLAStatus.BREACH: "Slow ML inference affecting real-time features",
                SLAStatus.CRITICAL: "Unacceptable ML response times causing feature failures"
            }
        }
        
        return impact_map.get(sla_name, {}).get(status, "Unknown impact")
    
    def generate_breach_recommendations(self, sla_name: str, status: SLAStatus) -> List[str]:
        """Generate recommended actions for SLA breaches"""
        recommendations_map = {
            "system_availability": [
                "Check service health and restart failed components",
                "Verify infrastructure resources and scale if needed",
                "Review recent deployments for potential issues",
                "Monitor error logs for root cause analysis"
            ],
            "api_response_time": [
                "Check database query performance and optimize slow queries",
                "Review application logs for performance bottlenecks",
                "Consider scaling API servers or database resources",
                "Verify cache hit ratios and refresh cached data if needed"
            ],
            "error_rate": [
                "Investigate error logs to identify root causes",
                "Check recent code deployments for bugs",
                "Verify database and external service connectivity",
                "Review and update error handling mechanisms"
            ],
            "video_processing_sla": [
                "Check video processing pipeline for bottlenecks",
                "Verify ML model performance and availability",
                "Scale video processing workers if needed",
                "Review queue lengths and processing times"
            ],
            "database_availability": [
                "Check database server status and restart if needed",
                "Verify database connection pool configuration",
                "Review database logs for errors or crashes",
                "Consider failover to backup database if available"
            ],
            "ml_inference_response": [
                "Check ML model server status and performance",
                "Verify GPU/CPU resources for ML inference",
                "Review model complexity and consider optimization",
                "Scale ML inference infrastructure if needed"
            ]
        }
        
        base_recommendations = recommendations_map.get(sla_name, [
            "Investigate the root cause of the SLA breach",
            "Review system logs and metrics",
            "Consider scaling relevant infrastructure components",
            "Implement monitoring for early detection"
        ])
        
        if status == SLAStatus.CRITICAL:
            critical_actions = [
                "🚨 IMMEDIATE ACTION REQUIRED",
                "Escalate to on-call engineer",
                "Consider activating incident response procedures"
            ]
            return critical_actions + base_recommendations
        
        return base_recommendations
    
    async def send_breach_notification(self, alert: SLABreachAlert):
        """Send breach notification (placeholder for integration with notification system)"""
        try:
            # Store alert in Redis for retrieval by notification services
            alert_data = asdict(alert)
            alert_data['timestamp'] = alert.timestamp.isoformat()
            
            await self.redis_client.lpush(
                "sla_breach_alerts",
                json.dumps(alert_data)
            )
            
            # Keep only last 100 alerts
            await self.redis_client.ltrim("sla_breach_alerts", 0, 99)
            
            logger.warning(f"SLA breach alert generated: {alert.sla_name} - {alert.severity}")
        
        except Exception as e:
            logger.error(f"Error sending breach notification: {e}")
    
    async def generate_sla_report(self, period_hours: int = 24) -> SLAReport:
        """Generate comprehensive SLA report"""
        try:
            # Get current measurements
            current_measurements = await self.check_all_slas()
            
            # Calculate overall compliance
            if current_measurements:
                overall_compliance = sum(
                    m.compliance_percentage for m in current_measurements.values()
                ) / len(current_measurements)
            else:
                overall_compliance = 0.0
            
            # Generate breach summary
            breach_summary = {}
            for sla_name, alerts in self.breach_history.items():
                recent_alerts = [
                    alert for alert in alerts 
                    if alert.timestamp >= datetime.now() - timedelta(hours=period_hours)
                ]
                breach_summary[sla_name] = len(recent_alerts)
            
            # Generate compliance trends
            compliance_trends = {}
            for sla_name, history in self.compliance_history.items():
                recent_history = [
                    compliance for timestamp, compliance in history
                    if timestamp >= datetime.now() - timedelta(hours=period_hours)
                ]
                compliance_trends[sla_name] = recent_history
            
            # Generate improvement recommendations
            improvement_recommendations = self.generate_improvement_recommendations(
                current_measurements, breach_summary
            )
            
            report = SLAReport(
                report_period=f"{period_hours} hours",
                generated_at=datetime.now(),
                overall_compliance=overall_compliance,
                sla_measurements=current_measurements,
                breach_summary=breach_summary,
                compliance_trends=compliance_trends,
                improvement_recommendations=improvement_recommendations
            )
            
            return report
        
        except Exception as e:
            logger.error(f"Error generating SLA report: {e}")
            raise
    
    def generate_improvement_recommendations(self, measurements: Dict[str, SLAMeasurement], 
                                           breaches: Dict[str, int]) -> List[str]:
        """Generate recommendations for SLA improvement"""
        recommendations = []
        
        # Check for frequent breaches
        frequent_breach_slas = [name for name, count in breaches.items() if count > 5]
        if frequent_breach_slas:
            recommendations.append(
                f"🔍 Investigate recurring issues with: {', '.join(frequent_breach_slas)}"
            )
        
        # Check for low compliance
        low_compliance_slas = [
            name for name, measurement in measurements.items() 
            if measurement.compliance_percentage < 90
        ]
        if low_compliance_slas:
            recommendations.append(
                f"⚠️ Focus on improving: {', '.join(low_compliance_slas)}"
            )
        
        # Overall system health recommendations
        overall_compliance = sum(m.compliance_percentage for m in measurements.values()) / len(measurements) if measurements else 0
        
        if overall_compliance >= 98:
            recommendations.append("✅ Excellent SLA performance - maintain current practices")
        elif overall_compliance >= 95:
            recommendations.append("👍 Good SLA performance - minor improvements recommended")
        elif overall_compliance >= 90:
            recommendations.append("⚠️ SLA performance needs attention - review and optimize")
        else:
            recommendations.append("🚨 Poor SLA performance - immediate action required")
        
        # Specific recommendations based on SLA types
        for name, measurement in measurements.items():
            if measurement.compliance_percentage < 95:
                if name == "api_response_time":
                    recommendations.append("🚀 Consider implementing response time optimization")
                elif name == "error_rate":
                    recommendations.append("🐛 Implement enhanced error handling and monitoring")
                elif name == "system_availability":
                    recommendations.append("🔧 Review infrastructure resilience and failover mechanisms")
        
        return recommendations[:10]  # Limit to top 10 recommendations

# Global instance
sla_monitor = SLAMonitor()

if __name__ == "__main__":
    async def main():
        await sla_monitor.initialize()
        
        try:
            # Check all SLAs
            measurements = await sla_monitor.check_all_slas()
            
            print("SLA Compliance Status:")
            for name, measurement in measurements.items():
                print(f"  {name}: {measurement.compliance_percentage:.1f}% - {measurement.status.value}")
            
            # Generate report
            report = await sla_monitor.generate_sla_report()
            print(f"\nOverall Compliance: {report.overall_compliance:.1f}%")
            
        finally:
            await sla_monitor.cleanup()
    
    asyncio.run(main())