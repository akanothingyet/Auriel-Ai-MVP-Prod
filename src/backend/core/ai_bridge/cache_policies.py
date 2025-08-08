"""
AI Cache Optimization and Invalidation Policies - Checkpoint 15.4.1
=====================================================================

Advanced cache optimization policies, invalidation strategies, and intelligent
cache management for AI model loading and data caching systems.
"""

import asyncio
import logging
import time
import threading
from typing import Dict, Any, Optional, List, Callable, Set, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import json
import statistics
import hashlib
import sqlite3
from pathlib import Path
import numpy as np

logger = logging.getLogger(__name__)


class PolicyType(Enum):
    """Cache policy types."""
    INVALIDATION = "invalidation"
    OPTIMIZATION = "optimization"
    EVICTION = "eviction"
    PRELOADING = "preloading"


class TriggerType(Enum):
    """Policy trigger types."""
    TIME_BASED = "time_based"           # Scheduled execution
    EVENT_BASED = "event_based"         # Triggered by events
    THRESHOLD_BASED = "threshold_based" # Triggered by metrics
    MANUAL = "manual"                   # Manual execution
    HYBRID = "hybrid"                   # Multiple triggers


class CacheInvalidationStrategy(Enum):
    """Cache invalidation strategies."""
    TTL_EXPIRY = "ttl_expiry"                   # Time-to-live expiration
    MODEL_UPDATE = "model_update"               # Model version changes
    DATA_DEPENDENCY = "data_dependency"         # Data dependency changes
    MEMORY_PRESSURE = "memory_pressure"         # Memory usage thresholds
    ACCURACY_DEGRADATION = "accuracy_degradation" # Prediction accuracy drops
    CASCADE_INVALIDATION = "cascade_invalidation" # Dependency-based invalidation
    USAGE_PATTERN = "usage_pattern"             # Usage pattern changes
    MANUAL_INVALIDATION = "manual_invalidation" # Manual cache clearing


@dataclass
class PolicyRule:
    """Cache policy rule definition."""
    rule_id: str
    policy_type: PolicyType
    trigger_type: TriggerType
    conditions: Dict[str, Any]
    actions: List[str]
    priority: int = 1
    enabled: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    last_executed: Optional[datetime] = None
    execution_count: int = 0
    success_rate: float = 0.0
    
    def matches_conditions(self, context: Dict[str, Any]) -> bool:
        """Check if rule conditions match current context."""
        try:
            for condition_key, condition_value in self.conditions.items():
                if condition_key not in context:
                    return False
                
                ctx_value = context[condition_key]
                
                # Handle different condition types
                if isinstance(condition_value, dict):
                    # Complex condition with operators
                    if 'gt' in condition_value and ctx_value <= condition_value['gt']:
                        return False
                    if 'lt' in condition_value and ctx_value >= condition_value['lt']:
                        return False
                    if 'eq' in condition_value and ctx_value != condition_value['eq']:
                        return False
                    if 'in' in condition_value and ctx_value not in condition_value['in']:
                        return False
                    if 'contains' in condition_value and condition_value['contains'] not in str(ctx_value):
                        return False
                else:
                    # Simple equality check
                    if ctx_value != condition_value:
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking rule conditions for {self.rule_id}: {e}")
            return False


@dataclass
class PolicyExecution:
    """Policy execution result."""
    rule_id: str
    executed_at: datetime
    success: bool
    actions_taken: List[str]
    metrics_before: Dict[str, Any]
    metrics_after: Dict[str, Any]
    execution_time_ms: float
    error_message: Optional[str] = None


