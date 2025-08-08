#!/usr/bin/env python3
"""
Auriel AI Capacity Planning System
Advanced capacity planning with predictive analytics and automated scaling recommendations
"""

import asyncio
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass, asdict
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
import aiohttp
import redis.asyncio as redis

logger = logging.getLogger(__name__)

@dataclass
class ResourceForecast:
    """Resource forecast for a specific metric"""
    metric_name: str
    current_value: float
    forecast_1h: float
    forecast_6h: float
    forecast_24h: float
    forecast_7d: float
    forecast_30d: float
    confidence_score: float  # 0-1
    trend_direction: str
    seasonal_pattern: Dict[str, float]  # hourly/daily patterns
    capacity_limit: Optional[float]
    time_to_limit: Optional[int]  # hours until capacity limit reached

@dataclass
class ScalingRecommendation:
    """Scaling recommendation for infrastructure"""
    resource_type: str  # 'cpu', 'memory', 'storage', 'database'
    current_capacity: float
    recommended_capacity: float
    scaling_factor: float
    urgency: str  # 'low', 'medium', 'high', 'critical'
    reasoning: str
    estimated_cost_impact: str
    implementation_steps: List[str]

@dataclass
class CapacityReport:
    """Comprehensive capacity planning report"""
    generated_at: datetime
    forecast_horizon: str
    resource_forecasts: Dict[str, ResourceForecast]
    scaling_recommendations: List[ScalingRecommendation]
    risk_assessment: Dict[str, str]
    budget_impact: Dict[str, float]
    action_timeline: List[Dict[str, Any]]

