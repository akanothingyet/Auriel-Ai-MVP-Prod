"""
Improvement Tracker
===================

Tracks model improvements and learning progress over time.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict
import json
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LinearRegression

import logging

logger = logging.getLogger(__name__)


class ImprovementTracker:
    """Tracks and analyzes model improvements over time."""
    
    def __init__(self, storage_path: Optional[Path] = None):
        """
        Initialize improvement tracker.
        
        Args:
            storage_path: Path for storing tracking data
        """
        self.storage_path = Path(storage_path) if storage_path else Path("data/improvements")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Improvement history
        self.improvement_history = defaultdict(list)
        
        # Metrics baselines
        self.baselines = {}
        
        # Learning curves
        self.learning_curves = defaultdict(lambda: defaultdict(list))
        
        # Improvement milestones
        self.milestones = defaultdict(list)
        
        # Load existing data
        self._load_history()
    
    def _load_history(self):
        """Load improvement history from disk."""
        history_file = self.storage_path / "improvement_history.json"
        
        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    data = json.load(f)
                
                self.improvement_history = defaultdict(list, data.get('history', {}))
                self.baselines = data.get('baselines', {})
                self.milestones = defaultdict(list, data.get('milestones', {}))
                
                # Reconstruct learning curves
                for model_name, history in self.improvement_history.items():
                    for record in history:
                        for metric, value in record.get('metrics', {}).items():
                            self.learning_curves[model_name][metric].append({
                                'timestamp': record['timestamp'],
                                'value': value,
                                'version': record.get('version', 'unknown')
                            })
                
                logger.info(f"Loaded improvement history for {len(self.improvement_history)} models")
                
            except Exception as e:
                logger.error(f"Failed to load improvement history: {e}")
    
    def _save_history(self):
        """Save improvement history to disk."""
        history_file = self.storage_path / "improvement_history.json"
        
        data = {
            'history': dict(self.improvement_history),
            'baselines': self.baselines,
            'milestones': dict(self.milestones),
            'updated_at': datetime.now().isoformat()
        }
        
        try:
            with open(history_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save improvement history: {e}")
    
    def record_improvement(self,
                          model_name: str,
                          version: str,
                          metrics: Dict[str, float],
                          training_info: Optional[Dict[str, Any]] = None,
                          metadata: Optional[Dict[str, Any]] = None):
        """
        Record a model improvement.
        
        Args:
            model_name: Model identifier
            version: Model version
            metrics: Performance metrics
            training_info: Training information
            metadata: Additional metadata
        """
        # Create improvement record
        record = {
            'timestamp': datetime.now().isoformat(),
            'version': version,
            'metrics': metrics,
            'training_info': training_info or {},
            'metadata': metadata or {}
        }
        
        # Calculate improvements
        if model_name in self.baselines:
            improvements = {}
            for metric, value in metrics.items():
                if metric in self.baselines[model_name]:
                    baseline = self.baselines[model_name][metric]
                    improvement = ((value - baseline) / baseline * 100) if baseline != 0 else 0
                    improvements[metric] = improvement
            
            record['improvements'] = improvements
            
            # Check for milestones
            self._check_milestones(model_name, improvements)
        else:
            # Set initial baseline
            self.baselines[model_name] = metrics.copy()
            record['is_baseline'] = True
        
        # Store record
        self.improvement_history[model_name].append(record)
        
        # Update learning curves
        for metric, value in metrics.items():
            self.learning_curves[model_name][metric].append({
                'timestamp': record['timestamp'],
                'value': value,
                'version': version
            })
        
        # Save to disk
        self._save_history()
        
        logger.info(
            f"Recorded improvement for {model_name} v{version}: "
            f"{', '.join(f'{k}={v:.4f}' for k, v in metrics.items())}"
        )
    
    def _check_milestones(self, model_name: str, improvements: Dict[str, float]):
        """Check and record milestones."""
        milestones_config = {
            'small_improvement': 5,     # 5% improvement
            'medium_improvement': 10,   # 10% improvement
            'large_improvement': 20,    # 20% improvement
            'breakthrough': 50          # 50% improvement
        }
        
        for metric, improvement in improvements.items():
            for milestone_name, threshold in milestones_config.items():
                if improvement >= threshold:
                    # Check if milestone already achieved
                    existing = [
                        m for m in self.milestones[model_name]
                        if m['metric'] == metric and m['type'] == milestone_name
                    ]
                    
                    if not existing:
                        milestone = {
                            'timestamp': datetime.now().isoformat(),
                            'type': milestone_name,
                            'metric': metric,
                            'improvement': improvement,
                            'threshold': threshold
                        }
                        
                        self.milestones[model_name].append(milestone)
                        
                        logger.info(
                            f"Milestone achieved for {model_name}: "
                            f"{milestone_name} on {metric} ({improvement:.1f}%)"
                        )
    
    def get_improvement_summary(self, 
                              model_name: str,
                              time_period: Optional[int] = None) -> Dict[str, Any]:
        """
        Get improvement summary for a model.
        
        Args:
            model_name: Model identifier
            time_period: Time period in days (None for all time)
            
        Returns:
            Improvement summary
        """
        if model_name not in self.improvement_history:
            return {'status': 'no_data'}
        
        history = self.improvement_history[model_name]
        
        # Filter by time period
        if time_period:
            cutoff = datetime.now() - timedelta(days=time_period)
            history = [
                h for h in history
                if datetime.fromisoformat(h['timestamp']) >= cutoff
            ]
        
        if not history:
            return {'status': 'no_data_in_period'}
        
        # Calculate summary statistics
        summary = {
            'model_name': model_name,
            'total_versions': len(set(h['version'] for h in history)),
            'total_updates': len(history),
            'time_period_days': time_period,
            'metrics': {}
        }
        
        # Analyze each metric
        for metric in self.learning_curves[model_name]:
            curve = self.learning_curves[model_name][metric]
            
            if time_period:
                curve = [
                    p for p in curve
                    if datetime.fromisoformat(p['timestamp']) >= cutoff
                ]
            
            if curve:
                values = [p['value'] for p in curve]
                
                # Calculate statistics
                metric_summary = {
                    'current_value': values[-1],
                    'baseline_value': self.baselines[model_name].get(metric, values[0]),
                    'best_value': max(values),
                    'worst_value': min(values),
                    'mean_value': np.mean(values),
                    'std_value': np.std(values),
                    'trend': self._calculate_trend(curve),
                    'total_improvement': self._calculate_total_improvement(
                        model_name, metric, values
                    )
                }
                
                summary['metrics'][metric] = metric_summary
        
        # Add milestones
        summary['milestones'] = [
            m for m in self.milestones[model_name]
            if not time_period or datetime.fromisoformat(m['timestamp']) >= cutoff
        ]
        
        return summary
    
    def _calculate_trend(self, curve: List[Dict[str, Any]]) -> str:
        """Calculate trend direction."""
        if len(curve) < 3:
            return 'insufficient_data'
        
        # Extract timestamps and values
        timestamps = [datetime.fromisoformat(p['timestamp']).timestamp() for p in curve]
        values = [p['value'] for p in curve]
        
        # Normalize timestamps
        timestamps = np.array(timestamps)
        timestamps = (timestamps - timestamps[0]) / (timestamps[-1] - timestamps[0] + 1)
        
        # Fit linear regression
        X = timestamps.reshape(-1, 1)
        y = np.array(values)
        
        model = LinearRegression()
        model.fit(X, y)
        
        slope = model.coef_[0]
        
        # Determine trend
        if slope > 0.01:
            return 'improving'
        elif slope < -0.01:
            return 'degrading'
        else:
            return 'stable'
    
    def _calculate_total_improvement(self, 
                                   model_name: str,
                                   metric: str,
                                   values: List[float]) -> float:
        """Calculate total improvement from baseline."""
        baseline = self.baselines[model_name].get(metric, values[0])
        current = values[-1]
        
        if baseline == 0:
            return 0.0
        
        return ((current - baseline) / baseline) * 100
    
    def generate_learning_curves(self, 
                               model_name: str,
                               metrics: Optional[List[str]] = None,
                               save_path: Optional[Path] = None) -> Optional[Path]:
        """
        Generate learning curve plots.
        
        Args:
            model_name: Model identifier
            metrics: Metrics to plot (None for all)
            save_path: Path to save plot
            
        Returns:
            Path to saved plot or None
        """
        if model_name not in self.learning_curves:
            logger.error(f"No learning curves for model {model_name}")
            return None
        
        curves = self.learning_curves[model_name]
        
        if not metrics:
            metrics = list(curves.keys())
        
        # Create figure
        fig, axes = plt.subplots(
            len(metrics), 1,
            figsize=(10, 4 * len(metrics)),
            squeeze=False
        )
        
        for idx, metric in enumerate(metrics):
            if metric not in curves:
                continue
            
            ax = axes[idx, 0]
            
            # Extract data
            data = curves[metric]
            timestamps = [datetime.fromisoformat(d['timestamp']) for d in data]
            values = [d['value'] for d in data]
            
            # Plot curve
            ax.plot(timestamps, values, 'b-', linewidth=2, label=metric)
            
            # Add baseline
            if model_name in self.baselines and metric in self.baselines[model_name]:
                baseline = self.baselines[model_name][metric]
                ax.axhline(y=baseline, color='r', linestyle='--', label='Baseline')
            
            # Add version markers
            versions = {}
            for point in data:
                version = point['version']
                if version not in versions:
                    versions[version] = []
                versions[version].append((
                    datetime.fromisoformat(point['timestamp']),
                    point['value']
                ))
            
            # Plot version changes
            for version, points in versions.items():
                if len(points) > 0:
                    x, y = points[0]
                    ax.scatter([x], [y], s=100, alpha=0.7, label=f'v{version}')
            
            # Formatting
            ax.set_xlabel('Time')
            ax.set_ylabel(metric)
            ax.set_title(f'{model_name} - {metric} Learning Curve')
            ax.legend()
            ax.grid(True, alpha=0.3)
            
            # Rotate x-axis labels
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        
        # Save plot
        if save_path is None:
            save_path = self.storage_path / f"{model_name}_learning_curves.png"
        
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Generated learning curves for {model_name}: {save_path}")
        
        return save_path
    
    def compare_models(self, 
                      model_names: List[str],
                      metric: str,
                      time_period: Optional[int] = None) -> Dict[str, Any]:
        """
        Compare improvements across multiple models.
        
        Args:
            model_names: Models to compare
            metric: Metric to compare
            time_period: Time period in days
            
        Returns:
            Comparison results
        """
        comparison = {
            'metric': metric,
            'time_period_days': time_period,
            'models': {}
        }
        
        for model_name in model_names:
            summary = self.get_improvement_summary(model_name, time_period)
            
            if summary.get('status') == 'no_data':
                comparison['models'][model_name] = {'status': 'no_data'}
                continue
            
            if metric in summary.get('metrics', {}):
                metric_data = summary['metrics'][metric]
                
                comparison['models'][model_name] = {
                    'current_value': metric_data['current_value'],
                    'baseline_value': metric_data['baseline_value'],
                    'total_improvement': metric_data['total_improvement'],
                    'trend': metric_data['trend'],
                    'versions': summary['total_versions']
                }
            else:
                comparison['models'][model_name] = {'status': 'metric_not_found'}
        
        # Rank models
        valid_models = [
            (name, data) for name, data in comparison['models'].items()
            if 'current_value' in data
        ]
        
        if valid_models:
            # Sort by current value (higher is better)
            valid_models.sort(key=lambda x: x[1]['current_value'], reverse=True)
            
            comparison['rankings'] = {
                'by_current_value': [name for name, _ in valid_models],
                'by_improvement': sorted(
                    valid_models,
                    key=lambda x: x[1]['total_improvement'],
                    reverse=True
                )
            }
        
        return comparison
    
    def get_improvement_velocity(self, 
                               model_name: str,
                               metric: str,
                               window_days: int = 30) -> Dict[str, Any]:
        """
        Calculate improvement velocity (rate of improvement).
        
        Args:
            model_name: Model identifier
            metric: Metric to analyze
            window_days: Window size in days
            
        Returns:
            Velocity analysis
        """
        if model_name not in self.learning_curves:
            return {'status': 'no_data'}
        
        if metric not in self.learning_curves[model_name]:
            return {'status': 'metric_not_found'}
        
        curve = self.learning_curves[model_name][metric]
        
        # Calculate velocities for sliding windows
        velocities = []
        window_td = timedelta(days=window_days)
        
        for i in range(len(curve)):
            current_time = datetime.fromisoformat(curve[i]['timestamp'])
            window_start = current_time - window_td
            
            # Get points in window
            window_points = [
                p for p in curve[:i+1]
                if datetime.fromisoformat(p['timestamp']) >= window_start
            ]
            
            if len(window_points) >= 2:
                # Calculate improvement rate
                time_span = (
                    datetime.fromisoformat(window_points[-1]['timestamp']) -
                    datetime.fromisoformat(window_points[0]['timestamp'])
                ).total_seconds() / 86400  # Days
                
                if time_span > 0:
                    value_change = window_points[-1]['value'] - window_points[0]['value']
                    velocity = value_change / time_span  # Units per day
                    
                    velocities.append({
                        'timestamp': current_time.isoformat(),
                        'velocity': velocity,
                        'window_days': time_span
                    })
        
        if not velocities:
            return {'status': 'insufficient_data'}
        
        # Calculate statistics
        velocity_values = [v['velocity'] for v in velocities]
        
        return {
            'model_name': model_name,
            'metric': metric,
            'window_days': window_days,
            'current_velocity': velocities[-1]['velocity'],
            'avg_velocity': np.mean(velocity_values),
            'max_velocity': max(velocity_values),
            'min_velocity': min(velocity_values),
            'velocity_trend': 'accelerating' if velocities[-1]['velocity'] > np.mean(velocity_values) else 'decelerating',
            'recent_velocities': velocities[-10:]  # Last 10 measurements
        }
    
    def predict_future_performance(self, 
                                 model_name: str,
                                 metric: str,
                                 days_ahead: int = 30) -> Dict[str, Any]:
        """
        Predict future performance based on historical trends.
        
        Args:
            model_name: Model identifier
            metric: Metric to predict
            days_ahead: Days to predict ahead
            
        Returns:
            Prediction results
        """
        if model_name not in self.learning_curves:
            return {'status': 'no_data'}
        
        if metric not in self.learning_curves[model_name]:
            return {'status': 'metric_not_found'}
        
        curve = self.learning_curves[model_name][metric]
        
        if len(curve) < 5:
            return {'status': 'insufficient_history'}
        
        # Prepare data for regression
        timestamps = [datetime.fromisoformat(p['timestamp']).timestamp() for p in curve]
        values = [p['value'] for p in curve]
        
        # Normalize timestamps
        start_time = timestamps[0]
        X = np.array([(t - start_time) / 86400 for t in timestamps]).reshape(-1, 1)  # Days
        y = np.array(values)
        
        # Fit models
        # Linear model
        linear_model = LinearRegression()
        linear_model.fit(X, y)
        
        # Polynomial model (degree 2)
        from sklearn.preprocessing import PolynomialFeatures
        poly_features = PolynomialFeatures(degree=2)
        X_poly = poly_features.fit_transform(X)
        poly_model = LinearRegression()
        poly_model.fit(X_poly, y)
        
        # Make predictions
        future_days = X[-1, 0] + days_ahead
        X_future = np.array([[future_days]])
        X_future_poly = poly_features.transform(X_future)
        
        linear_pred = linear_model.predict(X_future)[0]
        poly_pred = poly_model.predict(X_future_poly)[0]
        
        # Calculate confidence based on R-squared
        linear_r2 = linear_model.score(X, y)
        poly_r2 = poly_model.score(X_poly, y)
        
        # Choose best model
        if poly_r2 > linear_r2 + 0.1:  # Polynomial significantly better
            prediction = poly_pred
            confidence = poly_r2
            model_type = 'polynomial'
        else:
            prediction = linear_pred
            confidence = linear_r2
            model_type = 'linear'
        
        # Calculate prediction interval (simplified)
        residuals = y - (linear_model.predict(X) if model_type == 'linear' else poly_model.predict(X_poly))
        std_error = np.std(residuals)
        
        return {
            'model_name': model_name,
            'metric': metric,
            'days_ahead': days_ahead,
            'current_value': values[-1],
            'predicted_value': float(prediction),
            'prediction_interval': [
                float(prediction - 2 * std_error),
                float(prediction + 2 * std_error)
            ],
            'expected_improvement': float((prediction - values[-1]) / values[-1] * 100) if values[-1] != 0 else 0,
            'confidence': float(confidence),
            'model_type': model_type,
            'prediction_date': (datetime.now() + timedelta(days=days_ahead)).isoformat()
        }
    
    def get_improvement_insights(self, model_name: str) -> Dict[str, Any]:
        """
        Generate insights about model improvements.
        
        Args:
            model_name: Model identifier
            
        Returns:
            Improvement insights
        """
        if model_name not in self.improvement_history:
            return {'status': 'no_data'}
        
        insights = {
            'model_name': model_name,
            'insights': []
        }
        
        # Get summary
        summary = self.get_improvement_summary(model_name)
        
        if summary.get('status') == 'no_data':
            return insights
        
        # Analyze trends
        improving_metrics = []
        degrading_metrics = []
        stable_metrics = []
        
        for metric, data in summary.get('metrics', {}).items():
            trend = data.get('trend', 'unknown')
            
            if trend == 'improving':
                improving_metrics.append((metric, data['total_improvement']))
            elif trend == 'degrading':
                degrading_metrics.append((metric, data['total_improvement']))
            else:
                stable_metrics.append(metric)
        
        # Generate insights
        if improving_metrics:
            best_improvement = max(improving_metrics, key=lambda x: x[1])
            insights['insights'].append({
                'type': 'positive',
                'message': f"Strong improvement in {best_improvement[0]} (+{best_improvement[1]:.1f}%)"
            })
        
        if degrading_metrics:
            worst_degradation = min(degrading_metrics, key=lambda x: x[1])
            insights['insights'].append({
                'type': 'negative',
                'message': f"Degradation in {worst_degradation[0]} ({worst_degradation[1]:.1f}%)"
            })
        
        # Milestone insights
        recent_milestones = [
            m for m in summary.get('milestones', [])
            if datetime.fromisoformat(m['timestamp']) > datetime.now() - timedelta(days=30)
        ]
        
        if recent_milestones:
            insights['insights'].append({
                'type': 'achievement',
                'message': f"Achieved {len(recent_milestones)} milestones in the last 30 days"
            })
        
        # Velocity insights
        for metric in summary.get('metrics', {}):
            velocity = self.get_improvement_velocity(model_name, metric, window_days=30)
            
            if velocity.get('current_velocity', 0) > 0:
                insights['insights'].append({
                    'type': 'momentum',
                    'message': f"{metric} improving at {velocity['current_velocity']:.4f} units/day"
                })
        
        # Prediction insights
        for metric in list(summary.get('metrics', {}))[:3]:  # Top 3 metrics
            prediction = self.predict_future_performance(model_name, metric, days_ahead=30)
            
            if prediction.get('confidence', 0) > 0.7:
                insights['insights'].append({
                    'type': 'forecast',
                    'message': f"{metric} expected to reach {prediction['predicted_value']:.4f} in 30 days "
                              f"(+{prediction['expected_improvement']:.1f}%)"
                })
        
        return insights
    
    def export_improvement_report(self, 
                                model_name: str,
                                export_path: Path,
                                include_plots: bool = True) -> bool:
        """
        Export comprehensive improvement report.
        
        Args:
            model_name: Model identifier
            export_path: Export destination
            include_plots: Whether to include plots
            
        Returns:
            Success status
        """
        try:
            export_path = Path(export_path)
            export_path.mkdir(parents=True, exist_ok=True)
            
            # Generate report data
            report = {
                'model_name': model_name,
                'generated_at': datetime.now().isoformat(),
                'summary': self.get_improvement_summary(model_name),
                'insights': self.get_improvement_insights(model_name),
                'velocities': {},
                'predictions': {}
            }
            
            # Add velocity analysis
            if 'metrics' in report['summary']:
                for metric in report['summary']['metrics']:
                    report['velocities'][metric] = self.get_improvement_velocity(
                        model_name, metric
                    )
                    report['predictions'][metric] = self.predict_future_performance(
                        model_name, metric
                    )
            
            # Save JSON report
            with open(export_path / 'improvement_report.json', 'w') as f:
                json.dump(report, f, indent=2)
            
            # Generate plots
            if include_plots:
                plot_path = self.generate_learning_curves(
                    model_name,
                    save_path=export_path / 'learning_curves.png'
                )
            
            logger.info(f"Exported improvement report to {export_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to export improvement report: {e}")
            return False