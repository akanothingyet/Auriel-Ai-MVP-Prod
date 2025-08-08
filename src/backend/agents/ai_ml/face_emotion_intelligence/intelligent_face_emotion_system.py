"""
Intelligent Face & Emotion Analysis System

Main orchestrator that combines all face and emotion intelligence components
to provide comprehensive analysis and learning capabilities.
"""

import numpy as np
import torch
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import json
from pathlib import Path

from ..core.base_model import BaseModel
from ..features.emotion_detector import EmotionDetector
from ..patterns.pattern_database import PatternDatabase
from ...video_processing.ai.analyzer import VideoAnalyzer

from .emotion_engagement_mapper import EmotionEngagementMapper
from .peak_emotion_analyzer import PeakEmotionAnalyzer
from .emotional_arc_tracker import EmotionalArcTracker
from .face_quality_learner import FaceQualityLearner
from .performance_correlator import EmotionPerformanceCorrelator


logger = logging.getLogger(__name__)


@dataclass
class FaceEmotionAnalysisResult:
    """Complete face and emotion analysis result"""
    timestamp: datetime
    video_id: str
    platform: str
    content_type: str
    
    # Core metrics
    emotion_engagement_score: float
    face_quality_score: float
    viral_potential: float
    
    # Detailed analysis
    emotion_peaks: List[Dict[str, Any]]
    emotional_arc: Dict[str, Any]
    face_quality_analysis: Dict[str, Any]
    performance_correlation: Dict[str, Any]
    
    # Recommendations
    optimization_suggestions: List[str]
    key_insights: List[str]
    platform_specific_advice: List[str]
    
    # Learning data
    success_patterns_matched: List[Dict[str, Any]]
    improvement_areas: List[Dict[str, Any]]


