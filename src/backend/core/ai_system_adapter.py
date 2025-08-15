"""
AI System Adapter - Universal adapter for all AI systems
=======================================================

This module provides a universal adapter that wraps AI engines to conform
to the interface expected by the orchestrator. It handles async/await issues
and provides a standardized interface for all AI systems.
"""

import asyncio
import logging
from typing import Any, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class AISystemAdapter:
    """
    Universal adapter for AI systems to work with the orchestrator.
    
    This adapter:
    1. Wraps any AI engine class
    2. Provides standardized process() and health_check() methods
    3. Handles async/await conversion
    4. Provides error handling and monitoring
    """
    
    def __init__(self, engine_instance: Any, system_id: str):
        """
        Initialize the adapter with an engine instance
        
        Args:
            engine_instance: The actual AI engine instance
            system_id: System ID for logging/tracking
        """
        self.engine = engine_instance
        self.system_id = system_id
        self.is_initialized = False
        self.last_health_check = None
        
        logger.info(f"Created AI System Adapter for system {system_id}")
    
    async def initialize(self) -> bool:
        """Initialize the wrapped system"""
        try:
            # Check if engine has initialize method
            if hasattr(self.engine, 'initialize'):
                if asyncio.iscoroutinefunction(self.engine.initialize):
                    result = await self.engine.initialize()
                else:
                    result = self.engine.initialize()
                
                self.is_initialized = bool(result)
            else:
                # No initialize method, assume it's ready
                self.is_initialized = True
            
            logger.info(f"System {self.system_id} initialized: {self.is_initialized}")
            return self.is_initialized
            
        except Exception as e:
            logger.error(f"Failed to initialize system {self.system_id}: {e}")
            self.is_initialized = False
            return False
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on the wrapped system"""
        self.last_health_check = datetime.now()
        
        try:
            if hasattr(self.engine, 'health_check'):
                if asyncio.iscoroutinefunction(self.engine.health_check):
                    result = await self.engine.health_check()
                else:
                    result = self.engine.health_check()
                
                # Standardize the result format
                if isinstance(result, bool):
                    return {
                        'system_id': self.system_id,
                        'is_healthy': result,
                        'status': 'healthy' if result else 'error',
                        'last_check': self.last_health_check.isoformat(),
                        'initialized': self.is_initialized
                    }
                elif isinstance(result, dict):
                    result.update({
                        'system_id': self.system_id,
                        'last_check': self.last_health_check.isoformat(),
                        'initialized': self.is_initialized
                    })
                    return result
                else:
                    # Convert any other result to boolean
                    is_healthy = bool(result)
                    return {
                        'system_id': self.system_id,
                        'is_healthy': is_healthy,
                        'status': 'healthy' if is_healthy else 'error',
                        'last_check': self.last_health_check.isoformat(),
                        'initialized': self.is_initialized
                    }
            else:
                # No health check method, return basic status
                return {
                    'system_id': self.system_id,
                    'is_healthy': self.is_initialized,
                    'status': 'healthy' if self.is_initialized else 'not_initialized',
                    'last_check': self.last_health_check.isoformat(),
                    'initialized': self.is_initialized
                }
                
        except Exception as e:
            logger.error(f"Health check failed for system {self.system_id}: {e}")
            return {
                'system_id': self.system_id,
                'is_healthy': False,
                'status': 'error',
                'error': str(e),
                'last_check': self.last_health_check.isoformat(),
                'initialized': self.is_initialized
            }
    
    async def process(self, input_data: Any) -> Dict[str, Any]:
        """
        Process input through the wrapped system.
        This method adapts different engine interfaces to a standard one.
        """
        try:
            if not self.is_initialized:
                await self.initialize()
            
            # Try different method names that engines might have
            process_methods = ['process_video', 'process', 'analyze', 'detect', 'run']
            
            for method_name in process_methods:
                if hasattr(self.engine, method_name):
                    method = getattr(self.engine, method_name)
                    
                    # Handle the input data format
                    if isinstance(input_data, dict) and 'video_path' in input_data:
                        # Video processing
                        video_path = input_data['video_path']
                        # Filter out common kwargs that might not be supported by all engines
                        excluded_kwargs = {'video_path', 'user_id', 'session_id', 'request_id', 'metadata'}
                        kwargs = {k: v for k, v in input_data.items() if k not in excluded_kwargs}
                        
                        try:
                            if asyncio.iscoroutinefunction(method):
                                result = await method(video_path, **kwargs)
                            else:
                                result = method(video_path, **kwargs)
                        except TypeError as te:
                            # If method doesn't accept kwargs, try without them
                            logger.debug(f"Method {method_name} doesn't accept kwargs, retrying without them")
                            if asyncio.iscoroutinefunction(method):
                                result = await method(video_path)
                            else:
                                result = method(video_path)
                    else:
                        # Generic processing
                        if asyncio.iscoroutinefunction(method):
                            result = await method(input_data)
                        else:
                            result = method(input_data)
                    
                    # Ensure result is in dict format
                    if not isinstance(result, dict):
                        result = {
                            'system_id': self.system_id,
                            'result': result,
                            'success': True,
                            'processed_at': datetime.now().isoformat()
                        }
                    else:
                        # Add system metadata if not present
                        if 'system_id' not in result:
                            result['system_id'] = self.system_id
                        if 'processed_at' not in result:
                            result['processed_at'] = datetime.now().isoformat()
                    
                    logger.info(f"System {self.system_id} processed input successfully using {method_name}")
                    return result
            
            # No suitable method found
            raise AttributeError(f"System {self.system_id} has no suitable processing method")
            
        except Exception as e:
            logger.error(f"Processing failed for system {self.system_id}: {e}")
            return {
                'system_id': self.system_id,
                'success': False,
                'error': str(e),
                'processed_at': datetime.now().isoformat()
            }
    
    async def process_with_monitoring(self, input_data: Any) -> Dict[str, Any]:
        """
        Process input with additional monitoring and metrics.
        This is an enhanced version of process() that adds timing and health metrics.
        """
        start_time = datetime.now()
        
        try:
            # Do a quick health check before processing
            health = await self.health_check()
            if not health.get('is_healthy', False):
                return {
                    'system_id': self.system_id,
                    'success': False,
                    'error': 'System is not healthy',
                    'health_status': health,
                    'processed_at': start_time.isoformat()
                }
            
            # Process the input
            result = await self.process(input_data)
            
            # Add monitoring data
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()
            
            if isinstance(result, dict):
                result.update({
                    'monitoring': {
                        'processing_time': processing_time,
                        'started_at': start_time.isoformat(),
                        'completed_at': end_time.isoformat(),
                        'health_before': health.get('is_healthy', False)
                    }
                })
            
            logger.info(f"System {self.system_id} processing completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            end_time = datetime.now()
            processing_time = (end_time - start_time).total_seconds()
            
            logger.error(f"Monitored processing failed for system {self.system_id}: {e}")
            return {
                'system_id': self.system_id,
                'success': False,
                'error': str(e),
                'monitoring': {
                    'processing_time': processing_time,
                    'started_at': start_time.isoformat(),
                    'failed_at': end_time.isoformat()
                },
                'processed_at': start_time.isoformat()
            }