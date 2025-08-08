"""
Base AI System Implementation
============================

Base class for all AI systems in the Auriel AI platform.
"""

from typing import Dict, Any, Optional, Union, List
from datetime import datetime
import logging

from .base_model import BaseModel, ModelConfig

logger = logging.getLogger(__name__)


class BaseAISystem(BaseModel):
    """Base class for all AI systems in Auriel AI."""
    
    def __init__(self, config: Optional[Union[Dict[str, Any], ModelConfig]] = None, **kwargs):
        """
        Initialize base AI system.
        
        Args:
            config: System configuration
            **kwargs: Additional initialization parameters
        """
        super().__init__(config, **kwargs)
        
        # System metadata
        self.system_id = f"{self.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.system_type = self.__class__.__name__
        self.is_active = False
        self.is_ready = False
        
        # Performance tracking
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.average_response_time = 0.0
        
        # Status tracking
        self.last_health_check = None
        self.health_status = "unknown"
        self.error_log = []
        
        # Initialize system
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize system-specific components."""
        try:
            self.is_ready = True
            self.health_status = "healthy"
            logger.info(f"AI System {self.system_type} initialized successfully")
        except Exception as e:
            self.health_status = "error"
            self.error_log.append({
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'context': 'initialization'
            })
            logger.error(f"Failed to initialize AI System {self.system_type}: {e}")
    
    def activate(self) -> bool:
        """Activate the AI system."""
        try:
            if not self.is_ready:
                self._initialize_system()
            
            self.is_active = True
            logger.info(f"AI System {self.system_type} activated")
            return True
        except Exception as e:
            logger.error(f"Failed to activate AI System {self.system_type}: {e}")
            return False
    
    def deactivate(self) -> bool:
        """Deactivate the AI system."""
        try:
            self.is_active = False
            logger.info(f"AI System {self.system_type} deactivated")
            return True
        except Exception as e:
            logger.error(f"Failed to deactivate AI System {self.system_type}: {e}")
            return False
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on the AI system."""
        try:
            self.last_health_check = datetime.now()
            
            # Basic health indicators
            health_data = {
                'system_id': self.system_id,
                'system_type': self.system_type,
                'is_active': self.is_active,
                'is_ready': self.is_ready,
                'health_status': self.health_status,
                'last_check': self.last_health_check.isoformat(),
                'performance': {
                    'total_requests': self.total_requests,
                    'successful_requests': self.successful_requests,
                    'failed_requests': self.failed_requests,
                    'success_rate': self.get_success_rate(),
                    'average_response_time': self.average_response_time
                },
                'memory_usage': self.get_memory_usage(),
                'recent_errors': self.error_log[-5:] if self.error_log else []
            }
            
            # System-specific health checks
            system_health = self._system_health_check()
            health_data.update(system_health)
            
            return health_data
            
        except Exception as e:
            error_msg = f"Health check failed for {self.system_type}: {e}"
            logger.error(error_msg)
            return {
                'system_id': self.system_id,
                'system_type': self.system_type,
                'health_status': 'error',
                'error': error_msg,
                'timestamp': datetime.now().isoformat()
            }
    
    def _system_health_check(self) -> Dict[str, Any]:
        """System-specific health check implementation."""
        # Override in subclasses
        return {}
    
    def get_success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_requests == 0:
            return 1.0
        return self.successful_requests / self.total_requests
    
    def process_request(self, request_data: Any) -> Any:
        """
        Process a request through the AI system.
        
        Args:
            request_data: Input data for processing
            
        Returns:
            Processed result
        """
        start_time = datetime.now()
        
        try:
            # Increment request counter
            self.total_requests += 1
            
            # Process the request (to be implemented by subclasses)
            result = self._process_request(request_data)
            
            # Update success metrics
            self.successful_requests += 1
            self._update_response_time(start_time)
            
            return result
            
        except Exception as e:
            # Update failure metrics
            self.failed_requests += 1
            self.error_log.append({
                'timestamp': datetime.now().isoformat(),
                'error': str(e),
                'context': 'request_processing'
            })
            
            logger.error(f"Request processing failed in {self.system_type}: {e}")
            raise
    
    def _process_request(self, request_data: Any) -> Any:
        """
        Process request implementation - to be overridden by subclasses.
        
        Args:
            request_data: Input data
            
        Returns:
            Processed result
        """
        raise NotImplementedError("Subclasses must implement _process_request()")
    
    def _update_response_time(self, start_time: datetime):
        """Update average response time."""
        response_time = (datetime.now() - start_time).total_seconds()
        
        if self.successful_requests == 1:
            self.average_response_time = response_time
        else:
            # Rolling average
            self.average_response_time = (
                (self.average_response_time * (self.successful_requests - 1) + response_time) 
                / self.successful_requests
            )
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'system_id': self.system_id,
            'system_type': self.system_type,
            'name': self.name,
            'version': self.version,
            'is_active': self.is_active,
            'is_ready': self.is_ready,
            'health_status': self.health_status,
            'performance': {
                'total_requests': self.total_requests,
                'success_rate': self.get_success_rate(),
                'average_response_time': self.average_response_time
            },
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics."""
        return {
            'system_type': self.system_type,
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': self.get_success_rate(),
            'average_response_time': self.average_response_time,
            'memory_usage': self.get_memory_usage(),
            'uptime_seconds': (datetime.now() - self.created_at).total_seconds(),
            'error_count': len(self.error_log)
        }
    
    def reset_metrics(self):
        """Reset performance metrics."""
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.average_response_time = 0.0
        self.error_log = []
        logger.info(f"Metrics reset for {self.system_type}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for AI system."""
        base_config = super()._get_default_config()
        base_config.update({
            'name': 'BaseAISystem',
            'version': '1.0.0',
            'max_errors': 100,
            'health_check_interval': 300,  # 5 minutes
            'auto_recovery': True
        })
        return base_config