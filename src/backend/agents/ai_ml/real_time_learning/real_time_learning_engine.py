"""
Real-Time Learning Engine for continuous performance optimization.
"""

from typing import Dict, Any, List, Optional, Tuple, Callable
from datetime import datetime, timedelta
import numpy as np
import torch
import torch.nn as nn
from collections import deque, defaultdict
import threading
import time
import json
import logging
from pathlib import Path

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager
from ..features.feature_vector import FeatureVector
from ..patterns.pattern_database import PatternDatabase
from ..learning.performance_monitor import PerformanceMonitor
from ....feedback.processing.realtime_pipeline import FeedbackProcessor


class RealTimeLearningEngine(BaseIntelligentModel):
    """
    Main orchestrator for real-time learning and adaptation during video processing.
    
    Features:
    - Real-time metric collection and analysis
    - Dynamic model updates without interruption
    - Adaptive parameter tuning
    - Cross-platform performance monitoring
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the real-time learning engine."""
        super().__init__(config)
        
        # Configuration
        self.update_interval = self.config.get('update_interval', 5.0)  # seconds
        self.learning_rate = self.config.get('learning_rate', 0.001)
        self.buffer_size = self.config.get('buffer_size', 1000)
        self.min_samples_for_update = self.config.get('min_samples_for_update', 50)
        
        # Components
        self.gpu_manager = GPUManager()
        self.pattern_db = PatternDatabase()
        self.performance_monitor = PerformanceMonitor()
        self.feedback_processor = FeedbackProcessor()
        
        # Real-time buffers
        self.metric_buffer = deque(maxlen=self.buffer_size)
        self.performance_history = deque(maxlen=1000)
        self.adjustment_history = deque(maxlen=500)
        
        # Processing state
        self.current_processing_params = {}
        self.active_videos = {}
        self.optimization_targets = defaultdict(dict)
        
        # Learning models
        self._init_learning_models()
        
        # Threading
        self.update_thread = None
        self.is_running = False
        self.update_lock = threading.Lock()
        
        # Callbacks
        self.callbacks = defaultdict(list)
        
        # Statistics
        self.stats = {
            'updates_performed': 0,
            'improvements_made': 0,
            'total_adjustments': 0,
            'average_improvement': 0.0
        }
        
        self.logger.info("RealTimeLearningEngine initialized")
    
    def _init_learning_models(self):
        """Initialize neural network models for real-time learning."""
        # Performance prediction model
        self.performance_predictor = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Parameter adjustment model
        self.parameter_adjuster = nn.Sequential(
            nn.Linear(256, 512),
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.3),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Linear(256, 128),
            nn.Tanh()  # Output adjustments in [-1, 1] range
        )
        
        # Move to GPU if available
        device = self.gpu_manager.get_device()
        self.performance_predictor = self.performance_predictor.to(device)
        self.parameter_adjuster = self.parameter_adjuster.to(device)
        
        # Optimizers
        self.perf_optimizer = torch.optim.Adam(
            self.performance_predictor.parameters(),
            lr=self.learning_rate
        )
        self.param_optimizer = torch.optim.Adam(
            self.parameter_adjuster.parameters(),
            lr=self.learning_rate
        )
    
    def start(self):
        """Start the real-time learning engine."""
        if self.is_running:
            self.logger.warning("Engine already running")
            return
        
        self.is_running = True
        self.feedback_processor.start()
        
        # Register callbacks with feedback processor
        self.feedback_processor.register_callback('metric', self._on_metric_received)
        self.feedback_processor.register_callback('outlier', self._on_outlier_detected)
        self.feedback_processor.register_callback('trend', self._on_trend_detected)
        
        # Start update thread
        self.update_thread = threading.Thread(
            target=self._update_loop,
            name="RealTimeLearningUpdate",
            daemon=True
        )
        self.update_thread.start()
        
        self.logger.info("Real-time learning engine started")
    
    def stop(self):
        """Stop the real-time learning engine."""
        if not self.is_running:
            return
        
        self.is_running = False
        self.feedback_processor.stop()
        
        if self.update_thread:
            self.update_thread.join(timeout=10)
        
        self.logger.info("Real-time learning engine stopped")
    
    def register_video_processing(
        self,
        video_id: str,
        initial_params: Dict[str, Any]
    ) -> str:
        """
        Register a video for real-time learning.
        
        Args:
            video_id: Unique video identifier
            initial_params: Initial processing parameters
            
        Returns:
            Session ID for tracking
        """
        session_id = f"{video_id}_{datetime.utcnow().timestamp()}"
        
        with self.update_lock:
            self.active_videos[session_id] = {
                'video_id': video_id,
                'start_time': datetime.utcnow(),
                'params': initial_params.copy(),
                'metrics': [],
                'adjustments': [],
                'performance_score': 0.5
            }
            
            # Set optimization targets based on content type
            content_type = initial_params.get('content_type', 'general')
            self.optimization_targets[session_id] = self._get_optimization_targets(content_type)
        
        self.logger.info(f"Registered video processing: {session_id}")
        return session_id
    
    def update_processing_metrics(
        self,
        session_id: str,
        metrics: Dict[str, float]
    ):
        """
        Update metrics for active processing.
        
        Args:
            session_id: Processing session ID
            metrics: Current performance metrics
        """
        if session_id not in self.active_videos:
            self.logger.warning(f"Unknown session: {session_id}")
            return
        
        with self.update_lock:
            # Add to buffer
            metric_entry = {
                'session_id': session_id,
                'timestamp': datetime.utcnow(),
                'metrics': metrics,
                'params': self.active_videos[session_id]['params'].copy()
            }
            self.metric_buffer.append(metric_entry)
            
            # Update session metrics
            self.active_videos[session_id]['metrics'].append(metrics)
            
            # Process through feedback pipeline
            self.feedback_processor.process_metric({
                'video_clip_id': self.active_videos[session_id]['video_id'],
                'platform': 'processing',
                'metric_type': 'real_time',
                'value': metrics,
                'metadata': {'session_id': session_id}
            })
    
    def get_parameter_adjustments(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Get recommended parameter adjustments.
        
        Args:
            session_id: Processing session ID
            
        Returns:
            Recommended parameter adjustments
        """
        if session_id not in self.active_videos:
            return {}
        
        session = self.active_videos[session_id]
        
        # Check if we have enough data
        if len(session['metrics']) < self.min_samples_for_update:
            return {}
        
        # Predict adjustments
        adjustments = self._predict_adjustments(session)
        
        if adjustments:
            # Record adjustment
            with self.update_lock:
                session['adjustments'].append({
                    'timestamp': datetime.utcnow(),
                    'adjustments': adjustments,
                    'reason': 'performance_optimization'
                })
                self.stats['total_adjustments'] += 1
            
            # Fire callback
            self._fire_callback('adjustment_made', {
                'session_id': session_id,
                'adjustments': adjustments,
                'current_performance': session['performance_score']
            })
        
        return adjustments
    
    def _update_loop(self):
        """Main update loop for real-time learning."""
        last_update = time.time()
        
        while self.is_running:
            try:
                current_time = time.time()
                
                if current_time - last_update >= self.update_interval:
                    self._perform_learning_update()
                    last_update = current_time
                
                # Clean up old sessions
                self._cleanup_inactive_sessions()
                
                time.sleep(1)
                
            except Exception as e:
                self.logger.error(f"Update loop error: {e}")
    
    def _perform_learning_update(self):
        """Perform a learning update cycle."""
        if len(self.metric_buffer) < self.min_samples_for_update:
            return
        
        with self.update_lock:
            # Prepare training batch
            batch_data = list(self.metric_buffer)
            
        # Extract features and targets
        features, targets = self._prepare_training_data(batch_data)
        
        if features is None:
            return
        
        # Update models
        self._update_models(features, targets)
        
        # Analyze performance improvements
        self._analyze_improvements()
        
        self.stats['updates_performed'] += 1
        
        # Fire update callback
        self._fire_callback('learning_update', {
            'samples_processed': len(batch_data),
            'models_updated': True,
            'timestamp': datetime.utcnow()
        })
    
    def _predict_adjustments(
        self,
        session: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Predict parameter adjustments for a session."""
        try:
            # Extract current state features
            features = self._extract_session_features(session)
            
            if features is None:
                return {}
            
            # Convert to tensor
            device = self.gpu_manager.get_device()
            feature_tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0).to(device)
            
            # Predict performance
            with torch.no_grad():
                self.performance_predictor.eval()
                predicted_perf = self.performance_predictor(feature_tensor[:, :128]).item()
                session['performance_score'] = predicted_perf
            
            # If performance is good, no adjustments needed
            if predicted_perf > 0.8:
                return {}
            
            # Predict adjustments
            with torch.no_grad():
                self.parameter_adjuster.eval()
                adjustments = self.parameter_adjuster(feature_tensor).cpu().numpy()[0]
            
            # Convert to parameter adjustments
            param_adjustments = self._decode_adjustments(adjustments, session['params'])
            
            return param_adjustments
            
        except Exception as e:
            self.logger.error(f"Adjustment prediction failed: {e}")
            return {}
    
    def _extract_session_features(
        self,
        session: Dict[str, Any]
    ) -> Optional[np.ndarray]:
        """Extract features from a processing session."""
        if not session['metrics']:
            return None
        
        # Aggregate recent metrics
        recent_metrics = session['metrics'][-10:]  # Last 10 updates
        
        features = []
        
        # Performance metrics
        for metric_dict in recent_metrics:
            features.extend([
                metric_dict.get('fps', 0),
                metric_dict.get('cpu_usage', 0),
                metric_dict.get('gpu_usage', 0),
                metric_dict.get('memory_usage', 0),
                metric_dict.get('queue_size', 0),
                metric_dict.get('processing_time', 0),
                metric_dict.get('quality_score', 0),
                metric_dict.get('error_rate', 0)
            ])
        
        # Pad if needed
        while len(features) < 128:
            features.append(0.0)
        
        # Processing parameters
        params = session['params']
        param_features = [
            params.get('resolution_scale', 1.0),
            params.get('bitrate_multiplier', 1.0),
            params.get('filter_strength', 0.5),
            params.get('enhancement_level', 0.5),
            params.get('denoise_strength', 0.3),
            params.get('sharpness', 0.5),
            params.get('color_correction', 0.5),
            params.get('stabilization', 0.0),
            params.get('gpu_acceleration', 1.0),
            params.get('thread_count', 4) / 16.0,  # Normalize
            params.get('buffer_size', 100) / 1000.0,  # Normalize
            params.get('keyframe_interval', 30) / 60.0,  # Normalize
            params.get('audio_bitrate', 128) / 320.0,  # Normalize
            params.get('audio_normalization', 0.5)
        ]
        
        # Extend param features to 128
        while len(param_features) < 128:
            param_features.append(0.0)
        
        # Combine features
        all_features = features[:128] + param_features[:128]
        
        return np.array(all_features[:256], dtype=np.float32)
    
    def _decode_adjustments(
        self,
        raw_adjustments: np.ndarray,
        current_params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Decode neural network output to parameter adjustments."""
        adjustments = {}
        
        # Map adjustment values to parameters
        adjustment_map = {
            0: ('resolution_scale', 0.1, 0.5, 2.0),
            1: ('bitrate_multiplier', 0.1, 0.5, 2.0),
            2: ('filter_strength', 0.05, 0.0, 1.0),
            3: ('enhancement_level', 0.05, 0.0, 1.0),
            4: ('denoise_strength', 0.05, 0.0, 1.0),
            5: ('sharpness', 0.05, 0.0, 1.0),
            6: ('color_correction', 0.05, 0.0, 1.0),
            7: ('thread_count', 1, 1, 16),
            8: ('buffer_size', 10, 10, 1000),
            9: ('keyframe_interval', 5, 10, 120)
        }
        
        for idx, (param_name, scale, min_val, max_val) in adjustment_map.items():
            if idx < len(raw_adjustments):
                # Calculate new value
                current = current_params.get(param_name, 0.5)
                adjustment = raw_adjustments[idx] * scale
                new_value = current + adjustment
                
                # Clamp to valid range
                new_value = max(min_val, min(max_val, new_value))
                
                # Only include if significant change
                if abs(new_value - current) > 0.01:
                    adjustments[param_name] = new_value
        
        return adjustments
    
    def _prepare_training_data(
        self,
        batch_data: List[Dict[str, Any]]
    ) -> Tuple[Optional[torch.Tensor], Optional[torch.Tensor]]:
        """Prepare training data from metric buffer."""
        if not batch_data:
            return None, None
        
        features_list = []
        targets_list = []
        
        for entry in batch_data:
            # Extract features
            session_id = entry['session_id']
            if session_id in self.active_videos:
                session = self.active_videos[session_id]
                features = self._extract_session_features(session)
                
                if features is not None:
                    features_list.append(features)
                    
                    # Target is performance improvement
                    target = session.get('performance_score', 0.5)
                    targets_list.append(target)
        
        if not features_list:
            return None, None
        
        # Convert to tensors
        device = self.gpu_manager.get_device()
        features = torch.tensor(np.array(features_list), dtype=torch.float32).to(device)
        targets = torch.tensor(targets_list, dtype=torch.float32).unsqueeze(1).to(device)
        
        return features, targets
    
    def _update_models(
        self,
        features: torch.Tensor,
        targets: torch.Tensor
    ):
        """Update learning models with new data."""
        # Update performance predictor
        self.performance_predictor.train()
        self.perf_optimizer.zero_grad()
        
        perf_predictions = self.performance_predictor(features[:, :128])
        perf_loss = nn.functional.mse_loss(perf_predictions, targets)
        
        perf_loss.backward()
        self.perf_optimizer.step()
        
        # Update parameter adjuster (using performance as reward signal)
        self.parameter_adjuster.train()
        self.param_optimizer.zero_grad()
        
        param_adjustments = self.parameter_adjuster(features)
        # Reward adjustments that improve performance
        adjustment_loss = -torch.mean(param_adjustments * (targets - 0.5))
        
        adjustment_loss.backward()
        self.param_optimizer.step()
        
        self.logger.debug(f"Model update - Perf loss: {perf_loss.item():.4f}, Adj loss: {adjustment_loss.item():.4f}")
    
    def _analyze_improvements(self):
        """Analyze performance improvements from adjustments."""
        improvements = []
        
        with self.update_lock:
            for session_id, session in self.active_videos.items():
                if len(session['adjustments']) > 0:
                    # Compare performance before and after adjustments
                    initial_perf = session['metrics'][0] if session['metrics'] else {}
                    current_perf = session['metrics'][-1] if session['metrics'] else {}
                    
                    # Calculate improvement
                    improvement = self._calculate_improvement(initial_perf, current_perf)
                    if improvement > 0:
                        improvements.append(improvement)
                        self.stats['improvements_made'] += 1
        
        if improvements:
            self.stats['average_improvement'] = np.mean(improvements)
    
    def _calculate_improvement(
        self,
        initial: Dict[str, float],
        current: Dict[str, float]
    ) -> float:
        """Calculate performance improvement percentage."""
        if not initial or not current:
            return 0.0
        
        # Weighted improvement calculation
        metrics = {
            'fps': (1.0, True),  # weight, higher_is_better
            'quality_score': (2.0, True),
            'error_rate': (1.5, False),
            'processing_time': (1.0, False),
            'cpu_usage': (0.5, False),
            'gpu_usage': (0.5, False)
        }
        
        total_improvement = 0.0
        total_weight = 0.0
        
        for metric, (weight, higher_is_better) in metrics.items():
            if metric in initial and metric in current:
                initial_val = initial[metric]
                current_val = current[metric]
                
                if initial_val > 0:
                    if higher_is_better:
                        improvement = (current_val - initial_val) / initial_val
                    else:
                        improvement = (initial_val - current_val) / initial_val
                    
                    total_improvement += improvement * weight
                    total_weight += weight
        
        return total_improvement / total_weight if total_weight > 0 else 0.0
    
    def _get_optimization_targets(
        self,
        content_type: str
    ) -> Dict[str, Any]:
        """Get optimization targets based on content type."""
        targets = {
            'gaming': {
                'target_fps': 60,
                'max_latency': 50,
                'quality_weight': 0.7,
                'speed_weight': 0.3
            },
            'education': {
                'target_fps': 30,
                'max_latency': 200,
                'quality_weight': 0.9,
                'speed_weight': 0.1
            },
            'entertainment': {
                'target_fps': 30,
                'max_latency': 100,
                'quality_weight': 0.8,
                'speed_weight': 0.2
            },
            'general': {
                'target_fps': 30,
                'max_latency': 150,
                'quality_weight': 0.75,
                'speed_weight': 0.25
            }
        }
        
        return targets.get(content_type, targets['general'])
    
    def _cleanup_inactive_sessions(self):
        """Clean up inactive processing sessions."""
        cutoff_time = datetime.utcnow() - timedelta(minutes=30)
        
        with self.update_lock:
            inactive_sessions = [
                sid for sid, session in self.active_videos.items()
                if session['start_time'] < cutoff_time
            ]
            
            for session_id in inactive_sessions:
                # Save session data for analysis
                self._save_session_data(self.active_videos[session_id])
                del self.active_videos[session_id]
                
                if session_id in self.optimization_targets:
                    del self.optimization_targets[session_id]
    
    def _save_session_data(self, session: Dict[str, Any]):
        """Save session data for later analysis."""
        # Add to performance history
        self.performance_history.append({
            'video_id': session['video_id'],
            'duration': (datetime.utcnow() - session['start_time']).total_seconds(),
            'final_performance': session['performance_score'],
            'total_adjustments': len(session['adjustments']),
            'metrics_collected': len(session['metrics'])
        })
    
    def _on_metric_received(self, event_data: Dict[str, Any]):
        """Handle metric received from feedback processor."""
        # Process metric for pattern detection
        if 'metadata' in event_data and 'session_id' in event_data['metadata']:
            session_id = event_data['metadata']['session_id']
            self.logger.debug(f"Metric received for session: {session_id}")
    
    def _on_outlier_detected(self, event_data: Dict[str, Any]):
        """Handle outlier detection."""
        self.logger.warning(f"Outlier detected: {event_data}")
        
        # Trigger immediate adjustment check
        if 'metadata' in event_data and 'session_id' in event_data['metadata']:
            session_id = event_data['metadata']['session_id']
            adjustments = self.get_parameter_adjustments(session_id)
            
            if adjustments:
                self._fire_callback('outlier_adjustment', {
                    'session_id': session_id,
                    'outlier_info': event_data,
                    'adjustments': adjustments
                })
    
    def _on_trend_detected(self, event_data: Dict[str, Any]):
        """Handle trend detection."""
        self.logger.info(f"Trend detected: {event_data}")
        
        # Update pattern database
        self.pattern_db.add_pattern(
            pattern_type='performance_trend',
            pattern_data=event_data,
            confidence=event_data.get('trend_score', 0.5)
        )
    
    def register_callback(
        self,
        event_type: str,
        callback: Callable[[Dict[str, Any]], None]
    ):
        """Register a callback for events."""
        self.callbacks[event_type].append(callback)
    
    def _fire_callback(
        self,
        event_type: str,
        event_data: Dict[str, Any]
    ):
        """Fire callbacks for an event."""
        for callback in self.callbacks.get(event_type, []):
            try:
                callback(event_data)
            except Exception as e:
                self.logger.error(f"Callback error for {event_type}: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get real-time learning statistics."""
        return {
            'engine_status': 'running' if self.is_running else 'stopped',
            'active_sessions': len(self.active_videos),
            'metrics_buffered': len(self.metric_buffer),
            'updates_performed': self.stats['updates_performed'],
            'improvements_made': self.stats['improvements_made'],
            'total_adjustments': self.stats['total_adjustments'],
            'average_improvement': f"{self.stats['average_improvement']:.2%}",
            'performance_history': len(self.performance_history)
        }
    
    def export_learning_data(
        self,
        output_path: Path
    ) -> Dict[str, Any]:
        """Export learning data for analysis."""
        try:
            data = {
                'statistics': self.get_statistics(),
                'performance_history': list(self.performance_history),
                'adjustment_history': list(self.adjustment_history),
                'active_sessions': {
                    sid: {
                        'video_id': session['video_id'],
                        'duration': (datetime.utcnow() - session['start_time']).total_seconds(),
                        'performance_score': session['performance_score'],
                        'adjustments_made': len(session['adjustments'])
                    }
                    for sid, session in self.active_videos.items()
                }
            }
            
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            return {
                'status': 'success',
                'output_path': str(output_path),
                'data_exported': True
            }
            
        except Exception as e:
            self.logger.error(f"Export failed: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }