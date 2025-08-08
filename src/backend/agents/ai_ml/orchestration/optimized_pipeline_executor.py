"""
Optimized Pipeline Executor for AI Video Processing
==================================================

Implements efficient execution of the 52 AI systems with intelligent
resource management, parallel processing, and error handling.

Key Features:
- Parallel execution within stages
- Dynamic resource allocation
- Intelligent fallback mechanisms
- Real-time performance monitoring
- Data flow optimization
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import psutil
import json
from pathlib import Path

from .ai_pipeline_config import (
    AIPipelineConfiguration, 
    PipelineStage, 
    AISystemConfig,
    get_pipeline_configuration
)

logger = logging.getLogger(__name__)


@dataclass
class SystemResult:
    """Result from AI system execution."""
    system_id: int
    system_name: str
    success: bool
    outputs: Dict[str, Any] = field(default_factory=dict)
    execution_time: float = 0.0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StageResult:
    """Result from pipeline stage execution."""
    stage: PipelineStage
    success: bool
    execution_time: float
    system_results: List[SystemResult] = field(default_factory=list)
    aggregated_outputs: Dict[str, Any] = field(default_factory=dict)
    error_count: int = 0


@dataclass
class PipelineExecutionContext:
    """Execution context for pipeline processing."""
    job_id: str
    video_path: str
    user_id: str
    platform_targets: List[str]
    processing_options: Dict[str, Any] = field(default_factory=dict)
    
    # Data flow between systems
    shared_data: Dict[str, Any] = field(default_factory=dict)
    system_outputs: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    
    # Performance tracking
    start_time: float = field(default_factory=lambda: time.time())
    stage_timings: Dict[PipelineStage, float] = field(default_factory=dict)
    total_systems_executed: int = 0
    
    # Resource tracking
    gpu_memory_used: float = 0.0
    cpu_peak_usage: float = 0.0
    
    def add_system_output(self, system_id: int, outputs: Dict[str, Any]):
        """Add system outputs to shared context."""
        self.system_outputs[system_id] = outputs
        # Merge into shared data for easy access
        self.shared_data.update(outputs)


class OptimizedPipelineExecutor:
    """
    Optimized executor for AI pipeline with intelligent resource management.
    """
    
    def __init__(self, 
                 max_workers: int = 8,
                 gpu_memory_limit: float = 0.8,
                 enable_monitoring: bool = True):
        """
        Initialize the optimized pipeline executor.
        
        Args:
            max_workers: Maximum parallel workers
            gpu_memory_limit: GPU memory usage limit (0.0-1.0)
            enable_monitoring: Enable performance monitoring
        """
        self.config = get_pipeline_configuration()
        self.max_workers = max_workers
        self.gpu_memory_limit = gpu_memory_limit
        self.enable_monitoring = enable_monitoring
        
        # Thread pool for parallel execution
        self.thread_pool = ThreadPoolExecutor(max_workers=max_workers)
        
        # AI system executors (mocked for now)
        self.system_executors = self._initialize_system_executors()
        
        # Performance metrics
        self.performance_metrics = {
            'total_executions': 0,
            'successful_executions': 0,
            'average_execution_time': 0.0,
            'stage_performance': {stage: {'avg_time': 0.0, 'success_rate': 0.0} 
                                 for stage in PipelineStage},
            'system_performance': {}
        }
        
        # Resource monitoring
        self.resource_monitor = ResourceMonitor() if enable_monitoring else None
        
        logger.info("🚀 Optimized Pipeline Executor initialized")
        logger.info(f"⚡ Max parallel workers: {max_workers}")
        logger.info(f"🎮 GPU memory limit: {gpu_memory_limit * 100}%")
    
    async def execute_pipeline(self, context: PipelineExecutionContext) -> Dict[str, Any]:
        """
        Execute the complete AI pipeline for video processing.
        
        Args:
            context: Pipeline execution context
            
        Returns:
            Complete pipeline results including all AI system outputs
        """
        logger.info(f"🎬 Starting pipeline execution for job: {context.job_id}")
        logger.info(f"📹 Video: {context.video_path}")
        logger.info(f"🎯 Target platforms: {context.platform_targets}")
        
        pipeline_start = time.time()
        stage_results = []
        
        try:
            # Execute each pipeline stage in order
            execution_plan = self.config.get_execution_plan()
            
            for stage, parallel_groups in execution_plan:
                logger.info(f"\n📊 Executing {stage.stage_name.upper()} stage...")
                
                stage_result = await self._execute_stage(
                    stage, 
                    parallel_groups, 
                    context
                )
                
                stage_results.append(stage_result)
                
                # Check stage success
                if not stage_result.success:
                    logger.error(f"❌ Stage {stage.stage_name} failed with {stage_result.error_count} errors")
                    if stage in [PipelineStage.INTAKE, PipelineStage.ANALYSIS]:
                        # Critical stages - stop pipeline
                        raise Exception(f"Critical stage {stage.stage_name} failed")
                
                # Log stage performance
                logger.info(f"✅ Stage {stage.stage_name} completed in {stage_result.execution_time:.2f}s")
                context.stage_timings[stage] = stage_result.execution_time
            
            # Calculate total execution time
            total_time = time.time() - pipeline_start
            
            # Compile final results
            results = self._compile_pipeline_results(context, stage_results, total_time)
            
            # Update performance metrics
            self._update_performance_metrics(context, stage_results, total_time, True)
            
            logger.info(f"🎉 Pipeline execution completed in {total_time:.2f}s")
            logger.info(f"📈 Total systems executed: {context.total_systems_executed}")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Pipeline execution failed: {e}")
            logger.error(traceback.format_exc())
            
            total_time = time.time() - pipeline_start
            self._update_performance_metrics(context, stage_results, total_time, False)
            
            return {
                'success': False,
                'error': str(e),
                'execution_time': total_time,
                'stage_results': [self._stage_result_to_dict(sr) for sr in stage_results],
                'job_id': context.job_id
            }
    
    async def _execute_stage(self, 
                           stage: PipelineStage, 
                           parallel_groups: List[List[int]], 
                           context: PipelineExecutionContext) -> StageResult:
        """Execute a single pipeline stage with parallel groups."""
        stage_start = time.time()
        all_system_results = []
        error_count = 0
        
        # Execute each parallel group
        for group_idx, system_group in enumerate(parallel_groups):
            if not system_group:
                continue
                
            logger.info(f"  🔄 Executing parallel group {group_idx + 1} with {len(system_group)} systems")
            
            # Check resource availability before executing group
            if self.resource_monitor:
                await self._wait_for_resources(len(system_group))
            
            # Execute systems in parallel
            group_results = await self._execute_parallel_systems(system_group, context)
            
            # Process results
            for result in group_results:
                all_system_results.append(result)
                
                if result.success:
                    # Add outputs to context for downstream systems
                    context.add_system_output(result.system_id, result.outputs)
                    context.total_systems_executed += 1
                else:
                    error_count += 1
                    logger.error(f"    ❌ System {result.system_name} failed: {result.error_message}")
        
        # Aggregate stage outputs
        aggregated_outputs = self._aggregate_stage_outputs(stage, all_system_results)
        
        stage_time = time.time() - stage_start
        
        return StageResult(
            stage=stage,
            success=error_count == 0 or error_count < len(all_system_results) * 0.3,  # Allow 30% failure
            execution_time=stage_time,
            system_results=all_system_results,
            aggregated_outputs=aggregated_outputs,
            error_count=error_count
        )
    
    async def _execute_parallel_systems(self, 
                                      system_ids: List[int], 
                                      context: PipelineExecutionContext) -> List[SystemResult]:
        """Execute multiple AI systems in parallel."""
        tasks = []
        
        for system_id in system_ids:
            if system_id not in self.config.systems:
                continue
                
            config = self.config.systems[system_id]
            
            # Check dependencies are satisfied
            if self._check_dependencies(config, context):
                task = asyncio.create_task(
                    self._execute_single_system(config, context)
                )
                tasks.append(task)
            else:
                # Create failure result for missing dependencies
                tasks.append(asyncio.create_task(
                    self._create_dependency_failure(config)
                ))
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        system_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # Create error result
                system_id = system_ids[i]
                config = self.config.systems.get(system_id)
                system_results.append(SystemResult(
                    system_id=system_id,
                    system_name=config.name if config else f"System {system_id}",
                    success=False,
                    error_message=str(result),
                    execution_time=0.0
                ))
            else:
                system_results.append(result)
        
        return system_results
    
    async def _execute_single_system(self, 
                                   config: AISystemConfig, 
                                   context: PipelineExecutionContext) -> SystemResult:
        """Execute a single AI system with error handling and retries."""
        system_start = time.time()
        
        logger.debug(f"    🤖 Executing {config.name} (ID: {config.system_id})")
        
        # Prepare inputs from dependencies
        inputs = self._prepare_system_inputs(config, context)
        
        # Try execution with retries
        for attempt in range(config.retry_count):
            try:
                # Get executor for this system
                executor = self.system_executors.get(config.system_id)
                if not executor:
                    # Mock execution for systems without real executors
                    outputs = await self._mock_system_execution(config, inputs, context)
                else:
                    # Real execution
                    outputs = await asyncio.wait_for(
                        executor(inputs, context),
                        timeout=config.timeout_seconds
                    )
                
                execution_time = time.time() - system_start
                
                return SystemResult(
                    system_id=config.system_id,
                    system_name=config.name,
                    success=True,
                    outputs=outputs,
                    execution_time=execution_time,
                    metadata={
                        'attempt': attempt + 1,
                        'gpu_used': config.gpu_required,
                        'memory_mb': config.memory_mb
                    }
                )
                
            except asyncio.TimeoutError:
                logger.warning(f"    ⏱️ System {config.name} timed out (attempt {attempt + 1})")
                if attempt < config.retry_count - 1:
                    await asyncio.sleep(1)  # Brief pause before retry
                    continue
                else:
                    return SystemResult(
                        system_id=config.system_id,
                        system_name=config.name,
                        success=False,
                        error_message=f"Timeout after {config.timeout_seconds}s",
                        execution_time=time.time() - system_start
                    )
                    
            except Exception as e:
                logger.warning(f"    ⚠️ System {config.name} error (attempt {attempt + 1}): {e}")
                
                # Try fallback systems if available
                if config.fallback_systems and attempt == config.retry_count - 1:
                    for fallback_id in config.fallback_systems:
                        fallback_result = await self._try_fallback_system(
                            fallback_id, inputs, context
                        )
                        if fallback_result.success:
                            return fallback_result
                
                if attempt < config.retry_count - 1:
                    await asyncio.sleep(1)
                    continue
                else:
                    return SystemResult(
                        system_id=config.system_id,
                        system_name=config.name,
                        success=False,
                        error_message=str(e),
                        execution_time=time.time() - system_start
                    )
    
    def _check_dependencies(self, config: AISystemConfig, context: PipelineExecutionContext) -> bool:
        """Check if all dependencies for a system are satisfied."""
        for dep_id in config.dependencies:
            if dep_id not in context.system_outputs:
                logger.warning(f"Missing dependency {dep_id} for system {config.system_id}")
                return False
        return True
    
    def _prepare_system_inputs(self, 
                             config: AISystemConfig, 
                             context: PipelineExecutionContext) -> Dict[str, Any]:
        """Prepare inputs for a system from dependency outputs."""
        inputs = {
            'video_path': context.video_path,
            'job_id': context.job_id,
            'user_id': context.user_id,
            'platform_targets': context.platform_targets,
            'processing_options': context.processing_options
        }
        
        # Add outputs from dependencies
        for dep_id in config.dependencies:
            if dep_id in context.system_outputs:
                dep_outputs = context.system_outputs[dep_id]
                inputs[f'system_{dep_id}_outputs'] = dep_outputs
                # Also merge specific outputs
                inputs.update(dep_outputs)
        
        return inputs
    
    async def _mock_system_execution(self, 
                                   config: AISystemConfig, 
                                   inputs: Dict[str, Any],
                                   context: PipelineExecutionContext) -> Dict[str, Any]:
        """Mock execution for systems without real implementations."""
        # Simulate processing time
        await asyncio.sleep(min(0.5, config.timeout_seconds / 10))
        
        # Generate mock outputs based on system type
        outputs = {}
        
        for output_key in config.outputs:
            if 'score' in output_key:
                outputs[output_key] = 0.75 + (config.system_id % 10) * 0.02
            elif 'timeline' in output_key or 'segments' in output_key:
                outputs[output_key] = [
                    {'start': i * 10, 'end': (i + 1) * 10, 'value': 0.8}
                    for i in range(5)
                ]
            elif 'recommendations' in output_key:
                outputs[output_key] = [
                    f"Recommendation {i+1} from {config.name}"
                    for i in range(3)
                ]
            else:
                outputs[output_key] = f"Mock output from {config.name}"
        
        return outputs
    
    async def _try_fallback_system(self, 
                                 fallback_id: int, 
                                 inputs: Dict[str, Any],
                                 context: PipelineExecutionContext) -> SystemResult:
        """Try executing a fallback system."""
        if fallback_id not in self.config.systems:
            return SystemResult(
                system_id=fallback_id,
                system_name=f"Fallback System {fallback_id}",
                success=False,
                error_message="Fallback system not found"
            )
        
        fallback_config = self.config.systems[fallback_id]
        logger.info(f"    🔄 Trying fallback system: {fallback_config.name}")
        
        return await self._execute_single_system(fallback_config, context)
    
    async def _create_dependency_failure(self, config: AISystemConfig) -> SystemResult:
        """Create a failure result for missing dependencies."""
        return SystemResult(
            system_id=config.system_id,
            system_name=config.name,
            success=False,
            error_message="Missing required dependencies",
            execution_time=0.0
        )
    
    def _aggregate_stage_outputs(self, 
                               stage: PipelineStage, 
                               system_results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate outputs from all systems in a stage."""
        aggregated = {
            'stage': stage.stage_name,
            'successful_systems': sum(1 for r in system_results if r.success),
            'total_systems': len(system_results)
        }
        
        # Stage-specific aggregation
        if stage == PipelineStage.ANALYSIS:
            # Aggregate analysis results
            aggregated['scene_analysis'] = self._aggregate_scene_analysis(system_results)
            aggregated['audio_analysis'] = self._aggregate_audio_analysis(system_results)
            aggregated['emotion_analysis'] = self._aggregate_emotion_analysis(system_results)
            
        elif stage == PipelineStage.CLIP_SELECTION:
            # Aggregate clip selection results
            aggregated['selected_clips'] = self._aggregate_clip_selections(system_results)
            aggregated['viral_scores'] = self._aggregate_viral_scores(system_results)
            
        elif stage == PipelineStage.ENHANCEMENT:
            # Aggregate enhancement results
            aggregated['visual_enhancements'] = self._aggregate_visual_enhancements(system_results)
            aggregated['audio_enhancements'] = self._aggregate_audio_enhancements(system_results)
            
        elif stage == PipelineStage.EXPORT:
            # Aggregate export results
            aggregated['export_configs'] = self._aggregate_export_configs(system_results)
            aggregated['quality_metrics'] = self._aggregate_quality_metrics(system_results)
        
        return aggregated
    
    def _aggregate_scene_analysis(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate scene analysis from multiple systems."""
        scene_data = {
            'scene_changes': [],
            'detected_objects': [],
            'actions': [],
            'classifications': []
        }
        
        for result in results:
            if result.success and result.outputs:
                if 'scene_changes' in result.outputs:
                    scene_data['scene_changes'].extend(result.outputs['scene_changes'])
                if 'detected_objects' in result.outputs:
                    scene_data['detected_objects'].extend(result.outputs['detected_objects'])
                if 'detected_actions' in result.outputs:
                    scene_data['actions'].extend(result.outputs['detected_actions'])
                if 'scene_categories' in result.outputs:
                    scene_data['classifications'].extend(result.outputs['scene_categories'])
        
        return scene_data
    
    def _aggregate_audio_analysis(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate audio analysis results."""
        audio_data = {
            'transcript': "",
            'audio_features': {},
            'music_segments': [],
            'speech_clarity': 0.0
        }
        
        for result in results:
            if result.success and result.outputs:
                if 'transcript' in result.outputs:
                    audio_data['transcript'] = result.outputs['transcript']
                if 'audio_features' in result.outputs:
                    audio_data['audio_features'].update(result.outputs['audio_features'])
                if 'speech_clarity' in result.outputs:
                    audio_data['speech_clarity'] = result.outputs['speech_clarity']
        
        return audio_data
    
    def _aggregate_emotion_analysis(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate emotion analysis results."""
        emotion_data = {
            'emotion_timeline': [],
            'dominant_emotions': [],
            'emotional_peaks': []
        }
        
        for result in results:
            if result.success and result.system_id == 3:  # Face Emotion System
                if 'emotion_timeline' in result.outputs:
                    emotion_data['emotion_timeline'] = result.outputs['emotion_timeline']
                if 'face_detections' in result.outputs:
                    emotion_data['face_count'] = len(result.outputs['face_detections'])
        
        return emotion_data
    
    def _aggregate_clip_selections(self, results: List[SystemResult]) -> List[Dict[str, Any]]:
        """Aggregate clip selections from multiple systems."""
        clips = []
        
        for result in results:
            if result.success and result.system_id == 2:  # Intelligent Clip Selector
                if 'potential_clips' in result.outputs:
                    clips.extend(result.outputs['potential_clips'])
        
        # Sort by score and deduplicate
        seen = set()
        unique_clips = []
        for clip in sorted(clips, key=lambda x: x.get('score', 0), reverse=True):
            clip_key = (clip.get('start_time', 0), clip.get('end_time', 0))
            if clip_key not in seen:
                seen.add(clip_key)
                unique_clips.append(clip)
        
        return unique_clips[:10]  # Top 10 clips
    
    def _aggregate_viral_scores(self, results: List[SystemResult]) -> Dict[str, float]:
        """Aggregate viral scores from prediction systems."""
        scores = {}
        
        for result in results:
            if result.success and 'viral_scores' in result.outputs:
                scores.update(result.outputs['viral_scores'])
        
        return scores
    
    def _aggregate_visual_enhancements(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate visual enhancement recommendations."""
        enhancements = {
            'color_corrections': {},
            'effects': [],
            'thumbnails': [],
            'style_parameters': {}
        }
        
        for result in results:
            if result.success and result.outputs:
                if 'color_corrections' in result.outputs:
                    enhancements['color_corrections'].update(result.outputs['color_corrections'])
                if 'effect_recommendations' in result.outputs:
                    enhancements['effects'].extend(result.outputs['effect_recommendations'])
                if 'thumbnail_candidates' in result.outputs:
                    enhancements['thumbnails'].extend(result.outputs['thumbnail_candidates'])
        
        return enhancements
    
    def _aggregate_audio_enhancements(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate audio enhancement data."""
        return {
            'noise_reduction': True,
            'volume_normalization': True,
            'music_ducking': True
        }
    
    def _aggregate_export_configs(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate platform-specific export configurations."""
        configs = {}
        
        for result in results:
            if result.success and result.system_id == 14:  # Platform Intelligence
                if 'platform_optimizations' in result.outputs:
                    configs.update(result.outputs['platform_optimizations'])
        
        return configs
    
    def _aggregate_quality_metrics(self, results: List[SystemResult]) -> Dict[str, Any]:
        """Aggregate quality metrics from assessment systems."""
        metrics = {
            'vmaf_score': 0.0,
            'quality_score': 0.0,
            'bitrate_recommendations': {}
        }
        
        for result in results:
            if result.success and result.outputs:
                if 'vmaf_scores' in result.outputs:
                    metrics['vmaf_score'] = result.outputs['vmaf_scores']
                if 'optimal_bitrates' in result.outputs:
                    metrics['bitrate_recommendations'] = result.outputs['optimal_bitrates']
        
        return metrics
    
    async def _wait_for_resources(self, num_systems: int):
        """Wait for sufficient resources before executing systems."""
        if not self.resource_monitor:
            return
        
        max_wait = 30  # Maximum 30 seconds wait
        start_wait = time.time()
        
        while time.time() - start_wait < max_wait:
            resources = self.resource_monitor.get_current_resources()
            
            # Check if resources are available
            if (resources['cpu_usage'] < 80 and 
                resources['memory_usage'] < 85 and
                resources['gpu_memory_usage'] < self.gpu_memory_limit * 100):
                return
            
            logger.debug("Waiting for resources to become available...")
            await asyncio.sleep(1)
        
        logger.warning("Resource wait timeout - proceeding anyway")
    
    def _compile_pipeline_results(self, 
                                context: PipelineExecutionContext,
                                stage_results: List[StageResult],
                                total_time: float) -> Dict[str, Any]:
        """Compile final pipeline results."""
        # Find key outputs
        selected_clips = []
        viral_scores = {}
        export_configs = {}
        quality_metrics = {}
        
        for stage_result in stage_results:
            if stage_result.stage == PipelineStage.CLIP_SELECTION:
                selected_clips = stage_result.aggregated_outputs.get('selected_clips', [])
                viral_scores = stage_result.aggregated_outputs.get('viral_scores', {})
            elif stage_result.stage == PipelineStage.EXPORT:
                export_configs = stage_result.aggregated_outputs.get('export_configs', {})
                quality_metrics = stage_result.aggregated_outputs.get('quality_metrics', {})
        
        return {
            'success': True,
            'job_id': context.job_id,
            'video_path': context.video_path,
            'execution_time': total_time,
            'selected_clips': selected_clips,
            'viral_scores': viral_scores,
            'export_configurations': export_configs,
            'quality_metrics': quality_metrics,
            'stage_timings': {
                stage.stage_name: timing 
                for stage, timing in context.stage_timings.items()
            },
            'systems_executed': context.total_systems_executed,
            'ai_insights': self._extract_ai_insights(stage_results),
            'performance_metrics': {
                'cpu_peak': context.cpu_peak_usage,
                'gpu_memory_peak': context.gpu_memory_used,
                'processing_speed': 'fast' if total_time < 180 else 'normal'
            }
        }
    
    def _extract_ai_insights(self, stage_results: List[StageResult]) -> Dict[str, Any]:
        """Extract key AI insights from all stage results."""
        insights = {
            'content_type': 'video',
            'viral_potential': 'high',
            'key_moments': [],
            'improvement_suggestions': [],
            'platform_recommendations': {}
        }
        
        # Extract insights from different stages
        for stage_result in stage_results:
            if stage_result.stage == PipelineStage.ANALYSIS:
                # Extract analysis insights
                scene_data = stage_result.aggregated_outputs.get('scene_analysis', {})
                if scene_data.get('classifications'):
                    insights['content_categories'] = scene_data['classifications'][:3]
                
                emotion_data = stage_result.aggregated_outputs.get('emotion_analysis', {})
                if emotion_data.get('dominant_emotions'):
                    insights['emotional_tone'] = emotion_data['dominant_emotions'][:3]
            
            elif stage_result.stage == PipelineStage.ENHANCEMENT:
                # Extract enhancement suggestions
                for system_result in stage_result.system_results:
                    if system_result.success and 'optimization_suggestions' in system_result.outputs:
                        insights['improvement_suggestions'].extend(
                            system_result.outputs['optimization_suggestions'][:2]
                        )
        
        return insights
    
    def _stage_result_to_dict(self, stage_result: StageResult) -> Dict[str, Any]:
        """Convert stage result to dictionary."""
        return {
            'stage': stage_result.stage.stage_name,
            'success': stage_result.success,
            'execution_time': stage_result.execution_time,
            'systems_executed': len(stage_result.system_results),
            'errors': stage_result.error_count
        }
    
    def _update_performance_metrics(self, 
                                  context: PipelineExecutionContext,
                                  stage_results: List[StageResult],
                                  total_time: float,
                                  success: bool):
        """Update executor performance metrics."""
        self.performance_metrics['total_executions'] += 1
        
        if success:
            self.performance_metrics['successful_executions'] += 1
        
        # Update average execution time
        total = self.performance_metrics['total_executions']
        current_avg = self.performance_metrics['average_execution_time']
        self.performance_metrics['average_execution_time'] = (
            (current_avg * (total - 1) + total_time) / total
        )
        
        # Update stage performance
        for stage_result in stage_results:
            stage_metrics = self.performance_metrics['stage_performance'][stage_result.stage]
            stage_total = stage_metrics.get('total', 0) + 1
            
            # Update average time
            current_avg = stage_metrics['avg_time']
            stage_metrics['avg_time'] = (
                (current_avg * (stage_total - 1) + stage_result.execution_time) / stage_total
            )
            
            # Update success rate
            if stage_result.success:
                current_rate = stage_metrics['success_rate']
                stage_metrics['success_rate'] = (
                    (current_rate * (stage_total - 1) + 1.0) / stage_total
                )
            
            stage_metrics['total'] = stage_total
    
    def _initialize_system_executors(self) -> Dict[int, Any]:
        """Initialize system executors (placeholder for real implementations)."""
        # In production, these would be real AI system executors
        # For now, returning empty dict to use mock execution
        return {}
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get detailed performance report."""
        return {
            'overall_metrics': self.performance_metrics,
            'pipeline_config': {
                'total_systems': len(self.config.systems),
                'stages': len(PipelineStage),
                'gpu_systems': len(self.config.get_gpu_systems()),
                'total_memory_mb': sum(self.config.get_memory_requirements().values())
            },
            'recommendations': self._generate_performance_recommendations()
        }
    
    def _generate_performance_recommendations(self) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []
        
        avg_time = self.performance_metrics['average_execution_time']
        if avg_time > 300:  # 5 minutes
            recommendations.append("Consider increasing parallel workers or GPU resources")
        
        success_rate = (self.performance_metrics['successful_executions'] / 
                       max(1, self.performance_metrics['total_executions']))
        if success_rate < 0.9:
            recommendations.append("Investigate failing systems and add more fallback options")
        
        # Check stage performance
        for stage, metrics in self.performance_metrics['stage_performance'].items():
            if metrics['avg_time'] > stage.target_seconds:
                recommendations.append(
                    f"Optimize {stage.stage_name} stage - exceeding {stage.target_seconds}s target"
                )
        
        return recommendations


class ResourceMonitor:
    """Monitor system resources for intelligent scheduling."""
    
    def __init__(self):
        self.last_check = time.time()
        self.cached_resources = {}
    
    def get_current_resources(self) -> Dict[str, float]:
        """Get current system resource usage."""
        # Cache for 1 second to avoid excessive checks
        if time.time() - self.last_check < 1.0:
            return self.cached_resources
        
        try:
            cpu_usage = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            
            resources = {
                'cpu_usage': cpu_usage,
                'memory_usage': memory.percent,
                'memory_available_mb': memory.available / (1024 * 1024),
                'gpu_memory_usage': self._get_gpu_memory_usage()
            }
            
            self.cached_resources = resources
            self.last_check = time.time()
            
            return resources
            
        except Exception as e:
            # Return default values if psutil fails
            return {
                'cpu_usage': 50.0,
                'memory_usage': 50.0,
                'memory_available_mb': 8192,
                'gpu_memory_usage': 50.0
            }
    
    def _get_gpu_memory_usage(self) -> float:
        """Get GPU memory usage percentage."""
        try:
            import nvidia_ml_py3 as nvml
            nvml.nvmlInit()
            handle = nvml.nvmlDeviceGetHandleByIndex(0)
            mem_info = nvml.nvmlDeviceGetMemoryInfo(handle)
            return (mem_info.used / mem_info.total) * 100
        except:
            # GPU monitoring not available
            return 0.0


# Singleton instance
_pipeline_executor = None

def get_pipeline_executor() -> OptimizedPipelineExecutor:
    """Get the singleton pipeline executor."""
    global _pipeline_executor
    if _pipeline_executor is None:
        _pipeline_executor = OptimizedPipelineExecutor()
    return _pipeline_executor