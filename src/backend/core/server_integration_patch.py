"""
Server Integration Patch - Integration patch for auriel_real_server.py
======================================================================

This module provides the necessary patches and integration code to add the
new AI architecture to the existing auriel_real_server.py without breaking
the existing functionality.

This is designed to be imported by the server to add new architecture support.
"""

import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

# Add src directory to path
src_path = Path(__file__).parent.parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

# Import new architecture components
from backend.core.integration_bridge import get_bridge, initialize_bridge
from backend.core.feature_flags import get_flag_manager, is_enabled
from backend.core.ai_system_registry import get_registry
from backend.core.ai_orchestrator import get_orchestrator

logger = logging.getLogger(__name__)

class ServerIntegrationPatch:
    """
    Patch for auriel_real_server.py to add new architecture support
    """
    
    def __init__(self):
        self.bridge = None
        self.flag_manager = None
        self.integration_enabled = False
        
    async def initialize(self):
        """Initialize the new architecture integration"""
        try:
            logger.info("Initializing new AI architecture integration...")
            
            # Initialize feature flag manager
            self.flag_manager = get_flag_manager()
            
            # Check if new architecture should be initialized
            if is_enabled('new_ai_architecture_enabled'):
                logger.info("New AI architecture is enabled, initializing bridge...")
                self.bridge = await initialize_bridge()
                self.integration_enabled = True
                logger.info("New AI architecture integration complete")
            else:
                logger.info("New AI architecture disabled by feature flags")
                self.integration_enabled = False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize new architecture integration: {e}")
            self.integration_enabled = False
            return False
    
    async def enhanced_process_video(self, video_path: str, metadata: Optional[Dict] = None, legacy_orchestrator=None) -> Dict[str, Any]:
        """
        Enhanced video processing that can use new or legacy architecture
        
        This method wraps the video processing to use the bridge if available,
        falling back to legacy orchestrator if needed.
        """
        try:
            # If bridge is available and enabled, use it
            if self.bridge and self.integration_enabled:
                logger.info(f"Processing video with integrated architecture: {video_path}")
                
                result = await self.bridge.process_video(video_path, metadata)
                
                # Add integration metadata
                result['integration_metadata'] = {
                    'bridge_used': True,
                    'architecture_available': 'both',
                    'feature_flags_active': True
                }
                
                return result
            
            # Fall back to legacy orchestrator
            elif legacy_orchestrator:
                logger.info(f"Processing video with legacy orchestrator: {video_path}")
                
                if hasattr(legacy_orchestrator, 'process_video_with_progress'):
                    result = await legacy_orchestrator.process_video_with_progress(video_path, metadata)
                elif hasattr(legacy_orchestrator, 'process_video'):
                    result = await legacy_orchestrator.process_video(video_path, metadata)
                else:
                    raise Exception("Legacy orchestrator does not support video processing")
                
                # Add integration metadata
                result['integration_metadata'] = {
                    'bridge_used': False,
                    'architecture_available': 'legacy_only',
                    'feature_flags_active': False
                }
                
                return result
            
            else:
                raise Exception("No video processing architecture available")
                
        except Exception as e:
            logger.error(f"Enhanced video processing failed: {e}")
            
            # Return error in expected format
            return {
                'error': str(e),
                'video_path': video_path,
                'integration_metadata': {
                    'bridge_used': False,
                    'architecture_available': 'none',
                    'error': str(e)
                }
            }
    
    def get_enhanced_health_status(self, legacy_orchestrator=None) -> Dict[str, Any]:
        """Get enhanced health status including new architecture"""
        health_status = {
            'timestamp': time.time(),
            'integration_enabled': self.integration_enabled,
            'feature_flags_active': self.flag_manager is not None,
        }
        
        # Get bridge health if available
        if self.bridge:
            try:
                bridge_health = self.bridge.get_health_status()
                health_status['bridge_status'] = bridge_health
            except Exception as e:
                health_status['bridge_error'] = str(e)
        
        # Get legacy orchestrator health
        if legacy_orchestrator:
            try:
                if hasattr(legacy_orchestrator, 'health_check'):
                    legacy_health = legacy_orchestrator.health_check()
                    health_status['legacy_orchestrator'] = legacy_health
                else:
                    health_status['legacy_orchestrator'] = {'status': 'available', 'method': 'unknown'}
            except Exception as e:
                health_status['legacy_orchestrator'] = {'status': 'error', 'error': str(e)}
        else:
            health_status['legacy_orchestrator'] = {'status': 'not_available'}
        
        # Get feature flag status
        if self.flag_manager:
            try:
                flag_report = self.flag_manager.get_flag_status_report()
                health_status['feature_flags'] = {
                    'total_flags': flag_report['total_flags'],
                    'enabled_flags': flag_report['enabled_flags'],
                    'key_flags': {
                        'new_architecture_enabled': is_enabled('new_ai_architecture_enabled'),
                        'auto_fallback_enabled': is_enabled('auto_fallback_enabled'),
                        'system_02_new_architecture': is_enabled('system_02_new_architecture')
                    }
                }
            except Exception as e:
                health_status['feature_flags'] = {'error': str(e)}
        
        return health_status
    
    def get_enhanced_system_status(self, legacy_orchestrator=None) -> Dict[str, Any]:
        """Get enhanced system status from both architectures"""
        system_status = {
            'timestamp': time.time(),
            'integration_enabled': self.integration_enabled
        }
        
        # Get bridge system status if available
        if self.bridge:
            try:
                bridge_systems = self.bridge.get_system_status()
                system_status['new_architecture'] = bridge_systems
            except Exception as e:
                system_status['new_architecture_error'] = str(e)
        
        # Get legacy system status
        if legacy_orchestrator:
            try:
                if hasattr(legacy_orchestrator, 'get_system_status'):
                    legacy_systems = legacy_orchestrator.get_system_status()
                    system_status['legacy_architecture'] = legacy_systems
                elif hasattr(legacy_orchestrator, 'working_systems'):
                    working_systems = {}
                    for name, system_obj in legacy_orchestrator.working_systems.items():
                        system_id = getattr(system_obj, 'system_id', 'unknown')
                        working_systems[system_id] = {
                            'name': name,
                            'available': True,
                            'type': 'legacy'
                        }
                    system_status['legacy_architecture'] = {'systems': working_systems}
            except Exception as e:
                system_status['legacy_architecture_error'] = str(e)
        
        return system_status
    
    async def shutdown(self):
        """Shutdown integration components"""
        try:
            logger.info("Shutting down server integration patch...")
            
            if self.bridge:
                await self.bridge.shutdown()
            
            logger.info("Server integration patch shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during integration patch shutdown: {e}")


