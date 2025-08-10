"""
Video Processing Pipeline Orchestrator for Auriel AI
=====================================================

Comprehensive video processing pipeline that automatically integrates all AI systems 
into the video analysis and editing workflow. This orchestrator:

1. Discovers and runs ALL available AI systems on uploaded videos
2. Collects and aggregates results from each system
3. Uses combined insights to make intelligent editing decisions  
4. Generates viral clips based on aggregated AI analysis
5. Tracks which AI systems contributed to each edit decision
6. Provides detailed reports of what was changed and why

Features:
- Dynamic AI system discovery and execution
- Parallel processing for performance
- Intelligent decision aggregation
- Edit decision tracking with AI attribution
- Comprehensive reporting and metadata
- Error handling and graceful degradation
- Performance monitoring and optimization
"""

import asyncio
import logging
import time
import json
import uuid
from typing import Dict, List, Any, Optional, Tuple, Callable
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
import numpy as np

# Import core systems
from src.ai_core.orchestrator import get_orchestrator, AurielAIOrchestrator
from src.backend.core.video_processor import VideoProcessor
from src.backend.agents.ai_ml.video_processing.advanced_video_processor import (
    AdvancedVideoProcessor, VideoProcessingOptions, VideoCodec, AudioCodec, 
    VideoContainer, QualityPreset, ProcessingResult, StreamingPlatform
)

logger = logging.getLogger(__name__)


@dataclass
class AISystemContribution:
    """Track individual AI system contributions to editing decisions"""
    system_name: str
    system_tier: str
    confidence: float
    insights: Dict[str, Any]
    recommendations: List[str]
    processing_time: float
    success: bool
    error_message: Optional[str] = None


@dataclass  
class EditDecision:
    """Represents an editing decision made by the pipeline"""
    decision_id: str
    decision_type: str  # 'clip_selection', 'enhancement', 'optimization', 'effect'
    timestamp: Tuple[float, float]  # (start_time, end_time)
    confidence: float
    reasoning: str
    contributing_systems: List[str]
    ai_contributions: Dict[str, AISystemContribution]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineResult:
    """Complete pipeline processing result"""
    video_id: str
    input_path: str
    processing_start: datetime
    processing_end: datetime
    total_processing_time: float
    success: bool
    
    # AI System Results
    ai_systems_used: List[str]
    ai_contributions: Dict[str, AISystemContribution]
    systems_successful: int
    systems_failed: int
    
    # Generated Content
    clips_generated: List[Dict[str, Any]]
    edit_decisions: List[EditDecision]
    
    # Analysis Results
    aggregated_insights: Dict[str, Any]
    viral_score: float
    platform_recommendations: Dict[str, Any]
    
    # Performance Metrics
    performance_metrics: Dict[str, Any]
    error_summary: List[str] = field(default_factory=list)


