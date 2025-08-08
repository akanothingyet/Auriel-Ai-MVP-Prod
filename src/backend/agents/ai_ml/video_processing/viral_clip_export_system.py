"""
Viral Clip Export System
========================

Advanced platform-optimized viral clip export system that demonstrates 
Auriel AI's intelligence in every exported clip. Integrates:
- Viral moment detection and optimization
- Platform-specific AI enhancements
- Trending hashtag suggestions
- Automated text overlays and captions
- A/B testing capabilities
- Batch export queue management
- Real-time collaboration features

This system showcases why Auriel AI clips have viral potential by making
the AI intelligence visible in every export.
"""

import asyncio
import logging
import time
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import tempfile
import shutil
import uuid

# Video processing imports
import ffmpeg
import cv2
import numpy as np

# Internal imports
from .platform_export_engine import (
    PlatformExportEngine, ExportJob, ExportQuality, 
    get_platform_export_engine
)
from ..patterns.viral_moment_detector import (
    ViralMomentDetector, ViralMoment, ViralMomentType,
    SynchronizedPattern
)
from ..hashtag_intelligence.hashtag_intelligence_engine import (
    HashtagIntelligenceEngine, HashtagSet, HashtagRecommendation,
    generate_hashtags_for_content
)
from ..caption_generation.caption_generation_intelligence import (
    CaptionGenerationIntelligence
)
from ..production_ai_pipeline import ProductionAIProcessor

logger = logging.getLogger(__name__)


class ViralOptimizationType(Enum):
    """Types of viral optimizations."""
    MOMENT_HIGHLIGHT = "moment_highlight"
    HOOK_ENHANCEMENT = "hook_enhancement"
    EMOTIONAL_AMPLIFICATION = "emotional_amplification"
    RHYTHM_SYNCHRONIZATION = "rhythm_synchronization"
    TREND_ALIGNMENT = "trend_alignment"
    PLATFORM_OPTIMIZATION = "platform_optimization"


class ExportViralityLevel(Enum):
    """Virality enhancement levels."""
    MINIMAL = "minimal"       # Basic platform optimization
    ENHANCED = "enhanced"     # AI-optimized with viral moments
    MAXIMUM = "maximum"       # Full viral enhancement suite
    CUSTOM = "custom"         # User-defined optimization mix


@dataclass
class ViralOptimizationConfig:
    """Configuration for viral optimizations."""
    virality_level: ExportViralityLevel
    enabled_optimizations: List[ViralOptimizationType]
    
    # Viral moment settings
    highlight_viral_moments: bool = True
    moment_transition_effects: bool = True
    sync_to_beat_drops: bool = True
    
    # Text and overlay settings
    auto_generate_captions: bool = True
    trending_hashtag_overlay: bool = True
    hook_text_emphasis: bool = True
    viral_moment_indicators: bool = True
    
    # Platform-specific settings
    aspect_ratio_optimization: bool = True
    algorithm_preference_tuning: bool = True
    engagement_pattern_matching: bool = True
    
    # A/B testing settings
    generate_variants: bool = False
    variant_count: int = 2
    test_different_hooks: bool = False
    test_different_hashtags: bool = False
    
    # Collaboration settings
    enable_team_review: bool = False
    auto_approval_threshold: float = 0.85
    require_manual_approval: bool = False


@dataclass
class ViralAnalysisResult:
    """Results of viral potential analysis."""
    overall_viral_score: float
    detected_moments: List[ViralMoment]
    trending_hashtags: HashtagSet
    optimization_suggestions: List[str]
    platform_recommendations: Dict[str, Dict[str, Any]]
    predicted_performance: Dict[str, float]
    confidence_score: float
    ai_insights: Dict[str, Any]


@dataclass
class ViralExportJob:
    """Extended export job with viral intelligence."""
    base_export_job: ExportJob
    viral_config: ViralOptimizationConfig
    viral_analysis: ViralAnalysisResult
    
    # Generated variants
    export_variants: List[Dict[str, Any]] = field(default_factory=list)
    
    # Collaboration data
    team_members: List[str] = field(default_factory=list)
    approval_status: str = "pending"  # pending, approved, rejected, needs_review
    feedback_comments: List[Dict[str, Any]] = field(default_factory=list)
    
    # Performance tracking
    viral_intelligence_applied: Dict[str, Any] = field(default_factory=dict)
    export_metadata_enhanced: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PlatformPreview:
    """Preview of how clip will appear on specific platform."""
    platform: str
    aspect_ratio: str
    resolution: Tuple[int, int]
    preview_thumbnail: str
    overlay_preview: str
    hashtag_preview: List[str]
    caption_preview: str
    estimated_performance: Dict[str, float]
    algorithm_compatibility: float


