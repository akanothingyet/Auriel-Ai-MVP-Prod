"""
Trend identification and analysis system.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from scipy import stats, signal
from collections import defaultdict
import logging

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, AggregatedMetrics
from ..processing.normalization import MetricNormalizer

logger = logging.getLogger(__name__)


class TrendAnalyzer:
    """Identifies and analyzes trends in performance metrics."""
    
    # Trend detection methods
    TREND_METHODS = {
        'linear_regression': 'Simple linear trend',
        'moving_average': 'Moving average trend',
        'exponential_smoothing': 'Exponential smoothing',
        'polynomial': 'Polynomial trend fitting',
        'seasonal_decomposition': 'Seasonal trend decomposition'
    }
    
    def __init__(self, method: str = 'moving_average'):
        """Initialize trend analyzer.
        
        Args:
            method: Trend detection method
        """
        if method not in self.TREND_METHODS:
            raise ValueError(f"Unknown trend method: {method}")
        
        self.method = method
        self.logger = logging.getLogger(self.__class__.__name__)
        self.normalizer = MetricNormalizer()
    
    def analyze_trend(
        self,
        timestamps: List[datetime],
        values: List[float],
        window_size: Optional[int] = None
    ) -> Dict[str, Any]:
        """Analyze trend in time series data.
        
        Args:
            timestamps: List of timestamps
            values: List of values
            window_size: Window size for moving averages
            
        Returns:
            Trend analysis results
        """
        if len(timestamps) != len(values) or len(values) < 3:
            return {
                'status': 'insufficient_data',
                'samples': len(values)
            }
        
        # Convert to numpy arrays
        times = np.array([(t - timestamps[0]).total_seconds() / 86400 for t in timestamps])
        values_array = np.array(values)
        
        # Apply trend detection method
        if self.method == 'linear_regression':
            results = self._linear_trend(times, values_array)
        elif self.method == 'moving_average':
            results = self._moving_average_trend(times, values_array, window_size)
        elif self.method == 'exponential_smoothing':
            results = self._exponential_smoothing_trend(times, values_array)
        elif self.method == 'polynomial':
            results = self._polynomial_trend(times, values_array)
        elif self.method == 'seasonal_decomposition':
            results = self._seasonal_decomposition_trend(times, values_array)
        
        # Add general statistics
        results.update({
            'start_date': timestamps[0],
            'end_date': timestamps[-1],
            'duration_days': (timestamps[-1] - timestamps[0]).days,
            'samples': len(values),
            'mean_value': float(np.mean(values_array)),
            'std_value': float(np.std(values_array)),
            'trend_strength': self._calculate_trend_strength(values_array, results)
        })
        
        return results
    
    def _linear_trend(self, times: np.ndarray, values: np.ndarray) -> Dict[str, Any]:
        """Calculate linear trend using regression."""
        # Perform linear regression
        slope, intercept, r_value, p_value, std_err = stats.linregress(times, values)
        
        # Calculate trend line
        trend_line = slope * times + intercept
        
        # Determine trend direction
        if p_value < 0.05:
            if slope > 0:
                direction = 'increasing'
            elif slope < 0:
                direction = 'decreasing'
            else:
                direction = 'stable'
        else:
            direction = 'no_significant_trend'
        
        return {
            'method': 'linear_regression',
            'slope': float(slope),
            'intercept': float(intercept),
            'r_squared': float(r_value ** 2),
            'p_value': float(p_value),
            'std_error': float(std_err),
            'direction': direction,
            'trend_line': trend_line.tolist(),
            'daily_change': float(slope),
            'percentage_change': float((slope * len(times)) / np.mean(values) * 100) if np.mean(values) > 0 else 0
        }
    
    def _moving_average_trend(
        self,
        times: np.ndarray,
        values: np.ndarray,
        window_size: Optional[int]
    ) -> Dict[str, Any]:
        """Calculate moving average trend."""
        if window_size is None:
            window_size = max(3, len(values) // 10)
        
        # Calculate simple moving average
        sma = np.convolve(values, np.ones(window_size) / window_size, mode='valid')
        
        # Calculate exponential moving average
        alpha = 2 / (window_size + 1)
        ema = np.zeros_like(values)
        ema[0] = values[0]
        for i in range(1, len(values)):
            ema[i] = alpha * values[i] + (1 - alpha) * ema[i - 1]
        
        # Determine trend direction from EMA
        ema_diff = np.diff(ema)
        increasing = np.sum(ema_diff > 0)
        decreasing = np.sum(ema_diff < 0)
        
        if increasing > decreasing * 1.5:
            direction = 'increasing'
        elif decreasing > increasing * 1.5:
            direction = 'decreasing'
        else:
            direction = 'stable'
        
        return {
            'method': 'moving_average',
            'window_size': window_size,
            'sma': sma.tolist(),
            'ema': ema.tolist(),
            'direction': direction,
            'momentum': float(np.mean(ema_diff)),
            'volatility': float(np.std(values - ema))
        }
    
    def _exponential_smoothing_trend(
        self,
        times: np.ndarray,
        values: np.ndarray,
        alpha: float = 0.3
    ) -> Dict[str, Any]:
        """Calculate exponential smoothing trend."""
        # Single exponential smoothing
        smoothed = np.zeros_like(values)
        smoothed[0] = values[0]
        
        for i in range(1, len(values)):
            smoothed[i] = alpha * values[i] + (1 - alpha) * smoothed[i - 1]
        
        # Double exponential smoothing (Holt's method)
        level = np.zeros_like(values)
        trend = np.zeros_like(values)
        level[0] = values[0]
        trend[0] = values[1] - values[0] if len(values) > 1 else 0
        
        beta = 0.1  # Trend smoothing parameter
        
        for i in range(1, len(values)):
            level[i] = alpha * values[i] + (1 - alpha) * (level[i - 1] + trend[i - 1])
            trend[i] = beta * (level[i] - level[i - 1]) + (1 - beta) * trend[i - 1]
        
        # Forecast
        forecast = level + trend
        
        # Determine direction from trend component
        avg_trend = np.mean(trend)
        if avg_trend > 0:
            direction = 'increasing'
        elif avg_trend < 0:
            direction = 'decreasing'
        else:
            direction = 'stable'
        
        return {
            'method': 'exponential_smoothing',
            'alpha': alpha,
            'smoothed_values': smoothed.tolist(),
            'level': level.tolist(),
            'trend': trend.tolist(),
            'forecast': forecast.tolist(),
            'direction': direction,
            'trend_magnitude': float(avg_trend)
        }
    
    def _polynomial_trend(
        self,
        times: np.ndarray,
        values: np.ndarray,
        degree: int = 2
    ) -> Dict[str, Any]:
        """Calculate polynomial trend."""
        # Fit polynomial
        coeffs = np.polyfit(times, values, degree)
        poly = np.poly1d(coeffs)
        trend_line = poly(times)
        
        # Calculate R-squared
        ss_res = np.sum((values - trend_line) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Determine trend direction from derivative
        derivative = np.polyder(poly)
        slopes = derivative(times)
        avg_slope = np.mean(slopes)
        
        if avg_slope > 0:
            direction = 'increasing'
        elif avg_slope < 0:
            direction = 'decreasing'
        else:
            direction = 'stable'
        
        # Find inflection points
        if degree >= 2:
            second_derivative = np.polyder(derivative)
            inflection_times = np.roots(second_derivative)
            inflection_times = inflection_times[
                (inflection_times >= times.min()) & 
                (inflection_times <= times.max())
            ].real
        else:
            inflection_times = np.array([])
        
        return {
            'method': 'polynomial',
            'degree': degree,
            'coefficients': coeffs.tolist(),
            'trend_line': trend_line.tolist(),
            'r_squared': float(r_squared),
            'direction': direction,
            'average_slope': float(avg_slope),
            'inflection_points': inflection_times.tolist()
        }
    
    def _seasonal_decomposition_trend(
        self,
        times: np.ndarray,
        values: np.ndarray,
        period: Optional[int] = None
    ) -> Dict[str, Any]:
        """Decompose trend with seasonal components."""
        # Estimate period if not provided
        if period is None:
            # Use autocorrelation to find period
            autocorr = np.correlate(values - np.mean(values), values - np.mean(values), mode='full')
            autocorr = autocorr[len(autocorr) // 2:]
            autocorr = autocorr / autocorr[0]
            
            # Find peaks in autocorrelation
            peaks, _ = signal.find_peaks(autocorr, height=0.3)
            period = peaks[0] if len(peaks) > 0 else 7  # Default to weekly
        
        # Simple seasonal decomposition
        if len(values) < 2 * period:
            # Not enough data for seasonal decomposition
            return self._linear_trend(times, values)
        
        # Calculate trend using centered moving average
        trend = np.convolve(values, np.ones(period) / period, mode='same')
        
        # Calculate seasonal component
        detrended = values - trend
        seasonal = np.zeros(period)
        for i in range(period):
            seasonal[i] = np.mean(detrended[i::period])
        
        # Normalize seasonal component
        seasonal = seasonal - np.mean(seasonal)
        
        # Create full seasonal series
        seasonal_full = np.tile(seasonal, len(values) // period + 1)[:len(values)]
        
        # Calculate residual
        residual = values - trend - seasonal_full
        
        # Determine trend direction
        trend_diff = np.diff(trend)
        if np.mean(trend_diff) > 0:
            direction = 'increasing'
        elif np.mean(trend_diff) < 0:
            direction = 'decreasing'
        else:
            direction = 'stable'
        
        return {
            'method': 'seasonal_decomposition',
            'period': period,
            'trend': trend.tolist(),
            'seasonal': seasonal.tolist(),
            'residual': residual.tolist(),
            'direction': direction,
            'seasonality_strength': float(np.std(seasonal) / np.std(values)) if np.std(values) > 0 else 0,
            'trend_strength': float(np.std(trend) / np.std(values)) if np.std(values) > 0 else 0
        }
    
    def _calculate_trend_strength(
        self,
        values: np.ndarray,
        results: Dict[str, Any]
    ) -> float:
        """Calculate overall trend strength (0-1)."""
        if 'r_squared' in results:
            return float(results['r_squared'])
        elif 'trend' in results and isinstance(results['trend'], list):
            trend_std = np.std(results['trend'])
            value_std = np.std(values)
            return float(trend_std / value_std) if value_std > 0 else 0
        else:
            return 0.0
    
    def identify_trending_metrics(
        self,
        platform: Optional[str] = None,
        min_samples: int = 30,
        time_window_days: int = 30,
        trend_threshold: float = 0.5
    ) -> List[Dict[str, Any]]:
        """Identify metrics with significant trends.
        
        Args:
            platform: Optional platform filter
            min_samples: Minimum samples required
            time_window_days: Time window to analyze
            trend_threshold: Minimum trend strength (0-1)
            
        Returns:
            List of trending metrics
        """
        trending_metrics = []
        cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
        
        with get_session() as session:
            # Get unique metric types
            query = session.query(
                PerformanceMetric.platform,
                PerformanceMetric.metric_type
            ).distinct()
            
            if platform:
                query = query.filter(PerformanceMetric.platform == platform)
            
            metric_types = query.all()
            
            # Analyze each metric type
            for plat, metric_type in metric_types:
                # Get time series data
                metrics = session.query(
                    PerformanceMetric.recorded_at,
                    PerformanceMetric.value
                ).filter(
                    PerformanceMetric.platform == plat,
                    PerformanceMetric.metric_type == metric_type,
                    PerformanceMetric.recorded_at >= cutoff_date
                ).order_by(PerformanceMetric.recorded_at).all()
                
                if len(metrics) < min_samples:
                    continue
                
                # Extract timestamps and values
                timestamps = [m[0] for m in metrics]
                values = [m[1] for m in metrics]
                
                # Analyze trend
                trend_analysis = self.analyze_trend(timestamps, values)
                
                if trend_analysis.get('trend_strength', 0) >= trend_threshold:
                    trending_metrics.append({
                        'platform': plat,
                        'metric_type': metric_type,
                        'trend_analysis': trend_analysis,
                        'samples': len(metrics),
                        'trend_score': trend_analysis.get('trend_strength', 0) * (
                            2 if trend_analysis.get('direction') == 'increasing' else 1
                        )
                    })
            
            # Sort by trend score
            trending_metrics.sort(key=lambda x: x['trend_score'], reverse=True)
            
            return trending_metrics
    
    def forecast_metric(
        self,
        platform: str,
        metric_type: str,
        forecast_days: int = 7,
        confidence_level: float = 0.95
    ) -> Dict[str, Any]:
        """Forecast future metric values.
        
        Args:
            platform: Platform name
            metric_type: Metric type
            forecast_days: Days to forecast
            confidence_level: Confidence level for intervals
            
        Returns:
            Forecast results
        """
        with get_session() as session:
            # Get historical data
            metrics = session.query(
                PerformanceMetric.recorded_at,
                PerformanceMetric.value
            ).filter(
                PerformanceMetric.platform == platform,
                PerformanceMetric.metric_type == metric_type
            ).order_by(PerformanceMetric.recorded_at).all()
            
            if len(metrics) < 14:  # Need at least 2 weeks of data
                return {
                    'status': 'insufficient_data',
                    'samples': len(metrics)
                }
            
            # Extract data
            timestamps = [m[0] for m in metrics]
            values = np.array([m[1] for m in metrics])
            times = np.array([(t - timestamps[0]).total_seconds() / 86400 for t in timestamps])
            
            # Fit trend model
            if self.method == 'linear_regression':
                slope, intercept, _, _, std_err = stats.linregress(times, values)
                
                # Generate forecast times
                last_time = times[-1]
                forecast_times = np.arange(last_time + 1, last_time + forecast_days + 1)
                
                # Calculate forecast
                forecast_values = slope * forecast_times + intercept
                
                # Calculate confidence intervals
                t_stat = stats.t.ppf((1 + confidence_level) / 2, len(times) - 2)
                margin = t_stat * std_err * np.sqrt(1 + 1/len(times) + 
                    (forecast_times - np.mean(times))**2 / np.sum((times - np.mean(times))**2))
                
                lower_bound = forecast_values - margin
                upper_bound = forecast_values + margin
                
            else:
                # Use exponential smoothing for other methods
                results = self._exponential_smoothing_trend(times, values)
                last_level = results['level'][-1]
                last_trend = results['trend'][-1]
                
                # Generate forecast
                forecast_values = []
                for i in range(1, forecast_days + 1):
                    forecast_values.append(last_level + i * last_trend)
                
                forecast_values = np.array(forecast_values)
                
                # Simple confidence intervals based on historical variance
                residual_std = np.std(values - results['smoothed_values'])
                z_score = stats.norm.ppf((1 + confidence_level) / 2)
                margin = z_score * residual_std * np.sqrt(np.arange(1, forecast_days + 1))
                
                lower_bound = forecast_values - margin
                upper_bound = forecast_values + margin
            
            # Generate forecast dates
            last_date = timestamps[-1]
            forecast_dates = [
                last_date + timedelta(days=i) 
                for i in range(1, forecast_days + 1)
            ]
            
            return {
                'status': 'success',
                'platform': platform,
                'metric_type': metric_type,
                'historical_samples': len(metrics),
                'forecast_method': self.method,
                'forecast_dates': forecast_dates,
                'forecast_values': forecast_values.tolist(),
                'confidence_level': confidence_level,
                'confidence_intervals': {
                    'lower': lower_bound.tolist(),
                    'upper': upper_bound.tolist()
                },
                'expected_change': float(forecast_values[-1] - values[-1]),
                'expected_change_percent': float(
                    (forecast_values[-1] - values[-1]) / values[-1] * 100
                ) if values[-1] > 0 else 0
            }