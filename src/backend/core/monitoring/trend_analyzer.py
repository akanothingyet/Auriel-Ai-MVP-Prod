#!/usr/bin/env python3
"""
Auriel AI Historical Trend Analysis
Advanced analytics for performance trends, anomaly detection, and predictive insights
"""

import asyncio
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest
import aiohttp
import redis.asyncio as redis

logger = logging.getLogger(__name__)

@dataclass
class TrendAnalysis:
    """Trend analysis results for a specific metric"""
    metric_name: str
    period_hours: int
    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    trend_strength: float  # 0-1, where 1 is strong trend
    change_rate: float  # percentage change per hour
    correlation_score: float  # -1 to 1
    seasonal_pattern: bool
    anomalies_detected: int
    forecast_24h: List[float]
    confidence_interval: Tuple[float, float]

@dataclass
class SystemHealthScore:
    """Overall system health assessment"""
    overall_score: float  # 0-100
    performance_score: float
    stability_score: float
    capacity_score: float
    error_score: float
    trend_score: float
    recommendations: List[str]

@dataclass
class AnomalyAlert:
    """Anomaly detection alert"""
    timestamp: datetime
    metric_name: str
    value: float
    expected_range: Tuple[float, float]
    severity: str  # 'low', 'medium', 'high', 'critical'
    description: str

