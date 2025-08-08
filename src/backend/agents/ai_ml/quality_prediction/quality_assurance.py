"""
Quality Assurance Module
========================

Ensures quality control for AI predictions and outputs.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class QualityLevel(Enum):
    """Quality levels for predictions."""
    EXCELLENT = "excellent"
    GOOD = "good"
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    UNACCEPTABLE = "unacceptable"


@dataclass
class QualityMetrics:
    """Quality metrics for predictions."""
    confidence: float
    consistency: float
    accuracy: float
    reliability: float
    overall_score: float
    quality_level: QualityLevel


class QualityAssurance:
    """Quality assurance system for AI predictions."""
    
    def __init__(self):
        """Initialize quality assurance system."""
        self.min_confidence = 0.7
        self.min_consistency = 0.8
        self.min_accuracy = 0.75
        self.min_reliability = 0.8
        
    def assess_prediction_quality(self, prediction: Dict[str, Any]) -> QualityMetrics:
        """
        Assess the quality of a prediction.
        
        Args:
            prediction: Prediction data to assess
            
        Returns:
            Quality metrics for the prediction
        """
        try:
            # Calculate individual metrics
            confidence = prediction.get('confidence', 0.0)
            consistency = self._calculate_consistency(prediction)
            accuracy = self._calculate_accuracy(prediction)
            reliability = self._calculate_reliability(prediction)
            
            # Calculate overall score
            overall_score = (confidence + consistency + accuracy + reliability) / 4
            
            # Determine quality level
            quality_level = self._determine_quality_level(overall_score)
            
            return QualityMetrics(
                confidence=confidence,
                consistency=consistency,
                accuracy=accuracy,
                reliability=reliability,
                overall_score=overall_score,
                quality_level=quality_level
            )
            
        except Exception as e:
            logger.error(f"Error assessing prediction quality: {e}")
            return QualityMetrics(
                confidence=0.0,
                consistency=0.0,
                accuracy=0.0,
                reliability=0.0,
                overall_score=0.0,
                quality_level=QualityLevel.UNACCEPTABLE
            )
    
    def _calculate_consistency(self, prediction: Dict[str, Any]) -> float:
        """Calculate consistency score."""
        # Simple consistency check based on prediction variance
        scores = prediction.get('scores', [])
        if len(scores) < 2:
            return 0.8  # Default for single predictions
        
        # Calculate variance
        mean_score = sum(scores) / len(scores)
        variance = sum((score - mean_score) ** 2 for score in scores) / len(scores)
        
        # Convert variance to consistency score (lower variance = higher consistency)
        consistency = max(0.0, 1.0 - variance)
        return consistency
    
    def _calculate_accuracy(self, prediction: Dict[str, Any]) -> float:
        """Calculate accuracy score."""
        # Use model's reported accuracy or default
        return prediction.get('accuracy', 0.75)
    
    def _calculate_reliability(self, prediction: Dict[str, Any]) -> float:
        """Calculate reliability score."""
        # Use model's reported reliability or calculate from metadata
        model_age = prediction.get('model_age_days', 0)
        training_data_size = prediction.get('training_data_size', 1000)
        
        # Reliability decreases with model age and increases with training data
        age_factor = max(0.5, 1.0 - (model_age / 365))  # Decreases over a year
        data_factor = min(1.0, training_data_size / 10000)  # Increases with more data
        
        reliability = (age_factor + data_factor) / 2
        return reliability
    
    def _determine_quality_level(self, overall_score: float) -> QualityLevel:
        """Determine quality level from overall score."""
        if overall_score >= 0.9:
            return QualityLevel.EXCELLENT
        elif overall_score >= 0.8:
            return QualityLevel.GOOD
        elif overall_score >= 0.6:
            return QualityLevel.ACCEPTABLE
        elif overall_score >= 0.4:
            return QualityLevel.POOR
        else:
            return QualityLevel.UNACCEPTABLE
    
    def is_acceptable_quality(self, metrics: QualityMetrics) -> bool:
        """Check if quality metrics meet minimum standards."""
        return (
            metrics.confidence >= self.min_confidence and
            metrics.consistency >= self.min_consistency and
            metrics.accuracy >= self.min_accuracy and
            metrics.reliability >= self.min_reliability and
            metrics.quality_level != QualityLevel.UNACCEPTABLE
        )
    
    def get_quality_report(self, metrics: QualityMetrics) -> Dict[str, Any]:
        """Generate a quality report."""
        return {
            'quality_level': metrics.quality_level.value,
            'overall_score': metrics.overall_score,
            'metrics': {
                'confidence': metrics.confidence,
                'consistency': metrics.consistency,
                'accuracy': metrics.accuracy,
                'reliability': metrics.reliability
            },
            'acceptable': self.is_acceptable_quality(metrics),
            'recommendations': self._generate_recommendations(metrics)
        }
    
    def _generate_recommendations(self, metrics: QualityMetrics) -> List[str]:
        """Generate recommendations for improving quality."""
        recommendations = []
        
        if metrics.confidence < self.min_confidence:
            recommendations.append("Increase model confidence through additional training")
        
        if metrics.consistency < self.min_consistency:
            recommendations.append("Improve model consistency through regularization")
        
        if metrics.accuracy < self.min_accuracy:
            recommendations.append("Enhance model accuracy with better training data")
        
        if metrics.reliability < self.min_reliability:
            recommendations.append("Update model with recent training data")
        
        if not recommendations:
            recommendations.append("Quality meets all standards")
        
        return recommendations


class QualityAssuranceNetwork(nn.Module):
    """Neural network for ML-based quality assurance."""
    
    def __init__(self, input_dim: int = 128, hidden_dim: int = 64):
        super().__init__()
        
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2),
            nn.Dropout(0.2)
        )
        
        # Quality prediction heads
        self.confidence_head = nn.Linear(hidden_dim // 2, 1)
        self.consistency_head = nn.Linear(hidden_dim // 2, 1)
        self.accuracy_head = nn.Linear(hidden_dim // 2, 1)
        self.reliability_head = nn.Linear(hidden_dim // 2, 1)
        
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Forward pass through the network."""
        features = self.feature_extractor(x)
        
        return {
            'confidence': torch.sigmoid(self.confidence_head(features)),
            'consistency': torch.sigmoid(self.consistency_head(features)),
            'accuracy': torch.sigmoid(self.accuracy_head(features)),
            'reliability': torch.sigmoid(self.reliability_head(features))
        }


