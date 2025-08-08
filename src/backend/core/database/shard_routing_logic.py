"""
Auriel AI - Shard Routing Logic
Intelligent query distribution and routing system for sharded databases.

Implements comprehensive routing strategies including:
- Consistent hash-based routing
- Load-aware routing with dynamic balancing
- Query-aware routing for optimal performance
- Failover and recovery routing
- Connection pooling and circuit breaker patterns
"""

import asyncio
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Union, Callable
from dataclasses import dataclass, asdict, field
from collections import defaultdict, deque
import random

import asyncpg
import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


class RoutingStrategy(Enum):
    """Query routing strategies."""
    CONSISTENT_HASH = "consistent_hash"
    LOAD_BALANCED = "load_balanced"
    QUERY_AWARE = "query_aware"
    FAILOVER = "failover"
    GEOGRAPHIC = "geographic"
    STICKY_SESSION = "sticky_session"


class ConnectionState(Enum):
    """Connection health states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    OFFLINE = "offline"
    RECOVERING = "recovering"
    MAINTENANCE = "maintenance"


class QueryType(Enum):
    """Query classification types."""
    READ_HEAVY = "read_heavy"
    WRITE_HEAVY = "write_heavy"
    ANALYTICAL = "analytical"
    TRANSACTIONAL = "transactional"
    BATCH = "batch"
    REAL_TIME = "real_time"


@dataclass
class RoutingRule:
    """Configuration for routing rules."""
    rule_id: str
    table_pattern: str
    routing_strategy: RoutingStrategy
    shard_preference: Optional[List[int]] = None
    load_threshold: float = 0.8
    failover_enabled: bool = True
    cache_results: bool = True
    priority: int = 1
    enabled: bool = True


@dataclass
class ShardHealth:
    """Real-time shard health metrics."""
    shard_id: int
    state: ConnectionState
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    connection_count: int = 0
    max_connections: int = 100
    avg_response_time_ms: float = 0.0
    error_rate: float = 0.0
    last_health_check: Optional[datetime] = None
    consecutive_failures: int = 0
    recovery_attempts: int = 0
    is_primary: bool = True


@dataclass
class QueryMetrics:
    """Query execution metrics."""
    query_id: str
    shard_id: int
    query_type: QueryType
    execution_time_ms: float
    rows_affected: int
    cache_hit: bool
    error_occurred: bool = False
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class RoutingDecision:
    """Result of routing decision."""
    shard_id: int
    routing_strategy: RoutingStrategy
    confidence_score: float
    backup_shards: List[int]
    cache_key: Optional[str] = None
    estimated_execution_time_ms: float = 0.0
    reasoning: str = ""


class CircuitBreaker:
    """Circuit breaker for shard connections."""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60, 
                 half_open_max_calls: int = 3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self.half_open_calls = 0
    
    def call(self, func):
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
                self.half_open_calls = 0
            else:
                raise Exception("Circuit breaker is OPEN")
        
        if self.state == "HALF_OPEN":
            if self.half_open_calls >= self.half_open_max_calls:
                raise Exception("Circuit breaker is HALF_OPEN with max calls exceeded")
            self.half_open_calls += 1
        
        try:
            result = func()
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise e
    
    def _should_attempt_reset(self):
        return (time.time() - self.last_failure_time) >= self.recovery_timeout
    
    def _on_success(self):
        self.failure_count = 0
        self.state = "CLOSED"
        self.half_open_calls = 0
    
    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


class ShardRoutingLogic:
    """
    Intelligent shard routing system for distributed database queries.
    
    Provides sophisticated routing capabilities including:
    - Consistent hashing for data locality
    - Load-aware routing for performance optimization  
    - Query-aware routing based on query patterns
    - Automatic failover and recovery
    - Connection pooling and circuit breaker protection
    """
    
    def __init__(self, redis_client: redis.Redis = None):
        self.logger = logging.getLogger(__name__)
        self.redis_client = redis_client
        
        # Configuration
        self.routing_rules: Dict[str, RoutingRule] = {}
        self.shard_health: Dict[int, ShardHealth] = {}
        self.query_metrics: deque = deque(maxlen=10000)  # Last 10k queries
        
        # Connection management
        self.shard_connections: Dict[int, asyncpg.Pool] = {}
        self.circuit_breakers: Dict[int, CircuitBreaker] = {}
        
        # Routing cache
        self.routing_cache: Dict[str, RoutingDecision] = {}
        self.cache_ttl = 60  # 1 minute
        
        # Load balancing
        self.shard_weights: Dict[int, float] = {}
        self.connection_pool_sizes: Dict[int, int] = {}
        
        # Performance tracking
        self.response_time_history: Dict[int, deque] = defaultdict(lambda: deque(maxlen=100))
        self.error_counts: Dict[int, int] = defaultdict(int)
        
        # Initialize default routing rules
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """Initialize default routing rules for common patterns."""
        
        # User-based tables - consistent hash routing
        user_tables = [
            "videos", "video_projects", "user_feedback", "jobs", 
            "processing_jobs", "analysis_results", "generated_clips"
        ]
        
        for table in user_tables:
            self.routing_rules[f"{table}_user_hash"] = RoutingRule(
                rule_id=f"{table}_user_hash",
                table_pattern=f"{table}*",
                routing_strategy=RoutingStrategy.CONSISTENT_HASH,
                failover_enabled=True,
                cache_results=True,
                priority=1
            )
        
        # Analytics tables - load balanced routing for reads
        analytics_tables = [
            "clip_performance", "video_analytics_events", "system_metrics",
            "aggregated_metrics", "api_request_logs"
        ]
        
        for table in analytics_tables:
            self.routing_rules[f"{table}_load_balanced"] = RoutingRule(
                rule_id=f"{table}_load_balanced", 
                table_pattern=f"{table}*",
                routing_strategy=RoutingStrategy.LOAD_BALANCED,
                load_threshold=0.7,
                failover_enabled=True,
                cache_results=True,
                priority=2
            )
        
        # Real-time tables - query-aware routing
        realtime_tables = ["user_activity_logs", "real_time_events"]
        
        for table in realtime_tables:
            self.routing_rules[f"{table}_query_aware"] = RoutingRule(
                rule_id=f"{table}_query_aware",
                table_pattern=f"{table}*",
                routing_strategy=RoutingStrategy.QUERY_AWARE,
                failover_enabled=True,
                cache_results=False,  # Real-time data shouldn't be cached
                priority=3
            )
    
    async def initialize_routing(self, shard_configs: List[Dict]):
        """Initialize routing system with shard configurations."""
        try:
            for config in shard_configs:
                shard_id = config["shard_id"]
                
                # Initialize shard health
                self.shard_health[shard_id] = ShardHealth(
                    shard_id=shard_id,
                    state=ConnectionState.HEALTHY,
                    max_connections=config.get("max_connections", 100),
                    is_primary=config.get("is_primary", True)
                )
                
                # Initialize circuit breaker
                self.circuit_breakers[shard_id] = CircuitBreaker(
                    failure_threshold=config.get("failure_threshold", 5),
                    recovery_timeout=config.get("recovery_timeout", 60)
                )
                
                # Initialize connection pool
                pool = await asyncpg.create_pool(
                    host=config["host"],
                    port=config["port"],
                    database=config["database"],
                    user=config.get("user", "postgres"),
                    password=config.get("password", ""),
                    min_size=config.get("min_pool_size", 5),
                    max_size=config.get("max_pool_size", 25),
                    command_timeout=config.get("command_timeout", 60)
                )
                
                self.shard_connections[shard_id] = pool
                self.shard_weights[shard_id] = config.get("weight", 1.0)
                self.connection_pool_sizes[shard_id] = config.get("max_pool_size", 25)
                
                self.logger.info(f"Initialized routing for shard {shard_id}")
            
            # Start health monitoring
            asyncio.create_task(self._health_monitor_loop())
            
            # Start metrics collection
            asyncio.create_task(self._metrics_collection_loop())
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize routing: {e}")
            return False
    
    def calculate_consistent_hash(self, key: str, shard_count: int) -> int:
        """Calculate consistent hash for routing."""
        # Use MD5 for consistent hashing
        hash_value = hashlib.md5(key.encode()).hexdigest()
        return int(hash_value, 16) % shard_count
    
    def classify_query(self, query: str) -> QueryType:
        """Classify query type for routing optimization."""
        query_lower = query.lower().strip()
        
        # Count different operation types
        select_count = query_lower.count('select')
        insert_count = query_lower.count('insert')
        update_count = query_lower.count('update')
        delete_count = query_lower.count('delete')
        
        # Check for analytical patterns
        if any(keyword in query_lower for keyword in ['group by', 'order by', 'having', 'avg(', 'sum(', 'count(', 'max(', 'min(']):
            return QueryType.ANALYTICAL
        
        # Check for batch operations
        if any(keyword in query_lower for keyword in ['bulk', 'batch', 'copy', 'import']):
            return QueryType.BATCH
        
        # Check for real-time patterns
        if any(keyword in query_lower for keyword in ['limit 1', 'where id =', 'real_time', 'current_']):
            return QueryType.REAL_TIME
        
        # Classify based on operation counts
        write_ops = insert_count + update_count + delete_count
        read_ops = select_count
        
        if write_ops > read_ops:
            return QueryType.WRITE_HEAVY
        elif read_ops > 0 and write_ops == 0:
            return QueryType.READ_HEAVY
        else:
            return QueryType.TRANSACTIONAL
    
    async def route_query(self, query: str, table_name: str, 
                         routing_key: Optional[str] = None,
                         query_params: Optional[Dict] = None) -> RoutingDecision:
        """Route query to optimal shard based on routing strategies."""
        
        # Check cache first
        cache_key = f"route:{table_name}:{routing_key}:{hash(query)}"
        
        if self.redis_client:
            cached_decision = await self.redis_client.get(cache_key)
            if cached_decision:
                try:
                    decision_data = json.loads(cached_decision)
                    decision = RoutingDecision(**decision_data)
                    # Validate cached shard is still healthy
                    if (decision.shard_id in self.shard_health and 
                        self.shard_health[decision.shard_id].state == ConnectionState.HEALTHY):
                        return decision
                except Exception:
                    pass  # Cache miss or invalid data
        
        # Classify the query
        query_type = self.classify_query(query)
        
        # Find matching routing rule
        matching_rule = self._find_matching_rule(table_name)
        if not matching_rule:
            # Default to consistent hash
            matching_rule = RoutingRule(
                rule_id="default",
                table_pattern="*",
                routing_strategy=RoutingStrategy.CONSISTENT_HASH
            )
        
        # Apply routing strategy
        if matching_rule.routing_strategy == RoutingStrategy.CONSISTENT_HASH:
            decision = await self._consistent_hash_routing(
                routing_key or table_name, query_type, matching_rule
            )
        elif matching_rule.routing_strategy == RoutingStrategy.LOAD_BALANCED:
            decision = await self._load_balanced_routing(
                query_type, matching_rule
            )
        elif matching_rule.routing_strategy == RoutingStrategy.QUERY_AWARE:
            decision = await self._query_aware_routing(
                query, query_type, table_name, matching_rule
            )
        elif matching_rule.routing_strategy == RoutingStrategy.FAILOVER:
            decision = await self._failover_routing(
                routing_key or table_name, query_type, matching_rule
            )
        else:
            # Default fallback
            decision = await self._consistent_hash_routing(
                routing_key or table_name, query_type, matching_rule
            )
        
        # Add cache key for result caching
        if matching_rule.cache_results:
            decision.cache_key = cache_key
        
        # Cache the decision
        if self.redis_client and matching_rule.cache_results:
            await self.redis_client.setex(
                cache_key,
                self.cache_ttl,
                json.dumps(asdict(decision))
            )
        
        return decision
    
    async def _consistent_hash_routing(self, routing_key: str, 
                                     query_type: QueryType,
                                     rule: RoutingRule) -> RoutingDecision:
        """Route using consistent hashing."""
        
        available_shards = [
            shard_id for shard_id, health in self.shard_health.items()
            if health.state == ConnectionState.HEALTHY
        ]
        
        if not available_shards:
            raise Exception("No healthy shards available")
        
        # Calculate primary shard
        primary_shard = self.calculate_consistent_hash(routing_key, len(available_shards))
        shard_id = available_shards[primary_shard]
        
        # Select backup shards
        backup_shards = [s for s in available_shards if s != shard_id][:2]
        
        # Estimate execution time based on historical data
        estimated_time = self._estimate_execution_time(shard_id, query_type)
        
        return RoutingDecision(
            shard_id=shard_id,
            routing_strategy=RoutingStrategy.CONSISTENT_HASH,
            confidence_score=0.9,
            backup_shards=backup_shards,
            estimated_execution_time_ms=estimated_time,
            reasoning=f"Consistent hash routing to shard {shard_id} for key '{routing_key}'"
        )
    
    async def _load_balanced_routing(self, query_type: QueryType,
                                   rule: RoutingRule) -> RoutingDecision:
        """Route using load balancing."""
        
        # Get healthy shards with load metrics
        available_shards = []
        for shard_id, health in self.shard_health.items():
            if health.state == ConnectionState.HEALTHY:
                load_score = self._calculate_load_score(shard_id)
                available_shards.append((shard_id, load_score))
        
        if not available_shards:
            raise Exception("No healthy shards available")
        
        # Sort by load score (lower is better)
        available_shards.sort(key=lambda x: x[1])
        
        # Select shard with lowest load
        selected_shard, load_score = available_shards[0]
        
        # Check if load is acceptable
        if load_score > rule.load_threshold:
            self.logger.warning(f"Selected shard {selected_shard} has high load: {load_score}")
        
        # Select backup shards
        backup_shards = [s[0] for s in available_shards[1:3]]
        
        estimated_time = self._estimate_execution_time(selected_shard, query_type)
        confidence = max(0.5, 1.0 - load_score)  # Higher confidence for lower load
        
        return RoutingDecision(
            shard_id=selected_shard,
            routing_strategy=RoutingStrategy.LOAD_BALANCED,
            confidence_score=confidence,
            backup_shards=backup_shards,
            estimated_execution_time_ms=estimated_time,
            reasoning=f"Load balanced routing to shard {selected_shard} (load: {load_score:.2f})"
        )
    
    async def _query_aware_routing(self, query: str, query_type: QueryType,
                                 table_name: str, rule: RoutingRule) -> RoutingDecision:
        """Route based on query characteristics."""
        
        # Analyze query complexity
        complexity_score = self._analyze_query_complexity(query)
        
        # For read-heavy queries, prefer shards with better read performance
        if query_type in [QueryType.READ_HEAVY, QueryType.ANALYTICAL]:
            best_shard = await self._find_best_read_shard()
        # For write-heavy queries, prefer primary shards
        elif query_type == QueryType.WRITE_HEAVY:
            best_shard = await self._find_best_write_shard()
        # For real-time queries, prefer fastest responding shards
        elif query_type == QueryType.REAL_TIME:
            best_shard = await self._find_fastest_shard()
        else:
            # Default to load balancing
            return await self._load_balanced_routing(query_type, rule)
        
        if best_shard is None:
            return await self._load_balanced_routing(query_type, rule)
        
        # Get backup shards
        backup_shards = await self._get_backup_shards(best_shard, query_type)
        
        estimated_time = self._estimate_execution_time(best_shard, query_type) * complexity_score
        confidence = 0.8 if complexity_score < 2.0 else 0.6
        
        return RoutingDecision(
            shard_id=best_shard,
            routing_strategy=RoutingStrategy.QUERY_AWARE,
            confidence_score=confidence,
            backup_shards=backup_shards,
            estimated_execution_time_ms=estimated_time,
            reasoning=f"Query-aware routing to shard {best_shard} for {query_type.value} query"
        )
    
    async def _failover_routing(self, routing_key: str, query_type: QueryType,
                              rule: RoutingRule) -> RoutingDecision:
        """Route with failover considerations."""
        
        # Try consistent hash first
        try:
            decision = await self._consistent_hash_routing(routing_key, query_type, rule)
            
            # Check if primary shard is healthy enough
            shard_health = self.shard_health.get(decision.shard_id)
            if (shard_health and 
                shard_health.state == ConnectionState.HEALTHY and
                shard_health.error_rate < 0.1 and
                shard_health.avg_response_time_ms < 1000):
                return decision
        except Exception:
            pass
        
        # Failover to load balancing
        try:
            return await self._load_balanced_routing(query_type, rule)
        except Exception:
            pass
        
        # Last resort: find any healthy shard
        healthy_shards = [
            shard_id for shard_id, health in self.shard_health.items()
            if health.state in [ConnectionState.HEALTHY, ConnectionState.DEGRADED]
        ]
        
        if not healthy_shards:
            raise Exception("No healthy shards available for failover")
        
        # Select random healthy shard
        selected_shard = random.choice(healthy_shards)
        
        return RoutingDecision(
            shard_id=selected_shard,
            routing_strategy=RoutingStrategy.FAILOVER,
            confidence_score=0.3,  # Low confidence for failover
            backup_shards=[],
            estimated_execution_time_ms=self._estimate_execution_time(selected_shard, query_type),
            reasoning=f"Failover routing to shard {selected_shard}"
        )
    
    def _find_matching_rule(self, table_name: str) -> Optional[RoutingRule]:
        """Find the best matching routing rule for a table."""
        
        # Sort rules by priority (higher priority first)
        sorted_rules = sorted(
            self.routing_rules.values(),
            key=lambda r: r.priority,
            reverse=True
        )
        
        for rule in sorted_rules:
            if not rule.enabled:
                continue
            
            # Simple pattern matching (supports * wildcard)
            pattern = rule.table_pattern.replace('*', '.*')
            if table_name.startswith(pattern.replace('.*', '')):
                return rule
        
        return None
    
    def _calculate_load_score(self, shard_id: int) -> float:
        """Calculate load score for a shard (0.0 = no load, 1.0 = max load)."""
        
        health = self.shard_health.get(shard_id)
        if not health:
            return 1.0  # Unknown shard = max load
        
        # Combine multiple load factors
        connection_load = health.connection_count / health.max_connections
        cpu_load = health.cpu_usage / 100.0
        memory_load = health.memory_usage / 100.0
        response_time_load = min(1.0, health.avg_response_time_ms / 1000.0)  # Normalize to 1 second
        error_load = min(1.0, health.error_rate * 10)  # Scale error rate
        
        # Weighted average
        load_score = (
            connection_load * 0.3 +
            cpu_load * 0.25 +
            memory_load * 0.2 +
            response_time_load * 0.15 +
            error_load * 0.1
        )
        
        return min(1.0, load_score)
    
    def _analyze_query_complexity(self, query: str) -> float:
        """Analyze query complexity to estimate resource requirements."""
        
        complexity = 1.0
        query_lower = query.lower()
        
        # JOIN complexity
        join_count = query_lower.count('join')
        complexity += join_count * 0.5
        
        # Subquery complexity
        subquery_count = query_lower.count('select') - 1  # Subtract main SELECT
        complexity += max(0, subquery_count) * 0.3
        
        # Aggregation complexity
        agg_functions = ['sum', 'count', 'avg', 'max', 'min', 'group by', 'having']
        agg_count = sum(1 for func in agg_functions if func in query_lower)
        complexity += agg_count * 0.2
        
        # Sort complexity
        if 'order by' in query_lower:
            complexity += 0.3
        
        # LIKE operations
        like_count = query_lower.count('like')
        complexity += like_count * 0.1
        
        return min(5.0, complexity)  # Cap at 5x complexity
    
    async def _find_best_read_shard(self) -> Optional[int]:
        """Find shard with best read performance."""
        
        best_shard = None
        best_score = float('inf')
        
        for shard_id, health in self.shard_health.items():
            if health.state != ConnectionState.HEALTHY:
                continue
            
            # Score based on response time and load
            load_score = self._calculate_load_score(shard_id)
            response_score = health.avg_response_time_ms / 100.0  # Normalize
            combined_score = load_score + response_score
            
            if combined_score < best_score:
                best_score = combined_score
                best_shard = shard_id
        
        return best_shard
    
    async def _find_best_write_shard(self) -> Optional[int]:
        """Find shard with best write performance (prefer primary)."""
        
        # Prefer primary shards for writes
        primary_shards = [
            shard_id for shard_id, health in self.shard_health.items()
            if health.is_primary and health.state == ConnectionState.HEALTHY
        ]
        
        if primary_shards:
            # Among primaries, select the one with lowest load
            best_shard = min(
                primary_shards,
                key=lambda s: self._calculate_load_score(s)
            )
            return best_shard
        
        # Fallback to any healthy shard
        return await self._find_best_read_shard()
    
    async def _find_fastest_shard(self) -> Optional[int]:
        """Find shard with fastest response time."""
        
        fastest_shard = None
        best_response_time = float('inf')
        
        for shard_id, health in self.shard_health.items():
            if health.state != ConnectionState.HEALTHY:
                continue
            
            if health.avg_response_time_ms < best_response_time:
                best_response_time = health.avg_response_time_ms
                fastest_shard = shard_id
        
        return fastest_shard
    
    async def _get_backup_shards(self, primary_shard: int, query_type: QueryType) -> List[int]:
        """Get optimal backup shards for a query."""
        
        available_shards = [
            shard_id for shard_id, health in self.shard_health.items()
            if (health.state == ConnectionState.HEALTHY and shard_id != primary_shard)
        ]
        
        # Sort by load for backup selection
        backup_candidates = sorted(
            available_shards,
            key=lambda s: self._calculate_load_score(s)
        )
        
        # Return top 2 backup shards
        return backup_candidates[:2]
    
    def _estimate_execution_time(self, shard_id: int, query_type: QueryType) -> float:
        """Estimate query execution time based on historical data."""
        
        # Base estimates by query type (in milliseconds)
        base_times = {
            QueryType.READ_HEAVY: 50,
            QueryType.WRITE_HEAVY: 100,
            QueryType.ANALYTICAL: 500,
            QueryType.TRANSACTIONAL: 75,
            QueryType.BATCH: 2000,
            QueryType.REAL_TIME: 25
        }
        
        base_time = base_times.get(query_type, 100)
        
        # Adjust based on shard health
        health = self.shard_health.get(shard_id)
        if health:
            # Factor in current response time
            if health.avg_response_time_ms > 0:
                multiplier = max(0.5, min(3.0, health.avg_response_time_ms / base_time))
                base_time *= multiplier
            
            # Factor in load
            load_score = self._calculate_load_score(shard_id)
            base_time *= (1 + load_score)
        
        return base_time
    
    async def _health_monitor_loop(self):
        """Background task to monitor shard health."""
        
        while True:
            try:
                await self._update_shard_health()
                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                self.logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(10)  # Shorter delay on error
    
    async def _update_shard_health(self):
        """Update health metrics for all shards."""
        
        for shard_id, pool in self.shard_connections.items():
            try:
                start_time = time.time()
                
                async with pool.acquire() as conn:
                    # Basic connectivity check
                    await conn.fetchval("SELECT 1")
                    
                    # Get connection count
                    connection_count = await conn.fetchval("""
                        SELECT count(*) FROM pg_stat_activity 
                        WHERE state = 'active'
                    """)
                    
                    # Get database statistics
                    stats = await conn.fetchrow("""
                        SELECT 
                            (SELECT count(*) FROM pg_stat_activity WHERE state = 'active') as active_connections,
                            (SELECT sum(blks_hit)::float / NULLIF(sum(blks_hit + blks_read), 0) FROM pg_stat_database) as cache_hit_ratio
                    """)
                
                response_time = (time.time() - start_time) * 1000  # Convert to ms
                
                # Update health metrics
                health = self.shard_health[shard_id]
                health.connection_count = connection_count
                health.avg_response_time_ms = response_time
                health.last_health_check = datetime.utcnow()
                health.state = ConnectionState.HEALTHY
                health.consecutive_failures = 0
                
                # Update response time history
                self.response_time_history[shard_id].append(response_time)
                
                # Reset error count on successful check
                self.error_counts[shard_id] = 0
                
            except Exception as e:
                self.logger.warning(f"Health check failed for shard {shard_id}: {e}")
                
                # Update failure metrics
                health = self.shard_health[shard_id]
                health.consecutive_failures += 1
                health.state = ConnectionState.OFFLINE if health.consecutive_failures > 3 else ConnectionState.DEGRADED
                
                self.error_counts[shard_id] += 1
    
    async def _metrics_collection_loop(self):
        """Background task to collect and aggregate metrics."""
        
        while True:
            try:
                await self._collect_metrics()
                await asyncio.sleep(60)  # Collect every minute
            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(30)
    
    async def _collect_metrics(self):
        """Collect and store routing metrics."""
        
        try:
            # Calculate aggregated metrics
            total_queries = len(self.query_metrics)
            if total_queries == 0:
                return
            
            # Group metrics by shard
            shard_metrics = defaultdict(list)
            for metric in self.query_metrics:
                shard_metrics[metric.shard_id].append(metric)
            
            # Update shard performance metrics
            for shard_id, metrics in shard_metrics.items():
                if shard_id not in self.shard_health:
                    continue
                
                # Calculate averages
                avg_execution_time = sum(m.execution_time_ms for m in metrics) / len(metrics)
                error_rate = sum(1 for m in metrics if m.error_occurred) / len(metrics)
                cache_hit_rate = sum(1 for m in metrics if m.cache_hit) / len(metrics)
                
                # Update health metrics
                health = self.shard_health[shard_id]
                health.avg_response_time_ms = avg_execution_time
                health.error_rate = error_rate
            
            # Store metrics in Redis
            if self.redis_client:
                metrics_data = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "total_queries": total_queries,
                    "shard_metrics": {
                        str(shard_id): {
                            "query_count": len(metrics),
                            "avg_execution_time_ms": sum(m.execution_time_ms for m in metrics) / len(metrics),
                            "error_rate": sum(1 for m in metrics if m.error_occurred) / len(metrics),
                            "cache_hit_rate": sum(1 for m in metrics if m.cache_hit) / len(metrics)
                        }
                        for shard_id, metrics in shard_metrics.items()
                    }
                }
                
                await self.redis_client.setex(
                    "routing_metrics",
                    3600,  # 1 hour TTL
                    json.dumps(metrics_data)
                )
        
        except Exception as e:
            self.logger.error(f"Failed to collect metrics: {e}")
    
    async def record_query_execution(self, query_id: str, shard_id: int, 
                                   query_type: QueryType, execution_time_ms: float,
                                   rows_affected: int = 0, cache_hit: bool = False,
                                   error_occurred: bool = False):
        """Record query execution metrics."""
        
        metric = QueryMetrics(
            query_id=query_id,
            shard_id=shard_id,
            query_type=query_type,
            execution_time_ms=execution_time_ms,
            rows_affected=rows_affected,
            cache_hit=cache_hit,
            error_occurred=error_occurred
        )
        
        self.query_metrics.append(metric)
    
    async def get_routing_statistics(self) -> Dict[str, Any]:
        """Get comprehensive routing statistics."""
        
        try:
            # Basic statistics
            total_shards = len(self.shard_health)
            healthy_shards = len([h for h in self.shard_health.values() if h.state == ConnectionState.HEALTHY])
            total_queries = len(self.query_metrics)
            
            # Query type distribution
            query_type_counts = defaultdict(int)
            for metric in self.query_metrics:
                query_type_counts[metric.query_type.value] += 1
            
            # Routing strategy usage
            strategy_usage = defaultdict(int)
            if self.redis_client:
                # This would require additional tracking in a real implementation
                pass
            
            # Performance metrics
            if self.query_metrics:
                avg_execution_time = sum(m.execution_time_ms for m in self.query_metrics) / len(self.query_metrics)
                error_rate = sum(1 for m in self.query_metrics if m.error_occurred) / len(self.query_metrics)
                cache_hit_rate = sum(1 for m in self.query_metrics if m.cache_hit) / len(self.query_metrics)
            else:
                avg_execution_time = 0
                error_rate = 0
                cache_hit_rate = 0
            
            # Shard health summary
            shard_health_summary = {}
            for shard_id, health in self.shard_health.items():
                shard_health_summary[str(shard_id)] = {
                    "state": health.state.value,
                    "load_score": self._calculate_load_score(shard_id),
                    "avg_response_time_ms": health.avg_response_time_ms,
                    "connection_utilization": health.connection_count / health.max_connections,
                    "error_rate": health.error_rate,
                    "consecutive_failures": health.consecutive_failures
                }
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "total_shards": total_shards,
                "healthy_shards": healthy_shards,
                "total_queries": total_queries,
                "avg_execution_time_ms": round(avg_execution_time, 2),
                "overall_error_rate": round(error_rate, 4),
                "overall_cache_hit_rate": round(cache_hit_rate, 4),
                "query_type_distribution": dict(query_type_counts),
                "routing_strategy_usage": dict(strategy_usage),
                "shard_health": shard_health_summary,
                "active_routing_rules": len([r for r in self.routing_rules.values() if r.enabled])
            }
        
        except Exception as e:
            self.logger.error(f"Failed to get routing statistics: {e}")
            return {"error": str(e)}
    
    async def cleanup_resources(self):
        """Clean up routing resources."""
        try:
            # Close all connection pools
            for shard_id, pool in self.shard_connections.items():
                await pool.close()
                self.logger.info(f"Closed connection pool for shard {shard_id}")
            
            self.shard_connections.clear()
            
            # Clear caches
            self.routing_cache.clear()
            self.query_metrics.clear()
            
            self.logger.info("Successfully cleaned up routing resources")
            
        except Exception as e:
            self.logger.error(f"Error during routing cleanup: {e}")


# Example usage
async def main():
    """Example usage of shard routing logic."""
    
    # Initialize logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize Redis client
    redis_client = redis.from_url("redis://localhost:6379")
    
    # Create routing system
    routing = ShardRoutingLogic(redis_client)
    
    # Example shard configuration
    shard_configs = [
        {
            "shard_id": 0,
            "host": "localhost",
            "port": 5432,
            "database": "auriel_ai_shard_0",
            "max_connections": 100,
            "is_primary": True
        },
        {
            "shard_id": 1,
            "host": "localhost", 
            "port": 5433,
            "database": "auriel_ai_shard_1",
            "max_connections": 100,
            "is_primary": True
        }
    ]
    
    # Initialize routing
    await routing.initialize_routing(shard_configs)
    
    # Example query routing
    decision = await routing.route_query(
        query="SELECT * FROM videos WHERE user_id = $1",
        table_name="videos",
        routing_key="user_123"
    )
    
    print(f"Query routed to shard {decision.shard_id} with confidence {decision.confidence_score}")
    print(f"Reasoning: {decision.reasoning}")
    
    # Get statistics
    stats = await routing.get_routing_statistics()
    print(f"Managing {stats['total_shards']} shards with {stats['healthy_shards']} healthy")
    
    # Cleanup
    await routing.cleanup_resources()


if __name__ == "__main__":
    asyncio.run(main())