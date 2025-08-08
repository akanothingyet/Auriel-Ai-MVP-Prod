"""
Adaptive Processor for dynamic parameter tuning during video processing.
"""

from typing import Dict, Any, List, Optional, Tuple, Callable
from datetime import datetime, timedelta
import numpy as np
from collections import deque, defaultdict
import threading
import time
import json
from enum import Enum
from dataclasses import dataclass

from ..core.base_model import BaseIntelligentModel
from .live_optimizer import LiveOptimizer, ProcessingMetric, OptimizationMode
from .streaming_learner import StreamingLearner


@dataclass
class ProcessingState:
    """Current state of video processing."""
    video_id: str
    current_frame: int
    total_frames: int
    processing_stage: str
    start_time: datetime
    elapsed_time: float
    current_params: Dict[str, Any]
    performance_metrics: ProcessingMetric
    quality_metrics: Dict[str, float]


@dataclass
class AdaptationDecision:
    """Decision made by adaptive processor."""
    decision_id: str
    timestamp: datetime
    adaptation_type: str
    original_params: Dict[str, Any]
    new_params: Dict[str, Any]
    reason: str
    expected_improvement: float
    confidence: float


class AdaptationStrategy(Enum):
    """Adaptation strategies for different scenarios."""
    CONSERVATIVE = "conservative"  # Small, safe adjustments
    MODERATE = "moderate"  # Balanced adjustments
    AGGRESSIVE = "aggressive"  # Large adjustments for critical situations
    PREDICTIVE = "predictive"  # Based on predictions
    REACTIVE = "reactive"  # Based on current state