class VideoPipelineOrchestrator:
    """
    Orchestrates comprehensive video processing through all available AI systems
    """
    
    def __init__(self, working_directory: Optional[str] = None, max_workers: int = 8):
        """Initialize the video pipeline orchestrator"""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "video_pipeline"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Core components
        self.orchestrator = get_orchestrator()
        self.video_processor = VideoProcessor(str(self.working_dir / "video_processing"))
        self.advanced_processor = AdvancedVideoProcessor(str(self.working_dir / "advanced_processing"))
        
        # Processing configuration
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # Pipeline state
        self.active_pipelines: Dict[str, PipelineResult] = {}
        self.processing_history: List[PipelineResult] = []
        
        # AI System Categories for intelligent processing
        self.system_categories = {
            'video_analysis': ['video_processing', 'scene_detection', 'visual_intelligence'],
            'audio_analysis': ['audio_intelligence', 'speech_recognition', 'music_analysis'],
            'content_understanding': ['emotion_detection', 'object_recognition', 'action_recognition'],
            'viral_optimization': ['clip_selection', 'viral_prediction', 'engagement_analysis'],
            'platform_optimization': ['tiktok_optimizer', 'youtube_optimizer', 'instagram_optimizer']
        }
        
        # Decision weights for AI system contributions
        self.system_weights = {
            'production': 1.0,      # Highest weight for production systems
            'tier-1': 0.8,         # High weight for tier-1 systems  
            'tier-2': 0.6,         # Medium weight for tier-2 systems
            'tier-3': 0.4          # Lower weight for tier-3 systems
        }
        
        logger.info(f"Video Pipeline Orchestrator initialized")
        logger.info(f"Working directory: {self.working_dir}")
        logger.info(f"Max parallel workers: {max_workers}")
    
    async def process_video_complete(self, video_path: str, 
                                   options: Optional[Dict[str, Any]] = None,
                                   progress_callback: Optional[Callable] = None) -> PipelineResult:
        """
        Complete video processing through all available AI systems
        
        Args:
            video_path: Path to the video file
            options: Optional processing options and preferences
            progress_callback: Optional callback for progress updates
            
        Returns:
            Complete pipeline result with all AI contributions and decisions
        """
        video_id = str(uuid.uuid4())
        processing_start = datetime.now()
        
        logger.info(f"Starting complete video processing pipeline for video: {video_path}")
        
        # Initialize pipeline result
        result = PipelineResult(
            video_id=video_id,
            input_path=video_path,
            processing_start=processing_start,
            processing_end=processing_start,  # Will be updated at end
            total_processing_time=0.0,
            success=False,
            ai_systems_used=[],
            ai_contributions={},
            systems_successful=0,
            systems_failed=0,
            clips_generated=[],
            edit_decisions=[],
            aggregated_insights={},
            viral_score=0.0,
            platform_recommendations={},
            performance_metrics={}
        )
        
        # Store in active pipelines
        self.active_pipelines[video_id] = result
        
        try:
            # Phase 1: Discover and prepare AI systems (5% progress)
            if progress_callback:
                await progress_callback("Discovering AI Systems", 5, 0, 0)
            
            available_systems = await self._discover_available_systems()
            logger.info(f"Discovered {len(available_systems)} AI systems for processing")
            
            # Phase 2: Run AI systems in parallel (60% progress)  
            if progress_callback:
                await progress_callback("Running AI Analysis", 10, 0, 0)
            
            ai_results = await self._run_ai_systems_parallel(
                video_path, video_id, available_systems, progress_callback
            )
            
            result.ai_contributions = ai_results['contributions']
            result.ai_systems_used = ai_results['systems_used']
            result.systems_successful = ai_results['successful']
            result.systems_failed = ai_results['failed']
            result.error_summary = ai_results['errors']
            
            # Phase 3: Aggregate insights and make decisions (70% progress)
            if progress_callback:
                await progress_callback("Aggregating AI Insights", 70, result.systems_successful, 0)
            
            aggregated_insights = await self._aggregate_ai_insights(ai_results['contributions'])
            result.aggregated_insights = aggregated_insights
            
            # Phase 4: Generate intelligent clips (85% progress)
            if progress_callback:
                await progress_callback("Generating Intelligent Clips", 85, result.systems_successful, 0)
            
            clips_and_decisions = await self._generate_intelligent_clips(
                video_path, aggregated_insights, ai_results['contributions'], options
            )
            
            result.clips_generated = clips_and_decisions['clips']
            result.edit_decisions = clips_and_decisions['decisions']
            
            # Phase 5: Calculate final scores and recommendations (95% progress)
            if progress_callback:
                await progress_callback("Finalizing Analysis", 95, result.systems_successful, len(result.clips_generated))
            
            result.viral_score = self._calculate_viral_score(aggregated_insights)
            result.platform_recommendations = self._generate_platform_recommendations(aggregated_insights)
            
            # Phase 6: Complete and finalize (100% progress)
            processing_end = datetime.now()
            result.processing_end = processing_end
            result.total_processing_time = (processing_end - processing_start).total_seconds()
            result.success = len(result.clips_generated) > 0
            
            result.performance_metrics = {
                'total_processing_time': result.total_processing_time,
                'ai_systems_processed': len(result.ai_systems_used),
                'clips_generated': len(result.clips_generated),
                'decisions_made': len(result.edit_decisions),
                'success_rate': result.systems_successful / max(1, len(available_systems)),
                'average_system_time': np.mean([
                    contrib.processing_time for contrib in result.ai_contributions.values()
                    if contrib.processing_time > 0
                ]) if result.ai_contributions else 0
            }
            
            if progress_callback:
                await progress_callback("Processing Complete", 100, result.systems_successful, len(result.clips_generated))
            
            # Store in history
            self.processing_history.append(result)
            
            # Clean up active pipelines
            if video_id in self.active_pipelines:
                del self.active_pipelines[video_id]
            
            logger.info(f"Complete video processing finished successfully")
            logger.info(f"Generated {len(result.clips_generated)} clips with {len(result.edit_decisions)} decisions")
            logger.info(f"Used {len(result.ai_systems_used)} AI systems in {result.total_processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Video pipeline processing failed: {e}")
            
            processing_end = datetime.now()
            result.processing_end = processing_end
            result.total_processing_time = (processing_end - processing_start).total_seconds()
            result.success = False
            result.error_summary.append(f"Pipeline error: {str(e)}")
            
            # Store failed result
            self.processing_history.append(result)
            
            # Clean up active pipelines
            if video_id in self.active_pipelines:
                del self.active_pipelines[video_id]
            
            return result
    
    async def _discover_available_systems(self) -> Dict[str, Dict[str, Any]]:
        """Discover all available AI systems and their capabilities"""
        try:
            # Get all registered systems from orchestrator
            system_registry = self.orchestrator.list_systems()
            
            available_systems = {}
            for system_id, system_info in system_registry.items():
                if system_id in self.orchestrator.systems:
                    system = self.orchestrator.systems[system_id]
                    
                    # Check if system is healthy and ready
                    try:
                        health = system.health_check()
                        if health.get('healthy', False):
                            available_systems[system_id] = {
                                'info': system_info,
                                'capabilities': system_info.capabilities,
                                'tier': system_info.tier.value,
                                'system_instance': system
                            }
                    except Exception as e:
                        logger.warning(f"Health check failed for {system_id}: {e}")
                        continue
            
            logger.info(f"Discovered {len(available_systems)} healthy AI systems")
            return available_systems
            
        except Exception as e:
            logger.error(f"Error discovering AI systems: {e}")
            return {}
    
    async def _run_ai_systems_parallel(self, video_path: str, video_id: str, 
                                     available_systems: Dict[str, Dict[str, Any]],
                                     progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """Run AI systems in parallel for maximum efficiency"""
        contributions = {}
        systems_used = []
        successful = 0
        failed = 0
        errors = []
        
        if not available_systems:
            return {
                'contributions': contributions,
                'systems_used': systems_used,
                'successful': successful,
                'failed': failed,
                'errors': ['No AI systems available']
            }
        
        # Prepare input data for all systems
        base_input = {
            'video_path': video_path,
            'video_id': video_id,
            'processing_timestamp': datetime.now().isoformat()
        }
        
        # Create tasks for parallel execution
        tasks = []
        system_names = []
        
        for system_id, system_data in available_systems.items():
            task = asyncio.create_task(
                self._run_single_ai_system(
                    system_id, system_data['system_instance'], 
                    base_input, system_data['tier']
                )
            )
            tasks.append(task)
            system_names.append(system_id)
        
        # Execute systems in parallel with progress tracking
        completed_systems = 0
        total_systems = len(tasks)
        
        for future in asyncio.as_completed(tasks):
            try:
                system_result = await future
                system_id = system_result['system_id']
                
                if system_result['success']:
                    contributions[system_id] = AISystemContribution(
                        system_name=system_id,
                        system_tier=system_result['tier'],
                        confidence=system_result.get('confidence', 0.5),
                        insights=system_result.get('insights', {}),
                        recommendations=system_result.get('recommendations', []),
                        processing_time=system_result.get('processing_time', 0.0),
                        success=True
                    )
                    systems_used.append(system_id)
                    successful += 1
                else:
                    contributions[system_id] = AISystemContribution(
                        system_name=system_id,
                        system_tier=system_result['tier'],
                        confidence=0.0,
                        insights={},
                        recommendations=[],
                        processing_time=system_result.get('processing_time', 0.0),
                        success=False,
                        error_message=system_result.get('error')
                    )
                    errors.append(f"{system_id}: {system_result.get('error', 'Unknown error')}")
                    failed += 1
                
                completed_systems += 1
                
                # Update progress
                if progress_callback:
                    progress_percent = 10 + (completed_systems / total_systems) * 50  # 10% to 60%
                    await progress_callback(
                        f"AI Analysis ({completed_systems}/{total_systems})",
                        progress_percent, successful, 0
                    )
                    
            except Exception as e:
                logger.error(f"Error processing AI system result: {e}")
                failed += 1
                errors.append(f"System processing error: {str(e)}")
        
        logger.info(f"AI systems processing complete: {successful} successful, {failed} failed")
        
        return {
            'contributions': contributions,
            'systems_used': systems_used,
            'successful': successful,
            'failed': failed,
            'errors': errors
        }
    
    async def _run_single_ai_system(self, system_id: str, system_instance: Any, 
                                  input_data: Dict[str, Any], tier: str) -> Dict[str, Any]:
        """Run a single AI system and collect results"""
        start_time = time.time()
        
        try:
            # Run the AI system
            result = await system_instance.process(input_data)
            processing_time = time.time() - start_time
            
            # Extract insights and recommendations from result
            insights = self._extract_insights_from_result(system_id, result)
            recommendations = self._extract_recommendations_from_result(system_id, result)
            confidence = self._calculate_system_confidence(result)
            
            return {
                'system_id': system_id,
                'tier': tier,
                'success': True,
                'processing_time': processing_time,
                'raw_result': result,
                'insights': insights,
                'recommendations': recommendations,
                'confidence': confidence
            }
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.warning(f"AI system {system_id} failed: {e}")
            
            return {
                'system_id': system_id,
                'tier': tier,
                'success': False,
                'processing_time': processing_time,
                'error': str(e)
            }
    
    def _extract_insights_from_result(self, system_id: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Extract meaningful insights from AI system result"""
        insights = {}
        
        # Handle different types of AI system results
        if 'clips' in result:
            insights['clips_identified'] = len(result['clips'])
            insights['best_clips'] = result['clips'][:3] if result['clips'] else []
        
        if 'transcription' in result:
            segments = result['transcription'].get('segments', [])
            insights['transcription_segments'] = len(segments)
            insights['transcription_confidence'] = np.mean([
                seg.get('confidence', 0.0) for seg in segments
            ]) if segments else 0.0
        
        if 'emotion_analysis' in result:
            insights['emotions_detected'] = result['emotion_analysis']
        
        if 'viral_score' in result:
            insights['viral_potential'] = result['viral_score']
        
        if 'analysis' in result:
            insights['analysis_data'] = result['analysis']
        
        # Add system-specific insights
        insights['system_contribution'] = f"Processed by {system_id}"
        insights['processing_metadata'] = {
            'system_id': system_id,
            'timestamp': datetime.now().isoformat()
        }
        
        return insights
    
    def _extract_recommendations_from_result(self, system_id: str, result: Dict[str, Any]) -> List[str]:
        """Extract actionable recommendations from AI system result"""
        recommendations = []
        
        # System-specific recommendation extraction
        if system_id == 'clip_extraction':
            if 'clips' in result and result['clips']:
                recommendations.append(f"Generate {len(result['clips'])} high-potential clips")
                for i, clip in enumerate(result['clips'][:3]):
                    recommendations.append(
                        f"Clip {i+1}: {clip.get('start_time', 0):.1f}s-{clip.get('end_time', 0):.1f}s "
                        f"(viral score: {clip.get('viral_score', 0):.2f})"
                    )
        
        elif system_id == 'whisper_transcription':
            if 'segments' in result.get('transcription', {}):
                recommendations.append("Add captions to improve accessibility")
                recommendations.append("Use transcription for SEO optimization")
        
        elif system_id == 'subtitle_generation':
            recommendations.append("Apply animated subtitles for better engagement")
            recommendations.append("Use karaoke-style highlighting for viral appeal")
        
        elif 'emotion' in system_id.lower():
            emotions = result.get('emotion_analysis', {})
            if emotions:
                recommendations.append("Leverage emotional peaks for clip selection")
                recommendations.append("Optimize timing based on emotional flow")
        
        # Generic recommendations based on result content
        if 'viral_score' in result and result['viral_score'] > 0.7:
            recommendations.append("High viral potential - prioritize for promotion")
        
        if 'quality_score' in result and result['quality_score'] < 0.6:
            recommendations.append("Consider quality enhancement before publishing")
        
        return recommendations
    
    def _calculate_system_confidence(self, result: Dict[str, Any]) -> float:
        """Calculate confidence score for AI system result"""
        confidence_indicators = []
        
        # Check for explicit confidence values
        if 'confidence' in result:
            confidence_indicators.append(result['confidence'])
        
        if 'quality_score' in result:
            confidence_indicators.append(result['quality_score'])
        
        if 'success' in result and result['success']:
            confidence_indicators.append(0.8)
        
        # Check for result completeness
        result_keys = len([k for k in result.keys() if not k.startswith('_')])
        completeness_score = min(1.0, result_keys / 5)  # Normalize to max 5 keys
        confidence_indicators.append(completeness_score)
        
        # Calculate weighted average
        if confidence_indicators:
            return sum(confidence_indicators) / len(confidence_indicators)
        else:
            return 0.5  # Default confidence
    
    async def _aggregate_ai_insights(self, contributions: Dict[str, AISystemContribution]) -> Dict[str, Any]:
        """Aggregate insights from all AI systems into actionable intelligence"""
        aggregated = {
            'clips_analysis': defaultdict(list),
            'content_insights': {},
            'technical_analysis': {},
            'viral_indicators': {},
            'platform_optimization': {},
            'recommendations': []
        }
        
        # Weight system contributions by tier
        for system_id, contrib in contributions.items():
            if not contrib.success:
                continue
                
            weight = self.system_weights.get(contrib.system_tier, 0.5)
            insights = contrib.insights
            
            # Aggregate clips information
            if 'best_clips' in insights:
                for clip in insights['best_clips']:
                    weighted_clip = dict(clip)
                    weighted_clip['contributing_system'] = system_id
                    weighted_clip['system_weight'] = weight
                    aggregated['clips_analysis']['potential_clips'].append(weighted_clip)
            
            # Aggregate content insights
            if 'viral_potential' in insights:
                if 'viral_scores' not in aggregated['content_insights']:
                    aggregated['content_insights']['viral_scores'] = []
                aggregated['content_insights']['viral_scores'].append({
                    'score': insights['viral_potential'],
                    'weight': weight,
                    'system': system_id
                })
            
            # Aggregate technical analysis
            if 'transcription_confidence' in insights:
                aggregated['technical_analysis']['transcription_quality'] = insights['transcription_confidence']
            
            if 'emotions_detected' in insights:
                aggregated['content_insights']['emotion_data'] = insights['emotions_detected']
            
            # Collect recommendations with attribution
            for rec in contrib.recommendations:
                aggregated['recommendations'].append({
                    'recommendation': rec,
                    'system': system_id,
                    'confidence': contrib.confidence,
                    'weight': weight
                })
        
        # Calculate aggregated scores
        if aggregated['content_insights'].get('viral_scores'):
            viral_scores = aggregated['content_insights']['viral_scores']
            weighted_sum = sum(score['score'] * score['weight'] for score in viral_scores)
            weight_sum = sum(score['weight'] for score in viral_scores)
            aggregated['viral_indicators']['aggregated_viral_score'] = weighted_sum / weight_sum if weight_sum > 0 else 0.5
        else:
            aggregated['viral_indicators']['aggregated_viral_score'] = 0.5
        
        # Sort recommendations by weight and confidence
        aggregated['recommendations'].sort(
            key=lambda x: x['weight'] * x['confidence'], 
            reverse=True
        )
        
        logger.info(f"Aggregated insights from {len(contributions)} AI systems")
        return dict(aggregated)
    
    async def _generate_intelligent_clips(self, video_path: str, 
                                        aggregated_insights: Dict[str, Any],
                                        ai_contributions: Dict[str, AISystemContribution],
                                        options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate intelligent clips based on aggregated AI analysis"""
        clips = []
        decisions = []
        
        # Extract potential clips from aggregated analysis
        potential_clips = aggregated_insights.get('clips_analysis', {}).get('potential_clips', [])
        
        if not potential_clips:
            # Fallback: create default clips if no AI systems provided clip suggestions
            potential_clips = await self._generate_fallback_clips(video_path)
        
        # Sort clips by weighted viral potential
        potential_clips.sort(key=lambda x: (
            x.get('viral_score', 0.5) * x.get('system_weight', 0.5)
        ), reverse=True)
        
        # Select top clips for generation
        max_clips = options.get('max_clips', 5) if options else 5
        selected_clips = potential_clips[:max_clips]
        
        # Generate actual video clips
        for i, clip_data in enumerate(selected_clips):
            try:
                # Create editing decision
                decision = EditDecision(
                    decision_id=str(uuid.uuid4()),
                    decision_type='clip_selection',
                    timestamp=(clip_data.get('start_time', 0), clip_data.get('end_time', 30)),
                    confidence=clip_data.get('viral_score', 0.5),
                    reasoning=f"Selected based on AI analysis from {clip_data.get('contributing_system', 'multiple systems')}",
                    contributing_systems=[clip_data.get('contributing_system', 'unknown')],
                    ai_contributions={
                        sys_id: contrib for sys_id, contrib in ai_contributions.items()
                        if contrib.success
                    }
                )
                
                # Generate the actual clip file
                clip_result = await self._generate_single_clip(
                    video_path, clip_data, i + 1, aggregated_insights
                )
                
                if clip_result:
                    # Add AI attribution to clip
                    clip_result['ai_analysis'] = {
                        'contributing_systems': list(ai_contributions.keys()),
                        'viral_prediction': aggregated_insights['viral_indicators']['aggregated_viral_score'],
                        'ai_recommendations': [
                            rec['recommendation'] for rec in 
                            aggregated_insights['recommendations'][:5]
                        ],
                        'decision_reasoning': decision.reasoning
                    }
                    
                    clips.append(clip_result)
                    decisions.append(decision)
                    
                    logger.info(f"Generated clip {i+1}: {clip_result.get('output_path', 'unknown')}")
                
            except Exception as e:
                logger.error(f"Failed to generate clip {i+1}: {e}")
                continue
        
        return {
            'clips': clips,
            'decisions': decisions
        }
    
    async def _generate_fallback_clips(self, video_path: str) -> List[Dict[str, Any]]:
        """Generate fallback clips when no AI systems provide suggestions"""
        try:
            # Use video processor to get basic video info
            import cv2
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 60
            cap.release()
            
            # Create 3 evenly distributed clips
            clips = []
            clip_duration = 20  # 20 second clips
            
            for i in range(min(3, int(duration / clip_duration))):
                start_time = (duration / 4) * (i + 1) - (clip_duration / 2)
                start_time = max(0, start_time)
                end_time = min(duration, start_time + clip_duration)
                
                clips.append({
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': end_time - start_time,
                    'viral_score': 0.6,  # Default score
                    'contributing_system': 'fallback',
                    'system_weight': 0.3
                })
            
            return clips
            
        except Exception as e:
            logger.error(f"Failed to generate fallback clips: {e}")
            return []
    
    async def _generate_single_clip(self, video_path: str, clip_data: Dict[str, Any], 
                                  clip_number: int, aggregated_insights: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate a single video clip with AI-enhanced processing"""
        try:
            # Prepare output path
            output_dir = self.working_dir / "generated_clips"
            output_dir.mkdir(exist_ok=True)
            
            clip_id = str(uuid.uuid4())
            output_path = output_dir / f"ai_clip_{clip_number}_{clip_id}.mp4"
            
            # Configure processing options for viral content
            processing_options = VideoProcessingOptions(
                video_codec=VideoCodec.H264,
                audio_codec=AudioCodec.AAC,
                container=VideoContainer.MP4,
                quality_preset=QualityPreset.HIGH,
                crf=23,
                bitrate="4M",
                max_bitrate="6M",
                resolution=(1080, 1920),  # 9:16 vertical for social media
                fps=30,
                preset="fast",
                use_gpu=True,
                platform_preset=StreamingPlatform.TIKTOK,  # Optimize for TikTok
                additional_filters=[
                    "scale=1080:1920:force_original_aspect_ratio=decrease",
                    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black"
                ]
            )
            
            # Extract the clip
            result = self.advanced_processor.extract_segment(
                video_path,
                str(output_path),
                clip_data.get('start_time', 0),
                clip_data.get('duration', 20),
                processing_options
            )
            
            if result.success:
                return {
                    'id': clip_id,
                    'clip_number': clip_number,
                    'output_path': str(output_path),
                    'start_time': clip_data.get('start_time', 0),
                    'end_time': clip_data.get('end_time', 20),
                    'duration': clip_data.get('duration', 20),
                    'viral_score': clip_data.get('viral_score', 0.6),
                    'file_size': output_path.stat().st_size,
                    'format': '1080x1920',
                    'processing_time': result.processing_time,
                    'ai_enhanced': True,
                    'source_system': clip_data.get('contributing_system', 'aggregated')
                }
            else:
                logger.error(f"Failed to extract clip: {result.error_message}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating single clip: {e}")
            return None
    
    def _calculate_viral_score(self, aggregated_insights: Dict[str, Any]) -> float:
        """Calculate overall viral score from aggregated insights"""
        base_score = aggregated_insights.get('viral_indicators', {}).get('aggregated_viral_score', 0.5)
        
        # Adjust based on content factors
        adjustments = 0.0
        
        # Audio quality bonus
        if aggregated_insights.get('technical_analysis', {}).get('transcription_quality', 0) > 0.8:
            adjustments += 0.05
        
        # Emotion data bonus
        if 'emotion_data' in aggregated_insights.get('content_insights', {}):
            adjustments += 0.03
        
        # Multiple system consensus bonus
        if len(aggregated_insights.get('recommendations', [])) > 5:
            adjustments += 0.02
        
        return min(1.0, base_score + adjustments)
    
    def _generate_platform_recommendations(self, aggregated_insights: Dict[str, Any]) -> Dict[str, Any]:
        """Generate platform-specific recommendations"""
        recommendations = aggregated_insights.get('recommendations', [])
        viral_score = aggregated_insights.get('viral_indicators', {}).get('aggregated_viral_score', 0.5)
        
        return {
            'tiktok': {
                'recommended': viral_score > 0.6,
                'optimization_tips': [
                    'Use trending audio',
                    'Keep clips under 30 seconds',
                    'Add engaging captions'
                ],
                'predicted_performance': 'high' if viral_score > 0.7 else 'medium'
            },
            'youtube_shorts': {
                'recommended': viral_score > 0.5,
                'optimization_tips': [
                    'Add compelling thumbnails',
                    'Use descriptive titles',
                    'Include end screens'
                ],
                'predicted_performance': 'high' if viral_score > 0.6 else 'medium'
            },
            'instagram_reels': {
                'recommended': viral_score > 0.55,
                'optimization_tips': [
                    'Use trending hashtags',
                    'Add visual effects',
                    'Cross-post to stories'
                ],
                'predicted_performance': 'high' if viral_score > 0.65 else 'medium'
            }
        }
    
    def get_pipeline_status(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get status of active pipeline"""
        if video_id in self.active_pipelines:
            result = self.active_pipelines[video_id]
            return {
                'video_id': video_id,
                'status': 'processing',
                'progress': 'In progress',
                'systems_completed': result.systems_successful,
                'clips_generated': len(result.clips_generated),
                'processing_time': (datetime.now() - result.processing_start).total_seconds()
            }
        return None
    
    def get_processing_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent processing history"""
        recent_history = self.processing_history[-limit:]
        return [
            {
                'video_id': result.video_id,
                'success': result.success,
                'processing_time': result.total_processing_time,
                'clips_generated': len(result.clips_generated),
                'ai_systems_used': len(result.ai_systems_used),
                'viral_score': result.viral_score,
                'timestamp': result.processing_start.isoformat()
            }
            for result in recent_history
        ]
    
    async def shutdown(self):
        """Gracefully shutdown the orchestrator"""
        logger.info("Shutting down Video Pipeline Orchestrator...")
        
        # Shutdown executor
        self.executor.shutdown(wait=True)
        
        # Clean up any remaining active pipelines
        self.active_pipelines.clear()
        
        logger.info("Video Pipeline Orchestrator shutdown complete")
    
    def __del__(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)


# Global orchestrator instance
_pipeline_orchestrator: Optional[VideoPipelineOrchestrator] = None

def get_video_pipeline_orchestrator() -> VideoPipelineOrchestrator:
    """Get the global video pipeline orchestrator instance"""
    global _pipeline_orchestrator
    if _pipeline_orchestrator is None:
        _pipeline_orchestrator = VideoPipelineOrchestrator()
    return _pipeline_orchestrator