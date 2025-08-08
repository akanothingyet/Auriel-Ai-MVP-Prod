"""Intelligent Clip Selection System.

This is the main orchestrator that combines all clip selection components to identify
and extract the best clips from video content.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json

from ..core.base_model import BaseModel
from ..core.gpu_manager import GPUManager
from .hook_detector import HookDetector, Hook
from .emotion_peak_detector import EmotionPeakDetector, EmotionPeak
from .story_arc_analyzer import StoryArcAnalyzer, StoryArc
from .engagement_predictor import ClipEngagementPredictor, ClipEngagementMetrics
from .cross_content_learner import CrossContentLearner
from .pattern_matcher import SuccessPatternMatcher, PatternMatch


@dataclass
class ClipCandidate:
    """Represents a potential clip with all analysis data."""
    start_time: float
    end_time: float
    duration: float
    hooks: List[Hook]
    emotion_peaks: List[EmotionPeak]
    story_arc_segment: Optional[StoryArc]
    pattern_matches: List[PatternMatch]
    engagement_metrics: ClipEngagementMetrics
    overall_score: float
    confidence: float
    optimization_suggestions: List[str]
    metadata: Dict[str, Any]


@dataclass
class ClipSelectionResult:
    """Results from clip selection process."""
    selected_clips: List[ClipCandidate]
    analysis_summary: Dict[str, Any]
    cross_content_insights: Dict[str, Any]
    processing_time: float
    confidence_score: float


class IntelligentClipSelector(BaseModel):
    """Main orchestrator for intelligent clip selection."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        self.gpu_manager = GPUManager()
        
        # Initialize all components
        self.hook_detector = HookDetector(config)
        self.emotion_detector = EmotionPeakDetector(config)
        self.story_analyzer = StoryArcAnalyzer(config)
        self.engagement_predictor = ClipEngagementPredictor(config)
        self.cross_content_learner = CrossContentLearner(config)
        self.pattern_matcher = SuccessPatternMatcher(config)
        
        # Selection parameters
        self.min_clip_duration = self.config.get('min_clip_duration', 5.0)
        self.max_clip_duration = self.config.get('max_clip_duration', 60.0)
        self.default_clip_duration = self.config.get('default_clip_duration', 30.0)
        self.max_clips_per_video = self.config.get('max_clips_per_video', 10)
        
    def select_clips(self, video_path: str, 
                    video_features: Dict[str, np.ndarray],
                    timestamps: np.ndarray,
                    target_platform: Optional[str] = None,
                    target_duration: Optional[float] = None,
                    selection_criteria: Optional[Dict[str, float]] = None) -> ClipSelectionResult:
        """Select the best clips from a video.
        
        Args:
            video_path: Path to the video file
            video_features: Extracted video features
            timestamps: Array of timestamps
            target_platform: Optional target platform (tiktok, youtube_shorts, etc.)
            target_duration: Optional target clip duration
            selection_criteria: Optional weights for different criteria
            
        Returns:
            ClipSelectionResult with selected clips and analysis
        """
        start_time = datetime.now()
        
        # Set default selection criteria if not provided
        if selection_criteria is None:
            selection_criteria = self._get_default_criteria(target_platform)
            
        # Set target duration
        if target_duration is None:
            target_duration = self._get_platform_duration(target_platform)
            
        # Run all analyses
        analysis_results = self._run_comprehensive_analysis(video_features, timestamps)
        
        # Generate clip candidates
        candidates = self._generate_clip_candidates(
            analysis_results, 
            timestamps,
            target_duration
        )
        
        # Score and rank candidates
        scored_candidates = self._score_candidates(
            candidates,
            selection_criteria,
            target_platform
        )
        
        # Select best clips
        selected_clips = self._select_best_clips(
            scored_candidates,
            target_platform
        )
        
        # Learn from selection
        learning_results = self._update_learning_models(
            video_features,
            selected_clips,
            target_platform
        )
        
        # Generate summary
        analysis_summary = self._generate_analysis_summary(
            analysis_results,
            selected_clips
        )
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return ClipSelectionResult(
            selected_clips=selected_clips,
            analysis_summary=analysis_summary,
            cross_content_insights=learning_results,
            processing_time=processing_time,
            confidence_score=self._calculate_overall_confidence(selected_clips)
        )
        
    def _get_default_criteria(self, platform: Optional[str]) -> Dict[str, float]:
        """Get default selection criteria for platform."""
        if platform == 'tiktok':
            return {
                'hook_strength': 0.3,
                'emotion_intensity': 0.2,
                'story_coherence': 0.1,
                'pattern_match': 0.2,
                'viral_potential': 0.2
            }
        elif platform == 'youtube_shorts':
            return {
                'hook_strength': 0.25,
                'emotion_intensity': 0.15,
                'story_coherence': 0.2,
                'pattern_match': 0.2,
                'viral_potential': 0.2
            }
        else:
            return {
                'hook_strength': 0.2,
                'emotion_intensity': 0.2,
                'story_coherence': 0.2,
                'pattern_match': 0.2,
                'viral_potential': 0.2
            }
            
    def _get_platform_duration(self, platform: Optional[str]) -> float:
        """Get optimal duration for platform."""
        platform_durations = {
            'tiktok': 15.0,
            'youtube_shorts': 30.0,
            'instagram_reels': 20.0,
            'youtube': 120.0
        }
        return platform_durations.get(platform, self.default_clip_duration)
        
    def _run_comprehensive_analysis(self, video_features: Dict[str, np.ndarray],
                                  timestamps: np.ndarray) -> Dict[str, Any]:
        """Run all analysis components on the video."""
        self.logger.info("Running comprehensive video analysis")
        
        results = {}
        
        # Detect hooks
        self.logger.debug("Detecting hooks...")
        results['hooks'] = self.hook_detector.detect_hooks(video_features, timestamps)
        
        # Detect emotion peaks
        self.logger.debug("Detecting emotion peaks...")
        results['emotion_peaks'] = self.emotion_detector.detect_emotion_peaks(
            video_features, timestamps
        )
        
        # Analyze story arc
        self.logger.debug("Analyzing story arc...")
        results['story_arc'] = self.story_analyzer.analyze_story_arc(
            video_features, timestamps
        )
        
        # Match patterns
        self.logger.debug("Matching patterns...")
        results['pattern_matches'] = self.pattern_matcher.match_patterns(
            video_features, timestamps
        )
        
        return results
        
    def _generate_clip_candidates(self, analysis_results: Dict[str, Any],
                                timestamps: np.ndarray,
                                target_duration: float) -> List[ClipCandidate]:
        """Generate potential clip candidates from analysis."""
        candidates = []
        
        # Strategy 1: Hook-based clips
        for hook in analysis_results['hooks']:
            if hook.impact_score > 0.7:  # High-impact hooks
                start_time = max(0, hook.start_time - target_duration * 0.1)
                end_time = min(timestamps[-1], hook.end_time + target_duration * 0.9)
                
                candidate = self._create_candidate(
                    start_time, end_time, analysis_results
                )
                candidates.append(candidate)
                
        # Strategy 2: Emotion peak clips
        emotion_climax = self.emotion_detector.find_emotional_climax(
            analysis_results['emotion_peaks']
        )
        if emotion_climax:
            start_time = max(0, emotion_climax.timestamp - target_duration * 0.3)
            end_time = min(timestamps[-1], emotion_climax.timestamp + target_duration * 0.7)
            
            candidate = self._create_candidate(
                start_time, end_time, analysis_results
            )
            candidates.append(candidate)
            
        # Strategy 3: Story arc segments
        story_segments = self.story_analyzer.find_story_segments(
            analysis_results['story_arc'], target_duration
        )
        for start_time, end_time in story_segments[:3]:
            candidate = self._create_candidate(
                start_time, end_time, analysis_results
            )
            candidates.append(candidate)
            
        # Strategy 4: Pattern match clips
        pattern_segments = self.pattern_matcher.find_best_segments(
            analysis_results['pattern_matches'], target_duration
        )
        for start_time, end_time in pattern_segments:
            candidate = self._create_candidate(
                start_time, end_time, analysis_results
            )
            candidates.append(candidate)
            
        # Remove duplicates
        candidates = self._deduplicate_candidates(candidates)
        
        return candidates
        
    def _create_candidate(self, start_time: float, end_time: float,
                        analysis_results: Dict[str, Any]) -> ClipCandidate:
        """Create a clip candidate with relevant analysis data."""
        # Find relevant hooks
        relevant_hooks = [
            hook for hook in analysis_results['hooks']
            if hook.start_time >= start_time and hook.end_time <= end_time
        ]
        
        # Find relevant emotion peaks
        relevant_emotions = [
            peak for peak in analysis_results['emotion_peaks']
            if peak.timestamp >= start_time and peak.timestamp <= end_time
        ]
        
        # Find relevant pattern matches
        relevant_patterns = [
            match for match in analysis_results['pattern_matches']
            if match.time_range[0] >= start_time and match.time_range[1] <= end_time
        ]
        
        # Extract clip features for engagement prediction
        clip_features = self._extract_clip_features(
            start_time, end_time, analysis_results
        )
        
        # Predict engagement
        engagement_metrics = self.engagement_predictor.predict_engagement(
            clip_features, end_time - start_time
        )
        
        return ClipCandidate(
            start_time=start_time,
            end_time=end_time,
            duration=end_time - start_time,
            hooks=relevant_hooks,
            emotion_peaks=relevant_emotions,
            story_arc_segment=analysis_results['story_arc'],
            pattern_matches=relevant_patterns,
            engagement_metrics=engagement_metrics,
            overall_score=0.0,  # Will be calculated later
            confidence=0.0,  # Will be calculated later
            optimization_suggestions=[],  # Will be added later
            metadata={}
        )
        
    def _extract_clip_features(self, start_time: float, end_time: float,
                             analysis_results: Dict[str, Any]) -> Dict[str, np.ndarray]:
        """Extract features for a specific clip."""
        # This is a simplified version - in practice, would extract actual features
        # from the video segment
        return {
            'visual_features': np.random.randn(30, 512),  # Placeholder
            'audio_features': np.random.randn(30, 128),   # Placeholder
            'text_features': np.random.randn(30, 384)     # Placeholder
        }
        
    def _deduplicate_candidates(self, candidates: List[ClipCandidate]) -> List[ClipCandidate]:
        """Remove duplicate or highly overlapping candidates."""
        if len(candidates) <= 1:
            return candidates
            
        # Sort by start time
        candidates.sort(key=lambda x: x.start_time)
        
        deduplicated = [candidates[0]]
        
        for candidate in candidates[1:]:
            # Check overlap with existing candidates
            significant_overlap = False
            
            for existing in deduplicated:
                overlap_start = max(candidate.start_time, existing.start_time)
                overlap_end = min(candidate.end_time, existing.end_time)
                
                if overlap_end > overlap_start:
                    overlap_duration = overlap_end - overlap_start
                    candidate_duration = candidate.end_time - candidate.start_time
                    
                    if overlap_duration / candidate_duration > 0.7:  # 70% overlap
                        significant_overlap = True
                        break
                        
            if not significant_overlap:
                deduplicated.append(candidate)
                
        return deduplicated
        
    def _score_candidates(self, candidates: List[ClipCandidate],
                        criteria: Dict[str, float],
                        platform: Optional[str]) -> List[ClipCandidate]:
        """Score and rank clip candidates."""
        for candidate in candidates:
            scores = {}
            
            # Hook strength score
            if candidate.hooks:
                hook_score = max(hook.impact_score for hook in candidate.hooks)
            else:
                hook_score = 0.3
            scores['hook_strength'] = hook_score
            
            # Emotion intensity score
            if candidate.emotion_peaks:
                emotion_score = max(peak.viral_potential for peak in candidate.emotion_peaks)
            else:
                emotion_score = 0.3
            scores['emotion_intensity'] = emotion_score
            
            # Story coherence score
            if candidate.story_arc_segment:
                story_score = candidate.story_arc_segment.narrative_coherence
            else:
                story_score = 0.5
            scores['story_coherence'] = story_score
            
            # Pattern match score
            if candidate.pattern_matches:
                pattern_score = max(
                    match.match_score * match.confidence 
                    for match in candidate.pattern_matches
                )
            else:
                pattern_score = 0.3
            scores['pattern_match'] = pattern_score
            
            # Viral potential score
            viral_score = candidate.engagement_metrics.viral_score
            scores['viral_potential'] = viral_score
            
            # Calculate weighted overall score
            overall_score = sum(
                scores[criterion] * weight
                for criterion, weight in criteria.items()
            )
            
            candidate.overall_score = overall_score
            
            # Calculate confidence
            confidence_factors = [
                candidate.engagement_metrics.confidence_scores.get('viral_score', 0.5),
                len(candidate.hooks) / 3.0,  # More hooks = more confidence
                len(candidate.pattern_matches) / 3.0,  # More patterns = more confidence
                0.7 if candidate.story_arc_segment else 0.5
            ]
            candidate.confidence = min(1.0, np.mean(confidence_factors))
            
            # Add optimization suggestions
            candidate.optimization_suggestions = self.engagement_predictor.get_optimization_suggestions(
                candidate.engagement_metrics, platform or 'general'
            )
            
            # Add metadata
            candidate.metadata = {
                'scores': scores,
                'platform_optimization': platform,
                'generation_strategy': self._determine_generation_strategy(candidate)
            }
            
        # Sort by overall score
        candidates.sort(key=lambda x: x.overall_score, reverse=True)
        
        return candidates
        
    def _determine_generation_strategy(self, candidate: ClipCandidate) -> str:
        """Determine which strategy generated this candidate."""
        if candidate.hooks and max(hook.impact_score for hook in candidate.hooks) > 0.8:
            return 'hook_based'
        elif candidate.emotion_peaks and len(candidate.emotion_peaks) > 2:
            return 'emotion_based'
        elif candidate.pattern_matches and len(candidate.pattern_matches) > 1:
            return 'pattern_based'
        else:
            return 'story_based'
            
    def _select_best_clips(self, candidates: List[ClipCandidate],
                         platform: Optional[str]) -> List[ClipCandidate]:
        """Select the final best clips from candidates."""
        selected = []
        
        # Always include top candidate if score is good enough
        if candidates and candidates[0].overall_score > 0.6:
            selected.append(candidates[0])
            
        # Add more clips based on diversity and quality
        for candidate in candidates[1:]:
            if len(selected) >= self.max_clips_per_video:
                break
                
            # Check quality threshold
            if candidate.overall_score < 0.5:
                continue
                
            # Check for diversity (different strategies, time ranges)
            is_diverse = True
            for existing in selected:
                # Check time overlap
                if abs(candidate.start_time - existing.start_time) < 10.0:
                    is_diverse = False
                    break
                    
                # Check strategy diversity
                if (candidate.metadata.get('generation_strategy') == 
                    existing.metadata.get('generation_strategy')):
                    is_diverse = False
                    break
                    
            if is_diverse:
                selected.append(candidate)
                
        return selected
        
    def _update_learning_models(self, video_features: Dict[str, np.ndarray],
                               selected_clips: List[ClipCandidate],
                               platform: Optional[str]) -> Dict[str, Any]:
        """Update learning models with selection results."""
        learning_results = {}
        
        for clip in selected_clips:
            # Prepare clip features for learning
            clip_features = {
                'visual_features': video_features.get('visual_features', np.array([])),
                'audio_features': video_features.get('audio_features', np.array([])),
                'pattern_features': np.array([len(clip.pattern_matches)]),
                'engagement_features': np.array([
                    clip.engagement_metrics.viral_score,
                    clip.engagement_metrics.completion_rate,
                    clip.engagement_metrics.share_rate
                ])
            }
            
            # Simulate performance metrics (in production, these would come from actual performance)
            performance_metrics = {
                'viral_score': clip.engagement_metrics.viral_score,
                'engagement_rate': clip.engagement_metrics.like_rate,
                'completion_rate': clip.engagement_metrics.completion_rate,
                'platform': platform or 'general'
            }
            
            # Update cross-content learner
            learning_result = self.cross_content_learner.learn_from_content(
                clip_features, performance_metrics
            )
            
            learning_results[f'clip_{clip.start_time:.1f}'] = learning_result
            
        return learning_results
        
    def _generate_analysis_summary(self, analysis_results: Dict[str, Any],
                                 selected_clips: List[ClipCandidate]) -> Dict[str, Any]:
        """Generate summary of analysis results."""
        return {
            'total_hooks_found': len(analysis_results['hooks']),
            'high_impact_hooks': len([h for h in analysis_results['hooks'] if h.impact_score > 0.7]),
            'emotion_peaks': len(analysis_results['emotion_peaks']),
            'story_arc_type': analysis_results['story_arc'].arc_type.value,
            'pattern_matches': len(analysis_results['pattern_matches']),
            'clips_selected': len(selected_clips),
            'average_clip_score': np.mean([c.overall_score for c in selected_clips]) if selected_clips else 0,
            'best_clip_score': max([c.overall_score for c in selected_clips]) if selected_clips else 0,
            'strategies_used': list(set(
                c.metadata.get('generation_strategy', 'unknown') 
                for c in selected_clips
            ))
        }
        
    def _calculate_overall_confidence(self, selected_clips: List[ClipCandidate]) -> float:
        """Calculate overall confidence in selection."""
        if not selected_clips:
            return 0.0
            
        confidence_factors = [
            np.mean([clip.confidence for clip in selected_clips]),
            min(1.0, len(selected_clips) / 3),  # Having multiple good clips
            np.mean([clip.overall_score for clip in selected_clips])
        ]
        
        return float(np.mean(confidence_factors))
        
    def export_selection_data(self, result: ClipSelectionResult, output_path: str):
        """Export selection results to JSON file."""
        export_data = {
            'processing_time': result.processing_time,
            'confidence_score': result.confidence_score,
            'analysis_summary': result.analysis_summary,
            'cross_content_insights': result.cross_content_insights,
            'selected_clips': []
        }
        
        for clip in result.selected_clips:
            export_data['selected_clips'].append({
                'start_time': clip.start_time,
                'end_time': clip.end_time,
                'duration': clip.duration,
                'overall_score': clip.overall_score,
                'confidence': clip.confidence,
                'engagement_predictions': {
                    'viral_score': clip.engagement_metrics.viral_score,
                    'completion_rate': clip.engagement_metrics.completion_rate,
                    'like_rate': clip.engagement_metrics.like_rate,
                    'share_rate': clip.engagement_metrics.share_rate
                },
                'optimization_suggestions': clip.optimization_suggestions,
                'metadata': clip.metadata
            })
            
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
            
        self.logger.info(f"Selection data exported to {output_path}")