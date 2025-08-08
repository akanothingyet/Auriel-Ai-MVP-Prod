"""
Trend Detector
==============

Detects emerging trends and patterns in viral content over time.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller
import torch
from datetime import datetime, timedelta
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

from ..features.feature_vector import FeatureVector
import logging

logger = logging.getLogger(__name__)


class TrendDetector:
    """Detects and analyzes trends in content patterns over time."""
    
    def __init__(self):
        """Initialize trend detector."""
        self.trend_history = {}
        self.pattern_timeseries = defaultdict(list)
        self.trend_models = {}
        self.trend_categories = {
            'visual_style': 'Visual aesthetics and filters',
            'audio_trend': 'Music and sound patterns',
            'content_format': 'Video structure and format',
            'engagement_pattern': 'User interaction patterns',
            'hashtag_trend': 'Hashtag usage patterns',
            'duration_trend': 'Content length preferences',
            'emotion_trend': 'Emotional content patterns'
        }
        
        # Trend detection parameters
        self.min_samples = 10
        self.trend_window = 7  # days
        self.significance_threshold = 0.05
        
        # Trend strength thresholds
        self.trend_strength = {
            'emerging': 0.3,
            'growing': 0.5,
            'peaking': 0.8,
            'declining': -0.3,
            'fading': -0.5
        }
    
    def analyze_trend(self, 
                     content_id: str,
                     features: Dict[str, np.ndarray],
                     metrics: Dict[str, float],
                     timestamp: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Analyze content for trend patterns.
        
        Args:
            content_id: Unique content identifier
            features: Feature arrays
            metrics: Performance metrics
            timestamp: Content timestamp
            
        Returns:
            Trend analysis results
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Store data point
        self._store_trend_data(content_id, features, metrics, timestamp)
        
        # Detect current trends
        current_trends = self._detect_current_trends()
        
        # Analyze trend alignment
        trend_alignment = self._analyze_trend_alignment(features, current_trends)
        
        # Predict trend direction
        trend_predictions = self._predict_trend_direction(features)
        
        # Identify emerging patterns
        emerging_patterns = self._identify_emerging_patterns()
        
        analysis = {
            'timestamp': timestamp.isoformat(),
            'current_trends': current_trends,
            'trend_alignment': trend_alignment,
            'trend_predictions': trend_predictions,
            'emerging_patterns': emerging_patterns,
            'trend_score': self._calculate_trend_score(trend_alignment),
            'recommendations': self._generate_trend_recommendations(
                trend_alignment, trend_predictions
            )
        }
        
        return analysis
    
    def _store_trend_data(self, 
                         content_id: str,
                         features: Dict[str, np.ndarray],
                         metrics: Dict[str, float],
                         timestamp: datetime):
        """Store trend data for time series analysis."""
        # Extract trend-relevant features
        trend_features = self._extract_trend_features(features)
        
        # Store in history
        self.trend_history[content_id] = {
            'timestamp': timestamp,
            'features': trend_features,
            'metrics': metrics,
            'raw_features': features
        }
        
        # Update time series
        for category, value in trend_features.items():
            self.pattern_timeseries[category].append({
                'timestamp': timestamp,
                'value': value,
                'performance': metrics.get('engagement_score', 0.0)
            })
        
        # Maintain window size
        self._cleanup_old_data()
    
    def _extract_trend_features(self, features: Dict[str, np.ndarray]) -> Dict[str, float]:
        """Extract trend-relevant features from raw features."""
        trend_features = {}
        
        # Visual style trends
        if 'visual_features' in features:
            visual_array = features['visual_features']
            trend_features['visual_brightness'] = float(np.mean(visual_array))
            trend_features['visual_contrast'] = float(np.std(visual_array))
            trend_features['visual_complexity'] = float(
                np.sum(np.abs(np.diff(visual_array))) / len(visual_array)
            )
        
        # Audio trends
        if 'audio_features' in features:
            audio_array = features['audio_features']
            trend_features['audio_energy'] = float(np.mean(audio_array ** 2))
            trend_features['audio_tempo'] = self._estimate_tempo(audio_array)
            trend_features['audio_variation'] = float(np.std(audio_array))
        
        # Temporal patterns
        if 'temporal_features' in features:
            temporal_array = features['temporal_features']
            trend_features['pacing_speed'] = float(
                np.mean(np.abs(np.diff(temporal_array)))
            )
            trend_features['content_density'] = float(np.mean(temporal_array))
        
        # Emotion trends
        if 'emotion_features' in features:
            emotion_array = features['emotion_features']
            if emotion_array.size > 0:
                trend_features['emotion_intensity'] = float(np.max(emotion_array))
                trend_features['emotion_variety'] = float(
                    len(np.where(emotion_array > 0.3)[0]) / len(emotion_array)
                )
        
        return trend_features
    
    def _estimate_tempo(self, audio_features: np.ndarray) -> float:
        """Estimate tempo from audio features."""
        # Simplified tempo estimation
        # In practice, would use librosa.beat.tempo or similar
        
        # Calculate autocorrelation
        if len(audio_features) < 100:
            return 120.0  # Default BPM
        
        # Find peaks in autocorrelation
        autocorr = np.correlate(audio_features, audio_features, mode='same')
        
        # Find dominant frequency
        peaks = self._find_peaks(autocorr[len(autocorr)//2:])
        
        if peaks:
            # Convert to BPM (assuming 30fps)
            avg_peak_distance = np.mean(np.diff(peaks))
            bpm = 60.0 * 30.0 / avg_peak_distance
            return float(np.clip(bpm, 60, 200))
        
        return 120.0
    
    def _find_peaks(self, signal: np.ndarray, threshold: float = 0.7) -> List[int]:
        """Find peaks in signal."""
        peaks = []
        signal_max = np.max(signal)
        
        for i in range(1, len(signal) - 1):
            if (signal[i] > signal[i-1] and 
                signal[i] > signal[i+1] and 
                signal[i] > threshold * signal_max):
                peaks.append(i)
        
        return peaks
    
    def _detect_current_trends(self) -> List[Dict[str, Any]]:
        """Detect current trending patterns."""
        trends = []
        
        for category, timeseries in self.pattern_timeseries.items():
            if len(timeseries) < self.min_samples:
                continue
            
            # Get recent data
            recent_data = self._get_recent_data(timeseries, self.trend_window)
            
            if len(recent_data) < 3:
                continue
            
            # Analyze trend
            trend_info = self._analyze_timeseries_trend(recent_data, category)
            
            if trend_info['is_significant']:
                trends.append(trend_info)
        
        # Sort by strength
        trends.sort(key=lambda x: abs(x['strength']), reverse=True)
        
        return trends[:10]  # Top 10 trends
    
    def _get_recent_data(self, timeseries: List[Dict], 
                        window_days: int) -> List[Dict]:
        """Get recent data within time window."""
        cutoff = datetime.now() - timedelta(days=window_days)
        return [item for item in timeseries if item['timestamp'] >= cutoff]
    
    def _analyze_timeseries_trend(self, data: List[Dict], 
                                 category: str) -> Dict[str, Any]:
        """Analyze trend in time series data."""
        # Sort by timestamp
        data = sorted(data, key=lambda x: x['timestamp'])
        
        # Extract values and timestamps
        timestamps = [d['timestamp'] for d in data]
        values = [d['value'] for d in data]
        performance = [d['performance'] for d in data]
        
        # Convert timestamps to numeric (hours since first)
        time_numeric = [(t - timestamps[0]).total_seconds() / 3600 for t in timestamps]
        
        # Fit trend line
        X = np.array(time_numeric).reshape(-1, 1)
        y = np.array(values)
        
        model = LinearRegression()
        model.fit(X, y)
        
        # Calculate trend strength
        slope = model.coef_[0]
        r_squared = model.score(X, y)
        
        # Normalize slope by value range
        value_range = np.max(values) - np.min(values)
        if value_range > 0:
            normalized_slope = slope / value_range
        else:
            normalized_slope = 0
        
        # Determine trend type
        trend_type = self._categorize_trend(normalized_slope)
        
        # Check if trend correlates with performance
        perf_correlation = np.corrcoef(values, performance)[0, 1]
        
        return {
            'category': category,
            'trend_type': trend_type,
            'strength': float(normalized_slope),
            'confidence': float(r_squared),
            'performance_correlation': float(perf_correlation),
            'is_significant': r_squared > 0.5 and abs(normalized_slope) > 0.1,
            'sample_size': len(data),
            'latest_value': float(values[-1]),
            'value_change': float(values[-1] - values[0]),
            'description': self.trend_categories.get(category, category)
        }
    
    def _categorize_trend(self, slope: float) -> str:
        """Categorize trend based on slope."""
        if slope >= self.trend_strength['peaking']:
            return 'peaking'
        elif slope >= self.trend_strength['growing']:
            return 'growing'
        elif slope >= self.trend_strength['emerging']:
            return 'emerging'
        elif slope <= self.trend_strength['fading']:
            return 'fading'
        elif slope <= self.trend_strength['declining']:
            return 'declining'
        else:
            return 'stable'
    
    def _analyze_trend_alignment(self, 
                               features: Dict[str, np.ndarray],
                               current_trends: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze how well content aligns with current trends."""
        alignment_scores = {}
        total_alignment = 0.0
        
        # Extract current feature values
        current_features = self._extract_trend_features(features)
        
        for trend in current_trends:
            category = trend['category']
            
            if category in current_features:
                # Calculate distance from trend
                trend_value = trend['latest_value']
                current_value = current_features[category]
                
                # Normalize distance
                distance = abs(trend_value - current_value) / (trend_value + 1e-6)
                alignment = 1.0 - min(1.0, distance)
                
                # Weight by trend strength and performance correlation
                weighted_alignment = (
                    alignment * 
                    abs(trend['strength']) * 
                    max(0, trend['performance_correlation'])
                )
                
                alignment_scores[category] = {
                    'alignment': float(alignment),
                    'weighted_score': float(weighted_alignment),
                    'trend_direction': trend['trend_type'],
                    'recommendation': self._get_alignment_recommendation(
                        alignment, trend['trend_type']
                    )
                }
                
                total_alignment += weighted_alignment
        
        return {
            'alignment_scores': alignment_scores,
            'total_alignment': float(total_alignment / max(1, len(alignment_scores))),
            'aligned_trends': len([s for s in alignment_scores.values() 
                                 if s['alignment'] > 0.7]),
            'misaligned_trends': len([s for s in alignment_scores.values() 
                                    if s['alignment'] < 0.3])
        }
    
    def _get_alignment_recommendation(self, alignment: float, 
                                    trend_type: str) -> str:
        """Get recommendation based on alignment and trend type."""
        if alignment > 0.8:
            if trend_type in ['growing', 'peaking']:
                return "Well-aligned with growing trend - maintain approach"
            elif trend_type in ['declining', 'fading']:
                return "Aligned with declining trend - consider pivoting"
        elif alignment < 0.3:
            if trend_type in ['growing', 'peaking']:
                return "Missing growing trend - adapt to capture opportunity"
            elif trend_type in ['declining', 'fading']:
                return "Avoiding declining trend - good positioning"
        
        return "Moderate alignment - monitor trend development"
    
    def _predict_trend_direction(self, 
                               features: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Predict future trend direction for content features."""
        predictions = {}
        current_features = self._extract_trend_features(features)
        
        for category, value in current_features.items():
            if category not in self.pattern_timeseries:
                continue
            
            timeseries = self.pattern_timeseries[category]
            if len(timeseries) < self.min_samples:
                continue
            
            # Prepare data for prediction
            recent_data = self._get_recent_data(timeseries, self.trend_window * 2)
            
            if len(recent_data) < 5:
                continue
            
            # Time series analysis
            ts_analysis = self._analyze_time_series_pattern(recent_data)
            
            # Make prediction
            prediction = self._make_trend_prediction(ts_analysis, value)
            
            predictions[category] = prediction
        
        return predictions
    
    def _analyze_time_series_pattern(self, data: List[Dict]) -> Dict[str, Any]:
        """Analyze time series for patterns."""
        # Sort by timestamp
        data = sorted(data, key=lambda x: x['timestamp'])
        
        # Create pandas series
        timestamps = [d['timestamp'] for d in data]
        values = [d['value'] for d in data]
        
        ts = pd.Series(values, index=timestamps)
        
        # Basic statistics
        analysis = {
            'mean': float(ts.mean()),
            'std': float(ts.std()),
            'trend': self._calculate_trend_component(ts),
            'volatility': float(ts.std() / ts.mean()) if ts.mean() > 0 else 0
        }
        
        # Check for seasonality (if enough data)
        if len(ts) >= 14:  # At least 2 weeks
            try:
                # Simplified seasonality check
                analysis['has_weekly_pattern'] = self._check_weekly_pattern(ts)
            except Exception:
                analysis['has_weekly_pattern'] = False
        
        # Momentum
        if len(values) >= 3:
            recent_change = values[-1] - values[-3]
            analysis['momentum'] = float(recent_change / (values[-3] + 1e-6))
        else:
            analysis['momentum'] = 0.0
        
        return analysis
    
    def _calculate_trend_component(self, ts: pd.Series) -> float:
        """Calculate trend component of time series."""
        if len(ts) < 3:
            return 0.0
        
        # Simple linear trend
        X = np.arange(len(ts)).reshape(-1, 1)
        y = ts.values
        
        model = LinearRegression()
        model.fit(X, y)
        
        return float(model.coef_[0])
    
    def _check_weekly_pattern(self, ts: pd.Series) -> bool:
        """Check for weekly seasonality pattern."""
        try:
            # Group by day of week
            ts.index = pd.to_datetime(ts.index)
            weekly_mean = ts.groupby(ts.index.dayofweek).mean()
            
            # Check if variation is significant
            weekly_std = weekly_mean.std()
            overall_std = ts.std()
            
            return weekly_std > overall_std * 0.5
        except Exception:
            return False
    
    def _make_trend_prediction(self, ts_analysis: Dict[str, Any], 
                             current_value: float) -> Dict[str, Any]:
        """Make trend prediction based on time series analysis."""
        # Calculate expected direction
        trend = ts_analysis['trend']
        momentum = ts_analysis['momentum']
        volatility = ts_analysis['volatility']
        
        # Combine signals
        direction_score = trend * 0.6 + momentum * 0.4
        
        # Determine prediction
        if direction_score > 0.1:
            direction = 'increasing'
            confidence = min(0.9, abs(direction_score))
        elif direction_score < -0.1:
            direction = 'decreasing'
            confidence = min(0.9, abs(direction_score))
        else:
            direction = 'stable'
            confidence = 1.0 - volatility
        
        # Expected value
        expected_change = direction_score * ts_analysis['std']
        expected_value = current_value + expected_change
        
        return {
            'direction': direction,
            'confidence': float(confidence),
            'expected_value': float(expected_value),
            'volatility': float(volatility),
            'time_horizon': '7_days',
            'factors': {
                'trend_strength': float(trend),
                'momentum': float(momentum),
                'has_pattern': ts_analysis.get('has_weekly_pattern', False)
            }
        }
    
    def _identify_emerging_patterns(self) -> List[Dict[str, Any]]:
        """Identify new emerging patterns."""
        emerging = []
        
        for category, timeseries in self.pattern_timeseries.items():
            if len(timeseries) < 5:
                continue
            
            # Look for recent acceleration
            recent = self._get_recent_data(timeseries, 3)
            older = self._get_recent_data(timeseries, 7)
            
            if len(recent) < 2 or len(older) < 4:
                continue
            
            # Calculate growth rates
            recent_values = [d['value'] for d in recent]
            older_values = [d['value'] for d in older[:len(older)//2]]
            
            recent_mean = np.mean(recent_values)
            older_mean = np.mean(older_values)
            
            if older_mean > 0:
                growth_rate = (recent_mean - older_mean) / older_mean
                
                # Check if accelerating
                if growth_rate > 0.3:  # 30% growth
                    # Check performance correlation
                    recent_perf = [d['performance'] for d in recent]
                    perf_correlation = np.corrcoef(recent_values, recent_perf)[0, 1]
                    
                    if perf_correlation > 0.5:
                        emerging.append({
                            'pattern': category,
                            'growth_rate': float(growth_rate),
                            'performance_correlation': float(perf_correlation),
                            'current_value': float(recent_mean),
                            'sample_size': len(recent),
                            'description': f"Emerging pattern in {self.trend_categories.get(category, category)}"
                        })
        
        # Sort by growth rate
        emerging.sort(key=lambda x: x['growth_rate'], reverse=True)
        
        return emerging[:5]  # Top 5 emerging patterns
    
    def _calculate_trend_score(self, trend_alignment: Dict[str, Any]) -> float:
        """Calculate overall trend score."""
        # Base score on alignment
        base_score = trend_alignment['total_alignment']
        
        # Bonus for aligned growing trends
        aligned_growing = sum(
            1 for scores in trend_alignment['alignment_scores'].values()
            if scores['alignment'] > 0.7 and 
            scores['trend_direction'] in ['growing', 'emerging', 'peaking']
        )
        
        # Penalty for aligned declining trends
        aligned_declining = sum(
            1 for scores in trend_alignment['alignment_scores'].values()
            if scores['alignment'] > 0.7 and 
            scores['trend_direction'] in ['declining', 'fading']
        )
        
        # Calculate final score
        score = base_score + (aligned_growing * 0.1) - (aligned_declining * 0.15)
        
        return float(np.clip(score, 0.0, 1.0))
    
    def _generate_trend_recommendations(self, 
                                      trend_alignment: Dict[str, Any],
                                      trend_predictions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate recommendations based on trend analysis."""
        recommendations = []
        
        # Check for missed opportunities
        for category, alignment in trend_alignment['alignment_scores'].items():
            if alignment['alignment'] < 0.5 and alignment['trend_direction'] in ['growing', 'peaking']:
                recommendations.append({
                    'type': 'opportunity',
                    'category': category,
                    'action': f"Adapt to growing {self.trend_categories.get(category, category)} trend",
                    'priority': 'high',
                    'expected_impact': 'positive'
                })
        
        # Check for risks
        for category, alignment in trend_alignment['alignment_scores'].items():
            if alignment['alignment'] > 0.7 and alignment['trend_direction'] in ['declining', 'fading']:
                recommendations.append({
                    'type': 'risk',
                    'category': category,
                    'action': f"Pivot away from declining {self.trend_categories.get(category, category)} trend",
                    'priority': 'medium',
                    'expected_impact': 'preventive'
                })
        
        # Check predictions
        for category, prediction in trend_predictions.items():
            if prediction['direction'] == 'increasing' and prediction['confidence'] > 0.7:
                recommendations.append({
                    'type': 'forecast',
                    'category': category,
                    'action': f"Prepare for increasing {self.trend_categories.get(category, category)}",
                    'priority': 'medium',
                    'expected_impact': 'positive'
                })
        
        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 3))
        
        return recommendations[:5]  # Top 5 recommendations
    
    def _cleanup_old_data(self):
        """Remove old data outside analysis window."""
        cutoff = datetime.now() - timedelta(days=30)
        
        # Clean trend history
        self.trend_history = {
            cid: data for cid, data in self.trend_history.items()
            if data['timestamp'] >= cutoff
        }
        
        # Clean time series
        for category in self.pattern_timeseries:
            self.pattern_timeseries[category] = [
                item for item in self.pattern_timeseries[category]
                if item['timestamp'] >= cutoff
            ]
    
    def get_trend_report(self, time_period: int = 7) -> Dict[str, Any]:
        """
        Generate comprehensive trend report.
        
        Args:
            time_period: Time period in days
            
        Returns:
            Trend report
        """
        current_trends = self._detect_current_trends()
        emerging_patterns = self._identify_emerging_patterns()
        
        # Categorize trends
        trend_summary = {
            'growing': [],
            'stable': [],
            'declining': []
        }
        
        for trend in current_trends:
            if trend['trend_type'] in ['emerging', 'growing', 'peaking']:
                trend_summary['growing'].append(trend)
            elif trend['trend_type'] in ['declining', 'fading']:
                trend_summary['declining'].append(trend)
            else:
                trend_summary['stable'].append(trend)
        
        # Performance insights
        high_performing_trends = [
            t for t in current_trends 
            if t['performance_correlation'] > 0.6
        ]
        
        return {
            'report_date': datetime.now().isoformat(),
            'time_period_days': time_period,
            'total_trends_tracked': len(self.pattern_timeseries),
            'significant_trends': len(current_trends),
            'trend_summary': trend_summary,
            'emerging_patterns': emerging_patterns,
            'high_performing_trends': high_performing_trends,
            'data_points': sum(len(ts) for ts in self.pattern_timeseries.values()),
            'recommendations': self._generate_strategic_recommendations(
                trend_summary, emerging_patterns
            )
        }
    
    def _generate_strategic_recommendations(self, 
                                          trend_summary: Dict[str, List],
                                          emerging_patterns: List[Dict]) -> List[str]:
        """Generate strategic recommendations from trend analysis."""
        recommendations = []
        
        # Growing trends
        if trend_summary['growing']:
            top_growing = sorted(
                trend_summary['growing'], 
                key=lambda x: x['strength'], 
                reverse=True
            )[:3]
            
            for trend in top_growing:
                recommendations.append(
                    f"Leverage {trend['trend_type']} trend in {trend['description']}"
                )
        
        # Emerging patterns
        if emerging_patterns:
            top_emerging = emerging_patterns[0]
            recommendations.append(
                f"Early adopt emerging pattern: {top_emerging['description']} "
                f"(+{top_emerging['growth_rate']*100:.0f}% growth)"
            )
        
        # Declining trends
        declining_with_high_correlation = [
            t for t in trend_summary['declining']
            if abs(t['performance_correlation']) > 0.5
        ]
        
        if declining_with_high_correlation:
            recommendations.append(
                "Reduce focus on declining high-impact trends: " +
                ", ".join([t['description'] for t in declining_with_high_correlation[:2]])
            )
        
        return recommendations