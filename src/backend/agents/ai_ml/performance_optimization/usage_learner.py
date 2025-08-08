"""
Usage Pattern Learner - Performance Optimization Engine Component
================================================================

Neural networks for predictive optimization based on usage patterns
with continuous learning and adaptive behavior prediction.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)


@dataclass
class UsagePattern:
    """Detected usage pattern."""
    pattern_id: str
    pattern_type: str
    features: np.ndarray
    frequency: float
    confidence: float
    prediction_accuracy: float
    detected_at: datetime


class UsagePatternNetwork(nn.Module):
    """Neural network for usage pattern learning."""
    
    def __init__(self, input_dim: int = 32, hidden_dim: int = 64, output_dim: int = 16):
        super().__init__()
        
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, output_dim)
        )
        
        self.predictor = nn.Sequential(
            nn.Linear(output_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, input_dim),
            nn.Tanh()
        )
        
        self.classifier = nn.Sequential(
            nn.Linear(output_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 8),  # 8 pattern classes
            nn.Softmax(dim=1)
        )
    
    def forward(self, x):
        encoded = self.encoder(x)
        predicted = self.predictor(encoded)
        classification = self.classifier(encoded)
        return encoded, predicted, classification


class UsagePatternLearner:
    """
    Neural network-based usage pattern learning system.
    
    Learns from historical usage data to predict future patterns
    and optimize resource allocation proactively.
    """
    
    def __init__(self, learning_rate: float = 0.001):
        self.learning_rate = learning_rate
        
        # Neural network
        self.network = UsagePatternNetwork()
        self.optimizer = optim.Adam(self.network.parameters(), lr=learning_rate)
        self.criterion = nn.MSELoss()
        self.classification_criterion = nn.CrossEntropyLoss()
        
        # Data preprocessing
        self.scaler = StandardScaler()
        self.is_fitted = False
        
        # Pattern detection
        self.pattern_detector = KMeans(n_clusters=8, random_state=42)
        self.detected_patterns: Dict[str, UsagePattern] = {}
        
        # Training data
        self.training_data: deque = deque(maxlen=10000)
        self.feature_history: deque = deque(maxlen=5000)
        
        # Learning state
        self.is_training = False
        self.training_epochs = 0
        self.last_training_time = None
        
        # Performance tracking
        self.prediction_accuracy: deque = deque(maxlen=100)
        self.pattern_frequencies: Dict[str, int] = {}
        
        logger.info("UsagePatternLearner initialized")
    
    def extract_features(self, metrics: List[Any]) -> Optional[np.ndarray]:
        """Extract features from performance metrics."""
        try:
            if not metrics:
                return None
            
            features = []
            
            # Temporal features
            now = datetime.now()
            hour_of_day = now.hour / 24.0
            day_of_week = now.weekday() / 7.0
            features.extend([hour_of_day, day_of_week])
            
            # Resource utilization features
            latest_metric = metrics[-1]
            
            # Basic metrics
            features.extend([
                getattr(latest_metric, 'cpu_percent', 0) / 100.0,
                getattr(latest_metric, 'memory_percent', 0) / 100.0,
                getattr(latest_metric, 'gpu_percent', 0) / 100.0,
                getattr(latest_metric, 'disk_io_read', 0) / 1000.0,  # Normalize
                getattr(latest_metric, 'disk_io_write', 0) / 1000.0,
                getattr(latest_metric, 'network_io_sent', 0) / 1000.0,
                getattr(latest_metric, 'network_io_recv', 0) / 1000.0,
                getattr(latest_metric, 'active_tasks', 0) / 10.0,  # Normalize
            ])
            
            # Statistical features over recent history
            if len(metrics) >= 5:
                recent_metrics = metrics[-5:]
                
                # CPU statistics
                cpu_values = [getattr(m, 'cpu_percent', 0) for m in recent_metrics]
                features.extend([
                    np.mean(cpu_values) / 100.0,
                    np.std(cpu_values) / 100.0,
                    np.max(cpu_values) / 100.0,
                    np.min(cpu_values) / 100.0
                ])
                
                # Memory statistics
                memory_values = [getattr(m, 'memory_percent', 0) for m in recent_metrics]
                features.extend([
                    np.mean(memory_values) / 100.0,
                    np.std(memory_values) / 100.0,
                    np.max(memory_values) / 100.0,
                    np.min(memory_values) / 100.0
                ])
                
                # GPU statistics
                gpu_values = [getattr(m, 'gpu_percent', 0) for m in recent_metrics]
                features.extend([
                    np.mean(gpu_values) / 100.0,
                    np.std(gpu_values) / 100.0,
                    np.max(gpu_values) / 100.0,
                    np.min(gpu_values) / 100.0
                ])
                
                # Task statistics
                task_values = [getattr(m, 'active_tasks', 0) for m in recent_metrics]
                features.extend([
                    np.mean(task_values) / 10.0,
                    np.std(task_values) / 10.0,
                    np.max(task_values) / 10.0,
                    np.min(task_values) / 10.0
                ])
            else:
                # Fill with zeros if insufficient history
                features.extend([0.0] * 16)
            
            # Trend features
            if len(metrics) >= 3:
                recent_cpu = [getattr(m, 'cpu_percent', 0) for m in metrics[-3:]]
                recent_memory = [getattr(m, 'memory_percent', 0) for m in metrics[-3:]]
                
                # Simple trend calculation
                cpu_trend = (recent_cpu[-1] - recent_cpu[0]) / 100.0
                memory_trend = (recent_memory[-1] - recent_memory[0]) / 100.0
                
                features.extend([cpu_trend, memory_trend])
            else:
                features.extend([0.0, 0.0])
            
            # Pad or truncate to exactly 32 features
            while len(features) < 32:
                features.append(0.0)
            features = features[:32]
            
            return np.array(features, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            return None
    
    def update_patterns(self, metrics: List[Any]) -> bool:
        """Update usage patterns with new metrics."""
        try:
            # Extract features
            features = self.extract_features(metrics)
            if features is None:
                return False
            
            # Add to feature history
            self.feature_history.append({
                'features': features,
                'timestamp': datetime.now(),
                'metrics': metrics[-1] if metrics else None
            })
            
            # Detect patterns periodically
            if len(self.feature_history) >= 100 and len(self.feature_history) % 50 == 0:
                self._detect_patterns()
            
            # Update training data
            if len(self.feature_history) >= 2:
                # Create training sample (current features -> next features)
                current_features = list(self.feature_history)[-2]['features']
                next_features = features
                
                self.training_data.append({
                    'input': current_features,
                    'target': next_features,
                    'timestamp': datetime.now()
                })
            
            # Train model periodically
            if len(self.training_data) >= 100 and not self.is_training:
                self._train_model()
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating patterns: {e}")
            return False
    
    def _detect_patterns(self):
        """Detect usage patterns using clustering."""
        try:
            if len(self.feature_history) < 100:
                return
            
            # Prepare data for clustering
            features_array = np.array([
                item['features'] for item in list(self.feature_history)[-1000:]
            ])
            
            # Normalize features
            if not self.is_fitted:
                self.scaler.fit(features_array)
                self.is_fitted = True
            
            normalized_features = self.scaler.transform(features_array)
            
            # Perform clustering
            cluster_labels = self.pattern_detector.fit_predict(normalized_features)
            
            # Analyze clusters
            unique_labels = np.unique(cluster_labels)
            current_time = datetime.now()
            
            for label in unique_labels:
                pattern_id = f"pattern_{label}"
                cluster_mask = cluster_labels == label
                cluster_features = normalized_features[cluster_mask]
                
                # Calculate pattern characteristics
                centroid = np.mean(cluster_features, axis=0)
                frequency = np.sum(cluster_mask) / len(cluster_labels)
                confidence = 1.0 - np.std(cluster_features, axis=0).mean()
                
                # Update pattern
                if pattern_id in self.detected_patterns:
                    # Update existing pattern
                    pattern = self.detected_patterns[pattern_id]
                    pattern.features = 0.9 * pattern.features + 0.1 * centroid
                    pattern.frequency = 0.9 * pattern.frequency + 0.1 * frequency
                    pattern.confidence = 0.9 * pattern.confidence + 0.1 * confidence
                else:
                    # Create new pattern
                    pattern = UsagePattern(
                        pattern_id=pattern_id,
                        pattern_type=self._classify_pattern_type(centroid),
                        features=centroid,
                        frequency=frequency,
                        confidence=confidence,
                        prediction_accuracy=0.5,  # Initial value
                        detected_at=current_time
                    )
                    self.detected_patterns[pattern_id] = pattern
                
                # Update frequency counter
                self.pattern_frequencies[pattern_id] = self.pattern_frequencies.get(pattern_id, 0) + 1
            
            logger.debug(f"Detected {len(unique_labels)} usage patterns")
            
        except Exception as e:
            logger.error(f"Error detecting patterns: {e}")
    
    def _classify_pattern_type(self, features: np.ndarray) -> str:
        """Classify pattern type based on features."""
        try:
            # Simple heuristic classification
            cpu_level = features[2] if len(features) > 2 else 0  # CPU usage feature
            memory_level = features[3] if len(features) > 3 else 0  # Memory usage feature
            gpu_level = features[4] if len(features) > 4 else 0  # GPU usage feature
            
            if cpu_level > 0.8:
                return "cpu_intensive"
            elif memory_level > 0.8:
                return "memory_intensive"
            elif gpu_level > 0.8:
                return "gpu_intensive"
            elif cpu_level < 0.2 and memory_level < 0.2:
                return "idle"
            elif 0.4 < cpu_level < 0.8:
                return "balanced_load"
            else:
                return "variable_load"
                
        except Exception:
            return "unknown"
    
    def _train_model(self):
        """Train the neural network model."""
        try:
            if len(self.training_data) < 50:
                return
            
            self.is_training = True
            
            # Prepare training data
            inputs = []
            targets = []
            labels = []
            
            for sample in list(self.training_data)[-1000:]:  # Use recent data
                inputs.append(sample['input'])
                targets.append(sample['target'])
                
                # Create classification label based on pattern detection
                label = self._get_pattern_label(sample['input'])
                labels.append(label)
            
            inputs = np.array(inputs)
            targets = np.array(targets)
            labels = np.array(labels)
            
            # Normalize data
            if not self.is_fitted:
                self.scaler.fit(inputs)
                self.is_fitted = True
            
            normalized_inputs = self.scaler.transform(inputs)
            normalized_targets = self.scaler.transform(targets)
            
            # Convert to tensors
            input_tensor = torch.FloatTensor(normalized_inputs)
            target_tensor = torch.FloatTensor(normalized_targets)
            label_tensor = torch.LongTensor(labels)
            
            # Training loop
            epochs = 10
            batch_size = min(32, len(inputs))
            
            self.network.train()
            
            for epoch in range(epochs):
                total_loss = 0
                
                # Mini-batch training
                for i in range(0, len(inputs), batch_size):
                    end_idx = min(i + batch_size, len(inputs))
                    
                    batch_input = input_tensor[i:end_idx]
                    batch_target = target_tensor[i:end_idx]
                    batch_labels = label_tensor[i:end_idx]
                    
                    # Forward pass
                    encoded, predicted, classified = self.network(batch_input)
                    
                    # Calculate losses
                    prediction_loss = self.criterion(predicted, batch_target)
                    classification_loss = self.classification_criterion(classified, batch_labels)
                    
                    total_loss_batch = prediction_loss + 0.1 * classification_loss
                    
                    # Backward pass
                    self.optimizer.zero_grad()
                    total_loss_batch.backward()
                    self.optimizer.step()
                    
                    total_loss += total_loss_batch.item()
                
                avg_loss = total_loss / max(1, len(inputs) // batch_size)
                
                if epoch % 5 == 0:
                    logger.debug(f"Training epoch {epoch}, loss: {avg_loss:.4f}")
            
            self.training_epochs += epochs
            self.last_training_time = datetime.now()
            
            # Evaluate model
            self._evaluate_model(input_tensor, target_tensor)
            
            self.is_training = False
            logger.info(f"Model training completed. Total epochs: {self.training_epochs}")
            
        except Exception as e:
            logger.error(f"Error training model: {e}")
            self.is_training = False
    
    def _get_pattern_label(self, features: np.ndarray) -> int:
        """Get pattern label for classification."""
        try:
            if not self.is_fitted:
                return 0
            
            normalized_features = self.scaler.transform(features.reshape(1, -1))
            cluster_label = self.pattern_detector.predict(normalized_features)[0]
            return cluster_label % 8  # Ensure it's within our classification range
            
        except Exception:
            return 0
    
    def _evaluate_model(self, input_tensor: torch.Tensor, target_tensor: torch.Tensor):
        """Evaluate model performance."""
        try:
            self.network.eval()
            
            with torch.no_grad():
                encoded, predicted, classified = self.network(input_tensor)
                
                # Calculate prediction accuracy
                mse = self.criterion(predicted, target_tensor).item()
                accuracy = max(0, 1.0 - mse)
                
                self.prediction_accuracy.append(accuracy)
                
                logger.debug(f"Model evaluation - MSE: {mse:.4f}, Accuracy: {accuracy:.4f}")
            
        except Exception as e:
            logger.error(f"Error evaluating model: {e}")
    
    def predict_future_usage(self, current_metrics: List[Any], 
                           steps_ahead: int = 1) -> Optional[Dict[str, Any]]:
        """Predict future usage patterns."""
        try:
            if not self.is_fitted or not current_metrics:
                return None
            
            # Extract current features
            current_features = self.extract_features(current_metrics)
            if current_features is None:
                return None
            
            # Normalize features
            normalized_features = self.scaler.transform(current_features.reshape(1, -1))
            
            # Convert to tensor
            input_tensor = torch.FloatTensor(normalized_features)
            
            # Predict
            self.network.eval()
            predictions = []
            
            with torch.no_grad():
                current_input = input_tensor
                
                for step in range(steps_ahead):
                    encoded, predicted, classified = self.network(current_input)
                    
                    # Denormalize prediction
                    predicted_np = predicted.numpy()
                    denormalized = self.scaler.inverse_transform(predicted_np)
                    
                    predictions.append({
                        'step': step + 1,
                        'features': denormalized[0],
                        'confidence': float(torch.max(classified).item()),
                        'pattern_class': int(torch.argmax(classified).item())
                    })
                    
                    # Use prediction as input for next step
                    current_input = predicted
            
            # Interpret predictions
            interpreted_predictions = self._interpret_predictions(predictions)
            
            return {
                'predictions': interpreted_predictions,
                'confidence': np.mean([p['confidence'] for p in predictions]),
                'prediction_horizon': steps_ahead,
                'generated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error predicting future usage: {e}")
            return None
    
    def _interpret_predictions(self, predictions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Interpret predictions into actionable insights."""
        try:
            interpreted = []
            
            for pred in predictions:
                features = pred['features']
                
                # Extract key metrics (assuming feature order)
                cpu_usage = features[2] * 100 if len(features) > 2 else 0
                memory_usage = features[3] * 100 if len(features) > 3 else 0
                gpu_usage = features[4] * 100 if len(features) > 4 else 0
                active_tasks = features[7] * 10 if len(features) > 7 else 0
                
                # Generate recommendations
                recommendations = []
                
                if cpu_usage > 80:
                    recommendations.append("High CPU usage predicted - consider load balancing")
                if memory_usage > 80:
                    recommendations.append("High memory usage predicted - enable caching optimization")
                if gpu_usage > 90:
                    recommendations.append("GPU saturation predicted - optimize GPU memory usage")
                if active_tasks > 8:
                    recommendations.append("High task load predicted - increase worker capacity")
                
                interpreted.append({
                    'step': pred['step'],
                    'predicted_cpu_usage': float(cpu_usage),
                    'predicted_memory_usage': float(memory_usage),
                    'predicted_gpu_usage': float(gpu_usage),
                    'predicted_active_tasks': float(active_tasks),
                    'confidence': pred['confidence'],
                    'pattern_class': pred['pattern_class'],
                    'recommendations': recommendations
                })
            
            return interpreted
            
        except Exception as e:
            logger.error(f"Error interpreting predictions: {e}")
            return []
    
    def get_learned_patterns(self) -> Dict[str, Any]:
        """Get information about learned patterns."""
        try:
            pattern_info = {}
            
            for pattern_id, pattern in self.detected_patterns.items():
                pattern_info[pattern_id] = {
                    'type': pattern.pattern_type,
                    'frequency': pattern.frequency,
                    'confidence': pattern.confidence,
                    'prediction_accuracy': pattern.prediction_accuracy,
                    'detected_at': pattern.detected_at.isoformat(),
                    'occurrence_count': self.pattern_frequencies.get(pattern_id, 0)
                }
            
            return {
                'patterns': pattern_info,
                'total_patterns': len(self.detected_patterns),
                'training_epochs': self.training_epochs,
                'is_trained': self.is_fitted,
                'avg_prediction_accuracy': np.mean(list(self.prediction_accuracy)) if self.prediction_accuracy else 0.0,
                'last_training': self.last_training_time.isoformat() if self.last_training_time else None
            }
            
        except Exception as e:
            logger.error(f"Error getting learned patterns: {e}")
            return {}
    
    def cleanup(self):
        """Clean up resources."""
        try:
            logger.info("Cleaning up UsagePatternLearner...")
            
            # Clear data structures
            self.training_data.clear()
            self.feature_history.clear()
            self.prediction_accuracy.clear()
            self.detected_patterns.clear()
            self.pattern_frequencies.clear()
            
            logger.info("UsagePatternLearner cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during UsagePatternLearner cleanup: {e}")