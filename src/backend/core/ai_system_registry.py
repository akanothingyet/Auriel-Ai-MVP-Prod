"""
AI System Registry - Core registry for all 52 AI systems
=========================================================

This module provides centralized registration, discovery, and management
of all AI systems in the Auriel ecosystem. It supports auto-discovery,
dynamic loading, and system health monitoring.
"""

import asyncio
import importlib
import logging
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Type, Set
from dataclasses import dataclass, field
from enum import Enum
import yaml
import json
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

class SystemType(Enum):
    """Types of AI systems in the registry"""
    VIDEO_ANALYSIS = "video_analysis"
    AUDIO_PROCESSING = "audio_processing"
    TEXT_PROCESSING = "text_processing"
    VISUAL_INTELLIGENCE = "visual_intelligence"
    CONTENT_CREATION = "content_creation"
    ANALYTICS = "analytics"
    OPTIMIZATION = "optimization"
    INFRASTRUCTURE = "infrastructure"

class SystemPriority(Enum):
    """Priority levels for system loading and processing"""
    CRITICAL = 1    # Must load first, system won't work without it
    HIGH = 2        # Important systems, load early
    MEDIUM = 3      # Standard systems
    LOW = 4         # Optional enhancements
    EXPERIMENTAL = 5 # Testing/experimental systems

class SystemStatus(Enum):
    """Status of AI systems"""
    IDLE = "idle"
    LOADING = "loading"
    READY = "ready"
    RUNNING = "running"
    ERROR = "error"
    DISABLED = "disabled"

