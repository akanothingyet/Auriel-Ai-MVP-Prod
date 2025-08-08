"""
Streaming Learner for continuous model updates during processing.
"""

from typing import Dict, Any, List, Optional, Tuple, Set
from datetime import datetime, timedelta
import numpy as np
import torch
import torch.nn as nn
from collections import deque, defaultdict
import threading
import time
import json
from pathlib import Path
from dataclasses import dataclass

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager
from ..patterns.pattern_database import PatternDatabase
from ..features.feature_vector import FeatureVector
from ..learning.model_version_manager import ModelVersionManager


@dataclass
class StreamingPattern:
    """Pattern detected in streaming data."""
    pattern_id: str
    pattern_type: str
    confidence: float
    first_seen: datetime
    last_seen: datetime
    occurrence_count: int
    feature_vector: np.ndarray
    metadata: Dict[str, Any]


@dataclass
class TrendData:
    """Trend information from streaming analysis."""
    trend_id: str
    trend_type: str
    direction: str  # 'rising', 'falling', 'stable'
    strength: float
    start_time: datetime
    current_value: float
    predicted_value: float
    confidence: float


class StreamingLearner(BaseIntelligentModel):
    """
    Continuous learning from streaming video processing data.
    
    Features:
    - Real-time pattern evolution tracking
    - Trend detection and prediction
    - Anomaly identification
    - Incremental model updates
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the streaming learner."""
        super().__init__(config)
        
        # Configuration
        self.stream_buffer_size = self.config.get('stream_buffer_size', 10000)
        self.pattern_threshold = self.config.get('pattern_threshold', 0.7)
        self.trend_window = self.config.get('trend_window', 300)  # seconds
        self.anomaly_threshold = self.config.get('anomaly_threshold', 3.0)  # std deviations
        self.update_frequency = self.config.get('update_frequency', 30.0)  # seconds
        
        # Components
        self.gpu_manager = GPUManager()
        self.pattern_db = PatternDatabase()
        self.model_manager = ModelVersionManager()
        
        # Streaming buffers
        self.feature_stream = deque(maxlen=self.stream_buffer_size)
        self.pattern_buffer = deque(maxlen=1000)
        self.anomaly_buffer = deque(maxlen=500)
        
        # Pattern tracking
        self.active_patterns: Dict[str, StreamingPattern] = {}
        self.pattern_evolution: Dict[str, List[Tuple[datetime, float]]] = defaultdict(list)
        self.emerging_patterns: Set[str] = set()
        
        # Trend tracking
        self.active_trends: Dict[str, TrendData] = {}
        self.metric_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        
        # Models
        self._init_streaming_models()
        
        # Threading
        self.analysis_thread = None
        self.is_streaming = False
        self.stream_lock = threading.Lock()
        
        # Statistics
        self.stats = {
            'patterns_detected': 0,
            'trends_identified': 0,
            'anomalies_found': 0,
            'model_updates': 0,
            'stream_throughput': 0.0
        }
        
        self.logger.info("StreamingLearner initialized")
    
    def _init_streaming_models(self):
        """Initialize neural network models for streaming analysis."""
        # Pattern evolution model
        self.pattern_evolution_model = nn.Sequential(
            nn.LSTM(128, 256, batch_first=True, num_layers=2),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.Sigmoid()
        )
        
        # Trend prediction model
        self.trend_predictor = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1)
        )
        
        # Anomaly detection model (autoencoder)
        self.anomaly_encoder = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 16)
        )
        
        self.anomaly_decoder = nn.Sequential(
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, 64),
            nn.ReLU(),
            nn.Linear(64, 128),
            nn.Sigmoid()
        )
        
        # Move to GPU if available
        device = self.gpu_manager.get_device()
        self.pattern_evolution_model = self.pattern_evolution_model.to(device)
        self.trend_predictor = self.trend_predictor.to(device)
        self.anomaly_encoder = self.anomaly_encoder.to(device)
        self.anomaly_decoder = self.anomaly_decoder.to(device)
        
        # Optimizers
        self.pattern_optimizer = torch.optim.Adam(
            self.pattern_evolution_model.parameters(),
            lr=0.001
        )
        self.trend_optimizer = torch.optim.Adam(
            self.trend_predictor.parameters(),
            lr=0.001
        )
        self.anomaly_optimizer = torch.optim.Adam(
            list(self.anomaly_encoder.parameters()) + list(self.anomaly_decoder.parameters()),
            lr=0.001
        )
    
    def start_streaming(self):
        """Start streaming analysis."""
        if self.is_streaming:
            return
        
        self.is_streaming = True
        self.analysis_thread = threading.Thread(
            target=self._streaming_analysis_loop,
            name="StreamingAnalysis",
            daemon=True
        )
        self.analysis_thread.start()
        
        self.logger.info("Streaming analysis started")
    
    def stop_streaming(self):
        """Stop streaming analysis."""
        self.is_streaming = False
        
        if self.analysis_thread:
            self.analysis_thread.join(timeout=10)
        
        self.logger.info("Streaming analysis stopped")
    
    def add_stream_data(
        self,
        feature_vector: np.ndarray,
        metadata: Dict[str, Any]
    ):
        """
        Add data to the streaming pipeline.
        
        Args:
            feature_vector: Feature vector from current processing
            metadata: Associated metadata
        """
        timestamp = datetime.utcnow()
        
        with self.stream_lock:
            self.feature_stream.append({
                'timestamp': timestamp,
                'features': feature_vector,
                'metadata': metadata
            })
            
            # Update metrics
            for key, value in metadata.get('metrics', {}).items():
                if isinstance(value, (int, float)):
                    self.metric_history[key].append((timestamp, value))
    
    def detect_pattern_evolution(
        self,
        pattern_type: str,
        features: np.ndarray
    ) -> Optional[StreamingPattern]:
        """
        Detect evolving patterns in streaming data.
        
        Args:
            pattern_type: Type of pattern to detect
            features: Current feature vector
            
        Returns:
            Detected pattern or None
        """
        try:
            # Check against existing patterns
            pattern_id = f"{pattern_type}_{hash(features.tobytes()) % 1000000}"
            
            if pattern_id in self.active_patterns:
                # Update existing pattern
                pattern = self.active_patterns[pattern_id]
                pattern.last_seen = datetime.utcnow()
                pattern.occurrence_count += 1
                
                # Update confidence based on frequency
                time_diff = (pattern.last_seen - pattern.first_seen).total_seconds()
                if time_diff > 0:
                    frequency = pattern.occurrence_count / time_diff
                    pattern.confidence = min(1.0, pattern.confidence + frequency * 0.01)
                
                # Track evolution
                self.pattern_evolution[pattern_id].append(
                    (datetime.utcnow(), pattern.confidence)
                )
                
                return pattern
            
            else:
                # Analyze for new pattern
                confidence = self._analyze_pattern_confidence(pattern_type, features)
                
                if confidence >= self.pattern_threshold:
                    # Create new pattern
                    pattern = StreamingPattern(
                        pattern_id=pattern_id,
                        pattern_type=pattern_type,
                        confidence=confidence,
                        first_seen=datetime.utcnow(),
                        last_seen=datetime.utcnow(),
                        occurrence_count=1,
                        feature_vector=features,
                        metadata={'emerging': True}
                    )
                    
                    self.active_patterns[pattern_id] = pattern
                    self.emerging_patterns.add(pattern_id)
                    self.stats['patterns_detected'] += 1
                    
                    # Store in pattern database
                    self.pattern_db.add_pattern(
                        pattern_type=pattern_type,
                        pattern_data={
                            'id': pattern_id,
                            'features': features.tolist(),
                            'confidence': confidence
                        },
                        confidence=confidence
                    )
                    
                    return pattern
            
            return None
            
        except Exception as e:
            self.logger.error(f"Pattern detection error: {e}")
            return None
    
    def identify_trends(self) -> List[TrendData]:
        """
        Identify trends in streaming metrics.
        
        Returns:
            List of identified trends
        """
        identified_trends = []
        current_time = datetime.utcnow()
        
        with self.stream_lock:
            for metric_name, history in self.metric_history.items():
                if len(history) < 10:
                    continue
                
                # Get recent data within trend window
                recent_data = [
                    (ts, val) for ts, val in history
                    if (current_time - ts).total_seconds() <= self.trend_window
                ]
                
                if len(recent_data) < 5:
                    continue
                
                # Analyze trend
                trend = self._analyze_trend(metric_name, recent_data)
                
                if trend and trend.strength > 0.5:
                    self.active_trends[trend.trend_id] = trend
                    identified_trends.append(trend)
                    self.stats['trends_identified'] += 1
        
        return identified_trends
    
    def detect_anomalies(
        self,
        features: np.ndarray
    ) -> Optional[Dict[str, Any]]:
        """
        Detect anomalies in streaming data.
        
        Args:
            features: Feature vector to analyze
            
        Returns:
            Anomaly information or None
        """
        try:
            device = self.gpu_manager.get_device()
            feature_tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0).to(device)
            
            # Use autoencoder for anomaly detection
            with torch.no_grad():
                self.anomaly_encoder.eval()
                self.anomaly_decoder.eval()
                
                encoded = self.anomaly_encoder(feature_tensor)
                reconstructed = self.anomaly_decoder(encoded)
                
                # Calculate reconstruction error
                reconstruction_error = torch.mean((feature_tensor - reconstructed) ** 2).item()
            
            # Check if anomaly
            if hasattr(self, 'reconstruction_threshold'):
                if reconstruction_error > self.reconstruction_threshold * self.anomaly_threshold:
                    anomaly_info = {
                        'timestamp': datetime.utcnow(),
                        'reconstruction_error': reconstruction_error,
                        'threshold': self.reconstruction_threshold * self.anomaly_threshold,
                        'severity': 'high' if reconstruction_error > self.reconstruction_threshold * 5 else 'medium',
                        'features': features.tolist()
                    }
                    
                    self.anomaly_buffer.append(anomaly_info)
                    self.stats['anomalies_found'] += 1
                    
                    return anomaly_info
            else:
                # Initialize threshold
                self.reconstruction_threshold = reconstruction_error
            
            # Update threshold with exponential moving average
            self.reconstruction_threshold = (
                0.95 * self.reconstruction_threshold + 0.05 * reconstruction_error
            )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Anomaly detection error: {e}")
            return None
    
    def update_models_incrementally(self):
        """Perform incremental model updates with streaming data."""
        if len(self.feature_stream) < 100:
            return
        
        try:
            # Prepare mini-batch from stream
            with self.stream_lock:
                batch_data = list(self.feature_stream)[-500:]
            
            # Extract features
            features = np.array([d['features'] for d in batch_data])
            device = self.gpu_manager.get_device()
            feature_tensor = torch.tensor(features, dtype=torch.float32).to(device)
            
            # Update anomaly detection model
            self._update_anomaly_model(feature_tensor)
            
            # Update pattern evolution model
            if self.active_patterns:
                self._update_pattern_model(batch_data)
            
            # Update trend prediction model
            if self.active_trends:
                self._update_trend_model()
            
            self.stats['model_updates'] += 1
            
            # Save updated models periodically
            if self.stats['model_updates'] % 10 == 0:
                self._save_streaming_models()
                
        except Exception as e:
            self.logger.error(f"Model update error: {e}")
    
    def _streaming_analysis_loop(self):
        """Main streaming analysis loop."""
        last_update = time.time()
        last_trend_check = time.time()
        
        while self.is_streaming:
            try:
                current_time = time.time()
                
                # Process stream data
                self._process_stream_batch()
                
                # Check for trends periodically
                if current_time - last_trend_check >= 10:
                    self.identify_trends()
                    last_trend_check = current_time
                
                # Update models periodically
                if current_time - last_update >= self.update_frequency:
                    self.update_models_incrementally()
                    last_update = current_time
                
                # Clean up old patterns
                self._cleanup_old_patterns()
                
                # Calculate throughput
                self._update_throughput_stats()
                
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Streaming analysis error: {e}")
    
    def _analyze_pattern_confidence(
        self,
        pattern_type: str,
        features: np.ndarray
    ) -> float:
        """Analyze confidence for a potential pattern."""
        try:
            # Use pattern evolution model
            device = self.gpu_manager.get_device()
            feature_tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0).unsqueeze(0).to(device)
            
            with torch.no_grad():
                self.pattern_evolution_model.eval()
                output = self.pattern_evolution_model(feature_tensor)
                confidence = output[0, -1, 0].item()  # Last output, first value
            
            return confidence
            
        except Exception as e:
            self.logger.error(f"Pattern confidence analysis error: {e}")
            return 0.0
    
    def _analyze_trend(
        self,
        metric_name: str,
        data_points: List[Tuple[datetime, float]]
    ) -> Optional[TrendData]:
        """Analyze trend from data points."""
        if len(data_points) < 5:
            return None
        
        try:
            # Extract values and timestamps
            timestamps = np.array([(ts - data_points[0][0]).total_seconds() for ts, _ in data_points])
            values = np.array([val for _, val in data_points])
            
            # Normalize
            if values.std() > 0:
                normalized_values = (values - values.mean()) / values.std()
            else:
                normalized_values = values
            
            # Simple linear regression for trend
            slope, intercept = np.polyfit(timestamps, normalized_values, 1)
            
            # Determine trend direction
            if abs(slope) < 0.01:
                direction = 'stable'
            elif slope > 0:
                direction = 'rising'
            else:
                direction = 'falling'
            
            # Calculate strength (R-squared)
            predicted = slope * timestamps + intercept
            ss_tot = np.sum((normalized_values - normalized_values.mean()) ** 2)
            ss_res = np.sum((normalized_values - predicted) ** 2)
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
            
            # Predict next value
            next_timestamp = timestamps[-1] + 30  # 30 seconds ahead
            next_value = slope * next_timestamp + intercept
            
            # Denormalize
            if values.std() > 0:
                predicted_value = next_value * values.std() + values.mean()
            else:
                predicted_value = next_value
            
            trend = TrendData(
                trend_id=f"{metric_name}_{int(time.time())}",
                trend_type=metric_name,
                direction=direction,
                strength=abs(r_squared),
                start_time=data_points[0][0],
                current_value=values[-1],
                predicted_value=predicted_value,
                confidence=min(1.0, r_squared + 0.2)  # Boost confidence slightly
            )
            
            return trend
            
        except Exception as e:
            self.logger.error(f"Trend analysis error: {e}")
            return None
    
    def _update_anomaly_model(self, features: torch.Tensor):
        """Update anomaly detection model."""
        self.anomaly_encoder.train()
        self.anomaly_decoder.train()
        
        # Reconstruction loss
        encoded = self.anomaly_encoder(features)
        reconstructed = self.anomaly_decoder(encoded)
        loss = nn.functional.mse_loss(reconstructed, features)
        
        self.anomaly_optimizer.zero_grad()
        loss.backward()
        self.anomaly_optimizer.step()
    
    def _update_pattern_model(self, batch_data: List[Dict[str, Any]]):
        """Update pattern evolution model."""
        # Prepare sequences for LSTM
        sequences = []
        
        for i in range(len(batch_data) - 10):
            sequence = [batch_data[j]['features'] for j in range(i, i + 10)]
            sequences.append(sequence)
        
        if not sequences:
            return
        
        device = self.gpu_manager.get_device()
        sequence_tensor = torch.tensor(sequences, dtype=torch.float32).to(device)
        
        self.pattern_evolution_model.train()
        
        # Forward pass
        output = self.pattern_evolution_model(sequence_tensor)
        
        # Create target (next pattern confidence)
        target = torch.ones_like(output[:, -1, :1]) * 0.5  # Default target
        
        loss = nn.functional.mse_loss(output[:, -1, :1], target)
        
        self.pattern_optimizer.zero_grad()
        loss.backward()
        self.pattern_optimizer.step()
    
    def _update_trend_model(self):
        """Update trend prediction model."""
        # Collect trend data
        trend_features = []
        trend_targets = []
        
        for trend in self.active_trends.values():
            # Create feature vector from trend
            features = np.zeros(64)
            features[0] = trend.strength
            features[1] = 1.0 if trend.direction == 'rising' else -1.0 if trend.direction == 'falling' else 0.0
            features[2] = trend.confidence
            features[3] = (trend.predicted_value - trend.current_value) / (trend.current_value + 1e-6)
            
            trend_features.append(features)
            trend_targets.append(trend.predicted_value)
        
        if not trend_features:
            return
        
        device = self.gpu_manager.get_device()
        feature_tensor = torch.tensor(trend_features, dtype=torch.float32).to(device)
        target_tensor = torch.tensor(trend_targets, dtype=torch.float32).unsqueeze(1).to(device)
        
        self.trend_predictor.train()
        
        predictions = self.trend_predictor(feature_tensor)
        loss = nn.functional.mse_loss(predictions, target_tensor)
        
        self.trend_optimizer.zero_grad()
        loss.backward()
        self.trend_optimizer.step()
    
    def _process_stream_batch(self):
        """Process a batch of streaming data."""
        if len(self.feature_stream) < 10:
            return
        
        with self.stream_lock:
            recent_data = list(self.feature_stream)[-10:]
        
        for data in recent_data:
            features = data['features']
            metadata = data['metadata']
            
            # Detect patterns
            for pattern_type in ['performance', 'quality', 'resource']:
                pattern = self.detect_pattern_evolution(pattern_type, features)
                if pattern:
                    self.pattern_buffer.append(pattern)
            
            # Check for anomalies
            anomaly = self.detect_anomalies(features)
            if anomaly:
                self.logger.warning(f"Anomaly detected: {anomaly['severity']} severity")
    
    def _cleanup_old_patterns(self):
        """Remove old or inactive patterns."""
        current_time = datetime.utcnow()
        inactive_threshold = timedelta(minutes=30)
        
        patterns_to_remove = []
        
        for pattern_id, pattern in self.active_patterns.items():
            if current_time - pattern.last_seen > inactive_threshold:
                patterns_to_remove.append(pattern_id)
        
        for pattern_id in patterns_to_remove:
            del self.active_patterns[pattern_id]
            self.emerging_patterns.discard(pattern_id)
    
    def _update_throughput_stats(self):
        """Update streaming throughput statistics."""
        if len(self.feature_stream) > 0:
            with self.stream_lock:
                time_range = (
                    self.feature_stream[-1]['timestamp'] - 
                    self.feature_stream[0]['timestamp']
                ).total_seconds()
                
                if time_range > 0:
                    self.stats['stream_throughput'] = len(self.feature_stream) / time_range
    
    def _save_streaming_models(self):
        """Save streaming models to disk."""
        try:
            models = {
                'pattern_evolution': self.pattern_evolution_model.state_dict(),
                'trend_predictor': self.trend_predictor.state_dict(),
                'anomaly_encoder': self.anomaly_encoder.state_dict(),
                'anomaly_decoder': self.anomaly_decoder.state_dict(),
                'reconstruction_threshold': self.reconstruction_threshold if hasattr(self, 'reconstruction_threshold') else None
            }
            
            # Use model version manager
            self.model_manager.save_model_version(
                model_type='streaming_learner',
                model_data=models,
                metadata={
                    'stats': self.stats,
                    'active_patterns': len(self.active_patterns),
                    'active_trends': len(self.active_trends)
                }
            )
            
            self.logger.info("Streaming models saved")
            
        except Exception as e:
            self.logger.error(f"Model save error: {e}")
    
    def get_streaming_report(self) -> Dict[str, Any]:
        """Get comprehensive streaming analysis report."""
        return {
            'status': 'streaming' if self.is_streaming else 'stopped',
            'statistics': self.stats,
            'active_patterns': len(self.active_patterns),
            'emerging_patterns': list(self.emerging_patterns)[:10],
            'active_trends': [
                {
                    'type': trend.trend_type,
                    'direction': trend.direction,
                    'strength': trend.strength,
                    'predicted_change': f"{((trend.predicted_value - trend.current_value) / trend.current_value * 100):.1f}%"
                }
                for trend in list(self.active_trends.values())[:10]
            ],
            'recent_anomalies': len(self.anomaly_buffer),
            'stream_buffer_usage': f"{len(self.feature_stream) / self.stream_buffer_size * 100:.1f}%",
            'throughput': f"{self.stats['stream_throughput']:.1f} samples/sec"
        }