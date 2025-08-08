"""
Viral Transformation Orchestrator
=================================

Orchestrates all 7 viral transformation systems to create engaging short-form content.
Coordinates the transformation pipeline and manages system integration.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import tempfile
from datetime import datetime
import json

from .visual_style_matcher import VisualStyleMatcherService, ViralStyle
from .quality_optimizer import QualityOptimizerService, QualityLevel
from .filter_effectiveness import FilterEffectivenessService, FilterType
from .aesthetic_scorer import AestheticScorerService 
from .script_generation import ScriptGeneratorService, TextStyle
from .trend_forecasting import TrendForecastingService, TrendType, Platform
from .brand_consistency import BrandConsistencyService, BrandElement

logger = logging.getLogger(__name__)

class TransformationPipeline(Enum):
    """Transformation pipeline types"""
    QUICK_VIRAL = "quick_viral"          # Fast, high-impact transformations
    COMPREHENSIVE = "comprehensive"       # All systems applied
    PLATFORM_OPTIMIZED = "platform_optimized"  # Platform-specific optimizations
    BRAND_FOCUSED = "brand_focused"      # Emphasis on branding
    TREND_DRIVEN = "trend_driven"        # Focus on trending effects
    QUALITY_FIRST = "quality_first"      # Prioritize quality improvements

@dataclass
class TransformationConfig:
    """Configuration for viral transformation pipeline"""
    pipeline_type: TransformationPipeline
    target_platform: Platform
    content_theme: str = "general"
    quality_level: QualityLevel = QualityLevel.STANDARD
    enable_systems: List[str] = None  # None = all systems
    custom_brand_config: Optional[Dict[str, Any]] = None
    max_processing_time: float = 300.0  # Max 5 minutes
    viral_optimization_level: str = "standard"

@dataclass
class TransformationResult:
    """Result of viral transformation process"""
    success: bool
    output_path: str
    systems_applied: List[str]
    processing_time: float
    viral_score: float  # Estimated viral potential 0-100
    platform_optimization: Dict[str, Any]
    quality_improvements: Dict[str, Any]
    errors: List[str]
    warnings: List[str]

class ViralTransformationOrchestrator:
    """Orchestrate all viral transformation systems"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "viral_transformation"
        self.temp_dir.mkdir(exist_ok=True)
        
        # Initialize all transformation services
        self._initialize_services()
        
        # Define transformation pipelines
        self._initialize_pipelines()
        
    def _initialize_services(self):
        """Initialize all viral transformation services"""
        try:
            self.visual_style_matcher = VisualStyleMatcherService()
            self.quality_optimizer = QualityOptimizerService()
            self.filter_effectiveness = FilterEffectivenessService()
            self.aesthetic_scorer = AestheticScorerService()
            self.script_generator = ScriptGeneratorService()
            self.trend_forecaster = TrendForecastingService()
            self.brand_consistency = BrandConsistencyService()
            
            self.services = {
                "visual_style_matcher": self.visual_style_matcher,
                "quality_optimizer": self.quality_optimizer,
                "filter_effectiveness": self.filter_effectiveness,
                "aesthetic_scorer": self.aesthetic_scorer,
                "script_generator": self.script_generator,
                "trend_forecaster": self.trend_forecaster,
                "brand_consistency": self.brand_consistency
            }
            
            logger.info("All viral transformation services initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing viral transformation services: {e}")
            raise
    
    def _initialize_pipelines(self):
        """Initialize transformation pipeline configurations"""
        self.pipelines = {
            TransformationPipeline.QUICK_VIRAL: {
                "systems": ["filter_effectiveness", "trend_forecaster", "script_generator"],
                "parallel_execution": True,
                "max_time": 120,  # 2 minutes
                "description": "Fast viral optimization for immediate publishing"
            },
            
            TransformationPipeline.COMPREHENSIVE: {
                "systems": ["quality_optimizer", "visual_style_matcher", "filter_effectiveness", 
                          "aesthetic_scorer", "script_generator", "trend_forecaster", "brand_consistency"],
                "parallel_execution": False,
                "max_time": 300,  # 5 minutes
                "description": "Complete viral transformation with all systems"
            },
            
            TransformationPipeline.PLATFORM_OPTIMIZED: {
                "systems": ["filter_effectiveness", "trend_forecaster", "script_generator", "brand_consistency"],
                "parallel_execution": True,
                "max_time": 180,  # 3 minutes
                "description": "Platform-specific optimization"
            },
            
            TransformationPipeline.BRAND_FOCUSED: {
                "systems": ["brand_consistency", "aesthetic_scorer", "quality_optimizer"],
                "parallel_execution": False,
                "max_time": 200,  # 3.5 minutes
                "description": "Brand-first transformation approach"
            },
            
            TransformationPipeline.TREND_DRIVEN: {
                "systems": ["trend_forecaster", "visual_style_matcher", "filter_effectiveness"],
                "parallel_execution": True,
                "max_time": 150,  # 2.5 minutes
                "description": "Trend-focused viral optimization"
            },
            
            TransformationPipeline.QUALITY_FIRST: {
                "systems": ["quality_optimizer", "aesthetic_scorer", "visual_style_matcher"],
                "parallel_execution": False,
                "max_time": 250,  # 4 minutes
                "description": "Quality-focused enhancement"
            }
        }
    
    async def transform_video(
        self, 
        input_path: str, 
        output_path: str,
        config: TransformationConfig,
        progress_callback: Optional[callable] = None
    ) -> TransformationResult:
        """Transform video using viral transformation pipeline"""
        try:
            start_time = datetime.now()
            
            # Validate input
            if not Path(input_path).exists():
                raise FileNotFoundError(f"Input video not found: {input_path}")
            
            # Get pipeline configuration
            pipeline_config = self.pipelines.get(config.pipeline_type)
            if not pipeline_config:
                raise ValueError(f"Unknown pipeline type: {config.pipeline_type}")
            
            # Determine systems to use
            systems_to_use = config.enable_systems or pipeline_config["systems"]
            
            # Filter out unavailable systems
            available_systems = [s for s in systems_to_use if s in self.services]
            
            if not available_systems:
                raise ValueError("No available transformation systems")
            
            logger.info(f"Starting viral transformation with {len(available_systems)} systems")
            
            # Execute transformation pipeline
            if pipeline_config.get("parallel_execution", False) and len(available_systems) > 1:
                result = await self._execute_parallel_pipeline(
                    input_path, output_path, available_systems, config, progress_callback
                )
            else:
                result = await self._execute_sequential_pipeline(
                    input_path, output_path, available_systems, config, progress_callback
                )
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Generate final result
            final_result = TransformationResult(
                success=result["success"],
                output_path=output_path,
                systems_applied=result.get("systems_applied", []),
                processing_time=processing_time,
                viral_score=result.get("viral_score", 75),
                platform_optimization=result.get("platform_optimization", {}),
                quality_improvements=result.get("quality_improvements", {}),
                errors=result.get("errors", []),
                warnings=result.get("warnings", [])
            )
            
            logger.info(f"Viral transformation completed in {processing_time:.2f}s")
            return final_result
            
        except Exception as e:
            logger.error(f"Error in viral transformation: {e}")
            return TransformationResult(
                success=False,
                output_path="",
                systems_applied=[],
                processing_time=0,
                viral_score=0,
                platform_optimization={},
                quality_improvements={},
                errors=[str(e)],
                warnings=[]
            )
    
    async def _execute_sequential_pipeline(
        self, 
        input_path: str, 
        output_path: str, 
        systems: List[str],
        config: TransformationConfig,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Execute transformation systems sequentially"""
        try:
            current_input = input_path
            temp_files = []
            systems_applied = []
            errors = []
            warnings = []
            
            total_systems = len(systems)
            
            for i, system_name in enumerate(systems):
                try:
                    is_last = (i == total_systems - 1)
                    
                    # Determine output path
                    if is_last:
                        current_output = output_path
                    else:
                        temp_output = self.temp_dir / f"temp_{i}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
                        temp_files.append(temp_output)
                        current_output = str(temp_output)
                    
                    # Progress callback
                    if progress_callback:
                        progress = (i / total_systems) * 100
                        progress_callback(progress, f"Processing with {system_name}")
                    
                    # Execute system
                    system_result = await self._execute_single_system(
                        system_name, current_input, current_output, config
                    )
                    
                    if system_result["success"]:
                        systems_applied.append(system_name)
                        current_input = current_output
                    else:
                        error_msg = system_result.get("error", f"Unknown error in {system_name}")
                        errors.append(error_msg)
                        logger.warning(f"System {system_name} failed: {error_msg}")
                        
                        # Continue with original input if system fails
                        if not is_last:
                            import shutil
                            shutil.copy2(current_input, current_output)
                            current_input = current_output
                
                except Exception as e:
                    error_msg = f"Error executing {system_name}: {str(e)}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            # Clean up temporary files
            for temp_file in temp_files:
                temp_file.unlink(missing_ok=True)
            
            # Calculate viral score
            viral_score = self._calculate_viral_score(systems_applied, config)
            
            return {
                "success": len(systems_applied) > 0,
                "systems_applied": systems_applied,
                "viral_score": viral_score,
                "errors": errors,
                "warnings": warnings
            }
            
        except Exception as e:
            logger.error(f"Error in sequential pipeline: {e}")
            return {"success": False, "errors": [str(e)]}
    
    async def _execute_parallel_pipeline(
        self, 
        input_path: str, 
        output_path: str, 
        systems: List[str],
        config: TransformationConfig,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Execute transformation systems in parallel (where possible)"""
        try:
            # For parallel execution, we'll group compatible systems
            # Some systems must run sequentially (e.g., quality optimizer before others)
            
            sequential_systems = ["quality_optimizer", "aesthetic_scorer"]
            parallel_systems = [s for s in systems if s not in sequential_systems]
            
            systems_applied = []
            errors = []
            current_input = input_path
            
            # Execute sequential systems first
            seq_systems_in_pipeline = [s for s in sequential_systems if s in systems]
            if seq_systems_in_pipeline:
                seq_result = await self._execute_sequential_pipeline(
                    current_input, 
                    str(self.temp_dir / "seq_output.mp4"), 
                    seq_systems_in_pipeline, 
                    config, 
                    progress_callback
                )
                
                if seq_result["success"]:
                    systems_applied.extend(seq_result["systems_applied"])
                    current_input = str(self.temp_dir / "seq_output.mp4")
                
                errors.extend(seq_result.get("errors", []))
            
            # Execute parallel systems
            if parallel_systems:
                parallel_tasks = []
                
                for system_name in parallel_systems:
                    temp_output = self.temp_dir / f"parallel_{system_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
                    task = self._execute_single_system_async(
                        system_name, current_input, str(temp_output), config
                    )
                    parallel_tasks.append((system_name, temp_output, task))
                
                # Wait for all parallel tasks
                parallel_results = await asyncio.gather(
                    *[task for _, _, task in parallel_tasks], 
                    return_exceptions=True
                )
                
                # Process parallel results
                successful_outputs = []
                for i, result in enumerate(parallel_results):
                    system_name, temp_output, _ = parallel_tasks[i]
                    
                    if isinstance(result, Exception):
                        errors.append(f"Parallel system {system_name} failed: {str(result)}")
                    elif result.get("success"):
                        systems_applied.append(system_name)
                        successful_outputs.append(temp_output)
                    else:
                        errors.append(f"Parallel system {system_name} failed: {result.get('error', 'Unknown error')}")
                
                # Combine parallel outputs (use last successful one for now)
                # In production, you might want to blend or choose best result
                if successful_outputs:
                    import shutil
                    shutil.copy2(str(successful_outputs[-1]), output_path)
                else:
                    # No parallel systems succeeded, use sequential output
                    import shutil
                    shutil.copy2(current_input, output_path)
                
                # Clean up parallel temp files
                for _, temp_output, _ in parallel_tasks:
                    temp_output.unlink(missing_ok=True)
            else:
                # No parallel systems, just copy sequential output
                import shutil
                shutil.copy2(current_input, output_path)
            
            # Clean up sequential temp files
            Path(self.temp_dir / "seq_output.mp4").unlink(missing_ok=True)
            
            viral_score = self._calculate_viral_score(systems_applied, config)
            
            return {
                "success": len(systems_applied) > 0,
                "systems_applied": systems_applied,
                "viral_score": viral_score,
                "errors": errors,
                "warnings": []
            }
            
        except Exception as e:
            logger.error(f"Error in parallel pipeline: {e}")
            return {"success": False, "errors": [str(e)]}
    
    async def _execute_single_system(
        self, 
        system_name: str, 
        input_path: str, 
        output_path: str,
        config: TransformationConfig
    ) -> Dict[str, Any]:
        """Execute a single transformation system"""
        try:
            service = self.services.get(system_name)
            if not service:
                return {"success": False, "error": f"Service {system_name} not available"}
            
            # Prepare system-specific video data
            video_data = {
                "input_path": input_path,
                "output_path": output_path,
                "platform": config.target_platform.value,
                "theme": config.content_theme
            }
            
            # Add system-specific parameters
            if system_name == "quality_optimizer":
                video_data["quality_level"] = config.quality_level.value
            elif system_name == "brand_consistency" and config.custom_brand_config:
                video_data["brand_config"] = config.custom_brand_config
            elif system_name == "trend_forecaster":
                video_data["num_effects"] = 2  # Default number of effects
            
            # Execute the system
            result = await service.process_video(video_data)
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing system {system_name}: {e}")
            return {"success": False, "error": str(e)}
    
    async def _execute_single_system_async(
        self, 
        system_name: str, 
        input_path: str, 
        output_path: str,
        config: TransformationConfig
    ):
        """Async wrapper for single system execution"""
        return await self._execute_single_system(system_name, input_path, output_path, config)
    
    def _calculate_viral_score(self, systems_applied: List[str], config: TransformationConfig) -> float:
        """Calculate estimated viral potential score"""
        try:
            base_score = 60  # Base viral potential
            
            # Score bonuses for each system
            system_bonuses = {
                "trend_forecaster": 15,      # Highest impact
                "filter_effectiveness": 12,  # High impact
                "script_generator": 10,      # Good impact
                "visual_style_matcher": 8,   # Moderate impact
                "brand_consistency": 6,      # Modest impact
                "aesthetic_scorer": 5,       # Small impact
                "quality_optimizer": 4       # Technical improvement
            }
            
            # Calculate score
            for system in systems_applied:
                base_score += system_bonuses.get(system, 0)
            
            # Platform optimization bonus
            if config.target_platform == Platform.TIKTOK:
                if "trend_forecaster" in systems_applied:
                    base_score += 5
            elif config.target_platform == Platform.INSTAGRAM:
                if "aesthetic_scorer" in systems_applied:
                    base_score += 5
            
            # Multiple systems synergy bonus
            if len(systems_applied) >= 3:
                base_score += 5
            if len(systems_applied) >= 5:
                base_score += 5
            
            return min(base_score, 100)  # Cap at 100
            
        except Exception as e:
            logger.error(f"Error calculating viral score: {e}")
            return 75  # Default score
    
    def get_available_pipelines(self) -> Dict[str, Any]:
        """Get available transformation pipelines"""
        return {
            pipeline.value: {
                "description": config["description"],
                "systems": config["systems"],
                "max_time": config["max_time"],
                "parallel_execution": config.get("parallel_execution", False)
            }
            for pipeline, config in self.pipelines.items()
        }
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get health status of all transformation systems"""
        health_status = {}
        
        for name, service in self.services.items():
            try:
                status = service.get_health_status()
                health_status[name] = status
            except Exception as e:
                health_status[name] = {
                    "service": name,
                    "active": False,
                    "error": str(e)
                }
        
        # Overall health
        active_services = sum(1 for status in health_status.values() if status.get("active", False))
        total_services = len(health_status)
        
        health_status["overall"] = {
            "active_services": active_services,
            "total_services": total_services,
            "health_percentage": (active_services / total_services) * 100,
            "all_systems_operational": active_services == total_services
        }
        
        return health_status
    
    def create_transformation_config(
        self,
        pipeline_type: str = "comprehensive",
        platform: str = "tiktok",
        content_theme: str = "general",
        quality_level: str = "standard",
        custom_systems: Optional[List[str]] = None,
        brand_config: Optional[Dict[str, Any]] = None
    ) -> TransformationConfig:
        """Create transformation configuration"""
        try:
            return TransformationConfig(
                pipeline_type=TransformationPipeline(pipeline_type),
                target_platform=Platform(platform),
                content_theme=content_theme,
                quality_level=QualityLevel(quality_level),
                enable_systems=custom_systems,
                custom_brand_config=brand_config
            )
        except ValueError as e:
            logger.error(f"Invalid configuration parameter: {e}")
            # Return default config
            return TransformationConfig(
                pipeline_type=TransformationPipeline.COMPREHENSIVE,
                target_platform=Platform.TIKTOK,
                content_theme="general",
                quality_level=QualityLevel.STANDARD
            )


# Main service for AI orchestration integration
class ViralTransformationService:
    """Main service for viral transformation integration"""
    
    def __init__(self):
        self.orchestrator = ViralTransformationOrchestrator()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with viral transformations"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Create configuration from video data
            config = self.orchestrator.create_transformation_config(
                pipeline_type=video_data.get('pipeline_type', 'comprehensive'),
                platform=video_data.get('platform', 'tiktok'),
                content_theme=video_data.get('content_theme', 'general'),
                quality_level=video_data.get('quality_level', 'standard'),
                custom_systems=video_data.get('custom_systems'),
                brand_config=video_data.get('brand_config')
            )
            
            # Transform video
            result = await self.orchestrator.transform_video(
                input_path=input_path,
                output_path=output_path,
                config=config
            )
            
            # Convert result to dictionary
            return {
                "success": result.success,
                "output_path": result.output_path,
                "systems_applied": result.systems_applied,
                "processing_time": result.processing_time,
                "viral_score": result.viral_score,
                "platform_optimization": result.platform_optimization,
                "quality_improvements": result.quality_improvements,
                "errors": result.errors,
                "warnings": result.warnings
            }
            
        except Exception as e:
            logger.error(f"ViralTransformation service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "ViralTransformation",
            "active": self.active,
            "orchestrator_status": self.orchestrator.get_system_health()
        }