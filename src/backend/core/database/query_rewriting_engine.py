"""
Query Rewriting Engine - Advanced SQL Query Optimization
======================================================

Intelligent query rewriting system that automatically optimizes SQL queries
for better performance by applying transformation rules, index suggestions,
and materialized view substitutions.
"""

import logging
import re
import time
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import json
from datetime import datetime

from .postgres_config import PostgreSQLConfig

logger = logging.getLogger(__name__)


class QueryType(Enum):
    """Types of SQL queries"""
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    WITH = "with"


class OptimizationRule(Enum):
    """Query optimization rules"""
    MATERIALIZE_SUBQUERY = "materialize_subquery"
    JOIN_ELIMINATION = "join_elimination"
    PREDICATE_PUSHDOWN = "predicate_pushdown"
    INDEX_HINT = "index_hint"
    MATERIALIZED_VIEW_SUBSTITUTION = "mv_substitution"
    LIMIT_PUSHDOWN = "limit_pushdown"
    DISTINCT_ELIMINATION = "distinct_elimination"
    UNION_TO_UNION_ALL = "union_to_union_all"


@dataclass
class QueryAnalysis:
    """Analysis results for a SQL query"""
    query_type: QueryType
    tables_accessed: Set[str]
    columns_accessed: Set[str]
    join_types: List[str]
    where_conditions: List[str]
    aggregations: List[str]
    subqueries: List[str]
    complexity_score: float
    estimated_cost: float
    potential_issues: List[str] = field(default_factory=list)


@dataclass
class OptimizationSuggestion:
    """A specific optimization suggestion for a query"""
    rule_type: OptimizationRule
    description: str
    original_query: str
    optimized_query: str
    estimated_improvement: float
    confidence: float
    impact: str  # low, medium, high


@dataclass
class QueryRewriteResult:
    """Result of query rewriting operation"""
    original_query: str
    rewritten_query: str
    optimizations_applied: List[OptimizationSuggestion]
    analysis: QueryAnalysis
    estimated_improvement: float
    execution_time_before: Optional[float] = None
    execution_time_after: Optional[float] = None
    actual_improvement: Optional[float] = None


