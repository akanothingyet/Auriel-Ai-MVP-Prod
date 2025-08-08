#!/usr/bin/env python3
"""
AI Result Caching and Precomputation System

Enterprise-grade intelligent result caching system for AI operations with precomputation strategies,
cache hit optimization, storage efficiency, and comprehensive analytics for the Auriel AI platform.

Features:
- Intelligent result caching for all AI operations
- Precomputation strategies for common requests
- Cache hit optimization and storage efficiency
- Caching analytics and optimization recommendations
- Multi-level cache hierarchy with intelligent eviction
- Performance monitoring and alerting
- Advanced compression and storage optimization

Author: Claude 4 (AI Integration Testing & Production Optimization Specialist)
Created: 2025-01-26
Version: 1.0.0
"""

import asyncio
import json
import hashlib
import pickle
import gzip
import time
import sqlite3
import threading
import logging
from typing import Dict, List, Any, Optional, Tuple, Union, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict, OrderedDict
import statistics
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
import psutil
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CacheMetrics:
    """Cache performance metrics"""
    hit_rate: float
    miss_rate: float
    avg_response_time: float
    cache_size: int
    storage_efficiency: float
    precomputation_rate: float
    eviction_rate: float
    last_updated: datetime

@dataclass
class CacheEntry:
    """Individual cache entry with metadata"""
    key: str
    value: Any
    timestamp: datetime
    access_count: int
    last_accessed: datetime
    computation_time: float
    cache_level: int
    compression_ratio: float
    ttl: Optional[int]
    tags: List[str]
    size_bytes: int

@dataclass
class PrecomputationRequest:
    """Precomputation request specification"""
    operation_type: str
    parameters: Dict[str, Any]
    priority: int
    schedule_type: str  # immediate, scheduled, periodic
    schedule_time: Optional[datetime]
    expiry_time: Optional[datetime]
    tags: List[str]
    cache_level: int