class TrendAnalyzer:
    """Advanced trend analysis and forecasting engine"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.prometheus_url = prometheus_url
        self.redis_client: Optional[redis.Redis] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
        self.historical_cache: Dict[str, pd.DataFrame] = {}
    
    async def initialize(self):
        """Initialize the trend analyzer"""
        try:
            self.redis_client = redis.Redis(
                host='redis-node-1',
                port=6379,
                decode_responses=True
            )
            await self.redis_client.ping()
            
            self.session = aiohttp.ClientSession()
            logger.info("Trend analyzer initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize trend analyzer: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()
        if self.redis_client:
            await self.redis_client.close()
    
    async def query_prometheus_range(self, query: str, start: datetime, end: datetime, step: str = "5m") -> pd.DataFrame:
        """Query Prometheus for time series data"""
        if not self.session:
            raise RuntimeError("Session not initialized")
        
        try:
            async with self.session.get(
                f"{self.prometheus_url}/api/v1/query_range",
                params={
                    "query": query,
                    "start": start.timestamp(),
                    "end": end.timestamp(),
                    "step": step
                }
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("status") == "success" and data["data"]["result"]:
                        # Convert to pandas DataFrame
                        values = data["data"]["result"][0]["values"]
                        df = pd.DataFrame(values, columns=["timestamp", "value"])
                        df["timestamp"] = pd.to_datetime(df["timestamp"], unit='s')
                        df["value"] = df["value"].astype(float)
                        df.set_index("timestamp", inplace=True)
                        return df
                    else:
                        return pd.DataFrame()
                else:
                    logger.error(f"Prometheus query failed: {response.status}")
                    return pd.DataFrame()
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}")
            return pd.DataFrame()
    
    def calculate_trend_metrics(self, df: pd.DataFrame, metric_name: str) -> TrendAnalysis:
        """Calculate comprehensive trend metrics for a time series"""
        if df.empty or len(df) < 10:
            return TrendAnalysis(
                metric_name=metric_name,
                period_hours=0,
                trend_direction="unknown",
                trend_strength=0.0,
                change_rate=0.0,
                correlation_score=0.0,
                seasonal_pattern=False,
                anomalies_detected=0,
                forecast_24h=[],
                confidence_interval=(0.0, 0.0)
            )
        
        # Calculate basic trend metrics
        values = df["value"].values
        timestamps = np.arange(len(values))
        
        # Linear regression for trend
        reg = LinearRegression()
        reg.fit(timestamps.reshape(-1, 1), values)
        slope = reg.coef_[0]
        r_squared = reg.score(timestamps.reshape(-1, 1), values)
        
        # Determine trend direction and strength
        if abs(slope) < 0.001:  # Very small slope
            trend_direction = "stable"
            trend_strength = 0.0
        elif slope > 0:
            trend_direction = "increasing"
            trend_strength = min(1.0, abs(slope) * 100)
        else:
            trend_direction = "decreasing"
            trend_strength = min(1.0, abs(slope) * 100)
        
        # Calculate change rate (percentage per hour)
        if len(values) > 1:
            time_span_hours = (df.index[-1] - df.index[0]).total_seconds() / 3600
            total_change = (values[-1] - values[0]) / values[0] if values[0] != 0 else 0
            change_rate = (total_change / time_span_hours) * 100 if time_span_hours > 0 else 0
        else:
            change_rate = 0.0
        
        # Detect seasonal patterns (simple check for repeating patterns)
        seasonal_pattern = self._detect_seasonality(values)
        
        # Anomaly detection
        anomalies = self._detect_anomalies(values)
        
        # Forecast next 24 hours
        forecast_24h = self._forecast_values(values, 24)
        
        # Calculate confidence interval
        residuals = values - reg.predict(timestamps.reshape(-1, 1))
        std_error = np.std(residuals)
        confidence_interval = (
            forecast_24h[-1] - 2 * std_error,
            forecast_24h[-1] + 2 * std_error
        )
        
        period_hours = int((df.index[-1] - df.index[0]).total_seconds() / 3600)
        
        return TrendAnalysis(
            metric_name=metric_name,
            period_hours=period_hours,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            change_rate=change_rate,
            correlation_score=r_squared,
            seasonal_pattern=seasonal_pattern,
            anomalies_detected=len(anomalies),
            forecast_24h=forecast_24h.tolist(),
            confidence_interval=confidence_interval
        )
    
    def _detect_seasonality(self, values: np.ndarray) -> bool:
        """Simple seasonality detection using autocorrelation"""
        if len(values) < 24:  # Need at least 24 points for hourly seasonality
            return False
        
        # Calculate autocorrelation for potential periods
        periods_to_check = [12, 24, 48]  # 1 hour, 2 hours, 4 hours (assuming 5-min intervals)
        
        for period in periods_to_check:
            if len(values) > period:
                correlation = np.corrcoef(values[:-period], values[period:])[0, 1]
                if correlation > 0.7:  # Strong correlation indicates seasonality
                    return True
        
        return False
    
    def _detect_anomalies(self, values: np.ndarray) -> List[int]:
        """Detect anomalies using Isolation Forest"""
        if len(values) < 10:
            return []
        
        try:
            # Reshape for sklearn
            X = values.reshape(-1, 1)
            
            # Fit and predict
            anomaly_labels = self.anomaly_detector.fit_predict(X)
            
            # Return indices of anomalies
            anomaly_indices = np.where(anomaly_labels == -1)[0]
            return anomaly_indices.tolist()
        
        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return []
    
    def _forecast_values(self, values: np.ndarray, forecast_hours: int) -> np.ndarray:
        """Simple linear forecast for the next N hours"""
        if len(values) < 5:
            return np.array([values[-1]] * forecast_hours if len(values) > 0 else [0] * forecast_hours)
        
        # Use linear regression for simple forecasting
        X = np.arange(len(values)).reshape(-1, 1)
        reg = LinearRegression()
        reg.fit(X, values)
        
        # Forecast future values
        future_X = np.arange(len(values), len(values) + forecast_hours).reshape(-1, 1)
        forecast = reg.predict(future_X)
        
        # Ensure non-negative values for metrics that can't be negative
        forecast = np.maximum(forecast, 0)
        
        return forecast
    
    async def analyze_system_trends(self, hours: int = 24) -> Dict[str, TrendAnalysis]:
        """Analyze trends for all key system metrics"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # Key metrics to analyze
        metrics = {
            "cpu_utilization": "instance:cpu_utilization:rate5m",
            "memory_utilization": "instance:memory_utilization:percent",
            "disk_utilization": "instance:disk_utilization:percent",
            "request_rate": "nginx:request_rate:5m",
            "error_rate": "error:error_ratio:5m",
            "response_time": "nginx:response_time:p95",
            "database_connections": "postgres:connections_utilization:percent",
            "cache_hit_ratio": "redis:hit_ratio:percent",
            "video_processing_rate": "auriel:video_processing_rate:5m",
            "ml_inference_latency": "auriel:ml_inference_latency:p95"
        }
        
        trend_analyses = {}
        
        for metric_name, query in metrics.items():
            df = await self.query_prometheus_range(query, start_time, end_time, "5m")
            
            # Cache the historical data
            self.historical_cache[metric_name] = df
            
            # Analyze trends
            trend_analysis = self.calculate_trend_metrics(df, metric_name)
            trend_analyses[metric_name] = trend_analysis
        
        return trend_analyses
    
    def calculate_system_health_score(self, trend_analyses: Dict[str, TrendAnalysis]) -> SystemHealthScore:
        """Calculate overall system health score based on trend analyses"""
        
        # Performance score (based on response time, processing rates)
        performance_metrics = ["response_time", "video_processing_rate", "ml_inference_latency"]
        performance_score = self._calculate_performance_score(trend_analyses, performance_metrics)
        
        # Stability score (based on error rates, anomalies)
        stability_metrics = ["error_rate"]
        stability_score = self._calculate_stability_score(trend_analyses, stability_metrics)
        
        # Capacity score (based on resource utilization trends)
        capacity_metrics = ["cpu_utilization", "memory_utilization", "disk_utilization", "database_connections"]
        capacity_score = self._calculate_capacity_score(trend_analyses, capacity_metrics)
        
        # Error score (based on error trends and anomalies)
        error_score = self._calculate_error_score(trend_analyses)
        
        # Trend score (based on overall trend health)
        trend_score = self._calculate_trend_score(trend_analyses)
        
        # Overall score (weighted average)
        overall_score = (
            performance_score * 0.3 +
            stability_score * 0.25 +
            capacity_score * 0.25 +
            error_score * 0.1 +
            trend_score * 0.1
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(trend_analyses, overall_score)
        
        return SystemHealthScore(
            overall_score=overall_score,
            performance_score=performance_score,
            stability_score=stability_score,
            capacity_score=capacity_score,
            error_score=error_score,
            trend_score=trend_score,
            recommendations=recommendations
        )
    
    def _calculate_performance_score(self, trends: Dict[str, TrendAnalysis], metrics: List[str]) -> float:
        """Calculate performance score"""
        score = 100.0
        
        for metric in metrics:
            if metric not in trends:
                continue
            
            trend = trends[metric]
            
            if metric == "response_time" or metric == "ml_inference_latency":
                # Lower is better
                if trend.trend_direction == "increasing":
                    score -= trend.trend_strength * 20
                elif trend.trend_direction == "decreasing":
                    score += trend.trend_strength * 10
            else:
                # Higher is better
                if trend.trend_direction == "decreasing":
                    score -= trend.trend_strength * 20
                elif trend.trend_direction == "increasing":
                    score += trend.trend_strength * 10
            
            # Penalize anomalies
            if trend.anomalies_detected > 0:
                score -= trend.anomalies_detected * 5
        
        return max(0.0, min(100.0, score))
    
    def _calculate_stability_score(self, trends: Dict[str, TrendAnalysis], metrics: List[str]) -> float:
        """Calculate stability score"""
        score = 100.0
        
        for metric in metrics:
            if metric not in trends:
                continue
            
            trend = trends[metric]
            
            # Penalize increasing error rates
            if trend.trend_direction == "increasing":
                score -= trend.trend_strength * 30
            
            # Penalize anomalies heavily for stability
            if trend.anomalies_detected > 0:
                score -= trend.anomalies_detected * 10
        
        return max(0.0, min(100.0, score))
    
    def _calculate_capacity_score(self, trends: Dict[str, TrendAnalysis], metrics: List[str]) -> float:
        """Calculate capacity score"""
        score = 100.0
        
        for metric in metrics:
            if metric not in trends:
                continue
            
            trend = trends[metric]
            
            # Penalize increasing resource utilization
            if trend.trend_direction == "increasing":
                score -= trend.trend_strength * 25
        
        return max(0.0, min(100.0, score))
    
    def _calculate_error_score(self, trends: Dict[str, TrendAnalysis]) -> float:
        """Calculate error score"""
        total_anomalies = sum(trend.anomalies_detected for trend in trends.values())
        
        # Base score
        score = 100.0
        
        # Penalize anomalies
        score -= total_anomalies * 5
        
        return max(0.0, min(100.0, score))
    
    def _calculate_trend_score(self, trends: Dict[str, TrendAnalysis]) -> float:
        """Calculate trend score based on overall trend health"""
        score = 100.0
        
        # Count problematic trends
        problematic_trends = 0
        for trend in trends.values():
            if trend.trend_strength > 0.7:  # Strong trend
                if trend.metric_name in ["cpu_utilization", "memory_utilization", "error_rate", "response_time"]:
                    if trend.trend_direction == "increasing":
                        problematic_trends += 1
        
        score -= problematic_trends * 15
        
        return max(0.0, min(100.0, score))
    
    def _generate_recommendations(self, trends: Dict[str, TrendAnalysis], overall_score: float) -> List[str]:
        """Generate actionable recommendations based on trend analysis"""
        recommendations = []
        
        # Check for critical trends
        for metric_name, trend in trends.items():
            if trend.trend_strength > 0.6:  # Strong trend
                if metric_name == "cpu_utilization" and trend.trend_direction == "increasing":
                    recommendations.append("⚠️ CPU utilization is trending upward - consider scaling or optimization")
                
                elif metric_name == "memory_utilization" and trend.trend_direction == "increasing":
                    recommendations.append("⚠️ Memory usage is increasing - check for memory leaks or scale up")
                
                elif metric_name == "error_rate" and trend.trend_direction == "increasing":
                    recommendations.append("🚨 Error rate is increasing - investigate application issues")
                
                elif metric_name == "response_time" and trend.trend_direction == "increasing":
                    recommendations.append("⚠️ Response times are degrading - optimize queries or scale services")
                
                elif metric_name == "database_connections" and trend.trend_direction == "increasing":
                    recommendations.append("⚠️ Database connections increasing - check connection pooling")
        
        # Check for anomalies
        high_anomaly_metrics = [name for name, trend in trends.items() if trend.anomalies_detected > 5]
        if high_anomaly_metrics:
            recommendations.append(f"🔍 High anomaly activity detected in: {', '.join(high_anomaly_metrics)}")
        
        # Overall health recommendations
        if overall_score < 60:
            recommendations.append("🚨 System health is degraded - immediate attention required")
        elif overall_score < 80:
            recommendations.append("⚠️ System health is suboptimal - monitoring recommended")
        elif overall_score >= 95:
            recommendations.append("✅ System health is excellent - maintain current practices")
        
        # Default recommendation if none generated
        if not recommendations:
            recommendations.append("✅ No critical issues detected - continue monitoring")
        
        return recommendations[:10]  # Limit to top 10 recommendations
    
    async def detect_anomalies_realtime(self, current_metrics: Dict[str, float]) -> List[AnomalyAlert]:
        """Detect real-time anomalies based on historical patterns"""
        alerts = []
        
        for metric_name, current_value in current_metrics.items():
            if metric_name not in self.historical_cache:
                continue
            
            df = self.historical_cache[metric_name]
            if df.empty:
                continue
            
            # Calculate statistical bounds
            values = df["value"].values
            mean_val = np.mean(values)
            std_val = np.std(values)
            
            # Define anomaly thresholds (2 and 3 standard deviations)
            lower_2sd = mean_val - 2 * std_val
            upper_2sd = mean_val + 2 * std_val
            lower_3sd = mean_val - 3 * std_val
            upper_3sd = mean_val + 3 * std_val
            
            # Check for anomalies
            if current_value < lower_3sd or current_value > upper_3sd:
                severity = "critical"
                description = f"{metric_name} value {current_value:.2f} is beyond 3 standard deviations from normal ({mean_val:.2f} ± {3*std_val:.2f})"
            elif current_value < lower_2sd or current_value > upper_2sd:
                severity = "high"
                description = f"{metric_name} value {current_value:.2f} is beyond 2 standard deviations from normal ({mean_val:.2f} ± {2*std_val:.2f})"
            else:
                continue  # No anomaly
            
            alert = AnomalyAlert(
                timestamp=datetime.now(),
                metric_name=metric_name,
                value=current_value,
                expected_range=(lower_2sd, upper_2sd),
                severity=severity,
                description=description
            )
            alerts.append(alert)
        
        return alerts

# Global instance
trend_analyzer = TrendAnalyzer()

if __name__ == "__main__":
    async def main():
        await trend_analyzer.initialize()
        
        try:
            # Analyze trends
            trends = await trend_analyzer.analyze_system_trends(24)
            
            # Calculate health score
            health_score = trend_analyzer.calculate_system_health_score(trends)
            
            print("System Health Score:", health_score.overall_score)
            print("Recommendations:")
            for rec in health_score.recommendations:
                print(f"  - {rec}")
            
        finally:
            await trend_analyzer.cleanup()
    
    asyncio.run(main())