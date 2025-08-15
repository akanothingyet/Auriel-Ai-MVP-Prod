"""
Integration Bridge - Bridge between old and new AI architectures
===============================================================

This module provides a bridge between the legacy orchestrator system and the
new modular AI architecture, enabling safe migration with feature flags and
fallback capabilities.
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional
from pathlib import Path

from .feature_flags import get_flag_manager, should_use_new_architecture, should_enable_fallback
from .ai_system_registry import get_registry
from .ai_orchestrator import get_orchestrator

logger = logging.getLogger(__name__)

class AIArchitectureBridge:
    """
    Bridge between legacy and new AI architectures
    
    This class provides a unified interface that can route requests to either
    the legacy orchestrator or the new modular system based on feature flags
    and system availability.
    """
    
    def __init__(self):
        """Initialize the architecture bridge"""
        self.flag_manager = get_flag_manager()
        self.new_registry = None
        self.new_orchestrator = None
        self.legacy_orchestrator = None
        
        # Statistics
        self.request_stats = {
            'total_requests': 0,
            'new_architecture_requests': 0,
            'legacy_architecture_requests': 0,
            'fallback_requests': 0,
            'failed_requests': 0
        }
        
        logger.info("AI Architecture Bridge initialized")
    
    async def initialize(self):
        """Initialize both architectures"""
        try:
            # Initialize new architecture if enabled
            if self.flag_manager.is_enabled('new_ai_architecture_enabled'):
                await self._initialize_new_architecture()
            
            # Initialize legacy orchestrator
            await self._initialize_legacy_orchestrator()
            
            logger.info("Architecture bridge initialization complete")
            
        except Exception as e:
            logger.error(f"Failed to initialize architecture bridge: {e}")
            raise
    
    async def _initialize_new_architecture(self):
        """Initialize the new modular architecture"""
        try:
            # Initialize registry
            self.new_registry = get_registry()
            await self.new_registry.discover_systems()
            
            # Load systems that are enabled
            load_results = await self.new_registry.load_all_systems()
            successful_loads = sum(1 for success in load_results.values() if success)
            
            logger.info(f"New architecture: {successful_loads}/{len(load_results)} systems loaded")
            
            # Initialize orchestrator
            self.new_orchestrator = get_orchestrator()
            
            logger.info("New AI architecture initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize new architecture: {e}")
            self.new_registry = None
            self.new_orchestrator = None
    
    async def _initialize_legacy_orchestrator(self):
        """Initialize the legacy orchestrator"""
        try:
            # Import legacy orchestrator
            import sys
            sys.path.append('C:\\Users\\Tony\\Documents\\GitHub\\Auriel AI - Repositories\\auriel-ai-mvp\\infrastructure\\scripts\\cross-platform\\utilities')
            
            from simplified_ai_orchestrator import get_orchestrator as get_legacy_orchestrator
            self.legacy_orchestrator = get_legacy_orchestrator()
            
            # Initialize if needed
            if hasattr(self.legacy_orchestrator, 'initialize'):
                await self.legacy_orchestrator.initialize()
            
            logger.info("Legacy orchestrator initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize legacy orchestrator: {e}")
            self.legacy_orchestrator = None
    
    async def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process video using the appropriate architecture
        
        Args:
            video_path: Path to video file
            metadata: Optional metadata
            
        Returns:
            Processing results
        """
        self.request_stats['total_requests'] += 1
        start_time = time.time()
        
        try:
            # Determine which architecture to use for each system
            system_routing = await self._determine_system_routing()
            
            # If any systems should use new architecture, try new system first
            if system_routing['use_new_architecture']:
                try:
                    result = await self._process_with_new_architecture(
                        video_path, metadata, system_routing
                    )
                    self.request_stats['new_architecture_requests'] += 1
                    
                    processing_time = time.time() - start_time
                    result['bridge_metadata'] = {
                        'architecture_used': 'new',
                        'processing_time': processing_time,
                        'system_routing': system_routing
                    }
                    
                    return result
                    
                except Exception as e:
                    logger.warning(f"New architecture failed, attempting fallback: {e}")
                    
                    if should_enable_fallback():
                        result = await self._process_with_legacy(video_path, metadata)
                        self.request_stats['fallback_requests'] += 1
                        
                        processing_time = time.time() - start_time
                        result['bridge_metadata'] = {
                            'architecture_used': 'legacy_fallback',
                            'processing_time': processing_time,
                            'fallback_reason': str(e)
                        }
                        
                        return result
                    else:
                        raise
            
            # Use legacy architecture
            result = await self._process_with_legacy(video_path, metadata)
            self.request_stats['legacy_architecture_requests'] += 1
            
            processing_time = time.time() - start_time
            result['bridge_metadata'] = {
                'architecture_used': 'legacy',
                'processing_time': processing_time,
                'system_routing': system_routing
            }
            
            return result
            
        except Exception as e:
            self.request_stats['failed_requests'] += 1
            logger.error(f"Video processing failed in bridge: {e}")
            
            # Return error in legacy format for compatibility
            return {
                'error': str(e),
                'bridge_metadata': {
                    'architecture_used': 'none',
                    'processing_time': time.time() - start_time,
                    'error': str(e)
                }
            }
    
    async def _determine_system_routing(self) -> Dict[str, Any]:
        """Determine which architecture to use for each system"""
        routing = {
            'use_new_architecture': False,
            'system_assignments': {},
            'available_systems': {
                'new': [],
                'legacy': []
            }
        }
        
        # Check which systems are available in new architecture
        if self.new_registry:
            new_systems = self.new_registry.list_systems(loaded_only=True)
            routing['available_systems']['new'] = [s.system_id for s in new_systems]
        
        # Check legacy systems
        if self.legacy_orchestrator and hasattr(self.legacy_orchestrator, 'working_systems'):
            routing['available_systems']['legacy'] = list(self.legacy_orchestrator.working_systems.keys())
        
        # Determine routing for each system
        all_system_ids = ['01', '02', '03', '04', '05', '06']  # Known working systems
        
        for system_id in all_system_ids:
            use_new = should_use_new_architecture(system_id)
            
            # Check if system is actually available in new architecture
            if use_new and system_id in routing['available_systems']['new']:
                routing['system_assignments'][system_id] = 'new'
                routing['use_new_architecture'] = True
            else:
                routing['system_assignments'][system_id] = 'legacy'
        
        return routing
    
    async def _process_with_new_architecture(self, video_path: str, metadata: Optional[Dict], routing: Dict) -> Dict[str, Any]:
        """Process using new modular architecture"""
        if not self.new_orchestrator:
            raise Exception("New orchestrator not available")
        
        # Create processing request
        request_id = await self.new_orchestrator.submit_pipeline_request(
            pipeline_id='standard_video',
            input_data={'video_path': video_path},
            metadata=metadata or {}
        )
        
        # Wait for completion (simplified for now)
        max_wait_time = 300  # 5 minutes
        wait_interval = 1
        elapsed_time = 0
        
        while elapsed_time < max_wait_time:
            status = await self.new_orchestrator.get_request_status(request_id)
            if not status:
                raise Exception("Request status not found")
            
            if status['status'] == 'completed':
                # Convert to legacy format for compatibility
                return self._convert_new_result_to_legacy(status, video_path)
            elif status['status'] == 'failed':
                raise Exception(f"Processing failed: {status.get('errors', {})}")
            
            await asyncio.sleep(wait_interval)
            elapsed_time += wait_interval
        
        raise Exception("Processing timeout")
    
    async def _process_with_legacy(self, video_path: str, metadata: Optional[Dict]) -> Dict[str, Any]:
        """Process using legacy orchestrator"""
        if not self.legacy_orchestrator:
            raise Exception("Legacy orchestrator not available")
        
        # Use legacy orchestrator method
        if hasattr(self.legacy_orchestrator, 'process_video_with_progress'):
            return await self.legacy_orchestrator.process_video_with_progress(video_path, metadata)
        elif hasattr(self.legacy_orchestrator, 'process_video'):
            return await self.legacy_orchestrator.process_video(video_path, metadata)
        else:
            raise Exception("Legacy orchestrator does not support video processing")
    
    def _convert_new_result_to_legacy(self, new_result: Dict, video_path: str) -> Dict[str, Any]:
        """Convert new architecture result to legacy format"""
        # This is a simplified conversion - would need to be expanded for full compatibility
        
        legacy_result = {
            'video_path': video_path,
            'request_id': new_result.get('request_id'),
            'status': 'completed',
            'processing_time': new_result.get('processing_time', 0),
            'systems_used': new_result.get('assigned_systems', []),
            'results': new_result.get('results', {}),
            'total_clips': 0,  # Would need to be calculated from results
            'clips': [],  # Would need to be extracted from results
            'architecture': 'new_modular'
        }
        
        # Extract system-specific results
        results = new_result.get('results', {})
        
        # Convert object detection results if present
        if '02' in results:
            obj_detection = results['02']
            if isinstance(obj_detection, dict) and 'data' in obj_detection:
                legacy_result['object_detection'] = obj_detection['data']
        
        # Convert scene detection results if present
        if '01' in results:
            scene_detection = results['01']
            if isinstance(scene_detection, dict) and 'data' in scene_detection:
                legacy_result['scene_detection'] = scene_detection['data']
        
        return legacy_result
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get health status of both architectures"""
        status = {
            'bridge_status': 'healthy',
            'new_architecture': {
                'available': self.new_orchestrator is not None,
                'systems_loaded': 0,
                'healthy_systems': 0
            },
            'legacy_architecture': {
                'available': self.legacy_orchestrator is not None,
                'systems_active': 0
            },
            'request_stats': self.request_stats.copy(),
            'feature_flags': {
                'new_architecture_enabled': self.flag_manager.is_enabled('new_ai_architecture_enabled'),
                'auto_fallback_enabled': self.flag_manager.is_enabled('auto_fallback_enabled')
            }
        }
        
        # Get new architecture status
        if self.new_registry:
            systems = self.new_registry.list_systems()
            loaded_systems = self.new_registry.list_systems(loaded_only=True)
            healthy_systems = [s for s in loaded_systems if s.is_healthy]
            
            status['new_architecture']['systems_loaded'] = len(loaded_systems)
            status['new_architecture']['healthy_systems'] = len(healthy_systems)
            status['new_architecture']['total_systems'] = len(systems)
        
        # Get legacy architecture status
        if self.legacy_orchestrator:
            try:
                if hasattr(self.legacy_orchestrator, 'working_systems'):
                    status['legacy_architecture']['systems_active'] = len(self.legacy_orchestrator.working_systems)
                elif hasattr(self.legacy_orchestrator, 'get_active_systems_count'):
                    status['legacy_architecture']['systems_active'] = self.legacy_orchestrator.get_active_systems_count()
            except Exception as e:
                logger.warning(f"Could not get legacy orchestrator status: {e}")
        
        return status
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get detailed system status from both architectures"""
        system_status = {
            'new_architecture_systems': {},
            'legacy_architecture_systems': {}
        }
        
        # Get new architecture systems
        if self.new_registry:
            for system_id, system_info in self.new_registry.systems.items():
                system_status['new_architecture_systems'][system_id] = {
                    'name': system_info.name,
                    'version': system_info.version,
                    'type': system_info.system_type.value,
                    'loaded': system_info.is_loaded,
                    'healthy': system_info.is_healthy,
                    'priority': system_info.priority.value
                }
        
        # Get legacy architecture systems
        if self.legacy_orchestrator and hasattr(self.legacy_orchestrator, 'working_systems'):
            for system_name, system_obj in self.legacy_orchestrator.working_systems.items():
                system_id = getattr(system_obj, 'system_id', 'unknown')
                system_status['legacy_architecture_systems'][system_id] = {
                    'name': system_name,
                    'available': True,
                    'type': 'legacy'
                }
        
        return system_status
    
    async def shutdown(self):
        """Shutdown both architectures"""
        logger.info("Shutting down AI Architecture Bridge...")
        
        try:
            # Shutdown new orchestrator
            if self.new_orchestrator and hasattr(self.new_orchestrator, 'shutdown'):
                await self.new_orchestrator.shutdown()
            
            # Shutdown legacy orchestrator
            if self.legacy_orchestrator and hasattr(self.legacy_orchestrator, 'shutdown'):
                await self.legacy_orchestrator.shutdown()
            
            logger.info("AI Architecture Bridge shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during bridge shutdown: {e}")


# Global bridge instance
_bridge_instance: Optional[AIArchitectureBridge] = None

def get_bridge() -> AIArchitectureBridge:
    """Get the global architecture bridge instance"""
    global _bridge_instance
    if _bridge_instance is None:
        _bridge_instance = AIArchitectureBridge()
    return _bridge_instance

async def initialize_bridge() -> AIArchitectureBridge:
    """Initialize the global architecture bridge"""
    bridge = get_bridge()
    await bridge.initialize()
    return bridge