class IntelligentCacheManager:
    """
    Advanced cache manager with intelligent caching strategies,
    multi-level hierarchy, and performance optimization.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.cache_levels = {
            1: OrderedDict(),  # Hot cache - most frequently accessed
            2: OrderedDict(),  # Warm cache - recently accessed
            3: OrderedDict(),  # Cold cache - compressed storage
            4: {}              # Persistent cache - disk storage
        }
        self.cache_stats = defaultdict(int)
        self.access_patterns = defaultdict(list)
        self.performance_metrics = {}
        self.lock = threading.RLock()
        self.executor = ThreadPoolExecutor(max_workers=config.get('max_workers', 4))
        
        # Cache configuration
        self.max_size_l1 = config.get('max_size_l1', 1000)
        self.max_size_l2 = config.get('max_size_l2', 5000)
        self.max_size_l3 = config.get('max_size_l3', 20000)
        self.compression_threshold = config.get('compression_threshold', 1024)
        self.eviction_strategy = config.get('eviction_strategy', 'intelligent_lru')
        
        # Performance tracking
        self.operation_history = []
        self.optimization_recommendations = []
        
        # Initialize database for persistent storage
        self.init_persistent_storage()
        
        logger.info("IntelligentCacheManager initialized with configuration: %s", self.config)
    
    def init_persistent_storage(self):
        """Initialize persistent storage database"""
        try:
            db_path = Path(self.config.get('db_path', 'ai_result_cache.db'))
            db_path.parent.mkdir(parents=True, exist_ok=True)
            
            self.db_connection = sqlite3.connect(str(db_path), check_same_thread=False)
            self.db_lock = threading.Lock()
            
            # Create tables
            with self.db_lock:
                cursor = self.db_connection.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS cache_entries (
                        key TEXT PRIMARY KEY,
                        value BLOB,
                        timestamp TEXT,
                        access_count INTEGER,
                        last_accessed TEXT,
                        computation_time REAL,
                        cache_level INTEGER,
                        compression_ratio REAL,
                        ttl INTEGER,
                        tags TEXT,
                        size_bytes INTEGER
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS cache_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT,
                        hit_rate REAL,
                        miss_rate REAL,
                        avg_response_time REAL,
                        cache_size INTEGER,
                        storage_efficiency REAL,
                        precomputation_rate REAL,
                        eviction_rate REAL
                    )
                ''')
                
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS access_patterns (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cache_key TEXT,
                        access_time TEXT,
                        response_time REAL,
                        cache_level INTEGER,
                        operation_type TEXT
                    )
                ''')
                
                self.db_connection.commit()
                logger.info("Persistent storage initialized successfully")
                
        except Exception as e:
            logger.error("Failed to initialize persistent storage: %s", e)
            raise
    
    def generate_cache_key(self, operation_type: str, parameters: Dict[str, Any]) -> str:
        """Generate deterministic cache key from operation and parameters"""
        try:
            # Create stable key from operation type and parameters
            key_data = {
                'operation': operation_type,
                'params': self._normalize_parameters(parameters)
            }
            
            # Generate hash
            key_string = json.dumps(key_data, sort_keys=True)
            cache_key = hashlib.sha256(key_string.encode()).hexdigest()[:32]
            
            return f"{operation_type}:{cache_key}"
            
        except Exception as e:
            logger.error("Failed to generate cache key: %s", e)
            return f"{operation_type}:{time.time()}"
    
    def _normalize_parameters(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize parameters for consistent key generation"""
        normalized = {}
        
        for key, value in params.items():
            if isinstance(value, (list, tuple)):
                normalized[key] = sorted(value) if all(isinstance(x, (str, int, float)) for x in value) else str(value)
            elif isinstance(value, dict):
                normalized[key] = self._normalize_parameters(value)
            elif isinstance(value, (int, float, str, bool)):
                normalized[key] = value
            else:
                normalized[key] = str(value)
        
        return normalized
    
    def get(self, cache_key: str) -> Optional[Tuple[Any, CacheEntry]]:
        """Retrieve value from cache with intelligent level promotion"""
        start_time = time.time()
        
        try:
            with self.lock:
                # Search through cache levels
                for level in [1, 2, 3, 4]:
                    if level == 4:
                        # Check persistent storage
                        entry = self._get_from_persistent(cache_key)
                        if entry:
                            # Promote to appropriate level based on access patterns
                            self._promote_entry(cache_key, entry)
                            self._record_access(cache_key, level, time.time() - start_time)
                            self.cache_stats['hits'] += 1
                            return entry.value, entry
                    else:
                        if cache_key in self.cache_levels[level]:
                            entry = self.cache_levels[level][cache_key]
                            
                            # Check TTL
                            if self._is_expired(entry):
                                self._evict_entry(cache_key, level)
                                continue
                            
                            # Update access metadata
                            entry.access_count += 1
                            entry.last_accessed = datetime.now()
                            
                            # Promote if frequently accessed
                            if level > 1 and self._should_promote(entry):
                                self._promote_entry(cache_key, entry)
                            
                            self._record_access(cache_key, level, time.time() - start_time)
                            self.cache_stats['hits'] += 1
                            return entry.value, entry
                
                # Cache miss
                self.cache_stats['misses'] += 1
                self._record_access(cache_key, 0, time.time() - start_time)
                return None
                
        except Exception as e:
            logger.error("Failed to retrieve from cache: %s", e)
            self.cache_stats['errors'] += 1
            return None
    
    def put(self, cache_key: str, value: Any, metadata: Dict[str, Any] = None) -> bool:
        """Store value in cache with intelligent level assignment"""
        try:
            with self.lock:
                # Determine optimal cache level
                cache_level = self._determine_cache_level(cache_key, value, metadata or {})
                
                # Compress if needed
                compressed_value, compression_ratio = self._compress_if_needed(value)
                
                # Create cache entry
                entry = CacheEntry(
                    key=cache_key,
                    value=compressed_value,
                    timestamp=datetime.now(),
                    access_count=1,
                    last_accessed=datetime.now(),
                    computation_time=metadata.get('computation_time', 0),
                    cache_level=cache_level,
                    compression_ratio=compression_ratio,
                    ttl=metadata.get('ttl'),
                    tags=metadata.get('tags', []),
                    size_bytes=self._calculate_size(compressed_value)
                )
                
                # Store in appropriate level
                if cache_level == 4:
                    self._store_persistent(entry)
                else:
                    # Check capacity and evict if necessary
                    if self._needs_eviction(cache_level):
                        self._evict_entries(cache_level)
                    
                    self.cache_levels[cache_level][cache_key] = entry
                
                self.cache_stats['puts'] += 1
                logger.debug("Stored cache entry: %s at level %d", cache_key, cache_level)
                return True
                
        except Exception as e:
            logger.error("Failed to store in cache: %s", e)
            self.cache_stats['put_errors'] += 1
            return False
    
    def _determine_cache_level(self, cache_key: str, value: Any, metadata: Dict[str, Any]) -> int:
        """Intelligently determine optimal cache level for entry"""
        
        value_size = self._calculate_size(value)
        computation_time = metadata.get('computation_time', 0)
        priority = metadata.get('priority', 0)
        expected_access = metadata.get('expected_access_frequency', 1)
        
        # Size-based assignment
        if value_size > 10 * 1024 * 1024:  # > 10MB
            return 4  # Persistent storage
        elif value_size > 1024 * 1024:  # > 1MB
            return 3  # Cold cache
        
        # Frequency and priority based
        if expected_access > 10 or priority > 8:
            return 1  # Hot cache
        elif expected_access > 5 or priority > 5:
            return 2  # Warm cache
        elif computation_time > 5.0:  # Expensive computation
            return 2  # Warm cache
        else:
            return 3  # Cold cache
    
    def _compress_if_needed(self, value: Any) -> Tuple[Any, float]:
        """Compress value if it exceeds threshold"""
        try:
            serialized = pickle.dumps(value)
            original_size = len(serialized)
            
            if original_size > self.compression_threshold:
                compressed = gzip.compress(serialized)
                compression_ratio = len(compressed) / original_size
                return compressed, compression_ratio
            else:
                return value, 1.0
                
        except Exception as e:
            logger.warning("Compression failed: %s", e)
            return value, 1.0
    
    def _calculate_size(self, value: Any) -> int:
        """Calculate size of value in bytes"""
        try:
            if isinstance(value, bytes):
                return len(value)
            else:
                return len(pickle.dumps(value))
        except:
            return 0
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Check if cache entry has expired"""
        if entry.ttl is None:
            return False
        
        age = (datetime.now() - entry.timestamp).total_seconds()
        return age > entry.ttl
    
    def _should_promote(self, entry: CacheEntry) -> bool:
        """Determine if entry should be promoted to higher level"""
        # Promotion criteria:
        # - High access frequency
        # - Recent accesses
        # - High computation cost
        
        if entry.access_count > 10:
            return True
        
        if entry.computation_time > 2.0:
            return True
        
        recent_threshold = datetime.now() - timedelta(hours=1)
        if entry.last_accessed > recent_threshold and entry.access_count > 3:
            return True
        
        return False
    
    def _promote_entry(self, cache_key: str, entry: CacheEntry):
        """Promote entry to higher cache level"""
        current_level = entry.cache_level
        if current_level > 1:
            target_level = max(1, current_level - 1)
            
            # Remove from current level
            if current_level < 4:
                self.cache_levels[current_level].pop(cache_key, None)
            
            # Add to target level
            entry.cache_level = target_level
            if target_level < 4:
                if self._needs_eviction(target_level):
                    self._evict_entries(target_level)
                self.cache_levels[target_level][cache_key] = entry
            
            logger.debug("Promoted entry %s from level %d to %d", cache_key, current_level, target_level)
    
    def _needs_eviction(self, level: int) -> bool:
        """Check if cache level needs eviction"""
        max_sizes = {1: self.max_size_l1, 2: self.max_size_l2, 3: self.max_size_l3}
        return len(self.cache_levels[level]) >= max_sizes.get(level, 1000)
    
    def _evict_entries(self, level: int):
        """Evict entries from cache level using intelligent strategy"""
        cache = self.cache_levels[level]
        target_size = int(len(cache) * 0.8)  # Evict 20%
        
        if self.eviction_strategy == 'intelligent_lru':
            # Sort by score combining recency, frequency, and cost
            entries = [(key, entry) for key, entry in cache.items()]
            entries.sort(key=lambda x: self._calculate_eviction_score(x[1]))
            
            # Evict lowest scoring entries
            for key, entry in entries[:len(entries) - target_size]:
                # Try to demote instead of evicting
                if level < 3:
                    self._demote_entry(key, entry)
                else:
                    del cache[key]
                    self.cache_stats['evictions'] += 1
        
        logger.debug("Evicted entries from level %d, new size: %d", level, len(cache))
    
    def _calculate_eviction_score(self, entry: CacheEntry) -> float:
        """Calculate eviction score (lower = more likely to evict)"""
        now = datetime.now()
        
        # Recency score (0-1, higher = more recent)
        age_hours = (now - entry.last_accessed).total_seconds() / 3600
        recency_score = max(0, 1 - age_hours / 24)  # Decay over 24 hours
        
        # Frequency score (normalized)
        frequency_score = min(1, entry.access_count / 100)
        
        # Cost score (based on computation time)
        cost_score = min(1, entry.computation_time / 10)
        
        # Combined score with weights
        return 0.4 * recency_score + 0.3 * frequency_score + 0.3 * cost_score
    
    def _demote_entry(self, cache_key: str, entry: CacheEntry):
        """Demote entry to lower cache level"""
        current_level = entry.cache_level
        target_level = min(4, current_level + 1)
        
        # Remove from current level
        self.cache_levels[current_level].pop(cache_key, None)
        
        # Add to target level
        entry.cache_level = target_level
        if target_level == 4:
            self._store_persistent(entry)
        else:
            self.cache_levels[target_level][cache_key] = entry
        
        logger.debug("Demoted entry %s from level %d to %d", cache_key, current_level, target_level)
    
    def _evict_entry(self, cache_key: str, level: int):
        """Evict specific entry from cache level"""
        if level < 4:
            self.cache_levels[level].pop(cache_key, None)
        else:
            with self.db_lock:
                cursor = self.db_connection.cursor()
                cursor.execute("DELETE FROM cache_entries WHERE key = ?", (cache_key,))
                self.db_connection.commit()
        
        self.cache_stats['evictions'] += 1
    
    def _get_from_persistent(self, cache_key: str) -> Optional[CacheEntry]:
        """Retrieve entry from persistent storage"""
        try:
            with self.db_lock:
                cursor = self.db_connection.cursor()
                cursor.execute("""
                    SELECT * FROM cache_entries WHERE key = ?
                """, (cache_key,))
                
                row = cursor.fetchone()
                if row:
                    return CacheEntry(
                        key=row[0],
                        value=pickle.loads(row[1]),
                        timestamp=datetime.fromisoformat(row[2]),
                        access_count=row[3],
                        last_accessed=datetime.fromisoformat(row[4]),
                        computation_time=row[5],
                        cache_level=row[6],
                        compression_ratio=row[7],
                        ttl=row[8],
                        tags=json.loads(row[9]) if row[9] else [],
                        size_bytes=row[10]
                    )
                return None
                
        except Exception as e:
            logger.error("Failed to retrieve from persistent storage: %s", e)
            return None
    
    def _store_persistent(self, entry: CacheEntry):
        """Store entry in persistent storage"""
        try:
            with self.db_lock:
                cursor = self.db_connection.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO cache_entries 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.key,
                    pickle.dumps(entry.value),
                    entry.timestamp.isoformat(),
                    entry.access_count,
                    entry.last_accessed.isoformat(),
                    entry.computation_time,
                    entry.cache_level,
                    entry.compression_ratio,
                    entry.ttl,
                    json.dumps(entry.tags),
                    entry.size_bytes
                ))
                self.db_connection.commit()
                
        except Exception as e:
            logger.error("Failed to store in persistent storage: %s", e)
    
    def _record_access(self, cache_key: str, level: int, response_time: float):
        """Record cache access for analytics"""
        self.access_patterns[cache_key].append({
            'timestamp': datetime.now(),
            'level': level,
            'response_time': response_time
        })
        
        # Store in database for persistent analytics
        try:
            with self.db_lock:
                cursor = self.db_connection.cursor()
                cursor.execute("""
                    INSERT INTO access_patterns 
                    (cache_key, access_time, response_time, cache_level, operation_type)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    cache_key,
                    datetime.now().isoformat(),
                    response_time,
                    level,
                    cache_key.split(':')[0] if ':' in cache_key else 'unknown'
                ))
                self.db_connection.commit()
                
        except Exception as e:
            logger.warning("Failed to record access pattern: %s", e)
    
    def get_metrics(self) -> CacheMetrics:
        """Get current cache performance metrics"""
        try:
            total_accesses = self.cache_stats['hits'] + self.cache_stats['misses']
            hit_rate = self.cache_stats['hits'] / total_accesses if total_accesses > 0 else 0
            miss_rate = 1 - hit_rate
            
            # Calculate average response time
            recent_accesses = []
            for patterns in self.access_patterns.values():
                recent_accesses.extend([p['response_time'] for p in patterns[-10:]])
            
            avg_response_time = statistics.mean(recent_accesses) if recent_accesses else 0
            
            # Calculate cache size
            total_size = sum(len(cache) for cache in self.cache_levels.values() if cache)
            
            # Calculate storage efficiency
            total_original_size = 0
            total_compressed_size = 0
            
            for level_cache in self.cache_levels.values():
                if isinstance(level_cache, dict):
                    for entry in level_cache.values():
                        total_compressed_size += entry.size_bytes
                        total_original_size += entry.size_bytes / entry.compression_ratio
            
            storage_efficiency = total_compressed_size / total_original_size if total_original_size > 0 else 1.0
            
            return CacheMetrics(
                hit_rate=hit_rate,
                miss_rate=miss_rate,
                avg_response_time=avg_response_time,
                cache_size=total_size,
                storage_efficiency=storage_efficiency,
                precomputation_rate=0.0,  # Will be calculated by precomputation manager
                eviction_rate=self.cache_stats['evictions'] / total_accesses if total_accesses > 0 else 0,
                last_updated=datetime.now()
            )
            
        except Exception as e:
            logger.error("Failed to calculate metrics: %s", e)
            return CacheMetrics(0, 0, 0, 0, 0, 0, 0, datetime.now())
    
    def clear_expired(self):
        """Clear expired entries from all cache levels"""
        expired_count = 0
        
        try:
            with self.lock:
                for level in [1, 2, 3]:
                    cache = self.cache_levels[level]
                    expired_keys = [key for key, entry in cache.items() if self._is_expired(entry)]
                    
                    for key in expired_keys:
                        del cache[key]
                        expired_count += 1
                
                # Clear from persistent storage
                with self.db_lock:
                    cursor = self.db_connection.cursor()
                    cursor.execute("""
                        DELETE FROM cache_entries 
                        WHERE ttl IS NOT NULL AND 
                        datetime(timestamp, '+' || ttl || ' seconds') < datetime('now')
                    """)
                    expired_count += cursor.rowcount
                    self.db_connection.commit()
            
            logger.info("Cleared %d expired entries", expired_count)
            return expired_count
            
        except Exception as e:
            logger.error("Failed to clear expired entries: %s", e)
            return 0
    
    def optimize_cache(self) -> Dict[str, Any]:
        """Perform cache optimization and return recommendations"""
        try:
            recommendations = []
            metrics = self.get_metrics()
            
            # Analyze hit rate
            if metrics.hit_rate < 0.7:
                recommendations.append({
                    'type': 'hit_rate_improvement',
                    'severity': 'high',
                    'description': f'Cache hit rate is low ({metrics.hit_rate:.2%})',
                    'recommendations': [
                        'Increase cache size',
                        'Improve precomputation strategies',
                        'Analyze access patterns for better caching'
                    ]
                })
            
            # Analyze response time
            if metrics.avg_response_time > 0.1:  # 100ms
                recommendations.append({
                    'type': 'response_time_optimization',
                    'severity': 'medium',
                    'description': f'Average response time is high ({metrics.avg_response_time:.3f}s)',
                    'recommendations': [
                        'Optimize compression settings',
                        'Increase hot cache size',
                        'Review eviction policies'
                    ]
                })
            
            # Analyze storage efficiency
            if metrics.storage_efficiency < 0.7:
                recommendations.append({
                    'type': 'storage_efficiency',
                    'severity': 'low',
                    'description': f'Storage efficiency is low ({metrics.storage_efficiency:.2%})',
                    'recommendations': [
                        'Increase compression threshold',
                        'Review compression algorithms',
                        'Clean up unused entries'
                    ]
                })
            
            # Perform optimization actions
            optimization_results = {
                'recommendations': recommendations,
                'metrics_before': asdict(metrics),
                'actions_performed': []
            }
            
            # Clear expired entries
            expired_cleared = self.clear_expired()
            if expired_cleared > 0:
                optimization_results['actions_performed'].append(f'Cleared {expired_cleared} expired entries')
            
            # Rebalance cache levels if needed
            rebalanced = self._rebalance_cache_levels()
            if rebalanced:
                optimization_results['actions_performed'].append('Rebalanced cache levels')
            
            return optimization_results
            
        except Exception as e:
            logger.error("Cache optimization failed: %s", e)
            return {'error': str(e)}
    
    def _rebalance_cache_levels(self) -> bool:
        """Rebalance entries across cache levels based on access patterns"""
        try:
            rebalanced = False
            now = datetime.now()
            
            # Promote frequently accessed items from lower levels
            for level in [3, 2]:
                cache = self.cache_levels[level]
                promotion_candidates = []
                
                for key, entry in cache.items():
                    # Calculate promotion score
                    if self._should_promote(entry):
                        promotion_candidates.append((key, entry))
                
                # Promote top candidates
                for key, entry in promotion_candidates[:10]:  # Limit promotions
                    self._promote_entry(key, entry)
                    rebalanced = True
            
            # Demote infrequently accessed items from higher levels
            for level in [1, 2]:
                cache = self.cache_levels[level]
                demotion_candidates = []
                
                for key, entry in cache.items():
                    # Demote if not accessed recently and low access count
                    age_hours = (now - entry.last_accessed).total_seconds() / 3600
                    if age_hours > 24 and entry.access_count < 3:
                        demotion_candidates.append((key, entry))
                
                # Demote candidates
                for key, entry in demotion_candidates[:5]:  # Limit demotions
                    self._demote_entry(key, entry)
                    rebalanced = True
            
            return rebalanced
            
        except Exception as e:
            logger.error("Cache rebalancing failed: %s", e)
            return False

