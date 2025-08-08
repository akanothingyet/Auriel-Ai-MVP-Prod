"""
Pipeline Integration for A/B Testing Framework
Integrates A/B testing with existing video processing pipeline
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

from .ab_testing_engine import ABTestingEngine, TestType, TestStatus
from .ab_test_scheduler import AutomatedTestManager
from .ab_security_manager import ABSecurityManager, secure_endpoint

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IntegrationStatus(Enum):
    INITIALIZING = "initializing"
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"

@dataclass
class PipelineTestConfig:
    """Configuration for pipeline-integrated tests"""
    test_name: str
    test_type: TestType
    pipeline_stage: str
    test_parameters: Dict[str, Any]
    success_metrics: List[str]
    duration_minutes: int = 60
    auto_complete: bool = True
    collect_feedback: bool = True

class VideoProcessingIntegration:
    """Integration with video processing pipeline"""
    
    def __init__(self, ab_engine: ABTestingEngine, security_manager: ABSecurityManager):
        self.ab_engine = ab_engine
        self.security_manager = security_manager
        self.processing_callbacks: Dict[str, Callable] = {}
        self.test_configs: Dict[str, PipelineTestConfig] = {}
        self.active_integrations: Dict[str, str] = {}  # video_id -> test_id
        
    def register_processing_callback(self, stage: str, callback: Callable):
        """Register a callback for a specific processing stage"""
        self.processing_callbacks[stage] = callback
        logger.info(f"Registered callback for stage: {stage}")
    
    def create_pipeline_test(self, config: PipelineTestConfig) -> str:
        """Create a test integrated with the pipeline"""
        try:
            # Create A/B test
            test_id = self.ab_engine.create_test(
                name=config.test_name,
                description=f"Pipeline test for {config.pipeline_stage}",
                test_type=config.test_type,
                base_config=config.test_parameters,
                variant_count=config.test_parameters.get("variant_count", 2)
            )
            
            # Store configuration
            self.test_configs[test_id] = config
            
            # Start test
            self.ab_engine.start_test(test_id)
            
            logger.info(f"Created pipeline test: {config.test_name} ({test_id})")
            return test_id
        except Exception as e:
            logger.error(f"Error creating pipeline test: {e}")
            raise
    
    async def process_video_with_test(self, video_id: str, processing_config: Dict[str, Any],
                                    test_id: Optional[str] = None) -> Dict[str, Any]:
        """Process video with A/B testing integration"""
        try:
            results = {
                "video_id": video_id,
                "processing_results": {},
                "test_results": {},
                "variant_used": None,
                "performance_metrics": {}
            }
            
            # Get test configuration
            if test_id and test_id in self.test_configs:
                config = self.test_configs[test_id]
                test = self.ab_engine.active_tests.get(test_id)
                
                if test and test.status == TestStatus.RUNNING:
                    # Select variant for this video
                    variant = self._select_variant(test, video_id)
                    results["variant_used"] = variant.name if variant else None
                    
                    # Update processing config with variant parameters
                    if variant:
                        processing_config.update(variant.parameters)
                    
                    # Track integration
                    self.active_integrations[video_id] = test_id
            
            # Process video
            if processing_config.get("pipeline_stage") in self.processing_callbacks:
                callback = self.processing_callbacks[processing_config["pipeline_stage"]]
                processing_results = await callback(video_id, processing_config)
                results["processing_results"] = processing_results
            
            # Collect performance metrics
            if test_id and test_id in self.test_configs:
                metrics = await self._collect_performance_metrics(video_id, processing_results)
                results["performance_metrics"] = metrics
                
                # Add results to test
                if variant and metrics.get("success_score"):
                    self.ab_engine.add_result(test_id, variant.variant_id, metrics["success_score"])
            
            return results
        except Exception as e:
            logger.error(f"Error processing video with test: {e}")
            return {"error": str(e)}
    
    def _select_variant(self, test, video_id: str):
        """Select variant for video processing"""
        try:
            # Simple round-robin selection
            # In production, you might use more sophisticated assignment
            video_hash = hash(video_id)
            variant_index = video_hash % len(test.variants)
            return test.variants[variant_index]
        except Exception as e:
            logger.error(f"Error selecting variant: {e}")
            return None
    
    async def _collect_performance_metrics(self, video_id: str, 
                                         processing_results: Dict[str, Any]) -> Dict[str, float]:
        """Collect performance metrics from video processing"""
        try:
            metrics = {}
            
            # Extract metrics from processing results
            if "processing_time" in processing_results:
                metrics["processing_time"] = processing_results["processing_time"]
            
            if "quality_score" in processing_results:
                metrics["quality_score"] = processing_results["quality_score"]
            
            if "clips_generated" in processing_results:
                metrics["clips_generated"] = processing_results["clips_generated"]
            
            if "viral_score" in processing_results:
                metrics["viral_score"] = processing_results["viral_score"]
            
            # Calculate overall success score
            success_score = 0.0
            if "quality_score" in metrics:
                success_score += metrics["quality_score"] * 0.4
            if "viral_score" in metrics:
                success_score += metrics["viral_score"] * 0.6
            
            metrics["success_score"] = success_score
            
            return metrics
        except Exception as e:
            logger.error(f"Error collecting performance metrics: {e}")
            return {}
    
    def get_integration_status(self, video_id: str) -> Dict[str, Any]:
        """Get integration status for a video"""
        try:
            if video_id not in self.active_integrations:
                return {"status": "no_integration"}
            
            test_id = self.active_integrations[video_id]
            test_status = self.ab_engine.get_test_status(test_id)
            
            return {
                "status": "active",
                "test_id": test_id,
                "test_status": test_status,
                "config": asdict(self.test_configs.get(test_id)) if test_id in self.test_configs else {}
            }
        except Exception as e:
            logger.error(f"Error getting integration status: {e}")
            return {"status": "error", "error": str(e)}

class ABPipelineOrchestrator:
    """Orchestrates A/B testing across the entire pipeline"""
    
    def __init__(self, ab_engine: ABTestingEngine, test_manager: AutomatedTestManager,
                 security_manager: ABSecurityManager):
        self.ab_engine = ab_engine
        self.test_manager = test_manager
        self.security_manager = security_manager
        self.video_integration = VideoProcessingIntegration(ab_engine, security_manager)
        self.status = IntegrationStatus.INITIALIZING
        
        # Pipeline stage configurations
        self.pipeline_stages = {
            "input_analysis": {"priority": 1, "dependencies": []},
            "clip_selection": {"priority": 2, "dependencies": ["input_analysis"]},
            "face_analysis": {"priority": 3, "dependencies": ["clip_selection"]},
            "transcription": {"priority": 4, "dependencies": ["clip_selection"]},
            "pattern_recognition": {"priority": 5, "dependencies": ["face_analysis", "transcription"]},
            "effects_processing": {"priority": 6, "dependencies": ["pattern_recognition"]},
            "quality_prediction": {"priority": 7, "dependencies": ["effects_processing"]},
            "export": {"priority": 8, "dependencies": ["quality_prediction"]}
        }
    
    def initialize(self):
        """Initialize the orchestrator"""
        try:
            self.status = IntegrationStatus.ACTIVE
            self.test_manager.start()
            logger.info("AB Pipeline Orchestrator initialized")
        except Exception as e:
            logger.error(f"Error initializing orchestrator: {e}")
            self.status = IntegrationStatus.ERROR
    
    def shutdown(self):
        """Shutdown the orchestrator"""
        try:
            self.test_manager.stop()
            self.status = IntegrationStatus.PAUSED
            logger.info("AB Pipeline Orchestrator shutdown")
        except Exception as e:
            logger.error(f"Error shutting down orchestrator: {e}")
    
    @secure_endpoint("create_pipeline_test")
    async def create_pipeline_test(self, config: Dict[str, Any], 
                                 security_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create a new pipeline test"""
        try:
            # Create test configuration
            pipeline_config = PipelineTestConfig(
                test_name=config["test_name"],
                test_type=TestType(config["test_type"]),
                pipeline_stage=config["pipeline_stage"],
                test_parameters=config["test_parameters"],
                success_metrics=config.get("success_metrics", ["success_score"]),
                duration_minutes=config.get("duration_minutes", 60),
                auto_complete=config.get("auto_complete", True),
                collect_feedback=config.get("collect_feedback", True)
            )
            
            # Create test
            test_id = self.video_integration.create_pipeline_test(pipeline_config)
            
            return {
                "success": True,
                "test_id": test_id,
                "message": f"Created pipeline test: {config['test_name']}"
            }
        except Exception as e:
            logger.error(f"Error creating pipeline test: {e}")
            return {"success": False, "error": str(e)}
    
    @secure_endpoint("process_video")
    async def process_video_with_testing(self, video_id: str, processing_config: Dict[str, Any],
                                       security_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process video with A/B testing"""
        try:
            # Find applicable tests
            applicable_tests = self._find_applicable_tests(processing_config.get("pipeline_stage"))
            
            results = []
            for test_id in applicable_tests:
                result = await self.video_integration.process_video_with_test(
                    video_id, processing_config, test_id
                )
                results.append(result)
            
            # If no tests, process normally
            if not applicable_tests:
                result = await self.video_integration.process_video_with_test(
                    video_id, processing_config
                )
                results.append(result)
            
            return {
                "success": True,
                "results": results,
                "video_id": video_id
            }
        except Exception as e:
            logger.error(f"Error processing video with testing: {e}")
            return {"success": False, "error": str(e)}
    
    def _find_applicable_tests(self, pipeline_stage: str) -> List[str]:
        """Find applicable tests for a pipeline stage"""
        try:
            applicable_tests = []
            
            for test_id, config in self.video_integration.test_configs.items():
                if config.pipeline_stage == pipeline_stage:
                    test = self.ab_engine.active_tests.get(test_id)
                    if test and test.status == TestStatus.RUNNING:
                        applicable_tests.append(test_id)
            
            return applicable_tests
        except Exception as e:
            logger.error(f"Error finding applicable tests: {e}")
            return []
    
    @secure_endpoint("get_test_results")
    async def get_test_results(self, test_id: str, 
                             security_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get results for a specific test"""
        try:
            # Get test results
            results = self.ab_engine.analyze_test(test_id)
            
            # Get integration details
            integration_details = {}
            if test_id in self.video_integration.test_configs:
                config = self.video_integration.test_configs[test_id]
                integration_details = {
                    "pipeline_stage": config.pipeline_stage,
                    "success_metrics": config.success_metrics,
                    "duration_minutes": config.duration_minutes
                }
            
            return {
                "success": True,
                "test_results": results,
                "integration_details": integration_details
            }
        except Exception as e:
            logger.error(f"Error getting test results: {e}")
            return {"success": False, "error": str(e)}
    
    @secure_endpoint("list_pipeline_tests")
    async def list_pipeline_tests(self, pipeline_stage: Optional[str] = None,
                                security_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """List all pipeline tests"""
        try:
            tests = []
            
            for test_id, config in self.video_integration.test_configs.items():
                if pipeline_stage is None or config.pipeline_stage == pipeline_stage:
                    test_status = self.ab_engine.get_test_status(test_id)
                    
                    test_info = {
                        "test_id": test_id,
                        "test_name": config.test_name,
                        "pipeline_stage": config.pipeline_stage,
                        "test_type": config.test_type.value,
                        "status": test_status.get("status", "unknown"),
                        "duration_minutes": config.duration_minutes,
                        "auto_complete": config.auto_complete
                    }
                    
                    tests.append(test_info)
            
            return {
                "success": True,
                "tests": tests,
                "total_tests": len(tests)
            }
        except Exception as e:
            logger.error(f"Error listing pipeline tests: {e}")
            return {"success": False, "error": str(e)}
    
    async def create_automated_pipeline_tests(self):
        """Create automated tests for all pipeline stages"""
        try:
            # Create tests for each pipeline stage
            for stage, config in self.pipeline_stages.items():
                test_config = {
                    "test_name": f"Automated {stage.replace('_', ' ').title()} Test",
                    "test_type": "content_variant",
                    "pipeline_stage": stage,
                    "test_parameters": self._get_default_test_parameters(stage),
                    "success_metrics": ["success_score"],
                    "duration_minutes": 120,
                    "auto_complete": True
                }
                
                # Schedule recurring test
                self.test_manager.schedule_recurring_test(
                    test_config, 
                    interval_hours=24,
                    max_executions=30
                )
            
            logger.info("Created automated pipeline tests for all stages")
        except Exception as e:
            logger.error(f"Error creating automated pipeline tests: {e}")
    
    def _get_default_test_parameters(self, stage: str) -> Dict[str, Any]:
        """Get default test parameters for a pipeline stage"""
        defaults = {
            "input_analysis": {
                "analysis_depth": 0.8,
                "feature_extraction": True,
                "variant_count": 2
            },
            "clip_selection": {
                "selection_threshold": 0.7,
                "max_clips": 10,
                "variant_count": 3
            },
            "face_analysis": {
                "emotion_sensitivity": 0.8,
                "face_quality_threshold": 0.7,
                "variant_count": 2
            },
            "transcription": {
                "language_model": "advanced",
                "confidence_threshold": 0.8,
                "variant_count": 2
            },
            "pattern_recognition": {
                "pattern_sensitivity": 0.75,
                "cross_modal_analysis": True,
                "variant_count": 2
            },
            "effects_processing": {
                "effect_intensity": 0.7,
                "auto_optimization": True,
                "variant_count": 3
            },
            "quality_prediction": {
                "prediction_model": "advanced",
                "confidence_threshold": 0.8,
                "variant_count": 2
            },
            "export": {
                "quality_level": "high",
                "optimization": True,
                "variant_count": 2
            }
        }
        
        return defaults.get(stage, {"variant_count": 2})
    
    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get overall orchestrator status"""
        try:
            return {
                "status": self.status.value,
                "active_tests": len(self.video_integration.test_configs),
                "active_integrations": len(self.video_integration.active_integrations),
                "pipeline_stages": len(self.pipeline_stages),
                "test_manager_status": self.test_manager.get_automation_status(),
                "security_status": self.security_manager.get_security_status()
            }
        except Exception as e:
            logger.error(f"Error getting orchestrator status: {e}")
            return {"status": "error", "error": str(e)}

# Global instances
from .ab_testing_engine import ab_testing_engine
from .ab_test_scheduler import automated_test_manager
from .ab_security_manager import ab_security_manager

ab_pipeline_orchestrator = ABPipelineOrchestrator(
    ab_testing_engine, 
    automated_test_manager, 
    ab_security_manager
)