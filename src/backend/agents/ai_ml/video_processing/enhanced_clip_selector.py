"""
Enhanced Intelligent Clip Selector with Story Arc Detection Integration
=====================================================================

Integrates story arc detection with clip selection to create more engaging,
narrative-driven clips that maintain viewer attention and drive virality.

Features:
- Story arc detection and analysis
- Hook-optimized clip selection
- Climax and tension point identification
- Platform-specific narrative optimization
- Viral moment detection
- Cross-platform adaptation
"""

import asyncio
import logging
import time
import uuid
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np
import cv2
import os

from ..clip_selection.story_arc_detector import StoryArcIntelligence
from ..clip_selector import IntelligentClipSelector
from ..production_ai_pipeline import ProductionAIProcessor

logger = logging.getLogger(__name__)


@dataclass
class ClipCandidate:
    """Enhanced clip candidate with story arc information."""
    clip_id: str
    start_time: float
    end_time: float
    duration: float
    narrative_score: float
    viral_potential: float
    engagement_score: float
    story_components: List[str]
    hook_strength: float
    climax_intensity: float
    resolution_completeness: float
    platform_scores: Dict[str, float]
    confidence: float
    selection_reasons: List[str]
    metadata: Dict[str, Any]


@dataclass
class ClipSelectionResult:
    """Result of clip selection process."""
    clips: List[ClipCandidate]
    total_clips_selected: int
    story_analysis: Dict[str, Any]
    processing_time: float
    ai_systems_used: List[str]
    success: bool
    error_message: Optional[str] = None


