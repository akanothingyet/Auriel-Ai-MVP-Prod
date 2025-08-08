"""
Optimization Engine for Video Processing
Provides detailed optimization suggestions based on pattern analysis
"""

import numpy as np
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging

from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from backend.agents.ai_ml.patterns.success_analyzer import SuccessAnalyzer
from backend.video_processing.input.historical_matcher import HistoricalMatch, PatternApplication

logger = logging.getLogger(__name__)

@dataclass
class OptimizationRule:
    """Rule for optimization"""
    rule_id: str
    category: str
    condition: str
    suggestion: str
    impact_score: float
    confidence: float
    
@dataclass
class DetailedOptimization:
    """Detailed optimization with implementation steps"""
    category: str
    title: str
    description: str
    implementation_steps: List[str]
    expected_impact: float
    effort_required: str  # low, medium, high
    priority: int  # 1-10
    reference_examples: List[Dict[str, Any]]
    metrics_to_track: List[str]

class OptimizationEngine:
    """Engine for generating detailed optimization suggestions"""
    
    # Optimization rules by category
    OPTIMIZATION_RULES = {
        'duration': [
            OptimizationRule(
                'dur_001', 'duration', 'too_long_tutorial',
                'Break tutorial into multiple parts for better retention',
                0.8, 0.9
            ),
            OptimizationRule(
                'dur_002', 'duration', 'too_short_gaming',
                'Extend gameplay footage to showcase full experience',
                0.6, 0.8
            ),
            OptimizationRule(
                'dur_003', 'duration', 'perfect_shorts',
                'Ideal length for short-form content platforms',
                0.9, 0.95
            )
        ],
        'quality': [
            OptimizationRule(
                'qual_001', 'quality', 'low_resolution',
                'Upscale to at least 1080p for platform standards',
                0.7, 0.95
            ),
            OptimizationRule(
                'qual_002', 'quality', 'low_fps',
                'Increase frame rate to 30fps minimum',
                0.6, 0.9
            ),
            OptimizationRule(
                'qual_003', 'quality', 'low_bitrate',
                'Re-encode with higher bitrate for better clarity',
                0.5, 0.85
            )
        ],
        'content': [
            OptimizationRule(
                'cont_001', 'content', 'weak_hook',
                'Add stronger hook in first 3 seconds',
                0.9, 0.85
            ),
            OptimizationRule(
                'cont_002', 'content', 'no_cta',
                'Include clear call-to-action',
                0.7, 0.8
            ),
            OptimizationRule(
                'cont_003', 'content', 'poor_pacing',
                'Improve pacing with tighter editing',
                0.8, 0.75
            )
        ],
        'audio': [
            OptimizationRule(
                'aud_001', 'audio', 'no_music',
                'Add background music for engagement',
                0.6, 0.7
            ),
            OptimizationRule(
                'aud_002', 'audio', 'poor_quality',
                'Enhance audio with noise reduction',
                0.7, 0.85
            ),
            OptimizationRule(
                'aud_003', 'audio', 'unbalanced',
                'Balance audio levels throughout',
                0.5, 0.8
            )
        ]
    }
    
    def __init__(self):
        self.pattern_db = PatternDatabase()
        self.success_analyzer = SuccessAnalyzer()
        self._optimization_cache = {}
        
    async def generate_optimizations(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        similar_videos: List[Any],
        success_prediction: float,
        pattern_applications: Optional[List[PatternApplication]] = None
    ) -> List[DetailedOptimization]:
        """Generate detailed optimization suggestions"""
        
        optimizations = []
        
        # Duration optimizations
        duration_opts = await self._analyze_duration_optimizations(
            metadata, content_analysis, similar_videos
        )
        optimizations.extend(duration_opts)
        
        # Quality optimizations
        quality_opts = self._analyze_quality_optimizations(metadata)
        optimizations.extend(quality_opts)
        
        # Content optimizations
        content_opts = await self._analyze_content_optimizations(
            content_analysis, similar_videos, success_prediction
        )
        optimizations.extend(content_opts)
        
        # Pattern-based optimizations
        if pattern_applications:
            pattern_opts = self._generate_pattern_optimizations(pattern_applications)
            optimizations.extend(pattern_opts)
            
        # Platform-specific optimizations
        platform_opts = await self._analyze_platform_optimizations(
            content_analysis, metadata
        )
        optimizations.extend(platform_opts)
        
        # Sort by priority and impact
        optimizations.sort(key=lambda x: (x.priority, x.expected_impact), reverse=True)
        
        return optimizations[:10]  # Top 10 optimizations
        
    async def _analyze_duration_optimizations(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        similar_videos: List[Any]
    ) -> List[DetailedOptimization]:
        """Analyze duration-related optimizations"""
        
        optimizations = []
        duration = metadata.get('duration', 0)
        content_type = content_analysis.get('content_type', 'unknown')
        
        # Get optimal duration for content type
        optimal_range = self._get_optimal_duration_range(content_type)
        
        if duration < optimal_range[0]:
            # Too short
            optimization = DetailedOptimization(
                category='duration',
                title='Extend Video Duration',
                description=f'Current duration ({duration}s) is below optimal range for {content_type} content',
                implementation_steps=[
                    f'Target duration: {optimal_range[0]}-{optimal_range[1]} seconds',
                    'Add more detailed explanations or examples',
                    'Include intro/outro segments',
                    'Expand on key points with visual demonstrations'
                ],
                expected_impact=0.7,
                effort_required='medium',
                priority=8,
                reference_examples=self._get_duration_examples(similar_videos, optimal_range),
                metrics_to_track=['completion_rate', 'engagement_time', 'retention_curve']
            )
            optimizations.append(optimization)
            
        elif duration > optimal_range[1]:
            # Too long
            if duration > optimal_range[1] * 2:
                # Way too long - suggest splitting
                optimization = DetailedOptimization(
                    category='duration',
                    title='Split into Multiple Videos',
                    description=f'Video is {duration/optimal_range[1]:.1f}x longer than optimal',
                    implementation_steps=[
                        'Identify natural break points in content',
                        f'Create {int(duration/optimal_range[1])} separate videos',
                        'Add part numbers and clear titles',
                        'Create playlist for full series'
                    ],
                    expected_impact=0.9,
                    effort_required='high',
                    priority=9,
                    reference_examples=self._get_series_examples(similar_videos),
                    metrics_to_track=['series_completion', 'cross_video_retention', 'playlist_adds']
                )
            else:
                # Moderately too long - suggest trimming
                optimization = DetailedOptimization(
                    category='duration',
                    title='Trim for Better Retention',
                    description=f'Reduce duration by {int((duration-optimal_range[1])/60)} minutes',
                    implementation_steps=[
                        'Remove redundant explanations',
                        'Tighten editing with faster pacing',
                        'Cut non-essential segments',
                        'Focus on core value proposition'
                    ],
                    expected_impact=0.7,
                    effort_required='medium',
                    priority=7,
                    reference_examples=self._get_duration_examples(similar_videos, optimal_range),
                    metrics_to_track=['completion_rate', 'drop_off_points', 'engagement_rate']
                )
            optimizations.append(optimization)
            
        return optimizations
        
    def _analyze_quality_optimizations(self, metadata: Dict[str, Any]) -> List[DetailedOptimization]:
        """Analyze technical quality optimizations"""
        
        optimizations = []
        resolution = metadata.get('resolution', [0, 0])
        fps = metadata.get('fps', 30)
        bitrate = metadata.get('bitrate', 0)
        
        # Resolution optimization
        if resolution[1] < 1080:
            optimization = DetailedOptimization(
                category='quality',
                title='Upgrade to HD Resolution',
                description=f'Current resolution ({resolution[1]}p) is below platform standards',
                implementation_steps=[
                    'Re-export from source at 1080p or higher',
                    'Use AI upscaling if source is low resolution',
                    'Ensure bitrate matches resolution (5-8 Mbps for 1080p)',
                    'Maintain original aspect ratio'
                ],
                expected_impact=0.6,
                effort_required='low' if resolution[1] >= 720 else 'medium',
                priority=7,
                reference_examples=[],
                metrics_to_track=['quality_score', 'buffering_rate', 'quality_switches']
            )
            optimizations.append(optimization)
            
        # Frame rate optimization
        if fps < 24:
            optimization = DetailedOptimization(
                category='quality',
                title='Increase Frame Rate',
                description=f'Low frame rate ({fps}fps) impacts viewing experience',
                implementation_steps=[
                    'Re-encode at minimum 24fps (30fps preferred)',
                    'Use frame interpolation if needed',
                    'Ensure smooth motion without artifacts',
                    'Test on multiple devices'
                ],
                expected_impact=0.5,
                effort_required='medium',
                priority=6,
                reference_examples=[],
                metrics_to_track=['playback_smoothness', 'viewer_complaints', 'quality_rating']
            )
            optimizations.append(optimization)
            
        # Bitrate optimization
        if bitrate < 2000000 and resolution[1] >= 1080:  # < 2 Mbps for HD
            optimization = DetailedOptimization(
                category='quality',
                title='Increase Video Bitrate',
                description='Low bitrate causing quality degradation',
                implementation_steps=[
                    f'Target bitrate: {self._get_recommended_bitrate(resolution[1])} Mbps',
                    'Use 2-pass encoding for better quality',
                    'Consider variable bitrate (VBR) encoding',
                    'Balance file size with quality'
                ],
                expected_impact=0.5,
                effort_required='low',
                priority=5,
                reference_examples=[],
                metrics_to_track=['quality_score', 'compression_artifacts', 'viewer_satisfaction']
            )
            optimizations.append(optimization)
            
        return optimizations
        
    async def _analyze_content_optimizations(
        self,
        content_analysis: Dict[str, Any],
        similar_videos: List[Any],
        success_prediction: float
    ) -> List[DetailedOptimization]:
        """Analyze content-related optimizations"""
        
        optimizations = []
        detected_patterns = content_analysis.get('detected_patterns', [])
        content_type = content_analysis.get('content_type', 'unknown')
        
        # Hook optimization
        if 'strong_hook' not in detected_patterns and 'quick_hook' not in detected_patterns:
            optimization = DetailedOptimization(
                category='content',
                title='Add Compelling Hook',
                description='Missing strong opening to capture attention',
                implementation_steps=[
                    'Start with most interesting moment',
                    'Ask intriguing question in first 3 seconds',
                    'Show preview of results/outcome',
                    'Use pattern interrupt technique'
                ],
                expected_impact=0.9,
                effort_required='medium',
                priority=10,
                reference_examples=await self._get_hook_examples(content_type),
                metrics_to_track=['3s_retention', '10s_retention', 'drop_off_rate']
            )
            optimizations.append(optimization)
            
        # CTA optimization
        if 'call_to_action' not in detected_patterns:
            optimization = DetailedOptimization(
                category='content',
                title='Include Clear Call-to-Action',
                description='No clear next step for viewers',
                implementation_steps=[
                    'Add verbal CTA in last 20% of video',
                    'Include visual CTA elements',
                    'Make CTA specific and actionable',
                    'Test different CTA placements'
                ],
                expected_impact=0.7,
                effort_required='low',
                priority=8,
                reference_examples=[],
                metrics_to_track=['cta_clicks', 'conversion_rate', 'engagement_actions']
            )
            optimizations.append(optimization)
            
        # Pacing optimization
        if success_prediction < 0.5 and 'dynamic_pacing' not in detected_patterns:
            optimization = DetailedOptimization(
                category='content',
                title='Improve Video Pacing',
                description='Current pacing may be losing viewer attention',
                implementation_steps=[
                    'Cut dead air and pauses',
                    'Add dynamic transitions',
                    'Vary shot lengths for rhythm',
                    'Match pacing to content energy'
                ],
                expected_impact=0.8,
                effort_required='medium',
                priority=8,
                reference_examples=await self._get_pacing_examples(content_type),
                metrics_to_track=['retention_curve', 'average_view_duration', 'engagement_rate']
            )
            optimizations.append(optimization)
            
        return optimizations
        
    def _generate_pattern_optimizations(
        self,
        pattern_applications: List[PatternApplication]
    ) -> List[DetailedOptimization]:
        """Generate optimizations from successful patterns"""
        
        optimizations = []
        
        for pattern in pattern_applications[:3]:  # Top 3 patterns
            if pattern.success_rate > 0.7 and pattern.expected_improvement > 0.2:
                optimization = DetailedOptimization(
                    category='pattern',
                    title=f'Apply Pattern: {pattern.pattern_name}',
                    description=f'Successful pattern with {pattern.success_rate:.0%} success rate',
                    implementation_steps=self._get_pattern_steps(pattern),
                    expected_impact=pattern.expected_improvement,
                    effort_required=self._assess_pattern_effort(pattern),
                    priority=int(8 * pattern.application_confidence),
                    reference_examples=[
                        {'video_id': vid, 'pattern': pattern.pattern_name}
                        for vid in pattern.source_videos[:3]
                    ],
                    metrics_to_track=['pattern_effectiveness', 'improvement_rate', 'success_metrics']
                )
                optimizations.append(optimization)
                
        return optimizations
        
    async def _analyze_platform_optimizations(
        self,
        content_analysis: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> List[DetailedOptimization]:
        """Analyze platform-specific optimizations"""
        
        optimizations = []
        content_type = content_analysis.get('content_type', 'unknown')
        duration = metadata.get('duration', 0)
        
        # Short-form optimization
        if duration > 60 and duration < 180:
            optimization = DetailedOptimization(
                category='platform',
                title='Optimize for Short-Form Platforms',
                description='Perfect length for TikTok/Reels/Shorts',
                implementation_steps=[
                    'Ensure vertical aspect ratio (9:16)',
                    'Add captions for silent viewing',
                    'Front-load best content',
                    'Loop-friendly ending'
                ],
                expected_impact=0.8,
                effort_required='medium',
                priority=8,
                reference_examples=[],
                metrics_to_track=['platform_views', 'share_rate', 'completion_loops']
            )
            optimizations.append(optimization)
            
        # Long-form optimization
        elif duration > 600:  # > 10 minutes
            optimization = DetailedOptimization(
                category='platform',
                title='Optimize for Long-Form Platforms',
                description='Leverage YouTube monetization features',
                implementation_steps=[
                    'Add timestamps/chapters',
                    'Include mid-roll ad breaks',
                    'Create compelling thumbnail',
                    'Optimize SEO metadata'
                ],
                expected_impact=0.7,
                effort_required='low',
                priority=7,
                reference_examples=[],
                metrics_to_track=['monetization_revenue', 'session_duration', 'suggested_views']
            )
            optimizations.append(optimization)
            
        return optimizations
        
    # Helper methods
    
    def _get_optimal_duration_range(self, content_type: str) -> Tuple[int, int]:
        """Get optimal duration range for content type"""
        ranges = {
            'tutorial': (300, 600),
            'gaming': (600, 1200),
            'entertainment': (60, 300),
            'vlog': (480, 900),
            'music': (180, 240),
            'news': (120, 300),
            'sports': (180, 600),
            'animation': (90, 300)
        }
        return ranges.get(content_type, (180, 600))
        
    def _get_duration_examples(self, similar_videos: List[Any], 
                              optimal_range: Tuple[int, int]) -> List[Dict[str, Any]]:
        """Get examples of videos with optimal duration"""
        examples = []
        for video in similar_videos:
            if hasattr(video, 'video') and hasattr(video.video, 'duration'):
                duration = video.video.duration
                if optimal_range[0] <= duration <= optimal_range[1]:
                    examples.append({
                        'video_id': video.video.video_id,
                        'duration': duration,
                        'success_score': video.video.performance_metrics.get('success_score', 0)
                    })
        return examples[:3]
        
    def _get_series_examples(self, similar_videos: List[Any]) -> List[Dict[str, Any]]:
        """Get examples of successful video series"""
        # This would query for actual series examples
        return [
            {'series_name': 'Tutorial Series Example', 'parts': 5, 'total_views': '1M+'},
            {'series_name': 'Gaming Playthrough', 'parts': 10, 'total_views': '500K+'}
        ]
        
    def _get_recommended_bitrate(self, height: int) -> float:
        """Get recommended bitrate in Mbps for resolution"""
        bitrates = {
            2160: 35.0,  # 4K
            1440: 16.0,  # 2K
            1080: 8.0,   # Full HD
            720: 5.0,    # HD
            480: 2.5,    # SD
            360: 1.0     # Low
        }
        
        for res, bitrate in sorted(bitrates.items(), reverse=True):
            if height >= res:
                return bitrate
        return 1.0
        
    async def _get_hook_examples(self, content_type: str) -> List[Dict[str, Any]]:
        """Get examples of effective hooks for content type"""
        # This would query pattern database for hook examples
        return [
            {'type': 'question_hook', 'example': 'What if I told you...'},
            {'type': 'preview_hook', 'example': 'By the end of this video...'},
            {'type': 'surprise_hook', 'example': 'You won\'t believe what happened...'}
        ]
        
    async def _get_pacing_examples(self, content_type: str) -> List[Dict[str, Any]]:
        """Get examples of good pacing for content type"""
        return [
            {'style': 'quick_cuts', 'avg_shot_length': '2-3 seconds'},
            {'style': 'dynamic_transitions', 'transition_types': ['wipe', 'zoom', 'fade']},
            {'style': 'rhythm_variation', 'pattern': 'fast-slow-fast'}
        ]
        
    def _get_pattern_steps(self, pattern: PatternApplication) -> List[str]:
        """Get implementation steps for a pattern"""
        # Pattern-specific implementation steps
        pattern_steps = {
            'strong_hook': [
                'Move best moment to beginning',
                'Add text overlay for context',
                'Use sound effect for impact',
                'Cut directly to action'
            ],
            'emotional_peak': [
                'Build up to emotional moment',
                'Use close-up shots',
                'Add appropriate music',
                'Allow moment to breathe'
            ],
            'tutorial_structure': [
                'Clear problem statement',
                'Step-by-step breakdown',
                'Visual demonstrations',
                'Summary of key points'
            ]
        }
        
        return pattern_steps.get(pattern.pattern_name, [
            'Analyze reference videos',
            'Identify key pattern elements',
            'Adapt to your content',
            'Test and iterate'
        ])
        
    def _assess_pattern_effort(self, pattern: PatternApplication) -> str:
        """Assess effort required to implement pattern"""
        if 'editing' in pattern.pattern_name or 'cut' in pattern.pattern_name:
            return 'high'
        elif 'audio' in pattern.pattern_name or 'text' in pattern.pattern_name:
            return 'medium'
        else:
            return 'low'