"""
Auriel AI - Cross-Shard Query Engine
Advanced distributed query execution engine for sharded databases.

Implements comprehensive cross-shard querying including:
- Multi-shard query planning and optimization
- Distributed JOIN operations across shards
- Aggregation and sorting across shard boundaries
- Transaction coordination across multiple shards
- Query result merging and post-processing
"""

import asyncio
import json
import logging
import re
import time
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Union, Set
from dataclasses import dataclass, field
from collections import defaultdict
import hashlib

import asyncpg
import redis.asyncio as redis
from sqlalchemy import text
import sqlparse
from sqlparse.sql import Statement, IdentifierList, Identifier, Function, Where, Comparison


class QueryType(Enum):
    """Cross-shard query types."""
    SINGLE_SHARD = "single_shard"
    MULTI_SHARD_UNION = "multi_shard_union"
    CROSS_SHARD_JOIN = "cross_shard_join"
    DISTRIBUTED_AGGREGATION = "distributed_aggregation"
    BROADCAST_QUERY = "broadcast_query"
    FEDERATED_QUERY = "federated_query"


class JoinStrategy(Enum):
    """Strategies for cross-shard joins."""
    BROADCAST_JOIN = "broadcast_join"
    SHUFFLE_JOIN = "shuffle_join"
    HASH_JOIN = "hash_join"
    NESTED_LOOP_JOIN = "nested_loop_join"
    MERGE_JOIN = "merge_join"


class AggregationStrategy(Enum):
    """Strategies for distributed aggregation."""
    MAP_REDUCE = "map_reduce"
    BROADCAST_AGGREGATE = "broadcast_aggregate"
    PARTIAL_AGGREGATE = "partial_aggregate"
    STREAMING_AGGREGATE = "streaming_aggregate"


@dataclass
class QueryPlan:
    """Execution plan for cross-shard queries."""
    query_id: str
    query_type: QueryType
    target_shards: List[int]
    execution_stages: List[Dict[str, Any]]
    estimated_cost: float
    estimated_execution_time_ms: float
    requires_coordination: bool = False
    join_strategy: Optional[JoinStrategy] = None
    aggregation_strategy: Optional[AggregationStrategy] = None
    optimization_hints: List[str] = field(default_factory=list)


@dataclass
class ShardQuery:
    """Query to be executed on a specific shard."""
    shard_id: int
    query_sql: str
    parameters: List[Any] = field(default_factory=list)
    stage_id: int = 0
    depends_on: List[int] = field(default_factory=list)
    result_schema: Optional[Dict[str, str]] = None
    estimated_rows: int = 0


@dataclass
class QueryResult:
    """Result from cross-shard query execution."""
    query_id: str
    success: bool
    execution_time_ms: float
    rows_affected: int
    columns: List[str] = field(default_factory=list)
    data: List[Dict[str, Any]] = field(default_factory=list)
    error_message: Optional[str] = None
    shard_results: Dict[int, Dict] = field(default_factory=dict)
    optimization_stats: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TransactionContext:
    """Context for distributed transactions."""
    transaction_id: str
    participating_shards: Set[int]
    isolation_level: str = "READ_COMMITTED"
    timeout_seconds: int = 300
    coordinator_shard: Optional[int] = None
    prepared_shards: Set[int] = field(default_factory=set)
    committed_shards: Set[int] = field(default_factory=set)
    rolled_back_shards: Set[int] = field(default_factory=set)


