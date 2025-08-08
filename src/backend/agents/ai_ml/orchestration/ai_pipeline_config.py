"""
AI Pipeline Configuration for Auriel AI Video Processing
=======================================================

Defines the optimal execution order and data dependencies for all 52 AI systems
to process videos efficiently in under 5 minutes while maximizing quality.

Pipeline Stages:
1. INTAKE: Video validation and preprocessing
2. ANALYSIS: Multi-modal content analysis  
3. CLIP_SELECTION: Intelligent clip identification
4. ENHANCEMENT: Quality and viral optimization
5. EXPORT: Platform-specific optimization and export
"""

from enum import Enum
from typing import Dict, List, Set, Any, Optional, Tuple
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


class PipelineStage(Enum):
    """Pipeline execution stages with timing targets."""
    INTAKE = ("intake", 30)  # 30 seconds
    ANALYSIS = ("analysis", 60)  # 60 seconds
    CLIP_SELECTION = ("clip_selection", 45)  # 45 seconds
    ENHANCEMENT = ("enhancement", 90)  # 90 seconds
    EXPORT = ("export", 75)  # 75 seconds
    
    def __init__(self, stage_name: str, target_seconds: int):
        self.stage_name = stage_name
        self.target_seconds = target_seconds


class AISystemCategory(Enum):
    """AI system categories for organization."""
    CORE = "core"
    SCENE_MOTION = "scene_motion"
    TEXT_LANGUAGE = "text_language"
    VISUAL_ENHANCEMENT = "visual_enhancement"
    TREND_ANALYTICS = "trend_analytics"
    QUALITY_ASSESSMENT = "quality_assessment"
    AUDIO_SPECIALIZED = "audio_specialized"


@dataclass
class AISystemConfig:
    """Configuration for individual AI systems."""
    system_id: int
    name: str
    category: AISystemCategory
    stage: PipelineStage
    dependencies: Set[int] = field(default_factory=set)
    outputs: List[str] = field(default_factory=list)
    parallel_capable: bool = True
    gpu_required: bool = False
    memory_mb: int = 512
    timeout_seconds: int = 30
    retry_count: int = 3
    fallback_systems: List[int] = field(default_factory=list)