class CachePolicyEngine:
    """
    Advanced cache policy engine that manages invalidation strategies,
    optimization policies, and intelligent cache management.
    """
    
    def __init__(self, 
                 policy_db_path: str = "./cache/policies.db",
                 monitoring_interval: int = 60):
        
        self.policy_db_path = Path(policy_db_path)
        self.policy_db_path.parent.mkdir(parents=True, exist_ok=True)
        self.monitoring_interval = monitoring_interval
        
        # Policy rules storage
        self.policy_rules: Dict[str, PolicyRule] = {}
        self.policy_locks = threading.RLock()
        
        # Execution history
        self.execution_history: deque = deque(maxlen=1000)
        self.execution_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'avg_execution_time': 0.0,
            'last_executed': None
        })
        
        # Event subscribers
        self.event_subscribers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Cache metrics context
        self.cache_metrics: Dict[str, Any] = {}
        self.metrics_lock = threading.RLock()
        
        # Policy actions registry
        self.policy_actions: Dict[str, Callable] = {}
        
        # Background monitoring
        self.monitoring_active = False
        self.monitoring_task = None
        
        # Initialize database
        self._init_policy_database()
        
        # Register default actions
        self._register_default_actions()
        
        # Load existing policies
        self._load_policies_from_db()
    
    def _init_policy_database(self):
        """Initialize SQLite database for policy storage."""
        try:
            conn = sqlite3.connect(str(self.policy_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS policy_rules (
                    rule_id TEXT PRIMARY KEY,
                    policy_type TEXT,
                    trigger_type TEXT,
                    conditions TEXT,
                    actions TEXT,
                    priority INTEGER,
                    enabled BOOLEAN,
                    created_at TEXT,
                    last_executed TEXT,
                    execution_count INTEGER,
                    success_rate REAL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS policy_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_id TEXT,
                    executed_at TEXT,
                    success BOOLEAN,
                    actions_taken TEXT,
                    metrics_before TEXT,
                    metrics_after TEXT,
                    execution_time_ms REAL,
                    error_message TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache_metrics (
                    timestamp TEXT PRIMARY KEY,
                    metrics_data TEXT
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to initialize policy database: {e}")
    
    def _load_policies_from_db(self):
        """Load policies from database."""
        try:
            conn = sqlite3.connect(str(self.policy_db_path))
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM policy_rules WHERE enabled = 1')
            rows = cursor.fetchall()
            
            for row in rows:
                rule = PolicyRule(
                    rule_id=row[0],
                    policy_type=PolicyType(row[1]),
                    trigger_type=TriggerType(row[2]),
                    conditions=json.loads(row[3]),
                    actions=json.loads(row[4]),
                    priority=row[5],
                    enabled=bool(row[6]),
                    created_at=datetime.fromisoformat(row[7]),
                    last_executed=datetime.fromisoformat(row[8]) if row[8] else None,
                    execution_count=row[9],
                    success_rate=row[10]
                )
                self.policy_rules[rule.rule_id] = rule
            
            conn.close()
            logger.info(f"Loaded {len(self.policy_rules)} policy rules")
            
        except Exception as e:
            logger.error(f"Failed to load policies from database: {e}")
    
    def _save_policy_to_db(self, rule: PolicyRule):
        """Save policy rule to database."""
        try:
            conn = sqlite3.connect(str(self.policy_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO policy_rules 
                (rule_id, policy_type, trigger_type, conditions, actions, priority, 
                 enabled, created_at, last_executed, execution_count, success_rate)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                rule.rule_id,
                rule.policy_type.value,
                rule.trigger_type.value,
                json.dumps(rule.conditions),
                json.dumps(rule.actions),
                rule.priority,
                rule.enabled,
                rule.created_at.isoformat(),
                rule.last_executed.isoformat() if rule.last_executed else None,
                rule.execution_count,
                rule.success_rate
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save policy {rule.rule_id} to database: {e}")
    
    def _register_default_actions(self):
        """Register default policy actions."""
        
        # Cache invalidation actions
        self.register_action("invalidate_model", self._action_invalidate_model)
        self.register_action("invalidate_category", self._action_invalidate_category)
        self.register_action("invalidate_expired", self._action_invalidate_expired)
        self.register_action("cascade_invalidate", self._action_cascade_invalidate)
        
        # Cache optimization actions
        self.register_action("optimize_memory", self._action_optimize_memory)
        self.register_action("rebalance_cache_levels", self._action_rebalance_cache_levels)
        self.register_action("compress_large_models", self._action_compress_large_models)
        self.register_action("promote_hot_models", self._action_promote_hot_models)
        
        # Preloading actions
        self.register_action("preload_predicted", self._action_preload_predicted)
        self.register_action("preload_dependencies", self._action_preload_dependencies)
        self.register_action("warm_peak_models", self._action_warm_peak_models)
        
        # Monitoring actions
        self.register_action("alert_admin", self._action_alert_admin)
        self.register_action("update_metrics", self._action_update_metrics)
        self.register_action("log_event", self._action_log_event)
    
    def register_action(self, action_name: str, action_func: Callable):
        """Register a custom policy action."""
        self.policy_actions[action_name] = action_func
        logger.debug(f"Registered policy action: {action_name}")
    
    def add_policy_rule(self, rule: PolicyRule) -> bool:
        """Add a new policy rule."""
        try:
            with self.policy_locks:
                self.policy_rules[rule.rule_id] = rule
                self._save_policy_to_db(rule)
                
            logger.info(f"Added policy rule: {rule.rule_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add policy rule {rule.rule_id}: {e}")
            return False
    
    def remove_policy_rule(self, rule_id: str) -> bool:
        """Remove a policy rule."""
        try:
            with self.policy_locks:
                if rule_id in self.policy_rules:
                    del self.policy_rules[rule_id]
                    
                    # Remove from database
                    conn = sqlite3.connect(str(self.policy_db_path))
                    cursor = conn.cursor()
                    cursor.execute('DELETE FROM policy_rules WHERE rule_id = ?', (rule_id,))
                    conn.commit()
                    conn.close()
                    
                    logger.info(f"Removed policy rule: {rule_id}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to remove policy rule {rule_id}: {e}")
            return False
    
    def update_cache_metrics(self, metrics: Dict[str, Any]):
        """Update cache metrics for policy evaluation."""
        try:
            with self.metrics_lock:
                self.cache_metrics.update(metrics)
                self.cache_metrics['last_updated'] = datetime.now().isoformat()
                
            # Save to database for historical analysis
            self._save_metrics_to_db(metrics)
            
        except Exception as e:
            logger.error(f"Failed to update cache metrics: {e}")
    
    def _save_metrics_to_db(self, metrics: Dict[str, Any]):
        """Save metrics to database."""
        try:
            conn = sqlite3.connect(str(self.policy_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO cache_metrics (timestamp, metrics_data)
                VALUES (?, ?)
            ''', (
                datetime.now().isoformat(),
                json.dumps(metrics)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save metrics to database: {e}")
    
    async def evaluate_policies(self, 
                               trigger_type: Optional[TriggerType] = None,
                               context: Optional[Dict[str, Any]] = None) -> List[PolicyExecution]:
        """Evaluate and execute applicable policies."""
        
        if context is None:
            context = self.cache_metrics.copy()
        
        executions = []
        
        try:
            # Get applicable rules
            applicable_rules = []
            
            with self.policy_locks:
                for rule in self.policy_rules.values():
                    if not rule.enabled:
                        continue
                    
                    if trigger_type and rule.trigger_type != trigger_type:
                        continue
                    
                    if rule.matches_conditions(context):
                        applicable_rules.append(rule)
            
            # Sort by priority (higher priority first)
            applicable_rules.sort(key=lambda r: r.priority, reverse=True)
            
            # Execute rules
            for rule in applicable_rules:
                execution = await self._execute_policy_rule(rule, context)
                executions.append(execution)
                
                # Update rule statistics
                rule.execution_count += 1
                rule.last_executed = datetime.now()
                
                if execution.success:
                    self.execution_stats[rule.rule_id]['successful_executions'] += 1
                else:
                    self.execution_stats[rule.rule_id]['failed_executions'] += 1
                
                self.execution_stats[rule.rule_id]['total_executions'] += 1
                
                # Update success rate
                stats = self.execution_stats[rule.rule_id]
                rule.success_rate = stats['successful_executions'] / stats['total_executions']
                
                # Save updated rule
                self._save_policy_to_db(rule)
            
            # Add to execution history
            self.execution_history.extend(executions)
            
            if executions:
                logger.info(f"Executed {len(executions)} policy rules")
            
            return executions
            
        except Exception as e:
            logger.error(f"Failed to evaluate policies: {e}")
            return executions
    
    async def _execute_policy_rule(self, 
                                  rule: PolicyRule, 
                                  context: Dict[str, Any]) -> PolicyExecution:
        """Execute a single policy rule."""
        
        start_time = time.time()
        metrics_before = context.copy()
        actions_taken = []
        success = True
        error_message = None
        
        try:
            # Execute each action in the rule
            for action_name in rule.actions:
                if action_name in self.policy_actions:
                    action_result = await self.policy_actions[action_name](context, rule)
                    actions_taken.append(f"{action_name}: {action_result}")
                else:
                    logger.warning(f"Unknown action in rule {rule.rule_id}: {action_name}")
                    actions_taken.append(f"{action_name}: UNKNOWN_ACTION")
                    success = False
                    
        except Exception as e:
            success = False
            error_message = str(e)
            logger.error(f"Error executing rule {rule.rule_id}: {e}")
        
        execution_time = (time.time() - start_time) * 1000  # Convert to ms
        
        # Get updated metrics
        metrics_after = self.cache_metrics.copy()
        
        execution = PolicyExecution(
            rule_id=rule.rule_id,
            executed_at=datetime.now(),
            success=success,
            actions_taken=actions_taken,
            metrics_before=metrics_before,
            metrics_after=metrics_after,
            execution_time_ms=execution_time,
            error_message=error_message
        )
        
        # Save execution to database
        self._save_execution_to_db(execution)
        
        return execution
    
    def _save_execution_to_db(self, execution: PolicyExecution):
        """Save policy execution to database."""
        try:
            conn = sqlite3.connect(str(self.policy_db_path))
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO policy_executions 
                (rule_id, executed_at, success, actions_taken, metrics_before, 
                 metrics_after, execution_time_ms, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                execution.rule_id,
                execution.executed_at.isoformat(),
                execution.success,
                json.dumps(execution.actions_taken),
                json.dumps(execution.metrics_before),
                json.dumps(execution.metrics_after),
                execution.execution_time_ms,
                execution.error_message
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save execution to database: {e}")
    
    # Policy Action Implementations
    
    async def _action_invalidate_model(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Invalidate specific model from cache."""
        try:
            model_id = context.get('model_id', rule.conditions.get('model_id'))
            if not model_id:
                return "ERROR: No model_id specified"
            
            # Trigger invalidation event
            await self._trigger_event('model_invalidated', {'model_id': model_id})
            return f"SUCCESS: Invalidated model {model_id}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_invalidate_category(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Invalidate all models in a category."""
        try:
            category = rule.conditions.get('category', 'all')
            await self._trigger_event('category_invalidated', {'category': category})
            return f"SUCCESS: Invalidated category {category}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_invalidate_expired(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Invalidate expired cache entries."""
        try:
            ttl_hours = rule.conditions.get('ttl_hours', 24)
            await self._trigger_event('expired_invalidated', {'ttl_hours': ttl_hours})
            return f"SUCCESS: Invalidated entries older than {ttl_hours} hours"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_cascade_invalidate(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Cascade invalidation to dependent models."""
        try:
            model_id = context.get('model_id', rule.conditions.get('model_id'))
            if not model_id:
                return "ERROR: No model_id specified"
            
            await self._trigger_event('cascade_invalidated', {'model_id': model_id})
            return f"SUCCESS: Cascade invalidated from {model_id}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_optimize_memory(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Optimize memory usage by evicting low-priority models."""
        try:
            target_usage_percent = rule.conditions.get('target_usage_percent', 80)
            await self._trigger_event('memory_optimized', {'target_usage_percent': target_usage_percent})
            return f"SUCCESS: Optimized memory to {target_usage_percent}% usage"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_rebalance_cache_levels(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Rebalance models across cache levels."""
        try:
            await self._trigger_event('cache_rebalanced', {})
            return "SUCCESS: Rebalanced cache levels"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_compress_large_models(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Compress large models to save memory."""
        try:
            size_threshold_mb = rule.conditions.get('size_threshold_mb', 500)
            await self._trigger_event('models_compressed', {'size_threshold_mb': size_threshold_mb})
            return f"SUCCESS: Compressed models larger than {size_threshold_mb}MB"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_promote_hot_models(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Promote frequently accessed models to faster cache levels."""
        try:
            access_threshold = rule.conditions.get('access_threshold', 10)
            await self._trigger_event('hot_models_promoted', {'access_threshold': access_threshold})
            return f"SUCCESS: Promoted models with >={access_threshold} accesses"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_preload_predicted(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Preload models based on usage predictions."""
        try:
            confidence_threshold = rule.conditions.get('confidence_threshold', 0.7)
            await self._trigger_event('predicted_preloaded', {'confidence_threshold': confidence_threshold})
            return f"SUCCESS: Preloaded models with confidence >= {confidence_threshold}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_preload_dependencies(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Preload model dependencies."""
        try:
            model_id = context.get('model_id', rule.conditions.get('model_id'))
            if not model_id:
                return "ERROR: No model_id specified"
            
            await self._trigger_event('dependencies_preloaded', {'model_id': model_id})
            return f"SUCCESS: Preloaded dependencies for {model_id}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_warm_peak_models(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Warm up models for peak usage hours."""
        try:
            current_hour = datetime.now().hour
            await self._trigger_event('peak_models_warmed', {'hour': current_hour})
            return f"SUCCESS: Warmed peak models for hour {current_hour}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_alert_admin(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Send alert to administrators."""
        try:
            alert_message = rule.conditions.get('message', 'Cache policy alert')
            await self._trigger_event('admin_alerted', {'message': alert_message})
            return f"SUCCESS: Alert sent - {alert_message}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_update_metrics(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Update cache metrics."""
        try:
            await self._trigger_event('metrics_updated', {})
            return "SUCCESS: Metrics updated"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _action_log_event(self, context: Dict[str, Any], rule: PolicyRule) -> str:
        """Log policy event."""
        try:
            event_type = rule.conditions.get('event_type', 'policy_executed')
            logger.info(f"Policy event: {event_type} - Rule: {rule.rule_id}")
            return f"SUCCESS: Logged event {event_type}"
            
        except Exception as e:
            return f"ERROR: {str(e)}"
    
    async def _trigger_event(self, event_type: str, event_data: Dict[str, Any]):
        """Trigger event for subscribers."""
        try:
            if event_type in self.event_subscribers:
                for subscriber in self.event_subscribers[event_type]:
                    try:
                        if asyncio.iscoroutinefunction(subscriber):
                            await subscriber(event_data)
                        else:
                            subscriber(event_data)
                    except Exception as e:
                        logger.error(f"Error in event subscriber for {event_type}: {e}")
                        
        except Exception as e:
            logger.error(f"Failed to trigger event {event_type}: {e}")
    
    def subscribe_to_event(self, event_type: str, callback: Callable):
        """Subscribe to policy events."""
        self.event_subscribers[event_type].append(callback)
        logger.debug(f"Added subscriber for event: {event_type}")
    
    def start_monitoring(self):
        """Start background policy monitoring."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Started cache policy monitoring")
    
    def stop_monitoring(self):
        """Stop background policy monitoring."""
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
        logger.info("Stopped cache policy monitoring")
    
    async def _monitoring_loop(self):
        """Background monitoring loop."""
        while self.monitoring_active:
            try:
                # Evaluate time-based and threshold-based policies
                await self.evaluate_policies(TriggerType.TIME_BASED)
                await self.evaluate_policies(TriggerType.THRESHOLD_BASED)
                
                # Sleep for monitoring interval
                await asyncio.sleep(self.monitoring_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    def get_policy_statistics(self) -> Dict[str, Any]:
        """Get comprehensive policy statistics."""
        try:
            total_rules = len(self.policy_rules)
            enabled_rules = sum(1 for rule in self.policy_rules.values() if rule.enabled)
            
            total_executions = sum(stats['total_executions'] for stats in self.execution_stats.values())
            successful_executions = sum(stats['successful_executions'] for stats in self.execution_stats.values())
            
            policy_type_counts = defaultdict(int)
            trigger_type_counts = defaultdict(int)
            
            for rule in self.policy_rules.values():
                policy_type_counts[rule.policy_type.value] += 1
                trigger_type_counts[rule.trigger_type.value] += 1
            
            return {
                'policy_rules': {
                    'total_rules': total_rules,
                    'enabled_rules': enabled_rules,
                    'disabled_rules': total_rules - enabled_rules,
                    'by_policy_type': dict(policy_type_counts),
                    'by_trigger_type': dict(trigger_type_counts)
                },
                'execution_statistics': {
                    'total_executions': total_executions,
                    'successful_executions': successful_executions,
                    'failed_executions': total_executions - successful_executions,
                    'success_rate_percent': (successful_executions / total_executions * 100) if total_executions > 0 else 0,
                    'recent_executions': len(self.execution_history),
                    'avg_execution_time_ms': statistics.mean([
                        exec.execution_time_ms for exec in self.execution_history
                    ]) if self.execution_history else 0
                },
                'monitoring': {
                    'monitoring_active': self.monitoring_active,
                    'monitoring_interval_seconds': self.monitoring_interval,
                    'event_subscribers': {event: len(subs) for event, subs in self.event_subscribers.items()}
                },
                'recent_executions': [
                    {
                        'rule_id': exec.rule_id,
                        'executed_at': exec.executed_at.isoformat(),
                        'success': exec.success,
                        'execution_time_ms': exec.execution_time_ms,
                        'actions_count': len(exec.actions_taken)
                    }
                    for exec in list(self.execution_history)[-10:]  # Last 10 executions
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to get policy statistics: {e}")
            return {'error': str(e)}
    
    def create_default_policies(self) -> List[str]:
        """Create a set of default cache policies."""
        default_policies = []
        
        try:
            # Memory pressure invalidation
            rule1 = PolicyRule(
                rule_id="memory_pressure_invalidation",
                policy_type=PolicyType.INVALIDATION,
                trigger_type=TriggerType.THRESHOLD_BASED,
                conditions={
                    'memory_usage_percent': {'gt': 85}
                },
                actions=['optimize_memory', 'invalidate_expired'],
                priority=9
            )
            self.add_policy_rule(rule1)
            default_policies.append(rule1.rule_id)
            
            # Model update invalidation
            rule2 = PolicyRule(
                rule_id="model_update_invalidation",
                policy_type=PolicyType.INVALIDATION,
                trigger_type=TriggerType.EVENT_BASED,
                conditions={
                    'event_type': 'model_updated'
                },
                actions=['cascade_invalidate'],
                priority=10
            )
            self.add_policy_rule(rule2)
            default_policies.append(rule2.rule_id)
            
            # Daily cache optimization
            rule3 = PolicyRule(
                rule_id="daily_cache_optimization",
                policy_type=PolicyType.OPTIMIZATION,
                trigger_type=TriggerType.TIME_BASED,
                conditions={
                    'schedule': 'daily_3am'
                },
                actions=['rebalance_cache_levels', 'compress_large_models', 'promote_hot_models'],
                priority=5
            )
            self.add_policy_rule(rule3)
            default_policies.append(rule3.rule_id)
            
            # Peak hour preloading
            rule4 = PolicyRule(
                rule_id="peak_hour_preloading",
                policy_type=PolicyType.PRELOADING,
                trigger_type=TriggerType.TIME_BASED,
                conditions={
                    'hour': {'in': [8, 9, 10, 14, 15, 16, 20, 21]}  # Peak hours
                },
                actions=['preload_predicted', 'warm_peak_models'],
                priority=7
            )
            self.add_policy_rule(rule4)
            default_policies.append(rule4.rule_id)
            
            # Cache hit rate monitoring
            rule5 = PolicyRule(
                rule_id="cache_hit_rate_alert",
                policy_type=PolicyType.OPTIMIZATION,
                trigger_type=TriggerType.THRESHOLD_BASED,
                conditions={
                    'cache_hit_rate_percent': {'lt': 70}
                },
                actions=['alert_admin', 'optimize_memory'],
                priority=8
            )
            self.add_policy_rule(rule5)
            default_policies.append(rule5.rule_id)
            
            logger.info(f"Created {len(default_policies)} default cache policies")
            return default_policies
            
        except Exception as e:
            logger.error(f"Failed to create default policies: {e}")
            return default_policies


# Example usage and testing
if __name__ == "__main__":
    async def main():
        # Initialize policy engine
        policy_engine = CachePolicyEngine(
            policy_db_path="./cache/test_policies.db",
            monitoring_interval=30
        )
        
        # Create default policies
        default_policies = policy_engine.create_default_policies()
        print(f"Created default policies: {default_policies}")
        
        # Update cache metrics to trigger policies
        test_metrics = {
            'memory_usage_percent': 90.0,
            'cache_hit_rate_percent': 65.0,
            'total_models_cached': 25,
            'l1_cache_count': 10,
            'l2_cache_count': 8,
            'l3_cache_count': 7
        }
        
        policy_engine.update_cache_metrics(test_metrics)
        
        # Evaluate policies
        print("Evaluating policies...")
        executions = await policy_engine.evaluate_policies()
        
        print(f"Executed {len(executions)} policies:")
        for execution in executions:
            print(f"  - {execution.rule_id}: {'SUCCESS' if execution.success else 'FAILED'}")
            print(f"    Actions: {execution.actions_taken}")
        
        # Get statistics
        stats = policy_engine.get_policy_statistics()
        print(f"Policy statistics: {json.dumps(stats, indent=2)}")
        
        # Start monitoring
        policy_engine.start_monitoring()
        
        # Wait a bit to see monitoring in action
        await asyncio.sleep(5)
        
        # Stop monitoring
        policy_engine.stop_monitoring()
    
    # Run the test
    asyncio.run(main())