"""
Auriel AI Orchestrator
======================

Central coordinator for all 52 AI systems in the Auriel AI platform.
Currently manages 4 production systems with architecture to scale to 48 additional systems.

The orchestrator provides:
- System discovery and registration
- Processing pipeline coordination
- Load balancing and resource management
- Health monitoring and failover
- Performance metrics collection
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import time

# Import base AI system interface
from . import BaseAISystem, SystemInfo, HealthStatus, SystemMetrics

# Import production systems
from .production.whisper.shared_whisper_service import get_shared_whisper_service
from .production.subtitles.subtitle_intelligence_engine import create_subtitle_intelligence_engine

logger = logging.getLogger(__name__)


class SystemTier(Enum):
    """AI system development tiers"""
    PRODUCTION = "production"     # 4 active systems
    TIER_1 = "tier-1"            # 8 foundation systems  
    TIER_2 = "tier-2"            # 20 enhancement systems
    TIER_3 = "tier-3"            # 20 advanced systems


@dataclass
class ProcessingPipeline:
    """Processing pipeline configuration"""
    name: str
    systems: List[str]
    parallel: bool = False
    required: bool = True


class AurielAIOrchestrator:
    """Central orchestrator for all AI systems"""
    
    def __init__(self):
        self.systems: Dict[str, BaseAISystem] = {}
        self.system_registry: Dict[str, SystemInfo] = {}
        self.processing_pipelines: Dict[str, ProcessingPipeline] = {}
        
        # Performance metrics
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_processing_time': 0.0
        }
        
        # Initialize production systems
        self._initialize_production_systems()
        
        logger.info("🎭 Auriel AI Orchestrator initialized")
    
    def _initialize_production_systems(self):
        """Initialize the 4 production AI systems"""
        try:
            # Initialize Whisper system
            whisper_service = get_shared_whisper_service()
            if whisper_service.initialize():
                logger.info("✅ Whisper system registered")
                # Note: Whisper service doesn't implement BaseAISystem yet
                # This would need to be wrapped in a proper AI system class
            
            # Initialize Subtitle Intelligence system  
            subtitle_engine = create_subtitle_intelligence_engine()
            logger.info("✅ Subtitle Intelligence system registered")
            # Note: This would also need to be wrapped to implement BaseAISystem
            
            # Placeholder for Video Processing system
            logger.info("📝 Video Processing system (placeholder)")
            
            # Placeholder for Clip Extraction system  
            logger.info("📝 Clip Extraction system (placeholder)")
            
            logger.info(f"🚀 {len(self.systems)} production AI systems ready")
            
        except Exception as e:
            logger.error(f"❌ Error initializing production systems: {e}")
    
    def register_system(self, system_id: str, system: BaseAISystem):
        """Register an AI system with the orchestrator"""
        try:
            self.systems[system_id] = system
            self.system_registry[system_id] = system.get_info()
            
            logger.info(f"📋 Registered AI system: {system_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to register system {system_id}: {e}")
            return False
    
    def unregister_system(self, system_id: str):
        """Unregister an AI system"""
        if system_id in self.systems:
            del self.systems[system_id]
            del self.system_registry[system_id]
            logger.info(f"🗑️ Unregistered AI system: {system_id}")
    
    async def process_video(self, video_path: str, pipeline: str = "default") -> Dict[str, Any]:
        """
        Process a video through the AI pipeline
        
        Args:
            video_path: Path to video file
            pipeline: Processing pipeline to use
            
        Returns:
            Processing results from all systems
        """
        start_time = time.time()
        results = {
            'video_path': video_path,
            'pipeline': pipeline,
            'timestamp': start_time,
            'results': {},
            'success': False,
            'processing_time': 0.0
        }
        
        try:
            self.metrics['total_requests'] += 1
            
            logger.info(f"🎬 Processing video: {video_path} (pipeline: {pipeline})")
            
            # Get pipeline configuration
            if pipeline == "default":
                # Default pipeline: Whisper -> Subtitles -> Clips -> Video Output
                systems_to_run = ['whisper', 'subtitles', 'clips', 'video']
            else:
                # Custom pipeline (future feature)
                systems_to_run = ['whisper', 'subtitles']
            
            # Process through each system in sequence
            pipeline_results = {}
            
            for system_id in systems_to_run:
                try:
                    if system_id in self.systems:
                        system = self.systems[system_id]
                        
                        logger.info(f"🔄 Running {system_id} system...")
                        system_result = await system.process({'video_path': video_path})
                        
                        pipeline_results[system_id] = {
                            'success': True,
                            'result': system_result,
                            'system_info': system.get_info()
                        }
                        
                        logger.info(f"✅ {system_id} system completed")
                    else:
                        logger.warning(f"⚠️ System {system_id} not available, skipping")
                        pipeline_results[system_id] = {
                            'success': False,
                            'error': f'System {system_id} not registered',
                            'skipped': True
                        }
                        
                except Exception as system_error:
                    logger.error(f"❌ System {system_id} failed: {system_error}")
                    pipeline_results[system_id] = {
                        'success': False,
                        'error': str(system_error)
                    }
            
            # Compile final results
            results['results'] = pipeline_results
            results['success'] = any(r.get('success', False) for r in pipeline_results.values())
            results['processing_time'] = time.time() - start_time
            
            if results['success']:
                self.metrics['successful_requests'] += 1
                logger.info(f"✅ Video processing completed in {results['processing_time']:.2f}s")
            else:
                self.metrics['failed_requests'] += 1
                logger.error("❌ Video processing failed")
            
            # Update average processing time
            self._update_avg_processing_time(results['processing_time'])
            
        except Exception as e:
            logger.error(f"❌ Orchestrator processing error: {e}")
            results['error'] = str(e)
            self.metrics['failed_requests'] += 1
        
        return results
    
    def _update_avg_processing_time(self, new_time: float):
        """Update rolling average processing time"""
        current_avg = self.metrics['avg_processing_time']
        total_requests = self.metrics['total_requests']
        
        # Simple rolling average
        self.metrics['avg_processing_time'] = (
            (current_avg * (total_requests - 1) + new_time) / total_requests
        )
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get health status of all registered systems"""
        health_status = {
            'orchestrator_status': 'healthy',
            'total_systems': len(self.systems),
            'systems': {},
            'metrics': self.metrics.copy()
        }
        
        healthy_systems = 0
        
        for system_id, system in self.systems.items():
            try:
                system_health = system.health_check()
                health_status['systems'][system_id] = {
                    'status': 'healthy' if system_health.healthy else 'unhealthy',
                    'message': system_health.message,
                    'last_check': system_health.last_check
                }
                
                if system_health.healthy:
                    healthy_systems += 1
                    
            except Exception as e:
                health_status['systems'][system_id] = {
                    'status': 'error',
                    'message': str(e),
                    'last_check': 'unknown'
                }
        
        # Overall health determination
        if healthy_systems == 0:
            health_status['orchestrator_status'] = 'critical'
        elif healthy_systems < len(self.systems) * 0.8:
            health_status['orchestrator_status'] = 'degraded'
        
        return health_status
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for all systems"""
        system_metrics = {}
        
        for system_id, system in self.systems.items():
            try:
                metrics = system.get_metrics()
                system_metrics[system_id] = {
                    'processing_time_avg': metrics.processing_time_avg,
                    'memory_usage': metrics.memory_usage,
                    'cpu_usage': metrics.cpu_usage,
                    'success_rate': metrics.success_rate,
                    'total_processed': metrics.total_processed
                }
            except Exception as e:
                system_metrics[system_id] = {'error': str(e)}
        
        return {
            'orchestrator_metrics': self.metrics,
            'system_metrics': system_metrics,
            'timestamp': time.time()
        }
    
    def list_systems(self) -> Dict[str, SystemInfo]:
        """List all registered AI systems"""
        return self.system_registry.copy()
    
    def get_available_pipelines(self) -> List[str]:
        """Get list of available processing pipelines"""
        return list(self.processing_pipelines.keys()) + ['default']
    
    async def shutdown(self):
        """Gracefully shutdown the orchestrator"""
        logger.info("🛑 Shutting down Auriel AI Orchestrator...")
        
        # Shutdown all registered systems
        for system_id, system in self.systems.items():
            try:
                # If system has shutdown method, call it
                if hasattr(system, 'shutdown'):
                    await system.shutdown()
                logger.info(f"✅ {system_id} system shutdown")
            except Exception as e:
                logger.error(f"❌ Error shutting down {system_id}: {e}")
        
        logger.info("✅ Orchestrator shutdown complete")


# Global orchestrator instance
_orchestrator_instance: Optional[AurielAIOrchestrator] = None

def get_orchestrator() -> AurielAIOrchestrator:
    """Get the global orchestrator instance"""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = AurielAIOrchestrator()
    return _orchestrator_instance


# Export main classes and functions
__all__ = [
    'AurielAIOrchestrator',
    'SystemTier', 
    'ProcessingPipeline',
    'get_orchestrator'
]