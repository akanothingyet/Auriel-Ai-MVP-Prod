"""
Anomaly Detector
================

Detects unusual patterns and outliers in content that may indicate new opportunities or risks.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.covariance import EllipticEnvelope
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import torch
import torch.nn as nn
from datetime import datetime
from collections import defaultdict

from ..features.feature_vector import FeatureVector
import logging

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detects anomalies and unusual patterns in content features."""
    
    def __init__(self):
        """Initialize anomaly detector."""
        self.anomaly_history = {}
        self.normal_patterns = defaultdict(list)
        self.anomaly_models = {}
        
        # Anomaly detection methods
        self.isolation_forest = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        
        self.elliptic_envelope = EllipticEnvelope(
            contamination=0.1,
            random_state=42
        )
        
        # Feature scalers
        self.scalers = {}
        
        # Anomaly types
        self.anomaly_types = {
            'statistical': 'Statistical outlier in feature distribution',
            'structural': 'Unusual content structure or format',
            'temporal': 'Abnormal temporal patterns',
            'multimodal': 'Unusual combination of features',
            'performance': 'Unexpected performance given features',
            'emerging': 'Potentially new content style'
        }
        
        # Thresholds
        self.anomaly_thresholds = {
            'mild': -0.5,
            'moderate': -1.0,
            'severe': -2.0
        }
        
        self.min_samples_for_detection = 50
        self.is_fitted = False
        
        # Neural anomaly detector
        self.neural_detector = None
        self._build_neural_detector()
    
    def _build_neural_detector(self):
        """Build neural network for anomaly detection."""
        self.neural_detector = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            nn.Dropout(0.2),
            
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.BatchNorm1d(32),
            nn.Dropout(0.2),
            
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.BatchNorm1d(16),
            
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.BatchNorm1d(32),
            
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.BatchNorm1d(64),
            
            nn.Linear(64, 128)
        )
    
    def detect_anomalies(self, 
                        features: Dict[str, np.ndarray],
                        performance_metrics: Optional[Dict[str, float]] = None,
                        content_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Detect anomalies in content features.
        
        Args:
            features: Feature arrays
            performance_metrics: Optional performance metrics
            content_metadata: Optional content metadata
            
        Returns:
            Anomaly detection results
        """
        # Prepare feature vector
        feature_vector = self._prepare_feature_vector(features)
        
        # Detect anomalies using multiple methods
        anomaly_scores = self._compute_anomaly_scores(feature_vector)
        
        # Classify anomaly type
        anomaly_classification = self._classify_anomaly_type(
            features, anomaly_scores, performance_metrics
        )
        
        # Analyze anomaly characteristics
        anomaly_characteristics = self._analyze_anomaly_characteristics(
            feature_vector, anomaly_scores
        )
        
        # Check if it's a potentially valuable anomaly
        anomaly_value = self._assess_anomaly_value(
            anomaly_scores, performance_metrics
        )
        
        analysis = {
            'is_anomaly': self._is_significant_anomaly(anomaly_scores),
            'anomaly_scores': anomaly_scores,
            'anomaly_classification': anomaly_classification,
            'anomaly_characteristics': anomaly_characteristics,
            'anomaly_value': anomaly_value,
            'severity': self._calculate_severity(anomaly_scores),
            'recommendations': self._generate_anomaly_recommendations(
                anomaly_classification, anomaly_value
            )
        }
        
        # Store anomaly if significant
        if analysis['is_anomaly']:
            self._store_anomaly(features, analysis, performance_metrics)
        
        return analysis
    
    def _prepare_feature_vector(self, features: Dict[str, np.ndarray]) -> np.ndarray:
        """Prepare unified feature vector from multiple feature types."""
        feature_stats = []
        
        # Extract statistics from each feature type
        for feature_type, feature_array in features.items():
            if feature_array.size == 0:
                continue
            
            # Basic statistics
            stats = [
                np.mean(feature_array),
                np.std(feature_array),
                np.min(feature_array),
                np.max(feature_array),
                np.percentile(feature_array, 25),
                np.percentile(feature_array, 75)
            ]
            
            # Additional statistics based on feature type
            if len(feature_array.shape) > 1:
                # Multi-dimensional features
                stats.extend([
                    np.mean(np.std(feature_array, axis=0)),
                    np.mean(np.max(feature_array, axis=0))
                ])
            
            feature_stats.extend(stats)
        
        # Pad or truncate to fixed size
        target_size = 128
        feature_vector = np.zeros(target_size)
        
        if len(feature_stats) > 0:
            copy_size = min(len(feature_stats), target_size)
            feature_vector[:copy_size] = feature_stats[:copy_size]
        
        return feature_vector
    
    def _compute_anomaly_scores(self, feature_vector: np.ndarray) -> Dict[str, float]:
        """Compute anomaly scores using multiple methods."""
        scores = {}
        
        # Reshape for sklearn
        X = feature_vector.reshape(1, -1)
        
        if self.is_fitted:
            # Scale features
            feature_type = 'combined'
            if feature_type in self.scalers:
                X_scaled = self.scalers[feature_type].transform(X)
            else:
                X_scaled = X
            
            # Isolation Forest score
            try:
                iso_score = self.isolation_forest.score_samples(X_scaled)[0]
                scores['isolation_forest'] = float(iso_score)
            except Exception as e:
                logger.warning(f"Isolation Forest scoring failed: {e}")
                scores['isolation_forest'] = 0.0
            
            # Elliptic Envelope score (Mahalanobis distance)
            try:
                ee_score = self.elliptic_envelope.score_samples(X_scaled)[0]
                scores['elliptic_envelope'] = float(ee_score)
            except Exception as e:
                logger.warning(f"Elliptic Envelope scoring failed: {e}")
                scores['elliptic_envelope'] = 0.0
            
            # Neural network reconstruction error
            try:
                reconstruction_error = self._compute_reconstruction_error(feature_vector)
                scores['neural_reconstruction'] = float(-reconstruction_error)  # Negative for consistency
            except Exception as e:
                logger.warning(f"Neural reconstruction failed: {e}")
                scores['neural_reconstruction'] = 0.0
        else:
            # Return neutral scores if not fitted
            scores = {
                'isolation_forest': 0.0,
                'elliptic_envelope': 0.0,
                'neural_reconstruction': 0.0
            }
        
        # Combined score
        if scores:
            scores['combined'] = float(np.mean(list(scores.values())))
        
        return scores
    
    def _compute_reconstruction_error(self, feature_vector: np.ndarray) -> float:
        """Compute reconstruction error using neural network."""
        # Convert to tensor
        x = torch.from_numpy(feature_vector).float().unsqueeze(0)
        
        # Forward pass
        self.neural_detector.eval()
        with torch.no_grad():
            reconstruction = self.neural_detector(x)
        
        # Compute MSE
        error = torch.nn.functional.mse_loss(reconstruction, x).item()
        
        return error
    
    def _is_significant_anomaly(self, anomaly_scores: Dict[str, float]) -> bool:
        """Determine if scores indicate significant anomaly."""
        # Check if any method detects strong anomaly
        for method, score in anomaly_scores.items():
            if method == 'combined':
                continue
            if score < self.anomaly_thresholds['moderate']:
                return True
        
        # Check combined score
        return anomaly_scores.get('combined', 0) < self.anomaly_thresholds['mild']
    
    def _classify_anomaly_type(self, 
                              features: Dict[str, np.ndarray],
                              anomaly_scores: Dict[str, float],
                              performance_metrics: Optional[Dict[str, float]]) -> List[str]:
        """Classify the type of anomaly detected."""
        anomaly_types = []
        
        # Statistical anomaly
        if anomaly_scores.get('isolation_forest', 0) < self.anomaly_thresholds['moderate']:
            anomaly_types.append('statistical')
        
        # Structural anomaly
        if self._check_structural_anomaly(features):
            anomaly_types.append('structural')
        
        # Temporal anomaly
        if 'temporal_features' in features:
            if self._check_temporal_anomaly(features['temporal_features']):
                anomaly_types.append('temporal')
        
        # Multimodal anomaly
        if len(features) > 2 and anomaly_scores.get('elliptic_envelope', 0) < self.anomaly_thresholds['moderate']:
            anomaly_types.append('multimodal')
        
        # Performance anomaly
        if performance_metrics:
            if self._check_performance_anomaly(features, performance_metrics):
                anomaly_types.append('performance')
        
        # Emerging pattern
        if anomaly_scores.get('neural_reconstruction', 0) < self.anomaly_thresholds['mild']:
            if not any(t in anomaly_types for t in ['statistical', 'structural']):
                anomaly_types.append('emerging')
        
        return anomaly_types
    
    def _check_structural_anomaly(self, features: Dict[str, np.ndarray]) -> bool:
        """Check for structural anomalies in content."""
        # Check for unusual feature dimensions
        expected_dims = {
            'visual_features': (512,),
            'audio_features': (128,),
            'temporal_features': (64,)
        }
        
        for feature_type, expected_shape in expected_dims.items():
            if feature_type in features:
                actual_shape = features[feature_type].shape
                if len(actual_shape) != len(expected_shape):
                    return True
        
        # Check for missing expected features
        if len(features) < 2:
            return True
        
        return False
    
    def _check_temporal_anomaly(self, temporal_features: np.ndarray) -> bool:
        """Check for temporal anomalies."""
        if temporal_features.size < 10:
            return False
        
        # Check for sudden changes
        if len(temporal_features.shape) == 1:
            diffs = np.abs(np.diff(temporal_features))
            if np.max(diffs) > 3 * np.mean(diffs):
                return True
        
        # Check for unusual patterns
        autocorr = np.correlate(temporal_features, temporal_features, mode='same')
        if np.std(autocorr) > 2 * np.mean(autocorr):
            return True
        
        return False
    
    def _check_performance_anomaly(self, 
                                  features: Dict[str, np.ndarray],
                                  performance_metrics: Dict[str, float]) -> bool:
        """Check if performance is anomalous given features."""
        # Simple heuristic: check if high performance with low feature quality
        feature_quality = np.mean([np.mean(f) for f in features.values() if f.size > 0])
        performance = performance_metrics.get('engagement_score', 0.5)
        
        # High performance with low quality features
        if performance > 0.8 and feature_quality < 0.3:
            return True
        
        # Low performance with high quality features
        if performance < 0.2 and feature_quality > 0.7:
            return True
        
        return False
    
    def _analyze_anomaly_characteristics(self, 
                                       feature_vector: np.ndarray,
                                       anomaly_scores: Dict[str, float]) -> Dict[str, Any]:
        """Analyze characteristics of the detected anomaly."""
        characteristics = {}
        
        # Deviation analysis
        if hasattr(self, 'feature_means') and hasattr(self, 'feature_stds'):
            z_scores = (feature_vector - self.feature_means) / (self.feature_stds + 1e-6)
            
            characteristics['max_deviation'] = float(np.max(np.abs(z_scores)))
            characteristics['deviation_dims'] = int(np.sum(np.abs(z_scores) > 2))
            
            # Find most anomalous dimensions
            top_anomalous_dims = np.argsort(np.abs(z_scores))[-5:]
            characteristics['top_anomalous_features'] = top_anomalous_dims.tolist()
        
        # Isolation characteristics
        characteristics['isolation_score'] = anomaly_scores.get('isolation_forest', 0.0)
        characteristics['distance_score'] = anomaly_scores.get('elliptic_envelope', 0.0)
        characteristics['reconstruction_score'] = anomaly_scores.get('neural_reconstruction', 0.0)
        
        # Anomaly consistency
        score_variance = np.var(list(anomaly_scores.values()))
        characteristics['detection_consistency'] = float(1.0 - min(1.0, score_variance))
        
        return characteristics
    
    def _assess_anomaly_value(self, 
                            anomaly_scores: Dict[str, float],
                            performance_metrics: Optional[Dict[str, float]]) -> Dict[str, Any]:
        """Assess if anomaly represents valuable innovation or risk."""
        value_assessment = {
            'type': 'unknown',
            'confidence': 0.0,
            'reasoning': []
        }
        
        if not performance_metrics:
            value_assessment['reasoning'].append('No performance data available')
            return value_assessment
        
        performance = performance_metrics.get('engagement_score', 0.5)
        viral_potential = performance_metrics.get('viral_potential', 0.5)
        
        # High-performing anomaly = potential innovation
        if performance > 0.7 and viral_potential > 0.6:
            value_assessment['type'] = 'innovation'
            value_assessment['confidence'] = min(performance, viral_potential)
            value_assessment['reasoning'].extend([
                'High performance despite unusual features',
                'Strong viral potential',
                'May represent new successful pattern'
            ])
        
        # Low-performing anomaly = risk
        elif performance < 0.3:
            value_assessment['type'] = 'risk'
            value_assessment['confidence'] = 1.0 - performance
            value_assessment['reasoning'].extend([
                'Poor performance with anomalous features',
                'Deviation from successful patterns',
                'Likely indicates content issues'
            ])
        
        # Moderate performance = experimental
        else:
            value_assessment['type'] = 'experimental'
            value_assessment['confidence'] = 0.5
            value_assessment['reasoning'].extend([
                'Moderate performance with unusual features',
                'Requires further monitoring',
                'May evolve into innovation or risk'
            ])
        
        return value_assessment
    
    def _calculate_severity(self, anomaly_scores: Dict[str, float]) -> str:
        """Calculate anomaly severity level."""
        combined_score = anomaly_scores.get('combined', 0.0)
        
        if combined_score < self.anomaly_thresholds['severe']:
            return 'severe'
        elif combined_score < self.anomaly_thresholds['moderate']:
            return 'moderate'
        elif combined_score < self.anomaly_thresholds['mild']:
            return 'mild'
        else:
            return 'none'
    
    def _generate_anomaly_recommendations(self, 
                                        anomaly_types: List[str],
                                        anomaly_value: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate recommendations based on anomaly analysis."""
        recommendations = []
        
        # Value-based recommendations
        if anomaly_value['type'] == 'innovation':
            recommendations.append({
                'action': 'Analyze and replicate',
                'priority': 'high',
                'details': [
                    'Study what makes this anomaly successful',
                    'Extract key differentiating features',
                    'Test similar approaches in controlled experiments'
                ]
            })
        
        elif anomaly_value['type'] == 'risk':
            recommendations.append({
                'action': 'Avoid and learn',
                'priority': 'high',
                'details': [
                    'Identify specific features causing poor performance',
                    'Add to negative pattern database',
                    'Implement checks to prevent similar content'
                ]
            })
        
        elif anomaly_value['type'] == 'experimental':
            recommendations.append({
                'action': 'Monitor closely',
                'priority': 'medium',
                'details': [
                    'Track performance over time',
                    'Compare with similar content',
                    'Adjust strategy based on results'
                ]
            })
        
        # Type-specific recommendations
        if 'temporal' in anomaly_types:
            recommendations.append({
                'action': 'Review pacing and rhythm',
                'priority': 'medium',
                'details': [
                    'Check for unusual cuts or transitions',
                    'Verify temporal consistency',
                    'Consider audience expectations'
                ]
            })
        
        if 'structural' in anomaly_types:
            recommendations.append({
                'action': 'Verify content structure',
                'priority': 'high',
                'details': [
                    'Check format compatibility',
                    'Ensure all components are properly integrated',
                    'Test on target platforms'
                ]
            })
        
        return recommendations
    
    def _store_anomaly(self, 
                      features: Dict[str, np.ndarray],
                      analysis: Dict[str, Any],
                      performance_metrics: Optional[Dict[str, float]]):
        """Store anomaly for future reference and learning."""
        anomaly_id = f"anomaly_{datetime.now().timestamp()}"
        
        self.anomaly_history[anomaly_id] = {
            'timestamp': datetime.now(),
            'features': {k: v.copy() for k, v in features.items()},
            'analysis': analysis,
            'performance_metrics': performance_metrics
        }
        
        # Update normal patterns if this is a successful anomaly
        if performance_metrics and performance_metrics.get('engagement_score', 0) > 0.7:
            feature_vector = self._prepare_feature_vector(features)
            self.normal_patterns['innovative'].append(feature_vector)
    
    def train(self, training_data: List[Tuple[Dict[str, np.ndarray], Dict[str, float]]]):
        """
        Train anomaly detection models on normal data.
        
        Args:
            training_data: List of (features, metrics) tuples
        """
        if len(training_data) < self.min_samples_for_detection:
            logger.warning(f"Insufficient training data: {len(training_data)} samples")
            return
        
        # Prepare training features
        X = []
        performance_scores = []
        
        for features, metrics in training_data:
            feature_vector = self._prepare_feature_vector(features)
            X.append(feature_vector)
            performance_scores.append(metrics.get('engagement_score', 0.5))
        
        X = np.array(X)
        
        # Store statistics
        self.feature_means = np.mean(X, axis=0)
        self.feature_stds = np.std(X, axis=0)
        
        # Scale features
        feature_type = 'combined'
        if feature_type not in self.scalers:
            self.scalers[feature_type] = StandardScaler()
        
        X_scaled = self.scalers[feature_type].fit_transform(X)
        
        # Train Isolation Forest
        self.isolation_forest.fit(X_scaled)
        
        # Train Elliptic Envelope (only on high-performing samples)
        high_perf_indices = [i for i, score in enumerate(performance_scores) if score > 0.6]
        if len(high_perf_indices) > 10:
            X_high_perf = X_scaled[high_perf_indices]
            self.elliptic_envelope.fit(X_high_perf)
        
        # Train neural network autoencoder
        self._train_neural_detector(X_scaled)
        
        self.is_fitted = True
        logger.info(f"Trained anomaly detector on {len(X)} samples")
    
    def _train_neural_detector(self, X: np.ndarray, epochs: int = 50):
        """Train neural network autoencoder."""
        # Convert to tensor
        X_tensor = torch.from_numpy(X).float()
        
        # Training settings
        optimizer = torch.optim.Adam(self.neural_detector.parameters(), lr=0.001)
        criterion = nn.MSELoss()
        
        self.neural_detector.train()
        
        for epoch in range(epochs):
            # Forward pass
            reconstructions = self.neural_detector(X_tensor)
            
            # Compute loss
            loss = criterion(reconstructions, X_tensor)
            
            # Backward pass
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            
            if epoch % 10 == 0:
                logger.debug(f"Neural detector training - Epoch {epoch}, Loss: {loss.item():.4f}")
    
    def get_anomaly_summary(self, time_period: Optional[int] = 7) -> Dict[str, Any]:
        """
        Get summary of recent anomalies.
        
        Args:
            time_period: Time period in days
            
        Returns:
            Anomaly summary
        """
        if time_period:
            cutoff = datetime.now() - timedelta(days=time_period)
            recent_anomalies = {
                aid: data for aid, data in self.anomaly_history.items()
                if data['timestamp'] >= cutoff
            }
        else:
            recent_anomalies = self.anomaly_history
        
        if not recent_anomalies:
            return {'status': 'no_anomalies_detected'}
        
        # Categorize anomalies
        anomaly_categories = defaultdict(list)
        value_distribution = defaultdict(int)
        
        for aid, data in recent_anomalies.items():
            # By type
            for atype in data['analysis']['anomaly_classification']:
                anomaly_categories[atype].append(aid)
            
            # By value
            value_type = data['analysis']['anomaly_value']['type']
            value_distribution[value_type] += 1
        
        # Find most common characteristics
        all_characteristics = []
        for data in recent_anomalies.values():
            if 'top_anomalous_features' in data['analysis']['anomaly_characteristics']:
                all_characteristics.extend(
                    data['analysis']['anomaly_characteristics']['top_anomalous_features']
                )
        
        # Count occurrences
        characteristic_counts = defaultdict(int)
        for char in all_characteristics:
            characteristic_counts[char] += 1
        
        top_characteristics = sorted(
            characteristic_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        return {
            'status': 'analyzed',
            'time_period_days': time_period,
            'total_anomalies': len(recent_anomalies),
            'anomaly_types': {k: len(v) for k, v in anomaly_categories.items()},
            'value_distribution': dict(value_distribution),
            'top_anomalous_features': top_characteristics,
            'severity_distribution': self._get_severity_distribution(recent_anomalies),
            'actionable_insights': self._generate_actionable_insights(
                anomaly_categories, value_distribution
            )
        }
    
    def _get_severity_distribution(self, anomalies: Dict[str, Any]) -> Dict[str, int]:
        """Get distribution of anomaly severities."""
        severity_counts = defaultdict(int)
        
        for data in anomalies.values():
            severity = data['analysis']['severity']
            severity_counts[severity] += 1
        
        return dict(severity_counts)
    
    def _generate_actionable_insights(self, 
                                    anomaly_categories: Dict[str, List],
                                    value_distribution: Dict[str, int]) -> List[str]:
        """Generate actionable insights from anomaly analysis."""
        insights = []
        
        # Innovation opportunities
        if value_distribution.get('innovation', 0) > 0:
            insights.append(
                f"Found {value_distribution['innovation']} innovative anomalies - "
                "analyze for new content strategies"
            )
        
        # Risk warnings
        if value_distribution.get('risk', 0) > 3:
            insights.append(
                f"Detected {value_distribution['risk']} risky patterns - "
                "review content creation guidelines"
            )
        
        # Structural issues
        if len(anomaly_categories.get('structural', [])) > 2:
            insights.append(
                "Multiple structural anomalies detected - "
                "verify content processing pipeline"
            )
        
        # Emerging patterns
        if len(anomaly_categories.get('emerging', [])) > 5:
            insights.append(
                "Several emerging patterns detected - "
                "potential new content trends developing"
            )
        
        return insights