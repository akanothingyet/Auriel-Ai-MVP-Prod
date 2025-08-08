"""Predictive Duration System.

Predicts optimal video durations before processing, including story completion detection,
hook-to-payoff timing, and platform-specific optimizations.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager


@dataclass
class DurationPrediction:
    """Prediction results for optimal duration."""
    predicted_duration: float
    confidence_score: float
    story_endpoints: List[float]
    hook_payoff_timing: Dict[str, float]
    loop_points: List[float]
    platform_constraints: Dict[str, Tuple[float, float]]
    optimization_suggestions: List[str]


@dataclass
class StorySegment:
    """Represents a story segment."""
    start_time: float
    end_time: float
    segment_type: str  # intro, development, climax, resolution
    completion_score: float
    can_end_here: bool


class OptimalLengthPredictor(BaseModel):
    """ML model to predict ideal duration before processing."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "optimal_length_predictor"
        self._build_model()
        
    def _build_model(self):
        """Build neural network for duration prediction."""
        self.feature_extractor = nn.Sequential(
            nn.Linear(128, 256),  # Raw video features
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.3)
        )
        
        self.duration_predictor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),  # Predicted duration in seconds
            nn.ReLU()  # Ensure positive duration
        )
        
        self.confidence_estimator = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()  # Confidence score
        )
        
    def forward(self, video_features: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """Predict duration and confidence."""
        features = self.feature_extractor(video_features)
        duration = self.duration_predictor(features)
        confidence = self.confidence_estimator(features)
        return duration, confidence
        
    def predict(self, video_metadata: Dict[str, Any]) -> Tuple[float, float]:
        """Predict optimal duration from video metadata."""
        # Extract features from metadata
        features = self._extract_features(video_metadata)
        
        with torch.no_grad():
            features_tensor = torch.FloatTensor(features).unsqueeze(0)
            duration, confidence = self.forward(features_tensor)
            
        return duration.item(), confidence.item()
        
    def _extract_features(self, metadata: Dict[str, Any]) -> np.ndarray:
        """Extract features from video metadata."""
        # This would extract various features from video analysis
        features = np.zeros(128)
        
        # Fill with available metadata
        if 'duration_hint' in metadata:
            features[0] = metadata['duration_hint']
        if 'scene_count' in metadata:
            features[1] = metadata['scene_count']
        if 'complexity_score' in metadata:
            features[2] = metadata['complexity_score']
            
        return features


class StoryCompletionDetector(BaseModel):
    """Identifies natural story endpoints in video content."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "story_completion_detector"
        self._build_model()
        
    def _build_model(self):
        """Build LSTM model for story analysis."""
        self.lstm = nn.LSTM(
            input_size=64,  # Frame features
            hidden_size=128,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.2
        )
        
        self.segment_classifier = nn.Sequential(
            nn.Linear(256, 128),  # Bidirectional LSTM output
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 4),  # 4 segment types
            nn.Softmax(dim=-1)
        )
        
        self.completion_scorer = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def detect_story_segments(self, video_features: List[np.ndarray]) -> List[StorySegment]:
        """Detect story segments in video."""
        segments = []
        
        with torch.no_grad():
            # Process features through LSTM
            features_tensor = torch.FloatTensor([video_features])
            lstm_out, _ = self.lstm(features_tensor)
            
            # Classify each frame's segment type
            segment_types = self.segment_classifier(lstm_out)
            completion_scores = self.completion_scorer(lstm_out)
            
            # Identify segment boundaries
            current_segment = None
            segment_names = ['intro', 'development', 'climax', 'resolution']
            
            for i, (seg_probs, comp_score) in enumerate(zip(
                segment_types.squeeze(), completion_scores.squeeze()
            )):
                segment_type = segment_names[torch.argmax(seg_probs).item()]
                
                if current_segment is None or current_segment.segment_type != segment_type:
                    if current_segment:
                        segments.append(current_segment)
                        
                    current_segment = StorySegment(
                        start_time=i * 1.0,  # Assuming 1 second per feature
                        end_time=(i + 1) * 1.0,
                        segment_type=segment_type,
                        completion_score=comp_score.item(),
                        can_end_here=comp_score.item() > 0.7
                    )
                else:
                    current_segment.end_time = (i + 1) * 1.0
                    current_segment.completion_score = max(
                        current_segment.completion_score, comp_score.item()
                    )
                    
            if current_segment:
                segments.append(current_segment)
                
        return segments
        
    def find_natural_endpoints(self, segments: List[StorySegment]) -> List[float]:
        """Find natural story endpoints."""
        endpoints = []
        
        for segment in segments:
            if segment.can_end_here:
                endpoints.append(segment.end_time)
                
        # Always include resolution endpoints
        resolution_segments = [s for s in segments if s.segment_type == 'resolution']
        for seg in resolution_segments:
            if seg.end_time not in endpoints:
                endpoints.append(seg.end_time)
                
        return sorted(endpoints)


class HookPayoffAnalyzer(BaseModel):
    """Analyzes optimal timing between hooks and payoffs."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "hook_payoff_analyzer"
        self._build_model()
        
    def _build_model(self):
        """Build model for hook-payoff analysis."""
        self.hook_detector = nn.Sequential(
            nn.Linear(64, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()  # Hook strength
        )
        
        self.payoff_predictor = nn.Sequential(
            nn.Linear(128, 64),  # Hook features + context
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),  # Time to payoff
            nn.ReLU()
        )
        
    def analyze_hook_payoff_timing(
        self, 
        video_features: List[np.ndarray],
        detected_hooks: List[Tuple[float, float]]  # (time, strength)
    ) -> Dict[str, float]:
        """Analyze optimal hook-to-payoff timing."""
        timing_analysis = {
            'avg_hook_to_payoff': 0.0,
            'optimal_first_payoff': 0.0,
            'hook_density': 0.0,
            'payoff_satisfaction': 0.0
        }
        
        if not detected_hooks:
            return timing_analysis
            
        # Analyze each hook
        payoff_times = []
        for hook_time, hook_strength in detected_hooks:
            # Predict optimal payoff time
            hook_features = self._get_hook_context(video_features, hook_time)
            
            with torch.no_grad():
                features_tensor = torch.FloatTensor(hook_features).unsqueeze(0)
                time_to_payoff = self.payoff_predictor(features_tensor).item()
                
            payoff_times.append(hook_time + time_to_payoff)
            
        # Calculate timing metrics
        if payoff_times:
            timing_analysis['avg_hook_to_payoff'] = np.mean([
                pt - ht for (ht, _), pt in zip(detected_hooks, payoff_times)
            ])
            timing_analysis['optimal_first_payoff'] = payoff_times[0]
            
        timing_analysis['hook_density'] = len(detected_hooks) / len(video_features)
        timing_analysis['payoff_satisfaction'] = self._calculate_satisfaction(
            detected_hooks, payoff_times
        )
        
        return timing_analysis
        
    def _get_hook_context(self, features: List[np.ndarray], hook_time: float) -> np.ndarray:
        """Get context features around hook."""
        idx = int(hook_time)
        if idx >= len(features):
            idx = len(features) - 1
            
        # Get features before and after hook
        context_window = 5
        start_idx = max(0, idx - context_window)
        end_idx = min(len(features), idx + context_window)
        
        context_features = features[start_idx:end_idx]
        
        # Aggregate context
        if context_features:
            return np.concatenate([
                np.mean(context_features, axis=0),
                np.max(context_features, axis=0)
            ])
        else:
            return np.zeros(128)
            
    def _calculate_satisfaction(
        self, 
        hooks: List[Tuple[float, float]], 
        payoffs: List[float]
    ) -> float:
        """Calculate payoff satisfaction score."""
        if not hooks or not payoffs:
            return 0.0
            
        # Check if payoffs arrive at good times
        satisfaction_scores = []
        for (hook_time, hook_strength), payoff_time in zip(hooks, payoffs):
            time_diff = payoff_time - hook_time
            
            # Optimal payoff timing depends on hook strength
            if hook_strength > 0.8:  # Strong hook
                optimal_time = 15.0  # Quick payoff needed
            elif hook_strength > 0.5:  # Medium hook
                optimal_time = 30.0
            else:  # Weak hook
                optimal_time = 45.0
                
            # Calculate satisfaction based on timing
            satisfaction = np.exp(-abs(time_diff - optimal_time) / optimal_time)
            satisfaction_scores.append(satisfaction)
            
        return np.mean(satisfaction_scores)


class PlatformLimitEnforcer:
    """Enforces platform-specific duration constraints."""
    
    def __init__(self):
        self.platform_limits = {
            'tiktok': {'min': 3, 'max': 180, 'preferred': [15, 30, 60]},
            'youtube': {'min': 0, 'max': 43200, 'preferred': [600, 900]},
            'youtube_shorts': {'min': 0, 'max': 60, 'preferred': [45, 60]},
            'instagram_reels': {'min': 3, 'max': 90, 'preferred': [15, 30]},
            'instagram_feed': {'min': 3, 'max': 60, 'preferred': [30]},
            'facebook': {'min': 0, 'max': 14400, 'preferred': [180, 300]},
            'twitter': {'min': 0.5, 'max': 140, 'preferred': [45]},
            'linkedin': {'min': 0, 'max': 600, 'preferred': [120, 180]}
        }
        
    def enforce_limits(self, duration: float, platform: str) -> Tuple[float, bool]:
        """Enforce platform limits and return adjusted duration."""
        if platform not in self.platform_limits:
            return duration, True
            
        limits = self.platform_limits[platform]
        
        # Clamp to min/max
        enforced_duration = np.clip(duration, limits['min'], limits['max'])
        
        # Check if adjustment was needed
        was_adjusted = enforced_duration != duration
        
        # Try to snap to preferred duration if close
        for preferred in limits['preferred']:
            if abs(enforced_duration - preferred) < preferred * 0.1:  # Within 10%
                enforced_duration = preferred
                break
                
        return enforced_duration, not was_adjusted
        
    def get_platform_constraints(self, platform: str) -> Tuple[float, float]:
        """Get min/max constraints for platform."""
        if platform in self.platform_limits:
            limits = self.platform_limits[platform]
            return limits['min'], limits['max']
        return 0.0, float('inf')


class LoopOptimizer(BaseModel):
    """Detects and optimizes for seamless loops."""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.model_name = "loop_optimizer"
        self._build_model()
        
    def _build_model(self):
        """Build model for loop detection."""
        self.similarity_network = nn.Sequential(
            nn.Linear(128, 64),  # Compare start/end features
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()  # Similarity score
        )
        
    def find_loop_points(self, video_features: List[np.ndarray]) -> List[float]:
        """Find potential loop points in video."""
        loop_points = []
        
        if len(video_features) < 10:
            return loop_points
            
        # Get start features
        start_features = np.mean(video_features[:5], axis=0)
        
        # Check similarity with various end points
        for i in range(10, len(video_features)):
            end_features = np.mean(video_features[i-5:i], axis=0)
            
            # Calculate similarity
            combined_features = np.concatenate([start_features, end_features])
            
            with torch.no_grad():
                features_tensor = torch.FloatTensor(combined_features).unsqueeze(0)
                similarity = self.similarity_network(features_tensor).item()
                
            if similarity > 0.8:  # High similarity
                loop_points.append(float(i))
                
        return loop_points
        
    def optimize_for_loop(self, duration: float, loop_points: List[float]) -> float:
        """Optimize duration for seamless looping."""
        if not loop_points:
            return duration
            
        # Find loop point closest to desired duration
        best_loop_point = min(loop_points, key=lambda x: abs(x - duration))
        
        # Only adjust if loop point is within 20% of original duration
        if abs(best_loop_point - duration) < duration * 0.2:
            return best_loop_point
            
        return duration


class PredictiveDurationSystem:
    """Main predictive duration system."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize components
        self.length_predictor = OptimalLengthPredictor(config)
        self.story_detector = StoryCompletionDetector(config)
        self.hook_analyzer = HookPayoffAnalyzer(config)
        self.platform_enforcer = PlatformLimitEnforcer()
        self.loop_optimizer = LoopOptimizer(config)
        
    def predict_duration(
        self,
        video_metadata: Dict[str, Any],
        video_features: List[np.ndarray],
        detected_hooks: List[Tuple[float, float]],
        target_platforms: List[str]
    ) -> DurationPrediction:
        """Predict optimal duration for video."""
        try:
            # Predict base optimal length
            base_duration, confidence = self.length_predictor.predict(video_metadata)
            
            # Detect story segments and endpoints
            story_segments = self.story_detector.detect_story_segments(video_features)
            natural_endpoints = self.story_detector.find_natural_endpoints(story_segments)
            
            # Analyze hook-payoff timing
            hook_payoff_timing = self.hook_analyzer.analyze_hook_payoff_timing(
                video_features, detected_hooks
            )
            
            # Find loop points
            loop_points = self.loop_optimizer.find_loop_points(video_features)
            
            # Get platform constraints
            platform_constraints = {}
            for platform in target_platforms:
                platform_constraints[platform] = self.platform_enforcer.get_platform_constraints(
                    platform
                )
                
            # Find best duration considering all factors
            optimal_duration = self._find_optimal_duration(
                base_duration,
                natural_endpoints,
                hook_payoff_timing,
                loop_points,
                platform_constraints,
                target_platforms[0] if target_platforms else 'youtube'
            )
            
            # Generate optimization suggestions
            suggestions = self._generate_suggestions(
                optimal_duration,
                base_duration,
                natural_endpoints,
                hook_payoff_timing,
                loop_points
            )
            
            return DurationPrediction(
                predicted_duration=optimal_duration,
                confidence_score=confidence,
                story_endpoints=natural_endpoints,
                hook_payoff_timing=hook_payoff_timing,
                loop_points=loop_points,
                platform_constraints=platform_constraints,
                optimization_suggestions=suggestions
            )
            
        except Exception as e:
            self.logger.error(f"Duration prediction failed: {e}")
            # Return default prediction
            return DurationPrediction(
                predicted_duration=180.0,
                confidence_score=0.5,
                story_endpoints=[60.0, 120.0, 180.0],
                hook_payoff_timing={'avg_hook_to_payoff': 30.0},
                loop_points=[],
                platform_constraints={'youtube': (0.0, 43200.0)},
                optimization_suggestions=["Using default duration due to prediction error"]
            )
            
    def _find_optimal_duration(
        self,
        base_duration: float,
        endpoints: List[float],
        hook_timing: Dict[str, float],
        loop_points: List[float],
        platform_constraints: Dict[str, Tuple[float, float]],
        primary_platform: str
    ) -> float:
        """Find optimal duration considering all factors."""
        # Start with base prediction
        optimal = base_duration
        
        # Adjust for story completion
        if endpoints:
            # Find endpoint closest to base duration
            closest_endpoint = min(endpoints, key=lambda x: abs(x - base_duration))
            if abs(closest_endpoint - base_duration) < 30.0:  # Within 30 seconds
                optimal = closest_endpoint
                
        # Consider hook-payoff timing
        if 'optimal_first_payoff' in hook_timing and hook_timing['optimal_first_payoff'] > 0:
            # Ensure video includes first payoff
            optimal = max(optimal, hook_timing['optimal_first_payoff'] + 10.0)
            
        # Optimize for loops if applicable
        if loop_points and primary_platform in ['tiktok', 'instagram_reels']:
            optimal = self.loop_optimizer.optimize_for_loop(optimal, loop_points)
            
        # Enforce platform limits
        optimal, _ = self.platform_enforcer.enforce_limits(optimal, primary_platform)
        
        return optimal
        
    def _generate_suggestions(
        self,
        optimal: float,
        base: float,
        endpoints: List[float],
        hook_timing: Dict[str, float],
        loop_points: List[float]
    ) -> List[str]:
        """Generate optimization suggestions."""
        suggestions = []
        
        # Duration adjustment suggestion
        if abs(optimal - base) > 10.0:
            if optimal > base:
                suggestions.append(
                    f"Extended duration to {optimal:.0f}s to include complete story arc"
                )
            else:
                suggestions.append(
                    f"Shortened duration to {optimal:.0f}s for better engagement"
                )
                
        # Story completion suggestion
        if endpoints and optimal in endpoints:
            suggestions.append("Duration aligns with natural story endpoint")
            
        # Hook-payoff suggestion
        if hook_timing.get('avg_hook_to_payoff', 0) > 45.0:
            suggestions.append("Consider quicker payoffs for stronger hooks")
            
        # Loop optimization suggestion
        if loop_points and optimal in loop_points:
            suggestions.append("Duration optimized for seamless looping")
            
        return suggestions