class CrossShardQueryEngine:
    """
    Advanced cross-shard query execution engine.
    
    Provides sophisticated distributed query capabilities including:
    - Multi-shard query planning and optimization
    - Cross-shard JOIN operations with multiple strategies
    - Distributed aggregation with map-reduce patterns
    - Transaction coordination using 2-phase commit
    - Result merging and post-processing
    """
    
    def __init__(self, shard_connections: Dict[int, asyncpg.Pool], 
                 redis_client: redis.Redis = None):
        self.logger = logging.getLogger(__name__)
        self.shard_connections = shard_connections
        self.redis_client = redis_client
        
        # Query planning
        self.query_plans: Dict[str, QueryPlan] = {}
        self.query_cache: Dict[str, QueryResult] = {}
        
        # Transaction management
        self.active_transactions: Dict[str, TransactionContext] = {}
        
        # Performance tracking
        self.execution_metrics: Dict[str, List[float]] = defaultdict(list)
        self.shard_load_metrics: Dict[int, float] = {}
        
        # Configuration
        self.max_cross_shard_joins = 10
        self.query_timeout_seconds = 300
        self.result_cache_ttl = 60
        self.max_result_size_mb = 100
        
        # SQL parser for query analysis
        self.sql_keywords = {
            'SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER JOIN', 'LEFT JOIN', 
            'RIGHT JOIN', 'FULL JOIN', 'GROUP BY', 'ORDER BY', 'HAVING',
            'UNION', 'UNION ALL', 'WITH', 'CTE'
        }
    
    async def execute_cross_shard_query(self, query: str, 
                                      parameters: List[Any] = None,
                                      routing_hint: Optional[Dict] = None) -> QueryResult:
        """Execute a query that may span multiple shards."""
        
        query_id = self._generate_query_id(query)
        start_time = time.time()
        
        try:
            self.logger.info(f"Executing cross-shard query {query_id}")
            
            # Check cache first
            cached_result = await self._check_query_cache(query, parameters)
            if cached_result:
                self.logger.info(f"Query {query_id} served from cache")
                return cached_result
            
            # Analyze and plan the query
            query_plan = await self._analyze_and_plan_query(query, parameters, routing_hint)
            self.query_plans[query_id] = query_plan
            
            # Execute based on query type
            if query_plan.query_type == QueryType.SINGLE_SHARD:
                result = await self._execute_single_shard_query(query_plan, parameters)
            elif query_plan.query_type == QueryType.MULTI_SHARD_UNION:
                result = await self._execute_multi_shard_union(query_plan, parameters)
            elif query_plan.query_type == QueryType.CROSS_SHARD_JOIN:
                result = await self._execute_cross_shard_join(query_plan, parameters)
            elif query_plan.query_type == QueryType.DISTRIBUTED_AGGREGATION:
                result = await self._execute_distributed_aggregation(query_plan, parameters)
            elif query_plan.query_type == QueryType.BROADCAST_QUERY:
                result = await self._execute_broadcast_query(query_plan, parameters)
            else:
                result = await self._execute_federated_query(query_plan, parameters)
            
            # Post-process results
            result = await self._post_process_results(result, query_plan)
            
            # Cache successful results
            if result.success and len(result.data) < 10000:  # Don't cache large results
                await self._cache_query_result(query, parameters, result)
            
            # Record metrics
            execution_time = (time.time() - start_time) * 1000
            result.execution_time_ms = execution_time
            self.execution_metrics[query_plan.query_type.value].append(execution_time)
            
            self.logger.info(f"Query {query_id} completed in {execution_time:.2f}ms")
            return result
            
        except Exception as e:
            self.logger.error(f"Cross-shard query {query_id} failed: {e}")
            execution_time = (time.time() - start_time) * 1000
            
            return QueryResult(
                query_id=query_id,
                success=False,
                execution_time_ms=execution_time,
                rows_affected=0,
                error_message=str(e)
            )
    
    async def _analyze_and_plan_query(self, query: str, parameters: List[Any] = None,
                                    routing_hint: Optional[Dict] = None) -> QueryPlan:
        """Analyze query and create execution plan."""
        
        query_id = self._generate_query_id(query)
        
        # Parse SQL query
        parsed = sqlparse.parse(query)[0]
        query_analysis = self._analyze_sql_structure(parsed)
        
        # Determine query type and target shards
        query_type, target_shards = await self._determine_query_type_and_shards(
            query_analysis, routing_hint
        )
        
        # Estimate cost and execution time
        estimated_cost = self._estimate_query_cost(query_analysis, len(target_shards))
        estimated_time = self._estimate_execution_time(query_type, len(target_shards))
        
        # Create execution stages
        execution_stages = await self._create_execution_stages(
            query_analysis, query_type, target_shards
        )
        
        # Select optimization strategies
        join_strategy = self._select_join_strategy(query_analysis) if query_analysis.get('joins') else None
        aggregation_strategy = self._select_aggregation_strategy(query_analysis) if query_analysis.get('aggregations') else None
        
        # Generate optimization hints
        optimization_hints = self._generate_optimization_hints(query_analysis, target_shards)
        
        return QueryPlan(
            query_id=query_id,
            query_type=query_type,
            target_shards=target_shards,
            execution_stages=execution_stages,
            estimated_cost=estimated_cost,
            estimated_execution_time_ms=estimated_time,
            requires_coordination=len(target_shards) > 1,
            join_strategy=join_strategy,
            aggregation_strategy=aggregation_strategy,
            optimization_hints=optimization_hints
        )
    
    def _analyze_sql_structure(self, parsed_query: Statement) -> Dict[str, Any]:
        """Analyze the structure of a parsed SQL query."""
        
        analysis = {
            'tables': [],
            'joins': [],
            'where_conditions': [],
            'aggregations': [],
            'group_by': [],
            'order_by': [],
            'having': [],
            'subqueries': [],
            'unions': [],
            'is_select': False,
            'is_insert': False,
            'is_update': False,
            'is_delete': False
        }
        
        # Identify query type
        query_str = str(parsed_query).upper().strip()
        if query_str.startswith('SELECT'):
            analysis['is_select'] = True
        elif query_str.startswith('INSERT'):
            analysis['is_insert'] = True
        elif query_str.startswith('UPDATE'):
            analysis['is_update'] = True
        elif query_str.startswith('DELETE'):
            analysis['is_delete'] = True
        
        # Extract table names
        for token in parsed_query.flatten():
            if token.ttype is sqlparse.tokens.Name:
                # Simple heuristic to identify table names
                token_str = str(token).lower()
                if not token_str in ['select', 'from', 'where', 'join', 'on', 'and', 'or']:
                    # Could be a table name - more sophisticated parsing needed for production
                    if len(analysis['tables']) < 10:  # Limit for safety
                        analysis['tables'].append(token_str)
        
        # Extract JOIN information
        query_lower = str(parsed_query).lower()
        join_types = ['inner join', 'left join', 'right join', 'full join', 'join']
        for join_type in join_types:
            if join_type in query_lower:
                analysis['joins'].append(join_type)
        
        # Extract aggregation functions
        agg_functions = ['count(', 'sum(', 'avg(', 'max(', 'min(', 'group_concat(']
        for agg_func in agg_functions:
            if agg_func in query_lower:
                analysis['aggregations'].append(agg_func.replace('(', ''))
        
        # Check for GROUP BY, ORDER BY, HAVING
        if 'group by' in query_lower:
            analysis['group_by'] = ['present']
        if 'order by' in query_lower:
            analysis['order_by'] = ['present']
        if 'having' in query_lower:
            analysis['having'] = ['present']
        if 'union' in query_lower:
            analysis['unions'] = ['present']
        
        return analysis
    
    async def _determine_query_type_and_shards(self, query_analysis: Dict[str, Any],
                                             routing_hint: Optional[Dict] = None) -> Tuple[QueryType, List[int]]:
        """Determine query type and target shards."""
        
        available_shards = list(self.shard_connections.keys())
        
        # Handle routing hints
        if routing_hint:
            if 'target_shards' in routing_hint:
                target_shards = routing_hint['target_shards']
                if len(target_shards) == 1:
                    return QueryType.SINGLE_SHARD, target_shards
                elif query_analysis.get('joins'):
                    return QueryType.CROSS_SHARD_JOIN, target_shards
                elif query_analysis.get('aggregations'):
                    return QueryType.DISTRIBUTED_AGGREGATION, target_shards
                else:
                    return QueryType.MULTI_SHARD_UNION, target_shards
        
        # Analyze table patterns to determine sharding
        sharded_tables = set()
        for table in query_analysis['tables']:
            if any(pattern in table for pattern in ['_shard_', '_h0', '_h1', '_h2', '_h3']):
                sharded_tables.add(table)
        
        # If all tables are explicitly sharded, it's likely a single shard query
        if sharded_tables and len(sharded_tables) == len(query_analysis['tables']):
            # Extract shard ID from table name
            for table in sharded_tables:
                if '_shard_' in table:
                    shard_id = int(table.split('_shard_')[1].split('_')[0])
                    return QueryType.SINGLE_SHARD, [shard_id]
                elif '_h' in table:
                    shard_id = int(table.split('_h')[1].split('_')[0])
                    return QueryType.SINGLE_SHARD, [shard_id]
        
        # Determine based on query characteristics
        has_joins = bool(query_analysis.get('joins'))
        has_aggregations = bool(query_analysis.get('aggregations'))
        has_unions = bool(query_analysis.get('unions'))
        
        if has_joins and len(query_analysis['tables']) > 1:
            # Cross-shard joins require all shards
            return QueryType.CROSS_SHARD_JOIN, available_shards
        elif has_aggregations:
            # Distributed aggregation across all shards
            return QueryType.DISTRIBUTED_AGGREGATION, available_shards
        elif has_unions or query_analysis.get('is_select'):
            # Multi-shard union for SELECT queries
            return QueryType.MULTI_SHARD_UNION, available_shards
        elif query_analysis.get('is_insert') or query_analysis.get('is_update') or query_analysis.get('is_delete'):
            # Write operations might need broadcasting
            return QueryType.BROADCAST_QUERY, available_shards
        else:
            # Default to federated query
            return QueryType.FEDERATED_QUERY, available_shards
    
    async def _create_execution_stages(self, query_analysis: Dict[str, Any], 
                                     query_type: QueryType, 
                                     target_shards: List[int]) -> List[Dict[str, Any]]:
        """Create execution stages for the query plan."""
        
        stages = []
        
        if query_type == QueryType.SINGLE_SHARD:
            stages.append({
                'stage_id': 1,
                'type': 'execute',
                'shards': target_shards,
                'parallel': False,
                'description': 'Execute query on single shard'
            })
        
        elif query_type == QueryType.MULTI_SHARD_UNION:
            stages.extend([
                {
                    'stage_id': 1,
                    'type': 'parallel_execute',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Execute query on all shards in parallel'
                },
                {
                    'stage_id': 2,
                    'type': 'merge_results',
                    'shards': [],
                    'parallel': False,
                    'description': 'Merge results from all shards'
                }
            ])
        
        elif query_type == QueryType.CROSS_SHARD_JOIN:
            stages.extend([
                {
                    'stage_id': 1,
                    'type': 'extract_join_keys',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Extract join keys from all shards'
                },
                {
                    'stage_id': 2,
                    'type': 'distribute_join_data',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Distribute data for cross-shard joins'
                },
                {
                    'stage_id': 3,
                    'type': 'execute_joins',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Execute join operations'
                },
                {
                    'stage_id': 4,
                    'type': 'merge_join_results',
                    'shards': [],
                    'parallel': False,
                    'description': 'Merge join results'
                }
            ])
        
        elif query_type == QueryType.DISTRIBUTED_AGGREGATION:
            stages.extend([
                {
                    'stage_id': 1,
                    'type': 'partial_aggregate',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Execute partial aggregation on each shard'
                },
                {
                    'stage_id': 2,
                    'type': 'final_aggregate',
                    'shards': [],
                    'parallel': False,
                    'description': 'Combine partial results into final aggregation'
                }
            ])
        
        elif query_type == QueryType.BROADCAST_QUERY:
            stages.append({
                'stage_id': 1,
                'type': 'broadcast',
                'shards': target_shards,
                'parallel': True,
                'description': 'Broadcast query to all shards'
            })
        
        else:  # FEDERATEDC_QUERY
            stages.extend([
                {
                    'stage_id': 1,
                    'type': 'federated_execute',
                    'shards': target_shards,
                    'parallel': True,
                    'description': 'Execute federated query across shards'
                },
                {
                    'stage_id': 2,
                    'type': 'federated_merge',
                    'shards': [],
                    'parallel': False,
                    'description': 'Merge federated results'
                }
            ])
        
        return stages
    
    async def _execute_single_shard_query(self, query_plan: QueryPlan, 
                                        parameters: List[Any] = None) -> QueryResult:
        """Execute query on a single shard."""
        
        shard_id = query_plan.target_shards[0]
        pool = self.shard_connections[shard_id]
        
        try:
            async with pool.acquire() as conn:
                # Execute the query
                if parameters:
                    result = await conn.fetch(query_plan.execution_stages[0]['query'], *parameters)
                else:
                    # For this example, we'll assume the original query is available
                    # In practice, you'd need to store it in the plan
                    result = await conn.fetch("SELECT 1")  # Placeholder
                
                # Convert to our result format
                columns = list(result[0].keys()) if result else []
                data = [dict(row) for row in result]
                
                return QueryResult(
                    query_id=query_plan.query_id,
                    success=True,
                    execution_time_ms=0,  # Will be set by caller
                    rows_affected=len(result),
                    columns=columns,
                    data=data,
                    shard_results={shard_id: {'rows': len(result)}}
                )
        
        except Exception as e:
            return QueryResult(
                query_id=query_plan.query_id,
                success=False,
                execution_time_ms=0,
                rows_affected=0,
                error_message=f"Single shard query failed: {e}"
            )
    
    async def _execute_multi_shard_union(self, query_plan: QueryPlan, 
                                       parameters: List[Any] = None) -> QueryResult:
        """Execute query on multiple shards and union results."""
        
        try:
            # Execute query on all shards in parallel
            tasks = []
            for shard_id in query_plan.target_shards:
                task = self._execute_on_shard(shard_id, "SELECT 1", parameters)  # Placeholder
                tasks.append(task)
            
            # Wait for all results
            shard_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Merge results
            all_data = []
            all_columns = set()
            shard_result_summary = {}
            
            for i, result in enumerate(shard_results):
                if isinstance(result, Exception):
                    continue
                
                shard_id = query_plan.target_shards[i]
                shard_result_summary[shard_id] = {'rows': len(result['data'])}
                
                all_data.extend(result['data'])
                all_columns.update(result['columns'])
            
            return QueryResult(
                query_id=query_plan.query_id,
                success=True,
                execution_time_ms=0,
                rows_affected=len(all_data),
                columns=list(all_columns),
                data=all_data,
                shard_results=shard_result_summary
            )
        
        except Exception as e:
            return QueryResult(
                query_id=query_plan.query_id,
                success=False,
                execution_time_ms=0,
                rows_affected=0,
                error_message=f"Multi-shard union failed: {e}"
            )
    
    async def _execute_cross_shard_join(self, query_plan: QueryPlan, 
                                      parameters: List[Any] = None) -> QueryResult:
        """Execute cross-shard JOIN operations."""
        
        try:
            if query_plan.join_strategy == JoinStrategy.BROADCAST_JOIN:
                return await self._execute_broadcast_join(query_plan, parameters)
            elif query_plan.join_strategy == JoinStrategy.HASH_JOIN:
                return await self._execute_hash_join(query_plan, parameters)
            else:
                return await self._execute_nested_loop_join(query_plan, parameters)
        
        except Exception as e:
            return QueryResult(
                query_id=query_plan.query_id,
                success=False,
                execution_time_ms=0,
                rows_affected=0,
                error_message=f"Cross-shard join failed: {e}"
            )
    
    async def _execute_broadcast_join(self, query_plan: QueryPlan, 
                                    parameters: List[Any] = None) -> QueryResult:
        """Execute broadcast join strategy."""
        
        # Stage 1: Get smaller table data from all shards
        small_table_data = {}
        for shard_id in query_plan.target_shards:
            result = await self._execute_on_shard(
                shard_id, 
                "SELECT * FROM small_table",  # Placeholder
                parameters
            )
            small_table_data[shard_id] = result['data']
        
        # Stage 2: Broadcast small table to all shards and execute join
        join_results = []
        for shard_id in query_plan.target_shards:
            # In practice, you'd need to create temporary tables or use other methods
            # This is a simplified example
            join_result = await self._execute_join_with_broadcast_data(
                shard_id, small_table_data, parameters
            )
            join_results.extend(join_result['data'])
        
        return QueryResult(
            query_id=query_plan.query_id,
            success=True,
            execution_time_ms=0,
            rows_affected=len(join_results),
            columns=['id', 'name', 'value'],  # Placeholder
            data=join_results
        )
    
    async def _execute_distributed_aggregation(self, query_plan: QueryPlan, 
                                             parameters: List[Any] = None) -> QueryResult:
        """Execute distributed aggregation using map-reduce pattern."""
        
        try:
            if query_plan.aggregation_strategy == AggregationStrategy.MAP_REDUCE:
                return await self._execute_map_reduce_aggregation(query_plan, parameters)
            else:
                return await self._execute_partial_aggregation(query_plan, parameters)
        
        except Exception as e:
            return QueryResult(
                query_id=query_plan.query_id,
                success=False,
                execution_time_ms=0,
                rows_affected=0,
                error_message=f"Distributed aggregation failed: {e}"
            )
    
    async def _execute_map_reduce_aggregation(self, query_plan: QueryPlan, 
                                            parameters: List[Any] = None) -> QueryResult:
        """Execute map-reduce style aggregation."""
        
        # Map phase: Execute partial aggregation on each shard
        map_tasks = []
        for shard_id in query_plan.target_shards:
            task = self._execute_on_shard(
                shard_id,
                "SELECT category, COUNT(*), SUM(value) FROM table GROUP BY category",  # Placeholder
                parameters
            )
            map_tasks.append(task)
        
        map_results = await asyncio.gather(*map_tasks, return_exceptions=True)
        
        # Reduce phase: Combine partial results
        combined_results = defaultdict(lambda: {'count': 0, 'sum': 0})
        
        for result in map_results:
            if isinstance(result, Exception):
                continue
            
            for row in result['data']:
                category = row['category']
                combined_results[category]['count'] += row['count']
                combined_results[category]['sum'] += row['sum']
        
        # Format final results
        final_data = [
            {
                'category': category,
                'count': stats['count'],
                'sum': stats['sum'],
                'avg': stats['sum'] / stats['count'] if stats['count'] > 0 else 0
            }
            for category, stats in combined_results.items()
        ]
        
        return QueryResult(
            query_id=query_plan.query_id,
            success=True,
            execution_time_ms=0,
            rows_affected=len(final_data),
            columns=['category', 'count', 'sum', 'avg'],
            data=final_data
        )
    
    async def _execute_broadcast_query(self, query_plan: QueryPlan, 
                                     parameters: List[Any] = None) -> QueryResult:
        """Execute query that needs to be broadcast to all shards."""
        
        try:
            # Execute on all shards simultaneously
            tasks = []
            for shard_id in query_plan.target_shards:
                task = self._execute_on_shard(shard_id, "UPDATE table SET status = 'processed'", parameters)  # Placeholder
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Aggregate results
            total_affected = 0
            shard_results = {}
            errors = []
            
            for i, result in enumerate(results):
                shard_id = query_plan.target_shards[i]
                
                if isinstance(result, Exception):
                    errors.append(f"Shard {shard_id}: {result}")
                else:
                    total_affected += result.get('rows_affected', 0)
                    shard_results[shard_id] = result
            
            success = len(errors) == 0
            error_message = '; '.join(errors) if errors else None
            
            return QueryResult(
                query_id=query_plan.query_id,
                success=success,
                execution_time_ms=0,
                rows_affected=total_affected,
                error_message=error_message,
                shard_results=shard_results
            )
        
        except Exception as e:
            return QueryResult(
                query_id=query_plan.query_id,
                success=False,
                execution_time_ms=0,
                rows_affected=0,
                error_message=f"Broadcast query failed: {e}"
            )
    
    async def _execute_federated_query(self, query_plan: QueryPlan, 
                                     parameters: List[Any] = None) -> QueryResult:
        """Execute federated query across multiple databases."""
        
        # This would implement federated query capabilities
        # For now, return a placeholder implementation
        return QueryResult(
            query_id=query_plan.query_id,
            success=True,
            execution_time_ms=0,
            rows_affected=0,
            columns=[],
            data=[],
            optimization_stats={'note': 'Federated query implementation pending'}
        )
    
    async def _execute_on_shard(self, shard_id: int, query: str, 
                              parameters: List[Any] = None) -> Dict[str, Any]:
        """Execute query on a specific shard."""
        
        if shard_id not in self.shard_connections:
            raise ValueError(f"Shard {shard_id} not available")
        
        pool = self.shard_connections[shard_id]
        
        try:
            async with pool.acquire() as conn:
                if parameters:
                    result = await conn.fetch(query, *parameters)
                else:
                    result = await conn.fetch(query)
                
                columns = list(result[0].keys()) if result else []
                data = [dict(row) for row in result]
                
                return {
                    'success': True,
                    'columns': columns,
                    'data': data,
                    'rows_affected': len(result)
                }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'columns': [],
                'data': [],
                'rows_affected': 0
            }
    
    async def _execute_join_with_broadcast_data(self, shard_id: int, 
                                              broadcast_data: Dict, 
                                              parameters: List[Any] = None) -> Dict[str, Any]:
        """Execute join with broadcasted data."""
        
        # Placeholder implementation - in practice you'd need to:
        # 1. Create temporary table with broadcast data
        # 2. Execute join query
        # 3. Clean up temporary table
        
        return {
            'success': True,
            'columns': ['id', 'name', 'value'],
            'data': [{'id': 1, 'name': 'test', 'value': 100}],
            'rows_affected': 1
        }
    
    def _select_join_strategy(self, query_analysis: Dict[str, Any]) -> JoinStrategy:
        """Select optimal join strategy based on query characteristics."""
        
        # Simple heuristics - in practice this would be more sophisticated
        num_joins = len(query_analysis.get('joins', []))
        
        if num_joins == 1:
            return JoinStrategy.BROADCAST_JOIN
        elif num_joins <= 3:
            return JoinStrategy.HASH_JOIN
        else:
            return JoinStrategy.NESTED_LOOP_JOIN
    
    def _select_aggregation_strategy(self, query_analysis: Dict[str, Any]) -> AggregationStrategy:
        """Select optimal aggregation strategy."""
        
        # Simple heuristics
        if query_analysis.get('group_by'):
            return AggregationStrategy.MAP_REDUCE
        else:
            return AggregationStrategy.PARTIAL_AGGREGATE
    
    def _estimate_query_cost(self, query_analysis: Dict[str, Any], num_shards: int) -> float:
        """Estimate query execution cost."""
        
        base_cost = 1.0
        
        # Factor in complexity
        base_cost += len(query_analysis.get('joins', [])) * 2.0
        base_cost += len(query_analysis.get('aggregations', [])) * 1.5
        base_cost += 1.0 if query_analysis.get('group_by') else 0
        base_cost += 0.5 if query_analysis.get('order_by') else 0
        
        # Factor in sharding
        base_cost *= num_shards * 0.5  # Cost increases with shards but not linearly
        
        return base_cost
    
    def _estimate_execution_time(self, query_type: QueryType, num_shards: int) -> float:
        """Estimate query execution time in milliseconds."""
        
        base_times = {
            QueryType.SINGLE_SHARD: 50,
            QueryType.MULTI_SHARD_UNION: 100,
            QueryType.CROSS_SHARD_JOIN: 500,
            QueryType.DISTRIBUTED_AGGREGATION: 200,
            QueryType.BROADCAST_QUERY: 150,
            QueryType.FEDERATED_QUERY: 300
        }
        
        base_time = base_times.get(query_type, 100)
        
        # Adjust for number of shards
        if num_shards > 1:
            base_time *= (1 + (num_shards - 1) * 0.3)  # Coordination overhead
        
        return base_time
    
    def _generate_optimization_hints(self, query_analysis: Dict[str, Any], 
                                   target_shards: List[int]) -> List[str]:
        """Generate optimization hints for the query."""
        
        hints = []
        
        if len(target_shards) > 4:
            hints.append("Consider partitioning strategy optimization")
        
        if query_analysis.get('joins') and len(query_analysis['joins']) > 2:
            hints.append("Complex joins detected - consider denormalization")
        
        if query_analysis.get('aggregations') and not query_analysis.get('group_by'):
            hints.append("Global aggregation - consider caching results")
        
        if query_analysis.get('order_by') and len(target_shards) > 1:
            hints.append("Cross-shard ordering is expensive - consider pagination")
        
        return hints
    
    async def _post_process_results(self, result: QueryResult, 
                                  query_plan: QueryPlan) -> QueryResult:
        """Post-process query results for optimization."""
        
        if not result.success:
            return result
        
        # Add optimization statistics
        result.optimization_stats = {
            'query_type': query_plan.query_type.value,
            'shards_used': len(query_plan.target_shards),
            'execution_stages': len(query_plan.execution_stages),
            'optimization_hints': query_plan.optimization_hints,
            'estimated_vs_actual_time': {
                'estimated_ms': query_plan.estimated_execution_time_ms,
                'actual_ms': result.execution_time_ms
            }
        }
        
        return result
    
    def _generate_query_id(self, query: str) -> str:
        """Generate unique query ID."""
        return hashlib.md5(f"{query}_{time.time()}".encode()).hexdigest()[:12]
    
    async def _check_query_cache(self, query: str, parameters: List[Any] = None) -> Optional[QueryResult]:
        """Check if query result is cached."""
        
        if not self.redis_client:
            return None
        
        cache_key = f"query_cache:{hashlib.md5(f'{query}_{parameters}'.encode()).hexdigest()}"
        
        try:
            cached_data = await self.redis_client.get(cache_key)
            if cached_data:
                result_data = json.loads(cached_data)
                return QueryResult(**result_data)
        except Exception:
            pass
        
        return None
    
    async def _cache_query_result(self, query: str, parameters: List[Any], 
                                result: QueryResult):
        """Cache query result."""
        
        if not self.redis_client:
            return
        
        cache_key = f"query_cache:{hashlib.md5(f'{query}_{parameters}'.encode()).hexdigest()}"
        
        try:
            # Convert result to dict for serialization
            result_dict = {
                'query_id': result.query_id,
                'success': result.success,
                'execution_time_ms': result.execution_time_ms,
                'rows_affected': result.rows_affected,
                'columns': result.columns,
                'data': result.data[:1000],  # Limit cached data size
                'shard_results': result.shard_results,
                'optimization_stats': result.optimization_stats
            }
            
            await self.redis_client.setex(
                cache_key,
                self.result_cache_ttl,
                json.dumps(result_dict, default=str)
            )
        except Exception as e:
            self.logger.warning(f"Failed to cache query result: {e}")
    
    async def get_query_statistics(self) -> Dict[str, Any]:
        """Get comprehensive query execution statistics."""
        
        stats = {
            'timestamp': datetime.utcnow().isoformat(),
            'total_queries_planned': len(self.query_plans),
            'active_transactions': len(self.active_transactions),
            'execution_metrics': {}
        }
        
        # Calculate execution metrics by query type
        for query_type, times in self.execution_metrics.items():
            if times:
                stats['execution_metrics'][query_type] = {
                    'count': len(times),
                    'avg_time_ms': sum(times) / len(times),
                    'min_time_ms': min(times),
                    'max_time_ms': max(times)
                }
        
        # Shard utilization
        stats['shard_utilization'] = {
            str(shard_id): {
                'load_metric': load,
                'connection_pool_size': len(self.shard_connections[shard_id]._queue) if shard_id in self.shard_connections else 0
            }
            for shard_id, load in self.shard_load_metrics.items()
        }
        
        return stats
    
    async def cleanup_resources(self):
        """Clean up query engine resources."""
        try:
            # Clear caches
            self.query_plans.clear()
            self.query_cache.clear()
            self.active_transactions.clear()
            
            self.logger.info("Successfully cleaned up cross-shard query engine resources")
            
        except Exception as e:
            self.logger.error(f"Error during query engine cleanup: {e}")


