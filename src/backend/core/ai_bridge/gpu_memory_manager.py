"""
GPU Memory Management System for Auriel AI
Advanced GPU memory optimization, allocation strategies, and memory pool management

Phase 15.4.4: GPU Memory Management and Optimization
- Design GPU memory management and optimization
- Implement memory pool strategies and garbage collection
- Create memory fragmentation prevention and optimization
- Build memory usage analytics and optimization recommendations
"""

import asyncio
import json
import logging
import sqlite3
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Set
import gc
import weakref

# GPU memory monitoring imports (with fallbacks)
try:
    import pynvml
    NVML_AVAILABLE = True
    try:
        pynvml.nvmlInit()
    except:
        NVML_AVAILABLE = False
except ImportError:
    NVML_AVAILABLE = False


class MemoryPoolType(Enum):
    """Memory pool types"""
    MODEL_CACHE = "model_cache"
    INFERENCE_BUFFER = "inference_buffer" 
    TRAINING_BUFFER = "training_buffer"
    TEMPORARY = "temporary"
    PERSISTENT = "persistent"
    SHARED = "shared"


class MemoryAllocationStrategy(Enum):
    """Memory allocation strategies"""
    FIRST_FIT = "first_fit"
    BEST_FIT = "best_fit"
    WORST_FIT = "worst_fit"
    BUDDY_SYSTEM = "buddy_system"
    SLAB_ALLOCATOR = "slab_allocator"
    POOL_ALLOCATOR = "pool_allocator"


class MemoryGCPolicy(Enum):
    """Memory garbage collection policies"""
    AGGRESSIVE = "aggressive"
    BALANCED = "balanced"
    CONSERVATIVE = "conservative"
    ON_DEMAND = "on_demand"
    PREDICTIVE = "predictive"


@dataclass
class MemoryBlock:
    """Memory block representation"""
    block_id: str
    device_id: str
    start_address: int
    size_bytes: int
    allocated: bool
    pool_type: MemoryPoolType
    allocation_time: datetime
    last_accessed: datetime
    reference_count: int
    fragmentation_score: float
    owner: str
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['pool_type'] = self.pool_type.value
        data['allocation_time'] = self.allocation_time.isoformat()
        data['last_accessed'] = self.last_accessed.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MemoryBlock':
        """Create from dictionary"""
        data['pool_type'] = MemoryPoolType(data['pool_type'])
        data['allocation_time'] = datetime.fromisoformat(data['allocation_time'])
        data['last_accessed'] = datetime.fromisoformat(data['last_accessed'])
        return cls(**data)


@dataclass
class MemoryPool:
    """Memory pool representation"""
    pool_id: str
    device_id: str
    pool_type: MemoryPoolType
    total_size: int
    available_size: int
    allocated_blocks: int
    fragmentation_ratio: float
    allocation_strategy: MemoryAllocationStrategy
    gc_policy: MemoryGCPolicy
    created_at: datetime
    last_gc: Optional[datetime]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['pool_type'] = self.pool_type.value
        data['allocation_strategy'] = self.allocation_strategy.value
        data['gc_policy'] = self.gc_policy.value
        data['created_at'] = self.created_at.isoformat()
        data['last_gc'] = self.last_gc.isoformat() if self.last_gc else None
        return data


@dataclass
class MemoryOptimizationStrategy:
    """Memory optimization strategy"""
    strategy_id: str
    name: str
    description: str
    target_pools: List[MemoryPoolType]
    optimization_actions: List[str]
    expected_improvement: Dict[str, float]
    implementation_cost: float
    priority_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['target_pools'] = [pool.value for pool in self.target_pools]
        return data