class PrecomputationManager:
    """
    Advanced precomputation manager for common AI operations
    with intelligent scheduling and optimization.
    """
    
    def __init__(self, config: Dict[str, Any], cache_manager: IntelligentCacheManager):
        self.config = config
        self.cache_manager = cache_manager
        self.precomputation_queue = []
        self.scheduled_tasks = {}
        self.active_tasks = {}
        self.completion_stats = defaultdict(int)
        self.lock = threading.RLock()
        self.executor = ThreadPoolExecutor(max_workers=config.get('precompute_workers', 2))
        self.running = False
        self.scheduler_thread = None
        
        # Precomputation strategies
        self.strategies = {
            'popular_requests': self._strategy_popular_requests,
            'time_based': self._strategy_time_based,
            'pattern_based': self._strategy_pattern_based,
            'cost_based': self._strategy_cost_based,
            'predictive': self._strategy_predictive
        }
        
        logger.info("PrecomputationManager initialized")
    
    def start(self):
        """Start precomputation scheduler"""
        if not self.running:
            self.running = True
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.scheduler_thread.start()
            logger.info("Precomputation scheduler started")
    
    def stop(self):
        """Stop precomputation scheduler"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        logger.info("Precomputation scheduler stopped")
    
    def schedule_precomputation(self, request: PrecomputationRequest) -> str:
        """Schedule precomputation request"""
        try:
            with self.lock:
                task_id = f"precomp_{int(time.time())}_{len(self.precomputation_queue)}"
                
                task = {
                    'id': task_id,
                    'request': request,
                    'created_at': datetime.now(),
                    'status': 'scheduled'
                }
                
                if request.schedule_type == 'immediate':
                    # Execute immediately
                    future = self.executor.submit(self._execute_precomputation, task)
                    self.active_tasks[task_id] = future
                else:
                    # Add to queue
                    self.precomputation_queue.append(task)
                    self.precomputation_queue.sort(key=lambda x: x['request'].priority, reverse=True)
                
                logger.info("Scheduled precomputation task: %s", task_id)
                return task_id
                
        except Exception as e:
            logger.error("Failed to schedule precomputation: %s", e)
            return ""
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                self._process_scheduled_tasks()
                self._apply_precomputation_strategies()
                self._cleanup_completed_tasks()
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error("Scheduler loop error: %s", e)
                time.sleep(30)
    
    def _process_scheduled_tasks(self):
        """Process scheduled precomputation tasks"""
        now = datetime.now()
        
        with self.lock:
            ready_tasks = []
            remaining_tasks = []
            
            for task in self.precomputation_queue:
                request = task['request']
                
                if request.schedule_type == 'scheduled':
                    if request.schedule_time and now >= request.schedule_time:
                        ready_tasks.append(task)
                    else:
                        remaining_tasks.append(task)
                elif request.schedule_type == 'periodic':
                    # Check if it's time for periodic execution
                    if self._should_execute_periodic(task):
                        ready_tasks.append(task)
                        remaining_tasks.append(task)  # Keep for next cycle
                    else:
                        remaining_tasks.append(task)
                else:
                    remaining_tasks.append(task)
            
            self.precomputation_queue = remaining_tasks
            
            # Execute ready tasks
            for task in ready_tasks:
                if len(self.active_tasks) < self.config.get('max_concurrent_precompute', 5):
                    future = self.executor.submit(self._execute_precomputation, task)
                    self.active_tasks[task['id']] = future
    
    def _should_execute_periodic(self, task: Dict[str, Any]) -> bool:
        """Check if periodic task should be executed"""
        # Simple implementation - execute every hour
        last_execution = task.get('last_execution', datetime.min)
        return (datetime.now() - last_execution).total_seconds() > 3600
    
    def _execute_precomputation(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute precomputation task"""
        task_id = task['id']
        request = task['request']
        
        try:
            logger.info("Executing precomputation task: %s", task_id)
            start_time = time.time()
            
            # Generate cache key
            cache_key = self.cache_manager.generate_cache_key(
                request.operation_type,
                request.parameters
            )
            
            # Check if already cached
            existing = self.cache_manager.get(cache_key)
            if existing:
                logger.info("Precomputation result already cached: %s", task_id)
                self.completion_stats['already_cached'] += 1
                return {'status': 'already_cached', 'cache_key': cache_key}
            
            # Simulate AI operation (replace with actual AI operation calls)
            result = self._simulate_ai_operation(request.operation_type, request.parameters)
            
            # Store result in cache
            computation_time = time.time() - start_time
            metadata = {
                'computation_time': computation_time,
                'precomputed': True,
                'priority': request.priority,
                'tags': request.tags,
                'ttl': (request.expiry_time - datetime.now()).total_seconds() if request.expiry_time else None
            }
            
            success = self.cache_manager.put(cache_key, result, metadata)
            
            if success:
                self.completion_stats['completed'] += 1
                logger.info("Precomputation completed: %s (%.3fs)", task_id, computation_time)
                return {
                    'status': 'completed',
                    'cache_key': cache_key,
                    'computation_time': computation_time,
                    'result_size': len(str(result))
                }
            else:
                self.completion_stats['failed'] += 1
                return {'status': 'cache_failed', 'cache_key': cache_key}
                
        except Exception as e:
            logger.error("Precomputation failed: %s - %s", task_id, e)
            self.completion_stats['errors'] += 1
            return {'status': 'error', 'error': str(e)}
        finally:
            # Update task execution time
            task['last_execution'] = datetime.now()
    
    def _simulate_ai_operation(self, operation_type: str, parameters: Dict[str, Any]) -> Any:
        """Simulate AI operation for precomputation (replace with actual implementations)"""
        # This would be replaced with actual AI operation calls
        operation_simulators = {
            'viral_prediction': lambda: {'viral_score': 0.75, 'factors': ['timing', 'content', 'audience']},
            'content_moderation': lambda: {'safe': True, 'categories': {'nsfw': 0.1, 'violence': 0.05}},
            'pattern_recognition': lambda: {'patterns': [{'type': 'trend', 'confidence': 0.8}]},
            'video_analysis': lambda: {'segments': [{'start': 0, 'end': 30, 'score': 0.9}]},
            'audio_analysis': lambda: {'features': {'tempo': 120, 'key': 'C major'}},
            'ml_inference': lambda: {'prediction': [0.8, 0.15, 0.05], 'confidence': 0.85}
        }
        
        simulator = operation_simulators.get(operation_type, lambda: {'result': 'unknown'})
        
        # Simulate computation time
        time.sleep(0.1 + (hash(str(parameters)) % 100) / 1000)
        
        return simulator()
    
    def _cleanup_completed_tasks(self):
        """Clean up completed precomputation tasks"""
        with self.lock:
            completed_tasks = []
            
            for task_id, future in self.active_tasks.items():
                if future.done():
                    completed_tasks.append(task_id)
            
            for task_id in completed_tasks:
                future = self.active_tasks.pop(task_id)
                try:
                    result = future.result()
                    logger.debug("Task %s completed with result: %s", task_id, result)
                except Exception as e:
                    logger.error("Task %s failed: %s", task_id, e)
    
    def _apply_precomputation_strategies(self):
        """Apply precomputation strategies to identify new tasks"""
        try:
            for strategy_name, strategy_func in self.strategies.items():
                if self.config.get(f'enable_{strategy_name}', True):
                    new_requests = strategy_func()
                    
                    for request in new_requests:
                        self.schedule_precomputation(request)
                        
        except Exception as e:
            logger.error("Strategy application failed: %s", e)
    
    def _strategy_popular_requests(self) -> List[PrecomputationRequest]:
        """Strategy: Precompute popular/frequent requests"""
        # Analyze access patterns to identify popular operations
        requests = []
        
        try:
            # Get popular cache keys from access patterns
            key_frequency = defaultdict(int)
            
            for key, patterns in self.cache_manager.access_patterns.items():
                recent_accesses = [p for p in patterns if (datetime.now() - p['timestamp']).total_seconds() < 3600]
                key_frequency[key] = len(recent_accesses)
            
            # Create precomputation requests for top keys
            top_keys = sorted(key_frequency.items(), key=lambda x: x[1], reverse=True)[:5]
            
            for cache_key, frequency in top_keys:
                if frequency > 3:  # Minimum threshold
                    operation_type = cache_key.split(':')[0] if ':' in cache_key else 'unknown'
                    
                    # Generate similar requests with variations
                    request = PrecomputationRequest(
                        operation_type=operation_type,
                        parameters={'variant': 'popular', 'base_key': cache_key},
                        priority=5 + min(5, frequency),
                        schedule_type='scheduled',
                        schedule_time=datetime.now() + timedelta(minutes=30),
                        expiry_time=datetime.now() + timedelta(hours=24),
                        tags=['popular', 'auto-generated'],
                        cache_level=2
                    )
                    requests.append(request)
            
        except Exception as e:
            logger.error("Popular requests strategy failed: %s", e)
        
        return requests
    
    def _strategy_time_based(self) -> List[PrecomputationRequest]:
        """Strategy: Precompute based on time patterns"""
        requests = []
        current_hour = datetime.now().hour
        
        # Peak hours precomputation
        if current_hour in [9, 12, 15, 18]:  # Business hours
            request = PrecomputationRequest(
                operation_type='viral_prediction',
                parameters={'context': 'peak_hours', 'hour': current_hour},
                priority=7,
                schedule_type='immediate',
                schedule_time=None,
                expiry_time=datetime.now() + timedelta(hours=4),
                tags=['time-based', 'peak-hours'],
                cache_level=1
            )
            requests.append(request)
        
        return requests
    
    def _strategy_pattern_based(self) -> List[PrecomputationRequest]:
        """Strategy: Precompute based on detected patterns"""
        # Analyze patterns in cache access and create predictive requests
        return []  # Placeholder for pattern analysis
    
    def _strategy_cost_based(self) -> List[PrecomputationRequest]:
        """Strategy: Precompute expensive operations during low-load periods"""
        # Identify expensive operations and schedule during off-peak
        return []  # Placeholder for cost analysis
    
    def _strategy_predictive(self) -> List[PrecomputationRequest]:
        """Strategy: Use ML to predict future requests"""
        # Use machine learning to predict likely future requests
        return []  # Placeholder for ML predictions
    
    def get_precomputation_stats(self) -> Dict[str, Any]:
        """Get precomputation statistics"""
        with self.lock:
            total_completed = sum(self.completion_stats.values())
            
            return {
                'total_completed': total_completed,
                'completion_stats': dict(self.completion_stats),
                'active_tasks': len(self.active_tasks),
                'queued_tasks': len(self.precomputation_queue),
                'completion_rate': self.completion_stats['completed'] / total_completed if total_completed > 0 else 0,
                'strategies_enabled': [name for name in self.strategies.keys() if self.config.get(f'enable_{name}', True)]
            }

