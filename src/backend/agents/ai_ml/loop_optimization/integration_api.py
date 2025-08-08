"""
Loop Optimization Integration APIs for Phase 5 Multi-Modal Understanding

Provides comprehensive APIs for integrating loop optimization with multi-modal content analysis.
Designed for Claude #3 (Phase 5) to leverage loop detection in multi-modal understanding systems.

Author: Claude #2 - Phase 4 High-Value Features
Date: 2025-07-22
"""

from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import json
import logging
import numpy as np
import sys

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

try:
    from agents.ai_ml.loop_optimization.loop_detection_engine import (
        LoopDetectionEngine, LoopOptimizationAPI, LoopPoint
    )
except ImportError as e:
    logging.warning(f"Could not import loop detection engine: {e}")
    LoopDetectionEngine = None
    LoopOptimizationAPI = None
    LoopPoint = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class MultiModalLoopContext:
    """
    Enhanced loop context for multi-modal understanding
    Combines loop detection with visual, audio, and text analysis
    """
    loop_point: Dict  # LoopPoint data
    visual_features: Optional[Dict] = None  # Visual features from frames
    audio_features: Optional[Dict] = None   # Audio features and analysis
    text_context: Optional[Dict] = None     # Transcription and text analysis
    semantic_similarity: Optional[float] = None  # Cross-modal semantic similarity
    engagement_prediction: Optional[float] = None  # Predicted engagement score
    platform_optimization: Optional[Dict] = None   # Platform-specific optimizations
    
    def to_dict(self) -> Dict:
        """Convert to dictionary format"""
        return asdict(self)