class GPUMemoryManager:
    """GPU Memory Management System"""
    
    def __init__(self, db_path: str = "gpu_memory_manager.db"):
        self.db_path = db_path
        self.memory_pools: Dict[str, MemoryPool] = {}
        self.memory_blocks: Dict[str, MemoryBlock] = {}
        self.device_pools: Dict[str, List[str]] = defaultdict(list)  # device_id -> pool_ids
        self.allocation_history: deque = deque(maxlen=10000)
        self.lock = threading.RLock()
        self.monitoring_active = False
        
        # Configuration
        self.config = {
            'monitoring_interval': 30,  # seconds
            'gc_interval': 120,  # seconds
            'fragmentation_threshold': 0.3,  # 30%
            'memory_pressure_threshold': 0.85,  # 85%
            'block_alignment': 256,  # bytes
            'min_block_size': 1024,  # bytes
            'max_fragmentation_ratio': 0.4,
            'gc_trigger_threshold': 0.8,
            'pool_sizes': {
                MemoryPoolType.MODEL_CACHE: 0.4,  # 40% of total memory
                MemoryPoolType.INFERENCE_BUFFER: 0.3,  # 30%
                MemoryPoolType.TRAINING_BUFFER: 0.2,  # 20%
                MemoryPoolType.TEMPORARY: 0.05,  # 5%
                MemoryPoolType.PERSISTENT: 0.03,  # 3%
                MemoryPoolType.SHARED: 0.02  # 2%
            }
        }
        
        self._init_database()
        self._initialize_memory_pools()
        self._start_monitoring()
        
        self.logger = logging.getLogger(__name__)
    
    def _init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS memory_pools (
                    pool_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    pool_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE TABLE IF NOT EXISTS memory_blocks (
                    block_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    pool_id TEXT NOT NULL,
                    block_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (pool_id) REFERENCES memory_pools (pool_id)
                );
                
                CREATE TABLE IF NOT EXISTS memory_metrics (
                    device_id TEXT NOT NULL,
                    pool_id TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    total_memory REAL,
                    used_memory REAL,
                    free_memory REAL,
                    fragmentation_ratio REAL,
                    allocation_count INTEGER,
                    gc_count INTEGER,
                    PRIMARY KEY (device_id, pool_id, timestamp)
                );
                
                CREATE TABLE IF NOT EXISTS memory_allocations (
                    allocation_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    pool_id TEXT NOT NULL,
                    block_id TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    allocated_at TIMESTAMP NOT NULL,
                    released_at TIMESTAMP,
                    duration_ms INTEGER,
                    owner TEXT NOT NULL
                );
                
                CREATE TABLE IF NOT EXISTS memory_optimizations (
                    optimization_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    strategy_data TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    applied_at TIMESTAMP,
                    results TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON memory_metrics(timestamp);
                CREATE INDEX IF NOT EXISTS idx_allocations_device ON memory_allocations(device_id);
                CREATE INDEX IF NOT EXISTS idx_blocks_pool ON memory_blocks(pool_id);
                CREATE INDEX IF NOT EXISTS idx_optimizations_device ON memory_optimizations(device_id);
            """)
    
    def _initialize_memory_pools(self):
        """Initialize memory pools for discovered GPUs"""
        # Discover GPU devices (simplified version)
        discovered_devices = self._discover_gpu_devices()
        
        for device_id, device_info in discovered_devices.items():
            total_memory = device_info.get('memory_total', 8192)  # MB
            self._create_device_memory_pools(device_id, total_memory * 1024 * 1024)  # Convert to bytes
    
    def _discover_gpu_devices(self) -> Dict[str, Dict[str, Any]]:
        """Discover GPU devices and their memory info"""
        devices = {}
        
        # NVIDIA GPUs
        if NVML_AVAILABLE:
            try:
                device_count = pynvml.nvmlDeviceGetCount()
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
                    memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    
                    devices[f"nvidia-{i}"] = {
                        'name': name,
                        'memory_total': memory_info.total // (1024 * 1024),  # MB
                        'memory_available': (memory_info.total - memory_info.used) // (1024 * 1024)
                    }
            except Exception as e:
                self.logger.warning(f"NVML device discovery failed: {e}")
        
        # Fallback virtual device
        if not devices:
            devices["virtual-0"] = {
                'name': 'Virtual GPU',
                'memory_total': 4096,  # 4GB
                'memory_available': 3072
            }
        
        return devices
    
    def _create_device_memory_pools(self, device_id: str, total_memory_bytes: int):
        """Create memory pools for a device"""
        with self.lock:
            for pool_type, ratio in self.config['pool_sizes'].items():
                pool_size = int(total_memory_bytes * ratio)
                pool_id = f"{device_id}_{pool_type.value}"
                
                # Determine allocation strategy based on pool type
                if pool_type == MemoryPoolType.MODEL_CACHE:
                    strategy = MemoryAllocationStrategy.SLAB_ALLOCATOR
                elif pool_type == MemoryPoolType.INFERENCE_BUFFER:
                    strategy = MemoryAllocationStrategy.POOL_ALLOCATOR
                elif pool_type == MemoryPoolType.TRAINING_BUFFER:
                    strategy = MemoryAllocationStrategy.BUDDY_SYSTEM
                else:
                    strategy = MemoryAllocationStrategy.BEST_FIT
                
                # Determine GC policy
                if pool_type in [MemoryPoolType.TEMPORARY, MemoryPoolType.SHARED]:
                    gc_policy = MemoryGCPolicy.AGGRESSIVE
                elif pool_type == MemoryPoolType.MODEL_CACHE:
                    gc_policy = MemoryGCPolicy.CONSERVATIVE
                else:
                    gc_policy = MemoryGCPolicy.BALANCED
                
                pool = MemoryPool(
                    pool_id=pool_id,
                    device_id=device_id,
                    pool_type=pool_type,
                    total_size=pool_size,
                    available_size=pool_size,
                    allocated_blocks=0,
                    fragmentation_ratio=0.0,
                    allocation_strategy=strategy,
                    gc_policy=gc_policy,
                    created_at=datetime.now(),
                    last_gc=None
                )
                
                self.memory_pools[pool_id] = pool
                self.device_pools[device_id].append(pool_id)
                self._store_pool(pool)
                
                self.logger.info(f"Created {pool_type.value} pool for {device_id}: {pool_size // (1024*1024)}MB")
    
    def _store_pool(self, pool: MemoryPool):
        """Store memory pool in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO memory_pools (pool_id, device_id, pool_data, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """, (pool.pool_id, pool.device_id, json.dumps(pool.to_dict())))
    
    def _store_block(self, block: MemoryBlock):
        """Store memory block in database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO memory_blocks (block_id, device_id, pool_id, block_data)
                VALUES (?, ?, ?, ?)
            """, (block.block_id, block.device_id, 
                 f"{block.device_id}_{block.pool_type.value}", 
                 json.dumps(block.to_dict())))
    
    def _store_allocation_record(self, device_id: str, pool_id: str, block_id: str,
                               size_bytes: int, owner: str, allocated_at: datetime,
                               released_at: Optional[datetime] = None):
        """Store allocation record"""
        allocation_id = f"{block_id}_{int(allocated_at.timestamp())}"
        duration_ms = None
        
        if released_at:
            duration_ms = int((released_at - allocated_at).total_seconds() * 1000)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO memory_allocations 
                (allocation_id, device_id, pool_id, block_id, size_bytes, 
                 allocated_at, released_at, duration_ms, owner)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (allocation_id, device_id, pool_id, block_id, size_bytes,
                 allocated_at.isoformat(), 
                 released_at.isoformat() if released_at else None,
                 duration_ms, owner))
    
    def _start_monitoring(self):
        """Start background monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            threading.Thread(target=self._monitoring_loop, daemon=True).start()
            threading.Thread(target=self._gc_loop, daemon=True).start()
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while self.monitoring_active:
            try:
                self._update_pool_metrics()
                self._detect_memory_pressure()
                self._analyze_fragmentation()
                time.sleep(self.config['monitoring_interval'])
            except Exception as e:
                self.logger.error(f"Memory monitoring error: {e}")
                time.sleep(60)
    
    def _gc_loop(self):
        """Background garbage collection loop"""
        while self.monitoring_active:
            try:
                self._perform_garbage_collection()
                time.sleep(self.config['gc_interval'])
            except Exception as e:
                self.logger.error(f"Memory GC error: {e}")
                time.sleep(120)
    
    def _update_pool_metrics(self):
        """Update memory pool metrics"""
        current_time = datetime.now()
        
        with self.lock:
            for pool_id, pool in self.memory_pools.items():
                # Calculate current metrics
                used_memory = pool.total_size - pool.available_size
                usage_ratio = used_memory / pool.total_size if pool.total_size > 0 else 0
                
                # Update fragmentation ratio
                pool.fragmentation_ratio = self._calculate_fragmentation_ratio(pool_id)
                
                # Store metrics
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute("""
                        INSERT INTO memory_metrics 
                        (device_id, pool_id, timestamp, total_memory, used_memory, 
                         free_memory, fragmentation_ratio, allocation_count, gc_count)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        pool.device_id, pool_id, current_time.isoformat(),
                        pool.total_size, used_memory, pool.available_size,
                        pool.fragmentation_ratio, pool.allocated_blocks, 0
                    ))
                
                self._store_pool(pool)
    
    def _calculate_fragmentation_ratio(self, pool_id: str) -> float:
        """Calculate memory fragmentation ratio for a pool"""
        pool_blocks = [block for block in self.memory_blocks.values() 
                      if f"{block.device_id}_{block.pool_type.value}" == pool_id]
        
        if not pool_blocks:
            return 0.0
        
        # Sort blocks by address
        pool_blocks.sort(key=lambda b: b.start_address)
        
        # Calculate fragmentation
        total_gaps = 0
        gap_count = 0
        
        for i in range(len(pool_blocks) - 1):
            current_end = pool_blocks[i].start_address + pool_blocks[i].size_bytes
            next_start = pool_blocks[i + 1].start_address
            
            if next_start > current_end:
                gap_size = next_start - current_end
                if gap_size < self.config['min_block_size']:  # Small unusable gap
                    total_gaps += gap_size
                    gap_count += 1
        
        if gap_count == 0:
            return 0.0
        
        pool = self.memory_pools[pool_id]
        return min(1.0, total_gaps / pool.total_size)
    
    def _detect_memory_pressure(self):
        """Detect memory pressure conditions"""
        for pool_id, pool in self.memory_pools.items():
            usage_ratio = (pool.total_size - pool.available_size) / pool.total_size
            
            if usage_ratio > self.config['memory_pressure_threshold']:
                self.logger.warning(f"Memory pressure detected in pool {pool_id}: {usage_ratio:.1%}")
                self._trigger_memory_optimization(pool_id, "memory_pressure")
            
            if pool.fragmentation_ratio > self.config['max_fragmentation_ratio']:
                self.logger.warning(f"High fragmentation in pool {pool_id}: {pool.fragmentation_ratio:.1%}")
                self._trigger_memory_optimization(pool_id, "fragmentation")
    
    def _analyze_fragmentation(self):
        """Analyze memory fragmentation patterns"""
        for pool_id, pool in self.memory_pools.items():
            if pool.fragmentation_ratio > self.config['fragmentation_threshold']:
                # Analyze fragmentation pattern
                fragmentation_analysis = self._analyze_pool_fragmentation(pool_id)
                
                if fragmentation_analysis['severe_fragmentation']:
                    self._schedule_defragmentation(pool_id)
    
    def _analyze_pool_fragmentation(self, pool_id: str) -> Dict[str, Any]:
        """Analyze fragmentation pattern for a specific pool"""
        pool_blocks = [block for block in self.memory_blocks.values() 
                      if f"{block.device_id}_{block.pool_type.value}" == pool_id]
        
        if not pool_blocks:
            return {'severe_fragmentation': False, 'gaps': [], 'largest_free_block': 0}
        
        # Sort blocks by address
        pool_blocks.sort(key=lambda b: b.start_address)
        
        gaps = []
        for i in range(len(pool_blocks) - 1):
            current_end = pool_blocks[i].start_address + pool_blocks[i].size_bytes
            next_start = pool_blocks[i + 1].start_address
            
            if next_start > current_end:
                gap_size = next_start - current_end
                gaps.append({
                    'start': current_end,
                    'size': gap_size,
                    'usable': gap_size >= self.config['min_block_size']
                })
        
        # Find largest free block
        largest_free_block = max([gap['size'] for gap in gaps if gap['usable']], default=0)
        
        # Determine if fragmentation is severe
        total_gap_size = sum(gap['size'] for gap in gaps)
        unusable_gap_size = sum(gap['size'] for gap in gaps if not gap['usable'])
        severe_fragmentation = (unusable_gap_size / total_gap_size > 0.5) if total_gap_size > 0 else False
        
        return {
            'severe_fragmentation': severe_fragmentation,
            'gaps': gaps,
            'largest_free_block': largest_free_block,
            'total_gap_size': total_gap_size,
            'unusable_gap_ratio': unusable_gap_size / total_gap_size if total_gap_size > 0 else 0
        }
    
    def _schedule_defragmentation(self, pool_id: str):
        """Schedule memory defragmentation for a pool"""
        self.logger.info(f"Scheduling defragmentation for pool {pool_id}")
        
        # Create optimization strategy
        strategy = MemoryOptimizationStrategy(
            strategy_id=f"defrag_{pool_id}_{int(time.time())}",
            name="Memory Defragmentation",
            description=f"Defragment memory pool {pool_id} to reduce fragmentation",
            target_pools=[self.memory_pools[pool_id].pool_type],
            optimization_actions=[
                "Compact allocated blocks",
                "Merge adjacent free blocks",
                "Relocate moveable allocations"
            ],
            expected_improvement={
                'fragmentation_reduction': 0.6,
                'largest_free_block_increase': 0.4,
                'allocation_success_rate': 0.2
            },
            implementation_cost=5.0,
            priority_score=8.0
        )
        
        self._store_optimization_strategy(strategy)
    
    def _store_optimization_strategy(self, strategy: MemoryOptimizationStrategy):
        """Store optimization strategy"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO memory_optimizations (optimization_id, device_id, strategy_data)
                VALUES (?, ?, ?)
            """, (strategy.strategy_id, 
                 next(iter(self.memory_pools)).split('_')[0],  # Extract device_id
                 json.dumps(strategy.to_dict())))
    
    def _trigger_memory_optimization(self, pool_id: str, reason: str):
        """Trigger memory optimization for a pool"""
        pool = self.memory_pools[pool_id]
        
        optimization_strategies = []
        
        if reason == "memory_pressure":
            # Aggressive garbage collection
            self._perform_aggressive_gc(pool_id)
            
            # Create memory pressure optimization strategy
            strategy = MemoryOptimizationStrategy(
                strategy_id=f"pressure_{pool_id}_{int(time.time())}",
                name="Memory Pressure Relief",
                description=f"Reduce memory pressure in pool {pool_id}",
                target_pools=[pool.pool_type],
                optimization_actions=[
                    "Aggressive garbage collection",
                    "Cache eviction for low-priority items",
                    "Memory compaction"
                ],
                expected_improvement={
                    'memory_usage_reduction': 0.2,
                    'available_memory_increase': 0.25
                },
                implementation_cost=3.0,
                priority_score=9.0
            )
            optimization_strategies.append(strategy)
        
        elif reason == "fragmentation":
            # Schedule defragmentation
            self._schedule_defragmentation(pool_id)
        
        for strategy in optimization_strategies:
            self._store_optimization_strategy(strategy)
    
    def _perform_garbage_collection(self):
        """Perform garbage collection on all pools"""
        with self.lock:
            for pool_id, pool in self.memory_pools.items():
                if self._should_perform_gc(pool):
                    self._perform_pool_gc(pool_id, pool.gc_policy)
    
    def _should_perform_gc(self, pool: MemoryPool) -> bool:
        """Determine if GC should be performed on a pool"""
        usage_ratio = (pool.total_size - pool.available_size) / pool.total_size
        
        if pool.gc_policy == MemoryGCPolicy.AGGRESSIVE:
            return usage_ratio > 0.5
        elif pool.gc_policy == MemoryGCPolicy.BALANCED:
            return usage_ratio > 0.7
        elif pool.gc_policy == MemoryGCPolicy.CONSERVATIVE:
            return usage_ratio > 0.85
        elif pool.gc_policy == MemoryGCPolicy.ON_DEMAND:
            return usage_ratio > self.config['gc_trigger_threshold']
        else:  # PREDICTIVE
            return self._predict_gc_need(pool)
    
    def _predict_gc_need(self, pool: MemoryPool) -> bool:
        """Predict if GC is needed based on allocation patterns"""
        # Simple prediction based on recent allocation trend
        recent_allocations = [
            alloc for alloc in self.allocation_history
            if alloc.get('pool_id') == pool.pool_id and
            alloc.get('timestamp', datetime.min) > datetime.now() - timedelta(minutes=30)
        ]
        
        if len(recent_allocations) < 5:
            return False  # Not enough data
        
        # If allocation rate is increasing and memory usage is above 60%
        allocation_rate = len(recent_allocations) / 30  # per minute
        usage_ratio = (pool.total_size - pool.available_size) / pool.total_size
        
        return allocation_rate > 2.0 and usage_ratio > 0.6
    
    def _perform_pool_gc(self, pool_id: str, gc_policy: MemoryGCPolicy):
        """Perform garbage collection on a specific pool"""
        pool = self.memory_pools[pool_id]
        gc_start_time = datetime.now()
        
        # Find candidates for garbage collection
        gc_candidates = []
        current_time = datetime.now()
        
        for block in self.memory_blocks.values():
            if (f"{block.device_id}_{block.pool_type.value}" == pool_id and 
                block.allocated and block.reference_count == 0):
                
                # Calculate age and last access time
                age_minutes = (current_time - block.allocation_time).total_seconds() / 60
                idle_minutes = (current_time - block.last_accessed).total_seconds() / 60
                
                # Score for GC (higher = better candidate)
                gc_score = age_minutes * 0.3 + idle_minutes * 0.7
                
                if gc_policy == MemoryGCPolicy.AGGRESSIVE:
                    if idle_minutes > 5:  # 5 minutes idle
                        gc_candidates.append((gc_score, block))
                elif gc_policy == MemoryGCPolicy.BALANCED:
                    if idle_minutes > 15:  # 15 minutes idle
                        gc_candidates.append((gc_score, block))
                elif gc_policy == MemoryGCPolicy.CONSERVATIVE:
                    if idle_minutes > 60:  # 1 hour idle
                        gc_candidates.append((gc_score, block))
        
        # Sort by GC score (highest first)
        gc_candidates.sort(key=lambda x: x[0], reverse=True)
        
        # Perform GC on candidates
        blocks_freed = 0
        memory_freed = 0
        
        for _, block in gc_candidates:
            if self._free_memory_block(block.block_id):
                blocks_freed += 1
                memory_freed += block.size_bytes
                
                # Stop if we've freed enough memory
                if pool.available_size / pool.total_size > 0.5:
                    break
        
        pool.last_gc = gc_start_time
        self._store_pool(pool)
        
        if blocks_freed > 0:
            self.logger.info(f"GC freed {blocks_freed} blocks ({memory_freed // (1024*1024)}MB) from pool {pool_id}")
    
    def _perform_aggressive_gc(self, pool_id: str):
        """Perform aggressive garbage collection"""
        pool = self.memory_pools[pool_id]
        original_gc_policy = pool.gc_policy
        
        # Temporarily set aggressive policy
        pool.gc_policy = MemoryGCPolicy.AGGRESSIVE
        self._perform_pool_gc(pool_id, MemoryGCPolicy.AGGRESSIVE)
        
        # Restore original policy
        pool.gc_policy = original_gc_policy
    
    def allocate_memory(self, device_id: str, pool_type: MemoryPoolType, 
                       size_bytes: int, owner: str = "default",
                       alignment: Optional[int] = None) -> Optional[MemoryBlock]:
        """Allocate memory block"""
        with self.lock:
            pool_id = f"{device_id}_{pool_type.value}"
            
            if pool_id not in self.memory_pools:
                self.logger.error(f"Pool {pool_id} not found")
                return None
            
            pool = self.memory_pools[pool_id]
            
            # Align size if needed
            if alignment is None:
                alignment = self.config['block_alignment']
            aligned_size = ((size_bytes + alignment - 1) // alignment) * alignment
            
            # Check if enough memory available
            if aligned_size > pool.available_size:
                # Try garbage collection first
                self._perform_pool_gc(pool_id, pool.gc_policy)
                
                if aligned_size > pool.available_size:
                    self.logger.warning(f"Insufficient memory in pool {pool_id}: requested {aligned_size}, available {pool.available_size}")
                    return None
            
            # Find suitable address using allocation strategy
            start_address = self._find_allocation_address(pool_id, aligned_size, pool.allocation_strategy)
            
            if start_address is None:
                self.logger.warning(f"Could not find suitable address for allocation in pool {pool_id}")
                return None
            
            # Create memory block
            block_id = f"{pool_id}_block_{int(time.time())}_{len(self.memory_blocks)}"
            current_time = datetime.now()
            
            block = MemoryBlock(
                block_id=block_id,
                device_id=device_id,
                start_address=start_address,
                size_bytes=aligned_size,
                allocated=True,
                pool_type=pool_type,
                allocation_time=current_time,
                last_accessed=current_time,
                reference_count=1,
                fragmentation_score=0.0,
                owner=owner,
                metadata={}
            )
            
            # Update pool
            pool.available_size -= aligned_size
            pool.allocated_blocks += 1
            
            # Store block and allocation record
            self.memory_blocks[block_id] = block
            self._store_block(block)
            self._store_pool(pool)
            self._store_allocation_record(device_id, pool_id, block_id, aligned_size, owner, current_time)
            
            # Add to allocation history
            self.allocation_history.append({
                'block_id': block_id,
                'pool_id': pool_id,
                'size_bytes': aligned_size,
                'timestamp': current_time,
                'owner': owner
            })
            
            self.logger.info(f"Allocated {aligned_size} bytes in pool {pool_id}: {block_id}")
            return block
    
    def _find_allocation_address(self, pool_id: str, size_bytes: int, 
                               strategy: MemoryAllocationStrategy) -> Optional[int]:
        """Find suitable address for allocation using specified strategy"""
        pool = self.memory_pools[pool_id]
        pool_blocks = [block for block in self.memory_blocks.values() 
                      if f"{block.device_id}_{block.pool_type.value}" == pool_id and block.allocated]
        
        # Sort blocks by address
        pool_blocks.sort(key=lambda b: b.start_address)
        
        # Find free regions
        free_regions = []
        current_address = 0
        
        for block in pool_blocks:
            if block.start_address > current_address:
                free_regions.append((current_address, block.start_address - current_address))
            current_address = max(current_address, block.start_address + block.size_bytes)
        
        # Add final region if any space left
        if current_address < pool.total_size:
            free_regions.append((current_address, pool.total_size - current_address))
        
        # Filter regions that can fit the allocation
        suitable_regions = [(addr, size) for addr, size in free_regions if size >= size_bytes]
        
        if not suitable_regions:
            return None
        
        # Apply allocation strategy
        if strategy == MemoryAllocationStrategy.FIRST_FIT:
            return suitable_regions[0][0]  # First suitable region
        
        elif strategy == MemoryAllocationStrategy.BEST_FIT:
            # Find smallest region that fits
            best_region = min(suitable_regions, key=lambda x: x[1])
            return best_region[0]
        
        elif strategy == MemoryAllocationStrategy.WORST_FIT:
            # Find largest region
            worst_region = max(suitable_regions, key=lambda x: x[1])
            return worst_region[0]
        
        elif strategy == MemoryAllocationStrategy.BUDDY_SYSTEM:
            # Simple buddy system - find power of 2 sized region
            next_power_of_2 = 1 << (size_bytes - 1).bit_length()
            for addr, size in suitable_regions:
                if size >= next_power_of_2:
                    return addr
            return suitable_regions[0][0] if suitable_regions else None
        
        elif strategy == MemoryAllocationStrategy.SLAB_ALLOCATOR:
            # For slab allocator, prefer aligned addresses
            alignment = self.config['block_alignment']
            for addr, size in suitable_regions:
                aligned_addr = ((addr + alignment - 1) // alignment) * alignment
                if aligned_addr + size_bytes <= addr + size:
                    return aligned_addr
            return suitable_regions[0][0] if suitable_regions else None
        
        else:  # POOL_ALLOCATOR or default
            return suitable_regions[0][0]
    
    def free_memory(self, block_id: str) -> bool:
        """Free memory block"""
        return self._free_memory_block(block_id)
    
    def _free_memory_block(self, block_id: str) -> bool:
        """Internal method to free memory block"""
        with self.lock:
            if block_id not in self.memory_blocks:
                return False
            
            block = self.memory_blocks[block_id]
            pool_id = f"{block.device_id}_{block.pool_type.value}"
            pool = self.memory_pools[pool_id]
            
            # Update pool
            pool.available_size += block.size_bytes
            pool.allocated_blocks -= 1
            
            # Record release time
            released_at = datetime.now()
            self._store_allocation_record(
                block.device_id, pool_id, block_id, block.size_bytes, 
                block.owner, block.allocation_time, released_at
            )
            
            # Remove block
            del self.memory_blocks[block_id]
            
            # Update database
            self._store_pool(pool)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM memory_blocks WHERE block_id = ?", (block_id,))
            
            self.logger.info(f"Freed memory block {block_id}: {block.size_bytes} bytes")
            return True
    
    def get_memory_stats(self, device_id: Optional[str] = None) -> Dict[str, Any]:
        """Get memory statistics"""
        stats = {
            'timestamp': datetime.now().isoformat(),
            'devices': {},
            'global_stats': {
                'total_pools': len(self.memory_pools),
                'total_blocks': len(self.memory_blocks),
                'total_memory': 0,
                'total_used': 0,
                'overall_fragmentation': 0.0
            }
        }
        
        devices_to_analyze = [device_id] if device_id else list(self.device_pools.keys())
        
        for dev_id in devices_to_analyze:
            device_stats = {
                'device_id': dev_id,
                'pools': {},
                'total_memory': 0,
                'used_memory': 0,
                'available_memory': 0,
                'fragmentation_ratio': 0.0,
                'allocation_count': 0
            }
            
            for pool_id in self.device_pools[dev_id]:
                pool = self.memory_pools[pool_id]
                used_memory = pool.total_size - pool.available_size
                
                pool_stats = {
                    'pool_type': pool.pool_type.value,
                    'total_size': pool.total_size,
                    'used_size': used_memory,
                    'available_size': pool.available_size,
                    'utilization': used_memory / pool.total_size if pool.total_size > 0 else 0,
                    'fragmentation_ratio': pool.fragmentation_ratio,
                    'allocated_blocks': pool.allocated_blocks,
                    'allocation_strategy': pool.allocation_strategy.value,
                    'gc_policy': pool.gc_policy.value,
                    'last_gc': pool.last_gc.isoformat() if pool.last_gc else None
                }
                
                device_stats['pools'][pool_id] = pool_stats
                device_stats['total_memory'] += pool.total_size
                device_stats['used_memory'] += used_memory
                device_stats['available_memory'] += pool.available_size
                device_stats['allocation_count'] += pool.allocated_blocks
            
            # Calculate device fragmentation
            if device_stats['total_memory'] > 0:
                weighted_fragmentation = sum(
                    pool.fragmentation_ratio * pool.total_size
                    for pool in self.memory_pools.values()
                    if pool.device_id == dev_id
                )
                device_stats['fragmentation_ratio'] = weighted_fragmentation / device_stats['total_memory']
            
            stats['devices'][dev_id] = device_stats
            
            # Update global stats
            stats['global_stats']['total_memory'] += device_stats['total_memory']
            stats['global_stats']['total_used'] += device_stats['used_memory']
        
        # Calculate overall fragmentation
        if stats['global_stats']['total_memory'] > 0:
            weighted_global_fragmentation = sum(
                pool.fragmentation_ratio * pool.total_size
                for pool in self.memory_pools.values()
            )
            stats['global_stats']['overall_fragmentation'] = (
                weighted_global_fragmentation / stats['global_stats']['total_memory']
            )
        
        return stats
    
    def get_optimization_recommendations(self, device_id: Optional[str] = None) -> List[MemoryOptimizationStrategy]:
        """Get memory optimization recommendations"""
        recommendations = []
        
        # Analyze current memory state
        stats = self.get_memory_stats(device_id)
        
        for dev_id, device_stats in stats['devices'].items():
            if device_id and dev_id != device_id:
                continue
            
            # High fragmentation recommendation
            if device_stats['fragmentation_ratio'] > 0.3:
                recommendations.append(MemoryOptimizationStrategy(
                    strategy_id=f"defrag_{dev_id}_{int(time.time())}",
                    name="Memory Defragmentation",
                    description=f"Reduce memory fragmentation on device {dev_id}",
                    target_pools=[MemoryPoolType.MODEL_CACHE, MemoryPoolType.INFERENCE_BUFFER],
                    optimization_actions=[
                        "Perform memory defragmentation",
                        "Compact allocated blocks",
                        "Merge free regions"
                    ],
                    expected_improvement={
                        'fragmentation_reduction': min(0.7, device_stats['fragmentation_ratio']),
                        'allocation_success_rate': 0.2
                    },
                    implementation_cost=4.0,
                    priority_score=8.0
                ))
            
            # High memory usage recommendation
            overall_utilization = device_stats['used_memory'] / device_stats['total_memory'] if device_stats['total_memory'] > 0 else 0
            if overall_utilization > 0.85:
                recommendations.append(MemoryOptimizationStrategy(
                    strategy_id=f"pressure_{dev_id}_{int(time.time())}",
                    name="Memory Pressure Relief",
                    description=f"Reduce memory pressure on device {dev_id}",
                    target_pools=[MemoryPoolType.TEMPORARY, MemoryPoolType.SHARED],
                    optimization_actions=[
                        "Aggressive garbage collection",
                        "Cache eviction",
                        "Memory pool rebalancing"
                    ],
                    expected_improvement={
                        'memory_usage_reduction': 0.15,
                        'available_memory_increase': 0.2
                    },
                    implementation_cost=2.0,
                    priority_score=9.0
                ))
            
            # Pool imbalance recommendation
            pool_utilizations = []
            for pool_id, pool_stats in device_stats['pools'].items():
                pool_utilizations.append(pool_stats['utilization'])
            
            if pool_utilizations:
                utilization_variance = sum((u - overall_utilization) ** 2 for u in pool_utilizations) / len(pool_utilizations)
                if utilization_variance > 0.1:  # High variance in pool utilizations
                    recommendations.append(MemoryOptimizationStrategy(
                        strategy_id=f"rebalance_{dev_id}_{int(time.time())}",
                        name="Memory Pool Rebalancing",
                        description=f"Rebalance memory pools on device {dev_id}",
                        target_pools=list(MemoryPoolType),
                        optimization_actions=[
                            "Analyze pool usage patterns",
                            "Redistribute memory between pools",
                            "Optimize pool sizes"
                        ],
                        expected_improvement={
                            'pool_balance_improvement': 0.4,
                            'overall_efficiency': 0.15
                        },
                        implementation_cost=6.0,
                        priority_score=6.0
                    ))
        
        # Sort by priority score
        recommendations.sort(key=lambda x: x.priority_score, reverse=True)
        return recommendations
    
    def generate_memory_report(self) -> Dict[str, Any]:
        """Generate comprehensive memory report"""
        stats = self.get_memory_stats()
        recommendations = self.get_optimization_recommendations()
        
        # Calculate health score
        health_factors = {
            'memory_utilization': 1.0 - (stats['global_stats']['total_used'] / max(1, stats['global_stats']['total_memory'])),
            'fragmentation': 1.0 - stats['global_stats']['overall_fragmentation'],
            'allocation_efficiency': 0.8,  # Placeholder
            'gc_efficiency': 0.9  # Placeholder
        }
        
        overall_health = sum(health_factors.values()) / len(health_factors) * 10
        
        # Generate insights
        insights = []
        
        if stats['global_stats']['overall_fragmentation'] > 0.2:
            insights.append("High memory fragmentation detected - consider defragmentation")
        
        if len(recommendations) > 3:
            insights.append("Multiple optimization opportunities available")
        
        total_utilization = stats['global_stats']['total_used'] / max(1, stats['global_stats']['total_memory'])
        if total_utilization > 0.8:
            insights.append("High memory utilization - consider capacity expansion")
        elif total_utilization < 0.3:
            insights.append("Low memory utilization - consider pool size optimization")
        
        return {
            'timestamp': datetime.now().isoformat(),
            'memory_statistics': stats,
            'health_score': overall_health,
            'health_factors': health_factors,
            'optimization_recommendations': [rec.to_dict() for rec in recommendations[:5]],
            'insights': insights,
            'summary': {
                'total_devices': len(stats['devices']),
                'total_memory_gb': stats['global_stats']['total_memory'] / (1024**3),
                'memory_utilization': total_utilization,
                'fragmentation_level': 'high' if stats['global_stats']['overall_fragmentation'] > 0.3 
                                     else 'moderate' if stats['global_stats']['overall_fragmentation'] > 0.1 
                                     else 'low',
                'recommendations_count': len(recommendations)
            }
        }
    
    def shutdown(self):
        """Shutdown memory manager"""
        self.monitoring_active = False
        
        # Free all allocated blocks
        with self.lock:
            for block_id in list(self.memory_blocks.keys()):
                self._free_memory_block(block_id)
        
        self.logger.info("GPU Memory Manager shutdown complete")


# Example usage and testing
if __name__ == "__main__":
    # Initialize memory manager
    manager = GPUMemoryManager()
    
    try:
        # Test allocation
        block = manager.allocate_memory(
            device_id="virtual-0",
            pool_type=MemoryPoolType.INFERENCE_BUFFER,
            size_bytes=1024 * 1024,  # 1MB
            owner="test_process"
        )
        
        if block:
            print(f"Allocated memory block: {block.block_id}")
            
            # Get memory stats
            stats = manager.get_memory_stats()
            print(f"Memory stats: {json.dumps(stats, indent=2)}")
            
            # Free memory
            manager.free_memory(block.block_id)
            print("Freed memory block")
        
        # Generate report
        report = manager.generate_memory_report()
        print(f"Memory report: {json.dumps(report, indent=2)}")
        
    finally:
        manager.shutdown()