"""
Feature Flags - Safe migration and feature control
===================================================

This module provides feature flag management for safe migration between
old and new AI system architectures, allowing gradual rollout and instant
fallback capabilities.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import yaml

logger = logging.getLogger(__name__)

class FlagScope(Enum):
    """Scope of feature flags"""
    GLOBAL = "global"
    SYSTEM = "system"
    USER = "user"
    ENVIRONMENT = "environment"

@dataclass
class FeatureFlag:
    """Represents a feature flag configuration"""
    name: str
    enabled: bool
    description: str = ""
    scope: FlagScope = FlagScope.GLOBAL
    conditions: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'name': self.name,
            'enabled': self.enabled,
            'description': self.description,
            'scope': self.scope.value,
            'conditions': self.conditions,
            'metadata': self.metadata
        }

class FeatureFlagManager:
    """
    Feature flag manager for controlling system behavior
    
    Features:
    - Runtime flag evaluation
    - Conditional flags based on environment/user/system
    - Safe fallback mechanisms
    - Configuration hot-reloading
    - Audit logging
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize feature flag manager
        
        Args:
            config_path: Path to feature flags configuration file
        """
        self.config_path = config_path or self._get_default_config_path()
        self.flags: Dict[str, FeatureFlag] = {}
        self.evaluation_history: List[Dict[str, Any]] = []
        
        # Load initial configuration
        self.load_configuration()
        
        logger.info(f"Feature Flag Manager initialized with {len(self.flags)} flags")
    
    def _get_default_config_path(self) -> Path:
        """Get default configuration path"""
        current_dir = Path(__file__).parent
        return current_dir / "feature_flags.yaml"
    
    def load_configuration(self) -> bool:
        """Load feature flags from configuration file"""
        try:
            if not self.config_path.exists():
                logger.warning(f"Feature flags config not found: {self.config_path}")
                self._create_default_config()
                return True
            
            with open(self.config_path, 'r') as f:
                config_data = yaml.safe_load(f) or {}
            
            # Clear existing flags
            self.flags.clear()
            
            # Load flags from config
            flags_config = config_data.get('feature_flags', {})
            
            for flag_name, flag_data in flags_config.items():
                flag = FeatureFlag(
                    name=flag_name,
                    enabled=flag_data.get('enabled', False),
                    description=flag_data.get('description', ''),
                    scope=FlagScope(flag_data.get('scope', 'global')),
                    conditions=flag_data.get('conditions', {}),
                    metadata=flag_data.get('metadata', {})
                )
                self.flags[flag_name] = flag
            
            logger.info(f"Loaded {len(self.flags)} feature flags from configuration")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load feature flags configuration: {e}")
            self._create_default_config()
            return False
    
    def _create_default_config(self):
        """Create default feature flags configuration"""
        default_flags = {
            # AI System Architecture Migration Flags
            'new_ai_architecture_enabled': {
                'enabled': False,
                'description': 'Enable new modular AI architecture',
                'scope': 'global',
                'metadata': {
                    'migration_phase': 'development',
                    'rollout_percentage': 0
                }
            },
            
            # System-specific migration flags
            'system_02_new_architecture': {
                'enabled': True,
                'description': 'Use new architecture for Object Detection (System 02)',
                'scope': 'system',
                'conditions': {
                    'system_id': '02',
                    'fallback_available': True
                },
                'metadata': {
                    'migration_status': 'ready',
                    'fallback_system': 'legacy_object_detection'
                }
            },
            
            'system_01_new_architecture': {
                'enabled': False,
                'description': 'Use new architecture for Scene Detection (System 01)',
                'scope': 'system',
                'conditions': {
                    'system_id': '01'
                },
                'metadata': {
                    'migration_status': 'pending',
                    'estimated_ready': '2025-08-15'
                }
            },
            
            # Performance and optimization flags
            'gpu_acceleration_enabled': {
                'enabled': True,
                'description': 'Enable GPU acceleration for AI systems',
                'scope': 'global',
                'conditions': {
                    'gpu_available': True
                }
            },
            
            'batch_processing_enabled': {
                'enabled': True,
                'description': 'Enable batch processing for improved throughput',
                'scope': 'global'
            },
            
            'performance_monitoring_enabled': {
                'enabled': True,
                'description': 'Enable detailed performance monitoring and metrics',
                'scope': 'global'
            },
            
            # Safety and fallback flags
            'auto_fallback_enabled': {
                'enabled': True,
                'description': 'Enable automatic fallback to legacy systems on failure',
                'scope': 'global',
                'metadata': {
                    'fallback_timeout': 30,
                    'max_retries': 3
                }
            },
            
            'legacy_compatibility_mode': {
                'enabled': True,
                'description': 'Maintain compatibility with legacy orchestrator interfaces',
                'scope': 'global',
                'metadata': {
                    'deprecation_date': '2025-12-31'
                }
            },
            
            # Development and debugging flags
            'debug_mode_enabled': {
                'enabled': False,
                'description': 'Enable debug mode for development',
                'scope': 'environment',
                'conditions': {
                    'environment': 'development'
                }
            },
            
            'verbose_logging_enabled': {
                'enabled': False,
                'description': 'Enable verbose logging for troubleshooting',
                'scope': 'global'
            },
            
            'system_health_checks_enabled': {
                'enabled': True,
                'description': 'Enable regular system health checks',
                'scope': 'global',
                'metadata': {
                    'check_interval': 60
                }
            }
        }
        
        # Create configuration structure
        config_data = {
            'feature_flags': default_flags,
            'metadata': {
                'version': '1.0.0',
                'created_at': '2025-08-11T00:00:00Z',
                'description': 'Feature flags for Auriel AI system migration and control'
            }
        }
        
        try:
            # Ensure directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write configuration
            with open(self.config_path, 'w') as f:
                yaml.dump(config_data, f, default_flow_style=False, indent=2)
            
            # Load the flags we just created
            for flag_name, flag_data in default_flags.items():
                flag = FeatureFlag(
                    name=flag_name,
                    enabled=flag_data.get('enabled', False),
                    description=flag_data.get('description', ''),
                    scope=FlagScope(flag_data.get('scope', 'global')),
                    conditions=flag_data.get('conditions', {}),
                    metadata=flag_data.get('metadata', {})
                )
                self.flags[flag_name] = flag
            
            logger.info(f"Created default feature flags configuration: {self.config_path}")
            
        except Exception as e:
            logger.error(f"Failed to create default configuration: {e}")
    
    def is_enabled(self, flag_name: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Check if a feature flag is enabled
        
        Args:
            flag_name: Name of the feature flag
            context: Optional context for conditional evaluation
            
        Returns:
            bool: True if flag is enabled
        """
        try:
            # Record evaluation
            evaluation = {
                'flag_name': flag_name,
                'context': context or {},
                'timestamp': logger._get_current_time() if hasattr(logger, '_get_current_time') else 'unknown',
                'result': False
            }
            
            if flag_name not in self.flags:
                logger.warning(f"Unknown feature flag: {flag_name}")
                evaluation['error'] = 'flag_not_found'
                self.evaluation_history.append(evaluation)
                return False
            
            flag = self.flags[flag_name]
            
            # Check base enabled status
            if not flag.enabled:
                evaluation['result'] = False
                evaluation['reason'] = 'flag_disabled'
                self.evaluation_history.append(evaluation)
                return False
            
            # Check conditions if present
            if flag.conditions and context:
                for condition_key, condition_value in flag.conditions.items():
                    context_value = context.get(condition_key)
                    
                    if condition_key == 'environment':
                        # Check environment variable or context
                        env_value = os.environ.get('AURIEL_ENV', context_value)
                        if env_value != condition_value:
                            evaluation['result'] = False
                            evaluation['reason'] = f'condition_failed_{condition_key}'
                            self.evaluation_history.append(evaluation)
                            return False
                    
                    elif condition_key == 'system_id':
                        if context_value != condition_value:
                            evaluation['result'] = False
                            evaluation['reason'] = f'condition_failed_{condition_key}'
                            self.evaluation_history.append(evaluation)
                            return False
                    
                    elif condition_key == 'gpu_available':
                        # Check if GPU is actually available
                        gpu_available = self._check_gpu_availability()
                        if condition_value and not gpu_available:
                            evaluation['result'] = False
                            evaluation['reason'] = 'gpu_not_available'
                            self.evaluation_history.append(evaluation)
                            return False
                    
                    elif condition_key == 'fallback_available':
                        # Check if fallback system is available
                        fallback_available = context.get('fallback_available', True)
                        if condition_value and not fallback_available:
                            evaluation['result'] = False
                            evaluation['reason'] = 'fallback_not_available'
                            self.evaluation_history.append(evaluation)
                            return False
            
            # All conditions passed
            evaluation['result'] = True
            evaluation['reason'] = 'all_conditions_met'
            self.evaluation_history.append(evaluation)
            
            # Limit evaluation history
            if len(self.evaluation_history) > 1000:
                self.evaluation_history = self.evaluation_history[-500:]
            
            return True
            
        except Exception as e:
            logger.error(f"Error evaluating feature flag {flag_name}: {e}")
            return False
    
    def _check_gpu_availability(self) -> bool:
        """Check if GPU is available"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def set_flag(self, flag_name: str, enabled: bool, save: bool = True) -> bool:
        """
        Set a feature flag value
        
        Args:
            flag_name: Name of the feature flag
            enabled: Whether to enable the flag
            save: Whether to save changes to configuration file
            
        Returns:
            bool: True if successful
        """
        try:
            if flag_name not in self.flags:
                logger.error(f"Cannot set unknown feature flag: {flag_name}")
                return False
            
            old_value = self.flags[flag_name].enabled
            self.flags[flag_name].enabled = enabled
            
            logger.info(f"Feature flag '{flag_name}' changed from {old_value} to {enabled}")
            
            if save:
                return self.save_configuration()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set feature flag {flag_name}: {e}")
            return False
    
    def save_configuration(self) -> bool:
        """Save current feature flags to configuration file"""
        try:
            # Build configuration structure
            flags_config = {}
            for flag_name, flag in self.flags.items():
                flags_config[flag_name] = {
                    'enabled': flag.enabled,
                    'description': flag.description,
                    'scope': flag.scope.value,
                    'conditions': flag.conditions,
                    'metadata': flag.metadata
                }
            
            config_data = {
                'feature_flags': flags_config,
                'metadata': {
                    'version': '1.0.0',
                    'updated_at': logger._get_current_time() if hasattr(logger, '_get_current_time') else 'unknown',
                    'description': 'Feature flags for Auriel AI system migration and control'
                }
            }
            
            with open(self.config_path, 'w') as f:
                yaml.dump(config_data, f, default_flow_style=False, indent=2)
            
            logger.info(f"Feature flags configuration saved to {self.config_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    def get_flag(self, flag_name: str) -> Optional[FeatureFlag]:
        """Get feature flag object"""
        return self.flags.get(flag_name)
    
    def list_flags(self, scope: Optional[FlagScope] = None) -> Dict[str, FeatureFlag]:
        """List all feature flags, optionally filtered by scope"""
        if scope is None:
            return self.flags.copy()
        
        return {
            name: flag for name, flag in self.flags.items()
            if flag.scope == scope
        }
    
    def get_evaluation_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent flag evaluation history"""
        return self.evaluation_history[-limit:]
    
    def get_flag_status_report(self) -> Dict[str, Any]:
        """Get comprehensive flag status report"""
        enabled_count = sum(1 for flag in self.flags.values() if flag.enabled)
        scope_counts = {}
        
        for flag in self.flags.values():
            scope = flag.scope.value
            scope_counts[scope] = scope_counts.get(scope, 0) + 1
        
        return {
            'total_flags': len(self.flags),
            'enabled_flags': enabled_count,
            'disabled_flags': len(self.flags) - enabled_count,
            'flags_by_scope': scope_counts,
            'recent_evaluations': len(self.evaluation_history),
            'configuration_path': str(self.config_path),
            'flags': {name: flag.to_dict() for name, flag in self.flags.items()}
        }