class IntelligentFaceEmotionSystem(BaseModel):
    """Main system for intelligent face and emotion analysis"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Initialize all components
        self.emotion_detector = EmotionDetector(config)
        self.engagement_mapper = EmotionEngagementMapper(config)
        self.peak_analyzer = PeakEmotionAnalyzer(config)
        self.arc_tracker = EmotionalArcTracker(config)
        self.face_quality_learner = FaceQualityLearner(config)
        self.performance_correlator = EmotionPerformanceCorrelator(config)
        
        # Video analyzer for face detection
        self.video_analyzer = VideoAnalyzer()
        
        # Pattern database
        self.pattern_db = PatternDatabase()
        
        # System configuration
        self.config = config or {}
        self.min_face_confidence = self.config.get('min_face_confidence', 0.5)
        self.emotion_accuracy_target = 0.9  # 90% accuracy target
        
        # Performance tracking
        self.analysis_history: List[FaceEmotionAnalysisResult] = []
        self.performance_metrics = {
            'emotion_accuracy': [],
            'prediction_accuracy': [],
            'processing_times': []
        }
        
        # Platform optimization settings
        self.platform_settings = {
            'tiktok': {
                'priority_emotions': ['surprise', 'joy', 'excitement'],
                'optimal_arc': 'shock_and_awe',
                'face_size_preference': 'large',
                'quality_threshold': 0.7
            },
            'youtube': {
                'priority_emotions': ['trust', 'anticipation', 'satisfaction'],
                'optimal_arc': 'hero_journey',
                'face_size_preference': 'medium',
                'quality_threshold': 0.8
            },
            'instagram': {
                'priority_emotions': ['joy', 'inspiration', 'aesthetic_pleasure'],
                'optimal_arc': 'circular',
                'face_size_preference': 'medium_large',
                'quality_threshold': 0.85
            }
        }
        
    def analyze_video(
        self,
        video_path: str,
        platform: str = 'default',
        content_type: str = 'general',
        performance_data: Optional[Dict[str, float]] = None
    ) -> FaceEmotionAnalysisResult:
        """Perform comprehensive face and emotion analysis on video"""
        
        try:
            start_time = datetime.now()
            video_id = Path(video_path).stem
            
            logger.info(f"Starting intelligent face & emotion analysis for {video_id}")
            
            # Extract faces and emotions from video
            face_emotion_data = self._extract_face_emotion_data(video_path)
            
            # Analyze emotion engagement
            engagement_analysis = self._analyze_emotion_engagement(
                face_emotion_data['emotions'],
                platform,
                content_type
            )
            
            # Analyze emotion peaks
            peak_analysis = self._analyze_emotion_peaks(
                face_emotion_data['emotions'],
                face_emotion_data['faces'],
                platform,
                content_type
            )
            
            # Track emotional arc
            arc_analysis = self._track_emotional_arc(
                face_emotion_data['emotions'],
                face_emotion_data['faces'],
                platform,
                content_type
            )
            
            # Analyze face quality
            quality_analysis = self._analyze_face_quality(
                face_emotion_data['faces'],
                platform,
                content_type
            )
            
            # Correlate with performance if available
            correlation_analysis = {}
            if performance_data:
                correlation_analysis = self._analyze_performance_correlation(
                    engagement_analysis,
                    quality_analysis,
                    performance_data,
                    platform,
                    content_type
                )
            
            # Calculate overall scores
            overall_scores = self._calculate_overall_scores(
                engagement_analysis,
                peak_analysis,
                arc_analysis,
                quality_analysis,
                correlation_analysis
            )
            
            # Generate insights and recommendations
            insights = self._generate_insights(
                engagement_analysis,
                peak_analysis,
                arc_analysis,
                quality_analysis,
                platform
            )
            
            recommendations = self._generate_recommendations(
                overall_scores,
                insights,
                platform,
                content_type
            )
            
            # Match success patterns
            success_patterns = self._match_success_patterns(
                face_emotion_data,
                overall_scores,
                platform
            )
            
            # Identify improvement areas
            improvement_areas = self._identify_improvements(
                overall_scores,
                quality_analysis,
                platform
            )
            
            # Create result
            result = FaceEmotionAnalysisResult(
                timestamp=datetime.now(),
                video_id=video_id,
                platform=platform,
                content_type=content_type,
                emotion_engagement_score=overall_scores['engagement'],
                face_quality_score=overall_scores['quality'],
                viral_potential=overall_scores['viral_potential'],
                emotion_peaks=peak_analysis.get('peaks', []),
                emotional_arc=arc_analysis,
                face_quality_analysis=quality_analysis,
                performance_correlation=correlation_analysis,
                optimization_suggestions=recommendations['optimizations'],
                key_insights=insights,
                platform_specific_advice=recommendations['platform_specific'],
                success_patterns_matched=success_patterns,
                improvement_areas=improvement_areas
            )
            
            # Store result for learning
            self.analysis_history.append(result)
            
            # Track performance
            processing_time = (datetime.now() - start_time).total_seconds()
            self.performance_metrics['processing_times'].append(processing_time)
            
            logger.info(f"Completed analysis in {processing_time:.2f}s - "
                       f"Viral potential: {result.viral_potential:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error in face emotion analysis: {str(e)}")
            raise
    
    def _extract_face_emotion_data(self, video_path: str) -> Dict[str, Any]:
        """Extract faces and emotions from video frames"""
        
        faces_timeline = []
        emotions_timeline = []
        
        # Process video frame by frame
        frame_count = 0
        for frame in self.video_analyzer.extract_frames(video_path, interval=0.5):  # Every 0.5 seconds
            # Detect faces
            faces = self.video_analyzer.detect_faces(frame)
            
            # Detect emotions for each face
            frame_emotions = {'timestamp': frame_count * 0.5, 'emotions': {}}
            frame_faces = []
            
            for face in faces:
                if face['confidence'] > self.min_face_confidence:
                    # Extract face region
                    bbox = face['bbox']
                    face_region = frame[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                    
                    # Detect emotions
                    emotions = self.emotion_detector.detect_emotions(
                        face_region,
                        return_all_emotions=True
                    )
                    
                    # Aggregate emotions
                    for emotion, score in emotions.items():
                        if emotion not in frame_emotions['emotions']:
                            frame_emotions['emotions'][emotion] = 0
                        frame_emotions['emotions'][emotion] = max(
                            frame_emotions['emotions'][emotion], score
                        )
                    
                    # Store face data
                    face_data = {
                        'bbox': bbox,
                        'confidence': face['confidence'],
                        'frame_width': frame.shape[1],
                        'frame_height': frame.shape[0],
                        'timestamp': frame_count * 0.5,
                        'emotions': emotions
                    }
                    
                    # Add face quality metrics
                    if hasattr(self.video_analyzer, 'estimate_face_quality'):
                        face_data.update(self.video_analyzer.estimate_face_quality(frame, bbox))
                    
                    frame_faces.append(face_data)
            
            emotions_timeline.append(frame_emotions)
            faces_timeline.append(frame_faces)
            frame_count += 1
        
        return {
            'emotions': emotions_timeline,
            'faces': faces_timeline,
            'frame_count': frame_count,
            'duration': frame_count * 0.5
        }
    
    def _analyze_emotion_engagement(
        self,
        emotions_timeline: List[Dict[str, Any]],
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Analyze emotion engagement throughout video"""
        
        engagement_scores = []
        recommendations = []
        
        for emotion_frame in emotions_timeline:
            if emotion_frame['emotions']:
                # Get engagement mapping
                engagement = self.engagement_mapper.map_emotion_to_engagement(
                    emotion_frame['emotions'],
                    platform,
                    content_type
                )
                
                engagement_scores.append(engagement['engagement_score'])
                recommendations.extend(engagement.get('recommendations', []))
        
        return {
            'average_engagement': np.mean(engagement_scores) if engagement_scores else 0.0,
            'peak_engagement': max(engagement_scores) if engagement_scores else 0.0,
            'engagement_variance': np.std(engagement_scores) if engagement_scores else 0.0,
            'recommendations': list(set(recommendations))[:5]  # Top 5 unique
        }
    
    def _analyze_emotion_peaks(
        self,
        emotions_timeline: List[Dict[str, Any]],
        faces_timeline: List[List[Dict[str, Any]]],
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Analyze emotion peaks in video"""
        
        # Prepare face data for each timestamp
        face_data_by_time = {}
        for i, faces in enumerate(faces_timeline):
            if faces:
                # Use best quality face for each timestamp
                best_face = max(faces, key=lambda f: f.get('confidence', 0))
                face_data_by_time[i] = best_face
        
        # Analyze peaks
        peak_analysis = self.peak_analyzer.analyze_emotion_peaks(
            emotions_timeline,
            list(face_data_by_time.values()),
            platform,
            content_type
        )
        
        return peak_analysis
    
    def _track_emotional_arc(
        self,
        emotions_timeline: List[Dict[str, Any]],
        faces_timeline: List[List[Dict[str, Any]]],
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Track emotional arc through video"""
        
        arc_analysis = self.arc_tracker.track_emotional_arc(
            emotions_timeline,
            faces_timeline,
            platform,
            content_type
        )
        
        return arc_analysis
    
    def _analyze_face_quality(
        self,
        faces_timeline: List[List[Dict[str, Any]]],
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Analyze face quality throughout video"""
        
        quality_scores = []
        all_suggestions = []
        
        for faces in faces_timeline:
            for face in faces:
                quality_analysis = self.face_quality_learner.analyze_face_quality(
                    face,
                    None,  # No frame data for now
                    platform,
                    content_type
                )
                
                quality_scores.append(quality_analysis['overall_quality'])
                all_suggestions.extend(quality_analysis.get('suggestions', []))
        
        return {
            'average_quality': np.mean(quality_scores) if quality_scores else 0.0,
            'min_quality': min(quality_scores) if quality_scores else 0.0,
            'quality_consistency': 1.0 - np.std(quality_scores) if quality_scores else 0.0,
            'suggestions': list(set(all_suggestions))[:5]  # Top 5 unique
        }
    
    def _analyze_performance_correlation(
        self,
        engagement_analysis: Dict[str, Any],
        quality_analysis: Dict[str, Any],
        performance_data: Dict[str, float],
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Analyze correlation with actual performance"""
        
        # Prepare metrics
        emotion_metrics = {
            'engagement_avg': engagement_analysis['average_engagement'],
            'engagement_peak': engagement_analysis['peak_engagement'],
            'engagement_variance': engagement_analysis['engagement_variance']
        }
        
        face_metrics = {
            'quality_avg': quality_analysis['average_quality'],
            'quality_min': quality_analysis['min_quality'],
            'quality_consistency': quality_analysis['quality_consistency']
        }
        
        # Get correlation analysis
        correlation = self.performance_correlator.analyze_correlations(
            emotion_metrics,
            face_metrics,
            performance_data,
            platform,
            content_type
        )
        
        return correlation
    
    def _calculate_overall_scores(
        self,
        engagement_analysis: Dict[str, Any],
        peak_analysis: Dict[str, Any],
        arc_analysis: Dict[str, Any],
        quality_analysis: Dict[str, Any],
        correlation_analysis: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate overall performance scores"""
        
        # Engagement score (weighted average)
        engagement_score = (
            engagement_analysis['average_engagement'] * 0.4 +
            engagement_analysis['peak_engagement'] * 0.3 +
            (1.0 - engagement_analysis['engagement_variance']) * 0.3
        )
        
        # Quality score
        quality_score = (
            quality_analysis['average_quality'] * 0.5 +
            quality_analysis['min_quality'] * 0.2 +
            quality_analysis['quality_consistency'] * 0.3
        )
        
        # Viral potential (combination of factors)
        viral_factors = []
        
        # Peak contribution
        if 'viral_potential' in peak_analysis:
            viral_factors.append(peak_analysis['viral_potential'])
        
        # Arc contribution
        if 'viral_potential' in arc_analysis:
            viral_factors.append(arc_analysis['viral_potential'])
        
        # Platform alignment
        if 'platform_alignment' in arc_analysis:
            viral_factors.append(arc_analysis['platform_alignment'])
        
        # Performance prediction
        if 'performance_prediction' in correlation_analysis:
            viral_factors.append(correlation_analysis['performance_prediction']['predicted_performance'])
        
        viral_potential = np.mean(viral_factors) if viral_factors else 0.5
        
        return {
            'engagement': engagement_score,
            'quality': quality_score,
            'viral_potential': viral_potential,
            'overall': (engagement_score + quality_score + viral_potential) / 3
        }
    
    def _generate_insights(
        self,
        engagement_analysis: Dict[str, Any],
        peak_analysis: Dict[str, Any],
        arc_analysis: Dict[str, Any],
        quality_analysis: Dict[str, Any],
        platform: str
    ) -> List[str]:
        """Generate key insights from analysis"""
        
        insights = []
        
        # Engagement insights
        if engagement_analysis['average_engagement'] > 0.7:
            insights.append("Strong emotional engagement throughout video")
        elif engagement_analysis['average_engagement'] < 0.4:
            insights.append("Low emotional engagement - consider more dynamic emotions")
        
        # Peak insights
        if 'peaks' in peak_analysis and len(peak_analysis['peaks']) > 5:
            insights.append("Multiple emotional peaks maintain viewer interest")
        elif 'peaks' in peak_analysis and len(peak_analysis['peaks']) < 2:
            insights.append("Few emotional peaks - add more dynamic moments")
        
        # Arc insights
        if 'overall_arc_type' in arc_analysis:
            arc_type = arc_analysis['overall_arc_type']
            insights.append(f"Follows '{arc_type}' emotional arc pattern")
        
        # Quality insights
        if quality_analysis['average_quality'] < 0.6:
            insights.append("Face quality issues may impact emotion detection")
        
        # Platform-specific insights
        if platform in self.platform_settings:
            settings = self.platform_settings[platform]
            insights.append(f"{platform} favors {', '.join(settings['priority_emotions'])} emotions")
        
        return insights
    
    def _generate_recommendations(
        self,
        overall_scores: Dict[str, float],
        insights: List[str],
        platform: str,
        content_type: str
    ) -> Dict[str, List[str]]:
        """Generate actionable recommendations"""
        
        optimizations = []
        platform_specific = []
        
        # Score-based recommendations
        if overall_scores['engagement'] < 0.6:
            optimizations.append("Increase emotional intensity and variety")
        
        if overall_scores['quality'] < 0.7:
            optimizations.append("Improve face visibility and lighting")
        
        if overall_scores['viral_potential'] < 0.5:
            optimizations.append("Add more surprising or peak emotional moments")
        
        # Platform-specific recommendations
        if platform in self.platform_settings:
            settings = self.platform_settings[platform]
            
            platform_specific.append(
                f"Optimize for {settings['face_size_preference']} face sizes on {platform}"
            )
            
            platform_specific.append(
                f"Target '{settings['optimal_arc']}' emotional arc for {platform}"
            )
        
        # Content type recommendations
        content_recs = {
            'tutorial': "Maintain consistent trust and anticipation emotions",
            'entertainment': "Maximize surprise and joy peaks",
            'vlog': "Balance authentic emotions with quality framing",
            'news': "Focus on clear, professional face presentation"
        }
        
        if content_type in content_recs:
            optimizations.append(content_recs[content_type])
        
        return {
            'optimizations': optimizations[:5],
            'platform_specific': platform_specific[:3]
        }
    
    def _match_success_patterns(
        self,
        face_emotion_data: Dict[str, Any],
        overall_scores: Dict[str, float],
        platform: str
    ) -> List[Dict[str, Any]]:
        """Match against known success patterns"""
        
        matched_patterns = []
        
        # Query pattern database
        patterns = self.pattern_db.query_patterns('face_emotion_success', limit=10)
        
        for pattern in patterns:
            if pattern.get('platform') == platform:
                # Simple matching based on scores
                if overall_scores['viral_potential'] > 0.7:
                    matched_patterns.append({
                        'pattern_name': pattern.get('name', 'Unknown'),
                        'match_confidence': 0.8,
                        'description': pattern.get('description', '')
                    })
        
        return matched_patterns[:5]
    
    def _identify_improvements(
        self,
        overall_scores: Dict[str, float],
        quality_analysis: Dict[str, Any],
        platform: str
    ) -> List[Dict[str, Any]]:
        """Identify specific areas for improvement"""
        
        improvements = []
        
        # Check each score component
        score_targets = {
            'engagement': 0.8,
            'quality': 0.85,
            'viral_potential': 0.7
        }
        
        for metric, target in score_targets.items():
            if overall_scores[metric] < target:
                improvements.append({
                    'area': metric,
                    'current': overall_scores[metric],
                    'target': target,
                    'gap': target - overall_scores[metric],
                    'priority': 'high' if (target - overall_scores[metric]) > 0.3 else 'medium'
                })
        
        # Sort by gap size
        improvements.sort(key=lambda x: x['gap'], reverse=True)
        
        return improvements
    
    def learn_from_feedback(
        self,
        video_id: str,
        actual_performance: Dict[str, float],
        platform: str
    ):
        """Learn from actual video performance"""
        
        # Find the analysis result
        result = next((r for r in self.analysis_history if r.video_id == video_id), None)
        
        if not result:
            logger.warning(f"No analysis found for video {video_id}")
            return
        
        # Update all components with learning data
        
        # Update engagement mapper
        if result.emotional_arc.get('emotion_sequence'):
            for emotion_data in result.emotional_arc['emotion_sequence']:
                self.engagement_mapper.learn_from_feedback(
                    emotion_data.get('emotions', {}),
                    actual_performance.get('engagement_rate', 0.5),
                    platform,
                    result.content_type
                )
        
        # Update peak analyzer
        if result.emotion_peaks:
            self.peak_analyzer.learn_from_performance(
                result.emotion_peaks,
                actual_performance.get('viral_score', 0.5),
                platform
            )
        
        # Update face quality learner
        # (Would need face quality metrics from result)
        
        # Update performance correlator
        self.performance_correlator.learn_from_performance(
            video_id,
            {'engagement_avg': result.emotion_engagement_score},
            {'quality_avg': result.face_quality_score},
            actual_performance,
            platform,
            result.content_type,
            result.emotional_arc.get('duration', 0)
        )
        
        # Store successful patterns
        if actual_performance.get('viral_score', 0) > 0.8:
            self.pattern_db.add_pattern(
                'face_emotion_success',
                {
                    'video_id': video_id,
                    'platform': platform,
                    'scores': {
                        'engagement': result.emotion_engagement_score,
                        'quality': result.face_quality_score,
                        'viral': result.viral_potential
                    },
                    'performance': actual_performance
                }
            )
        
        logger.info(f"Learned from video {video_id} performance")
    
    def get_emotion_accuracy(self) -> float:
        """Calculate current emotion detection accuracy"""
        
        if not self.performance_metrics['emotion_accuracy']:
            return 0.0
        
        return np.mean(self.performance_metrics['emotion_accuracy'][-100:])  # Last 100
    
    def get_platform_insights(self, platform: str) -> Dict[str, Any]:
        """Get platform-specific insights"""
        
        platform_results = [
            r for r in self.analysis_history
            if r.platform == platform
        ]
        
        if not platform_results:
            return {'message': 'No data for platform'}
        
        return {
            'platform': platform,
            'total_analyses': len(platform_results),
            'average_viral_potential': np.mean([r.viral_potential for r in platform_results]),
            'top_patterns': self._get_top_patterns(platform_results),
            'common_issues': self._get_common_issues(platform_results),
            'recommendations': self.platform_settings.get(platform, {})
        }
    
    def _get_top_patterns(self, results: List[FaceEmotionAnalysisResult]) -> List[str]:
        """Get most successful patterns from results"""
        
        patterns = []
        for result in results:
            if result.viral_potential > 0.7:
                for pattern in result.success_patterns_matched:
                    patterns.append(pattern.get('pattern_name', 'Unknown'))
        
        # Count occurrences
        from collections import Counter
        pattern_counts = Counter(patterns)
        
        return [p[0] for p in pattern_counts.most_common(5)]
    
    def _get_common_issues(self, results: List[FaceEmotionAnalysisResult]) -> List[str]:
        """Get common improvement areas from results"""
        
        issues = []
        for result in results:
            for improvement in result.improvement_areas:
                if improvement['priority'] == 'high':
                    issues.append(improvement['area'])
        
        # Count occurrences
        from collections import Counter
        issue_counts = Counter(issues)
        
        return [i[0] for i in issue_counts.most_common(5)]