class CacheAnalytics:
    """
    Advanced analytics and optimization recommendations for cache performance.
    """
    
    def __init__(self, cache_manager: IntelligentCacheManager, precompute_manager: PrecomputationManager):
        self.cache_manager = cache_manager
        self.precompute_manager = precompute_manager
        self.analytics_history = []
        self.recommendations_history = []
        
    def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        try:
            metrics = self.cache_manager.get_metrics()
            precompute_stats = self.precompute_manager.get_precomputation_stats()
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'executive_summary': self._generate_executive_summary(metrics, precompute_stats),
                'performance_metrics': asdict(metrics),
                'precomputation_metrics': precompute_stats,
                'cache_level_analysis': self._analyze_cache_levels(),
                'access_pattern_analysis': self._analyze_access_patterns(),
                'optimization_opportunities': self._identify_optimization_opportunities(metrics),
                'recommendations': self._generate_recommendations(metrics, precompute_stats),
                'trend_analysis': self._analyze_trends(),
                'cost_analysis': self._analyze_costs()
            }
            
            self.analytics_history.append(report)
            
            # Keep only last 24 hours of history
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.analytics_history = [
                r for r in self.analytics_history 
                if datetime.fromisoformat(r['timestamp']) > cutoff_time
            ]
            
            return report
            
        except Exception as e:
            logger.error("Failed to generate performance report: %s", e)
            return {'error': str(e), 'timestamp': datetime.now().isoformat()}
    
    def _generate_executive_summary(self, metrics: CacheMetrics, precompute_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary of cache performance"""
        # Performance grade
        performance_score = (
            metrics.hit_rate * 0.4 +
            (1 - min(metrics.avg_response_time, 1.0)) * 0.3 +
            metrics.storage_efficiency * 0.2 +
            (precompute_stats.get('completion_rate', 0)) * 0.1
        )
        
        grade_map = {
            (0.9, 1.0): 'A+',
            (0.8, 0.9): 'A',
            (0.7, 0.8): 'B+',
            (0.6, 0.7): 'B',
            (0.5, 0.6): 'C+',
            (0.4, 0.5): 'C',
            (0.0, 0.4): 'D'
        }
        
        performance_grade = 'D'
        for (min_score, max_score), grade in grade_map.items():
            if min_score <= performance_score < max_score:
                performance_grade = grade
                break
        
        return {
            'performance_grade': performance_grade,
            'performance_score': performance_score,
            'key_metrics': {
                'hit_rate': f"{metrics.hit_rate:.1%}",
                'avg_response_time': f"{metrics.avg_response_time*1000:.1f}ms",
                'cache_size': metrics.cache_size,
                'storage_efficiency': f"{metrics.storage_efficiency:.1%}"
            },
            'health_status': 'excellent' if performance_score > 0.8 else 'good' if performance_score > 0.6 else 'needs_attention',
            'top_recommendations': self._get_top_recommendations(metrics, precompute_stats)
        }
    
    def _analyze_cache_levels(self) -> Dict[str, Any]:
        """Analyze performance of different cache levels"""
        level_analysis = {}
        
        for level in [1, 2, 3, 4]:
            if level < 4:
                cache = self.cache_manager.cache_levels[level]
                total_entries = len(cache)
                
                if total_entries > 0:
                    avg_access_count = statistics.mean([entry.access_count for entry in cache.values()])
                    avg_age = statistics.mean([
                        (datetime.now() - entry.timestamp).total_seconds() / 3600 
                        for entry in cache.values()
                    ])
                    
                    level_analysis[f'level_{level}'] = {
                        'total_entries': total_entries,
                        'avg_access_count': avg_access_count,
                        'avg_age_hours': avg_age,
                        'utilization': total_entries / getattr(self.cache_manager, f'max_size_l{level}', 1000)
                    }
        
        return level_analysis
    
    def _analyze_access_patterns(self) -> Dict[str, Any]:
        """Analyze cache access patterns"""
        patterns = {
            'most_accessed_operations': defaultdict(int),
            'peak_hours': defaultdict(int),
            'average_response_times': defaultdict(list)
        }
        
        for key, accesses in self.cache_manager.access_patterns.items():
            operation_type = key.split(':')[0] if ':' in key else 'unknown'
            patterns['most_accessed_operations'][operation_type] += len(accesses)
            
            for access in accesses:
                hour = access['timestamp'].hour
                patterns['peak_hours'][hour] += 1
                patterns['average_response_times'][operation_type].append(access['response_time'])
        
        # Calculate averages
        for op_type, times in patterns['average_response_times'].items():
            patterns['average_response_times'][op_type] = statistics.mean(times) if times else 0
        
        return {
            'most_accessed_operations': dict(sorted(patterns['most_accessed_operations'].items(), key=lambda x: x[1], reverse=True)[:10]),
            'peak_hours': dict(sorted(patterns['peak_hours'].items(), key=lambda x: x[1], reverse=True)[:5]),
            'average_response_times': dict(patterns['average_response_times'])
        }
    
    def _identify_optimization_opportunities(self, metrics: CacheMetrics) -> List[Dict[str, Any]]:
        """Identify specific optimization opportunities"""
        opportunities = []
        
        # Hit rate optimization
        if metrics.hit_rate < 0.8:
            opportunities.append({
                'type': 'hit_rate',
                'current_value': metrics.hit_rate,
                'target_value': 0.85,
                'potential_improvement': '15-25% faster response times',
                'actions': ['Increase cache size', 'Improve precomputation', 'Optimize eviction policy']
            })
        
        # Response time optimization
        if metrics.avg_response_time > 0.05:  # 50ms
            opportunities.append({
                'type': 'response_time',
                'current_value': metrics.avg_response_time,
                'target_value': 0.03,
                'potential_improvement': '40-60% faster responses',
                'actions': ['Optimize compression', 'Increase hot cache', 'Improve data locality']
            })
        
        # Storage efficiency
        if metrics.storage_efficiency < 0.75:
            opportunities.append({
                'type': 'storage_efficiency',
                'current_value': metrics.storage_efficiency,
                'target_value': 0.85,
                'potential_improvement': '20-30% storage savings',
                'actions': ['Adjust compression settings', 'Clean unused data', 'Optimize data structures']
            })
        
        return opportunities
    
    def _generate_recommendations(self, metrics: CacheMetrics, precompute_stats: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # High priority recommendations
        if metrics.hit_rate < 0.7:
            recommendations.append({
                'priority': 'high',
                'category': 'performance',
                'title': 'Improve Cache Hit Rate',
                'description': f'Current hit rate of {metrics.hit_rate:.1%} is below optimal threshold',
                'impact': 'high',
                'effort': 'medium',
                'actions': [
                    'Increase L1 cache size by 50%',
                    'Enable predictive precomputation',
                    'Analyze access patterns for optimization'
                ]
            })
        
        # Medium priority recommendations
        if metrics.avg_response_time > 0.1:
            recommendations.append({
                'priority': 'medium',
                'category': 'performance',
                'title': 'Optimize Response Time',
                'description': f'Average response time of {metrics.avg_response_time*1000:.1f}ms can be improved',
                'impact': 'medium',
                'effort': 'low',
                'actions': [
                    'Adjust compression threshold',
                    'Optimize cache level promotion logic',
                    'Enable parallel cache operations'
                ]
            })
        
        # Precomputation recommendations
        completion_rate = precompute_stats.get('completion_rate', 0)
        if completion_rate < 0.8:
            recommendations.append({
                'priority': 'medium',
                'category': 'precomputation',
                'title': 'Improve Precomputation Success Rate',
                'description': f'Precomputation completion rate of {completion_rate:.1%} should be improved',
                'impact': 'medium',
                'effort': 'medium',
                'actions': [
                    'Review failed precomputation tasks',
                    'Optimize precomputation scheduling',
                    'Increase resource allocation'
                ]
            })
        
        return recommendations
    
    def _get_top_recommendations(self, metrics: CacheMetrics, precompute_stats: Dict[str, Any]) -> List[str]:
        """Get top 3 recommendations for executive summary"""
        all_recommendations = self._generate_recommendations(metrics, precompute_stats)
        
        # Sort by priority and impact
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        impact_order = {'high': 3, 'medium': 2, 'low': 1}
        
        sorted_recommendations = sorted(
            all_recommendations,
            key=lambda x: (priority_order.get(x['priority'], 0), impact_order.get(x['impact'], 0)),
            reverse=True
        )
        
        return [rec['title'] for rec in sorted_recommendations[:3]]
    
    def _analyze_trends(self) -> Dict[str, Any]:
        """Analyze performance trends over time"""
        if len(self.analytics_history) < 2:
            return {'message': 'Insufficient data for trend analysis'}
        
        # Compare current vs previous metrics
        current = self.analytics_history[-1]['performance_metrics']
        previous = self.analytics_history[-2]['performance_metrics']
        
        trends = {}
        for metric in ['hit_rate', 'avg_response_time', 'storage_efficiency']:
            current_value = current.get(metric, 0)
            previous_value = previous.get(metric, 0)
            
            if previous_value > 0:
                change_percent = ((current_value - previous_value) / previous_value) * 100
                trend = 'improving' if change_percent > 1 else 'declining' if change_percent < -1 else 'stable'
                trends[metric] = {
                    'trend': trend,
                    'change_percent': change_percent,
                    'current_value': current_value,
                    'previous_value': previous_value
                }
        
        return trends
    
    def _analyze_costs(self) -> Dict[str, Any]:
        """Analyze cache-related costs and savings"""
        metrics = self.cache_manager.get_metrics()
        
        # Estimate computation savings from cache hits
        total_accesses = self.cache_manager.cache_stats.get('hits', 0) + self.cache_manager.cache_stats.get('misses', 0)
        
        if total_accesses > 0:
            # Estimate average computation cost saved per hit (in compute time)
            avg_computation_time = 2.0  # Assume 2 seconds average for AI operations
            computation_saved = metrics.hit_rate * total_accesses * avg_computation_time
            
            # Estimate storage costs
            total_cache_size_mb = metrics.cache_size * 0.1  # Rough estimate
            storage_cost_per_mb = 0.001  # $0.001 per MB per hour
            storage_cost = total_cache_size_mb * storage_cost_per_mb
            
            return {
                'computation_time_saved_hours': computation_saved / 3600,
                'estimated_compute_cost_saved': computation_saved * 0.01,  # $0.01 per compute second
                'storage_cost_per_hour': storage_cost,
                'roi_ratio': (computation_saved * 0.01) / max(storage_cost, 0.001),
                'efficiency_score': metrics.hit_rate * metrics.storage_efficiency
            }
        
        return {'message': 'Insufficient data for cost analysis'}

class AIResultCacheSystem:
    """
    Main system orchestrating all cache components for AI result caching and precomputation.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or self._default_config()
        
        # Initialize components
        self.cache_manager = IntelligentCacheManager(self.config.get('cache', {}))
        self.precompute_manager = PrecomputationManager(
            self.config.get('precomputation', {}),
            self.cache_manager
        )
        self.analytics = CacheAnalytics(self.cache_manager, self.precompute_manager)
        
        # System state
        self.running = False
        self.background_thread = None
        self.health_status = 'initializing'
        
        logger.info("AIResultCacheSystem initialized")
    
    def _default_config(self) -> Dict[str, Any]:
        """Default system configuration"""
        return {
            'cache': {
                'max_size_l1': 1000,
                'max_size_l2': 5000,
                'max_size_l3': 20000,
                'compression_threshold': 1024,
                'eviction_strategy': 'intelligent_lru',
                'db_path': 'ai_result_cache.db',
                'max_workers': 4
            },
            'precomputation': {
                'precompute_workers': 2,
                'max_concurrent_precompute': 5,
                'enable_popular_requests': True,
                'enable_time_based': True,
                'enable_pattern_based': False,
                'enable_cost_based': False,
                'enable_predictive': False
            },
            'system': {
                'health_check_interval': 300,  # 5 minutes
                'optimization_interval': 3600,  # 1 hour
                'analytics_interval': 1800  # 30 minutes
            }
        }
    
    def start(self):
        """Start the AI result cache system"""
        try:
            if not self.running:
                self.running = True
                
                # Start precomputation manager
                self.precompute_manager.start()
                
                # Start background monitoring
                self.background_thread = threading.Thread(target=self._background_loop, daemon=True)
                self.background_thread.start()
                
                self.health_status = 'running'
                logger.info("AI Result Cache System started successfully")
                return True
                
        except Exception as e:
            logger.error("Failed to start AI Result Cache System: %s", e)
            self.health_status = 'error'
            return False
    
    def stop(self):
        """Stop the AI result cache system"""
        try:
            self.running = False
            
            # Stop precomputation manager
            self.precompute_manager.stop()
            
            # Wait for background thread
            if self.background_thread:
                self.background_thread.join(timeout=10)
            
            self.health_status = 'stopped'
            logger.info("AI Result Cache System stopped")
            
        except Exception as e:
            logger.error("Error stopping AI Result Cache System: %s", e)
    
    def _background_loop(self):
        """Background monitoring and optimization loop"""
        last_health_check = 0
        last_optimization = 0
        last_analytics = 0
        
        while self.running:
            try:
                current_time = time.time()
                
                # Health check
                if current_time - last_health_check > self.config['system']['health_check_interval']:
                    self._perform_health_check()
                    last_health_check = current_time
                
                # Optimization
                if current_time - last_optimization > self.config['system']['optimization_interval']:
                    self.cache_manager.optimize_cache()
                    last_optimization = current_time
                
                # Analytics
                if current_time - last_analytics > self.config['system']['analytics_interval']:
                    self.analytics.generate_performance_report()
                    last_analytics = current_time
                
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error("Background loop error: %s", e)
                time.sleep(30)
    
    def _perform_health_check(self):
        """Perform system health check"""
        try:
            metrics = self.cache_manager.get_metrics()
            precompute_stats = self.precompute_manager.get_precomputation_stats()
            
            # Check health indicators
            health_issues = []
            
            if metrics.hit_rate < 0.5:
                health_issues.append('Low cache hit rate')
            
            if metrics.avg_response_time > 0.5:
                health_issues.append('High response time')
            
            if precompute_stats.get('completion_rate', 1.0) < 0.7:
                health_issues.append('Low precomputation success rate')
            
            # Update health status
            if not health_issues:
                self.health_status = 'healthy'
            elif len(health_issues) == 1:
                self.health_status = 'warning'
            else:
                self.health_status = 'critical'
            
            logger.info("Health check completed - Status: %s", self.health_status)
            
        except Exception as e:
            logger.error("Health check failed: %s", e)
            self.health_status = 'error'
    
    def cache_ai_result(self, operation_type: str, parameters: Dict[str, Any], result: Any, metadata: Dict[str, Any] = None) -> bool:
        """Cache an AI operation result"""
        try:
            cache_key = self.cache_manager.generate_cache_key(operation_type, parameters)
            return self.cache_manager.put(cache_key, result, metadata or {})
        except Exception as e:
            logger.error("Failed to cache AI result: %s", e)
            return False
    
    def get_cached_result(self, operation_type: str, parameters: Dict[str, Any]) -> Optional[Any]:
        """Retrieve cached AI operation result"""
        try:
            cache_key = self.cache_manager.generate_cache_key(operation_type, parameters)
            result = self.cache_manager.get(cache_key)
            return result[0] if result else None
        except Exception as e:
            logger.error("Failed to get cached result: %s", e)
            return None
    
    def schedule_precomputation(self, operation_type: str, parameters: Dict[str, Any], priority: int = 5, schedule_type: str = 'immediate') -> str:
        """Schedule precomputation of AI operation"""
        try:
            request = PrecomputationRequest(
                operation_type=operation_type,
                parameters=parameters,
                priority=priority,
                schedule_type=schedule_type,
                schedule_time=datetime.now() if schedule_type == 'immediate' else None,
                expiry_time=datetime.now() + timedelta(hours=24),
                tags=['api-requested'],
                cache_level=2
            )
            return self.precompute_manager.schedule_precomputation(request)
        except Exception as e:
            logger.error("Failed to schedule precomputation: %s", e)
            return ""
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        try:
            metrics = self.cache_manager.get_metrics()
            precompute_stats = self.precompute_manager.get_precomputation_stats()
            
            return {
                'status': self.health_status,
                'running': self.running,
                'cache_metrics': asdict(metrics),
                'precomputation_stats': precompute_stats,
                'system_info': {
                    'memory_usage': psutil.Process().memory_info().rss / 1024 / 1024,  # MB
                    'cpu_usage': psutil.Process().cpu_percent(),
                    'cache_levels': {
                        level: len(cache) for level, cache in self.cache_manager.cache_levels.items()
                        if isinstance(cache, dict)
                    }
                }
            }
        except Exception as e:
            logger.error("Failed to get system status: %s", e)
            return {'status': 'error', 'error': str(e)}
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get detailed performance report"""
        return self.analytics.generate_performance_report()
    
    def optimize_system(self) -> Dict[str, Any]:
        """Perform system optimization"""
        try:
            cache_optimization = self.cache_manager.optimize_cache()
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cache_optimization': cache_optimization,
                'system_status': self.get_system_status(),
                'recommendations': self.analytics._generate_recommendations(
                    self.cache_manager.get_metrics(),
                    self.precompute_manager.get_precomputation_stats()
                )
            }
        except Exception as e:
            logger.error("System optimization failed: %s", e)
            return {'error': str(e)}

# Example usage and testing
if __name__ == "__main__":
    # Initialize system
    config = {
        'cache': {
            'max_size_l1': 500,
            'max_size_l2': 2000,
            'max_size_l3': 10000,
            'compression_threshold': 512
        },
        'precomputation': {
            'precompute_workers': 2,
            'enable_popular_requests': True,
            'enable_time_based': True
        }
    }
    
    system = AIResultCacheSystem(config)
    
    try:
        # Start system
        system.start()
        
        # Test caching
        test_result = {'prediction': 0.85, 'confidence': 0.9}
        success = system.cache_ai_result(
            'viral_prediction',
            {'video_id': 'test123', 'platform': 'tiktok'},
            test_result,
            {'computation_time': 1.5, 'priority': 8}
        )
        
        print(f"Cache storage success: {success}")
        
        # Test retrieval
        cached_result = system.get_cached_result(
            'viral_prediction',
            {'video_id': 'test123', 'platform': 'tiktok'}
        )
        
        print(f"Retrieved result: {cached_result}")
        
        # Test precomputation scheduling
        task_id = system.schedule_precomputation(
            'content_moderation',
            {'video_id': 'test456'},
            priority=7
        )
        
        print(f"Scheduled precomputation: {task_id}")
        
        # Get system status
        time.sleep(2)  # Allow some processing
        status = system.get_system_status()
        print(f"System status: {status['status']}")
        print(f"Cache hit rate: {status['cache_metrics']['hit_rate']:.2%}")
        
        # Generate performance report
        report = system.get_performance_report()
        print(f"Performance grade: {report['executive_summary']['performance_grade']}")
        
    finally:
        system.stop()