class QueryRewritingEngine:
    """
    Advanced query rewriting engine that automatically optimizes SQL queries
    using pattern matching, cost-based analysis, and intelligent transformations.
    """
    
    def __init__(self, db_config: PostgreSQLConfig):
        self.db_config = db_config
        
        # Query analysis cache
        self.query_cache: Dict[str, QueryAnalysis] = {}
        self.optimization_cache: Dict[str, QueryRewriteResult] = {}
        
        # Performance statistics
        self.rewrite_stats = {
            'total_queries_analyzed': 0,
            'total_queries_optimized': 0,
            'total_optimizations_applied': 0,
            'avg_improvement_percent': 0.0,
            'cache_hit_rate': 0.0
        }
        
        # Available materialized views (loaded dynamically)
        self.available_materialized_views: Dict[str, Dict[str, Any]] = {}
        
        # Common table patterns for optimization
        self.table_relationships: Dict[str, List[str]] = {}
        
        # Index information cache
        self.index_cache: Dict[str, List[Dict[str, Any]]] = {}
        
        # Initialize engine
        self._initialize_engine()
        
        logger.info("QueryRewritingEngine initialized")
    
    def _initialize_engine(self):
        """Initialize the query rewriting engine"""
        try:
            # Load available materialized views
            self._load_materialized_views()
            
            # Load table relationships
            self._load_table_relationships()
            
            # Load index information
            self._load_index_information()
            
            # Create rewrite history table
            self._create_rewrite_history_table()
            
        except Exception as e:
            logger.error(f"Error initializing query rewriting engine: {e}")
            raise
    
    def _create_rewrite_history_table(self):
        """Create table to track query rewrite history"""
        try:
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS query_optimizer
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS query_optimizer.rewrite_history (
                        id SERIAL PRIMARY KEY,
                        original_query_hash VARCHAR(64) NOT NULL,
                        original_query TEXT NOT NULL,
                        rewritten_query TEXT NOT NULL,
                        optimizations_applied JSONB NOT NULL DEFAULT '[]',
                        estimated_improvement FLOAT,
                        actual_improvement FLOAT,
                        execution_time_before FLOAT,
                        execution_time_after FLOAT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        created_by VARCHAR(100) DEFAULT 'query_rewriter'
                    )
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_rewrite_history_hash 
                    ON query_optimizer.rewrite_history(original_query_hash)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_rewrite_history_created 
                    ON query_optimizer.rewrite_history(created_at DESC)
                """)
                
        except Exception as e:
            logger.error(f"Error creating rewrite history table: {e}")
    
    def _load_materialized_views(self):
        """Load information about available materialized views"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Load from materialized view manager if available
                cursor.execute("""
                    SELECT view_name, base_query, dependencies, access_patterns
                    FROM mv_manager.view_metadata
                    WHERE status = 'active'
                """)
                
                for row in cursor.fetchall():
                    view_name, base_query, dependencies, access_patterns = row
                    self.available_materialized_views[view_name] = {
                        'base_query': base_query,
                        'dependencies': dependencies,
                        'access_patterns': access_patterns or []
                    }
                
                logger.info(f"Loaded {len(self.available_materialized_views)} materialized views for query rewriting")
                
        except Exception as e:
            logger.warning(f"Could not load materialized views: {e}")
    
    def _load_table_relationships(self):
        """Load table relationship information from database schema"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Get foreign key relationships
                cursor.execute("""
                    SELECT 
                        tc.table_name as source_table,
                        ccu.table_name as target_table,
                        tc.constraint_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.constraint_column_usage ccu 
                        ON tc.constraint_name = ccu.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = 'public'
                """)
                
                for row in cursor.fetchall():
                    source_table, target_table, constraint_name = row
                    
                    if source_table not in self.table_relationships:
                        self.table_relationships[source_table] = []
                    
                    self.table_relationships[source_table].append(target_table)
                
                logger.info(f"Loaded relationships for {len(self.table_relationships)} tables")
                
        except Exception as e:
            logger.warning(f"Could not load table relationships: {e}")
    
    def _load_index_information(self):
        """Load index information for optimization hints"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT 
                        t.tablename,
                        i.indexname,
                        i.indexdef,
                        pg_size_pretty(pg_relation_size(i.indexname::regclass)) as size
                    FROM pg_indexes i
                    JOIN pg_tables t ON i.tablename = t.tablename
                    WHERE t.schemaname = 'public'
                    ORDER BY t.tablename, i.indexname
                """)
                
                for row in cursor.fetchall():
                    table_name, index_name, index_def, size = row
                    
                    if table_name not in self.index_cache:
                        self.index_cache[table_name] = []
                    
                    self.index_cache[table_name].append({
                        'name': index_name,
                        'definition': index_def,
                        'size': size
                    })
                
                logger.info(f"Loaded index information for {len(self.index_cache)} tables")
                
        except Exception as e:
            logger.warning(f"Could not load index information: {e}")
    
    def analyze_query(self, query: str) -> QueryAnalysis:
        """
        Analyze a SQL query to understand its structure and complexity
        
        Args:
            query: SQL query string to analyze
            
        Returns:
            QueryAnalysis object with detailed analysis
        """
        query_hash = str(hash(query.strip().lower()))
        
        # Check cache first
        if query_hash in self.query_cache:
            return self.query_cache[query_hash]
        
        try:
            # Normalize query
            normalized_query = self._normalize_query(query)
            
            # Determine query type
            query_type = self._determine_query_type(normalized_query)
            
            # Extract components
            tables_accessed = self._extract_tables(normalized_query)
            columns_accessed = self._extract_columns(normalized_query)
            join_types = self._extract_joins(normalized_query)
            where_conditions = self._extract_where_conditions(normalized_query)
            aggregations = self._extract_aggregations(normalized_query)
            subqueries = self._extract_subqueries(normalized_query)
            
            # Calculate complexity score
            complexity_score = self._calculate_complexity_score(
                tables_accessed, join_types, where_conditions, 
                aggregations, subqueries
            )
            
            # Estimate query cost
            estimated_cost = self._estimate_query_cost(
                tables_accessed, join_types, complexity_score
            )
            
            # Identify potential issues
            potential_issues = self._identify_potential_issues(
                normalized_query, tables_accessed, join_types, where_conditions
            )
            
            analysis = QueryAnalysis(
                query_type=query_type,
                tables_accessed=tables_accessed,
                columns_accessed=columns_accessed,
                join_types=join_types,
                where_conditions=where_conditions,
                aggregations=aggregations,
                subqueries=subqueries,
                complexity_score=complexity_score,
                estimated_cost=estimated_cost,
                potential_issues=potential_issues
            )
            
            # Cache the analysis
            self.query_cache[query_hash] = analysis
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            # Return basic analysis
            return QueryAnalysis(
                query_type=QueryType.SELECT,
                tables_accessed=set(),
                columns_accessed=set(),
                join_types=[],
                where_conditions=[],
                aggregations=[],
                subqueries=[],
                complexity_score=0.0,
                estimated_cost=0.0,
                potential_issues=[f"Analysis error: {str(e)}"]
            )
    
    def rewrite_query(self, query: str, apply_optimizations: bool = True) -> QueryRewriteResult:
        """
        Rewrite a query with optimizations
        
        Args:
            query: Original SQL query
            apply_optimizations: Whether to apply optimizations automatically
            
        Returns:
            QueryRewriteResult with original and optimized query
        """
        query_hash = str(hash(query.strip().lower()))
        
        # Check optimization cache
        if query_hash in self.optimization_cache:
            cached_result = self.optimization_cache[query_hash]
            self.rewrite_stats['cache_hit_rate'] = (
                (self.rewrite_stats['cache_hit_rate'] * self.rewrite_stats['total_queries_analyzed'] + 1) /
                (self.rewrite_stats['total_queries_analyzed'] + 1)
            )
            return cached_result
        
        try:
            # Analyze the query
            analysis = self.analyze_query(query)
            
            # Generate optimization suggestions
            suggestions = self._generate_optimization_suggestions(query, analysis)
            
            # Apply optimizations
            rewritten_query = query
            applied_optimizations = []
            
            if apply_optimizations and suggestions:
                rewritten_query, applied_optimizations = self._apply_optimizations(
                    query, suggestions
                )
            
            # Calculate estimated improvement
            estimated_improvement = sum(
                opt.estimated_improvement for opt in applied_optimizations
            )
            
            result = QueryRewriteResult(
                original_query=query,
                rewritten_query=rewritten_query,
                optimizations_applied=applied_optimizations,
                analysis=analysis,
                estimated_improvement=estimated_improvement
            )
            
            # Cache the result
            self.optimization_cache[query_hash] = result
            
            # Update statistics
            self.rewrite_stats['total_queries_analyzed'] += 1
            if applied_optimizations:
                self.rewrite_stats['total_queries_optimized'] += 1
                self.rewrite_stats['total_optimizations_applied'] += len(applied_optimizations)
                
                # Update average improvement
                current_avg = self.rewrite_stats['avg_improvement_percent']
                total_optimized = self.rewrite_stats['total_queries_optimized']
                self.rewrite_stats['avg_improvement_percent'] = (
                    (current_avg * (total_optimized - 1) + estimated_improvement) / total_optimized
                )
            
            # Store in history
            self._store_rewrite_history(result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error rewriting query: {e}")
            # Return original query with error
            return QueryRewriteResult(
                original_query=query,
                rewritten_query=query,
                optimizations_applied=[],
                analysis=self.analyze_query(query),
                estimated_improvement=0.0
            )
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query for analysis"""
        # Remove extra whitespace and comments
        normalized = re.sub(r'/\*.*?\*/', '', query, flags=re.DOTALL)
        normalized = re.sub(r'--.*?\n', '\n', normalized)
        normalized = re.sub(r'\s+', ' ', normalized)
        return normalized.strip()
    
    def _determine_query_type(self, query: str) -> QueryType:
        """Determine the type of SQL query"""
        query_lower = query.lower().strip()
        
        if query_lower.startswith('select'):
            return QueryType.SELECT
        elif query_lower.startswith('insert'):
            return QueryType.INSERT
        elif query_lower.startswith('update'):
            return QueryType.UPDATE
        elif query_lower.startswith('delete'):
            return QueryType.DELETE
        elif query_lower.startswith('with'):
            return QueryType.WITH
        else:
            return QueryType.SELECT  # Default
    
    def _extract_tables(self, query: str) -> Set[str]:
        """Extract table names from query"""
        tables = set()
        
        # Pattern for FROM and JOIN clauses
        from_pattern = r'\b(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
        matches = re.findall(from_pattern, query, re.IGNORECASE)
        
        for match in matches:
            # Skip common SQL keywords
            if match.lower() not in ['select', 'where', 'group', 'order', 'having', 'limit']:
                tables.add(match.lower())
        
        return tables
    
    def _extract_columns(self, query: str) -> Set[str]:
        """Extract column names from query"""
        columns = set()
        
        # This is a simplified extraction - in practice, would need more sophisticated parsing
        # Pattern for column references
        column_pattern = r'\b([a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]*)'
        matches = re.findall(column_pattern, query, re.IGNORECASE)
        
        for match in matches:
            columns.add(match.lower())
        
        return columns
    
    def _extract_joins(self, query: str) -> List[str]:
        """Extract join types from query"""
        join_types = []
        
        join_patterns = [
            r'\binner\s+join\b',
            r'\bleft\s+(?:outer\s+)?join\b',
            r'\bright\s+(?:outer\s+)?join\b',
            r'\bfull\s+(?:outer\s+)?join\b',
            r'\bcross\s+join\b',
            r'\bjoin\b'  # Generic join
        ]
        
        for pattern in join_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            join_types.extend(matches)
        
        return join_types
    
    def _extract_where_conditions(self, query: str) -> List[str]:
        """Extract WHERE conditions from query"""
        conditions = []
        
        # Find WHERE clause
        where_match = re.search(r'\bwhere\s+(.*?)(?:\s+group\s+by|\s+order\s+by|\s+limit|\s*$)', 
                               query, re.IGNORECASE | re.DOTALL)
        
        if where_match:
            where_clause = where_match.group(1).strip()
            
            # Split on AND/OR (simplified)
            condition_parts = re.split(r'\s+(?:and|or)\s+', where_clause, flags=re.IGNORECASE)
            conditions.extend([cond.strip() for cond in condition_parts])
        
        return conditions
    
    def _extract_aggregations(self, query: str) -> List[str]:
        """Extract aggregation functions from query"""
        aggregations = []
        
        agg_patterns = [
            r'\bcount\s*\(',
            r'\bsum\s*\(',
            r'\bavg\s*\(',
            r'\bmin\s*\(',
            r'\bmax\s*\(',
            r'\bstddev\s*\(',
            r'\bvariance\s*\('
        ]
        
        for pattern in agg_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            aggregations.extend(matches)
        
        return aggregations
    
    def _extract_subqueries(self, query: str) -> List[str]:
        """Extract subqueries from query"""
        subqueries = []
        
        # Find subqueries in parentheses containing SELECT
        subquery_pattern = r'\(\s*(select\s+.*?)\s*\)'
        matches = re.findall(subquery_pattern, query, re.IGNORECASE | re.DOTALL)
        
        subqueries.extend(matches)
        
        return subqueries
    
    def _calculate_complexity_score(self, tables: Set[str], joins: List[str], 
                                  conditions: List[str], aggregations: List[str],
                                  subqueries: List[str]) -> float:
        """Calculate query complexity score"""
        score = 0.0
        
        # Base score for tables
        score += len(tables) * 0.5
        
        # Joins add complexity
        score += len(joins) * 1.0
        
        # Conditions add some complexity
        score += len(conditions) * 0.3
        
        # Aggregations add complexity
        score += len(aggregations) * 0.8
        
        # Subqueries add significant complexity
        score += len(subqueries) * 2.0
        
        return min(score, 10.0)  # Cap at 10
    
    def _estimate_query_cost(self, tables: Set[str], joins: List[str], complexity: float) -> float:
        """Estimate query execution cost"""
        # Simplified cost estimation
        base_cost = len(tables) * 100  # Base cost per table
        join_cost = len(joins) * 500   # Cost per join
        complexity_multiplier = 1 + (complexity / 10)
        
        return base_cost * complexity_multiplier + join_cost
    
    def _identify_potential_issues(self, query: str, tables: Set[str], 
                                 joins: List[str], conditions: List[str]) -> List[str]:
        """Identify potential performance issues"""
        issues = []
        
        # Check for missing WHERE clause on large tables
        large_tables = {'user_analytics', 'content_performance', 'video_segments'}
        if tables.intersection(large_tables) and not conditions:
            issues.append("Missing WHERE clause on large table - may cause full table scan")
        
        # Check for LIKE patterns that can't use indexes
        for condition in conditions:
            if re.search(r"like\s+['\"]%", condition, re.IGNORECASE):
                issues.append("LIKE pattern starting with % cannot use index")
        
        # Check for functions in WHERE clause
        for condition in conditions:
            if re.search(r'\b(?:upper|lower|substr|date_trunc)\s*\(', condition, re.IGNORECASE):
                issues.append("Function in WHERE clause may prevent index usage")
        
        # Check for OR conditions
        for condition in conditions:
            if ' or ' in condition.lower():
                issues.append("OR conditions may prevent efficient index usage")
        
        # Check for Cartesian products
        if len(tables) > 1 and not joins:
            issues.append("Potential Cartesian product - missing JOIN conditions")
        
        return issues
    
    def _generate_optimization_suggestions(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Generate optimization suggestions based on query analysis"""
        suggestions = []
        
        # Check for materialized view substitution
        mv_suggestions = self._suggest_materialized_view_substitution(query, analysis)
        suggestions.extend(mv_suggestions)
        
        # Check for index hints
        index_suggestions = self._suggest_index_optimizations(query, analysis)
        suggestions.extend(index_suggestions)
        
        # Check for join optimizations
        join_suggestions = self._suggest_join_optimizations(query, analysis)
        suggestions.extend(join_suggestions)
        
        # Check for predicate pushdown
        predicate_suggestions = self._suggest_predicate_pushdown(query, analysis)
        suggestions.extend(predicate_suggestions)
        
        # Check for LIMIT pushdown
        limit_suggestions = self._suggest_limit_pushdown(query, analysis)
        suggestions.extend(limit_suggestions)
        
        return suggestions
    
    def _suggest_materialized_view_substitution(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Suggest materialized view substitutions"""
        suggestions = []
        
        for mv_name, mv_info in self.available_materialized_views.items():
            # Check if query tables match MV dependencies
            mv_tables = set(dep.lower() for dep in mv_info['dependencies'])
            
            if analysis.tables_accessed.issubset(mv_tables):
                # Simple substitution suggestion
                optimized_query = f"SELECT * FROM {mv_name}"
                
                suggestions.append(OptimizationSuggestion(
                    rule_type=OptimizationRule.MATERIALIZED_VIEW_SUBSTITUTION,
                    description=f"Use materialized view {mv_name} instead of base tables",
                    original_query=query,
                    optimized_query=optimized_query,
                    estimated_improvement=50.0,  # Assume significant improvement
                    confidence=0.8,
                    impact="high"
                ))
        
        return suggestions
    
    def _suggest_index_optimizations(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Suggest index-based optimizations"""
        suggestions = []
        
        for table in analysis.tables_accessed:
            table_indexes = self.index_cache.get(table, [])
            
            # Check if table has indexes for WHERE conditions
            has_matching_index = False
            for condition in analysis.where_conditions:
                for index in table_indexes:
                    # Simplified check - in practice would need better parsing
                    if any(col in condition.lower() for col in 
                          re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', index['definition'])):
                        has_matching_index = True
                        break
            
            if not has_matching_index and analysis.where_conditions:
                suggestions.append(OptimizationSuggestion(
                    rule_type=OptimizationRule.INDEX_HINT,
                    description=f"Consider adding index on {table} for WHERE conditions",
                    original_query=query,
                    optimized_query=query,  # No query change, just hint
                    estimated_improvement=30.0,
                    confidence=0.7,
                    impact="medium"
                ))
        
        return suggestions
    
    def _suggest_join_optimizations(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Suggest join optimizations"""
        suggestions = []
        
        # Suggest join elimination for unused tables
        if len(analysis.tables_accessed) > 2 and len(analysis.columns_accessed) < len(analysis.tables_accessed) * 2:
            suggestions.append(OptimizationSuggestion(
                rule_type=OptimizationRule.JOIN_ELIMINATION,
                description="Consider eliminating unused joins",
                original_query=query,
                optimized_query=query,  # Would need sophisticated rewriting
                estimated_improvement=25.0,
                confidence=0.6,
                impact="medium"
            ))
        
        return suggestions
    
    def _suggest_predicate_pushdown(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Suggest predicate pushdown optimizations"""
        suggestions = []
        
        # If query has subqueries and WHERE conditions, suggest pushdown
        if analysis.subqueries and analysis.where_conditions:
            suggestions.append(OptimizationSuggestion(
                rule_type=OptimizationRule.PREDICATE_PUSHDOWN,
                description="Push WHERE conditions into subqueries for better performance",
                original_query=query,
                optimized_query=query,  # Would need sophisticated rewriting
                estimated_improvement=20.0,
                confidence=0.5,
                impact="medium"
            ))
        
        return suggestions
    
    def _suggest_limit_pushdown(self, query: str, analysis: QueryAnalysis) -> List[OptimizationSuggestion]:
        """Suggest LIMIT pushdown optimizations"""
        suggestions = []
        
        # Check if LIMIT can be pushed down
        if 'limit' in query.lower() and analysis.subqueries:
            suggestions.append(OptimizationSuggestion(
                rule_type=OptimizationRule.LIMIT_PUSHDOWN,
                description="Push LIMIT into subqueries to reduce data processed",
                original_query=query,
                optimized_query=query,  # Would need sophisticated rewriting
                estimated_improvement=15.0,
                confidence=0.6,
                impact="low"
            ))
        
        return suggestions
    
    def _apply_optimizations(self, query: str, suggestions: List[OptimizationSuggestion]) -> Tuple[str, List[OptimizationSuggestion]]:
        """Apply optimization suggestions to query"""
        rewritten_query = query
        applied_optimizations = []
        
        # Sort by estimated improvement (highest first)
        sorted_suggestions = sorted(suggestions, key=lambda x: x.estimated_improvement, reverse=True)
        
        for suggestion in sorted_suggestions:
            # Apply high-confidence, high-impact optimizations
            if suggestion.confidence >= 0.7 and suggestion.impact in ['high', 'medium']:
                # For now, just track that we would apply it
                # In practice, would implement actual query rewriting logic
                applied_optimizations.append(suggestion)
                
                # Update query with optimization (simplified)
                if suggestion.rule_type == OptimizationRule.MATERIALIZED_VIEW_SUBSTITUTION:
                    rewritten_query = suggestion.optimized_query
        
        return rewritten_query, applied_optimizations
    
    def _store_rewrite_history(self, result: QueryRewriteResult):
        """Store query rewrite result in history"""
        try:
            query_hash = str(hash(result.original_query.strip().lower()))
            
            with self.db_config.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO query_optimizer.rewrite_history 
                    (original_query_hash, original_query, rewritten_query, 
                     optimizations_applied, estimated_improvement, execution_time_before, execution_time_after)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    query_hash,
                    result.original_query,
                    result.rewritten_query,
                    json.dumps([{
                        'rule_type': opt.rule_type.value,
                        'description': opt.description,
                        'estimated_improvement': opt.estimated_improvement,
                        'confidence': opt.confidence,
                        'impact': opt.impact
                    } for opt in result.optimizations_applied]),
                    result.estimated_improvement,
                    result.execution_time_before,
                    result.execution_time_after
                ))
                
        except Exception as e:
            logger.error(f"Error storing rewrite history: {e}")
    
    def benchmark_query_performance(self, original_query: str, rewritten_query: str) -> Tuple[float, float]:
        """
        Benchmark the performance of original vs rewritten query
        
        Returns:
            Tuple of (original_time, rewritten_time) in seconds
        """
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Benchmark original query
                start_time = time.time()
                cursor.execute(f"EXPLAIN ANALYZE {original_query}")
                cursor.fetchall()
                original_time = time.time() - start_time
                
                # Benchmark rewritten query
                start_time = time.time()
                cursor.execute(f"EXPLAIN ANALYZE {rewritten_query}")
                cursor.fetchall()
                rewritten_time = time.time() - start_time
                
                return original_time, rewritten_time
                
        except Exception as e:
            logger.error(f"Error benchmarking query performance: {e}")
            return 0.0, 0.0
    
    def get_optimization_recommendations(self, table_name: Optional[str] = None) -> Dict[str, Any]:
        """Get optimization recommendations for queries or specific table"""
        recommendations = {
            'query_patterns': {},
            'index_suggestions': [],
            'materialized_view_opportunities': [],
            'general_optimizations': []
        }
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Analyze query patterns from history
                cursor.execute("""
                    SELECT 
                        COUNT(*) as query_count,
                        AVG(estimated_improvement) as avg_improvement,
                        array_agg(DISTINCT jsonb_array_elements_text(
                            jsonb_path_query_array(optimizations_applied, '$[*].rule_type')
                        )) as common_optimizations
                    FROM query_optimizer.rewrite_history
                    WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
                """)
                
                stats = cursor.fetchone()
                if stats:
                    recommendations['query_patterns'] = {
                        'queries_analyzed_7_days': stats[0],
                        'avg_improvement_potential': stats[1] or 0,
                        'common_optimization_types': stats[2] or []
                    }
                
                # Generate index suggestions based on query patterns
                if table_name:
                    recommendations['index_suggestions'].append({
                        'table': table_name,
                        'suggestion': f'Analyze query patterns for {table_name} to identify index opportunities',
                        'impact': 'medium'
                    })
                
                # Materialized view opportunities
                recommendations['materialized_view_opportunities'] = [
                    {
                        'description': 'Consider materialized views for frequently accessed aggregated data',
                        'impact': 'high',
                        'effort': 'medium'
                    }
                ]
                
                # General optimizations
                recommendations['general_optimizations'] = [
                    {
                        'category': 'Query Structure',
                        'recommendation': 'Use specific column names instead of SELECT *',
                        'impact': 'low'
                    },
                    {
                        'category': 'Joins',
                        'recommendation': 'Prefer INNER JOIN over WHERE clause joins',
                        'impact': 'medium'
                    },
                    {
                        'category': 'Filtering',
                        'recommendation': 'Apply most selective filters first in WHERE clause',
                        'impact': 'medium'
                    }
                ]
                
        except Exception as e:
            logger.error(f"Error generating optimization recommendations: {e}")
            recommendations['error'] = str(e)
        
        return recommendations
    
    def get_rewriting_statistics(self) -> Dict[str, Any]:
        """Get query rewriting engine statistics"""
        stats = dict(self.rewrite_stats)
        
        # Add cache statistics
        stats['query_cache_size'] = len(self.query_cache)
        stats['optimization_cache_size'] = len(self.optimization_cache)
        stats['materialized_views_available'] = len(self.available_materialized_views)
        stats['tables_with_indexes'] = len(self.index_cache)
        
        # Calculate success rate
        if stats['total_queries_analyzed'] > 0:
            stats['optimization_success_rate'] = (
                stats['total_queries_optimized'] / stats['total_queries_analyzed']
            )
        else:
            stats['optimization_success_rate'] = 0.0
        
        return stats


def initialize_query_rewriting_engine(db_config: PostgreSQLConfig) -> QueryRewritingEngine:
    """
    Initialize the query rewriting engine
    
    Args:
        db_config: PostgreSQL database configuration
        
    Returns:
        QueryRewritingEngine instance
    """
    engine = QueryRewritingEngine(db_config)
    
    logger.info("✅ Query rewriting engine initialized successfully")
    
    return engine