@dataclass
class SystemInfo:
    """Information about a registered AI system"""
    system_id: str
    name: str
    version: str
    system_type: SystemType
    priority: SystemPriority
    module_path: str
    class_name: str
    description: str = ""
    dependencies: List[str] = field(default_factory=list)
    requires_gpu: bool = False
    config_schema: Optional[Dict[str, Any]] = None
    tags: List[str] = field(default_factory=list)
    
    # Runtime information
    status: SystemStatus = SystemStatus.IDLE
    is_loaded: bool = False
    is_healthy: bool = False
    instance: Optional[Any] = None
    load_time: Optional[float] = None
    last_health_check: Optional[datetime] = None
    error_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation"""
        return {
            'system_id': self.system_id,
            'name': self.name,
            'version': self.version,
            'system_type': self.system_type.value,
            'priority': self.priority.value,
            'module_path': self.module_path,
            'class_name': self.class_name,
            'description': self.description,
            'dependencies': self.dependencies,
            'requires_gpu': self.requires_gpu,
            'config_schema': self.config_schema,
            'tags': self.tags,
            'status': self.status.value,
            'is_loaded': self.is_loaded,
            'is_healthy': self.is_healthy,
            'load_time': self.load_time,
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None,
            'error_count': self.error_count
        }

class AISystemRegistry:
    """
    Central registry for all AI systems in Auriel
    
    Features:
    - Auto-discovery of AI systems
    - Dynamic loading and unloading
    - Health monitoring and metrics
    - Dependency resolution
    - Configuration management
    """
    
    def __init__(self, 
                 systems_path: Optional[Path] = None,
                 enable_auto_discovery: bool = True,
                 feature_flags: Optional[Dict[str, bool]] = None):
        """
        Initialize the AI System Registry
        
        Args:
            systems_path: Path to AI systems directory
            enable_auto_discovery: Whether to enable auto-discovery
            feature_flags: Feature flags for system enabling/disabling
        """
        self.systems_path = systems_path or self._get_default_systems_path()
        self.enable_auto_discovery = enable_auto_discovery
        self.feature_flags = feature_flags or {}
        
        # Registry state
        self.systems: Dict[str, SystemInfo] = {}
        self.loaded_systems: Dict[str, Any] = {}
        self.system_dependencies: Dict[str, Set[str]] = {}
        self._discovery_completed: bool = False
        self._discovery_in_progress: bool = False
        
        # Configuration
        self.config = {
            'auto_discovery_enabled': enable_auto_discovery,
            'health_check_interval': 300,  # 5 minutes
            'max_load_retries': 3,
            'load_timeout': 60,
            'parallel_loading': True
        }
        
        # Metrics
        self.metrics = {
            'total_systems': 0,
            'loaded_systems': 0,
            'healthy_systems': 0,
            'failed_systems': 0,
            'discovery_time': 0.0,
            'total_load_time': 0.0
        }
        
        logger.info(f"AI System Registry initialized with systems path: {self.systems_path}")
        
        # Run initial discovery if enabled
        if self.enable_auto_discovery:
            asyncio.create_task(self.discover_systems())
    
    def _get_default_systems_path(self) -> Path:
        """Get the default path to AI systems"""
        current_dir = Path(__file__).parent
        return current_dir.parent / "systems"
    
    async def discover_systems(self) -> int:
        """
        Discover all AI systems in the systems directory
        
        Returns:
            int: Number of systems discovered
        """
        # Prevent duplicate discovery
        if self._discovery_completed:
            logger.debug("System discovery already completed, returning cached count")
            return len(self.systems)
        
        if self._discovery_in_progress:
            logger.debug("System discovery already in progress, waiting...")
            # Wait for current discovery to complete
            while self._discovery_in_progress:
                await asyncio.sleep(0.1)
            return len(self.systems)
        
        self._discovery_in_progress = True
        start_time = time.time()
        discovered_count = 0
        
        try:
            logger.info(f"Starting AI system discovery in: {self.systems_path}")
            
            if not self.systems_path.exists():
                logger.warning(f"Systems path does not exist: {self.systems_path}")
                return 0
            
            # Scan for system configuration files
            config_files = list(self.systems_path.rglob("system_config.yaml"))
            
            for config_file in config_files:
                try:
                    system_info = await self._load_system_config(config_file)
                    if system_info:
                        self.register_system(system_info)
                        discovered_count += 1
                        logger.debug(f"Discovered system: {system_info.system_id}")
                except Exception as e:
                    logger.error(f"Failed to load system config from {config_file}: {e}")
            
            # Fall back to scanning Python files if no configs found
            if discovered_count == 0:
                discovered_count = await self._discover_from_python_files()
            
            # Fall back to system registrar if still no systems found
            if discovered_count == 0:
                from .system_registrar import register_all_systems
                discovered_count = register_all_systems(self)
            
            discovery_time = time.time() - start_time
            self.metrics['discovery_time'] = discovery_time
            self.metrics['total_systems'] = discovered_count
            
            logger.info(f"Discovery complete: {discovered_count} systems found in {discovery_time:.2f}s")
            
            # Mark discovery as completed
            self._discovery_completed = True
            self._discovery_in_progress = False
            
            return discovered_count
            
        except Exception as e:
            logger.error(f"System discovery failed: {e}")
            self._discovery_in_progress = False
            return 0
        finally:
            # Ensure discovery flag is reset even if an exception occurs
            if self._discovery_in_progress:
                self._discovery_in_progress = False
    
    async def _load_system_config(self, config_file: Path) -> Optional[SystemInfo]:
        """Load system information from a configuration file"""
        try:
            with open(config_file, 'r') as f:
                config_data = yaml.safe_load(f)
            
            # Validate required fields
            required_fields = ['system_id', 'name', 'version', 'module_path', 'class_name']
            for field in required_fields:
                if field not in config_data:
                    logger.error(f"Missing required field '{field}' in {config_file}")
                    return None
            
            # Create SystemInfo object
            system_info = SystemInfo(
                system_id=config_data['system_id'],
                name=config_data['name'],
                version=config_data['version'],
                system_type=SystemType(config_data.get('system_type', 'infrastructure')),
                priority=SystemPriority(config_data.get('priority', 3)),
                module_path=config_data['module_path'],
                class_name=config_data['class_name'],
                description=config_data.get('description', ''),
                dependencies=config_data.get('dependencies', []),
                requires_gpu=config_data.get('requires_gpu', False),
                config_schema=config_data.get('config_schema'),
                tags=config_data.get('tags', [])
            )
            
            return system_info
            
        except Exception as e:
            logger.error(f"Failed to load system config from {config_file}: {e}")
            return None
    
    async def _discover_from_python_files(self) -> int:
        """Fallback discovery by scanning Python files"""
        discovered_count = 0
        
        # Look for specific patterns in existing systems
        engine_files = list(self.systems_path.rglob("*_engine.py"))
        
        for engine_file in engine_files:
            try:
                # Extract potential system information from file structure
                relative_path = engine_file.relative_to(self.systems_path)
                module_path = str(relative_path).replace('/', '.').replace('\\', '.').replace('.py', '')
                
                # Guess system ID from path
                path_parts = relative_path.parts
                if len(path_parts) >= 2:
                    system_id = f"{len(self.systems) + 1:02d}"  # Auto-assign ID
                    system_name = path_parts[-2].replace('_', ' ').title()
                    
                    # Create basic system info
                    system_info = SystemInfo(
                        system_id=system_id,
                        name=system_name,
                        version="1.0.0",
                        system_type=self._guess_system_type(str(relative_path)),
                        priority=SystemPriority.MEDIUM,
                        module_path=f"backend.agents.ai_ml.{module_path}",
                        class_name=self._guess_class_name(engine_file.stem),
                        description=f"Auto-discovered system: {system_name}",
                        tags=["auto-discovered"]
                    )
                    
                    self.register_system(system_info)
                    discovered_count += 1
                    
            except Exception as e:
                logger.debug(f"Could not auto-discover system from {engine_file}: {e}")
        
        return discovered_count
    
    def _guess_system_type(self, file_path: str) -> SystemType:
        """Guess system type from file path"""
        path_lower = file_path.lower()
        
        if 'video' in path_lower or 'scene' in path_lower or 'object' in path_lower:
            return SystemType.VIDEO_ANALYSIS
        elif 'audio' in path_lower or 'speech' in path_lower or 'music' in path_lower:
            return SystemType.AUDIO_PROCESSING
        elif 'text' in path_lower or 'subtitle' in path_lower or 'caption' in path_lower:
            return SystemType.TEXT_PROCESSING
        elif 'visual' in path_lower or 'image' in path_lower:
            return SystemType.VISUAL_INTELLIGENCE
        elif 'content' in path_lower or 'creation' in path_lower:
            return SystemType.CONTENT_CREATION
        elif 'analytics' in path_lower or 'performance' in path_lower:
            return SystemType.ANALYTICS
        elif 'optimization' in path_lower or 'compression' in path_lower:
            return SystemType.OPTIMIZATION
        else:
            return SystemType.INFRASTRUCTURE
    
    def _guess_class_name(self, filename: str) -> str:
        """Guess class name from filename"""
        # Convert snake_case to CamelCase
        parts = filename.replace('_engine', '').split('_')
        class_name = ''.join(word.capitalize() for word in parts) + 'Engine'
        return class_name
    
    def register_system(self, system_info: SystemInfo) -> bool:
        """
        Register a new AI system
        
        Args:
            system_info: System information
            
        Returns:
            bool: True if registration successful
        """
        try:
            if system_info.system_id in self.systems:
                logger.debug(f"System {system_info.system_id} already registered, updating...")
            else:
                logger.info(f"Registered system: {system_info.system_id} - {system_info.name}")
            
            self.systems[system_info.system_id] = system_info
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to register system {system_info.system_id}: {e}")
            return False
    
    def get_system(self, system_id: str) -> Optional[SystemInfo]:
        """Get system information by ID"""
        return self.systems.get(system_id)
    
    def get_system_info(self, system_id: str) -> Optional[SystemInfo]:
        """Get system information by ID (alias for get_system)"""
        return self.get_system(system_id)
    
    def list_systems(self, 
                    system_type: Optional[SystemType] = None,
                    priority: Optional[SystemPriority] = None,
                    loaded_only: bool = False) -> List[SystemInfo]:
        """
        List systems with optional filtering
        
        Args:
            system_type: Filter by system type
            priority: Filter by priority
            loaded_only: Only return loaded systems
            
        Returns:
            List of SystemInfo objects
        """
        systems = list(self.systems.values())
        
        if system_type:
            systems = [s for s in systems if s.system_type == system_type]
        
        if priority:
            systems = [s for s in systems if s.priority == priority]
        
        if loaded_only:
            systems = [s for s in systems if s.is_loaded]
        
        # Sort by priority and then by name
        systems.sort(key=lambda s: (s.priority.value, s.name))
        
        return systems
    
    async def load_system(self, system_id: str) -> bool:
        """
        Load a specific AI system
        
        Args:
            system_id: ID of the system to load
            
        Returns:
            bool: True if loaded successfully
        """
        if system_id not in self.systems:
            logger.error(f"System {system_id} not found in registry")
            return False
        
        system_info = self.systems[system_id]
        
        # Check feature flags
        if not self._is_system_enabled(system_id):
            logger.info(f"System {system_id} disabled by feature flag")
            return False
        
        # Check if already loaded
        if system_info.is_loaded:
            logger.debug(f"System {system_id} already loaded")
            return True
        
        try:
            start_time = time.time()
            system_info.status = SystemStatus.LOADING
            logger.info(f"Loading system: {system_id} - {system_info.name}")
            
            # Check dependencies
            if not await self._check_dependencies(system_id):
                logger.error(f"Dependencies not satisfied for system {system_id}")
                system_info.status = SystemStatus.ERROR
                return False
            
            # Load the module
            try:
                module = importlib.import_module(system_info.module_path)
                system_class = getattr(module, system_info.class_name)
            except ImportError as e:
                logger.warning(f"Failed to import {system_info.module_path}: {e}, using mock engine")
                from .mock_engine import MockAIEngine
                system_class = lambda: MockAIEngine(system_info.name)
                system_info.error_count += 1
            except AttributeError as e:
                logger.warning(f"Class {system_info.class_name} not found in {system_info.module_path}: {e}, using mock engine")
                from .mock_engine import MockAIEngine
                system_class = lambda: MockAIEngine(system_info.name)
                system_info.error_count += 1
            
            # Create instance
            try:
                raw_instance = system_class()
                
                # Wrap in adapter for consistent interface
                from .ai_system_adapter import AISystemAdapter
                instance = AISystemAdapter(raw_instance, system_id)
                
                # Initialize the adapter (which will initialize the wrapped engine)
                await instance.initialize()
                
                # Store instance
                system_info.instance = instance
                self.loaded_systems[system_id] = instance
                
                # Update status
                system_info.is_loaded = True
                system_info.load_time = time.time() - start_time
                system_info.status = SystemStatus.READY
                
                # Initial health check through adapter
                try:
                    health_result = await instance.health_check()
                    
                    # Handle adapter's standardized health check format
                    if isinstance(health_result, dict):
                        system_info.is_healthy = health_result.get('is_healthy', False)
                    else:
                        system_info.is_healthy = bool(health_result)
                    
                    system_info.last_health_check = datetime.now()
                except Exception as e:
                    logger.warning(f"Health check failed for system {system_id}: {e}")
                    system_info.is_healthy = False
                
                self.metrics['loaded_systems'] += 1
                if system_info.is_healthy:
                    self.metrics['healthy_systems'] += 1
                
                logger.info(f"Successfully loaded system {system_id} in {system_info.load_time:.2f}s")
                return True
                
            except Exception as e:
                logger.error(f"Failed to create instance of {system_info.class_name}: {e}")
                system_info.error_count += 1
                system_info.status = SystemStatus.ERROR
                return False
        
        except Exception as e:
            logger.error(f"Unexpected error loading system {system_id}: {e}")
            system_info.error_count += 1
            system_info.status = SystemStatus.ERROR
            self.metrics['failed_systems'] += 1
            return False
    
    async def load_all_systems(self) -> Dict[str, bool]:
        """
        Load all registered systems in dependency order
        
        Returns:
            Dict mapping system_id to load success status
        """
        start_time = time.time()
        results = {}
        
        # Get systems in priority order
        systems_by_priority = sorted(
            self.systems.items(),
            key=lambda x: x[1].priority.value
        )
        
        logger.info(f"Loading {len(systems_by_priority)} systems...")
        
        # Load systems in priority order
        for system_id, system_info in systems_by_priority:
            try:
                success = await self.load_system(system_id)
                results[system_id] = success
                
                if success:
                    logger.info(f"✓ Loaded: {system_id} - {system_info.name}")
                else:
                    logger.warning(f"✗ Failed: {system_id} - {system_info.name}")
                    
            except Exception as e:
                logger.error(f"Error loading system {system_id}: {e}")
                results[system_id] = False
        
        load_time = time.time() - start_time
        self.metrics['total_load_time'] = load_time
        
        successful_loads = sum(1 for success in results.values() if success)
        logger.info(f"System loading complete: {successful_loads}/{len(systems_by_priority)} systems loaded in {load_time:.2f}s")
        
        return results
    
    def _is_system_enabled(self, system_id: str) -> bool:
        """Check if system is enabled via feature flags"""
        # Check global enable flag
        if not self.feature_flags.get('ai_systems_enabled', True):
            return False
        
        # Check system-specific flag
        system_flag = f"system_{system_id}_enabled"
        return self.feature_flags.get(system_flag, True)
    
    async def _check_dependencies(self, system_id: str) -> bool:
        """Check if all dependencies for a system are satisfied"""
        if system_id not in self.systems:
            return True  # No system found
        
        system_info = self.systems[system_id]
        dependencies = system_info.dependencies
        
        if not dependencies:
            return True  # No dependencies
        
        for dependency in dependencies:
            # Check if it's a system dependency (numeric ID) or Python package
            if dependency.isdigit() or (len(dependency) == 2 and dependency.isdigit()):
                # System dependency - check if loaded
                if dependency not in self.loaded_systems:
                    # Try to load the dependency system
                    if not await self.load_system(dependency):
                        logger.error(f"Failed to load system dependency {dependency} for system {system_id}")
                        return False
            else:
                # Python package dependency - check if importable
                # Handle special cases for package names that differ from import names
                import_name_map = {
                    'opencv-python': 'cv2',
                    'opencv-python-headless': 'cv2',
                    'PyYAML': 'yaml',
                    'pillow': 'PIL',
                    'scikit-learn': 'sklearn',
                    'beautifulsoup4': 'bs4',
                    'python-dateutil': 'dateutil',
                    'msgpack-python': 'msgpack'
                }
                
                try:
                    # Use mapped import name if available, otherwise try the default transformation
                    import_name = import_name_map.get(dependency, dependency.replace('-', '_'))
                    importlib.import_module(import_name)
                except ImportError:
                    logger.error(f"Python dependency '{dependency}' not available for system {system_id}")
                    return False
        
        return True
    
    def get_system_instance(self, system_id: str) -> Optional[Any]:
        """Get loaded system instance"""
        return self.loaded_systems.get(system_id)
    
    async def health_check_all(self) -> Dict[str, bool]:
        """Run health checks on all loaded systems"""
        health_results = {}
        
        for system_id, instance in self.loaded_systems.items():
            try:
                if hasattr(instance, 'health_check'):
                    try:
                        health_result = instance.health_check()
                        # Handle both async and sync health_check methods
                        if asyncio.iscoroutine(health_result):
                            health_result = await health_result
                        elif asyncio.isfuture(health_result):
                            health_result = await health_result
                        
                        # Handle different return types
                        if isinstance(health_result, bool):
                            is_healthy = health_result
                        elif isinstance(health_result, dict):
                            is_healthy = health_result.get('health_status') == 'healthy' or health_result.get('is_healthy', True)
                        else:
                            is_healthy = bool(health_result)
                    except Exception as e:
                        logger.warning(f"Health check failed for system {system_id}: {e}")
                        is_healthy = False
                else:
                    is_healthy = True  # Assume healthy if no health check method
                
                health_results[system_id] = is_healthy
                
                # Update system info
                if system_id in self.systems:
                    self.systems[system_id].is_healthy = is_healthy
                    self.systems[system_id].last_health_check = datetime.now()
                
            except Exception as e:
                logger.error(f"Health check failed for system {system_id}: {e}")
                health_results[system_id] = False
                if system_id in self.systems:
                    self.systems[system_id].is_healthy = False
                    self.systems[system_id].error_count += 1
        
        # Update metrics
        self.metrics['healthy_systems'] = sum(1 for healthy in health_results.values() if healthy)
        
        return health_results
    
    def get_registry_status(self) -> Dict[str, Any]:
        """Get comprehensive registry status"""
        return {
            'total_systems': len(self.systems),
            'loaded_systems': len(self.loaded_systems),
            'healthy_systems': len([s for s in self.systems.values() if s.is_healthy]),
            'available_systems': list(self.systems.keys()),  # Add this for orchestrator compatibility
            'loaded_systems_list': list(self.loaded_systems.keys()),  # List of loaded system IDs
            'systems_by_type': {
                st.value: len([s for s in self.systems.values() if s.system_type == st])
                for st in SystemType
            },
            'systems_by_priority': {
                p.value: len([s for s in self.systems.values() if s.priority == p])
                for p in SystemPriority
            },
            'metrics': self.metrics,
            'config': self.config
        }
    
    def export_registry(self, format: str = 'json') -> str:
        """Export registry information"""
        registry_data = {
            'systems': {sid: sinfo.to_dict() for sid, sinfo in self.systems.items()},
            'status': self.get_registry_status(),
            'timestamp': datetime.now().isoformat()
        }
        
        if format.lower() == 'json':
            return json.dumps(registry_data, indent=2)
        elif format.lower() == 'yaml':
            return yaml.dump(registry_data, default_flow_style=False)
        else:
            raise ValueError(f"Unsupported format: {format}")


# Global registry instance
_registry_instance: Optional[AISystemRegistry] = None

def get_registry() -> AISystemRegistry:
    """Get the global registry instance"""
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = AISystemRegistry()
    return _registry_instance

def initialize_registry(**kwargs) -> AISystemRegistry:
    """Initialize the global registry with custom options"""
    global _registry_instance
    _registry_instance = AISystemRegistry(**kwargs)
    return _registry_instance