class CapacityPlanner:
    """Advanced capacity planning and forecasting system"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.prometheus_url = prometheus_url
        self.redis_client: Optional[redis.Redis] = None
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Resource limits and thresholds
        self.resource_limits = {
            "cpu_utilization": 80.0,  # Maximum safe CPU utilization %
            "memory_utilization": 85.0,  # Maximum safe memory utilization %
            "disk_utilization": 90.0,  # Maximum safe disk utilization %
            "database_connections": 80.0,  # Maximum safe connection utilization %
            "redis_memory": 90.0,  # Maximum safe Redis memory utilization %
        }
        
        # Cost models (example values - adjust based on actual infrastructure)
        self.cost_models = {
            "cpu_core_hour": 0.05,  # Cost per CPU core per hour
            "memory_gb_hour": 0.01,  # Cost per GB memory per hour
            "storage_gb_month": 0.10,  # Cost per GB storage per month
            "database_connection": 0.001,  # Cost per database connection per hour
        }
        
        # Historical data cache
        self.historical_cache: Dict[str, pd.DataFrame] = {}
        self.models_cache: Dict[str, Any] = {}
    
    async def initialize(self):
        """Initialize the capacity planner"""
        try:
            self.redis_client = redis.Redis(
                host='redis-node-1',
                port=6379,
                decode_responses=True
            )
            await self.redis_client.ping()
            
            self.session = aiohttp.ClientSession()
            logger.info("Capacity planner initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize capacity planner: {e}")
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
    
    def prepare_features(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare time series features for machine learning"""
        if df.empty or len(df) < 10:
            return np.array([]), np.array([])
        
        # Create time-based features
        df_features = df.copy()
        df_features['hour'] = df_features.index.hour
        df_features['day_of_week'] = df_features.index.dayofweek
        df_features['day_of_month'] = df_features.index.day
        df_features['is_weekend'] = (df_features.index.dayofweek >= 5).astype(int)
        
        # Create lag features
        for lag in [1, 2, 3, 6, 12, 24]:  # Various lag periods
            if len(df_features) > lag:
                df_features[f'lag_{lag}'] = df_features['value'].shift(lag)
        
        # Create rolling statistics features
        for window in [3, 6, 12, 24]:
            if len(df_features) > window:
                df_features[f'rolling_mean_{window}'] = df_features['value'].rolling(window).mean()
                df_features[f'rolling_std_{window}'] = df_features['value'].rolling(window).std()
        
        # Drop rows with NaN values
        df_features.dropna(inplace=True)
        
        if df_features.empty:
            return np.array([]), np.array([])
        
        # Prepare feature matrix
        feature_columns = [col for col in df_features.columns if col != 'value']
        X = df_features[feature_columns].values
        y = df_features['value'].values
        
        return X, y
    
    def train_forecasting_model(self, X: np.ndarray, y: np.ndarray, metric_name: str) -> Any:
        """Train a forecasting model for a specific metric"""
        if len(X) == 0 or len(y) == 0:
            return None
        
        try:
            # Use Random Forest for better handling of time series patterns
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            # Scale features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Train model
            model.fit(X_scaled, y)
            
            # Store model and scaler
            self.models_cache[metric_name] = {
                'model': model,
                'scaler': scaler,
                'feature_names': [f'feature_{i}' for i in range(X.shape[1])]
            }
            
            return model
        
        except Exception as e:
            logger.error(f"Error training model for {metric_name}: {e}")
            return None
    
    def forecast_metric(self, df: pd.DataFrame, metric_name: str, horizon_hours: List[int]) -> Dict[int, float]:
        """Forecast a metric for multiple time horizons"""
        if df.empty:
            return {h: 0.0 for h in horizon_hours}
        
        # Prepare features
        X, y = self.prepare_features(df)
        
        if len(X) == 0:
            return {h: df['value'].iloc[-1] if not df.empty else 0.0 for h in horizon_hours}
        
        # Train or get cached model
        if metric_name not in self.models_cache:
            model = self.train_forecasting_model(X, y, metric_name)
            if model is None:
                return {h: df['value'].iloc[-1] for h in horizon_hours}
        
        model_info = self.models_cache[metric_name]
        model = model_info['model']
        scaler = model_info['scaler']
        
        forecasts = {}
        
        try:
            # Get the last known features
            last_features = X[-1:].copy()
            current_value = y[-1]
            
            for horizon in horizon_hours:
                # Simple approach: use last features but adjust time-based ones
                forecast_features = last_features.copy()
                
                # Update time-based features for the forecast horizon
                future_time = df.index[-1] + timedelta(hours=horizon)
                
                # Assuming first few features are time-based (hour, day_of_week, etc.)
                if len(forecast_features[0]) > 0:
                    forecast_features[0][0] = future_time.hour  # hour
                if len(forecast_features[0]) > 1:
                    forecast_features[0][1] = future_time.dayofweek  # day_of_week
                if len(forecast_features[0]) > 2:
                    forecast_features[0][2] = future_time.day  # day_of_month
                if len(forecast_features[0]) > 3:
                    forecast_features[0][3] = 1 if future_time.dayofweek >= 5 else 0  # is_weekend
                
                # Scale and predict
                forecast_features_scaled = scaler.transform(forecast_features)
                forecast_value = model.predict(forecast_features_scaled)[0]
                
                # Ensure non-negative forecasts for metrics that can't be negative
                forecast_value = max(0, forecast_value)
                
                forecasts[horizon] = forecast_value
        
        except Exception as e:
            logger.error(f"Error forecasting {metric_name}: {e}")
            # Fallback to simple linear extrapolation
            for horizon in horizon_hours:
                if len(y) >= 2:
                    slope = (y[-1] - y[-2])
                    forecasts[horizon] = max(0, y[-1] + slope * horizon)
                else:
                    forecasts[horizon] = y[-1] if len(y) > 0 else 0.0
        
        return forecasts
    
    def detect_seasonal_patterns(self, df: pd.DataFrame) -> Dict[str, float]:
        """Detect hourly and daily seasonal patterns"""
        if df.empty or len(df) < 48:  # Need at least 2 days of data
            return {"hourly_pattern": 0.0, "daily_pattern": 0.0}
        
        try:
            # Group by hour and calculate average
            hourly_avg = df.groupby(df.index.hour)['value'].mean()
            hourly_pattern_strength = hourly_avg.std() / hourly_avg.mean() if hourly_avg.mean() != 0 else 0.0
            
            # Group by day of week and calculate average
            daily_avg = df.groupby(df.index.dayofweek)['value'].mean()
            daily_pattern_strength = daily_avg.std() / daily_avg.mean() if daily_avg.mean() != 0 else 0.0
            
            return {
                "hourly_pattern": min(1.0, hourly_pattern_strength),
                "daily_pattern": min(1.0, daily_pattern_strength)
            }
        
        except Exception as e:
            logger.error(f"Error detecting seasonal patterns: {e}")
            return {"hourly_pattern": 0.0, "daily_pattern": 0.0}
    
    def calculate_time_to_limit(self, current_value: float, forecast_values: Dict[int, float], limit: float) -> Optional[int]:
        """Calculate time until resource limit is reached"""
        if current_value >= limit:
            return 0  # Already at or above limit
        
        # Check forecasts in chronological order
        for hours in sorted(forecast_values.keys()):
            if forecast_values[hours] >= limit:
                return hours
        
        # If none of the forecasts reach the limit, extrapolate
        # Simple linear extrapolation from the longest forecast
        if len(forecast_values) >= 2:
            sorted_hours = sorted(forecast_values.keys())
            last_two_forecasts = [(h, forecast_values[h]) for h in sorted_hours[-2:]]
            
            h1, v1 = last_two_forecasts[0]
            h2, v2 = last_two_forecasts[1]
            
            if v2 > v1:  # Increasing trend
                slope = (v2 - v1) / (h2 - h1)
                if slope > 0:
                    time_to_limit = h2 + (limit - v2) / slope
                    return int(time_to_limit) if time_to_limit > 0 else None
        
        return None  # Limit not expected to be reached
    
    async def generate_resource_forecasts(self, days_history: int = 7) -> Dict[str, ResourceForecast]:
        """Generate forecasts for all key resources"""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days_history)
        
        # Key metrics for capacity planning
        metrics = {
            "cpu_utilization": "instance:cpu_utilization:rate5m",
            "memory_utilization": "instance:memory_utilization:percent",
            "disk_utilization": "instance:disk_utilization:percent",
            "database_connections": "postgres:connections_utilization:percent",
            "redis_memory": "redis:memory_utilization:percent",
            "request_rate": "nginx:request_rate:5m",
            "video_processing_rate": "auriel:video_processing_rate:5m"
        }
        
        forecast_horizons = [1, 6, 24, 168, 720]  # 1h, 6h, 1d, 7d, 30d
        resource_forecasts = {}
        
        for metric_name, query in metrics.items():
            df = await self.query_prometheus_range(query, start_time, end_time, "5m")
            
            if not df.empty:
                # Cache historical data
                self.historical_cache[metric_name] = df
                
                # Generate forecasts
                forecasts = self.forecast_metric(df, metric_name, forecast_horizons)
                
                # Detect seasonal patterns
                seasonal_patterns = self.detect_seasonal_patterns(df)
                
                # Calculate confidence based on model performance
                confidence_score = self._calculate_forecast_confidence(df, metric_name)
                
                # Determine trend direction
                recent_values = df['value'].tail(12).values  # Last hour
                if len(recent_values) >= 2:
                    slope = np.polyfit(range(len(recent_values)), recent_values, 1)[0]
                    if slope > 0.01:
                        trend_direction = "increasing"
                    elif slope < -0.01:
                        trend_direction = "decreasing"
                    else:
                        trend_direction = "stable"
                else:
                    trend_direction = "unknown"
                
                # Get capacity limit
                capacity_limit = self.resource_limits.get(metric_name)
                
                # Calculate time to limit
                current_value = df['value'].iloc[-1]
                time_to_limit = None
                if capacity_limit:
                    time_to_limit = self.calculate_time_to_limit(current_value, forecasts, capacity_limit)
                
                resource_forecast = ResourceForecast(
                    metric_name=metric_name,
                    current_value=current_value,
                    forecast_1h=forecasts.get(1, current_value),
                    forecast_6h=forecasts.get(6, current_value),
                    forecast_24h=forecasts.get(24, current_value),
                    forecast_7d=forecasts.get(168, current_value),
                    forecast_30d=forecasts.get(720, current_value),
                    confidence_score=confidence_score,
                    trend_direction=trend_direction,
                    seasonal_pattern=seasonal_patterns,
                    capacity_limit=capacity_limit,
                    time_to_limit=time_to_limit
                )
                
                resource_forecasts[metric_name] = resource_forecast
            
            else:
                logger.warning(f"No data available for metric: {metric_name}")
        
        return resource_forecasts
    
    def _calculate_forecast_confidence(self, df: pd.DataFrame, metric_name: str) -> float:
        """Calculate confidence score for forecasts based on model performance"""
        if metric_name not in self.models_cache or df.empty:
            return 0.5  # Default moderate confidence
        
        try:
            model_info = self.models_cache[metric_name]
            model = model_info['model']
            
            # Use out-of-bag score for Random Forest
            if hasattr(model, 'oob_score_') and model.oob_score_ is not None:
                # Convert R² score to confidence (0-1 range)
                confidence = max(0.0, min(1.0, model.oob_score_))
            else:
                # Fallback: use data consistency as confidence measure
                values = df['value'].values
                if len(values) > 1:
                    cv = np.std(values) / np.mean(values) if np.mean(values) != 0 else 1.0
                    confidence = max(0.1, min(1.0, 1.0 - cv))  # Lower CV = higher confidence
                else:
                    confidence = 0.5
            
            return confidence
        
        except Exception as e:
            logger.error(f"Error calculating confidence for {metric_name}: {e}")
            return 0.5
    
    def generate_scaling_recommendations(self, forecasts: Dict[str, ResourceForecast]) -> List[ScalingRecommendation]:
        """Generate intelligent scaling recommendations"""
        recommendations = []
        
        for metric_name, forecast in forecasts.items():
            if not forecast.capacity_limit:
                continue
            
            # Determine urgency based on time to limit and current utilization
            current_utilization = forecast.current_value / forecast.capacity_limit
            
            urgency = "low"
            if forecast.time_to_limit:
                if forecast.time_to_limit <= 24:  # Less than 1 day
                    urgency = "critical"
                elif forecast.time_to_limit <= 168:  # Less than 1 week
                    urgency = "high"
                elif forecast.time_to_limit <= 720:  # Less than 1 month
                    urgency = "medium"
            elif current_utilization > 0.9:
                urgency = "critical"
            elif current_utilization > 0.8:
                urgency = "high"
            elif current_utilization > 0.7:
                urgency = "medium"
            
            if urgency in ["high", "critical"] or (urgency == "medium" and forecast.trend_direction == "increasing"):
                recommendation = self._create_scaling_recommendation(metric_name, forecast, urgency)
                if recommendation:
                    recommendations.append(recommendation)
        
        # Sort by urgency
        urgency_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        recommendations.sort(key=lambda x: urgency_order.get(x.urgency, 0), reverse=True)
        
        return recommendations
    
    def _create_scaling_recommendation(self, metric_name: str, forecast: ResourceForecast, urgency: str) -> Optional[ScalingRecommendation]:
        """Create a specific scaling recommendation"""
        try:
            if metric_name == "cpu_utilization":
                current_capacity = 100.0  # Assume 100% is max CPU
                # Recommend scaling based on forecast
                if forecast.forecast_7d > 80:
                    scaling_factor = 1.5  # 50% more CPU
                else:
                    scaling_factor = 1.3  # 30% more CPU
                
                recommended_capacity = current_capacity * scaling_factor
                
                return ScalingRecommendation(
                    resource_type="cpu",
                    current_capacity=current_capacity,
                    recommended_capacity=recommended_capacity,
                    scaling_factor=scaling_factor,
                    urgency=urgency,
                    reasoning=f"CPU utilization trending {forecast.trend_direction}, forecast to reach {forecast.forecast_7d:.1f}% in 7 days",
                    estimated_cost_impact=f"${(scaling_factor - 1) * self.cost_models['cpu_core_hour'] * 24 * 30:.2f}/month per core",
                    implementation_steps=[
                        "1. Scale up CPU resources in container orchestrator",
                        "2. Update resource limits in deployment configuration",
                        "3. Monitor performance after scaling",
                        "4. Validate that CPU utilization stays within safe limits"
                    ]
                )
            
            elif metric_name == "memory_utilization":
                current_capacity = 100.0  # Assume 100% is max memory
                if forecast.forecast_7d > 85:
                    scaling_factor = 1.4  # 40% more memory
                else:
                    scaling_factor = 1.25  # 25% more memory
                
                recommended_capacity = current_capacity * scaling_factor
                
                return ScalingRecommendation(
                    resource_type="memory",
                    current_capacity=current_capacity,
                    recommended_capacity=recommended_capacity,
                    scaling_factor=scaling_factor,
                    urgency=urgency,
                    reasoning=f"Memory utilization trending {forecast.trend_direction}, forecast to reach {forecast.forecast_7d:.1f}% in 7 days",
                    estimated_cost_impact=f"${(scaling_factor - 1) * self.cost_models['memory_gb_hour'] * 24 * 30:.2f}/month per GB",
                    implementation_steps=[
                        "1. Scale up memory resources in container orchestrator",
                        "2. Update memory limits in deployment configuration",
                        "3. Monitor memory usage after scaling",
                        "4. Check for memory leaks if utilization continues to grow"
                    ]
                )
            
            elif metric_name == "disk_utilization":
                current_capacity = 100.0  # Assume current disk size as 100%
                if forecast.forecast_30d > 90:
                    scaling_factor = 1.5  # 50% more storage
                else:
                    scaling_factor = 1.3  # 30% more storage
                
                recommended_capacity = current_capacity * scaling_factor
                
                return ScalingRecommendation(
                    resource_type="storage",
                    current_capacity=current_capacity,
                    recommended_capacity=recommended_capacity,
                    scaling_factor=scaling_factor,
                    urgency=urgency,
                    reasoning=f"Disk utilization trending {forecast.trend_direction}, forecast to reach {forecast.forecast_30d:.1f}% in 30 days",
                    estimated_cost_impact=f"${(scaling_factor - 1) * self.cost_models['storage_gb_month']:.2f}/month per GB",
                    implementation_steps=[
                        "1. Expand storage volumes",
                        "2. Update persistent volume claims",
                        "3. Verify database and application storage expansion",
                        "4. Implement data archival policies if appropriate"
                    ]
                )
            
            elif metric_name == "database_connections":
                current_capacity = 100.0  # Current connection pool size as 100%
                scaling_factor = 1.3  # 30% more connections
                recommended_capacity = current_capacity * scaling_factor
                
                return ScalingRecommendation(
                    resource_type="database",
                    current_capacity=current_capacity,
                    recommended_capacity=recommended_capacity,
                    scaling_factor=scaling_factor,
                    urgency=urgency,
                    reasoning=f"Database connections trending {forecast.trend_direction}, forecast to reach {forecast.forecast_24h:.1f}% in 24 hours",
                    estimated_cost_impact=f"${(scaling_factor - 1) * self.cost_models['database_connection'] * 24 * 30:.2f}/month",
                    implementation_steps=[
                        "1. Increase PostgreSQL max_connections setting",
                        "2. Scale up pgBouncer connection pool size",
                        "3. Consider database read replicas for read-heavy workloads",
                        "4. Optimize queries to reduce connection hold time"
                    ]
                )
            
            return None
        
        except Exception as e:
            logger.error(f"Error creating scaling recommendation for {metric_name}: {e}")
            return None
    
    async def generate_capacity_report(self) -> CapacityReport:
        """Generate comprehensive capacity planning report"""
        try:
            # Generate resource forecasts
            resource_forecasts = await self.generate_resource_forecasts()
            
            # Generate scaling recommendations
            scaling_recommendations = self.generate_scaling_recommendations(resource_forecasts)
            
            # Assess risks
            risk_assessment = self._assess_capacity_risks(resource_forecasts)
            
            # Estimate budget impact
            budget_impact = self._calculate_budget_impact(scaling_recommendations)
            
            # Create action timeline
            action_timeline = self._create_action_timeline(scaling_recommendations)
            
            return CapacityReport(
                generated_at=datetime.now(),
                forecast_horizon="30 days",
                resource_forecasts=resource_forecasts,
                scaling_recommendations=scaling_recommendations,
                risk_assessment=risk_assessment,
                budget_impact=budget_impact,
                action_timeline=action_timeline
            )
        
        except Exception as e:
            logger.error(f"Error generating capacity report: {e}")
            raise
    
    def _assess_capacity_risks(self, forecasts: Dict[str, ResourceForecast]) -> Dict[str, str]:
        """Assess capacity-related risks"""
        risks = {}
        
        critical_resources = []
        high_risk_resources = []
        
        for metric_name, forecast in forecasts.items():
            if forecast.time_to_limit:
                if forecast.time_to_limit <= 24:
                    critical_resources.append(metric_name)
                elif forecast.time_to_limit <= 168:
                    high_risk_resources.append(metric_name)
        
        if critical_resources:
            risks["immediate"] = f"Critical: {', '.join(critical_resources)} will reach capacity within 24 hours"
        
        if high_risk_resources:
            risks["short_term"] = f"High: {', '.join(high_risk_resources)} will reach capacity within 1 week"
        
        # Check for trending issues
        increasing_trends = [name for name, forecast in forecasts.items() 
                           if forecast.trend_direction == "increasing" and forecast.current_value > 70]
        
        if increasing_trends:
            risks["trending"] = f"Monitor: {', '.join(increasing_trends)} showing increasing utilization trends"
        
        if not risks:
            risks["overall"] = "Low risk: All resources within acceptable capacity ranges"
        
        return risks
    
    def _calculate_budget_impact(self, recommendations: List[ScalingRecommendation]) -> Dict[str, float]:
        """Calculate estimated budget impact of scaling recommendations"""
        budget_impact = {
            "monthly_increase": 0.0,
            "annual_increase": 0.0,
            "by_resource": {}
        }
        
        for rec in recommendations:
            # Extract cost from estimated_cost_impact string (simplified)
            try:
                cost_str = rec.estimated_cost_impact
                if "$" in cost_str and "/month" in cost_str:
                    # Extract number between $ and /month
                    cost_part = cost_str.split("$")[1].split("/month")[0]
                    monthly_cost = float(cost_part)
                    
                    budget_impact["monthly_increase"] += monthly_cost
                    budget_impact["by_resource"][rec.resource_type] = monthly_cost
            
            except Exception as e:
                logger.warning(f"Could not parse cost for {rec.resource_type}: {e}")
        
        budget_impact["annual_increase"] = budget_impact["monthly_increase"] * 12
        
        return budget_impact
    
    def _create_action_timeline(self, recommendations: List[ScalingRecommendation]) -> List[Dict[str, Any]]:
        """Create prioritized action timeline"""
        timeline = []
        
        urgency_timeframes = {
            "critical": {"days": 1, "description": "Immediate action required"},
            "high": {"days": 7, "description": "Action required within 1 week"},
            "medium": {"days": 30, "description": "Plan implementation within 1 month"},
            "low": {"days": 90, "description": "Consider for next quarter"}
        }
        
        for rec in recommendations:
            timeframe = urgency_timeframes.get(rec.urgency, urgency_timeframes["low"])
            action_date = datetime.now() + timedelta(days=timeframe["days"])
            
            timeline.append({
                "action_date": action_date.isoformat(),
                "resource_type": rec.resource_type,
                "urgency": rec.urgency,
                "description": rec.reasoning,
                "steps": rec.implementation_steps,
                "estimated_cost": rec.estimated_cost_impact
            })
        
        return timeline

# Global instance
capacity_planner = CapacityPlanner()

if __name__ == "__main__":
    async def main():
        await capacity_planner.initialize()
        
        try:
            # Generate capacity report
            report = await capacity_planner.generate_capacity_report()
            
            print(f"Capacity Report Generated: {report.generated_at}")
            print(f"Scaling Recommendations: {len(report.scaling_recommendations)}")
            
            for rec in report.scaling_recommendations:
                print(f"  - {rec.resource_type}: {rec.urgency} urgency, {rec.scaling_factor:.1f}x scaling")
            
        finally:
            await capacity_planner.cleanup()
    
    asyncio.run(main())