# Global integration patch instance
_patch_instance: Optional[ServerIntegrationPatch] = None

def get_server_patch() -> ServerIntegrationPatch:
    """Get the global server integration patch"""
    global _patch_instance
    if _patch_instance is None:
        _patch_instance = ServerIntegrationPatch()
    return _patch_instance

async def initialize_server_patch() -> ServerIntegrationPatch:
    """Initialize the server integration patch"""
    patch = get_server_patch()
    await patch.initialize()
    return patch

# Convenience functions for server integration
async def enhanced_process_video(video_path: str, metadata: Optional[Dict] = None, legacy_orchestrator=None) -> Dict[str, Any]:
    """Process video with enhanced architecture support"""
    patch = get_server_patch()
    return await patch.enhanced_process_video(video_path, metadata, legacy_orchestrator)

def get_enhanced_health_status(legacy_orchestrator=None) -> Dict[str, Any]:
    """Get enhanced health status"""
    patch = get_server_patch()
    return patch.get_enhanced_health_status(legacy_orchestrator)

def get_enhanced_system_status(legacy_orchestrator=None) -> Dict[str, Any]:
    """Get enhanced system status"""
    patch = get_server_patch()
    return patch.get_enhanced_system_status(legacy_orchestrator)


# Example integration code for auriel_real_server.py
"""
To integrate this into auriel_real_server.py, add the following code:

# At the top of the file, after other imports:
try:
    from src.backend.core.server_integration_patch import (
        initialize_server_patch, 
        enhanced_process_video,
        get_enhanced_health_status,
        get_enhanced_system_status
    )
    NEW_ARCHITECTURE_AVAILABLE = True
    print("[INFO] New AI architecture integration available")
except ImportError as e:
    NEW_ARCHITECTURE_AVAILABLE = False
    print(f"[INFO] New AI architecture not available: {e}")

# In the startup_event_handler function:
if NEW_ARCHITECTURE_AVAILABLE:
    try:
        global server_integration_patch
        server_integration_patch = await initialize_server_patch()
        print("[INFO] New AI architecture integration initialized")
    except Exception as e:
        print(f"[WARNING] New architecture integration failed: {e}")
        server_integration_patch = None

# Replace video processing calls with:
if NEW_ARCHITECTURE_AVAILABLE and server_integration_patch:
    result = await enhanced_process_video(video_path, metadata, ai_orchestrator)
else:
    result = await ai_orchestrator.process_video_with_progress(video_path, metadata)

# Replace health checks with:
if NEW_ARCHITECTURE_AVAILABLE:
    health = get_enhanced_health_status(ai_orchestrator)
else:
    health = ai_orchestrator.health_check() if ai_orchestrator else {"status": "starting"}

# Replace system status calls with:
if NEW_ARCHITECTURE_AVAILABLE:
    status = get_enhanced_system_status(ai_orchestrator)
else:
    status = ai_orchestrator.get_system_status() if ai_orchestrator else {}
"""