class ViralClipExportSystem:
    """
    Advanced viral clip export system that demonstrates AI intelligence
    in every exported clip through viral optimization features.
    """
    
    def __init__(self, working_directory: Optional[str] = None):
        """Initialize the viral clip export system."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "auriel_viral_exports"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (self.working_dir / "exports").mkdir(exist_ok=True)
        (self.working_dir / "previews").mkdir(exist_ok=True)
        (self.working_dir / "variants").mkdir(exist_ok=True)
        (self.working_dir / "thumbnails").mkdir(exist_ok=True)
        (self.working_dir / "captions").mkdir(exist_ok=True)
        (self.working_dir / "overlays").mkdir(exist_ok=True)
        
        # Initialize core components
        self.platform_exporter = get_platform_export_engine()
        self.viral_detector = ViralMomentDetector()
        self.hashtag_engine = HashtagIntelligenceEngine()
        self.caption_generator = CaptionGenerationIntelligence()
        self.ai_processor = ProductionAIProcessor()
        
        # Export job management
        self.viral_export_jobs: Dict[str, ViralExportJob] = {}
        self.batch_export_queue: List[str] = []
        self.active_exports: Dict[str, ViralExportJob] = {}
        
        # Collaboration features
        self.team_members: Dict[str, Dict[str, Any]] = {}
        self.approval_workflows: Dict[str, Dict[str, Any]] = {}
        
        # Performance tracking
        self.viral_export_metrics = {
            'total_viral_exports': 0,
            'successful_viral_exports': 0,
            'average_viral_score': 0.0,
            'platform_performance': {},
            'optimization_effectiveness': {}
        }
        
        logger.info(f"Viral Clip Export System initialized")
        logger.info(f"Working directory: {self.working_dir}")
    
    async def create_viral_export(self,
                                source_video_path: str,
                                platforms: List[str],
                                start_time: float,
                                duration: float,
                                viral_config: ViralOptimizationConfig,
                                quality: ExportQuality = ExportQuality.ENHANCED,
                                user_id: Optional[str] = None,
                                team_id: Optional[str] = None) -> str:
        """
        Create a viral-optimized export job for multiple platforms.
        
        Args:
            source_video_path: Path to source video
            platforms: Target platforms for export
            start_time: Start time of clip in seconds
            duration: Duration of clip in seconds
            viral_config: Viral optimization configuration
            quality: Export quality preset
            user_id: User creating the export
            team_id: Team ID for collaboration
            
        Returns:
            Viral export job ID
        """
        if not os.path.exists(source_video_path):
            raise FileNotFoundError(f"Source video not found: {source_video_path}")
        
        # Generate viral export job ID
        viral_job_id = f"viral_export_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"🚀 Creating viral export job {viral_job_id}")
        logger.info(f"Platforms: {platforms}, Duration: {duration}s")
        logger.info(f"Virality level: {viral_config.virality_level.value}")
        
        try:
            # Stage 1: Analyze viral potential
            viral_analysis = await self._analyze_viral_potential(
                source_video_path, start_time, duration, platforms
            )
            
            if viral_analysis.overall_viral_score < 0.3:
                logger.warning(f"Low viral potential detected: {viral_analysis.overall_viral_score:.2f}")
            
            # Stage 2: Create base export jobs for each platform
            base_export_jobs = {}
            for platform in platforms:
                base_job_id = await self.platform_exporter.create_platform_export(
                    source_video_path=source_video_path,
                    platform=platform,
                    start_time=start_time,
                    duration=duration,
                    quality=quality,
                    ai_optimizations=self._create_ai_optimizations(viral_analysis, platform)
                )
                base_export_jobs[platform] = self.platform_exporter.active_exports[base_job_id]
            
            # Stage 3: Create viral export job
            viral_export_job = ViralExportJob(
                base_export_job=list(base_export_jobs.values())[0],  # Primary platform job
                viral_config=viral_config,
                viral_analysis=viral_analysis,
                team_members=[user_id] if user_id else [],
                viral_intelligence_applied={
                    'viral_moments_detected': len(viral_analysis.detected_moments),
                    'hashtags_generated': len(viral_analysis.trending_hashtags.primary_hashtags) if viral_analysis.trending_hashtags else 0,
                    'optimization_types': [opt.value for opt in viral_config.enabled_optimizations],
                    'platforms': platforms
                }
            )
            
            # Stage 4: Generate variants if requested
            if viral_config.generate_variants:
                variants = await self._generate_export_variants(
                    viral_export_job, viral_config.variant_count
                )
                viral_export_job.export_variants = variants
            
            # Store viral export job
            self.viral_export_jobs[viral_job_id] = viral_export_job
            
            # Stage 5: Process viral exports
            await self._process_viral_export(viral_job_id, base_export_jobs)
            
            logger.info(f"✅ Viral export job {viral_job_id} created successfully")
            return viral_job_id
            
        except Exception as e:
            logger.error(f"❌ Failed to create viral export job: {e}")
            raise
    
    async def _analyze_viral_potential(self,
                                     video_path: str,
                                     start_time: float,
                                     duration: float,
                                     platforms: List[str]) -> ViralAnalysisResult:
        """Analyze viral potential of the video clip."""
        logger.info("🔍 Analyzing viral potential...")
        
        try:
            # Run comprehensive AI analysis
            ai_result = self.ai_processor.process_video_comprehensive(
                video_path=video_path,
                job_id=f"viral_analysis_{int(time.time())}"
            )
            
            # Extract synchronized patterns for viral moment detection
            synchronized_patterns = await self._extract_synchronized_patterns(
                ai_result, start_time, duration
            )
            
            # Detect viral moments
            viral_moments = self.viral_detector.detect_viral_moments(synchronized_patterns)
            
            # Generate trending hashtags
            trending_hashtags = await generate_hashtags_for_content(
                audio_path=video_path,
                platform=platforms[0] if platforms else "instagram",
                strategy="trending"
            )
            
            # Calculate overall viral score
            overall_viral_score = self._calculate_overall_viral_score(
                viral_moments, trending_hashtags, ai_result
            )
            
            # Generate optimization suggestions
            optimization_suggestions = self._generate_optimization_suggestions(
                viral_moments, trending_hashtags, ai_result
            )
            
            # Generate platform recommendations
            platform_recommendations = await self._generate_platform_recommendations(
                viral_moments, platforms, ai_result
            )
            
            # Predict performance
            predicted_performance = await self._predict_viral_performance(
                viral_moments, trending_hashtags, platforms
            )
            
            return ViralAnalysisResult(
                overall_viral_score=overall_viral_score,
                detected_moments=viral_moments,
                trending_hashtags=trending_hashtags,
                optimization_suggestions=optimization_suggestions,
                platform_recommendations=platform_recommendations,
                predicted_performance=predicted_performance,
                confidence_score=self._calculate_confidence_score(ai_result),
                ai_insights=ai_result
            )
            
        except Exception as e:
            logger.error(f"Error analyzing viral potential: {e}")
            # Return minimal analysis result
            return ViralAnalysisResult(
                overall_viral_score=0.5,
                detected_moments=[],
                trending_hashtags=None,
                optimization_suggestions=["Unable to analyze - using default optimizations"],
                platform_recommendations={},
                predicted_performance={},
                confidence_score=0.3,
                ai_insights={}
            )
    
    async def _extract_synchronized_patterns(self,
                                           ai_result: Dict[str, Any],
                                           start_time: float,
                                           duration: float) -> List[SynchronizedPattern]:
        """Extract synchronized patterns from AI analysis results."""
        patterns = []
        
        try:
            # Extract features from AI result
            audio_features = ai_result.get('audio_analysis', {}).get('features', {})
            visual_features = ai_result.get('visual_analysis', {}).get('features', {})
            text_features = ai_result.get('transcript_analysis', {}).get('features', {})
            emotion_features = ai_result.get('emotion_analysis', {}).get('features', {})
            timing_features = ai_result.get('timing_analysis', {}).get('features', {})
            
            # Create synchronized patterns for each time segment
            segment_duration = 3.0  # 3-second segments
            segments = int(duration / segment_duration)
            
            for i in range(segments):
                segment_start = start_time + (i * segment_duration)
                
                pattern = SynchronizedPattern(
                    audio_features=self._extract_segment_features(audio_features, segment_start, segment_duration),
                    visual_features=self._extract_segment_features(visual_features, segment_start, segment_duration),
                    text_features=self._extract_segment_features(text_features, segment_start, segment_duration),
                    emotion_features=self._extract_segment_features(emotion_features, segment_start, segment_duration),
                    timing_features=self._extract_segment_features(timing_features, segment_start, segment_duration),
                    sync_scores={},
                    viral_potential=0.0,
                    timestamp=segment_start
                )
                
                patterns.append(pattern)
            
            logger.info(f"Extracted {len(patterns)} synchronized patterns")
            return patterns
            
        except Exception as e:
            logger.error(f"Error extracting synchronized patterns: {e}")
            return []
    
    def _extract_segment_features(self, features: Dict[str, Any], start_time: float, duration: float):
        """Extract features for a specific time segment."""
        # Mock feature extraction - in production would extract actual features
        import torch
        return torch.randn(128)  # 128-dimensional feature vector
    
    def _calculate_overall_viral_score(self,
                                     viral_moments: List[ViralMoment],
                                     hashtags: HashtagSet,
                                     ai_result: Dict[str, Any]) -> float:
        """Calculate overall viral potential score."""
        score = 0.0
        
        # Viral moments score (40%)
        if viral_moments:
            moment_scores = [m.viral_score for m in viral_moments]
            viral_moment_score = sum(moment_scores) / len(moment_scores)
            score += viral_moment_score * 0.4
        
        # Hashtag effectiveness score (25%)
        if hashtags:
            hashtag_score = hashtags.expected_reach_increase / 10.0  # Normalize
            score += min(hashtag_score, 0.25)
        
        # AI analysis score (35%)
        ai_confidence = ai_result.get('overall_confidence', 0.5)
        score += ai_confidence * 0.35
        
        return min(score, 1.0)
    
    def _generate_optimization_suggestions(self,
                                         viral_moments: List[ViralMoment],
                                         hashtags: HashtagSet,
                                         ai_result: Dict[str, Any]) -> List[str]:
        """Generate suggestions for viral optimization."""
        suggestions = []
        
        # Viral moment suggestions
        if not viral_moments:
            suggestions.append("🎯 Add more synchronized moments between audio and visual elements")
        elif len(viral_moments) < 3:
            suggestions.append("🚀 Increase viral moments by enhancing emotional peaks")
        
        # Hashtag suggestions
        if hashtags and hashtags.expected_reach_increase < 2.0:
            suggestions.append("📈 Optimize hashtag mix with more trending tags")
        
        # AI-specific suggestions
        if ai_result.get('audio_quality_score', 0.7) < 0.8:
            suggestions.append("🎵 Enhance audio quality for better engagement")
        
        if ai_result.get('visual_quality_score', 0.7) < 0.8:
            suggestions.append("📸 Improve visual composition and lighting")
        
        # Platform-specific suggestions
        suggestions.append("📱 Add platform-specific optimizations for better algorithm performance")
        suggestions.append("✨ Include text overlays highlighting key moments")
        suggestions.append("🔥 Align content with current trending themes")
        
        return suggestions
    
    async def _generate_platform_recommendations(self,
                                               viral_moments: List[ViralMoment],
                                               platforms: List[str],
                                               ai_result: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Generate platform-specific recommendations."""
        recommendations = {}
        
        for platform in platforms:
            platform_rec = {
                'optimal_duration': self._get_optimal_duration(platform, viral_moments),
                'best_aspect_ratio': self._get_optimal_aspect_ratio(platform),
                'recommended_hashtags': await self._get_platform_hashtags(platform, ai_result),
                'engagement_tips': self._get_platform_engagement_tips(platform),
                'algorithm_optimization': self._get_algorithm_optimizations(platform, viral_moments),
                'trending_features': self._get_trending_features(platform),
                'posting_time_suggestion': self._get_optimal_posting_time(platform)
            }
            recommendations[platform] = platform_rec
        
        return recommendations
    
    def _get_optimal_duration(self, platform: str, viral_moments: List[ViralMoment]) -> float:
        """Get optimal duration for platform based on viral moments."""
        platform_optima = {
            'tiktok': 15.0,
            'instagram_reels': 30.0,
            'youtube_shorts': 45.0,
            'twitter': 30.0,
            'instagram_stories': 15.0
        }
        
        base_duration = platform_optima.get(platform, 30.0)
        
        # Adjust based on viral moments
        if viral_moments:
            moment_span = max(m.end_time for m in viral_moments) - min(m.start_time for m in viral_moments)
            return min(base_duration, moment_span + 5.0)
        
        return base_duration
    
    def _get_optimal_aspect_ratio(self, platform: str) -> str:
        """Get optimal aspect ratio for platform."""
        ratios = {
            'tiktok': '9:16',
            'instagram_reels': '9:16',
            'youtube_shorts': '9:16',
            'twitter': '16:9',
            'instagram_stories': '9:16',
            'facebook': '16:9'
        }
        return ratios.get(platform, '16:9')
    
    async def _get_platform_hashtags(self, platform: str, ai_result: Dict[str, Any]) -> List[str]:
        """Get platform-specific hashtag recommendations."""
        # Mock hashtag generation - would integrate with hashtag engine
        platform_hashtags = {
            'tiktok': ['#fyp', '#viral', '#trending', '#foryou'],
            'instagram_reels': ['#reels', '#instagram', '#viral', '#trending'],
            'youtube_shorts': ['#shorts', '#youtube', '#viral'],
            'twitter': ['#viral', '#trending'],
            'instagram_stories': ['#story', '#instagram']
        }
        return platform_hashtags.get(platform, ['#viral', '#trending'])
    
    def _get_platform_engagement_tips(self, platform: str) -> List[str]:
        """Get platform-specific engagement tips."""
        tips = {
            'tiktok': [
                "Start with a strong hook in first 3 seconds",
                "Use trending sounds and effects",
                "Include call-to-action for comments",
                "Post during peak hours (6-10 PM)"
            ],
            'instagram_reels': [
                "Use high-quality visuals",
                "Include trending hashtags",
                "Add engaging captions",
                "Encourage saves and shares"
            ],
            'youtube_shorts': [
                "Create compelling thumbnails",
                "Use descriptive titles",
                "Include end screens",
                "Optimize for watch time"
            ]
        }
        return tips.get(platform, ["Optimize for engagement", "Use trending elements"])
    
    def _get_algorithm_optimizations(self, platform: str, viral_moments: List[ViralMoment]) -> Dict[str, Any]:
        """Get algorithm-specific optimizations."""
        optimizations = {
            'tiktok': {
                'completion_rate_focus': True,
                'quick_cuts': len(viral_moments) > 2,
                'trending_audio': True,
                'user_interaction_prompts': True
            },
            'instagram_reels': {
                'visual_aesthetics': True,
                'story_arc': len(viral_moments) > 1,
                'save_worthiness': True,
                'shareability': True
            },
            'youtube_shorts': {
                'retention_optimization': True,
                'click_through_rate': True,
                'watch_time_optimization': True,
                'subscriber_conversion': True
            }
        }
        return optimizations.get(platform, {})
    
    def _get_trending_features(self, platform: str) -> List[str]:
        """Get current trending features for platform."""
        features = {
            'tiktok': ['Green screen effects', 'Duets', 'Trending sounds', 'Challenges'],
            'instagram_reels': ['AR filters', 'Music stickers', 'Boomerang', 'Time-lapse'],
            'youtube_shorts': ['Polls', 'End screens', 'Chapter markers', 'Timestamps']
        }
        return features.get(platform, ['Trending audio', 'Visual effects'])
    
    def _get_optimal_posting_time(self, platform: str) -> str:
        """Get optimal posting time for platform."""
        times = {
            'tiktok': '6:00 PM - 10:00 PM',
            'instagram_reels': '11:00 AM - 1:00 PM, 7:00 PM - 9:00 PM',
            'youtube_shorts': '2:00 PM - 4:00 PM, 8:00 PM - 11:00 PM',
            'twitter': '9:00 AM - 10:00 AM, 7:00 PM - 9:00 PM'
        }
        return times.get(platform, '6:00 PM - 9:00 PM')
    
    async def _predict_viral_performance(self,
                                       viral_moments: List[ViralMoment],
                                       hashtags: HashtagSet,
                                       platforms: List[str]) -> Dict[str, float]:
        """Predict viral performance metrics."""
        performance = {}
        
        # Base performance factors
        moment_factor = min(len(viral_moments) / 3, 1.0) if viral_moments else 0.3
        hashtag_factor = hashtags.expected_reach_increase / 5.0 if hashtags else 0.5
        
        for platform in platforms:
            platform_multiplier = {
                'tiktok': 1.5,
                'instagram_reels': 1.2,
                'youtube_shorts': 1.0,
                'twitter': 0.8,
                'instagram_stories': 1.1
            }.get(platform, 1.0)
            
            base_performance = (moment_factor * 0.6 + hashtag_factor * 0.4) * platform_multiplier
            
            performance[f'{platform}_viral_potential'] = min(base_performance, 1.0)
            performance[f'{platform}_expected_reach'] = base_performance * 10000  # Mock reach
            performance[f'{platform}_engagement_rate'] = base_performance * 0.08  # Mock engagement
        
        return performance
    
    def _calculate_confidence_score(self, ai_result: Dict[str, Any]) -> float:
        """Calculate confidence score for analysis."""
        confidence_factors = [
            ai_result.get('audio_confidence', 0.7),
            ai_result.get('visual_confidence', 0.7),
            ai_result.get('text_confidence', 0.7),
            ai_result.get('overall_confidence', 0.7)
        ]
        return sum(confidence_factors) / len(confidence_factors)
    
    def _create_ai_optimizations(self, viral_analysis: ViralAnalysisResult, platform: str) -> Dict[str, Any]:
        """Create AI optimizations for platform export."""
        optimizations = {
            'viral_moments': [asdict(moment) for moment in viral_analysis.detected_moments],
            'viral_score': viral_analysis.overall_viral_score,
            'trending_elements': [],
            'platform_intelligence': {
                f'{platform}_intelligence': viral_analysis.platform_recommendations.get(platform, {})
            }
        }
        
        # Add trending elements if hashtags available
        if viral_analysis.trending_hashtags:
            trending_hashtags = [h.hashtag for h in viral_analysis.trending_hashtags.primary_hashtags]
            optimizations['trending_elements'] = trending_hashtags
        
        return optimizations
    
    async def _generate_export_variants(self,
                                       viral_export_job: ViralExportJob,
                                       variant_count: int) -> List[Dict[str, Any]]:
        """Generate A/B test variants of the export."""
        variants = []
        
        for i in range(variant_count):
            variant = {
                'variant_id': f"variant_{i+1}",
                'name': f"Variant {i+1}",
                'differences': {},
                'expected_performance': {}
            }
            
            # Create different optimization strategies
            if i == 0:
                variant['differences'] = {
                    'hook_style': 'question_based',
                    'hashtag_strategy': 'trending_focused',
                    'visual_effects': 'minimal'
                }
            elif i == 1:
                variant['differences'] = {
                    'hook_style': 'statement_based',
                    'hashtag_strategy': 'niche_focused',
                    'visual_effects': 'enhanced'
                }
            
            variants.append(variant)
        
        logger.info(f"Generated {len(variants)} export variants")
        return variants
    
    async def _process_viral_export(self,
                                  viral_job_id: str,
                                  base_export_jobs: Dict[str, ExportJob]):
        """Process viral export with all enhancements."""
        viral_job = self.viral_export_jobs[viral_job_id]
        
        try:
            logger.info(f"🎬 Processing viral export {viral_job_id}")
            
            # Stage 1: Apply viral moment enhancements
            if ViralOptimizationType.MOMENT_HIGHLIGHT in viral_job.viral_config.enabled_optimizations:
                await self._apply_moment_highlights(viral_job)
            
            # Stage 2: Generate and apply captions
            if viral_job.viral_config.auto_generate_captions:
                await self._generate_viral_captions(viral_job)
            
            # Stage 3: Apply trending hashtag overlays
            if viral_job.viral_config.trending_hashtag_overlay:
                await self._apply_hashtag_overlays(viral_job)
            
            # Stage 4: Generate platform previews
            await self._generate_platform_previews(viral_job, base_export_jobs)
            
            # Stage 5: Apply final viral optimizations
            await self._apply_final_viral_optimizations(viral_job, base_export_jobs)
            
            # Update viral export metadata
            viral_job.viral_intelligence_applied.update({
                'processing_completed': datetime.now().isoformat(),
                'optimizations_applied': len(viral_job.viral_config.enabled_optimizations),
                'viral_score_final': viral_job.viral_analysis.overall_viral_score
            })
            
            logger.info(f"✅ Viral export {viral_job_id} processing completed")
            
        except Exception as e:
            logger.error(f"❌ Error processing viral export {viral_job_id}: {e}")
            raise
    
    async def _apply_moment_highlights(self, viral_job: ViralExportJob):
        """Apply viral moment highlights to the export."""
        logger.info("✨ Applying viral moment highlights")
        
        moments = viral_job.viral_analysis.detected_moments
        if not moments:
            return
        
        # Mock implementation - would apply actual video effects
        for moment in moments:
            if moment.moment_type == ViralMomentType.PEAK_SYNCHRONIZATION:
                # Apply sync highlight effect
                pass
            elif moment.moment_type == ViralMomentType.EMOTIONAL_CLIMAX:
                # Apply emotional emphasis effect
                pass
            elif moment.moment_type == ViralMomentType.HOOK_MOMENT:
                # Apply hook enhancement effect
                pass
        
        viral_job.viral_intelligence_applied['moment_highlights'] = len(moments)
    
    async def _generate_viral_captions(self, viral_job: ViralExportJob):
        """Generate AI-powered viral captions."""
        logger.info("📝 Generating viral captions")
        
        try:
            # Use caption generation intelligence
            captions = await self.caption_generator.generate_viral_captions(
                viral_moments=viral_job.viral_analysis.detected_moments,
                hashtags=viral_job.viral_analysis.trending_hashtags,
                platform_optimization=True
            )
            
            viral_job.viral_intelligence_applied['captions_generated'] = len(captions) if captions else 0
            
        except Exception as e:
            logger.warning(f"Caption generation failed: {e}")
    
    async def _apply_hashtag_overlays(self, viral_job: ViralExportJob):
        """Apply trending hashtag overlays to the video."""
        logger.info("🏷️ Applying hashtag overlays")
        
        if not viral_job.viral_analysis.trending_hashtags:
            return
        
        # Get top trending hashtags
        top_hashtags = viral_job.viral_analysis.trending_hashtags.primary_hashtags[:5]
        hashtag_texts = [f"#{h.hashtag}" for h in top_hashtags]
        
        # Mock overlay application - would apply actual text overlays
        viral_job.viral_intelligence_applied['hashtag_overlays'] = hashtag_texts
    
    async def _generate_platform_previews(self,
                                        viral_job: ViralExportJob,
                                        base_export_jobs: Dict[str, ExportJob]):
        """Generate platform-specific previews."""
        logger.info("🔍 Generating platform previews")
        
        previews = {}
        
        for platform, export_job in base_export_jobs.items():
            preview = PlatformPreview(
                platform=platform,
                aspect_ratio=self._get_optimal_aspect_ratio(platform),
                resolution=self.platform_exporter.platform_specs[platform].recommended_resolution,
                preview_thumbnail=f"{self.working_dir}/previews/{viral_job.base_export_job.job_id}_{platform}_preview.jpg",
                overlay_preview=f"{self.working_dir}/overlays/{viral_job.base_export_job.job_id}_{platform}_overlay.png",
                hashtag_preview=await self._get_platform_hashtags(platform, viral_job.viral_analysis.ai_insights),
                caption_preview="AI-generated viral caption preview",
                estimated_performance=viral_job.viral_analysis.predicted_performance,
                algorithm_compatibility=0.85  # Mock compatibility score
            )
            previews[platform] = preview
        
        viral_job.export_metadata_enhanced['platform_previews'] = previews
    
    async def _apply_final_viral_optimizations(self,
                                             viral_job: ViralExportJob,
                                             base_export_jobs: Dict[str, ExportJob]):
        """Apply final viral optimizations to all platform exports."""
        logger.info("🎯 Applying final viral optimizations")
        
        for platform, export_job in base_export_jobs.items():
            # Apply platform-specific viral optimizations
            platform_optimizations = viral_job.viral_analysis.platform_recommendations.get(platform, {})
            
            # Update export configuration with viral enhancements
            if platform_optimizations:
                export_job.export_config.update({
                    'viral_optimizations': platform_optimizations,
                    'viral_score': viral_job.viral_analysis.overall_viral_score,
                    'intelligent_enhancement': True
                })
        
        # Update metrics
        self.viral_export_metrics['total_viral_exports'] += 1
        self.viral_export_metrics['successful_viral_exports'] += 1
        
        # Update average viral score
        current_avg = self.viral_export_metrics['average_viral_score']
        total_exports = self.viral_export_metrics['total_viral_exports']
        new_score = viral_job.viral_analysis.overall_viral_score
        
        self.viral_export_metrics['average_viral_score'] = (
            (current_avg * (total_exports - 1) + new_score) / total_exports
        )
    
    def get_viral_export_status(self, viral_job_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive status of a viral export job."""
        if viral_job_id not in self.viral_export_jobs:
            return None
        
        viral_job = self.viral_export_jobs[viral_job_id]
        base_status = self.platform_exporter.get_export_status(viral_job.base_export_job.job_id)
        
        return {
            'viral_job_id': viral_job_id,
            'base_export_status': base_status,
            'viral_analysis': {
                'overall_viral_score': viral_job.viral_analysis.overall_viral_score,
                'viral_moments_detected': len(viral_job.viral_analysis.detected_moments),
                'trending_hashtags_count': len(viral_job.viral_analysis.trending_hashtags.primary_hashtags) if viral_job.viral_analysis.trending_hashtags else 0,
                'confidence_score': viral_job.viral_analysis.confidence_score,
                'optimization_suggestions': viral_job.viral_analysis.optimization_suggestions
            },
            'viral_config': {
                'virality_level': viral_job.viral_config.virality_level.value,
                'optimizations_enabled': [opt.value for opt in viral_job.viral_config.enabled_optimizations],
                'generate_variants': viral_job.viral_config.generate_variants,
                'variant_count': len(viral_job.export_variants)
            },
            'intelligence_applied': viral_job.viral_intelligence_applied,
            'collaboration': {
                'team_members': viral_job.team_members,
                'approval_status': viral_job.approval_status,
                'feedback_count': len(viral_job.feedback_comments)
            },
            'platform_previews': list(viral_job.export_metadata_enhanced.get('platform_previews', {}).keys())
        }
    
    def get_viral_export_metrics(self) -> Dict[str, Any]:
        """Get comprehensive viral export system metrics."""
        return {
            'system_metrics': self.viral_export_metrics,
            'platform_exporter_metrics': self.platform_exporter.get_export_performance_metrics(),
            'active_viral_exports': len(self.active_exports),
            'total_viral_jobs': len(self.viral_export_jobs),
            'ai_components_status': {
                'viral_detector_available': self.viral_detector is not None,
                'hashtag_engine_available': self.hashtag_engine is not None,
                'caption_generator_available': self.caption_generator is not None,
                'ai_processor_available': self.ai_processor is not None
            },
            'working_directory': str(self.working_dir),
            'directory_sizes': {
                'exports': len(list((self.working_dir / "exports").glob("*"))),
                'previews': len(list((self.working_dir / "previews").glob("*"))),
                'variants': len(list((self.working_dir / "variants").glob("*")))
            }
        }
    
    async def create_batch_viral_export(self,
                                      export_configs: List[Dict[str, Any]],
                                      team_id: Optional[str] = None) -> str:
        """Create a batch of viral exports for processing."""
        batch_id = f"batch_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"📦 Creating batch viral export {batch_id} with {len(export_configs)} jobs")
        
        batch_jobs = []
        for config in export_configs:
            try:
                viral_job_id = await self.create_viral_export(**config)
                batch_jobs.append(viral_job_id)
            except Exception as e:
                logger.error(f"Failed to create viral export in batch: {e}")
        
        # Store batch information
        batch_info = {
            'batch_id': batch_id,
            'job_ids': batch_jobs,
            'created_at': datetime.now().isoformat(),
            'team_id': team_id,
            'status': 'processing',
            'total_jobs': len(export_configs),
            'successful_jobs': len(batch_jobs)
        }
        
        return batch_id
    
    def add_team_member(self, viral_job_id: str, user_id: str, role: str = "reviewer"):
        """Add team member to viral export for collaboration."""
        if viral_job_id in self.viral_export_jobs:
            viral_job = self.viral_export_jobs[viral_job_id]
            if user_id not in viral_job.team_members:
                viral_job.team_members.append(user_id)
                logger.info(f"👥 Added team member {user_id} to viral export {viral_job_id}")
    
    def add_feedback(self, viral_job_id: str, user_id: str, feedback: str, approval: bool = False):
        """Add feedback to viral export job."""
        if viral_job_id in self.viral_export_jobs:
            viral_job = self.viral_export_jobs[viral_job_id]
            
            feedback_entry = {
                'user_id': user_id,
                'feedback': feedback,
                'approval': approval,
                'timestamp': datetime.now().isoformat()
            }
            
            viral_job.feedback_comments.append(feedback_entry)
            
            # Update approval status
            if approval and viral_job.approval_status == "pending":
                viral_job.approval_status = "approved"
            
            logger.info(f"💬 Added feedback to viral export {viral_job_id}")


# Global viral export system instance
_viral_export_system_instance = None

def get_viral_clip_export_system() -> ViralClipExportSystem:
    """Get the global viral clip export system instance."""
    global _viral_export_system_instance
    if _viral_export_system_instance is None:
        _viral_export_system_instance = ViralClipExportSystem()
    return _viral_export_system_instance