# Global feature flag manager instance
_flag_manager_instance: Optional[FeatureFlagManager] = None

def get_flag_manager() -> FeatureFlagManager:
    """Get the global feature flag manager instance"""
    global _flag_manager_instance
    if _flag_manager_instance is None:
        _flag_manager_instance = FeatureFlagManager()
    return _flag_manager_instance

def initialize_flag_manager(**kwargs) -> FeatureFlagManager:
    """Initialize the global feature flag manager with custom options"""
    global _flag_manager_instance
    _flag_manager_instance = FeatureFlagManager(**kwargs)
    return _flag_manager_instance

def is_enabled(flag_name: str, context: Optional[Dict[str, Any]] = None) -> bool:
    """Convenience function to check if a feature flag is enabled"""
    return get_flag_manager().is_enabled(flag_name, context)

def set_flag(flag_name: str, enabled: bool, save: bool = True) -> bool:
    """Convenience function to set a feature flag"""
    return get_flag_manager().set_flag(flag_name, enabled, save)


# Migration-specific convenience functions

def should_use_new_architecture(system_id: str) -> bool:
    """Check if a system should use the new architecture"""
    # Check global architecture flag first
    if not is_enabled('new_ai_architecture_enabled'):
        logger.debug(f"New architecture globally disabled for system {system_id}")
        return False
    
    # Check system-specific flag
    system_flag = f"system_{system_id}_new_architecture"
    context = {
        'system_id': system_id,
        'fallback_available': True  # Assume fallback is available for migration safety
    }
    
    result = is_enabled(system_flag, context)
    logger.debug(f"System {system_id} should use new architecture: {result}")
    
    return result

def should_enable_fallback() -> bool:
    """Check if auto-fallback should be enabled"""
    return is_enabled('auto_fallback_enabled')

def should_maintain_legacy_compatibility() -> bool:
    """Check if legacy compatibility mode should be maintained"""
    return is_enabled('legacy_compatibility_mode')