class EnhancedClipSelector:
    """
    Enhanced clip selector with story arc detection integration.
    
    Combines narrative structure analysis with viral optimization
    to create clips that both tell compelling stories and maximize
    engagement across different platforms.
    """
    
    def __init__(self):
        """Initialize the enhanced clip selector."""
        # Initialize story arc detection
        self.story_intelligence = StoryArcIntelligence()
        
        # Initialize base clip selector
        self.base_clip_selector = IntelligentClipSelector()
        
        # Initialize AI processor for comprehensive analysis
        self.ai_processor = ProductionAIProcessor()
        
        # Platform-specific configuration
        self.platform_configs = {
            'tiktok': {
                'max_duration': 60.0,
                'preferred_duration': 15.0,
                'hook_importance': 0.4,
                'climax_importance': 0.3,
                'viral_weight': 0.5,
                'story_completeness_min': 0.3
            },
            'youtube_shorts': {
                'max_duration': 60.0,
                'preferred_duration': 30.0,
                'hook_importance': 0.3,
                'climax_importance': 0.4,
                'viral_weight': 0.3,
                'story_completeness_min': 0.5
            },
            'instagram_reels': {
                'max_duration': 30.0,
                'preferred_duration': 15.0,
                'hook_importance': 0.35,
                'climax_importance': 0.35,
                'viral_weight': 0.4,
                'story_completeness_min': 0.4
            },
            'twitter': {
                'max_duration': 140.0,
                'preferred_duration': 30.0,
                'hook_importance': 0.25,
                'climax_importance': 0.4,
                'viral_weight': 0.35,
                'story_completeness_min': 0.6
            }
        }
        
        # Clip selection strategy weights
        self.selection_weights = {
            'narrative_score': 0.25,
            'viral_potential': 0.20,
            'engagement_score': 0.20,
            'hook_strength': 0.15,
            'climax_intensity': 0.10,
            'platform_optimization': 0.10
        }
        
        logger.info("Enhanced Clip Selector initialized with story arc detection")
    
    async def select_clips_with_story_intelligence(
        self,
        video_path: str,
        target_platforms: List[str],
        max_clips_per_platform: int = 3,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, ClipSelectionResult]:
        """
        Select clips using story intelligence for multiple platforms.
        
        Args:
            video_path: Path to the video file
            target_platforms: List of target platforms
            max_clips_per_platform: Maximum clips per platform
            options: Additional options for clip selection
            
        Returns:
            Dictionary of platform-specific clip selection results
        """
        start_time = time.time()
        results = {}
        
        try:
            logger.info(f"🎬 Starting story-intelligent clip selection for {len(target_platforms)} platforms")
            
            # Step 1: Comprehensive story arc analysis
            logger.info("📖 Analyzing video narrative structure...")
            story_analysis = await self._analyze_story_structure(video_path)
            
            # Step 2: AI-powered video analysis
            logger.info("🤖 Running comprehensive AI analysis...")
            ai_analysis = await self._run_comprehensive_ai_analysis(video_path)
            
            # Step 3: Generate platform-specific clips
            for platform in target_platforms:
                logger.info(f"🎯 Generating clips for {platform}...")
                
                platform_result = await self._select_clips_for_platform(
                    video_path=video_path,
                    platform=platform,
                    story_analysis=story_analysis,
                    ai_analysis=ai_analysis,
                    max_clips=max_clips_per_platform,
                    options=options
                )
                
                results[platform] = platform_result
            
            processing_time = time.time() - start_time
            logger.info(f"✅ Story-intelligent clip selection completed in {processing_time:.2f}s")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Story-intelligent clip selection failed: {e}")
            
            # Return fallback results
            fallback_results = {}
            for platform in target_platforms:
                fallback_results[platform] = ClipSelectionResult(
                    clips=[],
                    total_clips_selected=0,
                    story_analysis={},
                    processing_time=time.time() - start_time,
                    ai_systems_used=[],
                    success=False,
                    error_message=str(e)
                )
            
            return fallback_results
    
    async def _analyze_story_structure(self, video_path: str) -> Dict[str, Any]:
        """Analyze the story structure of the video."""
        try:
            # Run story arc detection
            story_result = self.story_intelligence.analyze(video_path)
            
            if not story_result['success']:
                logger.warning(f"Story analysis failed: {story_result.get('error', 'Unknown error')}")
                return self._create_fallback_story_analysis()
            
            return story_result
            
        except Exception as e:
            logger.error(f"Error in story structure analysis: {e}")
            return self._create_fallback_story_analysis()
    
    async def _run_comprehensive_ai_analysis(self, video_path: str) -> Dict[str, Any]:
        """Run comprehensive AI analysis on the video."""
        try:
            job_id = f"clip_analysis_{uuid.uuid4().hex[:8]}"
            ai_result = self.ai_processor.process_video_comprehensive(
                video_path=video_path,
                job_id=job_id
            )
            
            return ai_result
            
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return {'clips': [], 'overall_scores': {}}
    
    async def _select_clips_for_platform(
        self,
        video_path: str,
        platform: str,
        story_analysis: Dict[str, Any],
        ai_analysis: Dict[str, Any],
        max_clips: int,
        options: Optional[Dict[str, Any]] = None
    ) -> ClipSelectionResult:
        """Select clips optimized for a specific platform."""
        try:
            platform_config = self.platform_configs.get(platform, self.platform_configs['youtube_shorts'])
            
            # Extract story components
            components = story_analysis.get('components', {})
            hook = components.get('hook')
            rising_action = components.get('rising_action', [])
            climax = components.get('climax')
            resolution = components.get('resolution')
            
            # Generate clip candidates
            candidates = await self._generate_clip_candidates(
                video_path=video_path,
                platform=platform,
                platform_config=platform_config,
                hook=hook,
                rising_action=rising_action,
                climax=climax,
                resolution=resolution,
                ai_analysis=ai_analysis
            )
            
            # Score and rank candidates
            scored_candidates = await self._score_clip_candidates(
                candidates=candidates,
                platform=platform,
                platform_config=platform_config,
                story_analysis=story_analysis
            )
            
            # Select top clips
            selected_clips = await self._select_top_clips(
                candidates=scored_candidates,
                max_clips=max_clips,
                platform_config=platform_config
            )
            
            return ClipSelectionResult(
                clips=selected_clips,
                total_clips_selected=len(selected_clips),
                story_analysis=story_analysis,
                processing_time=0.0,  # Will be updated by caller
                ai_systems_used=['story_arc_detector', 'production_ai_pipeline', 'clip_selector'],
                success=True
            )
            
        except Exception as e:
            logger.error(f"Error selecting clips for {platform}: {e}")
            return ClipSelectionResult(
                clips=[],
                total_clips_selected=0,
                story_analysis=story_analysis,
                processing_time=0.0,
                ai_systems_used=[],
                success=False,
                error_message=str(e)
            )
    
    async def _generate_clip_candidates(
        self,
        video_path: str,
        platform: str,
        platform_config: Dict[str, Any],
        hook: Optional[Dict[str, Any]],
        rising_action: List[Dict[str, Any]],
        climax: Optional[Dict[str, Any]],
        resolution: Optional[Dict[str, Any]],
        ai_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Generate clip candidates based on story components."""
        candidates = []
        
        # Get video duration
        video_duration = await self._get_video_duration(video_path)
        preferred_duration = platform_config['preferred_duration']
        max_duration = platform_config['max_duration']
        
        # Strategy 1: Hook-focused clips (always highest priority)
        if hook:
            hook_candidates = await self._create_hook_clips(
                hook=hook,
                platform=platform,
                platform_config=platform_config,
                video_duration=video_duration,
                ai_analysis=ai_analysis
            )
            candidates.extend(hook_candidates)
        
        # Strategy 2: Climax-focused clips
        if climax:
            climax_candidates = await self._create_climax_clips(
                climax=climax,
                platform=platform,
                platform_config=platform_config,
                video_duration=video_duration,
                ai_analysis=ai_analysis
            )
            candidates.extend(climax_candidates)
        
        # Strategy 3: Complete narrative clips (hook → climax)
        if hook and climax:
            narrative_candidates = await self._create_narrative_clips(
                hook=hook,
                climax=climax,
                resolution=resolution,
                platform=platform,
                platform_config=platform_config,
                video_duration=video_duration,
                ai_analysis=ai_analysis
            )
            candidates.extend(narrative_candidates)
        
        # Strategy 4: Rising action clips (tension moments)
        if rising_action:
            tension_candidates = await self._create_tension_clips(
                rising_action=rising_action,
                platform=platform,
                platform_config=platform_config,
                video_duration=video_duration,
                ai_analysis=ai_analysis
            )
            candidates.extend(tension_candidates)
        
        # Strategy 5: AI-suggested clips (fallback and enhancement)
        ai_candidates = await self._create_ai_clips(
            ai_analysis=ai_analysis,
            platform=platform,
            platform_config=platform_config,
            video_duration=video_duration
        )
        candidates.extend(ai_candidates)
        
        logger.info(f"Generated {len(candidates)} clip candidates for {platform}")
        return candidates
    
    async def _create_hook_clips(
        self,
        hook: Dict[str, Any],
        platform: str,
        platform_config: Dict[str, Any],
        video_duration: float,
        ai_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Create clips focused on the hook."""
        candidates = []
        
        hook_start = hook['start_time']
        hook_end = hook['end_time']
        hook_duration = hook_end - hook_start
        
        preferred_duration = platform_config['preferred_duration']
        max_duration = platform_config['max_duration']
        
        # Hook clip variations
        durations_to_try = [
            min(preferred_duration, max_duration),
            min(preferred_duration * 0.75, max_duration),
            min(preferred_duration * 1.5, max_duration)
        ]
        
        for i, target_duration in enumerate(durations_to_try):
            if target_duration > video_duration:
                continue
            
            # Calculate optimal start/end times
            if hook_duration >= target_duration:
                # Hook is long enough, use just the hook
                start_time = hook_start
                end_time = hook_start + target_duration
            else:
                # Extend beyond hook
                start_time = max(0, hook_start)
                end_time = min(video_duration, start_time + target_duration)
                
                # Adjust if we hit the end
                if end_time == video_duration and (end_time - start_time) < target_duration:
                    start_time = max(0, end_time - target_duration)
            
            clip_id = f"hook_clip_{platform}_{i+1}"
            
            candidate = ClipCandidate(
                clip_id=clip_id,
                start_time=start_time,
                end_time=end_time,
                duration=end_time - start_time,
                narrative_score=hook['confidence'],
                viral_potential=0.85,  # Hooks are inherently viral
                engagement_score=hook['engagement_score'],
                story_components=['hook'],
                hook_strength=hook['confidence'],
                climax_intensity=0.2,  # Low climax in hook-only clip
                resolution_completeness=0.1,  # Minimal resolution
                platform_scores={platform: 0.9},  # High platform score for hook
                confidence=hook['confidence'],
                selection_reasons=[
                    'strong_opening_hook',
                    'high_engagement_potential',
                    f'optimized_for_{platform}'
                ],
                metadata={
                    'clip_type': 'hook_focused',
                    'story_component': 'hook',
                    'narrative_completeness': 0.3,
                    'platform_optimized': platform,
                    'hook_evidence': hook.get('evidence', [])
                }
            )
            
            candidates.append(candidate)
        
        return candidates
    
    async def _create_climax_clips(
        self,
        climax: Dict[str, Any],
        platform: str,
        platform_config: Dict[str, Any],
        video_duration: float,
        ai_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Create clips focused on the climax."""
        candidates = []
        
        climax_start = climax['start_time']
        climax_end = climax['end_time']
        climax_center = (climax_start + climax_end) / 2
        
        preferred_duration = platform_config['preferred_duration']
        max_duration = platform_config['max_duration']
        
        # Create clips centered on climax
        durations_to_try = [
            min(preferred_duration, max_duration),
            min(preferred_duration * 1.25, max_duration)
        ]
        
        for i, target_duration in enumerate(durations_to_try):
            if target_duration > video_duration:
                continue
            
            # Center the clip on the climax
            half_duration = target_duration / 2
            start_time = max(0, climax_center - half_duration)
            end_time = min(video_duration, start_time + target_duration)
            
            # Adjust if we hit boundaries
            if end_time == video_duration:
                start_time = max(0, end_time - target_duration)
            elif start_time == 0:
                end_time = min(video_duration, target_duration)
            
            clip_id = f"climax_clip_{platform}_{i+1}"
            
            candidate = ClipCandidate(
                clip_id=clip_id,
                start_time=start_time,
                end_time=end_time,
                duration=end_time - start_time,
                narrative_score=climax['confidence'],
                viral_potential=0.9,  # Climaxes are highly viral
                engagement_score=climax['engagement_score'],
                story_components=['climax'],
                hook_strength=0.3,  # Some buildup to climax
                climax_intensity=climax['intensity'],
                resolution_completeness=0.2,  # Some aftermath
                platform_scores={platform: 0.85},
                confidence=climax['confidence'],
                selection_reasons=[
                    'peak_emotional_moment',
                    'high_viral_potential',
                    'intense_climax',
                    f'optimized_for_{platform}'
                ],
                metadata={
                    'clip_type': 'climax_focused',
                    'story_component': 'climax',
                    'narrative_completeness': 0.6,
                    'platform_optimized': platform,
                    'climax_evidence': climax.get('evidence', [])
                }
            )
            
            candidates.append(candidate)
        
        return candidates
    
    async def _create_narrative_clips(
        self,
        hook: Dict[str, Any],
        climax: Dict[str, Any],
        resolution: Optional[Dict[str, Any]],
        platform: str,
        platform_config: Dict[str, Any],
        video_duration: float,
        ai_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Create clips with complete narrative arcs."""
        candidates = []
        
        max_duration = platform_config['max_duration']
        min_completeness = platform_config['story_completeness_min']
        
        # Only create narrative clips if we have enough time
        if max_duration < 30:
            return candidates  # Too short for complete narratives
        
        hook_start = hook['start_time']
        climax_end = climax['end_time']
        
        # Calculate narrative span
        narrative_span = climax_end - hook_start
        
        if narrative_span <= max_duration:
            # We can fit the complete hook → climax arc
            start_time = hook_start
            end_time = climax_end
            
            # Extend to include resolution if available and we have time
            if resolution and (resolution['end_time'] - start_time) <= max_duration:
                end_time = resolution['end_time']
            
            clip_id = f"narrative_clip_{platform}_complete"
            
            # Calculate narrative completeness
            has_hook = True
            has_climax = True
            has_resolution = resolution is not None and end_time >= resolution['start_time']
            narrative_completeness = (
                (0.4 if has_hook else 0) +
                (0.4 if has_climax else 0) +
                (0.2 if has_resolution else 0)
            )
            
            if narrative_completeness >= min_completeness:
                candidate = ClipCandidate(
                    clip_id=clip_id,
                    start_time=start_time,
                    end_time=end_time,
                    duration=end_time - start_time,
                    narrative_score=0.95,  # High narrative score for complete arc
                    viral_potential=0.8,   # Good viral potential for complete story
                    engagement_score=0.85, # High engagement for narrative flow
                    story_components=['hook', 'climax'] + (['resolution'] if has_resolution else []),
                    hook_strength=hook['confidence'],
                    climax_intensity=climax['intensity'],
                    resolution_completeness=resolution['confidence'] if has_resolution else 0.0,
                    platform_scores={platform: 0.8},
                    confidence=min(hook['confidence'], climax['confidence']),
                    selection_reasons=[
                        'complete_narrative_arc',
                        'hook_to_climax_flow',
                        'high_story_completeness',
                        f'optimized_for_{platform}'
                    ] + (['includes_resolution'] if has_resolution else []),
                    metadata={
                        'clip_type': 'narrative_complete',
                        'story_components': ['hook', 'climax'] + (['resolution'] if has_resolution else []),
                        'narrative_completeness': narrative_completeness,
                        'platform_optimized': platform,
                        'story_flow': 'hook_to_climax' + ('_to_resolution' if has_resolution else '')
                    }
                )
                
                candidates.append(candidate)
        
        return candidates
    
    async def _create_tension_clips(
        self,
        rising_action: List[Dict[str, Any]],
        platform: str,
        platform_config: Dict[str, Any],
        video_duration: float,
        ai_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Create clips focused on tension/rising action moments."""
        candidates = []
        
        preferred_duration = platform_config['preferred_duration']
        max_duration = platform_config['max_duration']
        
        # Select best rising action segments
        sorted_segments = sorted(rising_action, key=lambda x: x['confidence'], reverse=True)
        
        for i, segment in enumerate(sorted_segments[:2]):  # Max 2 tension clips
            segment_start = segment['start_time']
            segment_end = segment['end_time']
            segment_center = (segment_start + segment_end) / 2
            
            # Create clip centered on tension moment
            target_duration = min(preferred_duration, max_duration)
            half_duration = target_duration / 2
            
            start_time = max(0, segment_center - half_duration)
            end_time = min(video_duration, start_time + target_duration)
            
            # Adjust boundaries
            if end_time == video_duration:
                start_time = max(0, end_time - target_duration)
            elif start_time == 0:
                end_time = min(video_duration, target_duration)
            
            clip_id = f"tension_clip_{platform}_{i+1}"
            
            candidate = ClipCandidate(
                clip_id=clip_id,
                start_time=start_time,
                end_time=end_time,
                duration=end_time - start_time,
                narrative_score=segment['confidence'],
                viral_potential=0.75,  # Good viral potential for tension
                engagement_score=segment['engagement_score'],
                story_components=['rising_action'],
                hook_strength=0.4,  # Some buildup
                climax_intensity=segment['intensity'],
                resolution_completeness=0.0,  # No resolution in tension clips
                platform_scores={platform: 0.7},
                confidence=segment['confidence'],
                selection_reasons=[
                    'tension_building_moment',
                    'rising_action_peak',
                    'engagement_driver',
                    f'optimized_for_{platform}'
                ],
                metadata={
                    'clip_type': 'tension_focused',
                    'story_component': 'rising_action',
                    'narrative_completeness': 0.4,
                    'platform_optimized': platform,
                    'tension_evidence': segment.get('evidence', [])
                }
            )
            
            candidates.append(candidate)
        
        return candidates
    
    async def _create_ai_clips(
        self,
        ai_analysis: Dict[str, Any],
        platform: str,
        platform_config: Dict[str, Any],
        video_duration: float
    ) -> List[ClipCandidate]:
        """Create clips based on AI analysis (fallback and enhancement)."""
        candidates = []
        
        # Use AI-suggested clips if available
        ai_clips = ai_analysis.get('clips', [])
        preferred_duration = platform_config['preferred_duration']
        
        for i, ai_clip in enumerate(ai_clips[:3]):  # Max 3 AI clips
            # Extract AI clip data
            start_time = ai_clip.get('start_time', i * 20)
            duration = ai_clip.get('duration', preferred_duration)
            end_time = min(start_time + duration, video_duration)
            
            # Get AI scores
            viral_score = ai_clip.get('viral_score', 0.7)
            engagement_score = ai_clip.get('ai_analysis', {}).get('engagement_prediction', 0.7)
            platform_scores = ai_clip.get('ai_analysis', {}).get('platform_optimization', {})
            
            clip_id = f"ai_clip_{platform}_{i+1}"
            
            candidate = ClipCandidate(
                clip_id=clip_id,
                start_time=start_time,
                end_time=end_time,
                duration=end_time - start_time,
                narrative_score=0.6,  # Moderate narrative score for AI clips
                viral_potential=viral_score,
                engagement_score=engagement_score,
                story_components=['ai_selected'],
                hook_strength=0.5,  # Assumed moderate hook
                climax_intensity=0.5,  # Assumed moderate intensity
                resolution_completeness=0.3,  # Some resolution
                platform_scores=platform_scores,
                confidence=0.7,  # AI confidence
                selection_reasons=[
                    'ai_recommended',
                    'high_engagement_prediction',
                    'viral_optimization',
                    f'optimized_for_{platform}'
                ],
                metadata={
                    'clip_type': 'ai_suggested',
                    'story_component': 'ai_analysis',
                    'narrative_completeness': 0.5,
                    'platform_optimized': platform,
                    'ai_features': ai_clip.get('detected_patterns', [])
                }
            )
            
            candidates.append(candidate)
        
        return candidates
    
    async def _score_clip_candidates(
        self,
        candidates: List[ClipCandidate],
        platform: str,
        platform_config: Dict[str, Any],
        story_analysis: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Score and rank clip candidates."""
        try:
            for candidate in candidates:
                # Calculate platform-specific score
                platform_score = await self._calculate_platform_score(candidate, platform, platform_config)
                candidate.platform_scores[platform] = platform_score
                
                # Calculate overall weighted score
                weights = self.selection_weights
                
                overall_score = (
                    candidate.narrative_score * weights['narrative_score'] +
                    candidate.viral_potential * weights['viral_potential'] +
                    candidate.engagement_score * weights['engagement_score'] +
                    candidate.hook_strength * weights['hook_strength'] +
                    candidate.climax_intensity * weights['climax_intensity'] +
                    platform_score * weights['platform_optimization']
                )
                
                # Apply platform-specific bonuses
                if platform in platform_config:
                    config = platform_config
                    
                    # Duration bonus/penalty
                    preferred_duration = config['preferred_duration']
                    duration_ratio = candidate.duration / preferred_duration
                    
                    if 0.8 <= duration_ratio <= 1.2:  # Within 20% of preferred
                        overall_score *= 1.1
                    elif duration_ratio > 2.0:  # Too long
                        overall_score *= 0.8
                
                # Store the overall score
                candidate.metadata['overall_score'] = overall_score
                candidate.metadata['platform_score'] = platform_score
            
            # Sort by overall score
            candidates.sort(key=lambda x: x.metadata['overall_score'], reverse=True)
            
            return candidates
            
        except Exception as e:
            logger.error(f"Error scoring clip candidates: {e}")
            return candidates
    
    async def _calculate_platform_score(
        self,
        candidate: ClipCandidate,
        platform: str,
        platform_config: Dict[str, Any]
    ) -> float:
        """Calculate platform-specific optimization score."""
        score = 0.5  # Base score
        
        # Platform-specific scoring logic
        if platform == 'tiktok':
            # TikTok favors high energy, hooks, and viral content
            score += candidate.viral_potential * 0.3
            score += candidate.hook_strength * 0.2
            
            # Duration preference (shorter is better for TikTok)
            if candidate.duration <= 15:
                score += 0.2
            elif candidate.duration <= 30:
                score += 0.1
            
        elif platform == 'youtube_shorts':
            # YouTube Shorts favors complete narratives and quality
            score += candidate.narrative_score * 0.3
            score += candidate.engagement_score * 0.2
            
            # Duration preference
            if 20 <= candidate.duration <= 45:
                score += 0.2
            
        elif platform == 'instagram_reels':
            # Instagram Reels favors visual appeal and hooks
            score += candidate.hook_strength * 0.25
            score += candidate.viral_potential * 0.25
            
            # Duration preference
            if candidate.duration <= 30:
                score += 0.15
        
        # Story completeness bonus
        if candidate.metadata.get('narrative_completeness', 0) >= platform_config.get('story_completeness_min', 0.3):
            score += 0.1
        
        return max(0.0, min(1.0, score))
    
    async def _select_top_clips(
        self,
        candidates: List[ClipCandidate],
        max_clips: int,
        platform_config: Dict[str, Any]
    ) -> List[ClipCandidate]:
        """Select the top clips avoiding overlap."""
        selected_clips = []
        
        for candidate in candidates:
            if len(selected_clips) >= max_clips:
                break
            
            # Check for significant overlap with already selected clips
            has_overlap = False
            for selected in selected_clips:
                if self._clips_have_significant_overlap(candidate, selected):
                    has_overlap = True
                    break
            
            if not has_overlap:
                selected_clips.append(candidate)
        
        # Ensure we have at least one clip
        if not selected_clips and candidates:
            selected_clips.append(candidates[0])
        
        return selected_clips
    
    def _clips_have_significant_overlap(self, clip1: ClipCandidate, clip2: ClipCandidate) -> bool:
        """Check if two clips have significant overlap."""
        overlap_threshold = 10.0  # 10 seconds
        
        overlap_start = max(clip1.start_time, clip2.start_time)
        overlap_end = min(clip1.end_time, clip2.end_time)
        overlap_duration = max(0, overlap_end - overlap_start)
        
        return overlap_duration > overlap_threshold
    
    async def _get_video_duration(self, video_path: str) -> float:
        """Get video duration using OpenCV."""
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            cap.release()
            return duration
        except Exception as e:
            logger.error(f"Error getting video duration: {e}")
            return 60.0  # Default fallback
    
    def _create_fallback_story_analysis(self) -> Dict[str, Any]:
        """Create fallback story analysis when detection fails."""
        return {
            'success': False,
            'components': {
                'hook': None,
                'rising_action': [],
                'climax': None,
                'resolution': None
            },
            'narrative_score': 0.5,
            'story_completeness': 0.3,
            'narrative_type': 'unknown'
        }


# Integration function for the main pipeline
async def select_clips_with_story_intelligence(
    video_path: str,
    target_platforms: List[str],
    max_clips_per_platform: int = 3,
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, ClipSelectionResult]:
    """
    Main function to select clips using story intelligence.
    
    This is the primary entry point for the enhanced clip selection system.
    """
    selector = EnhancedClipSelector()
    return await selector.select_clips_with_story_intelligence(
        video_path=video_path,
        target_platforms=target_platforms,
        max_clips_per_platform=max_clips_per_platform,
        options=options
    )


# Global instance for system integration
_enhanced_clip_selector = None

def get_enhanced_clip_selector() -> EnhancedClipSelector:
    """Get the global enhanced clip selector instance."""
    global _enhanced_clip_selector
    if _enhanced_clip_selector is None:
        _enhanced_clip_selector = EnhancedClipSelector()
    return _enhanced_clip_selector