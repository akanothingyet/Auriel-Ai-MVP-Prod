"""
Intelligent Batch Processor - Main orchestrator for batch video processing
"""

import asyncio
import logging
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import uuid
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import torch
import numpy as np

from backend.agents.ai_ml.core.base_model import BaseModel
from backend.agents.ai_ml.core.gpu_manager import GPUManager
from backend.video_processing.input.intelligent_intake import IntelligentIntakeSystem
from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from .scheduler import SmartScheduler
from .resource_optimizer import ResourceOptimizer
from .pattern_grouper import PatternGrouper
from .series_detector import SeriesDetector
from .cross_pollinator import CrossPollinator
from .cache_manager import CacheManager
from .batch_learner import BatchLearner
from .security.batch_security_manager import BatchSecurityManager, SecurityContext, BatchSecurityPolicy

logger = logging.getLogger(__name__)

@dataclass
class BatchJob:
    """Represents a batch processing job"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    videos: List[str] = field(default_factory=list)
    priority: float = 0.5
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"  # pending, processing, completed, failed
    progress: float = 0.0
    results: Dict[str, Any] = field(default_factory=dict)
    group_id: Optional[str] = None  # For series/grouped content
    platform_target: str = "general"
    optimization_profile: str = "balanced"  # balanced, quality, speed
    
@dataclass
class ProcessingResult:
    """Results from processing a single video"""
    video_path: str
    success_score: float
    patterns_detected: List[str]
    optimization_applied: Dict[str, Any]
    processing_time: float
    shared_insights: List[str]
    

class IntelligentBatchProcessor:
    """
    Main batch processing system with intelligent scheduling and cross-video learning
    """
    
    def __init__(
        self,
        max_parallel_jobs: int = 4,
        gpu_memory_fraction: float = 0.8,
        enable_cross_learning: bool = True,
        cache_size_gb: int = 10,
        security_policy: Optional[BatchSecurityPolicy] = None,
        enable_security: bool = True,
        skip_gpu_init: bool = False
    ):
        self.max_parallel_jobs = max_parallel_jobs
        self.gpu_memory_fraction = gpu_memory_fraction
        self.enable_cross_learning = enable_cross_learning
        self.enable_security = enable_security
        
        # Initialize security manager first
        if enable_security:
            self.security_manager = BatchSecurityManager(security_policy)
            logger.info("Batch processing security enabled")
        else:
            self.security_manager = None
            logger.warning("Batch processing security DISABLED - not recommended for production")
        
        # Initialize components
        self.scheduler = SmartScheduler()
        self.resource_optimizer = ResourceOptimizer(
            gpu_memory_fraction=gpu_memory_fraction
        )
        self.pattern_grouper = PatternGrouper()
        self.series_detector = SeriesDetector()
        self.cross_pollinator = CrossPollinator()
        self.cache_manager = CacheManager(max_size_gb=cache_size_gb)
        self.batch_learner = BatchLearner()
        
        # Initialize ML components (skip GPU init if requested for startup performance)
        self._skip_gpu_init = skip_gpu_init
        if not skip_gpu_init:
            self.intake_system = IntelligentIntakeSystem(defer_ml_init=False)
            self.pattern_database = PatternDatabase()
            self.gpu_manager = GPUManager()
        else:
            # Initialize with lightweight placeholders during startup
            # Use deferred initialization for IntelligentIntakeSystem to avoid BaseModel loading
            self.intake_system = IntelligentIntakeSystem(defer_ml_init=True)
            self.pattern_database = None 
            self.gpu_manager = None
            logger.info("Batch processor initialized with GPU init skipped for startup performance")
        
        # Processing pools
        self.thread_pool = ThreadPoolExecutor(max_workers=max_parallel_jobs)
        self.process_pool = ProcessPoolExecutor(max_workers=max_parallel_jobs // 2)
        
        # State tracking
        self.active_jobs: Dict[str, BatchJob] = {}
        self.completed_jobs: List[BatchJob] = []
        self.processing_queue: List[BatchJob] = []
        self.learned_patterns: Dict[str, Any] = {}
        
        logger.info(f"Initialized Intelligent Batch Processor with {max_parallel_jobs} parallel jobs")
    
    def enable_gpu_acceleration(self):
        """Enable GPU acceleration and initialize ML components if they were skipped during startup."""
        if self._skip_gpu_init:
            logger.info("Enabling GPU acceleration for Batch Processor...")
            try:
                # Initialize ML components for the existing intake system
                if self.intake_system and hasattr(self.intake_system, '_defer_ml_init'):
                    self.intake_system.ensure_ml_initialized()
                else:
                    # Create new intake system if needed
                    self.intake_system = IntelligentIntakeSystem(defer_ml_init=False)
                
                self.pattern_database = PatternDatabase()
                self.gpu_manager = GPUManager()
                self._skip_gpu_init = False
                logger.info("GPU acceleration enabled successfully for Batch Processor")
            except Exception as e:
                logger.error(f"Failed to enable GPU acceleration for Batch Processor: {e}")
        else:
            logger.debug("GPU acceleration already enabled for Batch Processor")
        
    async def submit_batch(
        self,
        video_paths: List[str],
        platform_target: str = "general",
        optimization_profile: str = "balanced",
        priority_override: Optional[float] = None,
        security_context: Optional[SecurityContext] = None,
        user_credentials: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Submit a batch of videos for processing
        
        Args:
            video_paths: List of video file paths
            platform_target: Target platform (tiktok, youtube, instagram, etc.)
            optimization_profile: Processing profile (balanced, quality, speed)
            priority_override: Optional priority override (0-1)
            security_context: User's security context (required if security enabled)
            user_credentials: User credentials for authentication (if no security_context)
            
        Returns:
            Batch job ID
        """
        # Security checks if enabled
        if self.enable_security and self.security_manager:
            # Authenticate if no security context provided
            if not security_context and user_credentials:
                auth_success, security_context = await self.security_manager.authenticate_batch_request(
                    user_credentials,
                    {"operation": "submit_batch", "platform_target": platform_target}
                )
                if not auth_success:
                    raise PermissionError("Authentication failed for batch submission")
                    
            if not security_context:
                raise ValueError("Security context required when security is enabled")
                
            # Authorize the operation
            auth_success, auth_details = await self.security_manager.authorize_batch_operation(
                security_context,
                "submit_batch",
                video_paths
            )
            if not auth_success:
                raise PermissionError(f"Authorization failed: {auth_details.get('reason', 'Unknown')}")
                
            # Validate and sanitize input
            batch_data = {
                'video_paths': video_paths,
                'platform_target': platform_target,
                'optimization_profile': optimization_profile,
                'priority_override': priority_override
            }
            
            is_valid, validation_report = await self.security_manager.validate_batch_input(
                security_context,
                batch_data
            )
            if not is_valid:
                raise ValueError(f"Input validation failed: {validation_report['errors']}")
                
            # Use sanitized data
            video_paths = validation_report['sanitized_data']['video_paths']
            platform_target = validation_report['sanitized_data']['platform_target']
            optimization_profile = validation_report['sanitized_data']['optimization_profile']
            
        # Create batch job
        batch_job = BatchJob(
            videos=video_paths,
            platform_target=platform_target,
            optimization_profile=optimization_profile
        )
        
        # Detect series/groups
        series_info = await self.series_detector.detect_series(video_paths)
        if series_info['is_series']:
            batch_job.group_id = series_info['series_id']
            logger.info(f"Detected series content: {series_info['series_name']}")
            
        # Calculate initial priority
        if priority_override is not None:
            batch_job.priority = priority_override
        else:
            batch_job.priority = await self._calculate_batch_priority(batch_job)
            
        # Add security metadata if enabled
        if self.enable_security and self.security_manager and security_context:
            batch_job.security_context = security_context
            
            # Secure batch data if required
            secured_data = await self.security_manager.secure_batch_data(
                security_context,
                {
                    'videos': video_paths,
                    'platform_target': platform_target,
                    'optimization_profile': optimization_profile
                }
            )
            batch_job.secured_data = secured_data
        
        # Add to processing queue
        self.processing_queue.append(batch_job)
        self.active_jobs[batch_job.id] = batch_job
        
        # Start processing if resources available
        asyncio.create_task(self._process_next_batch())
        
        logger.info(f"Submitted batch job {batch_job.id} with {len(video_paths)} videos")
        return batch_job.id
        
    async def _calculate_batch_priority(self, batch_job: BatchJob) -> float:
        """Calculate intelligent priority for batch based on success prediction"""
        priorities = []
        
        # Skip intelligent priority calculation if intake system isn't available
        if not self.intake_system or (hasattr(self.intake_system, '_defer_ml_init') and not self.intake_system._ml_initialized):
            logger.debug("Intake system not available for priority calculation, using default priority")
            return 0.5
        
        for video_path in batch_job.videos[:3]:  # Sample first 3 videos
            try:
                # Quick analysis for priority
                analysis = await self.intake_system.quick_analyze(video_path)
                success_score = analysis.get('success_score', 0.5)
                priorities.append(success_score)
            except Exception as e:
                logger.warning(f"Error analyzing {video_path} for priority: {e}")
                priorities.append(0.5)
                
        # Average priority with boost for series content
        base_priority = np.mean(priorities) if priorities else 0.5
        if batch_job.group_id:
            base_priority *= 1.2  # Boost series content
            
        return min(base_priority, 1.0)
        
    async def _process_next_batch(self):
        """Process next batch in queue if resources available"""
        if not self.processing_queue:
            return
            
        # Check resource availability
        if not await self.resource_optimizer.can_process_batch():
            logger.info("Insufficient resources for batch processing")
            return
            
        # Get next batch using smart scheduling
        next_batch = self.scheduler.get_next_batch(
            self.processing_queue,
            self.resource_optimizer.get_available_resources()
        )
        
        if not next_batch:
            return
            
        # Remove from queue and start processing
        self.processing_queue.remove(next_batch)
        next_batch.status = "processing"
        
        # Process batch
        asyncio.create_task(self._process_batch(next_batch))
        
    async def _process_batch(self, batch_job: BatchJob):
        """Process a batch of videos with intelligent optimizations"""
        try:
            logger.info(f"Starting batch processing for job {batch_job.id}")
            start_time = datetime.now()
            
            # Initialize security monitoring if enabled
            if self.enable_security and self.security_manager and hasattr(batch_job, 'security_context'):
                await self.security_manager.monitor_batch_execution(
                    batch_job.id,
                    batch_job.security_context,
                    {
                        'status': 'starting',
                        'video_count': len(batch_job.videos),
                        'start_time': start_time.isoformat()
                    }
                )
            
            # Group videos by patterns for efficient processing
            video_groups = await self.pattern_grouper.group_videos(
                batch_job.videos,
                max_groups=self.max_parallel_jobs
            )
            
            # Initialize shared learning context
            shared_context = {
                'patterns': [],
                'optimizations': {},
                'style_profile': None,
                'platform_insights': {}
            }
            
            # Process each group in parallel
            group_results = []
            for group_id, group_videos in video_groups.items():
                group_result = asyncio.create_task(
                    self._process_video_group(
                        group_videos,
                        batch_job,
                        shared_context,
                        group_id
                    )
                )
                group_results.append(group_result)
                
            # Wait for all groups to complete
            all_results = await asyncio.gather(*group_results)
            
            # Flatten results
            video_results = []
            for group_result in all_results:
                video_results.extend(group_result)
                
            # Apply cross-pollination if enabled
            if self.enable_cross_learning:
                video_results = await self.cross_pollinator.pollinate_results(
                    video_results,
                    shared_context
                )
                
            # Update batch learning
            await self.batch_learner.update_from_batch(
                video_results,
                batch_job.platform_target
            )
            
            # Correlate results and generate insights
            batch_insights = await self._correlate_batch_results(
                video_results,
                batch_job
            )
            
            # Update job results
            batch_job.results = {
                'video_results': video_results,
                'batch_insights': batch_insights,
                'processing_time': (datetime.now() - start_time).total_seconds(),
                'shared_patterns': shared_context['patterns'],
                'optimization_profile': shared_context['optimizations']
            }
            
            batch_job.status = "completed"
            batch_job.progress = 1.0
            
            # Move to completed
            self.completed_jobs.append(batch_job)
            
            logger.info(f"Completed batch job {batch_job.id} in {batch_job.results['processing_time']:.2f}s")
            
        except Exception as e:
            logger.error(f"Error processing batch {batch_job.id}: {e}")
            batch_job.status = "failed"
            batch_job.results['error'] = str(e)
            
        finally:
            # Clean up resources
            await self.resource_optimizer.release_batch_resources(batch_job.id)
            
            # Process next batch if available
            asyncio.create_task(self._process_next_batch())
            
    async def _process_video_group(
        self,
        videos: List[str],
        batch_job: BatchJob,
        shared_context: Dict[str, Any],
        group_id: str
    ) -> List[ProcessingResult]:
        """Process a group of similar videos together"""
        results = []
        
        # Allocate resources for group
        allocated_resources = await self.resource_optimizer.allocate_for_group(
            len(videos),
            batch_job.optimization_profile
        )
        
        try:
            # Extract shared features once for the group
            shared_features = await self._extract_group_features(videos)
            
            # Cache shared features
            self.cache_manager.store_group_features(group_id, shared_features)
            
            # Process each video with shared context
            for idx, video_path in enumerate(videos):
                # Update progress
                video_progress = idx / len(videos)
                group_progress = float(group_id.split('_')[1]) / len(videos)
                batch_job.progress = (group_progress + video_progress / len(videos))
                
                # Process video with shared features
                result = await self._process_single_video(
                    video_path,
                    batch_job,
                    shared_context,
                    shared_features,
                    allocated_resources
                )
                
                results.append(result)
                
                # Update shared context with learnings
                if result.success_score > 0.8:
                    shared_context['patterns'].extend(result.patterns_detected)
                    
        finally:
            # Release group resources
            await self.resource_optimizer.release_group_resources(group_id)
            
        return results
        
    async def _process_single_video(
        self,
        video_path: str,
        batch_job: BatchJob,
        shared_context: Dict[str, Any],
        shared_features: Dict[str, Any],
        resources: Dict[str, Any]
    ) -> ProcessingResult:
        """Process a single video with shared context"""
        start_time = datetime.now()
        
        try:
            # Use cached features if available
            cached_features = self.cache_manager.get_video_features(video_path)
            if cached_features:
                features = cached_features
            else:
                # Extract features with resource limits
                features = await self._extract_video_features(
                    video_path,
                    resources
                )
                self.cache_manager.store_video_features(video_path, features)
                
            # Apply learnings from shared context
            if shared_context['patterns']:
                features = self._apply_shared_patterns(
                    features,
                    shared_context['patterns']
                )
                
            # Analyze with intake system (if available)
            if self.intake_system and (not hasattr(self.intake_system, '_defer_ml_init') or self.intake_system._ml_initialized):
                analysis_results = await self.intake_system.analyze_with_context(
                    video_path,
                    features,
                    shared_context
                )
            else:
                # Fallback analysis if intake system isn't available
                logger.debug("Intake system not available, using fallback analysis")
                analysis_results = {
                    'success_score': 0.5,
                    'patterns': [],
                    'shared_insights': []
                }
            
            # Generate optimizations
            optimizations = await self._generate_optimizations(
                analysis_results,
                batch_job.platform_target,
                shared_context
            )
            
            # Create result
            result = ProcessingResult(
                video_path=video_path,
                success_score=analysis_results.get('success_score', 0.5),
                patterns_detected=analysis_results.get('patterns', []),
                optimization_applied=optimizations,
                processing_time=(datetime.now() - start_time).total_seconds(),
                shared_insights=analysis_results.get('shared_insights', [])
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing video {video_path}: {e}")
            return ProcessingResult(
                video_path=video_path,
                success_score=0.0,
                patterns_detected=[],
                optimization_applied={},
                processing_time=(datetime.now() - start_time).total_seconds(),
                shared_insights=[]
            )
            
    async def _extract_group_features(
        self,
        videos: List[str]
    ) -> Dict[str, Any]:
        """Extract shared features from a group of videos"""
        # This would extract common features like style, color palette, etc.
        # Placeholder for now
        return {
            'style_profile': {},
            'common_patterns': [],
            'audio_profile': {}
        }
        
    async def _extract_video_features(
        self,
        video_path: str,
        resources: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract features from a single video with resource constraints"""
        # This would use the feature extractors with resource limits
        # Placeholder for now
        return {
            'visual_features': {},
            'audio_features': {},
            'temporal_features': {}
        }
        
    def _apply_shared_patterns(
        self,
        features: Dict[str, Any],
        shared_patterns: List[str]
    ) -> Dict[str, Any]:
        """Apply learned patterns to video features"""
        # This would modify features based on successful patterns
        features['enhanced_patterns'] = shared_patterns
        return features
        
    async def _generate_optimizations(
        self,
        analysis_results: Dict[str, Any],
        platform_target: str,
        shared_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate optimization recommendations"""
        optimizations = {
            'platform_specific': {},
            'general': {},
            'from_batch_learning': []
        }
        
        # Add platform-specific optimizations
        if platform_target != "general":
            optimizations['platform_specific'] = {
                'duration': self._get_optimal_duration(platform_target),
                'aspect_ratio': self._get_platform_aspect_ratio(platform_target),
                'features': self._get_platform_features(platform_target)
            }
            
        # Add learnings from batch
        if shared_context.get('optimizations'):
            optimizations['from_batch_learning'] = shared_context['optimizations']
            
        return optimizations
        
    async def _correlate_batch_results(
        self,
        video_results: List[ProcessingResult],
        batch_job: BatchJob
    ) -> Dict[str, Any]:
        """Correlate results across the batch to find insights"""
        insights = {
            'average_success_score': np.mean([r.success_score for r in video_results]),
            'common_patterns': self._find_common_patterns(video_results),
            'optimization_impact': self._analyze_optimization_impact(video_results),
            'batch_recommendations': [],
            'series_insights': None
        }
        
        # Add series-specific insights
        if batch_job.group_id:
            insights['series_insights'] = {
                'consistency_score': self._calculate_series_consistency(video_results),
                'style_evolution': self._analyze_style_evolution(video_results),
                'recommended_order': self._optimize_series_order(video_results)
            }
            
        # Generate batch-wide recommendations
        if insights['average_success_score'] < 0.7:
            insights['batch_recommendations'].append(
                "Consider applying the top performing patterns across all videos"
            )
            
        return insights
        
    def _find_common_patterns(
        self,
        results: List[ProcessingResult]
    ) -> List[str]:
        """Find patterns common across multiple videos"""
        pattern_counts = {}
        for result in results:
            for pattern in result.patterns_detected:
                pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
                
        # Return patterns found in >50% of videos
        threshold = len(results) * 0.5
        return [p for p, count in pattern_counts.items() if count >= threshold]
        
    def _analyze_optimization_impact(
        self,
        results: List[ProcessingResult]
    ) -> Dict[str, float]:
        """Analyze impact of different optimizations"""
        # Placeholder - would analyze which optimizations correlated with success
        return {
            'pattern_application': 0.15,  # 15% improvement
            'platform_optimization': 0.20,  # 20% improvement
            'batch_learning': 0.10  # 10% improvement
        }
        
    def _calculate_series_consistency(
        self,
        results: List[ProcessingResult]
    ) -> float:
        """Calculate consistency score for series content"""
        # Placeholder - would analyze style/pattern consistency
        return 0.85
        
    def _analyze_style_evolution(
        self,
        results: List[ProcessingResult]
    ) -> Dict[str, Any]:
        """Analyze how style evolves across series"""
        # Placeholder
        return {
            'style_changes': [],
            'evolution_score': 0.7
        }
        
    def _optimize_series_order(
        self,
        results: List[ProcessingResult]
    ) -> List[int]:
        """Optimize order of series videos for maximum engagement"""
        # Sort by success score for now
        sorted_indices = sorted(
            range(len(results)),
            key=lambda i: results[i].success_score,
            reverse=True
        )
        return sorted_indices
        
    def _get_optimal_duration(self, platform: str) -> Tuple[float, float]:
        """Get optimal duration range for platform"""
        durations = {
            'tiktok': (15, 60),
            'youtube': (30, 60),
            'instagram': (15, 90),
            'twitter': (15, 140)
        }
        return durations.get(platform, (15, 180))
        
    def _get_platform_aspect_ratio(self, platform: str) -> str:
        """Get optimal aspect ratio for platform"""
        ratios = {
            'tiktok': '9:16',
            'youtube': '16:9',
            'instagram': '9:16',
            'twitter': '16:9'
        }
        return ratios.get(platform, '16:9')
        
    def _get_platform_features(self, platform: str) -> List[str]:
        """Get platform-specific features to optimize"""
        features = {
            'tiktok': ['music_sync', 'quick_cuts', 'trending_audio'],
            'youtube': ['retention_hooks', 'thumbnail_moments', 'end_screen'],
            'instagram': ['visual_quality', 'first_frame', 'loop_worthy'],
            'twitter': ['conversation_starter', 'shareable_moment', 'text_overlay']
        }
        return features.get(platform, [])
        
    async def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a batch job"""
        job = self.active_jobs.get(batch_id)
        if not job:
            # Check completed jobs
            for completed_job in self.completed_jobs:
                if completed_job.id == batch_id:
                    job = completed_job
                    break
                    
        if not job:
            return None
            
        return {
            'id': job.id,
            'status': job.status,
            'progress': job.progress,
            'video_count': len(job.videos),
            'created_at': job.created_at.isoformat(),
            'platform_target': job.platform_target,
            'results': job.results if job.status == 'completed' else None
        }
        
    async def cancel_batch(self, batch_id: str) -> bool:
        """Cancel a batch job"""
        job = self.active_jobs.get(batch_id)
        if not job:
            return False
            
        if job.status == 'processing':
            # Would need to implement actual cancellation logic
            logger.warning(f"Cancelling active job {batch_id} not fully implemented")
            
        job.status = 'cancelled'
        self.processing_queue = [j for j in self.processing_queue if j.id != batch_id]
        
        return True
        
    async def cleanup(self):
        """Clean up resources"""
        self.thread_pool.shutdown(wait=True)
        self.process_pool.shutdown(wait=True)
        await self.cache_manager.cleanup()
        
        # Clean up security manager if enabled
        if self.enable_security and self.security_manager:
            await self.security_manager.cleanup()
            
        logger.info("Batch processor cleanup completed")