class LoopMultiModalAPI:
    """
    Main API interface for multi-modal loop optimization
    Designed for integration with Phase 5 multi-modal understanding systems
    """
    
    def __init__(self):
        """Initialize multi-modal loop API"""
        # Initialize loop detection engine
        if LoopDetectionEngine and LoopOptimizationAPI:
            self.loop_engine = LoopDetectionEngine()
            self.loop_api = LoopOptimizationAPI()
            self.available = True
        else:
            self.loop_engine = None
            self.loop_api = None
            self.available = False
            logger.warning("Loop detection engines not available")
        
        logger.info(f"Loop Multi-Modal API initialized (available: {self.available})")
    
    def analyze_content_with_multimodal_context(self, 
                                              content_path: str,
                                              visual_context: Optional[Dict] = None,
                                              audio_context: Optional[Dict] = None,
                                              text_context: Optional[Dict] = None) -> List[MultiModalLoopContext]:
        """
        Analyze content with multi-modal context enhancement
        
        Args:
            content_path: Path to video/audio file
            visual_context: Visual analysis context (from computer vision models)
            audio_context: Audio analysis context (from audio intelligence systems)
            text_context: Text analysis context (from transcription/NLP)
            
        Returns:
            List of enhanced loop contexts with multi-modal information
        """
        if not self.available:
            logger.error("Loop detection not available")
            return []
        
        try:
            # Get basic loop analysis
            base_analysis = self.loop_api.analyze_content_for_loops(
                audio_path=content_path,
                video_path=content_path if self._is_video_file(content_path) else None
            )
            
            loop_points = base_analysis.get('loop_points', [])
            enhanced_loops = []
            
            for loop_point in loop_points:
                # Create enhanced context
                enhanced_context = MultiModalLoopContext(
                    loop_point=loop_point,
                    visual_features=self._extract_visual_features(content_path, loop_point, visual_context),
                    audio_features=self._extract_audio_features(content_path, loop_point, audio_context),
                    text_context=self._extract_text_context(loop_point, text_context),
                    semantic_similarity=self._calculate_semantic_similarity(loop_point, visual_context, text_context),
                    engagement_prediction=self._predict_engagement(loop_point, visual_context, audio_context, text_context),
                    platform_optimization=self._get_platform_optimization(loop_point)
                )
                
                enhanced_loops.append(enhanced_context)
            
            logger.info(f"Enhanced {len(enhanced_loops)} loop points with multi-modal context")
            return enhanced_loops
            
        except Exception as e:
            logger.error(f"Error in multi-modal loop analysis: {e}")
            return []
    
    def get_cross_modal_similarity_scores(self, 
                                        loop_contexts: List[MultiModalLoopContext]) -> Dict[str, List[float]]:
        """
        Calculate cross-modal similarity scores for loop contexts
        
        Args:
            loop_contexts: List of enhanced loop contexts
            
        Returns:
            Dictionary containing various similarity scores
        """
        similarity_scores = {
            'audio_visual': [],
            'audio_text': [],
            'visual_text': [],
            'temporal_consistency': [],
            'semantic_coherence': []
        }
        
        for context in loop_contexts:
            # Audio-Visual similarity
            av_sim = self._calculate_audio_visual_similarity(
                context.audio_features, context.visual_features
            )
            similarity_scores['audio_visual'].append(av_sim)
            
            # Audio-Text similarity  
            at_sim = self._calculate_audio_text_similarity(
                context.audio_features, context.text_context
            )
            similarity_scores['audio_text'].append(at_sim)
            
            # Visual-Text similarity
            vt_sim = self._calculate_visual_text_similarity(
                context.visual_features, context.text_context
            )
            similarity_scores['visual_text'].append(vt_sim)
            
            # Temporal consistency
            temp_con = self._calculate_temporal_consistency(context)
            similarity_scores['temporal_consistency'].append(temp_con)
            
            # Semantic coherence
            sem_coh = context.semantic_similarity or 0.5
            similarity_scores['semantic_coherence'].append(sem_coh)
        
        return similarity_scores
    
    def optimize_loops_for_multimodal_content(self, 
                                            loop_contexts: List[MultiModalLoopContext],
                                            target_platforms: List[str],
                                            content_type: str = 'general') -> List[Dict]:
        """
        Optimize loops specifically for multi-modal content understanding
        
        Args:
            loop_contexts: Enhanced loop contexts
            target_platforms: Target social media platforms
            content_type: Type of content ('educational', 'entertainment', 'music', 'general')
            
        Returns:
            List of optimized loop recommendations
        """
        optimized_recommendations = []
        
        for context in loop_contexts:
            loop_rec = {
                'loop_data': context.loop_point,
                'multi_modal_score': self._calculate_multimodal_score(context),
                'platform_rankings': {},
                'optimization_suggestions': [],
                'cross_modal_insights': self._generate_cross_modal_insights(context),
                'content_type_optimization': self._get_content_type_optimization(context, content_type)
            }
            
            # Calculate platform-specific rankings with multi-modal context
            for platform in target_platforms:
                platform_score = self._calculate_platform_multimodal_score(context, platform)
                loop_rec['platform_rankings'][platform] = platform_score
                
                # Generate platform-specific suggestions
                suggestions = self._generate_platform_suggestions(context, platform, content_type)
                loop_rec['optimization_suggestions'].extend(suggestions)
            
            optimized_recommendations.append(loop_rec)
        
        # Sort by multi-modal score
        optimized_recommendations.sort(key=lambda x: x['multi_modal_score'], reverse=True)
        
        return optimized_recommendations
    
    def generate_loop_aware_content_features(self, 
                                           content_path: str,
                                           loop_contexts: List[MultiModalLoopContext]) -> Dict[str, Any]:
        """
        Generate content features that are aware of optimal loop points
        For use by downstream multi-modal understanding systems
        
        Args:
            content_path: Path to content file
            loop_contexts: Enhanced loop contexts
            
        Returns:
            Dictionary of loop-aware content features
        """
        features = {
            'content_path': content_path,
            'total_loops_detected': len(loop_contexts),
            'loop_quality_distribution': self._get_quality_distribution(loop_contexts),
            'temporal_loop_density': self._calculate_temporal_density(loop_contexts),
            'cross_modal_coherence_scores': self.get_cross_modal_similarity_scores(loop_contexts),
            'optimal_segmentation_points': self._get_optimal_segmentation_points(loop_contexts),
            'platform_readiness_scores': self._calculate_platform_readiness(loop_contexts),
            'content_engagement_indicators': self._extract_engagement_indicators(loop_contexts),
            'loop_transition_analysis': self._analyze_loop_transitions(loop_contexts)
        }
        
        return features
    
    def create_loop_embeddings(self, 
                             loop_contexts: List[MultiModalLoopContext],
                             embedding_dimensions: int = 256) -> np.ndarray:
        """
        Create embeddings for loop points that can be used by vector databases
        
        Args:
            loop_contexts: Enhanced loop contexts  
            embedding_dimensions: Number of embedding dimensions
            
        Returns:
            Numpy array of loop embeddings
        """
        if not loop_contexts:
            return np.array([])
        
        embeddings = []
        
        for context in loop_contexts:
            # Create feature vector from loop context
            feature_vector = self._create_loop_feature_vector(context, embedding_dimensions)
            embeddings.append(feature_vector)
        
        return np.array(embeddings)
    
    # Helper methods for multi-modal analysis
    def _is_video_file(self, file_path: str) -> bool:
        """Check if file is a video file"""
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv'}
        return Path(file_path).suffix.lower() in video_extensions
    
    def _extract_visual_features(self, 
                               content_path: str, 
                               loop_point: Dict, 
                               visual_context: Optional[Dict]) -> Optional[Dict]:
        """Extract visual features for loop point"""
        if not visual_context:
            return None
        
        # Extract features relevant to loop timing
        start_time = loop_point.get('start_time', 0)
        end_time = loop_point.get('end_time', 0)
        
        visual_features = {
            'start_time': start_time,
            'end_time': end_time,
            'visual_similarity_score': loop_point.get('visual_similarity_score', 0.5),
            'scene_consistency': visual_context.get('scene_consistency', 0.5),
            'object_continuity': visual_context.get('object_continuity', 0.5),
            'color_harmony': visual_context.get('color_harmony', 0.5),
            'motion_coherence': visual_context.get('motion_coherence', 0.5),
            'frame_quality_scores': visual_context.get('frame_quality_scores', [])
        }
        
        return visual_features
    
    def _extract_audio_features(self, 
                              content_path: str, 
                              loop_point: Dict, 
                              audio_context: Optional[Dict]) -> Optional[Dict]:
        """Extract audio features for loop point"""
        audio_features = {
            'beat_sync_score': loop_point.get('beat_sync_score', 0),
            'audio_transition_score': loop_point.get('audio_transition_score', 0),
            'crossfade_duration': loop_point.get('crossfade_duration', 0.2),
            'tempo_consistency': audio_context.get('tempo_consistency', 0.5) if audio_context else 0.5,
            'harmonic_stability': audio_context.get('harmonic_stability', 0.5) if audio_context else 0.5,
            'dynamic_range': audio_context.get('dynamic_range', 0.5) if audio_context else 0.5,
            'spectral_centroid_consistency': audio_context.get('spectral_consistency', 0.5) if audio_context else 0.5
        }
        
        return audio_features
    
    def _extract_text_context(self, 
                            loop_point: Dict, 
                            text_context: Optional[Dict]) -> Optional[Dict]:
        """Extract text context for loop point"""
        if not text_context:
            return None
        
        start_time = loop_point.get('start_time', 0)
        end_time = loop_point.get('end_time', 0)
        
        # Extract text relevant to loop timing
        loop_text_context = {
            'start_time': start_time,
            'end_time': end_time,
            'text_segments': [],
            'semantic_continuity': 0.5,
            'emotional_consistency': 0.5,
            'topic_coherence': 0.5
        }
        
        # Extract text segments within loop timeframe
        if 'transcription_segments' in text_context:
            for segment in text_context['transcription_segments']:
                seg_start = segment.get('start', 0)
                seg_end = segment.get('end', 0)
                
                if seg_start >= start_time and seg_end <= end_time:
                    loop_text_context['text_segments'].append(segment)
        
        return loop_text_context
    
    def _calculate_semantic_similarity(self, 
                                     loop_point: Dict, 
                                     visual_context: Optional[Dict], 
                                     text_context: Optional[Dict]) -> float:
        """Calculate semantic similarity across modalities"""
        # Placeholder implementation - would use actual embeddings in practice
        base_score = loop_point.get('overall_quality_score', 0.5)
        
        visual_bonus = 0.1 if visual_context and visual_context.get('scene_consistency', 0) > 0.7 else 0
        text_bonus = 0.1 if text_context and text_context.get('topic_coherence', 0) > 0.7 else 0
        
        return min(1.0, base_score + visual_bonus + text_bonus)
    
    def _predict_engagement(self, 
                          loop_point: Dict, 
                          visual_context: Optional[Dict], 
                          audio_context: Optional[Dict], 
                          text_context: Optional[Dict]) -> float:
        """Predict engagement score for loop"""
        # Multi-modal engagement prediction
        base_engagement = loop_point.get('overall_quality_score', 0.5)
        
        # Visual engagement factors
        visual_factor = 1.0
        if visual_context:
            visual_factor = (
                visual_context.get('scene_consistency', 0.5) * 0.3 +
                visual_context.get('motion_coherence', 0.5) * 0.4 +
                visual_context.get('color_harmony', 0.5) * 0.3
            )
        
        # Audio engagement factors  
        audio_factor = 1.0
        if audio_context:
            audio_factor = (
                audio_context.get('tempo_consistency', 0.5) * 0.4 +
                audio_context.get('harmonic_stability', 0.5) * 0.3 +
                audio_context.get('dynamic_range', 0.5) * 0.3
            )
        
        # Text engagement factors
        text_factor = 1.0
        if text_context:
            text_factor = (
                text_context.get('semantic_continuity', 0.5) * 0.4 +
                text_context.get('emotional_consistency', 0.5) * 0.6
            )
        
        # Combined engagement score
        engagement_score = (
            base_engagement * 0.4 +
            visual_factor * 0.25 +
            audio_factor * 0.25 +
            text_factor * 0.1
        )
        
        return min(1.0, engagement_score)
    
    def _get_platform_optimization(self, loop_point: Dict) -> Dict:
        """Get platform-specific optimization recommendations"""
        return loop_point.get('platform_compatibility', {})
    
    def _calculate_audio_visual_similarity(self, 
                                         audio_features: Optional[Dict], 
                                         visual_features: Optional[Dict]) -> float:
        """Calculate audio-visual similarity"""
        if not audio_features or not visual_features:
            return 0.5
        
        # Combine beat sync with visual motion coherence
        beat_score = audio_features.get('beat_sync_score', 0.5)
        motion_score = visual_features.get('motion_coherence', 0.5)
        
        return (beat_score + motion_score) / 2
    
    def _calculate_audio_text_similarity(self, 
                                       audio_features: Optional[Dict], 
                                       text_context: Optional[Dict]) -> float:
        """Calculate audio-text similarity"""
        if not audio_features or not text_context:
            return 0.5
        
        # Placeholder - would use actual semantic analysis
        return 0.6
    
    def _calculate_visual_text_similarity(self, 
                                        visual_features: Optional[Dict], 
                                        text_context: Optional[Dict]) -> float:
        """Calculate visual-text similarity"""
        if not visual_features or not text_context:
            return 0.5
        
        # Placeholder - would use actual visual-semantic matching
        return 0.6
    
    def _calculate_temporal_consistency(self, context: MultiModalLoopContext) -> float:
        """Calculate temporal consistency across modalities"""
        # Analyze how well different modalities align temporally
        consistency_scores = []
        
        if context.audio_features:
            consistency_scores.append(context.audio_features.get('tempo_consistency', 0.5))
        
        if context.visual_features:
            consistency_scores.append(context.visual_features.get('scene_consistency', 0.5))
        
        if context.text_context:
            consistency_scores.append(context.text_context.get('semantic_continuity', 0.5))
        
        return sum(consistency_scores) / len(consistency_scores) if consistency_scores else 0.5
    
    def _calculate_multimodal_score(self, context: MultiModalLoopContext) -> float:
        """Calculate overall multi-modal quality score"""
        base_score = context.loop_point.get('overall_quality_score', 0.5)
        
        modality_scores = []
        if context.visual_features:
            visual_score = context.visual_features.get('visual_similarity_score', 0.5)
            modality_scores.append(visual_score)
        
        if context.audio_features:
            audio_score = (context.audio_features.get('beat_sync_score', 0.5) + 
                          context.audio_features.get('audio_transition_score', 0.5)) / 2
            modality_scores.append(audio_score)
        
        if context.semantic_similarity:
            modality_scores.append(context.semantic_similarity)
        
        if context.engagement_prediction:
            modality_scores.append(context.engagement_prediction)
        
        if modality_scores:
            multimodal_bonus = sum(modality_scores) / len(modality_scores)
            return (base_score * 0.6 + multimodal_bonus * 0.4)
        
        return base_score
    
    def _calculate_platform_multimodal_score(self, 
                                           context: MultiModalLoopContext, 
                                           platform: str) -> float:
        """Calculate platform-specific multi-modal score"""
        base_platform_score = context.platform_optimization.get(platform, 0.5)
        multimodal_score = self._calculate_multimodal_score(context)
        
        # Platform-specific multi-modal weighting
        platform_weights = {
            'tiktok': {'visual': 0.4, 'audio': 0.35, 'engagement': 0.25},
            'youtube_shorts': {'visual': 0.35, 'audio': 0.3, 'engagement': 0.35},
            'instagram_reels': {'visual': 0.45, 'audio': 0.3, 'engagement': 0.25}
        }
        
        weights = platform_weights.get(platform, {'visual': 0.33, 'audio': 0.33, 'engagement': 0.34})
        
        platform_multimodal_score = (
            base_platform_score * 0.5 +
            multimodal_score * 0.5
        )
        
        return platform_multimodal_score
    
    def _generate_cross_modal_insights(self, context: MultiModalLoopContext) -> List[str]:
        """Generate insights about cross-modal relationships"""
        insights = []
        
        if context.audio_features and context.visual_features:
            beat_sync = context.audio_features.get('beat_sync_score', 0)
            motion_coherence = context.visual_features.get('motion_coherence', 0)
            
            if beat_sync > 0.8 and motion_coherence > 0.8:
                insights.append("Strong audio-visual synchronization detected - excellent for loop performance")
            elif abs(beat_sync - motion_coherence) > 0.3:
                insights.append("Audio and visual elements are misaligned - consider sync optimization")
        
        if context.text_context and len(context.text_context.get('text_segments', [])) > 0:
            insights.append("Text content present in loop - consider caption synchronization")
        
        if context.engagement_prediction and context.engagement_prediction > 0.8:
            insights.append("High engagement prediction - prioritize this loop for platform optimization")
        
        return insights
    
    def _generate_platform_suggestions(self, 
                                     context: MultiModalLoopContext, 
                                     platform: str, 
                                     content_type: str) -> List[str]:
        """Generate platform-specific optimization suggestions"""
        suggestions = []
        
        # Platform-specific suggestions based on multi-modal context
        if platform == 'tiktok':
            if context.audio_features and context.audio_features.get('beat_sync_score', 0) < 0.7:
                suggestions.append("Improve beat synchronization for TikTok's algorithm preferences")
            
            if context.visual_features and context.visual_features.get('motion_coherence', 0) > 0.8:
                suggestions.append("Strong visual motion detected - optimal for TikTok engagement")
        
        elif platform == 'youtube_shorts':
            if context.engagement_prediction and context.engagement_prediction > 0.8:
                suggestions.append("High engagement potential - suitable for YouTube Shorts feature")
            
            if context.text_context:
                suggestions.append("Consider adding captions for YouTube Shorts accessibility")
        
        elif platform == 'instagram_reels':
            if context.visual_features and context.visual_features.get('color_harmony', 0) > 0.8:
                suggestions.append("Excellent visual aesthetics for Instagram Reels")
        
        return suggestions
    
    def _get_content_type_optimization(self, 
                                     context: MultiModalLoopContext, 
                                     content_type: str) -> Dict:
        """Get content-type specific optimization recommendations"""
        optimization = {
            'content_type': content_type,
            'recommendations': [],
            'weight_adjustments': {}
        }
        
        if content_type == 'educational':
            optimization['recommendations'].append("Ensure clear audio transitions for educational content comprehension")
            optimization['weight_adjustments'] = {'audio': 0.4, 'text': 0.4, 'visual': 0.2}
        
        elif content_type == 'entertainment':
            optimization['recommendations'].append("Prioritize visual and audio synchronization for entertainment value")
            optimization['weight_adjustments'] = {'visual': 0.4, 'audio': 0.4, 'engagement': 0.2}
        
        elif content_type == 'music':
            optimization['recommendations'].append("Beat synchronization is critical for music content loops")
            optimization['weight_adjustments'] = {'audio': 0.6, 'visual': 0.3, 'temporal': 0.1}
        
        return optimization
    
    def _get_quality_distribution(self, loop_contexts: List[MultiModalLoopContext]) -> Dict:
        """Get quality score distribution statistics"""
        if not loop_contexts:
            return {}
        
        scores = [ctx.loop_point.get('overall_quality_score', 0) for ctx in loop_contexts]
        
        return {
            'mean': np.mean(scores),
            'std': np.std(scores),
            'min': np.min(scores),
            'max': np.max(scores),
            'median': np.median(scores)
        }
    
    def _calculate_temporal_density(self, loop_contexts: List[MultiModalLoopContext]) -> float:
        """Calculate temporal density of loop points"""
        if not loop_contexts:
            return 0.0
        
        # Calculate loops per minute
        total_duration = max(ctx.loop_point.get('end_time', 0) for ctx in loop_contexts)
        if total_duration == 0:
            return 0.0
        
        return len(loop_contexts) / (total_duration / 60.0)
    
    def _get_optimal_segmentation_points(self, loop_contexts: List[MultiModalLoopContext]) -> List[Dict]:
        """Get optimal segmentation points based on loop analysis"""
        segmentation_points = []
        
        for ctx in loop_contexts:
            if ctx.loop_point.get('overall_quality_score', 0) > 0.7:
                segmentation_points.append({
                    'time': ctx.loop_point.get('start_time', 0),
                    'type': 'loop_start',
                    'confidence': ctx.loop_point.get('overall_quality_score', 0),
                    'multimodal_score': self._calculate_multimodal_score(ctx)
                })
        
        return segmentation_points
    
    def _calculate_platform_readiness(self, loop_contexts: List[MultiModalLoopContext]) -> Dict[str, float]:
        """Calculate readiness scores for different platforms"""
        platforms = ['tiktok', 'youtube_shorts', 'instagram_reels']
        readiness_scores = {}
        
        for platform in platforms:
            platform_scores = []
            for ctx in loop_contexts:
                platform_score = self._calculate_platform_multimodal_score(ctx, platform)
                platform_scores.append(platform_score)
            
            readiness_scores[platform] = np.mean(platform_scores) if platform_scores else 0.0
        
        return readiness_scores
    
    def _extract_engagement_indicators(self, loop_contexts: List[MultiModalLoopContext]) -> Dict:
        """Extract engagement indicators from loop analysis"""
        indicators = {
            'high_quality_loops': 0,
            'beat_synchronized_loops': 0,
            'visually_coherent_loops': 0,
            'multi_modal_optimized_loops': 0,
            'average_engagement_prediction': 0.0
        }
        
        engagement_predictions = []
        
        for ctx in loop_contexts:
            if ctx.loop_point.get('overall_quality_score', 0) > 0.8:
                indicators['high_quality_loops'] += 1
            
            if ctx.audio_features and ctx.audio_features.get('beat_sync_score', 0) > 0.8:
                indicators['beat_synchronized_loops'] += 1
            
            if ctx.visual_features and ctx.visual_features.get('visual_similarity_score', 0) > 0.8:
                indicators['visually_coherent_loops'] += 1
            
            if self._calculate_multimodal_score(ctx) > 0.8:
                indicators['multi_modal_optimized_loops'] += 1
            
            if ctx.engagement_prediction:
                engagement_predictions.append(ctx.engagement_prediction)
        
        if engagement_predictions:
            indicators['average_engagement_prediction'] = np.mean(engagement_predictions)
        
        return indicators
    
    def _analyze_loop_transitions(self, loop_contexts: List[MultiModalLoopContext]) -> Dict:
        """Analyze quality of loop transitions"""
        transition_analysis = {
            'smooth_transitions': 0,
            'crossfade_optimized': 0,
            'temporal_aligned': 0,
            'average_transition_quality': 0.0
        }
        
        transition_scores = []
        
        for ctx in loop_contexts:
            transition_score = ctx.audio_features.get('audio_transition_score', 0) if ctx.audio_features else 0
            transition_scores.append(transition_score)
            
            if transition_score > 0.8:
                transition_analysis['smooth_transitions'] += 1
            
            crossfade_duration = ctx.loop_point.get('crossfade_duration', 0)
            if 0.1 <= crossfade_duration <= 0.5:
                transition_analysis['crossfade_optimized'] += 1
            
            temporal_consistency = self._calculate_temporal_consistency(ctx)
            if temporal_consistency > 0.7:
                transition_analysis['temporal_aligned'] += 1
        
        if transition_scores:
            transition_analysis['average_transition_quality'] = np.mean(transition_scores)
        
        return transition_analysis
    
    def _create_loop_feature_vector(self, 
                                  context: MultiModalLoopContext, 
                                  dimensions: int) -> np.ndarray:
        """Create feature vector for loop context"""
        # Create basic feature vector from loop context
        features = []
        
        # Basic loop metrics
        loop_point = context.loop_point
        features.extend([
            loop_point.get('start_time', 0) / 100.0,  # Normalize
            loop_point.get('end_time', 0) / 100.0,
            loop_point.get('duration', 0) / 60.0,
            loop_point.get('beat_sync_score', 0),
            loop_point.get('visual_similarity_score', 0),
            loop_point.get('audio_transition_score', 0),
            loop_point.get('overall_quality_score', 0)
        ])
        
        # Multi-modal features
        if context.visual_features:
            features.extend([
                context.visual_features.get('scene_consistency', 0.5),
                context.visual_features.get('motion_coherence', 0.5),
                context.visual_features.get('color_harmony', 0.5)
            ])
        else:
            features.extend([0.5, 0.5, 0.5])
        
        if context.audio_features:
            features.extend([
                context.audio_features.get('tempo_consistency', 0.5),
                context.audio_features.get('harmonic_stability', 0.5),
                context.audio_features.get('dynamic_range', 0.5)
            ])
        else:
            features.extend([0.5, 0.5, 0.5])
        
        # Additional context features
        features.extend([
            context.semantic_similarity or 0.5,
            context.engagement_prediction or 0.5,
            self._calculate_multimodal_score(context)
        ])
        
        # Pad or truncate to desired dimensions
        if len(features) < dimensions:
            features.extend([0.0] * (dimensions - len(features)))
        else:
            features = features[:dimensions]
        
        return np.array(features, dtype=np.float32)


# Export the main API for Phase 5 integration
def create_multimodal_loop_api() -> LoopMultiModalAPI:
    """
    Factory function to create multi-modal loop API
    For use by Phase 5 multi-modal understanding systems
    """
    return LoopMultiModalAPI()


if __name__ == "__main__":
    # Example usage and testing
    print("Loop Multi-Modal API for Phase 5 Integration")
    print("=" * 50)
    
    # Create API instance
    api = create_multimodal_loop_api()
    print(f"API available: {api.available}")
    
    if api.available:
        print("\nAvailable methods for Phase 5:")
        print("- analyze_content_with_multimodal_context()")
        print("- get_cross_modal_similarity_scores()")
        print("- optimize_loops_for_multimodal_content()")
        print("- generate_loop_aware_content_features()")
        print("- create_loop_embeddings()")
        
        print("\nReady for Phase 5 multi-modal understanding integration!")
    else:
        print("Loop detection engines not available - install dependencies to enable functionality")