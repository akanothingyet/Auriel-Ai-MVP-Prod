"""
Effect Timing Analyzer
======================

Analyzes optimal timing for video effect application.
Learns when to apply effects for maximum engagement impact.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from scipy.signal import find_peaks
import logging
from dataclasses import dataclass
from enum import Enum

from .effect_engagement_mapper import EffectType, EffectApplication, EngagementMetrics

logger = logging.getLogger(__name__)


class TimingStrategy(Enum):
    """Effect timing strategies"""
    BEAT_SYNC = "beat_sync"                    # Sync with audio beats
    PEAK_MOMENTS = "peak_moments"              # Apply at engagement peaks
    TRANSITION_POINTS = "transition_points"    # Apply at scene transitions
    EMOTIONAL_PEAKS = "emotional_peaks"        # Apply at emotional highs
    STORYTELLING = "storytelling"              # Follow narrative structure
    ATTENTION_RECOVERY = "attention_recovery"  # Apply when attention drops
    RHYTHMIC = "rhythmic"                      # Regular intervals
    ADAPTIVE = "adaptive"                      # AI-determined optimal timing


@dataclass
class TimingPoint:
    """Specific timing point for effect application"""
    start_time: float
    duration: float
    confidence: float
    reasoning: str
    sync_type: str
    intensity_modifier: float = 1.0


@dataclass
class TimingAnalysis:
    """Complete timing analysis result"""
    recommended_points: List[TimingPoint]
    strategy: TimingStrategy
    overall_confidence: float
    timing_insights: Dict[str, Any]
    alternative_strategies: List[Dict[str, Any]]


class TimingPredictionModel(nn.Module):
    """Neural network for timing prediction"""
    
    def __init__(self, sequence_length: int = 100, hidden_dim: int = 64):
        super().__init__()
        
        # Multi-modal input processing
        self.audio_encoder = nn.LSTM(20, hidden_dim, batch_first=True)  # Audio features
        self.visual_encoder = nn.LSTM(30, hidden_dim, batch_first=True)  # Visual features
        self.emotion_encoder = nn.LSTM(10, hidden_dim//2, batch_first=True)  # Emotion features
        
        # Attention mechanism for important moments
        self.attention = nn.MultiheadAttention(hidden_dim, num_heads=8, batch_first=True)
        
        # Timing predictor
        self.timing_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2 + hidden_dim//2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim//2),
            nn.ReLU(),
            nn.Linear(hidden_dim//2, 1),
            nn.Sigmoid()
        )
        
        # Duration predictor
        self.duration_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2 + hidden_dim//2, hidden_dim//2),
            nn.ReLU(),
            nn.Linear(hidden_dim//2, 1),
            nn.Sigmoid()
        )
        
    def forward(self, audio_features, visual_features, emotion_features):
        # Encode sequences
        audio_out, _ = self.audio_encoder(audio_features)
        visual_out, _ = self.visual_encoder(visual_features)
        emotion_out, _ = self.emotion_encoder(emotion_features)
        
        # Apply attention to audio-visual features
        combined_av = torch.cat([audio_out, visual_out], dim=-1)
        attended_features, _ = self.attention(combined_av, combined_av, combined_av)
        
        # Combine all features
        final_features = torch.cat([attended_features, emotion_out], dim=-1)
        
        # Predict timing and duration
        timing_scores = self.timing_predictor(final_features)
        duration_scores = self.duration_predictor(final_features)
        
        return timing_scores.squeeze(-1), duration_scores.squeeze(-1)


class EffectTimingAnalyzer:
    """Analyzes optimal timing for effect application"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize timing analyzer.
        
        Args:
            model_path: Path to pre-trained model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = TimingPredictionModel().to(self.device)
        
        # Timing strategy configurations
        self.strategy_configs = {
            TimingStrategy.BEAT_SYNC: {
                'requires_audio': True,
                'min_interval': 0.5,
                'max_effects_per_minute': 30,
                'sync_tolerance': 0.1
            },
            TimingStrategy.PEAK_MOMENTS: {
                'requires_engagement_data': True,
                'peak_threshold': 0.7,
                'min_peak_distance': 2.0,
                'confidence_threshold': 0.6
            },
            TimingStrategy.TRANSITION_POINTS: {
                'requires_visual_analysis': True,
                'transition_threshold': 0.5,
                'smoothing_window': 1.0,
                'min_scene_length': 3.0
            },
            TimingStrategy.EMOTIONAL_PEAKS: {
                'requires_emotion_data': True,
                'emotion_threshold': 0.6,
                'emotion_change_rate': 0.3,
                'context_window': 2.0
            }
        }
        
        # Historical timing performance
        self.timing_performance = {}
        self.strategy_effectiveness = {}
        
        if model_path:
            self.load_model(model_path)
            
        logger.info("Effect timing analyzer initialized")
    
    def analyze_timing(self, video_data: Dict[str, Any], effect_type: EffectType,
                      context: Dict[str, Any], 
                      preferred_strategy: Optional[TimingStrategy] = None) -> TimingAnalysis:
        """
        Analyze optimal timing for effect application.
        
        Args:
            video_data: Video analysis data (audio, visual, emotion features)
            effect_type: Type of effect to time
            context: Context information
            preferred_strategy: Preferred timing strategy
            
        Returns:
            Complete timing analysis
        """
        logger.info(f"Analyzing timing for {effect_type} effect")
        
        # Determine best strategy if not specified
        if preferred_strategy is None:
            preferred_strategy = self._determine_optimal_strategy(video_data, effect_type, context)
        
        # Apply selected strategy
        timing_points = self._apply_timing_strategy(
            video_data, effect_type, context, preferred_strategy
        )
        
        # Calculate confidence scores
        overall_confidence = self._calculate_timing_confidence(
            timing_points, preferred_strategy, video_data
        )
        
        # Generate insights
        timing_insights = self._generate_timing_insights(
            video_data, timing_points, preferred_strategy, context
        )
        
        # Generate alternative strategies
        alternative_strategies = self._generate_alternative_strategies(
            video_data, effect_type, context, preferred_strategy
        )
        
        return TimingAnalysis(
            recommended_points=timing_points,
            strategy=preferred_strategy,
            overall_confidence=overall_confidence,
            timing_insights=timing_insights,
            alternative_strategies=alternative_strategies
        )
    
    def _determine_optimal_strategy(self, video_data: Dict[str, Any],
                                  effect_type: EffectType,
                                  context: Dict[str, Any]) -> TimingStrategy:
        """Determine optimal timing strategy based on data and context"""
        
        # Check data availability
        has_audio = 'audio_features' in video_data
        has_visual = 'visual_features' in video_data
        has_emotion = 'emotion_features' in video_data
        has_engagement = 'engagement_timeline' in video_data
        
        platform = context.get('platform', '').lower()
        content_type = context.get('content_type', '').lower()
        
        # Platform-specific preferences
        if platform == 'tiktok':
            if has_audio and content_type in ['music', 'dance']:
                return TimingStrategy.BEAT_SYNC
            else:
                return TimingStrategy.PEAK_MOMENTS
        
        elif platform == 'youtube':
            if content_type in ['tutorial', 'educational']:
                return TimingStrategy.STORYTELLING
            elif has_engagement:
                return TimingStrategy.ATTENTION_RECOVERY
            else:
                return TimingStrategy.TRANSITION_POINTS
        
        elif platform == 'instagram':
            if content_type in ['beauty', 'lifestyle']:
                return TimingStrategy.EMOTIONAL_PEAKS
            else:
                return TimingStrategy.PEAK_MOMENTS
        
        # Effect-specific preferences
        if effect_type in [EffectType.SPEED_UP, EffectType.SLOW_MOTION]:
            return TimingStrategy.BEAT_SYNC if has_audio else TimingStrategy.PEAK_MOMENTS
        
        elif effect_type in [EffectType.TRANSITION, EffectType.ZOOM]:
            return TimingStrategy.TRANSITION_POINTS
        
        elif effect_type in [EffectType.COLOR_FILTER, EffectType.SATURATION]:
            return TimingStrategy.EMOTIONAL_PEAKS if has_emotion else TimingStrategy.PEAK_MOMENTS
        
        # Default strategy
        return TimingStrategy.ADAPTIVE
    
    def _apply_timing_strategy(self, video_data: Dict[str, Any],
                             effect_type: EffectType, context: Dict[str, Any],
                             strategy: TimingStrategy) -> List[TimingPoint]:
        """Apply specific timing strategy"""
        
        if strategy == TimingStrategy.BEAT_SYNC:
            return self._beat_sync_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.PEAK_MOMENTS:
            return self._peak_moments_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.TRANSITION_POINTS:
            return self._transition_points_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.EMOTIONAL_PEAKS:
            return self._emotional_peaks_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.STORYTELLING:
            return self._storytelling_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.ATTENTION_RECOVERY:
            return self._attention_recovery_timing(video_data, effect_type, context)
        
        elif strategy == TimingStrategy.RHYTHMIC:
            return self._rhythmic_timing(video_data, effect_type, context)
        
        else:  # ADAPTIVE
            return self._adaptive_timing(video_data, effect_type, context)
    
    def _beat_sync_timing(self, video_data: Dict[str, Any],
                         effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate beat-synchronized timing points"""
        timing_points = []
        
        audio_features = video_data.get('audio_features', {})
        beats = audio_features.get('beats', [])
        tempo = audio_features.get('tempo', 120)
        
        if not beats:
            # Generate beats from tempo if not detected
            duration = context.get('duration', 30.0)
            beat_interval = 60.0 / tempo
            beats = np.arange(0, duration, beat_interval)
        
        # Select beats based on effect type and intensity
        selected_beats = self._select_optimal_beats(beats, effect_type, context)
        
        for beat_time in selected_beats:
            # Calculate effect duration based on tempo
            effect_duration = self._calculate_beat_sync_duration(tempo, effect_type)
            
            timing_points.append(TimingPoint(
                start_time=beat_time,
                duration=effect_duration,
                confidence=0.8,
                reasoning=f"Synchronized with beat at {beat_time:.2f}s",
                sync_type="beat",
                intensity_modifier=self._beat_intensity_modifier(beat_time, beats)
            ))
        
        return timing_points
    
    def _peak_moments_timing(self, video_data: Dict[str, Any],
                           effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate timing based on engagement peaks"""
        timing_points = []
        
        engagement_timeline = video_data.get('engagement_timeline', [])
        if not engagement_timeline:
            # Use visual/audio intensity as proxy
            engagement_timeline = self._estimate_engagement_from_features(video_data)
        
        # Find peaks in engagement
        engagement_values = np.array([point.get('score', 0.5) for point in engagement_timeline])
        peak_indices, properties = find_peaks(
            engagement_values,
            height=0.6,  # Minimum peak height
            distance=int(len(engagement_values) * 0.1)  # Minimum distance between peaks
        )
        
        for peak_idx in peak_indices:
            peak_time = engagement_timeline[peak_idx].get('time', peak_idx * 0.5)
            peak_score = engagement_values[peak_idx]
            
            # Calculate effect duration based on peak strength
            effect_duration = self._calculate_peak_based_duration(peak_score, effect_type)
            
            timing_points.append(TimingPoint(
                start_time=max(0, peak_time - effect_duration / 2),
                duration=effect_duration,
                confidence=peak_score,
                reasoning=f"Engagement peak (score: {peak_score:.2f}) at {peak_time:.2f}s",
                sync_type="engagement_peak",
                intensity_modifier=peak_score
            ))
        
        return timing_points
    
    def _transition_points_timing(self, video_data: Dict[str, Any],
                                effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate timing based on scene transitions"""
        timing_points = []
        
        visual_features = video_data.get('visual_features', {})
        transitions = visual_features.get('scene_changes', [])
        
        if not transitions:
            # Detect transitions from visual change rate
            transitions = self._detect_transitions_from_features(visual_features)
        
        for transition in transitions:
            transition_time = transition.get('time', 0)
            transition_strength = transition.get('strength', 0.5)
            
            # Position effect around transition
            if effect_type in [EffectType.TRANSITION, EffectType.ZOOM, EffectType.SHAKE]:
                # Effect spans the transition
                start_time = transition_time - 0.5
                duration = 1.0
            else:
                # Effect follows the transition
                start_time = transition_time
                duration = 2.0
            
            timing_points.append(TimingPoint(
                start_time=max(0, start_time),
                duration=duration,
                confidence=transition_strength,
                reasoning=f"Scene transition at {transition_time:.2f}s",
                sync_type="scene_transition",
                intensity_modifier=transition_strength
            ))
        
        return timing_points
    
    def _emotional_peaks_timing(self, video_data: Dict[str, Any],
                              effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate timing based on emotional peaks"""
        timing_points = []
        
        emotion_data = video_data.get('emotion_features', {})
        emotion_timeline = emotion_data.get('timeline', [])
        
        if not emotion_timeline:
            return timing_points  # No emotion data available
        
        # Analyze emotional intensity over time
        emotions = np.array([point.get('intensity', 0.5) for point in emotion_timeline])
        emotion_changes = np.array([point.get('valence_change', 0) for point in emotion_timeline])
        
        # Find emotional peaks and significant changes
        intensity_peaks, _ = find_peaks(emotions, height=0.6, distance=10)
        change_peaks, _ = find_peaks(np.abs(emotion_changes), height=0.3, distance=5)
        
        # Combine and prioritize
        all_peaks = sorted(set(list(intensity_peaks) + list(change_peaks)))
        
        for peak_idx in all_peaks:
            if peak_idx < len(emotion_timeline):
                peak_time = emotion_timeline[peak_idx].get('time', peak_idx * 0.5)
                intensity = emotions[peak_idx]
                
                # Effect duration based on emotional intensity
                effect_duration = self._calculate_emotion_based_duration(intensity, effect_type)
                
                timing_points.append(TimingPoint(
                    start_time=peak_time,
                    duration=effect_duration,
                    confidence=intensity,
                    reasoning=f"Emotional peak (intensity: {intensity:.2f}) at {peak_time:.2f}s",
                    sync_type="emotional_peak",
                    intensity_modifier=intensity
                ))
        
        return timing_points
    
    def _storytelling_timing(self, video_data: Dict[str, Any],
                           effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate timing based on storytelling structure"""
        timing_points = []
        
        duration = context.get('duration', 30.0)
        content_type = context.get('content_type', '').lower()
        
        # Define storytelling structure based on content type
        if content_type in ['tutorial', 'educational']:
            # Introduction -> Main Content -> Conclusion
            structure_points = [
                (0.1 * duration, "introduction"),
                (0.3 * duration, "main_content_start"),
                (0.7 * duration, "main_content_peak"),
                (0.9 * duration, "conclusion")
            ]
        elif content_type in ['vlog', 'lifestyle']:
            # Hook -> Development -> Climax -> Resolution
            structure_points = [
                (0.05 * duration, "hook"),
                (0.25 * duration, "development"),
                (0.6 * duration, "climax"),
                (0.85 * duration, "resolution")
            ]
        else:
            # Generic three-act structure
            structure_points = [
                (0.15 * duration, "act1_peak"),
                (0.5 * duration, "act2_climax"),
                (0.8 * duration, "act3_resolution")
            ]
        
        for time_point, narrative_point in structure_points:
            # Effect intensity based on narrative importance
            if narrative_point in ["climax", "act2_climax", "main_content_peak"]:
                intensity_modifier = 1.2
                confidence = 0.8
            elif narrative_point in ["hook", "introduction"]:
                intensity_modifier = 0.9
                confidence = 0.7
            else:
                intensity_modifier = 1.0
                confidence = 0.6
            
            effect_duration = self._calculate_narrative_duration(narrative_point, effect_type)
            
            timing_points.append(TimingPoint(
                start_time=time_point,
                duration=effect_duration,
                confidence=confidence,
                reasoning=f"Narrative {narrative_point} at {time_point:.2f}s",
                sync_type="narrative_structure",
                intensity_modifier=intensity_modifier
            ))
        
        return timing_points
    
    def _attention_recovery_timing(self, video_data: Dict[str, Any],
                                 effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate timing to recover viewer attention"""
        timing_points = []
        
        engagement_timeline = video_data.get('engagement_timeline', [])
        if not engagement_timeline:
            return timing_points
        
        engagement_values = np.array([point.get('score', 0.5) for point in engagement_timeline])
        
        # Find attention drops (valleys in engagement)
        valleys, _ = find_peaks(-engagement_values, height=-0.4, distance=10)
        
        for valley_idx in valleys:
            drop_time = engagement_timeline[valley_idx].get('time', valley_idx * 0.5)
            engagement_score = engagement_values[valley_idx]
            
            # Place effect slightly after the drop to recover attention
            recovery_time = drop_time + 0.5
            
            # Effect intensity inversely related to engagement level
            intensity_modifier = 1.5 - engagement_score
            
            timing_points.append(TimingPoint(
                start_time=recovery_time,
                duration=3.0,  # Longer duration for attention recovery
                confidence=0.7,
                reasoning=f"Attention recovery after drop at {drop_time:.2f}s",
                sync_type="attention_recovery",
                intensity_modifier=intensity_modifier
            ))
        
        return timing_points
    
    def _rhythmic_timing(self, video_data: Dict[str, Any],
                        effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Generate regular rhythmic timing"""
        timing_points = []
        
        duration = context.get('duration', 30.0)
        platform = context.get('platform', '').lower()
        
        # Platform-specific intervals
        if platform == 'tiktok':
            interval = 3.0  # Every 3 seconds
        elif platform == 'instagram':
            interval = 4.0  # Every 4 seconds
        else:
            interval = 5.0  # Every 5 seconds for YouTube/others
        
        # Adjust interval based on effect type
        if effect_type in [EffectType.TRANSITION, EffectType.ZOOM]:
            interval *= 1.5  # Less frequent for heavy effects
        elif effect_type in [EffectType.COLOR_FILTER, EffectType.BRIGHTNESS]:
            interval *= 0.8  # More frequent for subtle effects
        
        current_time = interval
        while current_time < duration - 2.0:  # Leave room at the end
            timing_points.append(TimingPoint(
                start_time=current_time,
                duration=2.0,
                confidence=0.6,
                reasoning=f"Rhythmic application every {interval:.1f}s",
                sync_type="rhythmic",
                intensity_modifier=1.0
            ))
            current_time += interval
        
        return timing_points
    
    def _adaptive_timing(self, video_data: Dict[str, Any],
                        effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """AI-determined adaptive timing"""
        timing_points = []
        
        # Use ML model if we have sufficient features
        if self._has_sufficient_features(video_data):
            timing_points = self._ml_timing_prediction(video_data, effect_type, context)
        else:
            # Fallback to hybrid approach
            timing_points = self._hybrid_timing_fallback(video_data, effect_type, context)
        
        return timing_points
    
    def _has_sufficient_features(self, video_data: Dict[str, Any]) -> bool:
        """Check if we have sufficient features for ML prediction"""
        required_features = ['audio_features', 'visual_features']
        return all(feature in video_data for feature in required_features)
    
    def _ml_timing_prediction(self, video_data: Dict[str, Any],
                            effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Use ML model for timing prediction"""
        timing_points = []
        
        # Prepare features for the model
        audio_features = self._prepare_audio_features(video_data.get('audio_features', {}))
        visual_features = self._prepare_visual_features(video_data.get('visual_features', {}))
        emotion_features = self._prepare_emotion_features(video_data.get('emotion_features', {}))
        
        # Predict timing scores
        self.model.eval()
        with torch.no_grad():
            timing_scores, duration_scores = self.model(
                audio_features.unsqueeze(0),
                visual_features.unsqueeze(0),
                emotion_features.unsqueeze(0)
            )
        
        # Extract timing points from predictions
        timing_scores = timing_scores.squeeze().cpu().numpy()
        duration_scores = duration_scores.squeeze().cpu().numpy()
        
        # Find peaks in timing scores
        peak_indices, _ = find_peaks(timing_scores, height=0.6, distance=10)
        
        for peak_idx in peak_indices:
            start_time = peak_idx * 0.5  # Assuming 0.5s per frame
            duration = max(1.0, duration_scores[peak_idx] * 10.0)  # Scale duration
            confidence = timing_scores[peak_idx]
            
            timing_points.append(TimingPoint(
                start_time=start_time,
                duration=duration,
                confidence=confidence,
                reasoning=f"AI-predicted optimal timing at {start_time:.2f}s",
                sync_type="ai_prediction",
                intensity_modifier=confidence
            ))
        
        return timing_points
    
    def _hybrid_timing_fallback(self, video_data: Dict[str, Any],
                              effect_type: EffectType, context: Dict[str, Any]) -> List[TimingPoint]:
        """Hybrid approach when ML features are insufficient"""
        timing_points = []
        
        # Try multiple strategies and combine results
        strategies_to_try = [
            TimingStrategy.PEAK_MOMENTS,
            TimingStrategy.TRANSITION_POINTS,
            TimingStrategy.RHYTHMIC
        ]
        
        all_points = []
        for strategy in strategies_to_try:
            try:
                points = self._apply_timing_strategy(video_data, effect_type, context, strategy)
                for point in points:
                    point.confidence *= 0.7  # Lower confidence for fallback
                all_points.extend(points)
            except Exception as e:
                logger.warning(f"Strategy {strategy} failed: {e}")
                continue
        
        # Merge and filter overlapping points
        timing_points = self._merge_timing_points(all_points)
        
        return timing_points[:3]  # Limit to top 3 points
    
    def _merge_timing_points(self, points: List[TimingPoint]) -> List[TimingPoint]:
        """Merge overlapping timing points"""
        if not points:
            return []
        
        # Sort by start time
        sorted_points = sorted(points, key=lambda p: p.start_time)
        merged_points = []
        
        current_point = sorted_points[0]
        
        for point in sorted_points[1:]:
            # Check for overlap
            if point.start_time <= current_point.start_time + current_point.duration:
                # Merge points - keep the one with higher confidence
                if point.confidence > current_point.confidence:
                    current_point = point
            else:
                # No overlap, add current point and move to next
                merged_points.append(current_point)
                current_point = point
        
        merged_points.append(current_point)
        return merged_points
    
    # Helper methods for calculating durations and modifiers
    
    def _calculate_beat_sync_duration(self, tempo: float, effect_type: EffectType) -> float:
        """Calculate effect duration for beat sync"""
        beat_duration = 60.0 / tempo
        
        if effect_type in [EffectType.SPEED_UP, EffectType.SLOW_MOTION]:
            return beat_duration * 2  # Span 2 beats
        elif effect_type in [EffectType.TRANSITION, EffectType.ZOOM]:
            return beat_duration  # One beat duration
        else:
            return beat_duration * 4  # Four beats for sustained effects
    
    def _calculate_peak_based_duration(self, peak_score: float, effect_type: EffectType) -> float:
        """Calculate effect duration based on peak strength"""
        base_duration = 2.0
        
        if effect_type in [EffectType.TRANSITION, EffectType.ZOOM]:
            return base_duration * 0.5  # Shorter for transition effects
        else:
            return base_duration * (0.5 + peak_score)  # Scale with peak strength
    
    def _calculate_emotion_based_duration(self, intensity: float, effect_type: EffectType) -> float:
        """Calculate effect duration based on emotional intensity"""
        base_duration = 3.0
        return base_duration * (0.5 + intensity * 0.5)
    
    def _calculate_narrative_duration(self, narrative_point: str, effect_type: EffectType) -> float:
        """Calculate effect duration based on narrative importance"""
        if narrative_point in ["climax", "act2_climax"]:
            return 4.0  # Longer for climactic moments
        elif narrative_point in ["hook", "introduction"]:
            return 2.0  # Shorter for introductions
        else:
            return 3.0  # Standard duration
    
    def _beat_intensity_modifier(self, beat_time: float, all_beats: List[float]) -> float:
        """Calculate intensity modifier for beat-synced effects"""
        # Stronger on downbeats (every 4th beat)
        beat_index = len([b for b in all_beats if b <= beat_time])
        if beat_index % 4 == 1:  # Downbeat
            return 1.3
        elif beat_index % 2 == 1:  # Strong beat
            return 1.1
        else:  # Weak beat
            return 0.9