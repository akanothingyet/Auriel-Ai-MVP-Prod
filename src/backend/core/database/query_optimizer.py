"""
Database Query Optimizer - Advanced query optimization and performance monitoring
===============================================================================

Provides intelligent query plan analysis, index optimization recommendations,
materialized view management, and query rewriting for optimal performance.
"""

import logging
import time
import json
import hashlib
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import re
import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor

# Import existing database infrastructure
from .postgres_config import PostgreSQLConfig
from ..cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class QueryComplexity(Enum):
    """Query complexity levels"""
    SIMPLE = "simple"        # Single table, basic WHERE
    MODERATE = "moderate"    # Multi-table JOINs, aggregations
    COMPLEX = "complex"      # Nested queries, CTEs, window functions
    CRITICAL = "critical"    # Heavy analytics, large dataset queries


class OptimizationStrategy(Enum):
    """Query optimization strategies"""
    INDEX_ONLY = "index_only"
    REWRITE = "rewrite"
    MATERIALIZE = "materialize"
    PARTITION = "partition"
    PARALLEL = "parallel"


@dataclass
class QueryPlan:
    """Query execution plan analysis results"""
    query_hash: str
    original_query: str
    execution_time_ms: float
    planning_time_ms: float
    total_cost: float
    rows_returned: int
    plan_nodes: List[Dict[str, Any]]
    index_usage: List[str]
    table_scans: List[str]
    suggestions: List[str] = field(default_factory=list)
    complexity: QueryComplexity = QueryComplexity.SIMPLE


@dataclass
class IndexRecommendation:
    """Index optimization recommendation"""
    table_name: str
    column_names: List[str]
    index_type: str  # btree, gin, gist, hash, bloom
    reasoning: str
    estimated_benefit: float  # 0.0 to 1.0
    creation_cost: str
    maintenance_cost: str


@dataclass
class MaterializedViewSpec:
    """Materialized view specification"""
    view_name: str
    base_query: str
    refresh_strategy: str  # manual, scheduled, incremental
    refresh_interval: str  # cron expression
    dependencies: List[str]  # source tables
    estimated_size: str
    access_patterns: List[str]


