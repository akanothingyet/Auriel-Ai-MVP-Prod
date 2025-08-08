"""
Adversarial Input Detection for Pattern Analysis
================================================

Detects and mitigates adversarial inputs designed to manipulate ML models.
"""

import numpy as np
import torch
from typing import Dict, List, Any, Optional, Tuple, Union
import logging
from scipy import stats
from sklearn.ensemble import IsolationForest

from backend.python.core.security.input_validator import InputValidator

logger = logging.getLogger(__name__)

class AdversarialDetector:
    """Detects adversarial inputs in pattern analysis pipeline"""
    
    def __init__(self, 
                 sensitivity: float = 0.8,
                 max_perturbation: float = 0.1,
                 enable_statistical_checks: bool = True):
        """
        Initialize adversarial detector.
        
        Args:
            sensitivity: Detection sensitivity (0-1)
            max_perturbation: Maximum allowed feature perturbation
            enable_statistical_checks: Enable statistical anomaly detection
        """
        self.sensitivity = sensitivity
        self.max_perturbation = max_perturbation
        self.enable_statistical_checks = enable_statistical_checks
        self.input_validator = InputValidator()
        
        # Initialize anomaly detector
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42
        )
        
        # Feature statistics for validation
        self.feature_stats = {
            'mean': None,
            'std': None,
            'min': None,
            'max': None
        }
        
        # Known adversarial patterns
        self.adversarial_patterns = {
            'gradient_noise': self._detect_gradient_noise,
            'feature_overflow': self._detect_feature_overflow,
            'pattern_injection': self._detect_pattern_injection,
            'temporal_manipulation': self._detect_temporal_manipulation
        }
        
    def validate_input(self, 
                      features: Union[np.ndarray, torch.Tensor],
                      metadata: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate input features for adversarial patterns.
        
        Args:
            features: Input feature vector or tensor
            metadata: Optional metadata about the input
            
        Returns:
            Tuple of (is_safe, detection_report)
        """
        report = {
            'is_safe': True,
            'confidence': 1.0,
            'detected_attacks': [],
            'anomaly_score': 0.0,
            'recommendations': []
        }
        
        try:
            # Convert to numpy if tensor
            if isinstance(features, torch.Tensor):
                features_np = features.detach().cpu().numpy()
            else:
                features_np = np.array(features)
                
            # Basic validation
            if not self._validate_shape(features_np):
                report['is_safe'] = False
                report['detected_attacks'].append('invalid_shape')
                return False, report
                
            # Check for NaN or Inf values
            if np.any(np.isnan(features_np)) or np.any(np.isinf(features_np)):
                report['is_safe'] = False
                report['detected_attacks'].append('invalid_values')
                return False, report
                
            # Run adversarial pattern detection
            for pattern_name, detector_func in self.adversarial_patterns.items():
                is_detected, confidence = detector_func(features_np)
                if is_detected and confidence > (1 - self.sensitivity):
                    report['detected_attacks'].append(pattern_name)
                    report['confidence'] = min(report['confidence'], 1 - confidence)
                    
            # Statistical anomaly detection
            if self.enable_statistical_checks and self.feature_stats['mean'] is not None:
                anomaly_score = self._compute_anomaly_score(features_np)
                report['anomaly_score'] = float(anomaly_score)
                
                if anomaly_score > self.sensitivity:
                    report['detected_attacks'].append('statistical_anomaly')
                    report['confidence'] = min(report['confidence'], 1 - anomaly_score)
                    
            # Update safety status
            if report['detected_attacks']:
                report['is_safe'] = False
                report['recommendations'] = self._generate_recommendations(report['detected_attacks'])
                
            return report['is_safe'], report
            
        except Exception as e:
            logger.error(f"Error in adversarial detection: {e}")
            report['is_safe'] = False
            report['detected_attacks'].append('detection_error')
            return False, report
            
    def _validate_shape(self, features: np.ndarray) -> bool:
        """Validate feature array shape"""
        if features.ndim == 0:
            return False
        if features.size == 0:
            return False
        if features.ndim > 3:  # Max 3D for video features
            return False
        return True
        
    def _detect_gradient_noise(self, features: np.ndarray) -> Tuple[bool, float]:
        """Detect gradient-based adversarial noise"""
        try:
            # Compute local variations
            if features.ndim == 1:
                gradients = np.gradient(features)
            else:
                gradients = np.gradient(features, axis=-1)
                
            # High-frequency noise detection
            fft = np.fft.fft(features.flatten())
            high_freq_energy = np.sum(np.abs(fft[len(fft)//2:]))
            total_energy = np.sum(np.abs(fft))
            
            noise_ratio = high_freq_energy / (total_energy + 1e-8)
            
            # Gradient irregularity
            grad_std = np.std(gradients)
            grad_mean = np.mean(np.abs(gradients))
            irregularity = grad_std / (grad_mean + 1e-8)
            
            # Combined score
            score = (noise_ratio + irregularity) / 2
            is_adversarial = score > 0.5
            
            return is_adversarial, score
            
        except Exception as e:
            logger.warning(f"Gradient noise detection failed: {e}")
            return False, 0.0
            
    def _detect_feature_overflow(self, features: np.ndarray) -> Tuple[bool, float]:
        """Detect feature value overflow attacks"""
        try:
            # Check for extreme values
            flat_features = features.flatten()
            
            # Compute percentiles
            p1 = np.percentile(flat_features, 1)
            p99 = np.percentile(flat_features, 99)
            
            # Count extreme values
            extreme_low = np.sum(flat_features < p1 - 3 * np.std(flat_features))
            extreme_high = np.sum(flat_features > p99 + 3 * np.std(flat_features))
            
            extreme_ratio = (extreme_low + extreme_high) / len(flat_features)
            
            # Check value range
            value_range = np.max(flat_features) - np.min(flat_features)
            expected_range = 6 * np.std(flat_features)  # ~99.7% of normal distribution
            
            range_anomaly = value_range / (expected_range + 1e-8)
            
            # Combined score
            score = min(1.0, (extreme_ratio * 10 + max(0, range_anomaly - 1)) / 2)
            is_overflow = score > 0.3
            
            return is_overflow, score
            
        except Exception as e:
            logger.warning(f"Feature overflow detection failed: {e}")
            return False, 0.0
            
    def _detect_pattern_injection(self, features: np.ndarray) -> Tuple[bool, float]:
        """Detect injected patterns in features"""
        try:
            # Look for repeating patterns
            if features.ndim == 1:
                # Autocorrelation for 1D features
                autocorr = np.correlate(features, features, mode='full')
                autocorr = autocorr[len(autocorr)//2:]
                
                # Find peaks in autocorrelation
                peaks = self._find_peaks(autocorr)
                
                # Suspiciously regular patterns
                if len(peaks) > 3:
                    peak_distances = np.diff(peaks)
                    regularity = 1 - np.std(peak_distances) / (np.mean(peak_distances) + 1e-8)
                    
                    if regularity > 0.8:
                        return True, regularity
                        
            # Check for artificial patterns
            entropy = stats.entropy(np.histogram(features.flatten(), bins=50)[0] + 1e-8)
            max_entropy = np.log(50)
            normalized_entropy = entropy / max_entropy
            
            # Low entropy suggests artificial patterns
            if normalized_entropy < 0.5:
                return True, 1 - normalized_entropy
                
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Pattern injection detection failed: {e}")
            return False, 0.0
            
    def _detect_temporal_manipulation(self, features: np.ndarray) -> Tuple[bool, float]:
        """Detect temporal consistency attacks in video features"""
        try:
            if features.ndim < 2:
                return False, 0.0
                
            # Analyze temporal differences
            if features.shape[0] > 1:  # Multiple frames
                temporal_diffs = np.diff(features, axis=0)
                
                # Check for sudden changes
                diff_magnitudes = np.linalg.norm(temporal_diffs, axis=-1)
                sudden_changes = np.sum(diff_magnitudes > 3 * np.std(diff_magnitudes))
                
                change_ratio = sudden_changes / len(diff_magnitudes)
                
                if change_ratio > 0.2:
                    return True, change_ratio
                    
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Temporal manipulation detection failed: {e}")
            return False, 0.0
            
    def _compute_anomaly_score(self, features: np.ndarray) -> float:
        """Compute statistical anomaly score"""
        try:
            if self.feature_stats['mean'] is None:
                return 0.0
                
            # Flatten features
            flat_features = features.flatten()
            
            # Compute z-scores
            z_scores = np.abs((flat_features - self.feature_stats['mean']) / 
                            (self.feature_stats['std'] + 1e-8))
            
            # Proportion of extreme z-scores
            extreme_ratio = np.sum(z_scores > 3) / len(z_scores)
            
            # Mahalanobis distance (simplified)
            diff = flat_features - self.feature_stats['mean']
            mahal_dist = np.sqrt(np.sum(diff**2 / (self.feature_stats['std']**2 + 1e-8)))
            normalized_mahal = mahal_dist / np.sqrt(len(flat_features))
            
            # Combined anomaly score
            anomaly_score = (extreme_ratio + min(1.0, normalized_mahal / 10)) / 2
            
            return float(anomaly_score)
            
        except Exception as e:
            logger.warning(f"Anomaly score computation failed: {e}")
            return 0.0
            
    def _find_peaks(self, signal: np.ndarray, threshold: float = 0.5) -> List[int]:
        """Find peaks in a signal"""
        peaks = []
        signal_max = np.max(signal)
        threshold_value = threshold * signal_max
        
        for i in range(1, len(signal) - 1):
            if signal[i] > threshold_value:
                if signal[i] > signal[i-1] and signal[i] > signal[i+1]:
                    peaks.append(i)
                    
        return peaks
        
    def _generate_recommendations(self, detected_attacks: List[str]) -> List[str]:
        """Generate security recommendations based on detected attacks"""
        recommendations = []
        
        if 'gradient_noise' in detected_attacks:
            recommendations.append("Apply input smoothing or denoising")
            
        if 'feature_overflow' in detected_attacks:
            recommendations.append("Clip feature values to expected range")
            
        if 'pattern_injection' in detected_attacks:
            recommendations.append("Increase input diversity validation")
            
        if 'temporal_manipulation' in detected_attacks:
            recommendations.append("Apply temporal consistency checks")
            
        if 'statistical_anomaly' in detected_attacks:
            recommendations.append("Review input against known good samples")
            
        return recommendations
        
    def update_statistics(self, features: np.ndarray):
        """Update feature statistics for anomaly detection"""
        try:
            flat_features = features.flatten()
            
            if self.feature_stats['mean'] is None:
                # Initialize statistics
                self.feature_stats['mean'] = np.mean(flat_features)
                self.feature_stats['std'] = np.std(flat_features)
                self.feature_stats['min'] = np.min(flat_features)
                self.feature_stats['max'] = np.max(flat_features)
            else:
                # Update with exponential moving average
                alpha = 0.1
                self.feature_stats['mean'] = (1 - alpha) * self.feature_stats['mean'] + alpha * np.mean(flat_features)
                self.feature_stats['std'] = (1 - alpha) * self.feature_stats['std'] + alpha * np.std(flat_features)
                self.feature_stats['min'] = min(self.feature_stats['min'], np.min(flat_features))
                self.feature_stats['max'] = max(self.feature_stats['max'], np.max(flat_features))
                
        except Exception as e:
            logger.error(f"Failed to update statistics: {e}")
            
    def sanitize_features(self, features: Union[np.ndarray, torch.Tensor]) -> Union[np.ndarray, torch.Tensor]:
        """Sanitize features to remove potential adversarial perturbations"""
        try:
            is_tensor = isinstance(features, torch.Tensor)
            
            if is_tensor:
                features_np = features.detach().cpu().numpy()
            else:
                features_np = np.array(features)
                
            # Clip extreme values
            if self.feature_stats['mean'] is not None:
                lower_bound = self.feature_stats['mean'] - 4 * self.feature_stats['std']
                upper_bound = self.feature_stats['mean'] + 4 * self.feature_stats['std']
                features_np = np.clip(features_np, lower_bound, upper_bound)
                
            # Apply smoothing for noise reduction
            if features_np.ndim == 1 and len(features_np) > 5:
                from scipy.ndimage import gaussian_filter1d
                features_np = gaussian_filter1d(features_np, sigma=1.0)
            elif features_np.ndim == 2:
                from scipy.ndimage import gaussian_filter
                features_np = gaussian_filter(features_np, sigma=1.0)
                
            # Convert back to tensor if needed
            if is_tensor:
                return torch.from_numpy(features_np).to(features.device)
            else:
                return features_np
                
        except Exception as e:
            logger.error(f"Feature sanitization failed: {e}")
            return features