class QualityAssuranceML(QualityAssurance):
    """ML-enhanced quality assurance system."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__()
        self.config = config or {}
        
        # Initialize ML model
        self.model = QualityAssuranceNetwork()
        self.model_trained = False
        
        # Training data buffer
        self.training_data = []
        self.training_labels = []
        
        # Performance tracking
        self.prediction_history = []
        
        logger.info("ML Quality Assurance system initialized")
    
    def assess_prediction_quality_ml(self, 
                                   prediction: Dict[str, Any],
                                   features: Optional[np.ndarray] = None) -> QualityMetrics:
        """Assess prediction quality using ML model."""
        try:
            # If features provided, use ML model
            if features is not None and self.model_trained:
                return self._ml_assessment(prediction, features)
            else:
                # Fallback to rule-based assessment
                return super().assess_prediction_quality(prediction)
                
        except Exception as e:
            logger.error(f"Error in ML quality assessment: {e}")
            return super().assess_prediction_quality(prediction)
    
    def _ml_assessment(self, prediction: Dict[str, Any], features: np.ndarray) -> QualityMetrics:
        """Perform ML-based quality assessment."""
        # Prepare input tensor
        input_tensor = torch.FloatTensor(features).unsqueeze(0)
        
        # Get ML predictions
        self.model.eval()
        with torch.no_grad():
            ml_outputs = self.model(input_tensor)
        
        # Extract quality metrics
        confidence = float(ml_outputs['confidence'].item())
        consistency = float(ml_outputs['consistency'].item())
        accuracy = float(ml_outputs['accuracy'].item())
        reliability = float(ml_outputs['reliability'].item())
        
        # Calculate overall score
        overall_score = (confidence + consistency + accuracy + reliability) / 4
        
        # Determine quality level
        quality_level = self._determine_quality_level(overall_score)
        
        return QualityMetrics(
            confidence=confidence,
            consistency=consistency,
            accuracy=accuracy,
            reliability=reliability,
            overall_score=overall_score,
            quality_level=quality_level
        )
    
    def train_model(self, training_data: List[Dict[str, Any]], 
                   training_labels: List[Dict[str, float]]) -> bool:
        """Train the ML quality assessment model."""
        try:
            if len(training_data) < 10:
                logger.warning("Insufficient training data for ML model")
                return False
            
            # Prepare training data
            X = torch.stack([torch.FloatTensor(data['features']) for data in training_data])
            y = torch.stack([torch.FloatTensor([
                labels['confidence'],
                labels['consistency'], 
                labels['accuracy'],
                labels['reliability']
            ]) for labels in training_labels])
            
            # Simple training loop
            optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
            criterion = nn.MSELoss()
            
            self.model.train()
            for epoch in range(100):
                optimizer.zero_grad()
                outputs = self.model(X)
                
                # Calculate loss for each head
                loss = 0
                for i, metric in enumerate(['confidence', 'consistency', 'accuracy', 'reliability']):
                    pred = outputs[metric].squeeze()
                    target = y[:, i]
                    loss += criterion(pred, target)
                
                loss.backward()
                optimizer.step()
                
                if epoch % 20 == 0:
                    logger.info(f"Training epoch {epoch}, loss: {loss.item():.4f}")
            
            self.model_trained = True
            logger.info("ML quality assessment model trained successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error training ML model: {e}")
            return False
    
    def add_training_example(self, prediction: Dict[str, Any], 
                           features: np.ndarray, 
                           actual_quality: QualityMetrics):
        """Add a training example to the model."""
        self.training_data.append({
            'features': features,
            'prediction': prediction
        })
        
        self.training_labels.append({
            'confidence': actual_quality.confidence,
            'consistency': actual_quality.consistency,
            'accuracy': actual_quality.accuracy,
            'reliability': actual_quality.reliability
        })
        
        # Retrain model if we have enough data
        if len(self.training_data) >= 50 and len(self.training_data) % 10 == 0:
            self.train_model(self.training_data, self.training_labels)
    
    def get_quality_insights(self) -> Dict[str, Any]:
        """Get insights from quality assessment history."""
        if not self.prediction_history:
            return {'message': 'No quality assessment history available'}
        
        # Calculate statistics
        quality_scores = [p['overall_score'] for p in self.prediction_history]
        confidence_scores = [p['confidence'] for p in self.prediction_history]
        
        return {
            'total_assessments': len(self.prediction_history),
            'average_quality': np.mean(quality_scores),
            'average_confidence': np.mean(confidence_scores),
            'quality_distribution': {
                'excellent': len([s for s in quality_scores if s >= 0.9]),
                'good': len([s for s in quality_scores if 0.8 <= s < 0.9]),
                'acceptable': len([s for s in quality_scores if 0.6 <= s < 0.8]),
                'poor': len([s for s in quality_scores if 0.4 <= s < 0.6]),
                'unacceptable': len([s for s in quality_scores if s < 0.4])
            },
            'ml_model_trained': self.model_trained,
            'training_examples': len(self.training_data)
        }
    
    def assess_prediction_quality(self, prediction: Dict[str, Any]) -> QualityMetrics:
        """Enhanced assess_prediction_quality that tracks history."""
        metrics = super().assess_prediction_quality(prediction)
        
        # Track in history
        self.prediction_history.append({
            'timestamp': np.datetime64('now'),
            'confidence': metrics.confidence,
            'consistency': metrics.consistency,
            'accuracy': metrics.accuracy,
            'reliability': metrics.reliability,
            'overall_score': metrics.overall_score,
            'quality_level': metrics.quality_level.value
        })
        
        # Keep only recent history
        if len(self.prediction_history) > 1000:
            self.prediction_history.pop(0)
        
        return metrics


# Global instances
quality_assurance = QualityAssurance()
quality_assurance_ml = QualityAssuranceML()