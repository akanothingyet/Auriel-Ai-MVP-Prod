"""
AI Orchestration Engine V2 - Enhanced with Dynamic System Loading
================================================================

This enhanced version uses the AI System Loader to dynamically load all 52 AI systems,
ensuring proper activation of all available systems with better error handling and monitoring.
"""

import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime

from .ai_orchestration_engine import (
    AISystemType, 
    AISystemStatus, 
    ProcessingPriority,
    ProcessingRequest,
    ProcessingResult,
    ModelType,
    ModelConfig
)
from .ai_system_loader import AISystemLoader
from .ai_systems_registry import ai_systems_registry
from ..core.base_model import BaseModel
from backend.core.platform.detector import PlatformDetector
from backend.core.gpu.manager import GPUManager

logger = logging.getLogger(__name__)


class AIOrchestrationEngineV2:
    """
    Enhanced AI Orchestration Engine that properly loads and coordinates
    all 52 AI systems using the dynamic system loader.
    """
    
    def __init__(self):
        """Initialize enhanced orchestration engine."""
        self.platform_detector = PlatformDetector()
        self.gpu_manager = GPUManager()
        
        # Use the new AI System Loader
        self.system_loader = AISystemLoader()
        self.ai_systems: Dict[AISystemType, Any] = {}
        self.system_status: Dict[AISystemType, AISystemStatus] = {}
        
        # Processing infrastructure
        self.executor = ThreadPoolExecutor(max_workers=8)
        self.processing_queue: Dict[str, ProcessingRequest] = {}
        self.results_cache: Dict[str, ProcessingResult] = {}
        self.performance_metrics: Dict[str, float] = {}
        
        # Batch processing components
        self.batch_coordinator = None
        self.resource_allocator = None
        
        # Production pipeline
        self.production_pipeline = None
        
        # Initialize all systems
        self._initialize_all_systems()
        
    def _initialize_all_systems(self):
        """Initialize all AI systems using the dynamic loader."""
        logger.info("🚀 Initializing AI Orchestration Engine V2...")
        
        # Load all AI systems dynamically
        load_result = self.system_loader.load_all_systems()
        
        # Copy loaded systems and status
        self.ai_systems = self.system_loader.get_all_loaded_systems()
        self.system_status = self.system_loader.get_all_system_status()
        
        # Initialize batch processing components
        self._init_batch_processing()
        
        # Initialize production pipeline
        self._init_production_pipeline()
        
        # Log initialization results
        logger.info(f"✅ AI Orchestration Engine V2 initialized")
        logger.info(f"📊 Systems loaded: {load_result['systems_loaded']}/{load_result['total_systems']}")
        logger.info(f"🔄 Functional mocks: {load_result['mock_systems']}")
        logger.info(f"⏱️  Total load time: {load_result['load_time']:.2f}s")
        
        # Log any load errors for debugging
        load_errors = self.system_loader.get_load_errors()
        if load_errors:
            logger.debug("Load errors encountered:")
            for system_type, error in load_errors.items():
                logger.debug(f"  {system_type.value}: {error}")
    
    def _init_batch_processing(self):
        """Initialize batch processing components."""
        try:
            from .resource_allocator import ResourceAllocator
            from .batch_coordinator import BatchCoordinator
            
            self.resource_allocator = ResourceAllocator(self.gpu_manager)
            self.batch_coordinator = BatchCoordinator(self, max_concurrent_batches=2)
            self.batch_coordinator.resource_allocator = self.resource_allocator
            
            logger.info("✅ Batch processing components initialized")
            
        except Exception as e:
            logger.warning(f"⚠️  Failed to initialize batch processing: {e}")
            self.batch_coordinator = None
            self.resource_allocator = None
    
    def _init_production_pipeline(self):
        """Initialize production AI pipeline integration."""
        try:
            from ..production_ai_pipeline import ProductionAIProcessor
            
            self.production_pipeline = ProductionAIProcessor()
            logger.info("✅ Production AI pipeline integrated")
            
        except Exception as e:
            logger.warning(f"⚠️  Failed to initialize production pipeline: {e}")
            self.production_pipeline = None
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        total_systems = len(AISystemType)
        available_systems = sum(1 for status in self.system_status.values() if status.is_available)
        loaded_systems = sum(1 for status in self.system_status.values() if status.is_loaded)
        
        # Get registry stats
        registry_stats = ai_systems_registry.get_system_stats()
        
        # Calculate health metrics
        system_health = (available_systems / total_systems) * 100
        
        # Get category breakdown
        category_status = {}
        for category in ["core", "scene_motion", "text_language", "visual_enhancement", 
                        "trend_analytics", "quality_assessment", "audio_specialized"]:
            cat_systems = ai_systems_registry.get_systems_by_category(category)
            cat_loaded = sum(1 for st in cat_systems if st in self.system_status and 
                           self.system_status[st].is_available)
            category_status[category] = {
                "total": len(cat_systems),
                "loaded": cat_loaded,
                "percentage": (cat_loaded / len(cat_systems) * 100) if cat_systems else 0
            }
        
        return {
            "system_ready": available_systems > 0,
            "total_systems_target": total_systems,
            "systems_loaded": loaded_systems,
            "systems_available": available_systems,
            "system_health": system_health,
            "category_status": category_status,
            "registry_stats": registry_stats,
            "batch_processing_available": self.batch_coordinator is not None,
            "production_pipeline_available": self.production_pipeline is not None,
            "gpu_available": self.gpu_manager.is_gpu_available(),
            "performance_metrics": self.performance_metrics
        }
    
    async def process_video(
        self,
        request: ProcessingRequest,
        use_all_systems: bool = True
    ) -> ProcessingResult:
        """
        Process video through AI systems with intelligent routing.
        
        Args:
            request: Processing request with video details
            use_all_systems: Whether to use all 52 systems or just required ones
        """
        start_time = time.time()
        
        # Store request
        self.processing_queue[request.request_id] = request
        
        # Determine which systems to use
        if use_all_systems:
            systems_to_use = list(self.ai_systems.keys())
        else:
            systems_to_use = request.systems_required
        
        # Process through selected systems
        system_results = {}
        
        # Group systems by category for parallel processing
        categories = self._group_systems_by_category(systems_to_use)
        
        # Process each category in parallel where possible
        tasks = []
        for category, systems in categories.items():
            if category in ["core", "scene_motion", "visual_enhancement"]:
                # These can run in parallel
                task = asyncio.create_task(
                    self._process_category_systems(request, category, systems)
                )
                tasks.append(task)
            else:
                # Process sequentially
                category_results = await self._process_category_systems(request, category, systems)
                system_results.update(category_results)
        
        # Wait for parallel tasks
        if tasks:
            parallel_results = await asyncio.gather(*tasks)
            for results in parallel_results:
                system_results.update(results)
        
        # Create processing result
        processing_time = time.time() - start_time
        
        result = ProcessingResult(
            request_id=request.request_id,
            video_path=request.video_path,
            platform_target=request.platform_target,
            processing_time=processing_time,
            success=True,
            system_results=system_results,
            overall_viral_score=self._calculate_viral_score(system_results),
            platform_scores=self._calculate_platform_scores(system_results),
            optimization_recommendations=self._generate_recommendations(system_results)
        )
        
        # Update legacy fields for backward compatibility
        self._update_legacy_fields(result, system_results)
        
        # Cache result
        self.results_cache[request.request_id] = result
        
        # Update performance metrics
        self._update_performance_metrics(processing_time, len(systems_to_use))
        
        return result
    
    def _group_systems_by_category(self, systems: List[AISystemType]) -> Dict[str, List[AISystemType]]:
        """Group systems by their category."""
        categories = {}
        
        for system_type in systems:
            config = ai_systems_registry.get_system_config(system_type)
            if config:
                category = config.category
                if category not in categories:
                    categories[category] = []
                categories[category].append(system_type)
        
        return categories
    
    async def _process_category_systems(
        self,
        request: ProcessingRequest,
        category: str,
        systems: List[AISystemType]
    ) -> Dict[str, Dict[str, Any]]:
        """Process all systems in a category."""
        results = {}
        
        for system_type in systems:
            if system_type in self.ai_systems:
                try:
                    system = self.ai_systems[system_type]
                    
                    # Process based on system interface
                    if hasattr(system, 'process'):
                        result = await system.process({
                            'video_path': request.video_path,
                            'platform': request.platform_target,
                            'config': request.processing_config
                        })
                    elif hasattr(system, 'analyze'):
                        result = system.analyze(
                            video_path=request.video_path,
                            platform=request.platform_target
                        )
                    else:
                        # Generic processing
                        result = {
                            "processed": True,
                            "system": system_type.value,
                            "timestamp": datetime.now().isoformat()
                        }
                    
                    results[system_type.value] = result
                    
                    # Update system last used time
                    if system_type in self.system_status:
                        self.system_status[system_type].last_used = datetime.now()
                    
                except Exception as e:
                    logger.error(f"Error processing with {system_type.value}: {e}")
                    results[system_type.value] = {
                        "error": str(e),
                        "success": False
                    }
                    
                    # Update error count
                    if system_type in self.system_status:
                        self.system_status[system_type].error_count += 1
        
        return results
    
    def _calculate_viral_score(self, system_results: Dict[str, Dict[str, Any]]) -> float:
        """Calculate overall viral score from system results."""
        viral_scores = []
        
        # Extract viral scores from different systems
        if 'viral_intelligence' in system_results:
            viral_result = system_results['viral_intelligence']
            if 'viral_score' in viral_result:
                viral_scores.append(viral_result['viral_score'])
        
        if 'quality_prediction' in system_results:
            quality_result = system_results['quality_prediction']
            if 'quality_score' in quality_result:
                viral_scores.append(quality_result['quality_score'] * 0.8)
        
        if 'trend_forecasting' in system_results:
            trend_result = system_results['trend_forecasting']
            if 'trend_score' in trend_result:
                viral_scores.append(trend_result['trend_score'])
        
        # Calculate weighted average
        if viral_scores:
            return sum(viral_scores) / len(viral_scores)
        return 0.5  # Default score
    
    def _calculate_platform_scores(self, system_results: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
        """Calculate platform-specific scores."""
        platform_scores = {
            "tiktok": 0.5,
            "instagram": 0.5,
            "youtube": 0.5
        }
        
        # Extract platform scores from various systems
        for system_name, result in system_results.items():
            if 'platform_scores' in result:
                for platform, score in result['platform_scores'].items():
                    if platform in platform_scores:
                        platform_scores[platform] = max(platform_scores[platform], score)
        
        return platform_scores
    
    def _generate_recommendations(self, system_results: Dict[str, Dict[str, Any]]) -> List[str]:
        """Generate optimization recommendations from system results."""
        recommendations = []
        
        # Collect recommendations from all systems
        for system_name, result in system_results.items():
            if 'recommendations' in result:
                recommendations.extend(result['recommendations'])
            if 'optimization_suggestions' in result:
                recommendations.extend(result['optimization_suggestions'])
        
        # Remove duplicates and return top recommendations
        unique_recommendations = list(set(recommendations))
        return unique_recommendations[:10]  # Top 10 recommendations
    
    def _update_legacy_fields(self, result: ProcessingResult, system_results: Dict[str, Dict[str, Any]]):
        """Update legacy fields for backward compatibility."""
        # Map new system results to legacy fields
        if 'intake' in system_results:
            result.intake_results = system_results['intake']
        if 'clip_selection' in system_results:
            result.clip_selection_results = system_results['clip_selection']
        if 'face_emotion' in system_results:
            result.face_emotion_results = system_results['face_emotion']
        if 'transcription' in system_results:
            result.transcription_results = system_results['transcription']
        if 'pattern_recognition' in system_results:
            result.pattern_recognition_results = system_results['pattern_recognition']
        if 'viral_intelligence' in system_results:
            result.viral_intelligence_results = system_results['viral_intelligence']
    
    def _update_performance_metrics(self, processing_time: float, systems_used: int):
        """Update performance metrics."""
        if 'total_processing_time' not in self.performance_metrics:
            self.performance_metrics['total_processing_time'] = 0
            self.performance_metrics['total_requests'] = 0
            self.performance_metrics['total_systems_used'] = 0
        
        self.performance_metrics['total_processing_time'] += processing_time
        self.performance_metrics['total_requests'] += 1
        self.performance_metrics['total_systems_used'] += systems_used
        self.performance_metrics['average_processing_time'] = (
            self.performance_metrics['total_processing_time'] / 
            self.performance_metrics['total_requests']
        )
        self.performance_metrics['average_systems_per_request'] = (
            self.performance_metrics['total_systems_used'] / 
            self.performance_metrics['total_requests']
        )
    
    def get_ai_systems_health(self) -> Dict[str, Any]:
        """Get detailed health status of all AI systems."""
        health_report = {
            "timestamp": datetime.now().isoformat(),
            "overall_health": "healthy",
            "systems": {},
            "categories": {},
            "issues": []
        }
        
        # Check each system
        total_errors = 0
        for system_type, status in self.system_status.items():
            system_health = {
                "available": status.is_available,
                "loaded": status.is_loaded,
                "error_count": status.error_count,
                "last_used": status.last_used.isoformat() if status.last_used else None,
                "performance_score": status.performance_score
            }
            
            # Determine health status
            if not status.is_available:
                system_health["status"] = "offline"
                health_report["issues"].append(f"{system_type.value} is offline")
            elif status.error_count > 10:
                system_health["status"] = "unhealthy"
                health_report["issues"].append(f"{system_type.value} has high error count")
                total_errors += status.error_count
            elif status.error_count > 5:
                system_health["status"] = "degraded"
            else:
                system_health["status"] = "healthy"
            
            health_report["systems"][system_type.value] = system_health
        
        # Category health
        for category in ["core", "scene_motion", "text_language", "visual_enhancement", 
                        "trend_analytics", "quality_assessment", "audio_specialized"]:
            cat_systems = ai_systems_registry.get_systems_by_category(category)
            healthy_count = sum(
                1 for st in cat_systems 
                if st in self.system_status and 
                self.system_status[st].is_available and 
                self.system_status[st].error_count < 5
            )
            
            health_report["categories"][category] = {
                "total": len(cat_systems),
                "healthy": healthy_count,
                "health_percentage": (healthy_count / len(cat_systems) * 100) if cat_systems else 0
            }
        
        # Overall health determination
        if total_errors > 100 or len(health_report["issues"]) > 10:
            health_report["overall_health"] = "unhealthy"
        elif total_errors > 50 or len(health_report["issues"]) > 5:
            health_report["overall_health"] = "degraded"
        
        return health_report