class AdaptiveProcessor(BaseIntelligentModel):
    """
    Adaptive processing system for dynamic parameter tuning.
    
    Features:
    - Real-time parameter adjustment
    - Quality vs speed balance
    - Resource optimization
    - Priority adjustment
    - Learning integration
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the adaptive processor."""
        super().__init__(config)
        
        # Configuration
        self.adaptation_strategy = AdaptationStrategy(
            self.config.get('strategy', 'moderate')
        )
        self.adaptation_threshold = self.config.get('adaptation_threshold', 0.7)
        self.min_adaptation_interval = self.config.get('min_adaptation_interval', 5.0)
        self.max_adaptations_per_video = self.config.get('max_adaptations_per_video', 20)
        
        # Components
        self.live_optimizer = LiveOptimizer(config)
        self.streaming_learner = StreamingLearner(config)
        
        # Processing states
        self.active_processing: Dict[str, ProcessingState] = {}
        self.adaptation_history: Dict[str, List[AdaptationDecision]] = defaultdict(list)
        self.parameter_ranges = self._init_parameter_ranges()
        
        # Performance tracking
        self.performance_buffer = deque(maxlen=1000)
        self.quality_buffer = deque(maxlen=1000)
        self.adaptation_effectiveness = deque(maxlen=100)
        
        # Adaptation rules
        self.adaptation_rules = self._init_adaptation_rules()
        
        # Threading
        self.adaptation_lock = threading.Lock()
        self.monitoring_active = False
        
        # Callbacks
        self.adaptation_callbacks: List[Callable] = []
        
        # Statistics
        self.stats = {
            'total_adaptations': 0,
            'successful_adaptations': 0,
            'failed_adaptations': 0,
            'average_improvement': 0.0,
            'adaptation_rate': 0.0
        }
        
        self.logger.info(f"AdaptiveProcessor initialized with strategy: {self.adaptation_strategy.value}")
    
    def _init_parameter_ranges(self) -> Dict[str, Tuple[float, float, float]]:
        """Initialize valid parameter ranges (min, max, step)."""
        return {
            # Video parameters
            'resolution_scale': (0.25, 2.0, 0.05),
            'fps': (15, 60, 5),
            'bitrate': (1000, 10000, 500),
            'crf': (18, 35, 1),
            
            # Processing parameters
            'thread_count': (1, 16, 1),
            'buffer_size': (10, 500, 10),
            'gpu_batch_size': (1, 32, 1),
            'parallel_streams': (1, 4, 1),
            
            # Quality parameters
            'denoise_strength': (0.0, 1.0, 0.1),
            'sharpness': (0.0, 2.0, 0.1),
            'contrast': (0.5, 1.5, 0.05),
            'saturation': (0.5, 1.5, 0.05),
            
            # Effect parameters
            'filter_quality': (0.1, 1.0, 0.1),
            'motion_blur': (0.0, 1.0, 0.1),
            'stabilization_strength': (0.0, 1.0, 0.1),
            
            # Encoding parameters
            'keyframe_interval': (10, 300, 10),
            'b_frames': (0, 3, 1),
            'reference_frames': (1, 5, 1)
        }
    
    def _init_adaptation_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize adaptation rules for different scenarios."""
        return {
            'low_fps': {
                'condition': lambda m: m.fps < 20,
                'priority': 'high',
                'adaptations': [
                    ('resolution_scale', -0.1),
                    ('filter_quality', -0.2),
                    ('thread_count', 1),
                    ('gpu_batch_size', 2)
                ]
            },
            'high_cpu': {
                'condition': lambda m: m.cpu_usage > 85,
                'priority': 'high',
                'adaptations': [
                    ('thread_count', -1),
                    ('buffer_size', -20),
                    ('denoise_strength', -0.1)
                ]
            },
            'low_quality': {
                'condition': lambda m: m.quality_score < 0.6,
                'priority': 'medium',
                'adaptations': [
                    ('bitrate', 1000),
                    ('crf', -1),
                    ('sharpness', 0.1),
                    ('denoise_strength', 0.1)
                ]
            },
            'memory_pressure': {
                'condition': lambda m: m.memory_usage > 80,
                'priority': 'high',
                'adaptations': [
                    ('buffer_size', -50),
                    ('gpu_batch_size', -2),
                    ('parallel_streams', -1)
                ]
            },
            'dropping_frames': {
                'condition': lambda m: m.dropped_frames > 5,
                'priority': 'critical',
                'adaptations': [
                    ('fps', -5),
                    ('resolution_scale', -0.15),
                    ('filter_quality', -0.3)
                ]
            }
        }
    
    def register_processing(
        self,
        video_id: str,
        total_frames: int,
        initial_params: Dict[str, Any]
    ) -> str:
        """
        Register a new video processing session.
        
        Args:
            video_id: Video identifier
            total_frames: Total number of frames
            initial_params: Initial processing parameters
            
        Returns:
            Processing session ID
        """
        session_id = f"{video_id}_{int(time.time())}"
        
        with self.adaptation_lock:
            self.active_processing[session_id] = ProcessingState(
                video_id=video_id,
                current_frame=0,
                total_frames=total_frames,
                processing_stage='initialization',
                start_time=datetime.utcnow(),
                elapsed_time=0.0,
                current_params=initial_params.copy(),
                performance_metrics=ProcessingMetric(),
                quality_metrics={}
            )
        
        # Start components
        if not self.monitoring_active:
            self.live_optimizer.start_monitoring()
            self.streaming_learner.start_streaming()
            self.monitoring_active = True
        
        self.logger.info(f"Registered processing session: {session_id}")
        return session_id
    
    def update_processing_state(
        self,
        session_id: str,
        current_frame: int,
        stage: str,
        metrics: ProcessingMetric,
        quality_metrics: Optional[Dict[str, float]] = None
    ):
        """
        Update the current processing state.
        
        Args:
            session_id: Processing session ID
            current_frame: Current frame number
            stage: Processing stage
            metrics: Performance metrics
            quality_metrics: Quality metrics
        """
        if session_id not in self.active_processing:
            return
        
        with self.adaptation_lock:
            state = self.active_processing[session_id]
            state.current_frame = current_frame
            state.processing_stage = stage
            state.elapsed_time = (datetime.utcnow() - state.start_time).total_seconds()
            state.performance_metrics = metrics
            
            if quality_metrics:
                state.quality_metrics.update(quality_metrics)
        
        # Update optimizer
        self.live_optimizer.update_metrics(metrics)
        
        # Add to streaming learner
        features = self._extract_state_features(state)
        self.streaming_learner.add_stream_data(features, {
            'session_id': session_id,
            'stage': stage,
            'metrics': metrics.to_dict()
        })
        
        # Check for adaptations
        self._check_adaptations(session_id)
    
    def adapt_parameters(
        self,
        session_id: str,
        force: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Adapt processing parameters based on current state.
        
        Args:
            session_id: Processing session ID
            force: Force adaptation even if not needed
            
        Returns:
            New parameters or None
        """
        if session_id not in self.active_processing:
            return None
        
        state = self.active_processing[session_id]
        
        # Check if adaptation is allowed
        if not force and not self._should_adapt(session_id):
            return None
        
        # Determine adaptation strategy
        strategy = self._determine_adaptation_strategy(state)
        
        # Generate new parameters
        new_params = self._generate_adapted_parameters(state, strategy)
        
        if new_params and new_params != state.current_params:
            # Create adaptation decision
            decision = AdaptationDecision(
                decision_id=f"adapt_{int(time.time())}",
                timestamp=datetime.utcnow(),
                adaptation_type=strategy.value,
                original_params=state.current_params.copy(),
                new_params=new_params,
                reason=self._get_adaptation_reason(state),
                expected_improvement=self._estimate_improvement(state, new_params),
                confidence=self._calculate_confidence(state, strategy)
            )
            
            # Record adaptation
            with self.adaptation_lock:
                self.adaptation_history[session_id].append(decision)
                state.current_params = new_params
                self.stats['total_adaptations'] += 1
            
            # Fire callbacks
            self._fire_adaptation_callbacks(session_id, decision)
            
            self.logger.info(f"Adapted parameters for {session_id}: {decision.reason}")
            return new_params
        
        return None
    
    def get_dynamic_adjustments(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """
        Get dynamic adjustments for current processing.
        
        Args:
            session_id: Processing session ID
            
        Returns:
            Dynamic adjustments
        """
        if session_id not in self.active_processing:
            return {}
        
        state = self.active_processing[session_id]
        
        # Get optimizer recommendations
        optimizer_params = self.live_optimizer.optimize_parameters(
            state.current_params,
            platform='general'
        )
        
        # Get quality-speed balance
        balance = self.live_optimizer.get_quality_vs_speed_balance()
        
        # Apply balance to parameters
        balanced_params = self._apply_quality_speed_balance(
            optimizer_params,
            balance,
            state
        )
        
        return balanced_params
    
    def _should_adapt(self, session_id: str) -> bool:
        """Check if adaptation should be performed."""
        state = self.active_processing[session_id]
        history = self.adaptation_history[session_id]
        
        # Check adaptation count
        if len(history) >= self.max_adaptations_per_video:
            return False
        
        # Check time since last adaptation
        if history:
            last_adaptation = history[-1].timestamp
            time_since_last = (datetime.utcnow() - last_adaptation).total_seconds()
            if time_since_last < self.min_adaptation_interval:
                return False
        
        # Check if adaptation is needed based on rules
        metrics = state.performance_metrics
        for rule_name, rule in self.adaptation_rules.items():
            if rule['condition'](metrics):
                return True
        
        # Check streaming learner for anomalies
        features = self._extract_state_features(state)
        anomaly = self.streaming_learner.detect_anomalies(features)
        if anomaly and anomaly['severity'] in ['high', 'critical']:
            return True
        
        return False
    
    def _determine_adaptation_strategy(
        self,
        state: ProcessingState
    ) -> AdaptationStrategy:
        """Determine the best adaptation strategy."""
        metrics = state.performance_metrics
        
        # Critical conditions require aggressive adaptation
        if (metrics.fps < 10 or 
            metrics.dropped_frames > 10 or
            metrics.cpu_usage > 95):
            return AdaptationStrategy.AGGRESSIVE
        
        # Use predictive if we have good predictions
        if hasattr(state, 'predictions') and state.predictions:
            return AdaptationStrategy.PREDICTIVE
        
        # Conservative for early stages
        progress = state.current_frame / state.total_frames
        if progress < 0.1:
            return AdaptationStrategy.CONSERVATIVE
        
        # Reactive for immediate issues
        for rule in self.adaptation_rules.values():
            if rule['priority'] == 'high' and rule['condition'](metrics):
                return AdaptationStrategy.REACTIVE
        
        # Default to moderate
        return AdaptationStrategy.MODERATE
    
    def _generate_adapted_parameters(
        self,
        state: ProcessingState,
        strategy: AdaptationStrategy
    ) -> Dict[str, Any]:
        """Generate adapted parameters based on strategy."""
        new_params = state.current_params.copy()
        metrics = state.performance_metrics
        
        # Get base adjustments from rules
        adjustments = []
        for rule_name, rule in self.adaptation_rules.items():
            if rule['condition'](metrics):
                adjustments.extend(rule['adaptations'])
        
        # Apply strategy-specific modifications
        adjustment_scale = {
            AdaptationStrategy.CONSERVATIVE: 0.5,
            AdaptationStrategy.MODERATE: 1.0,
            AdaptationStrategy.AGGRESSIVE: 1.5,
            AdaptationStrategy.PREDICTIVE: 0.8,
            AdaptationStrategy.REACTIVE: 1.2
        }
        
        scale = adjustment_scale[strategy]
        
        # Apply adjustments
        for param, change in adjustments:
            if param in new_params and param in self.parameter_ranges:
                min_val, max_val, step = self.parameter_ranges[param]
                
                # Scale the change
                scaled_change = change * scale
                
                # Apply change
                current_value = new_params[param]
                if isinstance(current_value, (int, float)):
                    new_value = current_value + scaled_change
                    
                    # Snap to step
                    new_value = round(new_value / step) * step
                    
                    # Clamp to range
                    new_value = max(min_val, min(max_val, new_value))
                    
                    new_params[param] = new_value
        
        # Platform-specific adjustments
        if strategy == AdaptationStrategy.PREDICTIVE:
            # Use streaming learner predictions
            trends = self.streaming_learner.identify_trends()
            for trend in trends:
                if trend.trend_type == 'fps' and trend.direction == 'falling':
                    # Preemptively reduce load
                    new_params['resolution_scale'] *= 0.9
                elif trend.trend_type == 'quality_score' and trend.direction == 'falling':
                    # Preemptively boost quality
                    new_params['bitrate'] = min(
                        new_params.get('bitrate', 4000) * 1.1,
                        self.parameter_ranges['bitrate'][1]
                    )
        
        return new_params
    
    def _extract_state_features(self, state: ProcessingState) -> np.ndarray:
        """Extract features from processing state."""
        features = []
        
        # Progress features
        progress = state.current_frame / state.total_frames if state.total_frames > 0 else 0
        features.extend([
            progress,
            state.elapsed_time / 3600.0,  # Normalize to hours
            state.current_frame / 1000.0  # Normalize
        ])
        
        # Performance features
        metrics = state.performance_metrics
        features.extend([
            metrics.fps / 60.0,
            metrics.cpu_usage / 100.0,
            metrics.gpu_usage / 100.0,
            metrics.memory_usage / 100.0,
            metrics.queue_size / 100.0,
            metrics.dropped_frames / 10.0,
            metrics.quality_score,
            metrics.bitrate / 10000.0,
            metrics.encoding_speed
        ])
        
        # Quality features
        for key in ['sharpness', 'contrast', 'saturation', 'noise_level']:
            features.append(state.quality_metrics.get(key, 0.5))
        
        # Parameter features
        params = state.current_params
        for param, (min_val, max_val, _) in list(self.parameter_ranges.items())[:10]:
            value = params.get(param, (min_val + max_val) / 2)
            normalized = (value - min_val) / (max_val - min_val) if max_val > min_val else 0.5
            features.append(normalized)
        
        # Pad to fixed size
        while len(features) < 128:
            features.append(0.0)
        
        return np.array(features[:128], dtype=np.float32)
    
    def _get_adaptation_reason(self, state: ProcessingState) -> str:
        """Get human-readable reason for adaptation."""
        metrics = state.performance_metrics
        reasons = []
        
        if metrics.fps < 20:
            reasons.append(f"Low FPS ({metrics.fps:.1f})")
        if metrics.cpu_usage > 85:
            reasons.append(f"High CPU ({metrics.cpu_usage:.1f}%)")
        if metrics.quality_score < 0.6:
            reasons.append(f"Low quality ({metrics.quality_score:.2f})")
        if metrics.dropped_frames > 5:
            reasons.append(f"Dropping frames ({metrics.dropped_frames})")
        
        return " | ".join(reasons) if reasons else "Optimization"
    
    def _estimate_improvement(
        self,
        state: ProcessingState,
        new_params: Dict[str, Any]
    ) -> float:
        """Estimate expected improvement from parameter changes."""
        # Simple heuristic based on parameter changes
        improvement = 0.0
        
        old_params = state.current_params
        for param, new_value in new_params.items():
            if param in old_params:
                old_value = old_params[param]
                if isinstance(old_value, (int, float)) and isinstance(new_value, (int, float)):
                    # Calculate relative change
                    if old_value != 0:
                        change = abs(new_value - old_value) / abs(old_value)
                        improvement += change * 0.1
        
        return min(1.0, improvement)
    
    def _calculate_confidence(
        self,
        state: ProcessingState,
        strategy: AdaptationStrategy
    ) -> float:
        """Calculate confidence in adaptation decision."""
        base_confidence = 0.7
        
        # Adjust based on strategy
        strategy_confidence = {
            AdaptationStrategy.CONSERVATIVE: 0.9,
            AdaptationStrategy.MODERATE: 0.8,
            AdaptationStrategy.AGGRESSIVE: 0.6,
            AdaptationStrategy.PREDICTIVE: 0.7,
            AdaptationStrategy.REACTIVE: 0.75
        }
        
        confidence = base_confidence * strategy_confidence[strategy]
        
        # Adjust based on processing progress
        progress = state.current_frame / state.total_frames if state.total_frames > 0 else 0
        if progress < 0.1:
            confidence *= 0.8  # Less confident early on
        elif progress > 0.8:
            confidence *= 1.1  # More confident near end
        
        # Adjust based on adaptation history
        history = self.adaptation_history.get(state.video_id, [])
        if len(history) > 0:
            # Check effectiveness of past adaptations
            successful = sum(1 for d in history if d.expected_improvement > 0.1)
            success_rate = successful / len(history)
            confidence *= (0.5 + success_rate * 0.5)
        
        return min(1.0, confidence)
    
    def _apply_quality_speed_balance(
        self,
        params: Dict[str, Any],
        balance: float,
        state: ProcessingState
    ) -> Dict[str, Any]:
        """Apply quality-speed balance to parameters."""
        balanced = params.copy()
        
        # Quality-related parameters (higher values = better quality)
        quality_params = ['bitrate', 'crf', 'sharpness', 'denoise_strength']
        
        # Speed-related parameters (lower values = faster)
        speed_params = ['resolution_scale', 'filter_quality', 'reference_frames']
        
        # Adjust quality parameters
        for param in quality_params:
            if param in balanced:
                if param == 'crf':  # Lower CRF = better quality
                    balanced[param] = int(balanced[param] * (2 - balance))
                else:
                    balanced[param] = balanced[param] * balance
        
        # Adjust speed parameters
        for param in speed_params:
            if param in balanced:
                balanced[param] = balanced[param] * (2 - balance)
        
        return balanced
    
    def _check_adaptations(self, session_id: str):
        """Check if adaptations are needed."""
        if self._should_adapt(session_id):
            self.adapt_parameters(session_id)
    
    def _fire_adaptation_callbacks(
        self,
        session_id: str,
        decision: AdaptationDecision
    ):
        """Fire callbacks for adaptation events."""
        for callback in self.adaptation_callbacks:
            try:
                callback(session_id, decision)
            except Exception as e:
                self.logger.error(f"Adaptation callback error: {e}")
    
    def register_adaptation_callback(self, callback: Callable):
        """Register a callback for adaptation events."""
        self.adaptation_callbacks.append(callback)
    
    def complete_processing(self, session_id: str):
        """Mark processing as complete and analyze effectiveness."""
        if session_id not in self.active_processing:
            return
        
        state = self.active_processing[session_id]
        history = self.adaptation_history[session_id]
        
        # Calculate effectiveness
        if history:
            # Compare initial and final performance
            initial_fps = 30.0  # Default
            final_fps = state.performance_metrics.fps
            
            effectiveness = (final_fps - initial_fps) / initial_fps if initial_fps > 0 else 0
            self.adaptation_effectiveness.append(effectiveness)
            
            # Update statistics
            if effectiveness > 0:
                self.stats['successful_adaptations'] += len(history)
            else:
                self.stats['failed_adaptations'] += len(history)
            
            # Update average improvement
            if self.adaptation_effectiveness:
                self.stats['average_improvement'] = np.mean(list(self.adaptation_effectiveness))
        
        # Clean up
        with self.adaptation_lock:
            del self.active_processing[session_id]
        
        self.logger.info(f"Completed processing: {session_id}")
    
    def get_adaptation_report(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Get adaptation report for a session or overall."""
        if session_id and session_id in self.active_processing:
            state = self.active_processing[session_id]
            history = self.adaptation_history[session_id]
            
            return {
                'session_id': session_id,
                'current_stage': state.processing_stage,
                'progress': f"{(state.current_frame / state.total_frames * 100):.1f}%",
                'total_adaptations': len(history),
                'current_params': state.current_params,
                'performance': state.performance_metrics.to_dict(),
                'recent_adaptations': [
                    {
                        'timestamp': d.timestamp.isoformat(),
                        'type': d.adaptation_type,
                        'reason': d.reason,
                        'confidence': f"{d.confidence:.2f}"
                    }
                    for d in history[-5:]
                ]
            }
        else:
            # Overall report
            return {
                'active_sessions': len(self.active_processing),
                'statistics': self.stats,
                'adaptation_strategy': self.adaptation_strategy.value,
                'effectiveness': {
                    'average': f"{self.stats['average_improvement']:.2%}",
                    'recent': [f"{e:.2%}" for e in list(self.adaptation_effectiveness)[-10:]]
                },
                'optimizer_report': self.live_optimizer.get_optimization_report(),
                'streaming_report': self.streaming_learner.get_streaming_report()
            }