class DatabaseQueryOptimizer:
    """
    Advanced database query optimizer with intelligent analysis,
    recommendation engine, and automated optimization capabilities.
    """
    
    def __init__(self, db_config: PostgreSQLConfig, redis_cache: Optional[RedisCache] = None):
        self.db_config = db_config
        self.redis_cache = redis_cache
        
        # Query plan cache
        self.plan_cache: Dict[str, QueryPlan] = {}
        
        # Performance tracking
        self.query_stats = {
            'total_queries_analyzed': 0,
            'slow_queries_detected': 0,
            'optimizations_applied': 0,
            'avg_improvement_percent': 0.0,
            'indexes_created': 0,
            'materialized_views_created': 0
        }
        
        # Optimization thresholds
        self.SLOW_QUERY_THRESHOLD_MS = 1000  # 1 second
        self.EXPENSIVE_QUERY_COST = 10000.0
        self.HIGH_SCAN_RATIO = 0.1  # 10% of table scanned
        
        # Common optimization patterns
        self.optimization_patterns = self._load_optimization_patterns()
        
        # Initialize optimizer
        self._initialize_optimizer()
        
        logger.info("DatabaseQueryOptimizer initialized")
    
    def _initialize_optimizer(self):
        """Initialize the query optimizer"""
        try:
            # Create optimizer schema if not exists
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS query_optimizer
                """)
                
                # Create query performance tracking table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_optimizer.query_performance (
                        id SERIAL PRIMARY KEY,
                        query_hash VARCHAR(64) UNIQUE NOT NULL,
                        query_text TEXT NOT NULL,
                        execution_time_ms FLOAT NOT NULL,
                        planning_time_ms FLOAT NOT NULL,
                        total_cost FLOAT NOT NULL,
                        rows_returned INTEGER NOT NULL,
                        optimization_applied BOOLEAN DEFAULT FALSE,
                        optimization_type VARCHAR(50),
                        improvement_percent FLOAT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create index recommendations table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_optimizer.index_recommendations (
                        id SERIAL PRIMARY KEY,
                        table_name VARCHAR(255) NOT NULL,
                        column_names TEXT[] NOT NULL,
                        index_type VARCHAR(50) NOT NULL,
                        reasoning TEXT NOT NULL,
                        estimated_benefit FLOAT NOT NULL,
                        creation_cost VARCHAR(50),
                        maintenance_cost VARCHAR(50),
                        status VARCHAR(20) DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        applied_at TIMESTAMP
                    )
                """)
                
                # Create materialized views tracking table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_optimizer.materialized_views (
                        id SERIAL PRIMARY KEY,
                        view_name VARCHAR(255) UNIQUE NOT NULL,
                        base_query TEXT NOT NULL,
                        refresh_strategy VARCHAR(50) NOT NULL,
                        refresh_interval VARCHAR(100),
                        dependencies TEXT[] NOT NULL,
                        estimated_size VARCHAR(50),
                        last_refresh TIMESTAMP,
                        access_count INTEGER DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes for optimizer tables
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_perf_hash 
                    ON query_optimizer.query_performance(query_hash)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_perf_time 
                    ON query_optimizer.query_performance(execution_time_ms DESC)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_index_recommendations_table 
                    ON query_optimizer.index_recommendations(table_name, status)
                """)
                
        except Exception as e:
            logger.error(f"Error initializing query optimizer: {e}")
            raise
    
    def _load_optimization_patterns(self) -> Dict[str, Any]:
        """Load common query optimization patterns"""
        return {
            # N+1 query detection
            'n_plus_one': {
                'pattern': r'SELECT.*FROM.*WHERE.*IN\s*\(\s*SELECT',
                'suggestion': 'Consider using JOIN instead of IN subquery',
                'rewrite_template': 'Replace IN subquery with INNER JOIN'
            },
            
            # Unnecessary ORDER BY in subqueries
            'subquery_order_by': {
                'pattern': r'\(\s*SELECT.*ORDER\s+BY.*\)\s*(?!LIMIT)',
                'suggestion': 'Remove ORDER BY from subquery without LIMIT',
                'rewrite_template': 'Remove ORDER BY clause from subquery'
            },
            
            # SELECT * usage
            'select_star': {
                'pattern': r'SELECT\s+\*\s+FROM',
                'suggestion': 'Specify explicit columns instead of SELECT *',
                'rewrite_template': 'Replace * with specific column names'
            },
            
            # LIKE with leading wildcard
            'like_leading_wildcard': {
                'pattern': r"LIKE\s+['\"]%",
                'suggestion': 'Leading wildcards prevent index usage',
                'rewrite_template': 'Consider full-text search or trigram indexes'
            },
            
            # OR conditions that can be optimized
            'or_conditions': {
                'pattern': r'WHERE.*OR.*OR',
                'suggestion': 'Multiple OR conditions may benefit from UNION',
                'rewrite_template': 'Consider UNION for better index usage'
            },
            
            # Function calls in WHERE clause
            'function_in_where': {
                'pattern': r'WHERE\s+\w+\([^)]*\)\s*[=<>]',
                'suggestion': 'Function calls in WHERE prevent index usage',
                'rewrite_template': 'Consider functional indexes or query rewriting'
            }
        }
    
    def analyze_query_plan(self, query: str, params: Optional[Tuple] = None) -> QueryPlan:
        """
        Analyze query execution plan and provide optimization recommendations
        
        Args:
            query: SQL query to analyze
            params: Query parameters
            
        Returns:
            QueryPlan with analysis results and recommendations
        """
        query_hash = self._hash_query(query)
        
        # Check cache first
        if query_hash in self.plan_cache:
            cached_plan = self.plan_cache[query_hash]
            logger.debug(f"Using cached query plan for query hash: {query_hash}")
            return cached_plan
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get query execution plan
                explain_query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}"
                
                start_time = time.time()
                cursor.execute(explain_query, params or ())
                execution_time = (time.time() - start_time) * 1000
                
                plan_result = cursor.fetchone()[0][0]  # JSON result
                
                # Extract plan information
                plan_analysis = self._analyze_plan_nodes(plan_result)
                
                # Determine query complexity
                complexity = self._determine_query_complexity(query, plan_analysis)
                
                # Generate optimization suggestions
                suggestions = self._generate_optimization_suggestions(query, plan_analysis)
                
                # Create QueryPlan object
                query_plan = QueryPlan(
                    query_hash=query_hash,
                    original_query=query,
                    execution_time_ms=plan_result.get('Actual Total Time', 0),
                    planning_time_ms=plan_result.get('Planning Time', 0),
                    total_cost=plan_result.get('Total Cost', 0),
                    rows_returned=plan_result.get('Actual Rows', 0),
                    plan_nodes=plan_analysis['nodes'],
                    index_usage=plan_analysis['indexes_used'],
                    table_scans=plan_analysis['table_scans'],
                    suggestions=suggestions,
                    complexity=complexity
                )
                
                # Cache the plan
                self.plan_cache[query_hash] = query_plan
                
                # Store in database for historical analysis
                self._store_query_performance(query_plan)
                
                # Update statistics
                self.query_stats['total_queries_analyzed'] += 1
                if query_plan.execution_time_ms > self.SLOW_QUERY_THRESHOLD_MS:
                    self.query_stats['slow_queries_detected'] += 1
                
                return query_plan
                
        except Exception as e:
            logger.error(f"Error analyzing query plan: {e}")
            # Return basic plan with error info
            return QueryPlan(
                query_hash=query_hash,
                original_query=query,
                execution_time_ms=0,
                planning_time_ms=0,
                total_cost=0,
                rows_returned=0,
                plan_nodes=[],
                index_usage=[],
                table_scans=[],
                suggestions=[f"Error analyzing query: {str(e)}"]
            )
    
    def _analyze_plan_nodes(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze query plan nodes for optimization opportunities"""
        analysis = {
            'nodes': [],
            'indexes_used': [],
            'table_scans': [],
            'join_types': [],
            'sort_operations': [],
            'aggregate_operations': []
        }
        
        def traverse_nodes(node: Dict[str, Any]):
            """Recursively traverse plan nodes"""
            analysis['nodes'].append(node)
            
            node_type = node.get('Node Type', '')
            
            # Track index usage
            if 'Index' in node_type:
                index_name = node.get('Index Name', 'unknown')
                analysis['indexes_used'].append(index_name)
            
            # Track table scans
            if node_type in ['Seq Scan', 'Parallel Seq Scan']:
                relation_name = node.get('Relation Name', 'unknown')
                analysis['table_scans'].append(relation_name)
            
            # Track join types
            if 'Join' in node_type:
                analysis['join_types'].append(node_type)
            
            # Track sort operations
            if 'Sort' in node_type:
                sort_key = node.get('Sort Key', [])
                analysis['sort_operations'].append({
                    'type': node_type,
                    'keys': sort_key,
                    'method': node.get('Sort Method', 'unknown')
                })
            
            # Track aggregates
            if node_type in ['Aggregate', 'HashAggregate', 'GroupAggregate']:
                analysis['aggregate_operations'].append(node_type)
            
            # Recursively analyze child nodes
            for child in node.get('Plans', []):
                traverse_nodes(child)
        
        # Start analysis from root node
        traverse_nodes(plan_data.get('Plan', {}))
        
        return analysis
    
    def _determine_query_complexity(self, query: str, plan_analysis: Dict[str, Any]) -> QueryComplexity:
        """Determine query complexity based on structure and plan"""
        query_lower = query.lower()
        
        # Count complexity indicators
        complexity_score = 0
        
        # Check for complex SQL features
        if 'with' in query_lower and 'as' in query_lower:  # CTEs
            complexity_score += 2
        
        if len(plan_analysis['join_types']) > 3:  # Multiple joins
            complexity_score += 2
        elif len(plan_analysis['join_types']) > 1:
            complexity_score += 1
        
        if 'window' in query_lower or 'over(' in query_lower:  # Window functions
            complexity_score += 2
        
        if len(plan_analysis['table_scans']) > 2:  # Multiple table scans
            complexity_score += 2
        elif len(plan_analysis['table_scans']) > 0:
            complexity_score += 1
        
        if 'subquery' in query_lower or query_lower.count('select') > 1:  # Subqueries
            complexity_score += 1
        
        if len(plan_analysis['aggregate_operations']) > 1:  # Multiple aggregations
            complexity_score += 1
        
        # Determine complexity level
        if complexity_score >= 6:
            return QueryComplexity.CRITICAL
        elif complexity_score >= 4:
            return QueryComplexity.COMPLEX
        elif complexity_score >= 2:
            return QueryComplexity.MODERATE
        else:
            return QueryComplexity.SIMPLE
    
    def _generate_optimization_suggestions(self, query: str, plan_analysis: Dict[str, Any]) -> List[str]:
        """Generate optimization suggestions based on query and plan analysis"""
        suggestions = []
        
        # Check for table scans
        if plan_analysis['table_scans']:
            for table in plan_analysis['table_scans']:
                suggestions.append(f"Consider adding indexes for table '{table}' to avoid sequential scans")
        
        # Check for expensive sorts
        for sort_op in plan_analysis['sort_operations']:
            if sort_op.get('method') == 'external merge':
                suggestions.append("Sort operation using disk - consider increasing work_mem or adding index")
        
        # Check for nested loops with large datasets
        nested_loops = [node for node in plan_analysis['nodes'] if node.get('Node Type') == 'Nested Loop']
        for loop in nested_loops:
            if loop.get('Actual Rows', 0) > 10000:
                suggestions.append("Large nested loop detected - consider hash join or index optimization")
        
        # Check query patterns
        query_lower = query.lower()
        for pattern_name, pattern_info in self.optimization_patterns.items():
            if re.search(pattern_info['pattern'], query_lower):
                suggestions.append(pattern_info['suggestion'])
        
        # Check for missing indexes based on WHERE conditions
        where_conditions = self._extract_where_conditions(query)
        for table, columns in where_conditions.items():
            if table in [scan['Relation Name'] for scan in plan_analysis['nodes'] if scan.get('Node Type') == 'Seq Scan']:
                suggestions.append(f"Consider adding index on {table}({', '.join(columns)}) for WHERE conditions")
        
        return suggestions
    
    def _extract_where_conditions(self, query: str) -> Dict[str, List[str]]:
        """Extract WHERE conditions to suggest indexes"""
        # This is a simplified extraction - a full parser would be more accurate
        conditions = {}
        
        # Basic regex patterns for WHERE conditions
        where_match = re.search(r'WHERE\s+(.+?)(?:\s+ORDER\s+BY|\s+GROUP\s+BY|\s+HAVING|\s+LIMIT|$)', query, re.IGNORECASE | re.DOTALL)
        
        if where_match:
            where_clause = where_match.group(1)
            
            # Extract column references (simplified)
            column_patterns = re.findall(r'(\w+)\.(\w+)\s*[=<>!]', where_clause)
            
            for table, column in column_patterns:
                if table not in conditions:
                    conditions[table] = []
                if column not in conditions[table]:
                    conditions[table].append(column)
        
        return conditions
    
    def recommend_indexes(self, table_name: Optional[str] = None) -> List[IndexRecommendation]:
        """
        Generate index recommendations based on query patterns and table statistics
        
        Args:
            table_name: Specific table to analyze, or None for all tables
            
        Returns:
            List of index recommendations
        """
        recommendations = []
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get table statistics and query patterns
                tables_to_analyze = [table_name] if table_name else self._get_active_tables(cursor)
                
                for table in tables_to_analyze:
                    # Analyze query patterns for this table
                    table_recommendations = self._analyze_table_queries(cursor, table)
                    recommendations.extend(table_recommendations)
                    
                    # Check for missing indexes based on foreign keys
                    fk_recommendations = self._recommend_foreign_key_indexes(cursor, table)
                    recommendations.extend(fk_recommendations)
                    
                    # Analyze sequential scans
                    seq_scan_recommendations = self._analyze_sequential_scans(cursor, table)
                    recommendations.extend(seq_scan_recommendations)
        
        except Exception as e:
            logger.error(f"Error generating index recommendations: {e}")
        
        # Sort by estimated benefit
        recommendations.sort(key=lambda x: x.estimated_benefit, reverse=True)
        
        return recommendations
    
    def _get_active_tables(self, cursor) -> List[str]:
        """Get list of active tables in the database"""
        cursor.execute("""
            SELECT tablename 
            FROM pg_tables 
            WHERE schemaname = 'public'
            AND tablename NOT LIKE 'pg_%'
            ORDER BY tablename
        """)
        
        return [row[0] for row in cursor.fetchall()]
    
    def _analyze_table_queries(self, cursor, table_name: str) -> List[IndexRecommendation]:
        """Analyze queries for specific table to recommend indexes"""
        recommendations = []
        
        # Get query patterns from performance log
        cursor.execute("""
            SELECT query_text, execution_time_ms, COUNT(*) as frequency
            FROM query_optimizer.query_performance
            WHERE query_text ILIKE %s
            AND execution_time_ms > %s
            GROUP BY query_text, execution_time_ms
            ORDER BY frequency DESC, execution_time_ms DESC
            LIMIT 20
        """, (f'%{table_name}%', self.SLOW_QUERY_THRESHOLD_MS))
        
        slow_queries = cursor.fetchall()
        
        for query_row in slow_queries:
            query_text = query_row[0]
            exec_time = query_row[1]
            frequency = query_row[2]
            
            # Extract potential index columns from WHERE clauses
            where_conditions = self._extract_where_conditions(query_text)
            
            if table_name in where_conditions:
                columns = where_conditions[table_name]
                
                # Calculate estimated benefit
                benefit = min(1.0, (exec_time / 1000.0) * (frequency / 100.0))
                
                recommendation = IndexRecommendation(
                    table_name=table_name,
                    column_names=columns,
                    index_type='btree',
                    reasoning=f"Frequently used in WHERE clauses (freq: {frequency}, avg time: {exec_time:.1f}ms)",
                    estimated_benefit=benefit,
                    creation_cost='Medium',
                    maintenance_cost='Low'
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _recommend_foreign_key_indexes(self, cursor, table_name: str) -> List[IndexRecommendation]:
        """Recommend indexes for foreign key columns"""
        recommendations = []
        
        cursor.execute("""
            SELECT 
                kcu.column_name,
                ccu.table_name AS foreign_table_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
            AND tc.table_name = %s
        """, (table_name,))
        
        foreign_keys = cursor.fetchall()
        
        for fk in foreign_keys:
            column_name = fk[0]
            foreign_table = fk[1]
            
            # Check if index already exists
            cursor.execute("""
                SELECT COUNT(*)
                FROM pg_indexes
                WHERE tablename = %s
                AND indexdef LIKE %s
            """, (table_name, f'%{column_name}%'))
            
            if cursor.fetchone()[0] == 0:  # No existing index
                recommendation = IndexRecommendation(
                    table_name=table_name,
                    column_names=[column_name],
                    index_type='btree',
                    reasoning=f"Foreign key to {foreign_table} - improves JOIN performance",
                    estimated_benefit=0.7,
                    creation_cost='Low',
                    maintenance_cost='Low'
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _analyze_sequential_scans(self, cursor, table_name: str) -> List[IndexRecommendation]:
        """Analyze sequential scans to recommend indexes"""
        recommendations = []
        
        cursor.execute("""
            SELECT seq_scan, seq_tup_read, idx_scan, idx_tup_fetch
            FROM pg_stat_user_tables
            WHERE relname = %s
        """, (table_name,))
        
        stats = cursor.fetchone()
        if not stats:
            return recommendations
        
        seq_scan, seq_tup_read, idx_scan, idx_tup_fetch = stats
        
        # High sequential scan ratio indicates missing indexes
        total_scans = seq_scan + (idx_scan or 0)
        if total_scans > 100 and seq_scan / total_scans > self.HIGH_SCAN_RATIO:
            
            # Get most commonly filtered columns
            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = %s
                AND column_name IN ('id', 'user_id', 'created_at', 'status', 'type')
                ORDER BY ordinal_position
            """, (table_name,))
            
            common_columns = cursor.fetchall()
            
            for column_row in common_columns:
                column_name = column_row[0]
                data_type = column_row[1]
                
                index_type = 'btree'
                if 'timestamp' in data_type or 'date' in data_type:
                    index_type = 'brin'  # More efficient for time-series data
                
                recommendation = IndexRecommendation(
                    table_name=table_name,
                    column_names=[column_name],
                    index_type=index_type,
                    reasoning=f"High sequential scan ratio ({seq_scan/total_scans:.1%}) on commonly filtered column",
                    estimated_benefit=0.6,
                    creation_cost='Medium',
                    maintenance_cost='Medium'
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def create_materialized_view(self, spec: MaterializedViewSpec) -> bool:
        """
        Create materialized view with refresh strategy
        
        Args:
            spec: MaterializedViewSpec with view definition
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.db_config.get_cursor() as cursor:
                # Create materialized view
                create_sql = f"""
                    CREATE MATERIALIZED VIEW {spec.view_name} AS
                    {spec.base_query}
                """
                
                cursor.execute(create_sql)
                
                # Create refresh index if needed
                cursor.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS {spec.view_name}_refresh_idx
                    ON {spec.view_name} (id)
                """)
                
                # Store view metadata
                cursor.execute("""
                    INSERT INTO query_optimizer.materialized_views 
                    (view_name, base_query, refresh_strategy, refresh_interval, dependencies, estimated_size)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    spec.view_name,
                    spec.base_query,
                    spec.refresh_strategy,
                    spec.refresh_interval,
                    spec.dependencies,
                    spec.estimated_size
                ))
                
                # Setup refresh schedule if needed
                if spec.refresh_strategy == 'scheduled':
                    self._schedule_view_refresh(spec.view_name, spec.refresh_interval)
                
                self.query_stats['materialized_views_created'] += 1
                logger.info(f"Created materialized view: {spec.view_name}")
                
                return True
                
        except Exception as e:
            logger.error(f"Error creating materialized view {spec.view_name}: {e}")
            return False
    
    def _schedule_view_refresh(self, view_name: str, interval: str):
        """Schedule materialized view refresh (placeholder for scheduler integration)"""
        # This would integrate with a job scheduler like Celery or cron
        logger.info(f"Scheduled refresh for {view_name} with interval: {interval}")
    
    def rewrite_query(self, query: str, optimization_strategy: OptimizationStrategy) -> str:
        """
        Rewrite query for better performance based on optimization strategy
        
        Args:
            query: Original SQL query
            optimization_strategy: Strategy to apply
            
        Returns:
            Optimized query string
        """
        optimized_query = query
        
        try:
            if optimization_strategy == OptimizationStrategy.REWRITE:
                optimized_query = self._apply_query_rewrites(query)
            elif optimization_strategy == OptimizationStrategy.INDEX_ONLY:
                optimized_query = self._optimize_for_index_only_scans(query)
            elif optimization_strategy == OptimizationStrategy.PARALLEL:
                optimized_query = self._add_parallel_hints(query)
            
            logger.info(f"Applied {optimization_strategy.value} optimization to query")
            
        except Exception as e:
            logger.error(f"Error rewriting query: {e}")
            return query  # Return original on error
        
        return optimized_query
    
    def _apply_query_rewrites(self, query: str) -> str:
        """Apply common query rewrite optimizations"""
        optimized = query
        
        # Replace IN subqueries with EXISTS where appropriate
        in_subquery_pattern = r'WHERE\s+(\w+)\s+IN\s*\(\s*SELECT\s+(\w+)\s+FROM\s+(\w+)([^)]*)\)'
        exists_replacement = r'WHERE EXISTS (SELECT 1 FROM \3 WHERE \3.\2 = \1\4)'
        optimized = re.sub(in_subquery_pattern, exists_replacement, optimized, flags=re.IGNORECASE)
        
        # Remove unnecessary ORDER BY in subqueries
        subquery_order_pattern = r'\(\s*SELECT([^)]+)ORDER\s+BY[^)]+\)\s*(?!LIMIT)'
        subquery_replacement = r'(SELECT\1)'
        optimized = re.sub(subquery_order_pattern, subquery_replacement, optimized, flags=re.IGNORECASE)
        
        # Convert DISTINCT with ORDER BY to window functions where possible
        distinct_order_pattern = r'SELECT\s+DISTINCT\s+(.+?)\s+FROM\s+(.+?)\s+ORDER\s+BY\s+(.+?)(?:\s+LIMIT|$)'
        if re.search(distinct_order_pattern, optimized, re.IGNORECASE | re.DOTALL):
            # This is a complex rewrite that would need more sophisticated parsing
            pass
        
        return optimized
    
    def _optimize_for_index_only_scans(self, query: str) -> str:
        """Optimize query to use index-only scans where possible"""
        # Add covering index hints or rewrite to include only indexed columns
        # This is a placeholder for more sophisticated index-only optimizations
        return query
    
    def _add_parallel_hints(self, query: str) -> str:
        """Add parallel execution hints to query"""
        # For PostgreSQL, this might involve setting parallel parameters
        if 'SELECT' in query.upper() and 'FROM' in query.upper():
            # Add parallel hint (PostgreSQL-specific)
            return f"/*+ Parallel(4) */ {query}"
        
        return query
    
    def _hash_query(self, query: str) -> str:
        """Generate hash for query caching"""
        normalized_query = re.sub(r'\s+', ' ', query.strip().lower())
        return hashlib.md5(normalized_query.encode()).hexdigest()
    
    def _store_query_performance(self, query_plan: QueryPlan):
        """Store query performance data for historical analysis"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO query_optimizer.query_performance 
                    (query_hash, query_text, execution_time_ms, planning_time_ms, 
                     total_cost, rows_returned)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (query_hash) DO UPDATE SET
                        execution_time_ms = EXCLUDED.execution_time_ms,
                        planning_time_ms = EXCLUDED.planning_time_ms,
                        total_cost = EXCLUDED.total_cost,
                        rows_returned = EXCLUDED.rows_returned,
                        last_seen = CURRENT_TIMESTAMP
                """, (
                    query_plan.query_hash,
                    query_plan.original_query,
                    query_plan.execution_time_ms,
                    query_plan.planning_time_ms,
                    query_plan.total_cost,
                    query_plan.rows_returned
                ))
        except Exception as e:
            logger.error(f"Error storing query performance: {e}")
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Get query optimization statistics"""
        stats = dict(self.query_stats)
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get top slow queries
                cursor.execute("""
                    SELECT query_hash, AVG(execution_time_ms) as avg_time, COUNT(*) as frequency
                    FROM query_optimizer.query_performance
                    WHERE execution_time_ms > %s
                    GROUP BY query_hash
                    ORDER BY avg_time DESC
                    LIMIT 10
                """, (self.SLOW_QUERY_THRESHOLD_MS,))
                
                stats['top_slow_queries'] = cursor.fetchall()
                
                # Get index recommendation summary
                cursor.execute("""
                    SELECT status, COUNT(*) as count
                    FROM query_optimizer.index_recommendations
                    GROUP BY status
                """)
                
                stats['index_recommendations_by_status'] = dict(cursor.fetchall())
                
                # Get materialized view summary
                cursor.execute("""
                    SELECT COUNT(*) as total_views,
                           SUM(access_count) as total_accesses
                    FROM query_optimizer.materialized_views
                """)
                
                view_stats = cursor.fetchone()
                if view_stats:
                    stats['materialized_views_total'] = view_stats[0]
                    stats['materialized_views_accesses'] = view_stats[1] or 0
        
        except Exception as e:
            logger.error(f"Error getting optimization stats: {e}")
        
        return stats
    
    def cleanup_old_performance_data(self, days_to_keep: int = 30):
        """Clean up old query performance data"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    DELETE FROM query_optimizer.query_performance
                    WHERE last_seen < CURRENT_TIMESTAMP - INTERVAL '%s days'
                """, (days_to_keep,))
                
                deleted_count = cursor.rowcount
                logger.info(f"Cleaned up {deleted_count} old query performance records")
                
        except Exception as e:
            logger.error(f"Error cleaning up performance data: {e}")


# Utility functions for common optimization tasks

def create_optimal_indexes_for_table(optimizer: DatabaseQueryOptimizer, table_name: str) -> List[str]:
    """Create optimal indexes for a table based on analysis"""
    recommendations = optimizer.recommend_indexes(table_name)
    created_indexes = []
    
    for rec in recommendations[:5]:  # Limit to top 5 recommendations
        if rec.estimated_benefit > 0.5:  # Only create if high benefit
            try:
                with optimizer.db_config.get_cursor() as cursor:
                    index_name = f"idx_{table_name}_{'_'.join(rec.column_names)}"
                    columns = ', '.join(rec.column_names)
                    
                    create_sql = f"""
                        CREATE INDEX CONCURRENTLY {index_name}
                        ON {table_name} USING {rec.index_type} ({columns})
                    """
                    
                    cursor.execute(create_sql)
                    created_indexes.append(index_name)
                    
                    logger.info(f"Created index: {index_name}")
                    
            except Exception as e:
                logger.error(f"Error creating index for {table_name}: {e}")
    
    return created_indexes


def optimize_common_queries(optimizer: DatabaseQueryOptimizer) -> Dict[str, str]:
    """Optimize common query patterns"""
    common_queries = {
        'video_analytics': """
            SELECT v.id, v.title, COUNT(va.id) as analysis_count
            FROM videos v
            LEFT JOIN video_analysis va ON v.id = va.video_id
            WHERE v.user_id = %s AND v.created_at > %s
            GROUP BY v.id, v.title
            ORDER BY v.created_at DESC
        """,
        
        'pattern_performance': """
            SELECT p.pattern_name, AVG(pi.confidence) as avg_confidence
            FROM patterns p
            JOIN pattern_instances pi ON p.id = pi.pattern_id
            WHERE pi.created_at > %s
            GROUP BY p.id, p.pattern_name
            HAVING COUNT(pi.id) > 10
            ORDER BY avg_confidence DESC
        """,
        
        'user_dashboard': """
            SELECT u.id, u.username, COUNT(v.id) as video_count,
                   AVG(vp.viral_score) as avg_viral_score
            FROM users u
            LEFT JOIN videos v ON u.id = v.user_id
            LEFT JOIN viral_predictions vp ON v.id = vp.video_id
            WHERE u.is_active = true
            GROUP BY u.id, u.username
            ORDER BY video_count DESC
        """
    }
    
    optimized_queries = {}
    
    for query_name, query in common_queries.items():
        try:
            optimized = optimizer.rewrite_query(query, OptimizationStrategy.REWRITE)
            optimized_queries[query_name] = optimized
        except Exception as e:
            logger.error(f"Error optimizing {query_name}: {e}")
            optimized_queries[query_name] = query
    
    return optimized_queries