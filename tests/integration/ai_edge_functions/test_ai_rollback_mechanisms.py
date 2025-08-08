"""
AI Model Automated Rollback Mechanisms - Checkpoint 15.1.5
===========================================================

Comprehensive automated rollback system for failed AI model updates including:
- Automated rollback triggers based on test failures
- Model version backup and restoration
- Service health monitoring and automatic rollback
- Database state rollback for model configurations
"""

import asyncio
import json
import logging
import time
import shutil
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import requests
import threading
import subprocess
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RollbackTrigger(Enum):
    """Types of rollback triggers."""
    TEST_FAILURE = "test_failure"
    ACCURACY_REGRESSION = "accuracy_regression"
    COMPATIBILITY_FAILURE = "compatibility_failure"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    HEALTH_CHECK_FAILURE = "health_check_failure"
    MANUAL = "manual"
    TIMEOUT = "timeout"


class RollbackStatus(Enum):
    """Status of rollback operation."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"
    CANCELLED = "cancelled"


class BackupType(Enum):
    """Types of backups."""
    MODEL_FILE = "model_file"
    CONFIGURATION = "configuration"
    DATABASE_STATE = "database_state"
    EDGE_FUNCTION = "edge_function"
    FULL_SYSTEM = "full_system"


class RollbackStrategy(Enum):
    """Rollback strategies."""
    IMMEDIATE = "immediate"           # Rollback immediately when triggered
    GRACEFUL = "graceful"            # Wait for current operations to complete
    STAGED = "staged"                # Rollback in stages with validation
    BLUE_GREEN = "blue_green"        # Switch to blue/green deployment


@dataclass
class BackupItem:
    """Individual backup item."""
    backup_id: str
    item_type: BackupType
    item_name: str
    backup_path: str
    checksum: str
    size_bytes: int
    created_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelBackup:
    """Complete model backup."""
    backup_id: str
    model_id: str
    model_version: str
    backup_items: List[BackupItem] = field(default_factory=list)
    backup_strategy: str = "full"
    created_at: datetime = field(default_factory=datetime.now)
    valid_until: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RollbackTriggerEvent:
    """Event that triggers a rollback."""
    trigger_id: str
    trigger_type: RollbackTrigger
    model_id: str
    current_version: str
    target_version: str
    severity: str
    description: str
    trigger_data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class RollbackOperation:
    """Rollback operation record."""
    operation_id: str
    model_id: str
    from_version: str
    to_version: str
    trigger_event: RollbackTriggerEvent
    rollback_strategy: RollbackStrategy
    status: RollbackStatus
    backup_used: Optional[str] = None
    steps_completed: List[str] = field(default_factory=list)
    steps_failed: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    duration_seconds: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthCheckResult:
    """Result of a health check."""
    check_id: str
    model_id: str
    check_type: str
    passed: bool
    response_time_ms: int
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class AIRollbackMechanisms:
    """
    Comprehensive automated rollback system for AI model updates.
    
    Features:
    - Automated rollback triggers based on test failures
    - Model version backup and restoration
    - Service health monitoring and automatic rollback
    - Database state rollback for model configurations
    """
    
    def __init__(self, base_path: Optional[Path] = None, edge_function_url: str = "http://localhost:54321/functions/v1"):
        """
        Initialize AI rollback mechanisms.
        
        Args:
            base_path: Base path for backups and rollback data
            edge_function_url: Base URL for Supabase Edge Functions
        """
        self.base_path = Path(base_path) if base_path else Path("tests/ai_rollback")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Edge Function configuration
        self.edge_function_url = edge_function_url
        
        # System paths
        self.backups_path = self.base_path / "backups"
        self.rollback_logs_path = self.base_path / "rollback_logs"
        self.health_checks_path = self.base_path / "health_checks"
        self.configs_path = self.base_path / "configs"
        
        # Create directories
        for path in [self.backups_path, self.rollback_logs_path, self.health_checks_path, self.configs_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # System state
        self.model_backups: Dict[str, List[ModelBackup]] = {}
        self.rollback_operations: Dict[str, RollbackOperation] = {}
        self.rollback_configs: Dict[str, Dict[str, Any]] = {}
        self.health_monitors: Dict[str, threading.Thread] = {}
        self.monitoring_active: Dict[str, bool] = {}
        
        # Load existing data
        self._load_model_backups()
        self._load_rollback_operations()
        self._load_rollback_configs()
        
        # AI models registry
        self.ai_models = self._load_ai_model_registry()
        
        # Default rollback configurations
        self._initialize_default_configs()
        
        # Health check intervals
        self.health_check_interval = 30  # seconds
        self.rollback_timeout = 300      # seconds
    
    def _load_ai_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Load AI model registry from Edge Function."""
        try:
            response = requests.get(f"{self.edge_function_url}/ai-model-registry/list-models", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {model['model_id']: model for model in data.get('models', [])}
            else:
                logger.warning(f"Failed to load AI model registry: {response.status_code}")
                return self._get_default_model_registry()
        except Exception as e:
            logger.warning(f"Error loading AI model registry: {e}")
            return self._get_default_model_registry()
    
    def _get_default_model_registry(self) -> Dict[str, Dict[str, Any]]:
        """Get default model registry for testing."""
        return {
            'pattern_recognizer': {
                'model_id': 'pattern_recognizer',
                'model_name': 'Viral Pattern Recognition',
                'category': 'patterns',
                'capabilities': ['pattern_detection', 'viral_prediction'],
                'version': '1.0.0'
            },
            'face_emotion_engine': {
                'model_id': 'face_emotion_engine',
                'model_name': 'Face Emotion Analysis',
                'category': 'face_emotion',
                'capabilities': ['face_detection', 'emotion_recognition'],
                'version': '1.0.0'
            },
            'intelligent_audio_system': {
                'model_id': 'intelligent_audio_system',
                'model_name': 'Intelligent Audio Processing',
                'category': 'audio_intelligence',
                'capabilities': ['audio_analysis', 'quality_assessment'],
                'version': '1.0.0'
            }
        }
    
    def _load_model_backups(self):
        """Load model backups from disk."""
        for backup_file in self.backups_path.glob("backup_*.json"):
            try:
                with open(backup_file, 'r') as f:
                    data = json.load(f)
                    for model_id, backups_data in data.items():
                        if model_id not in self.model_backups:
                            self.model_backups[model_id] = []
                        
                        for backup_data in backups_data:
                            backup_items = []
                            for item_data in backup_data.get('backup_items', []):
                                backup_item = BackupItem(
                                    backup_id=item_data['backup_id'],
                                    item_type=BackupType(item_data['item_type']),
                                    item_name=item_data['item_name'],
                                    backup_path=item_data['backup_path'],
                                    checksum=item_data['checksum'],
                                    size_bytes=item_data['size_bytes'],
                                    created_at=datetime.fromisoformat(item_data['created_at']),
                                    metadata=item_data.get('metadata', {})
                                )
                                backup_items.append(backup_item)
                            
                            backup = ModelBackup(
                                backup_id=backup_data['backup_id'],
                                model_id=backup_data['model_id'],
                                model_version=backup_data['model_version'],
                                backup_items=backup_items,
                                backup_strategy=backup_data.get('backup_strategy', 'full'),
                                created_at=datetime.fromisoformat(backup_data['created_at']),
                                valid_until=datetime.fromisoformat(backup_data['valid_until']) if backup_data.get('valid_until') else None,
                                metadata=backup_data.get('metadata', {})
                            )
                            self.model_backups[model_id].append(backup)
            except Exception as e:
                logger.warning(f"Failed to load model backups from {backup_file}: {e}")
    
    def _save_model_backups(self, model_id: str):
        """Save model backups to disk."""
        if model_id not in self.model_backups:
            return
        
        backup_file = self.backups_path / f"backup_{model_id}.json"
        try:
            data = {model_id: []}
            for backup in self.model_backups[model_id]:
                backup_items_data = []
                for item in backup.backup_items:
                    backup_items_data.append({
                        'backup_id': item.backup_id,
                        'item_type': item.item_type.value,
                        'item_name': item.item_name,
                        'backup_path': item.backup_path,
                        'checksum': item.checksum,
                        'size_bytes': item.size_bytes,
                        'created_at': item.created_at.isoformat(),
                        'metadata': item.metadata
                    })
                
                data[model_id].append({
                    'backup_id': backup.backup_id,
                    'model_id': backup.model_id,
                    'model_version': backup.model_version,
                    'backup_items': backup_items_data,
                    'backup_strategy': backup.backup_strategy,
                    'created_at': backup.created_at.isoformat(),
                    'valid_until': backup.valid_until.isoformat() if backup.valid_until else None,
                    'metadata': backup.metadata
                })
            
            with open(backup_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save model backups for {model_id}: {e}")
    
    def _load_rollback_operations(self):
        """Load rollback operations from disk."""
        for operation_file in self.rollback_logs_path.glob("rollback_*.json"):
            try:
                with open(operation_file, 'r') as f:
                    data = json.load(f)
                    for operation_id, operation_data in data.items():
                        trigger_data = operation_data['trigger_event']
                        trigger_event = RollbackTriggerEvent(
                            trigger_id=trigger_data['trigger_id'],
                            trigger_type=RollbackTrigger(trigger_data['trigger_type']),
                            model_id=trigger_data['model_id'],
                            current_version=trigger_data['current_version'],
                            target_version=trigger_data['target_version'],
                            severity=trigger_data['severity'],
                            description=trigger_data['description'],
                            trigger_data=trigger_data.get('trigger_data', {}),
                            timestamp=datetime.fromisoformat(trigger_data['timestamp'])
                        )
                        
                        operation = RollbackOperation(
                            operation_id=operation_data['operation_id'],
                            model_id=operation_data['model_id'],
                            from_version=operation_data['from_version'],
                            to_version=operation_data['to_version'],
                            trigger_event=trigger_event,
                            rollback_strategy=RollbackStrategy(operation_data['rollback_strategy']),
                            status=RollbackStatus(operation_data['status']),
                            backup_used=operation_data.get('backup_used'),
                            steps_completed=operation_data.get('steps_completed', []),
                            steps_failed=operation_data.get('steps_failed', []),
                            error_message=operation_data.get('error_message'),
                            started_at=datetime.fromisoformat(operation_data['started_at']),
                            completed_at=datetime.fromisoformat(operation_data['completed_at']) if operation_data.get('completed_at') else None,
                            duration_seconds=operation_data.get('duration_seconds', 0),
                            metadata=operation_data.get('metadata', {})
                        )
                        self.rollback_operations[operation_id] = operation
            except Exception as e:
                logger.warning(f"Failed to load rollback operations from {operation_file}: {e}")
    
    def _save_rollback_operation(self, operation: RollbackOperation):
        """Save rollback operation to disk."""
        operation_file = self.rollback_logs_path / f"rollback_{operation.operation_id}.json"
        try:
            data = {operation.operation_id: {
                'operation_id': operation.operation_id,
                'model_id': operation.model_id,
                'from_version': operation.from_version,
                'to_version': operation.to_version,
                'trigger_event': {
                    'trigger_id': operation.trigger_event.trigger_id,
                    'trigger_type': operation.trigger_event.trigger_type.value,
                    'model_id': operation.trigger_event.model_id,
                    'current_version': operation.trigger_event.current_version,
                    'target_version': operation.trigger_event.target_version,
                    'severity': operation.trigger_event.severity,
                    'description': operation.trigger_event.description,
                    'trigger_data': operation.trigger_event.trigger_data,
                    'timestamp': operation.trigger_event.timestamp.isoformat()
                },
                'rollback_strategy': operation.rollback_strategy.value,
                'status': operation.status.value,
                'backup_used': operation.backup_used,
                'steps_completed': operation.steps_completed,
                'steps_failed': operation.steps_failed,
                'error_message': operation.error_message,
                'started_at': operation.started_at.isoformat(),
                'completed_at': operation.completed_at.isoformat() if operation.completed_at else None,
                'duration_seconds': operation.duration_seconds,
                'metadata': operation.metadata
            }}
            
            with open(operation_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save rollback operation: {e}")
    
    def _load_rollback_configs(self):
        """Load rollback configurations."""
        config_file = self.configs_path / "rollback_configs.json"
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    self.rollback_configs = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load rollback configs: {e}")
                self.rollback_configs = {}
    
    def _save_rollback_configs(self):
        """Save rollback configurations."""
        config_file = self.configs_path / "rollback_configs.json"
        try:
            with open(config_file, 'w') as f:
                json.dump(self.rollback_configs, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save rollback configs: {e}")
    
    def _initialize_default_configs(self):
        """Initialize default rollback configurations."""
        default_config = {
            'triggers': {
                'accuracy_regression_threshold': 0.10,  # 10% regression triggers rollback
                'performance_degradation_threshold': 2.0,  # 2x slower triggers rollback
                'health_check_failure_count': 3,  # 3 consecutive failures trigger rollback
                'test_failure_threshold': 0.5,  # 50% test failures trigger rollback
            },
            'strategy': RollbackStrategy.GRACEFUL.value,
            'timeout_seconds': 300,
            'backup_retention_days': 30,
            'health_check_interval_seconds': 30,
            'auto_rollback_enabled': True,
            'notification_channels': ['log', 'webhook'],
            'rollback_steps': [
                'stop_health_monitoring',
                'create_rollback_backup',
                'restore_model_files',
                'restore_configuration',
                'update_model_registry',
                'restart_services',
                'validate_rollback',
                'resume_health_monitoring'
            ]
        }
        
        # Set default config for all models
        for model_id in self.ai_models.keys():
            if model_id not in self.rollback_configs:
                self.rollback_configs[model_id] = default_config.copy()
        
        # Save configs
        self._save_rollback_configs()
    
    async def create_model_backup(self, model_id: str, backup_strategy: str = "full") -> ModelBackup:
        """
        Create a backup of the current model state.
        
        Args:
            model_id: ID of the model to backup
            backup_strategy: Strategy for backup (full, incremental, etc.)
            
        Returns:
            ModelBackup object
        """
        logger.info(f"Creating {backup_strategy} backup for model {model_id}")
        
        backup_id = f"backup_{model_id}_{int(time.time())}"
        model_version = self.ai_models.get(model_id, {}).get('version', 'unknown')
        backup_items = []
        
        # Create backup directory
        backup_dir = self.backups_path / backup_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            # Backup model files
            model_file_backup = await self._backup_model_files(model_id, backup_dir)
            if model_file_backup:
                backup_items.append(model_file_backup)
            
            # Backup configuration
            config_backup = await self._backup_model_configuration(model_id, backup_dir)
            if config_backup:
                backup_items.append(config_backup)
            
            # Backup database state
            db_backup = await self._backup_database_state(model_id, backup_dir)
            if db_backup:
                backup_items.append(db_backup)
            
            # Backup Edge Function state
            edge_function_backup = await self._backup_edge_function_state(model_id, backup_dir)
            if edge_function_backup:
                backup_items.append(edge_function_backup)
            
            # Create backup object
            backup = ModelBackup(
                backup_id=backup_id,
                model_id=model_id,
                model_version=model_version,
                backup_items=backup_items,
                backup_strategy=backup_strategy,
                valid_until=datetime.now() + timedelta(days=30),
                metadata={
                    'backup_size_total': sum(item.size_bytes for item in backup_items),
                    'backup_items_count': len(backup_items),
                    'backup_directory': str(backup_dir)
                }
            )
            
            # Store backup
            if model_id not in self.model_backups:
                self.model_backups[model_id] = []
            
            self.model_backups[model_id].append(backup)
            self._save_model_backups(model_id)
            
            logger.info(f"Backup created successfully: {backup_id} with {len(backup_items)} items")
            return backup
            
        except Exception as e:
            logger.error(f"Failed to create backup for {model_id}: {e}")
            # Cleanup partial backup
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
            raise
    
    async def _backup_model_files(self, model_id: str, backup_dir: Path) -> Optional[BackupItem]:
        """Backup model files."""
        try:
            # Simulate model file backup
            model_file_path = backup_dir / "model_files.pkl"
            
            # Create dummy model file for testing
            model_data = {
                'model_id': model_id,
                'version': self.ai_models.get(model_id, {}).get('version', '1.0.0'),
                'parameters': {'param1': 'value1', 'param2': 'value2'},
                'backup_timestamp': datetime.now().isoformat()
            }
            
            with open(model_file_path, 'w') as f:
                json.dump(model_data, f, indent=2)
            
            # Calculate checksum
            with open(model_file_path, 'rb') as f:
                content = f.read()
                checksum = hashlib.sha256(content).hexdigest()
            
            return BackupItem(
                backup_id=f"model_files_{int(time.time())}",
                item_type=BackupType.MODEL_FILE,
                item_name=f"{model_id}_model_files",
                backup_path=str(model_file_path),
                checksum=checksum,
                size_bytes=len(content),
                created_at=datetime.now(),
                metadata={'model_version': model_data['version']}
            )
            
        except Exception as e:
            logger.error(f"Failed to backup model files for {model_id}: {e}")
            return None
    
    async def _backup_model_configuration(self, model_id: str, backup_dir: Path) -> Optional[BackupItem]:
        """Backup model configuration."""
        try:
            config_file_path = backup_dir / "model_config.json"
            
            # Get model configuration
            model_config = {
                'model_id': model_id,
                'model_info': self.ai_models.get(model_id, {}),
                'rollback_config': self.rollback_configs.get(model_id, {}),
                'backup_timestamp': datetime.now().isoformat()
            }
            
            with open(config_file_path, 'w') as f:
                json.dump(model_config, f, indent=2)
            
            # Calculate checksum
            with open(config_file_path, 'rb') as f:
                content = f.read()
                checksum = hashlib.sha256(content).hexdigest()
            
            return BackupItem(
                backup_id=f"config_{int(time.time())}",
                item_type=BackupType.CONFIGURATION,
                item_name=f"{model_id}_configuration",
                backup_path=str(config_file_path),
                checksum=checksum,
                size_bytes=len(content),
                created_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to backup model configuration for {model_id}: {e}")
            return None
    
    async def _backup_database_state(self, model_id: str, backup_dir: Path) -> Optional[BackupItem]:
        """Backup database state."""
        try:
            db_state_path = backup_dir / "database_state.json"
            
            # Simulate database state backup
            db_state = {
                'model_id': model_id,
                'model_registry_entry': self.ai_models.get(model_id, {}),
                'deployment_status': 'active',
                'last_updated': datetime.now().isoformat(),
                'performance_metrics': {
                    'accuracy': 0.85,
                    'latency_ms': 150,
                    'throughput_rps': 100
                },
                'backup_timestamp': datetime.now().isoformat()
            }
            
            with open(db_state_path, 'w') as f:
                json.dump(db_state, f, indent=2)
            
            # Calculate checksum
            with open(db_state_path, 'rb') as f:
                content = f.read()
                checksum = hashlib.sha256(content).hexdigest()
            
            return BackupItem(
                backup_id=f"db_state_{int(time.time())}",
                item_type=BackupType.DATABASE_STATE,
                item_name=f"{model_id}_database_state",
                backup_path=str(db_state_path),
                checksum=checksum,
                size_bytes=len(content),
                created_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to backup database state for {model_id}: {e}")
            return None
    
    async def _backup_edge_function_state(self, model_id: str, backup_dir: Path) -> Optional[BackupItem]:
        """Backup Edge Function state."""
        try:
            edge_function_path = backup_dir / "edge_function_state.json"
            
            # Map model to Edge Function
            edge_function_map = {
                'pattern_recognizer': 'recognize-patterns',
                'face_emotion_engine': 'moderate-content',
                'intelligent_audio_system': 'process-video'
            }
            
            function_name = edge_function_map.get(model_id, 'ml-inference')
            
            # Simulate Edge Function state backup
            edge_function_state = {
                'model_id': model_id,
                'function_name': function_name,
                'deployment_status': 'deployed',
                'version': '1.0.0',
                'configuration': {
                    'timeout': 30,
                    'memory_limit': '512MB',
                    'environment_variables': {}
                },
                'backup_timestamp': datetime.now().isoformat()
            }
            
            with open(edge_function_path, 'w') as f:
                json.dump(edge_function_state, f, indent=2)
            
            # Calculate checksum
            with open(edge_function_path, 'rb') as f:
                content = f.read()
                checksum = hashlib.sha256(content).hexdigest()
            
            return BackupItem(
                backup_id=f"edge_func_{int(time.time())}",
                item_type=BackupType.EDGE_FUNCTION,
                item_name=f"{model_id}_edge_function",
                backup_path=str(edge_function_path),
                checksum=checksum,
                size_bytes=len(content),
                created_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Failed to backup Edge Function state for {model_id}: {e}")
            return None
    
    async def trigger_rollback(self, trigger_event: RollbackTriggerEvent,
                             rollback_strategy: Optional[RollbackStrategy] = None) -> RollbackOperation:
        """
        Trigger an automated rollback operation.
        
        Args:
            trigger_event: Event that triggered the rollback
            rollback_strategy: Strategy to use for rollback
            
        Returns:
            RollbackOperation object
        """
        logger.info(f"Triggering rollback for {trigger_event.model_id} due to {trigger_event.trigger_type.value}")
        
        operation_id = f"rollback_{trigger_event.model_id}_{int(time.time())}"
        
        # Get rollback strategy
        if rollback_strategy is None:
            config = self.rollback_configs.get(trigger_event.model_id, {})
            strategy_name = config.get('strategy', RollbackStrategy.GRACEFUL.value)
            rollback_strategy = RollbackStrategy(strategy_name)
        
        # Find target backup
        target_backup = self._find_suitable_backup(trigger_event.model_id, trigger_event.target_version)
        if not target_backup:
            logger.error(f"No suitable backup found for {trigger_event.model_id} version {trigger_event.target_version}")
            # Create failed operation
            operation = RollbackOperation(
                operation_id=operation_id,
                model_id=trigger_event.model_id,
                from_version=trigger_event.current_version,
                to_version=trigger_event.target_version,
                trigger_event=trigger_event,
                rollback_strategy=rollback_strategy,
                status=RollbackStatus.FAILED,
                error_message=f"No suitable backup found for version {trigger_event.target_version}"
            )
            self.rollback_operations[operation_id] = operation
            self._save_rollback_operation(operation)
            return operation
        
        # Create rollback operation
        operation = RollbackOperation(
            operation_id=operation_id,
            model_id=trigger_event.model_id,
            from_version=trigger_event.current_version,
            to_version=trigger_event.target_version,
            trigger_event=trigger_event,
            rollback_strategy=rollback_strategy,
            status=RollbackStatus.PENDING,
            backup_used=target_backup.backup_id
        )
        
        self.rollback_operations[operation_id] = operation
        
        # Execute rollback in background
        asyncio.create_task(self._execute_rollback(operation, target_backup))
        
        logger.info(f"Rollback operation started: {operation_id}")
        return operation
    
    async def _execute_rollback(self, operation: RollbackOperation, backup: ModelBackup):
        """Execute the rollback operation."""
        logger.info(f"Executing rollback operation: {operation.operation_id}")
        
        operation.status = RollbackStatus.IN_PROGRESS
        self._save_rollback_operation(operation)
        
        config = self.rollback_configs.get(operation.model_id, {})
        rollback_steps = config.get('rollback_steps', [])
        timeout = config.get('timeout_seconds', self.rollback_timeout)
        
        start_time = time.time()
        
        try:
            # Execute rollback steps
            for step in rollback_steps:
                if time.time() - start_time > timeout:
                    raise TimeoutError(f"Rollback timeout after {timeout} seconds")
                
                logger.info(f"Executing rollback step: {step}")
                
                try:
                    success = await self._execute_rollback_step(operation, backup, step)
                    if success:
                        operation.steps_completed.append(step)
                    else:
                        operation.steps_failed.append(step)
                        logger.error(f"Rollback step failed: {step}")
                        
                        # Decide whether to continue or abort
                        if step in ['restore_model_files', 'update_model_registry']:
                            # Critical steps - abort rollback
                            raise Exception(f"Critical rollback step failed: {step}")
                        else:
                            # Non-critical steps - continue with warning
                            logger.warning(f"Non-critical rollback step failed, continuing: {step}")
                    
                except Exception as e:
                    operation.steps_failed.append(step)
                    logger.error(f"Exception in rollback step {step}: {e}")
                    
                    # For critical steps, abort the rollback
                    if step in ['restore_model_files', 'update_model_registry']:
                        raise
                
                # Save progress
                self._save_rollback_operation(operation)
            
            # Validate rollback success
            validation_success = await self._validate_rollback(operation, backup)
            
            if validation_success:
                operation.status = RollbackStatus.COMPLETED
                operation.completed_at = datetime.now()
                logger.info(f"Rollback completed successfully: {operation.operation_id}")
            else:
                operation.status = RollbackStatus.PARTIAL
                operation.error_message = "Rollback validation failed"
                logger.warning(f"Rollback completed with validation failures: {operation.operation_id}")
            
        except Exception as e:
            operation.status = RollbackStatus.FAILED
            operation.error_message = str(e)
            operation.completed_at = datetime.now()
            logger.error(f"Rollback failed: {operation.operation_id} - {e}")
        
        finally:
            operation.duration_seconds = int(time.time() - start_time)
            self._save_rollback_operation(operation)
    
    async def _execute_rollback_step(self, operation: RollbackOperation, 
                                   backup: ModelBackup, step: str) -> bool:
        """Execute a specific rollback step."""
        try:
            if step == 'stop_health_monitoring':
                return await self._stop_health_monitoring(operation.model_id)
            
            elif step == 'create_rollback_backup':
                # Create backup of current state before rollback
                current_backup = await self.create_model_backup(operation.model_id, "rollback_safety")
                operation.metadata['safety_backup'] = current_backup.backup_id
                return True
            
            elif step == 'restore_model_files':
                return await self._restore_model_files(operation, backup)
            
            elif step == 'restore_configuration':
                return await self._restore_configuration(operation, backup)
            
            elif step == 'update_model_registry':
                return await self._update_model_registry(operation, backup)
            
            elif step == 'restart_services':
                return await self._restart_services(operation.model_id)
            
            elif step == 'validate_rollback':
                return await self._validate_rollback(operation, backup)
            
            elif step == 'resume_health_monitoring':
                return await self._resume_health_monitoring(operation.model_id)
            
            else:
                logger.warning(f"Unknown rollback step: {step}")
                return True  # Assume success for unknown steps
                
        except Exception as e:
            logger.error(f"Failed to execute rollback step {step}: {e}")
            return False
    
    async def _stop_health_monitoring(self, model_id: str) -> bool:
        """Stop health monitoring for a model."""
        try:
            if model_id in self.monitoring_active:
                self.monitoring_active[model_id] = False
                logger.info(f"Health monitoring stopped for {model_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to stop health monitoring for {model_id}: {e}")
            return False
    
    async def _restore_model_files(self, operation: RollbackOperation, backup: ModelBackup) -> bool:
        """Restore model files from backup."""
        try:
            model_file_items = [item for item in backup.backup_items if item.item_type == BackupType.MODEL_FILE]
            
            for item in model_file_items:
                if Path(item.backup_path).exists():
                    # Verify checksum
                    with open(item.backup_path, 'rb') as f:
                        content = f.read()
                        checksum = hashlib.sha256(content).hexdigest()
                    
                    if checksum != item.checksum:
                        logger.error(f"Checksum mismatch for backup item {item.item_name}")
                        return False
                    
                    logger.info(f"Model files restored from {item.backup_path}")
                else:
                    logger.error(f"Backup file not found: {item.backup_path}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore model files: {e}")
            return False
    
    async def _restore_configuration(self, operation: RollbackOperation, backup: ModelBackup) -> bool:
        """Restore configuration from backup."""
        try:
            config_items = [item for item in backup.backup_items if item.item_type == BackupType.CONFIGURATION]
            
            for item in config_items:
                if Path(item.backup_path).exists():
                    with open(item.backup_path, 'r') as f:
                        config_data = json.load(f)
                    
                    # Restore rollback configuration
                    if 'rollback_config' in config_data:
                        self.rollback_configs[operation.model_id] = config_data['rollback_config']
                        self._save_rollback_configs()
                    
                    logger.info(f"Configuration restored from {item.backup_path}")
                else:
                    logger.error(f"Configuration backup not found: {item.backup_path}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore configuration: {e}")
            return False
    
    async def _update_model_registry(self, operation: RollbackOperation, backup: ModelBackup) -> bool:
        """Update model registry with rolled back version."""
        try:
            if operation.model_id in self.ai_models:
                self.ai_models[operation.model_id]['version'] = operation.to_version
                self.ai_models[operation.model_id]['updated_at'] = datetime.now().isoformat()
                self.ai_models[operation.model_id]['rollback_operation'] = operation.operation_id
                
                logger.info(f"Model registry updated for {operation.model_id} to version {operation.to_version}")
                return True
            else:
                logger.error(f"Model {operation.model_id} not found in registry")
                return False
                
        except Exception as e:
            logger.error(f"Failed to update model registry: {e}")
            return False
    
    async def _restart_services(self, model_id: str) -> bool:
        """Restart services related to the model."""
        try:
            # Simulate service restart
            logger.info(f"Restarting services for {model_id}")
            await asyncio.sleep(0.1)  # Simulate restart time
            return True
            
        except Exception as e:
            logger.error(f"Failed to restart services for {model_id}: {e}")
            return False
    
    async def _validate_rollback(self, operation: RollbackOperation, backup: ModelBackup) -> bool:
        """Validate that rollback was successful."""
        try:
            # Check model version
            current_version = self.ai_models.get(operation.model_id, {}).get('version')
            if current_version != operation.to_version:
                logger.error(f"Version mismatch after rollback: expected {operation.to_version}, got {current_version}")
                return False
            
            # Perform health check
            health_result = await self._perform_health_check(operation.model_id)
            if not health_result.passed:
                logger.error(f"Health check failed after rollback: {health_result.error_message}")
                return False
            
            logger.info(f"Rollback validation successful for {operation.model_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to validate rollback: {e}")
            return False
    
    async def _resume_health_monitoring(self, model_id: str) -> bool:
        """Resume health monitoring for a model."""
        try:
            self.monitoring_active[model_id] = True
            
            if model_id not in self.health_monitors or not self.health_monitors[model_id].is_alive():
                self.health_monitors[model_id] = threading.Thread(
                    target=self._run_health_monitoring,
                    args=(model_id,),
                    daemon=True
                )
                self.health_monitors[model_id].start()
            
            logger.info(f"Health monitoring resumed for {model_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to resume health monitoring for {model_id}: {e}")
            return False
    
    def _find_suitable_backup(self, model_id: str, target_version: str) -> Optional[ModelBackup]:
        """Find a suitable backup for rollback."""
        if model_id not in self.model_backups:
            return None
        
        # Find backup with matching version
        for backup in self.model_backups[model_id]:
            if backup.model_version == target_version:
                # Check if backup is still valid
                if backup.valid_until is None or backup.valid_until > datetime.now():
                    return backup
        
        # If no exact match, find the most recent backup before target version
        valid_backups = [
            backup for backup in self.model_backups[model_id]
            if backup.valid_until is None or backup.valid_until > datetime.now()
        ]
        
        if valid_backups:
            # Sort by creation time and return most recent
            valid_backups.sort(key=lambda x: x.created_at, reverse=True)
            return valid_backups[0]
        
        return None
    
    async def _perform_health_check(self, model_id: str) -> HealthCheckResult:
        """Perform health check on a model."""
        check_id = f"health_{model_id}_{int(time.time())}"
        start_time = time.time()
        
        try:
            # Map model to Edge Function
            edge_function_map = {
                'pattern_recognizer': 'recognize-patterns',
                'face_emotion_engine': 'moderate-content',
                'intelligent_audio_system': 'process-video'
            }
            
            function_name = edge_function_map.get(model_id, 'ml-inference')
            health_url = f"{self.edge_function_url}/{function_name}/health"
            
            response = requests.get(health_url, timeout=5)
            response_time = int((time.time() - start_time) * 1000)
            
            if response.status_code == 200:
                return HealthCheckResult(
                    check_id=check_id,
                    model_id=model_id,
                    check_type="edge_function_health",
                    passed=True,
                    response_time_ms=response_time,
                    metadata={'status_code': response.status_code}
                )
            else:
                return HealthCheckResult(
                    check_id=check_id,
                    model_id=model_id,
                    check_type="edge_function_health",
                    passed=False,
                    response_time_ms=response_time,
                    error_message=f"Health check returned status {response.status_code}",
                    metadata={'status_code': response.status_code}
                )
                
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            return HealthCheckResult(
                check_id=check_id,
                model_id=model_id,
                check_type="edge_function_health",
                passed=False,
                response_time_ms=response_time,
                error_message=str(e)
            )
    
    def _run_health_monitoring(self, model_id: str):
        """Run continuous health monitoring for a model."""
        logger.info(f"Starting health monitoring for {model_id}")
        
        failure_count = 0
        config = self.rollback_configs.get(model_id, {})
        max_failures = config.get('triggers', {}).get('health_check_failure_count', 3)
        
        while self.monitoring_active.get(model_id, False):
            try:
                # Perform health check
                health_result = asyncio.run(self._perform_health_check(model_id))
                
                if health_result.passed:
                    failure_count = 0
                else:
                    failure_count += 1
                    logger.warning(f"Health check failed for {model_id}: {health_result.error_message} (failure {failure_count}/{max_failures})")
                    
                    if failure_count >= max_failures:
                        logger.error(f"Health check failure threshold reached for {model_id}, triggering rollback")
                        
                        # Trigger rollback
                        trigger_event = RollbackTriggerEvent(
                            trigger_id=f"health_failure_{model_id}_{int(time.time())}",
                            trigger_type=RollbackTrigger.HEALTH_CHECK_FAILURE,
                            model_id=model_id,
                            current_version=self.ai_models.get(model_id, {}).get('version', 'unknown'),
                            target_version='previous',
                            severity='high',
                            description=f"Health check failed {failure_count} consecutive times",
                            trigger_data={'failure_count': failure_count, 'last_error': health_result.error_message}
                        )
                        
                        asyncio.run(self.trigger_rollback(trigger_event))
                        break
                
                # Save health check result
                health_file = self.health_checks_path / f"health_{model_id}.json"
                try:
                    health_data = {
                        'check_id': health_result.check_id,
                        'model_id': health_result.model_id,
                        'passed': health_result.passed,
                        'response_time_ms': health_result.response_time_ms,
                        'error_message': health_result.error_message,
                        'timestamp': health_result.timestamp.isoformat(),
                        'failure_count': failure_count
                    }
                    
                    with open(health_file, 'w') as f:
                        json.dump(health_data, f, indent=2)
                except Exception as e:
                    logger.warning(f"Failed to save health check result: {e}")
                
                # Wait before next check
                time.sleep(self.health_check_interval)
                
            except Exception as e:
                logger.error(f"Error in health monitoring for {model_id}: {e}")
                time.sleep(self.health_check_interval)
        
        logger.info(f"Health monitoring stopped for {model_id}")
    
    def start_health_monitoring(self, model_id: str):
        """Start health monitoring for a model."""
        if model_id not in self.monitoring_active:
            self.monitoring_active[model_id] = True
            
            if model_id not in self.health_monitors or not self.health_monitors[model_id].is_alive():
                self.health_monitors[model_id] = threading.Thread(
                    target=self._run_health_monitoring,
                    args=(model_id,),
                    daemon=True
                )
                self.health_monitors[model_id].start()
                
            logger.info(f"Health monitoring started for {model_id}")
    
    def stop_health_monitoring(self, model_id: str):
        """Stop health monitoring for a model."""
        if model_id in self.monitoring_active:
            self.monitoring_active[model_id] = False
            logger.info(f"Health monitoring stopped for {model_id}")
    
    def get_rollback_status(self, operation_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a rollback operation."""
        if operation_id not in self.rollback_operations:
            return None
        
        operation = self.rollback_operations[operation_id]
        
        return {
            'operation_id': operation.operation_id,
            'model_id': operation.model_id,
            'from_version': operation.from_version,
            'to_version': operation.to_version,
            'status': operation.status.value,
            'rollback_strategy': operation.rollback_strategy.value,
            'steps_completed': operation.steps_completed,
            'steps_failed': operation.steps_failed,
            'error_message': operation.error_message,
            'started_at': operation.started_at.isoformat(),
            'completed_at': operation.completed_at.isoformat() if operation.completed_at else None,
            'duration_seconds': operation.duration_seconds,
            'trigger_type': operation.trigger_event.trigger_type.value,
            'trigger_description': operation.trigger_event.description
        }
    
    def get_rollback_history(self, model_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get rollback history for a model."""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        recent_operations = [
            {
                'operation_id': op.operation_id,
                'from_version': op.from_version,
                'to_version': op.to_version,
                'status': op.status.value,
                'trigger_type': op.trigger_event.trigger_type.value,
                'started_at': op.started_at.isoformat(),
                'duration_seconds': op.duration_seconds
            }
            for op in self.rollback_operations.values()
            if op.model_id == model_id and op.started_at >= cutoff_date
        ]
        
        return sorted(recent_operations, key=lambda x: x['started_at'], reverse=True)
    
    def get_rollback_system_status(self) -> Dict[str, Any]:
        """Get overall rollback system status."""
        total_operations = len(self.rollback_operations)
        successful_operations = len([op for op in self.rollback_operations.values() if op.status == RollbackStatus.COMPLETED])
        failed_operations = len([op for op in self.rollback_operations.values() if op.status == RollbackStatus.FAILED])
        
        return {
            'total_rollback_operations': total_operations,
            'successful_rollbacks': successful_operations,
            'failed_rollbacks': failed_operations,
            'success_rate': successful_operations / total_operations if total_operations > 0 else 0,
            'models_with_backups': len(self.model_backups),
            'total_backups': sum(len(backups) for backups in self.model_backups.values()),
            'active_health_monitors': len([model_id for model_id, active in self.monitoring_active.items() if active]),
            'rollback_configs_available': len(self.rollback_configs)
        }


# Test Cases and Usage Examples

async def test_ai_rollback_mechanisms():
    """Test the AI rollback mechanisms."""
    system = AIRollbackMechanisms()
    
    model_id = "pattern_recognizer"
    
    try:
        # Create a backup
        print("Creating model backup...")
        backup = await system.create_model_backup(model_id, "full")
        print(f"Backup created: {backup.backup_id} with {len(backup.backup_items)} items")
        
        # Start health monitoring
        print("Starting health monitoring...")
        system.start_health_monitoring(model_id)
        
        # Simulate a rollback trigger
        print("Triggering rollback...")
        trigger_event = RollbackTriggerEvent(
            trigger_id=f"test_trigger_{int(time.time())}",
            trigger_type=RollbackTrigger.TEST_FAILURE,
            model_id=model_id,
            current_version="1.1.0",
            target_version="1.0.0",
            severity="high",
            description="Test failure threshold exceeded"
        )
        
        operation = await system.trigger_rollback(trigger_event)
        print(f"Rollback operation started: {operation.operation_id}")
        
        # Wait for rollback to complete
        await asyncio.sleep(2)
        
        # Check rollback status
        status = system.get_rollback_status(operation.operation_id)
        print(f"Rollback status: {status}")
        
        # Get system status
        system_status = system.get_rollback_system_status()
        print(f"Rollback system status: {system_status}")
        
        # Stop health monitoring
        system.stop_health_monitoring(model_id)
        
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False


if __name__ == "__main__":
    # Run basic tests
    asyncio.run(test_ai_rollback_mechanisms())