class AIPipelineConfiguration:
    """
    Master configuration for AI pipeline execution order and dependencies.
    Optimizes for <5 minute total processing time.
    """
    
    def __init__(self):
        """Initialize pipeline configuration with all 52 AI systems."""
        self.systems = self._initialize_ai_systems()
        self.stage_groups = self._organize_by_stages()
        self.execution_graph = self._build_execution_graph()
        
        logger.info("🚀 AI Pipeline Configuration initialized with 52 systems")
        self._log_pipeline_structure()
    
    def _initialize_ai_systems(self) -> Dict[int, AISystemConfig]:
        """Initialize all 52 AI systems with optimal configuration."""
        systems = {}
        
        # Stage 1: INTAKE - Video preprocessing and validation
        systems[1] = AISystemConfig(
            system_id=1,
            name="Intelligent Intake System",
            category=AISystemCategory.CORE,
            stage=PipelineStage.INTAKE,
            outputs=["video_metadata", "quality_metrics", "format_info"],
            gpu_required=True,
            memory_mb=2048,
            timeout_seconds=20
        )
        
        # Stage 2: ANALYSIS - Parallel multi-modal analysis
        
        # Core Analysis Systems (2-5) - Can run in parallel
        systems[2] = AISystemConfig(
            system_id=2,
            name="Intelligent Clip Selector",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["potential_clips", "scene_boundaries"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[3] = AISystemConfig(
            system_id=3,
            name="Face Emotion System",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["emotion_timeline", "face_detections"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[4] = AISystemConfig(
            system_id=4,
            name="Transcription Intelligence",
            category=AISystemCategory.TEXT_LANGUAGE,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["transcript", "speaker_segments"],
            gpu_required=True,
            memory_mb=2048
        )
        
        systems[5] = AISystemConfig(
            system_id=5,
            name="Pattern Recognition",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["visual_patterns", "audio_patterns"],
            gpu_required=True,
            memory_mb=1536
        )
        
        # Scene and Motion Intelligence (17-21) - Parallel group
        systems[17] = AISystemConfig(
            system_id=17,
            name="Scene Detection",
            category=AISystemCategory.SCENE_MOTION,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["scene_changes", "shot_types"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[18] = AISystemConfig(
            system_id=18,
            name="Object Detection",
            category=AISystemCategory.SCENE_MOTION,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["detected_objects", "object_timeline"],
            gpu_required=True,
            memory_mb=2048
        )
        
        systems[19] = AISystemConfig(
            system_id=19,
            name="Object Tracking",
            category=AISystemCategory.SCENE_MOTION,
            stage=PipelineStage.ANALYSIS,
            dependencies={18},  # Depends on object detection
            outputs=["object_tracks", "motion_vectors"],
            gpu_required=True,
            memory_mb=1536
        )
        
        systems[20] = AISystemConfig(
            system_id=20,
            name="Action Recognition",
            category=AISystemCategory.SCENE_MOTION,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["detected_actions", "gesture_timeline"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[21] = AISystemConfig(
            system_id=21,
            name="Scene Classification",
            category=AISystemCategory.SCENE_MOTION,
            stage=PipelineStage.ANALYSIS,
            dependencies={17},  # Depends on scene detection
            outputs=["scene_categories", "content_tags"],
            memory_mb=512
        )
        
        # Audio Intelligence (11, 48, 49)
        systems[11] = AISystemConfig(
            system_id=11,
            name="Audio Intelligence",
            category=AISystemCategory.AUDIO_SPECIALIZED,
            stage=PipelineStage.ANALYSIS,
            dependencies={1},
            outputs=["audio_features", "music_detection", "speech_clarity"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[48] = AISystemConfig(
            system_id=48,
            name="Audio Source Separation",
            category=AISystemCategory.AUDIO_SPECIALIZED,
            stage=PipelineStage.ANALYSIS,
            dependencies={11},
            outputs=["separated_tracks", "voice_isolation"],
            gpu_required=True,
            memory_mb=2048
        )
        
        systems[49] = AISystemConfig(
            system_id=49,
            name="Loop Detection",
            category=AISystemCategory.AUDIO_SPECIALIZED,
            stage=PipelineStage.ANALYSIS,
            dependencies={11},
            outputs=["audio_loops", "beat_patterns"],
            memory_mb=512
        )
        
        # Stage 3: CLIP_SELECTION - Intelligent clip identification
        
        systems[8] = AISystemConfig(
            system_id=8,
            name="Duration Intelligence",
            category=AISystemCategory.CORE,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={2, 3, 5, 17},  # Depends on initial analysis
            outputs=["optimal_durations", "clip_boundaries"],
            memory_mb=512
        )
        
        systems[9] = AISystemConfig(
            system_id=9,
            name="Pattern Database",
            category=AISystemCategory.CORE,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={5},
            outputs=["matched_patterns", "viral_templates"],
            memory_mb=1024
        )
        
        systems[13] = AISystemConfig(
            system_id=13,
            name="Quality Prediction",
            category=AISystemCategory.QUALITY_ASSESSMENT,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={1, 2},
            outputs=["quality_scores", "improvement_suggestions"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[15] = AISystemConfig(
            system_id=15,
            name="Viral Intelligence",
            category=AISystemCategory.TREND_ANALYTICS,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={2, 3, 5, 9, 36},  # Depends on patterns and trends
            outputs=["viral_scores", "viral_factors"],
            gpu_required=True,
            memory_mb=1536
        )
        
        # Trend Systems (36-37) - Run early for viral intelligence
        systems[36] = AISystemConfig(
            system_id=36,
            name="Trend Forecasting",
            category=AISystemCategory.TREND_ANALYTICS,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={5, 9},
            outputs=["trend_predictions", "viral_timing"],
            memory_mb=1024
        )
        
        systems[37] = AISystemConfig(
            system_id=37,
            name="Real-time Trend Detector",
            category=AISystemCategory.TREND_ANALYTICS,
            stage=PipelineStage.CLIP_SELECTION,
            dependencies={5},
            outputs=["current_trends", "trend_alignment"],
            memory_mb=512
        )
        
        # Stage 4: ENHANCEMENT - Quality and viral optimization
        
        systems[6] = AISystemConfig(
            system_id=6,
            name="Batch Processing",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={2, 8, 15},  # Process selected clips
            outputs=["batch_results", "processing_metrics"],
            gpu_required=True,
            memory_mb=2048
        )
        
        systems[10] = AISystemConfig(
            system_id=10,
            name="Intelligent Effects",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={2, 15},
            outputs=["effect_recommendations", "effect_parameters"],
            memory_mb=1024
        )
        
        systems[12] = AISystemConfig(
            system_id=12,
            name="Visual Learning",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={2, 13},
            outputs=["visual_improvements", "style_adjustments"],
            gpu_required=True,
            memory_mb=1536
        )
        
        # Visual Enhancement Systems (28-35)
        systems[28] = AISystemConfig(
            system_id=28,
            name="Thumbnail Intelligence",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={2, 3, 18},
            outputs=["thumbnail_candidates", "thumbnail_scores"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[29] = AISystemConfig(
            system_id=29,
            name="Color Grading",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={12},
            outputs=["color_corrections", "lut_parameters"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[30] = AISystemConfig(
            system_id=30,
            name="Visual Style Matcher",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={12, 29},
            outputs=["style_consistency", "style_transfers"],
            gpu_required=True,
            memory_mb=1536
        )
        
        systems[31] = AISystemConfig(
            system_id=31,
            name="Quality Optimizer",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={13, 29},
            outputs=["quality_enhancements", "sharpness_adjustments"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[32] = AISystemConfig(
            system_id=32,
            name="Aesthetic Scorer",
            category=AISystemCategory.VISUAL_ENHANCEMENT,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={12, 30},
            outputs=["aesthetic_scores", "composition_analysis"],
            memory_mb=512
        )
        
        # Text and Language Systems (22-27)
        systems[22] = AISystemConfig(
            system_id=22,
            name="OCR Engine",
            category=AISystemCategory.TEXT_LANGUAGE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={2},
            outputs=["extracted_text", "text_regions"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[24] = AISystemConfig(
            system_id=24,
            name="Caption Generation",
            category=AISystemCategory.TEXT_LANGUAGE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={4, 22},
            outputs=["auto_captions", "subtitle_tracks"],
            gpu_required=True,
            memory_mb=1536
        )
        
        systems[25] = AISystemConfig(
            system_id=25,
            name="Hashtag Intelligence",
            category=AISystemCategory.TEXT_LANGUAGE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={4, 21, 37},
            outputs=["hashtag_recommendations", "tag_relevance"],
            memory_mb=512
        )
        
        # Stage 5: EXPORT - Platform optimization
        
        systems[14] = AISystemConfig(
            system_id=14,
            name="Platform Intelligence",
            category=AISystemCategory.CORE,
            stage=PipelineStage.EXPORT,
            dependencies={2, 15},
            outputs=["platform_optimizations", "format_specs"],
            memory_mb=512
        )
        
        systems[38] = AISystemConfig(
            system_id=38,
            name="Cross-platform Analyzer",
            category=AISystemCategory.TREND_ANALYTICS,
            stage=PipelineStage.EXPORT,
            dependencies={14, 15},
            outputs=["platform_performance", "cross_platform_strategy"],
            memory_mb=512
        )
        
        # Quality Assessment for Export (43-47)
        systems[43] = AISystemConfig(
            system_id=43,
            name="VMAF Integration",
            category=AISystemCategory.QUALITY_ASSESSMENT,
            stage=PipelineStage.EXPORT,
            dependencies={31},
            outputs=["vmaf_scores", "quality_metrics"],
            gpu_required=True,
            memory_mb=1024
        )
        
        systems[45] = AISystemConfig(
            system_id=45,
            name="Compression Optimization",
            category=AISystemCategory.QUALITY_ASSESSMENT,
            stage=PipelineStage.EXPORT,
            dependencies={43},
            outputs=["optimal_bitrates", "encoding_parameters"],
            memory_mb=512
        )
        
        # Supporting Systems
        systems[7] = AISystemConfig(
            system_id=7,
            name="Real-time Learning",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={6, 15},
            outputs=["model_updates", "learning_insights"],
            memory_mb=1024,
            parallel_capable=False  # Sequential updates
        )
        
        systems[16] = AISystemConfig(
            system_id=16,
            name="Performance Optimization",
            category=AISystemCategory.CORE,
            stage=PipelineStage.EXPORT,
            dependencies={6},
            outputs=["performance_metrics", "optimization_recommendations"],
            memory_mb=512,
            parallel_capable=False
        )
        
        systems[50] = AISystemConfig(
            system_id=50,
            name="Multi-modal Understanding",
            category=AISystemCategory.CORE,
            stage=PipelineStage.ENHANCEMENT,
            dependencies={3, 4, 5, 11},
            outputs=["cross_modal_insights", "synchronization_analysis"],
            gpu_required=True,
            memory_mb=2048
        )
        
        # Add remaining systems with simplified configs
        remaining_systems = {
            23: ("Language Detection", AISystemCategory.TEXT_LANGUAGE, PipelineStage.ANALYSIS),
            26: ("Script Generation", AISystemCategory.TEXT_LANGUAGE, PipelineStage.ENHANCEMENT),
            27: ("Transcription Service", AISystemCategory.TEXT_LANGUAGE, PipelineStage.ANALYSIS),
            33: ("Filter Effectiveness", AISystemCategory.VISUAL_ENHANCEMENT, PipelineStage.ENHANCEMENT),
            34: ("Composition Effectiveness", AISystemCategory.VISUAL_ENHANCEMENT, PipelineStage.ENHANCEMENT),
            35: ("Auto Visual Adjuster", AISystemCategory.VISUAL_ENHANCEMENT, PipelineStage.ENHANCEMENT),
            39: ("Market Trend Analyzer", AISystemCategory.TREND_ANALYTICS, PipelineStage.CLIP_SELECTION),
            40: ("Clip Performance Analytics", AISystemCategory.TREND_ANALYTICS, PipelineStage.EXPORT),
            41: ("Advanced Recommendation", AISystemCategory.TREND_ANALYTICS, PipelineStage.ENHANCEMENT),
            42: ("Multi-armed Bandit", AISystemCategory.TREND_ANALYTICS, PipelineStage.ENHANCEMENT),
            44: ("Perceptual Quality", AISystemCategory.QUALITY_ASSESSMENT, PipelineStage.EXPORT),
            46: ("Artifact Detection", AISystemCategory.QUALITY_ASSESSMENT, PipelineStage.ENHANCEMENT),
            47: ("PSNR Analysis", AISystemCategory.QUALITY_ASSESSMENT, PipelineStage.EXPORT),
            51: ("Edge Deployment", AISystemCategory.CORE, PipelineStage.EXPORT),
            52: ("Brand Consistency", AISystemCategory.VISUAL_ENHANCEMENT, PipelineStage.ENHANCEMENT)
        }
        
        for system_id, (name, category, stage) in remaining_systems.items():
            systems[system_id] = AISystemConfig(
                system_id=system_id,
                name=name,
                category=category,
                stage=stage,
                dependencies={1},  # Basic dependency on intake
                outputs=[f"{name.lower().replace(' ', '_')}_output"],
                memory_mb=512
            )
        
        return systems
    
    def _organize_by_stages(self) -> Dict[PipelineStage, List[int]]:
        """Organize systems by pipeline stages."""
        stage_groups = {stage: [] for stage in PipelineStage}
        
        for system_id, config in self.systems.items():
            stage_groups[config.stage].append(system_id)
        
        return stage_groups
    
    def _build_execution_graph(self) -> Dict[PipelineStage, List[List[int]]]:
        """Build optimal execution graph with parallel groups."""
        execution_graph = {}
        
        for stage in PipelineStage:
            systems_in_stage = self.stage_groups[stage]
            
            # Group systems that can run in parallel
            parallel_groups = self._identify_parallel_groups(systems_in_stage)
            execution_graph[stage] = parallel_groups
        
        return execution_graph
    
    def _identify_parallel_groups(self, system_ids: List[int]) -> List[List[int]]:
        """Identify systems that can run in parallel based on dependencies."""
        if not system_ids:
            return []
        
        # Build dependency graph for these systems
        dependency_levels = {}
        max_level = 0
        
        for system_id in system_ids:
            level = self._calculate_dependency_level(system_id, system_ids)
            dependency_levels[system_id] = level
            max_level = max(max_level, level)
        
        # Group by dependency level
        parallel_groups = [[] for _ in range(max_level + 1)]
        for system_id, level in dependency_levels.items():
            if self.systems[system_id].parallel_capable:
                parallel_groups[level].append(system_id)
        
        # Remove empty groups
        return [group for group in parallel_groups if group]
    
    def _calculate_dependency_level(self, system_id: int, available_systems: List[int]) -> int:
        """Calculate dependency level for optimal execution order."""
        config = self.systems[system_id]
        
        if not config.dependencies:
            return 0
        
        # Find maximum dependency level among dependencies in available systems
        max_dep_level = 0
        for dep_id in config.dependencies:
            if dep_id in available_systems:
                dep_level = self._calculate_dependency_level(dep_id, available_systems)
                max_dep_level = max(max_dep_level, dep_level + 1)
        
        return max_dep_level
    
    def get_execution_plan(self) -> List[Tuple[PipelineStage, List[List[int]]]]:
        """Get the complete execution plan for video processing."""
        plan = []
        
        for stage in PipelineStage:
            if stage in self.execution_graph:
                parallel_groups = self.execution_graph[stage]
                if any(parallel_groups):
                    plan.append((stage, parallel_groups))
        
        return plan
    
    def get_stage_timing_budget(self, stage: PipelineStage) -> int:
        """Get timing budget for a pipeline stage."""
        return stage.target_seconds
    
    def get_system_dependencies(self, system_id: int) -> Set[int]:
        """Get all dependencies for a system."""
        if system_id not in self.systems:
            return set()
        
        all_deps = set()
        to_process = list(self.systems[system_id].dependencies)
        
        while to_process:
            dep_id = to_process.pop()
            if dep_id not in all_deps:
                all_deps.add(dep_id)
                if dep_id in self.systems:
                    to_process.extend(self.systems[dep_id].dependencies)
        
        return all_deps
    
    def get_system_outputs(self, system_id: int) -> List[str]:
        """Get outputs produced by a system."""
        if system_id in self.systems:
            return self.systems[system_id].outputs
        return []
    
    def get_data_flow_map(self) -> Dict[str, List[int]]:
        """Get map of data outputs to consuming systems."""
        data_flow = {}
        
        # Map outputs to systems that might consume them
        for system_id, config in self.systems.items():
            for output in config.outputs:
                if output not in data_flow:
                    data_flow[output] = []
                
                # Find systems that depend on this one
                for other_id, other_config in self.systems.items():
                    if system_id in other_config.dependencies:
                        data_flow[output].append(other_id)
        
        return data_flow
    
    def get_gpu_systems(self) -> List[int]:
        """Get list of GPU-required systems for resource planning."""
        return [sid for sid, config in self.systems.items() if config.gpu_required]
    
    def get_memory_requirements(self) -> Dict[PipelineStage, int]:
        """Calculate total memory requirements per stage."""
        memory_per_stage = {}
        
        for stage in PipelineStage:
            total_memory = 0
            for system_id in self.stage_groups[stage]:
                total_memory += self.systems[system_id].memory_mb
            memory_per_stage[stage] = total_memory
        
        return memory_per_stage
    
    def validate_pipeline(self) -> Tuple[bool, List[str]]:
        """Validate pipeline configuration for issues."""
        issues = []
        
        # Check for circular dependencies
        for system_id in self.systems:
            deps = self.get_system_dependencies(system_id)
            if system_id in deps:
                issues.append(f"System {system_id} has circular dependency")
        
        # Check timing feasibility
        total_time = sum(stage.target_seconds for stage in PipelineStage)
        if total_time > 300:  # 5 minutes
            issues.append(f"Total pipeline time {total_time}s exceeds 5 minute target")
        
        # Check memory requirements
        memory_reqs = self.get_memory_requirements()
        for stage, memory in memory_reqs.items():
            if memory > 16384:  # 16GB warning
                issues.append(f"Stage {stage.stage_name} requires {memory}MB memory")
        
        return len(issues) == 0, issues
    
    def _log_pipeline_structure(self):
        """Log the pipeline structure for debugging."""
        logger.info("📊 Pipeline Structure:")
        
        for stage in PipelineStage:
            systems = self.stage_groups[stage]
            logger.info(f"\n🎯 {stage.stage_name.upper()} Stage ({stage.target_seconds}s target):")
            logger.info(f"   Systems: {len(systems)}")
            
            parallel_groups = self.execution_graph[stage]
            for i, group in enumerate(parallel_groups):
                if group:
                    system_names = [self.systems[sid].name for sid in group]
                    logger.info(f"   Parallel Group {i+1}: {', '.join(system_names)}")
        
        # Log resource requirements
        memory_reqs = self.get_memory_requirements()
        total_memory = sum(memory_reqs.values())
        logger.info(f"\n💾 Total Memory Required: {total_memory}MB")
        logger.info(f"🎮 GPU Systems: {len(self.get_gpu_systems())}")
        
        # Validate pipeline
        valid, issues = self.validate_pipeline()
        if valid:
            logger.info("✅ Pipeline configuration validated successfully")
        else:
            logger.warning(f"⚠️ Pipeline validation issues: {issues}")


# Singleton instance
_pipeline_config = None

def get_pipeline_configuration() -> AIPipelineConfiguration:
    """Get the singleton pipeline configuration."""
    global _pipeline_config
    if _pipeline_config is None:
        _pipeline_config = AIPipelineConfiguration()
    return _pipeline_config