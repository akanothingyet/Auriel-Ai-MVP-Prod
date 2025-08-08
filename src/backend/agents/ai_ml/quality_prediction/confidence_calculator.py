"""
Confidence Calculator
====================

Statistical confidence interval calculations for quality predictions.
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from scipy import stats
from sklearn.preprocessing import StandardScaler
import math

logger = logging.getLogger(__name__)


class ConfidenceCalculator:
    """Statistical confidence calculator for quality predictions."""
    
    def __init__(self, 
                 confidence_level: float = 0.95,
                 min_samples: int = 10,
                 bootstrap_samples: int = 1000):
        """
        Initialize confidence calculator.
        
        Args:
            confidence_level: Confidence level (0-1)
            min_samples: Minimum samples for reliable confidence
            bootstrap_samples: Number of bootstrap samples
        """
        self.confidence_level = confidence_level
        self.min_samples = min_samples
        self.bootstrap_samples = bootstrap_samples
        
        # Historical data for confidence calculation
        self.prediction_history = []
        self.accuracy_history = []
        self.feature_history = []
        
        # Model uncertainty estimates
        self.model_uncertainty = {}
        self.feature_importance = {}
        
    def calculate_confidence_interval(self, 
                                    prediction: float,
                                    features: Dict[str, Any],
                                    method: str = 'bootstrap') -> Dict[str, Any]:
        """
        Calculate confidence interval for a prediction.
        
        Args:
            prediction: Prediction value
            features: Feature dictionary
            method: Confidence calculation method
            
        Returns:
            Confidence interval information
        """
        try:
            if method == 'bootstrap':
                return self._bootstrap_confidence(prediction, features)
            elif method == 'bayesian':
                return self._bayesian_confidence(prediction, features)
            elif method == 'ensemble':
                return self._ensemble_confidence(prediction, features)
            else:
                return self._statistical_confidence(prediction, features)
                
        except Exception as e:
            logger.error(f"Error calculating confidence interval: {e}")
            return {
                'confidence_level': self.confidence_level,
                'lower_bound': max(0.0, prediction - 0.1),
                'upper_bound': min(1.0, prediction + 0.1),
                'margin_of_error': 0.1,
                'uncertainty': 0.5,
                'reliability': 'low',
                'method': 'fallback',
                'error': str(e)
            }
            
    def _bootstrap_confidence(self, prediction: float, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate bootstrap confidence interval."""
        if len(self.prediction_history) < self.min_samples:
            return self._fallback_confidence(prediction, 'insufficient_data')
            
        # Bootstrap sampling
        bootstrap_predictions = []
        
        for _ in range(self.bootstrap_samples):
            # Sample with replacement
            sample_indices = np.random.choice(
                len(self.prediction_history), 
                size=len(self.prediction_history), 
                replace=True
            )
            
            # Calculate prediction on bootstrap sample
            sample_predictions = [self.prediction_history[i] for i in sample_indices]
            sample_mean = np.mean(sample_predictions)
            
            # Add noise based on feature similarity
            noise = self._calculate_prediction_noise(features)
            bootstrap_prediction = sample_mean + noise
            bootstrap_predictions.append(bootstrap_prediction)
            
        # Calculate confidence interval
        alpha = 1 - self.confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        lower_bound = np.percentile(bootstrap_predictions, lower_percentile)
        upper_bound = np.percentile(bootstrap_predictions, upper_percentile)
        
        # Calculate uncertainty metrics
        margin_of_error = (upper_bound - lower_bound) / 2
        uncertainty = np.std(bootstrap_predictions)
        
        return {
            'confidence_level': self.confidence_level,
            'lower_bound': float(max(0.0, lower_bound)),
            'upper_bound': float(min(1.0, upper_bound)),
            'margin_of_error': float(margin_of_error),
            'uncertainty': float(uncertainty),
            'reliability': self._assess_reliability(margin_of_error, uncertainty),
            'method': 'bootstrap',
            'bootstrap_samples': len(bootstrap_predictions)
        }
        
    def _bayesian_confidence(self, prediction: float, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate Bayesian confidence interval."""
        if len(self.prediction_history) < self.min_samples:
            return self._fallback_confidence(prediction, 'insufficient_data')
            
        # Prior parameters (assuming Beta distribution for probabilities)
        alpha_prior = 1.0
        beta_prior = 1.0
        
        # Update with historical data
        successes = sum(1 for p in self.prediction_history if p > 0.5)
        failures = len(self.prediction_history) - successes
        
        # Posterior parameters
        alpha_posterior = alpha_prior + successes
        beta_posterior = beta_prior + failures
        
        # Feature-based adjustment
        feature_adjustment = self._calculate_feature_adjustment(features)
        
        # Adjust posterior based on feature similarity
        alpha_adjusted = alpha_posterior * (1 + feature_adjustment)
        beta_adjusted = beta_posterior * (1 - feature_adjustment)
        
        # Calculate confidence interval
        alpha = 1 - self.confidence_level
        lower_bound = stats.beta.ppf(alpha / 2, alpha_adjusted, beta_adjusted)
        upper_bound = stats.beta.ppf(1 - alpha / 2, alpha_adjusted, beta_adjusted)
        
        # Calculate uncertainty metrics
        posterior_mean = alpha_adjusted / (alpha_adjusted + beta_adjusted)
        posterior_var = (alpha_adjusted * beta_adjusted) / \
                       ((alpha_adjusted + beta_adjusted)**2 * (alpha_adjusted + beta_adjusted + 1))
        
        margin_of_error = (upper_bound - lower_bound) / 2
        uncertainty = np.sqrt(posterior_var)
        
        return {
            'confidence_level': self.confidence_level,
            'lower_bound': float(max(0.0, lower_bound)),
            'upper_bound': float(min(1.0, upper_bound)),
            'margin_of_error': float(margin_of_error),
            'uncertainty': float(uncertainty),
            'reliability': self._assess_reliability(margin_of_error, uncertainty),
            'method': 'bayesian',
            'posterior_mean': float(posterior_mean),
            'prior_strength': alpha_prior + beta_prior,
            'data_strength': successes + failures
        }
        
    def _ensemble_confidence(self, prediction: float, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate ensemble-based confidence interval."""
        # Simulate ensemble predictions with different noise levels
        ensemble_predictions = []
        
        for noise_level in [0.05, 0.1, 0.15, 0.2]:
            for _ in range(50):  # Multiple predictions per noise level
                noise = np.random.normal(0, noise_level)
                ensemble_pred = max(0.0, min(1.0, prediction + noise))
                ensemble_predictions.append(ensemble_pred)
                
        # Calculate confidence interval
        alpha = 1 - self.confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        lower_bound = np.percentile(ensemble_predictions, lower_percentile)
        upper_bound = np.percentile(ensemble_predictions, upper_percentile)
        
        # Calculate uncertainty metrics
        margin_of_error = (upper_bound - lower_bound) / 2
        uncertainty = np.std(ensemble_predictions)
        
        return {
            'confidence_level': self.confidence_level,
            'lower_bound': float(max(0.0, lower_bound)),
            'upper_bound': float(min(1.0, upper_bound)),
            'margin_of_error': float(margin_of_error),
            'uncertainty': float(uncertainty),
            'reliability': self._assess_reliability(margin_of_error, uncertainty),
            'method': 'ensemble',
            'ensemble_size': len(ensemble_predictions)
        }
        
    def _statistical_confidence(self, prediction: float, features: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate statistical confidence interval using t-distribution."""
        if len(self.prediction_history) < self.min_samples:
            return self._fallback_confidence(prediction, 'insufficient_data')
            
        # Calculate sample statistics
        sample_mean = np.mean(self.prediction_history)
        sample_std = np.std(self.prediction_history, ddof=1)
        sample_size = len(self.prediction_history)
        
        # Calculate standard error
        standard_error = sample_std / np.sqrt(sample_size)
        
        # T-distribution critical value
        alpha = 1 - self.confidence_level
        df = sample_size - 1
        t_critical = stats.t.ppf(1 - alpha / 2, df)
        
        # Confidence interval
        margin_of_error = t_critical * standard_error
        lower_bound = prediction - margin_of_error
        upper_bound = prediction + margin_of_error
        
        # Feature-based adjustment
        feature_adjustment = self._calculate_feature_adjustment(features)
        adjustment_factor = 1 + abs(feature_adjustment) * 0.5
        
        adjusted_margin = margin_of_error * adjustment_factor
        lower_bound = prediction - adjusted_margin
        upper_bound = prediction + adjusted_margin
        
        return {
            'confidence_level': self.confidence_level,
            'lower_bound': float(max(0.0, lower_bound)),
            'upper_bound': float(min(1.0, upper_bound)),
            'margin_of_error': float(adjusted_margin),
            'uncertainty': float(sample_std),
            'reliability': self._assess_reliability(adjusted_margin, sample_std),
            'method': 'statistical',
            'sample_size': sample_size,
            'degrees_of_freedom': df,
            't_critical': float(t_critical)
        }
        
    def _fallback_confidence(self, prediction: float, reason: str) -> Dict[str, Any]:
        """Fallback confidence calculation."""
        # Conservative confidence interval
        base_margin = 0.15
        
        # Adjust based on prediction extremity
        extremity_factor = 2 * abs(prediction - 0.5)
        adjusted_margin = base_margin * (1 + extremity_factor)
        
        lower_bound = max(0.0, prediction - adjusted_margin)
        upper_bound = min(1.0, prediction + adjusted_margin)
        
        return {
            'confidence_level': self.confidence_level,
            'lower_bound': float(lower_bound),
            'upper_bound': float(upper_bound),
            'margin_of_error': float(adjusted_margin),
            'uncertainty': 0.5,
            'reliability': 'low',
            'method': 'fallback',
            'reason': reason
        }
        
    def _calculate_prediction_noise(self, features: Dict[str, Any]) -> float:
        """Calculate prediction noise based on feature similarity."""
        if not self.feature_history:
            return np.random.normal(0, 0.05)
            
        # Find most similar historical features
        similarities = []
        for hist_features in self.feature_history[-50:]:  # Last 50 samples
            similarity = self._calculate_feature_similarity(features, hist_features)
            similarities.append(similarity)
            
        # Use similarity to adjust noise
        avg_similarity = np.mean(similarities)
        noise_std = 0.1 * (1 - avg_similarity)  # Lower noise for similar features
        
        return np.random.normal(0, noise_std)
        
    def _calculate_feature_adjustment(self, features: Dict[str, Any]) -> float:
        """Calculate feature-based adjustment factor."""
        if not self.feature_history:
            return 0.0
            
        # Calculate similarity to historical features
        similarities = []
        for hist_features in self.feature_history:
            similarity = self._calculate_feature_similarity(features, hist_features)
            similarities.append(similarity)
            
        # Average similarity
        avg_similarity = np.mean(similarities)
        
        # Adjustment factor: higher similarity = lower adjustment
        adjustment = (1 - avg_similarity) * 0.2
        
        return adjustment
        
    def _calculate_feature_similarity(self, features1: Dict[str, Any], features2: Dict[str, Any]) -> float:
        """Calculate similarity between two feature sets."""
        try:
            # Extract numerical features
            nums1 = []
            nums2 = []
            
            for key in features1:
                if key in features2:
                    val1 = features1[key]
                    val2 = features2[key]
                    
                    if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                        nums1.append(val1)
                        nums2.append(val2)
                        
            if not nums1:
                return 0.5  # Default similarity
                
            # Calculate cosine similarity
            nums1 = np.array(nums1)
            nums2 = np.array(nums2)
            
            dot_product = np.dot(nums1, nums2)
            norm1 = np.linalg.norm(nums1)
            norm2 = np.linalg.norm(nums2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
                
            similarity = dot_product / (norm1 * norm2)
            return max(0.0, min(1.0, similarity))
            
        except Exception as e:
            logger.warning(f"Error calculating feature similarity: {e}")
            return 0.5
            
    def _assess_reliability(self, margin_of_error: float, uncertainty: float) -> str:
        """Assess reliability of confidence interval."""
        if margin_of_error < 0.05 and uncertainty < 0.1:
            return 'very_high'
        elif margin_of_error < 0.1 and uncertainty < 0.2:
            return 'high'
        elif margin_of_error < 0.2 and uncertainty < 0.3:
            return 'medium'
        elif margin_of_error < 0.3 and uncertainty < 0.4:
            return 'low'
        else:
            return 'very_low'
            
    def update_history(self, 
                      prediction: float, 
                      features: Dict[str, Any],
                      actual_outcome: Optional[float] = None):
        """Update historical data for confidence calculation."""
        try:
            # Add prediction to history
            self.prediction_history.append(prediction)
            self.feature_history.append(features.copy())
            
            # Add actual outcome if available
            if actual_outcome is not None:
                self.accuracy_history.append(actual_outcome)
                
            # Limit history size
            max_history = 1000
            if len(self.prediction_history) > max_history:
                self.prediction_history = self.prediction_history[-max_history:]
                self.feature_history = self.feature_history[-max_history:]
                
            if len(self.accuracy_history) > max_history:
                self.accuracy_history = self.accuracy_history[-max_history:]
                
        except Exception as e:
            logger.error(f"Error updating history: {e}")
            
    def get_prediction_statistics(self) -> Dict[str, Any]:
        """Get statistics about prediction history."""
        if not self.prediction_history:
            return {'error': 'No prediction history available'}
            
        stats_dict = {
            'total_predictions': len(self.prediction_history),
            'mean_prediction': float(np.mean(self.prediction_history)),
            'std_prediction': float(np.std(self.prediction_history)),
            'min_prediction': float(np.min(self.prediction_history)),
            'max_prediction': float(np.max(self.prediction_history)),
            'confidence_level': self.confidence_level,
            'min_samples': self.min_samples
        }
        
        # Add accuracy statistics if available
        if self.accuracy_history:
            prediction_subset = self.prediction_history[:len(self.accuracy_history)]
            
            # Calculate accuracy metrics
            mse = np.mean((np.array(prediction_subset) - np.array(self.accuracy_history))**2)
            mae = np.mean(np.abs(np.array(prediction_subset) - np.array(self.accuracy_history)))
            
            stats_dict.update({
                'accuracy_samples': len(self.accuracy_history),
                'mean_squared_error': float(mse),
                'mean_absolute_error': float(mae),
                'root_mean_squared_error': float(np.sqrt(mse))
            })
            
        return stats_dict
        
    def calibrate_confidence(self, predictions: List[float], actual_outcomes: List[float]) -> Dict[str, Any]:
        """Calibrate confidence intervals using actual outcomes."""
        try:
            if len(predictions) != len(actual_outcomes):
                raise ValueError("Predictions and outcomes must have same length")
                
            # Calculate confidence intervals for each prediction
            calibration_results = []
            
            for i, (pred, actual) in enumerate(zip(predictions, actual_outcomes)):
                # Use dummy features for calibration
                dummy_features = {'calibration_index': i}
                
                conf_interval = self.calculate_confidence_interval(pred, dummy_features)
                
                # Check if actual outcome falls within confidence interval
                within_interval = (conf_interval['lower_bound'] <= actual <= conf_interval['upper_bound'])
                
                calibration_results.append({
                    'prediction': pred,
                    'actual': actual,
                    'lower_bound': conf_interval['lower_bound'],
                    'upper_bound': conf_interval['upper_bound'],
                    'margin_of_error': conf_interval['margin_of_error'],
                    'within_interval': within_interval
                })
                
            # Calculate calibration metrics
            coverage = np.mean([r['within_interval'] for r in calibration_results])
            expected_coverage = self.confidence_level
            
            # Average margin of error
            avg_margin = np.mean([r['margin_of_error'] for r in calibration_results])
            
            # Calibration quality
            calibration_error = abs(coverage - expected_coverage)
            
            return {
                'calibration_results': calibration_results,
                'actual_coverage': float(coverage),
                'expected_coverage': float(expected_coverage),
                'calibration_error': float(calibration_error),
                'average_margin_of_error': float(avg_margin),
                'well_calibrated': calibration_error < 0.05,
                'total_samples': len(predictions)
            }
            
        except Exception as e:
            logger.error(f"Error in confidence calibration: {e}")
            return {'error': str(e)}
            
    def get_confidence_summary(self, 
                             recent_predictions: List[Dict[str, Any]],
                             method: str = 'bootstrap') -> Dict[str, Any]:
        """Get summary of confidence metrics for recent predictions."""
        try:
            if not recent_predictions:
                return {'error': 'No recent predictions available'}
                
            confidence_metrics = []
            
            for pred_data in recent_predictions:
                prediction = pred_data.get('prediction', 0.5)
                features = pred_data.get('features', {})
                
                conf_result = self.calculate_confidence_interval(prediction, features, method)
                confidence_metrics.append(conf_result)
                
            # Calculate summary statistics
            margins = [cm['margin_of_error'] for cm in confidence_metrics]
            uncertainties = [cm['uncertainty'] for cm in confidence_metrics]
            
            summary = {
                'method': method,
                'total_predictions': len(confidence_metrics),
                'confidence_level': self.confidence_level,
                'margin_of_error': {
                    'mean': float(np.mean(margins)),
                    'std': float(np.std(margins)),
                    'min': float(np.min(margins)),
                    'max': float(np.max(margins))
                },
                'uncertainty': {
                    'mean': float(np.mean(uncertainties)),
                    'std': float(np.std(uncertainties)),
                    'min': float(np.min(uncertainties)),
                    'max': float(np.max(uncertainties))
                },
                'reliability_distribution': {}
            }
            
            # Count reliability levels
            reliabilities = [cm['reliability'] for cm in confidence_metrics]
            for rel in ['very_high', 'high', 'medium', 'low', 'very_low']:
                summary['reliability_distribution'][rel] = reliabilities.count(rel)
                
            return summary
            
        except Exception as e:
            logger.error(f"Error generating confidence summary: {e}")
            return {'error': str(e)}