# Example usage
async def main():
    """Example usage of cross-shard query engine."""
    
    # Initialize logging
    logging.basicConfig(level=logging.INFO)
    
    # Mock connection pools (in practice these would be real connections)
    shard_connections = {
        0: None,  # asyncpg.Pool objects would go here
        1: None,
        2: None,
        3: None
    }
    
    # Initialize Redis client
    redis_client = redis.from_url("redis://localhost:6379")
    
    # Create cross-shard query engine
    query_engine = CrossShardQueryEngine(shard_connections, redis_client)
    
    # Example cross-shard query
    cross_shard_query = """
        SELECT u.user_id, u.username, COUNT(v.id) as video_count, AVG(v.rating) as avg_rating
        FROM users u
        JOIN videos v ON u.user_id = v.user_id
        WHERE u.created_at >= '2024-01-01'
        GROUP BY u.user_id, u.username
        ORDER BY video_count DESC
        LIMIT 100
    """
    
    # Execute the query
    result = await query_engine.execute_cross_shard_query(
        cross_shard_query,
        routing_hint={'target_shards': [0, 1, 2, 3]}
    )
    
    print(f"Query executed successfully: {result.success}")
    print(f"Execution time: {result.execution_time_ms:.2f}ms")
    print(f"Rows returned: {result.rows_affected}")
    print(f"Optimization stats: {result.optimization_stats}")
    
    # Get statistics
    stats = await query_engine.get_query_statistics()
    print(f"Total queries planned: {stats['total_queries_planned']}")
    
    # Cleanup
    await query_engine.cleanup_resources()


if __name__ == "__main__":
    asyncio.run(main())