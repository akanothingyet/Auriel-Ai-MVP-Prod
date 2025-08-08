"""
Automated Index Recommendations System
=====================================

Intelligent system that analyzes query patterns, execution plans, and database
statistics to automatically recommend optimal indexes for performance improvement.
"""

import logging
import re
import json
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict, Counter

from .postgres_config import PostgreSQLConfig

logger = logging.getLogger(__name__)


class IndexType(Enum):
    """Types of database indexes"""
    BTREE = "btree"
    HASH = "hash"
    GIN = "gin"
    GIST = "gist"
    BRIN = "brin"
    PARTIAL = "partial"
    UNIQUE = "unique"
    MULTICOLUMN = "multicolumn"


class RecommendationPriority(Enum):
    """Priority levels for index recommendations"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class QueryPattern:
    """Pattern detected in query usage"""
    pattern_type: str  # 'where_clause', 'join_condition', 'order_by', 'group_by'
    table_name: str
    columns: List[str]
    frequency: int
    avg_execution_time: float
    total_cost: float
    last_seen: datetime


@dataclass
class IndexRecommendation:
    """A specific index recommendation"""
    recommendation_id: str
    table_name: str
    columns: List[str]
    index_type: IndexType
    priority: RecommendationPriority
    estimated_impact: float  # Performance improvement percentage
    size_estimate_mb: float
    maintenance_cost: str  # low, medium, high
    
    # Supporting evidence
    query_patterns: List[QueryPattern]
    affected_queries: List[str]
    current_performance_issues: List[str]
    
    # Implementation details
    create_statement: str
    drop_statement: str
    validation_queries: List[str]
    
    # Metadata
    confidence_score: float
    created_at: datetime
    status: str = "pending"  # pending, approved, implemented, rejected


@dataclass
class IndexAnalysisResult:
    """Result of index analysis for a table"""
    table_name: str
    current_indexes: List[Dict[str, Any]]
    missing_indexes: List[IndexRecommendation]
    redundant_indexes: List[str]
    underutilized_indexes: List[str]
    optimization_opportunities: List[str]


class AutomatedIndexRecommendationSystem:
    """
    Intelligent system that analyzes database usage patterns and automatically
    recommends optimal indexes for performance improvement.
    """
    
    def __init__(self, db_config: PostgreSQLConfig):
        self.db_config = db_config
        
        # Analysis configuration
        self.analysis_config = {
            'min_query_frequency': 5,  # Minimum query executions to consider
            'min_performance_impact': 10.0,  # Minimum % improvement to recommend
            'max_index_size_mb': 1000,  # Maximum recommended index size
            'analysis_period_days': 7,  # Days of query history to analyze
            'confidence_threshold': 0.7,  # Minimum confidence to recommend
            'max_recommendations_per_table': 5
        }
        
        # Query pattern storage
        self.detected_patterns: Dict[str, List[QueryPattern]] = defaultdict(list)
        self.table_statistics: Dict[str, Dict[str, Any]] = {}
        self.existing_indexes: Dict[str, List[Dict[str, Any]]] = {}
        
        # Recommendation tracking
        self.active_recommendations: Dict[str, IndexRecommendation] = {}
        self.recommendation_history: List[IndexRecommendation] = []
        
        # Performance baseline
        self.performance_baseline: Dict[str, float] = {}
        
        # Initialize system
        self._initialize_system()
        
        logger.info("AutomatedIndexRecommendationSystem initialized")
    
    def _initialize_system(self):
        """Initialize the recommendation system"""
        try:
            # Create monitoring schema and tables
            self._create_recommendation_tables()
            
            # Load existing indexes
            self._load_existing_indexes()
            
            # Load table statistics
            self._load_table_statistics()
            
            # Load historical recommendations
            self._load_recommendation_history()
            
            logger.info("Index recommendation system initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing recommendation system: {e}")
            raise
    
    def _create_recommendation_tables(self):
        """Create tables for tracking recommendations"""
        try:
            with self.db_config.get_cursor() as cursor:
                # Create schema
                cursor.execute("""
                    CREATE SCHEMA IF NOT EXISTS index_recommendations
                """)
                
                # Query patterns table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS index_recommendations.query_patterns (
                        id SERIAL PRIMARY KEY,
                        pattern_type VARCHAR(50) NOT NULL,
                        table_name VARCHAR(100) NOT NULL,
                        columns TEXT[] NOT NULL,
                        frequency INTEGER NOT NULL,
                        avg_execution_time FLOAT,
                        total_cost FLOAT,
                        first_seen TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        last_seen TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Index recommendations table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS index_recommendations.recommendations (
                        id SERIAL PRIMARY KEY,
                        recommendation_id VARCHAR(100) UNIQUE NOT NULL,
                        table_name VARCHAR(100) NOT NULL,
                        columns TEXT[] NOT NULL,
                        index_type VARCHAR(20) NOT NULL,
                        priority VARCHAR(20) NOT NULL,
                        estimated_impact FLOAT,
                        size_estimate_mb FLOAT,
                        maintenance_cost VARCHAR(20),
                        create_statement TEXT NOT NULL,
                        drop_statement TEXT NOT NULL,
                        affected_queries JSONB DEFAULT '[]',
                        query_patterns JSONB DEFAULT '[]',
                        performance_issues JSONB DEFAULT '[]',
                        confidence_score FLOAT,
                        status VARCHAR(20) DEFAULT 'pending',
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        approved_at TIMESTAMPTZ,
                        implemented_at TIMESTAMPTZ,
                        approved_by VARCHAR(100),
                        implemented_by VARCHAR(100)
                    )
                """)
                
                # Index usage tracking table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS index_recommendations.index_usage_tracking (
                        id SERIAL PRIMARY KEY,
                        table_name VARCHAR(100) NOT NULL,
                        index_name VARCHAR(100) NOT NULL,
                        scans BIGINT DEFAULT 0,
                        tuples_read BIGINT DEFAULT 0,
                        tuples_fetched BIGINT DEFAULT 0,
                        usage_frequency FLOAT DEFAULT 0,
                        last_used TIMESTAMPTZ,
                        efficiency_score FLOAT,
                        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Performance impact tracking
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS index_recommendations.performance_impact (
                        id SERIAL PRIMARY KEY,
                        recommendation_id VARCHAR(100) NOT NULL,
                        query_hash VARCHAR(64),
                        execution_time_before FLOAT,
                        execution_time_after FLOAT,
                        improvement_percent FLOAT,
                        measured_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes for performance
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_query_patterns_table_type 
                    ON index_recommendations.query_patterns(table_name, pattern_type)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_recommendations_table_status 
                    ON index_recommendations.recommendations(table_name, status)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_usage_tracking_table_index 
                    ON index_recommendations.index_usage_tracking(table_name, index_name)
                """)
                
        except Exception as e:
            logger.error(f"Error creating recommendation tables: {e}")
            raise
    
    def _load_existing_indexes(self):
        """Load information about existing indexes"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT 
                        t.tablename,
                        i.indexname,
                        i.indexdef,
                        pg_size_pretty(pg_relation_size(i.indexname::regclass)) as size_pretty,
                        pg_relation_size(i.indexname::regclass) as size_bytes,
                        CASE 
                            WHEN i.indexdef LIKE '%UNIQUE%' THEN 'unique'
                            WHEN i.indexdef LIKE '%gin%' THEN 'gin'
                            WHEN i.indexdef LIKE '%gist%' THEN 'gist'
                            WHEN i.indexdef LIKE '%hash%' THEN 'hash'
                            WHEN i.indexdef LIKE '%brin%' THEN 'brin'
                            ELSE 'btree'
                        END as index_type
                    FROM pg_indexes i
                    JOIN pg_tables t ON i.tablename = t.tablename
                    WHERE t.schemaname = 'public'
                    ORDER BY t.tablename, i.indexname
                """)
                
                for row in cursor.fetchall():
                    table_name, index_name, index_def, size_pretty, size_bytes, index_type = row
                    
                    if table_name not in self.existing_indexes:
                        self.existing_indexes[table_name] = []
                    
                    self.existing_indexes[table_name].append({
                        'name': index_name,
                        'definition': index_def,
                        'type': index_type,
                        'size_pretty': size_pretty,
                        'size_bytes': size_bytes,
                        'columns': self._extract_columns_from_index_def(index_def)
                    })
                
                logger.info(f"Loaded existing indexes for {len(self.existing_indexes)} tables")
                
        except Exception as e:
            logger.error(f"Error loading existing indexes: {e}")
    
    def _extract_columns_from_index_def(self, index_def: str) -> List[str]:
        """Extract column names from index definition"""
        # Simplified extraction - in practice would need more sophisticated parsing
        match = re.search(r'\((.*?)\)', index_def)
        if match:
            columns_str = match.group(1)
            # Split by comma and clean up column names
            columns = [col.strip().split()[0] for col in columns_str.split(',')]
            return columns
        return []
    
    def _load_table_statistics(self):
        """Load table statistics for analysis"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT 
                        tablename,
                        n_tup_ins as inserts,
                        n_tup_upd as updates,
                        n_tup_del as deletes,
                        n_live_tup as live_tuples,
                        n_dead_tup as dead_tuples,
                        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                        pg_total_relation_size(schemaname||'.'||tablename) as size_bytes,
                        seq_scan,
                        seq_tup_read,
                        idx_scan,
                        idx_tup_fetch
                    FROM pg_stat_user_tables
                    WHERE schemaname = 'public'
                """)
                
                for row in cursor.fetchall():
                    table_name = row[0]
                    self.table_statistics[table_name] = {
                        'inserts': row[1] or 0,
                        'updates': row[2] or 0,
                        'deletes': row[3] or 0,
                        'live_tuples': row[4] or 0,
                        'dead_tuples': row[5] or 0,
                        'size_pretty': row[6],
                        'size_bytes': row[7] or 0,
                        'seq_scans': row[8] or 0,
                        'seq_tup_read': row[9] or 0,
                        'idx_scans': row[10] or 0,
                        'idx_tup_fetch': row[11] or 0
                    }
                
                logger.info(f"Loaded statistics for {len(self.table_statistics)} tables")
                
        except Exception as e:
            logger.error(f"Error loading table statistics: {e}")
    
    def _load_recommendation_history(self):
        """Load historical recommendations"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT 
                        recommendation_id, table_name, columns, index_type, priority,
                        estimated_impact, confidence_score, status, created_at
                    FROM index_recommendations.recommendations
                    WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
                    ORDER BY created_at DESC
                """)
                
                for row in cursor.fetchall():
                    rec = IndexRecommendation(
                        recommendation_id=row[0],
                        table_name=row[1],
                        columns=row[2],
                        index_type=IndexType(row[3]),
                        priority=RecommendationPriority(row[4]),
                        estimated_impact=row[5] or 0,
                        size_estimate_mb=0,  # Will be recalculated
                        maintenance_cost='medium',
                        query_patterns=[],
                        affected_queries=[],
                        current_performance_issues=[],
                        create_statement='',
                        drop_statement='',
                        validation_queries=[],
                        confidence_score=row[6] or 0,
                        created_at=row[8],
                        status=row[7]
                    )
                    
                    if rec.status == 'pending':
                        self.active_recommendations[rec.recommendation_id] = rec
                    
                    self.recommendation_history.append(rec)
                
                logger.info(f"Loaded {len(self.recommendation_history)} historical recommendations")
                
        except Exception as e:
            logger.error(f"Error loading recommendation history: {e}")
    
    def analyze_query_patterns(self, days: int = 7) -> Dict[str, List[QueryPattern]]:
        """
        Analyze query patterns from performance monitoring data
        
        Args:
            days: Number of days of history to analyze
            
        Returns:
            Dictionary of detected patterns by table name
        """
        logger.info(f"Analyzing query patterns for the last {days} days...")
        
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                # Analyze WHERE clause patterns
                cursor.execute("""
                    SELECT 
                        query_text,
                        COUNT(*) as frequency,
                        AVG(execution_time_ms) as avg_execution_time,
                        SUM(execution_time_ms * COALESCE(plan_rows, 1)) as total_cost,
                        MAX(timestamp) as last_seen
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '%s days'
                    AND query_text ILIKE '%%WHERE%%'
                    GROUP BY query_text
                    HAVING COUNT(*) >= %s
                    ORDER BY total_cost DESC
                """, (days, self.analysis_config['min_query_frequency']))
                
                patterns = defaultdict(list)
                
                for row in cursor.fetchall():
                    query_text, frequency, avg_time, total_cost, last_seen = row
                    
                    # Extract table and column information from WHERE clauses
                    where_patterns = self._extract_where_patterns(query_text)
                    
                    for table_name, columns in where_patterns.items():
                        pattern = QueryPattern(
                            pattern_type='where_clause',
                            table_name=table_name,
                            columns=columns,
                            frequency=frequency,
                            avg_execution_time=avg_time or 0,
                            total_cost=total_cost or 0,
                            last_seen=last_seen
                        )
                        patterns[table_name].append(pattern)
                
                # Analyze JOIN patterns
                cursor.execute("""
                    SELECT 
                        query_text,
                        COUNT(*) as frequency,
                        AVG(execution_time_ms) as avg_execution_time,
                        SUM(execution_time_ms * COALESCE(plan_rows, 1)) as total_cost,
                        MAX(timestamp) as last_seen
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '%s days'
                    AND query_text ILIKE '%%JOIN%%'
                    GROUP BY query_text
                    HAVING COUNT(*) >= %s
                    ORDER BY total_cost DESC
                """, (days, self.analysis_config['min_query_frequency']))
                
                for row in cursor.fetchall():
                    query_text, frequency, avg_time, total_cost, last_seen = row
                    
                    # Extract JOIN patterns
                    join_patterns = self._extract_join_patterns(query_text)
                    
                    for table_name, columns in join_patterns.items():
                        pattern = QueryPattern(
                            pattern_type='join_condition',
                            table_name=table_name,
                            columns=columns,
                            frequency=frequency,
                            avg_execution_time=avg_time or 0,
                            total_cost=total_cost or 0,
                            last_seen=last_seen
                        )
                        patterns[table_name].append(pattern)
                
                # Analyze ORDER BY patterns
                cursor.execute("""
                    SELECT 
                        query_text,
                        COUNT(*) as frequency,
                        AVG(execution_time_ms) as avg_execution_time,
                        SUM(execution_time_ms * COALESCE(plan_rows, 1)) as total_cost,
                        MAX(timestamp) as last_seen
                    FROM performance_monitoring.query_performance_log
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '%s days'
                    AND query_text ILIKE '%%ORDER BY%%'
                    GROUP BY query_text
                    HAVING COUNT(*) >= %s
                    ORDER BY total_cost DESC
                """, (days, self.analysis_config['min_query_frequency']))
                
                for row in cursor.fetchall():
                    query_text, frequency, avg_time, total_cost, last_seen = row
                    
                    # Extract ORDER BY patterns
                    order_patterns = self._extract_order_by_patterns(query_text)
                    
                    for table_name, columns in order_patterns.items():
                        pattern = QueryPattern(
                            pattern_type='order_by',
                            table_name=table_name,
                            columns=columns,
                            frequency=frequency,
                            avg_execution_time=avg_time or 0,
                            total_cost=total_cost or 0,
                            last_seen=last_seen
                        )
                        patterns[table_name].append(pattern)
                
                # Store detected patterns
                self.detected_patterns = patterns
                
                # Persist patterns to database
                self._store_query_patterns(patterns)
                
                total_patterns = sum(len(table_patterns) for table_patterns in patterns.values())
                logger.info(f"Detected {total_patterns} query patterns across {len(patterns)} tables")
                
                return dict(patterns)
                
        except Exception as e:
            logger.error(f"Error analyzing query patterns: {e}")
            return {}
    
    def _extract_where_patterns(self, query: str) -> Dict[str, List[str]]:
        """Extract WHERE clause patterns from query"""
        patterns = defaultdict(list)
        
        # Simplified pattern extraction - in practice would need more sophisticated parsing
        where_match = re.search(r'\bWHERE\s+(.*?)(?:\s+GROUP\s+BY|\s+ORDER\s+BY|\s+LIMIT|\s*$)', 
                              query, re.IGNORECASE | re.DOTALL)
        
        if where_match:
            where_clause = where_match.group(1).strip()
            
            # Extract table.column patterns
            column_patterns = re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\.\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*[=<>!]', 
                                       where_clause, re.IGNORECASE)
            
            for table_alias, column in column_patterns:
                # Try to resolve table alias to actual table name
                # This is simplified - in practice would need better query parsing
                patterns[table_alias].append(column)
        
        return dict(patterns)
    
    def _extract_join_patterns(self, query: str) -> Dict[str, List[str]]:
        """Extract JOIN patterns from query"""
        patterns = defaultdict(list)
        
        # Find JOIN conditions
        join_matches = re.findall(r'\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+.*?\bON\s+(.*?)(?:\s+JOIN|\s+WHERE|\s+GROUP|\s+ORDER|\s*$)', 
                                query, re.IGNORECASE | re.DOTALL)
        
        for table_name, join_condition in join_matches:
            # Extract column patterns from join condition
            column_patterns = re.findall(r'\b' + re.escape(table_name) + r'\s*\.\s*([a-zA-Z_][a-zA-Z0-9_]*)', 
                                       join_condition, re.IGNORECASE)
            
            patterns[table_name].extend(column_patterns)
        
        return dict(patterns)
    
    def _extract_order_by_patterns(self, query: str) -> Dict[str, List[str]]:
        """Extract ORDER BY patterns from query"""
        patterns = defaultdict(list)
        
        order_match = re.search(r'\bORDER\s+BY\s+(.*?)(?:\s+LIMIT|\s*$)', 
                              query, re.IGNORECASE | re.DOTALL)
        
        if order_match:
            order_clause = order_match.group(1).strip()
            
            # Extract table.column patterns
            column_patterns = re.findall(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\.\s*([a-zA-Z_][a-zA-Z0-9_]*)', 
                                       order_clause, re.IGNORECASE)
            
            for table_alias, column in column_patterns:
                patterns[table_alias].append(column)
        
        return dict(patterns)
    
    def _store_query_patterns(self, patterns: Dict[str, List[QueryPattern]]):
        """Store detected query patterns in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                for table_name, table_patterns in patterns.items():
                    for pattern in table_patterns:
                        cursor.execute("""
                            INSERT INTO index_recommendations.query_patterns 
                            (pattern_type, table_name, columns, frequency, avg_execution_time, 
                             total_cost, last_seen)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            ON CONFLICT DO NOTHING
                        """, (
                            pattern.pattern_type,
                            pattern.table_name,
                            pattern.columns,
                            pattern.frequency,
                            pattern.avg_execution_time,
                            pattern.total_cost,
                            pattern.last_seen
                        ))
                
        except Exception as e:
            logger.error(f"Error storing query patterns: {e}")
    
    def generate_index_recommendations(self, table_name: Optional[str] = None) -> Dict[str, List[IndexRecommendation]]:
        """
        Generate index recommendations based on analyzed patterns
        
        Args:
            table_name: Optional specific table to analyze, or None for all tables
            
        Returns:
            Dictionary of recommendations by table name
        """
        logger.info(f"Generating index recommendations for {'all tables' if not table_name else table_name}")
        
        recommendations = defaultdict(list)
        
        # Determine tables to analyze
        tables_to_analyze = [table_name] if table_name else list(self.detected_patterns.keys())
        
        for table in tables_to_analyze:
            if table not in self.detected_patterns:
                continue
            
            table_patterns = self.detected_patterns[table]
            table_stats = self.table_statistics.get(table, {})
            existing_indexes = self.existing_indexes.get(table, [])
            
            # Analyze patterns for each type
            where_patterns = [p for p in table_patterns if p.pattern_type == 'where_clause']
            join_patterns = [p for p in table_patterns if p.pattern_type == 'join_condition']
            order_patterns = [p for p in table_patterns if p.pattern_type == 'order_by']
            
            # Generate recommendations for WHERE clause patterns
            where_recommendations = self._recommend_where_indexes(table, where_patterns, existing_indexes, table_stats)
            recommendations[table].extend(where_recommendations)
            
            # Generate recommendations for JOIN patterns
            join_recommendations = self._recommend_join_indexes(table, join_patterns, existing_indexes, table_stats)
            recommendations[table].extend(join_recommendations)
            
            # Generate recommendations for ORDER BY patterns
            order_recommendations = self._recommend_order_indexes(table, order_patterns, existing_indexes, table_stats)
            recommendations[table].extend(order_recommendations)
            
            # Generate composite index recommendations
            composite_recommendations = self._recommend_composite_indexes(table, table_patterns, existing_indexes, table_stats)
            recommendations[table].extend(composite_recommendations)
            
            # Filter and prioritize recommendations
            recommendations[table] = self._filter_and_prioritize_recommendations(
                recommendations[table], existing_indexes, table_stats
            )
        
        # Store recommendations
        self._store_recommendations(recommendations)
        
        total_recommendations = sum(len(table_recs) for table_recs in recommendations.values())
        logger.info(f"Generated {total_recommendations} index recommendations")
        
        return dict(recommendations)
    
    def _recommend_where_indexes(self, table_name: str, patterns: List[QueryPattern], 
                                existing_indexes: List[Dict], table_stats: Dict) -> List[IndexRecommendation]:
        """Recommend indexes for WHERE clause patterns"""
        recommendations = []
        
        # Group patterns by columns
        column_patterns = defaultdict(list)
        for pattern in patterns:
            for column in pattern.columns:
                column_patterns[column].append(pattern)
        
        for column, column_pattern_list in column_patterns.items():
            # Check if index already exists
            if self._has_index_for_column(existing_indexes, column):
                continue
            
            # Calculate impact metrics
            total_frequency = sum(p.frequency for p in column_pattern_list)
            total_cost = sum(p.total_cost for p in column_pattern_list)
            avg_execution_time = sum(p.avg_execution_time * p.frequency for p in column_pattern_list) / total_frequency
            
            # Estimate improvement and priority
            estimated_impact = self._estimate_index_impact(total_cost, avg_execution_time, table_stats)
            priority = self._calculate_priority(estimated_impact, total_frequency, table_stats)
            
            if estimated_impact >= self.analysis_config['min_performance_impact']:
                recommendation = IndexRecommendation(
                    recommendation_id=f"where_{table_name}_{column}_{int(datetime.now().timestamp())}",
                    table_name=table_name,
                    columns=[column],
                    index_type=IndexType.BTREE,
                    priority=priority,
                    estimated_impact=estimated_impact,
                    size_estimate_mb=self._estimate_index_size(table_stats, [column]),
                    maintenance_cost=self._estimate_maintenance_cost(table_stats),
                    query_patterns=column_pattern_list,
                    affected_queries=[],
                    current_performance_issues=[f"Frequent WHERE clause filtering on {column}"],
                    create_statement=f"CREATE INDEX CONCURRENTLY idx_{table_name}_{column} ON {table_name} ({column});",
                    drop_statement=f"DROP INDEX IF EXISTS idx_{table_name}_{column};",
                    validation_queries=[f"EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM {table_name} WHERE {column} = $1;"],
                    confidence_score=self._calculate_confidence(column_pattern_list, table_stats),
                    created_at=datetime.now()
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _recommend_join_indexes(self, table_name: str, patterns: List[QueryPattern], 
                               existing_indexes: List[Dict], table_stats: Dict) -> List[IndexRecommendation]:
        """Recommend indexes for JOIN patterns"""
        recommendations = []
        
        # Similar logic to WHERE recommendations but for JOIN columns
        column_patterns = defaultdict(list)
        for pattern in patterns:
            for column in pattern.columns:
                column_patterns[column].append(pattern)
        
        for column, column_pattern_list in column_patterns.items():
            if self._has_index_for_column(existing_indexes, column):
                continue
            
            total_frequency = sum(p.frequency for p in column_pattern_list)
            total_cost = sum(p.total_cost for p in column_pattern_list)
            avg_execution_time = sum(p.avg_execution_time * p.frequency for p in column_pattern_list) / total_frequency
            
            # JOINs typically benefit more from indexes
            estimated_impact = self._estimate_index_impact(total_cost, avg_execution_time, table_stats) * 1.5
            priority = self._calculate_priority(estimated_impact, total_frequency, table_stats)
            
            if estimated_impact >= self.analysis_config['min_performance_impact']:
                recommendation = IndexRecommendation(
                    recommendation_id=f"join_{table_name}_{column}_{int(datetime.now().timestamp())}",
                    table_name=table_name,
                    columns=[column],
                    index_type=IndexType.BTREE,
                    priority=priority,
                    estimated_impact=estimated_impact,
                    size_estimate_mb=self._estimate_index_size(table_stats, [column]),
                    maintenance_cost=self._estimate_maintenance_cost(table_stats),
                    query_patterns=column_pattern_list,
                    affected_queries=[],
                    current_performance_issues=[f"Frequent JOIN operations on {column}"],
                    create_statement=f"CREATE INDEX CONCURRENTLY idx_{table_name}_{column}_join ON {table_name} ({column});",
                    drop_statement=f"DROP INDEX IF EXISTS idx_{table_name}_{column}_join;",
                    validation_queries=[f"EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM {table_name} t1 JOIN other_table t2 ON t1.{column} = t2.id;"],
                    confidence_score=self._calculate_confidence(column_pattern_list, table_stats),
                    created_at=datetime.now()
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _recommend_order_indexes(self, table_name: str, patterns: List[QueryPattern], 
                                existing_indexes: List[Dict], table_stats: Dict) -> List[IndexRecommendation]:
        """Recommend indexes for ORDER BY patterns"""
        recommendations = []
        
        # ORDER BY benefits from indexes, especially for large result sets
        column_patterns = defaultdict(list)
        for pattern in patterns:
            for column in pattern.columns:
                column_patterns[column].append(pattern)
        
        for column, column_pattern_list in column_patterns.items():
            if self._has_index_for_column(existing_indexes, column):
                continue
            
            total_frequency = sum(p.frequency for p in column_pattern_list)
            total_cost = sum(p.total_cost for p in column_pattern_list)
            avg_execution_time = sum(p.avg_execution_time * p.frequency for p in column_pattern_list) / total_frequency
            
            estimated_impact = self._estimate_index_impact(total_cost, avg_execution_time, table_stats)
            priority = self._calculate_priority(estimated_impact, total_frequency, table_stats)
            
            if estimated_impact >= self.analysis_config['min_performance_impact']:
                recommendation = IndexRecommendation(
                    recommendation_id=f"order_{table_name}_{column}_{int(datetime.now().timestamp())}",
                    table_name=table_name,
                    columns=[column],
                    index_type=IndexType.BTREE,
                    priority=priority,
                    estimated_impact=estimated_impact,
                    size_estimate_mb=self._estimate_index_size(table_stats, [column]),
                    maintenance_cost=self._estimate_maintenance_cost(table_stats),
                    query_patterns=column_pattern_list,
                    affected_queries=[],
                    current_performance_issues=[f"Frequent ORDER BY operations on {column}"],
                    create_statement=f"CREATE INDEX CONCURRENTLY idx_{table_name}_{column}_order ON {table_name} ({column});",
                    drop_statement=f"DROP INDEX IF EXISTS idx_{table_name}_{column}_order;",
                    validation_queries=[f"EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM {table_name} ORDER BY {column} LIMIT 100;"],
                    confidence_score=self._calculate_confidence(column_pattern_list, table_stats),
                    created_at=datetime.now()
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _recommend_composite_indexes(self, table_name: str, patterns: List[QueryPattern], 
                                   existing_indexes: List[Dict], table_stats: Dict) -> List[IndexRecommendation]:
        """Recommend composite (multi-column) indexes"""
        recommendations = []
        
        # Find patterns that could benefit from composite indexes
        # Look for queries that filter on multiple columns
        multi_column_patterns = [p for p in patterns if len(p.columns) > 1]
        
        for pattern in multi_column_patterns:
            if len(pattern.columns) > 4:  # Limit composite index size
                continue
            
            # Check if composite index already exists
            if self._has_composite_index(existing_indexes, pattern.columns):
                continue
            
            estimated_impact = self._estimate_index_impact(pattern.total_cost, pattern.avg_execution_time, table_stats)
            priority = self._calculate_priority(estimated_impact, pattern.frequency, table_stats)
            
            if estimated_impact >= self.analysis_config['min_performance_impact']:
                columns_str = ', '.join(pattern.columns)
                columns_name = '_'.join(pattern.columns)
                
                recommendation = IndexRecommendation(
                    recommendation_id=f"composite_{table_name}_{columns_name}_{int(datetime.now().timestamp())}",
                    table_name=table_name,
                    columns=pattern.columns,
                    index_type=IndexType.MULTICOLUMN,
                    priority=priority,
                    estimated_impact=estimated_impact,
                    size_estimate_mb=self._estimate_index_size(table_stats, pattern.columns),
                    maintenance_cost=self._estimate_maintenance_cost(table_stats),
                    query_patterns=[pattern],
                    affected_queries=[],
                    current_performance_issues=[f"Multi-column {pattern.pattern_type} on {columns_str}"],
                    create_statement=f"CREATE INDEX CONCURRENTLY idx_{table_name}_{columns_name} ON {table_name} ({columns_str});",
                    drop_statement=f"DROP INDEX IF EXISTS idx_{table_name}_{columns_name};",
                    validation_queries=[f"EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM {table_name} WHERE {' AND '.join(f'{col} = $1' for col in pattern.columns)};"],
                    confidence_score=self._calculate_confidence([pattern], table_stats),
                    created_at=datetime.now()
                )
                
                recommendations.append(recommendation)
        
        return recommendations
    
    def _has_index_for_column(self, existing_indexes: List[Dict], column: str) -> bool:
        """Check if an index already exists for a column"""
        for index in existing_indexes:
            if column in index.get('columns', []):
                return True
        return False
    
    def _has_composite_index(self, existing_indexes: List[Dict], columns: List[str]) -> bool:
        """Check if a composite index already exists for columns"""
        columns_set = set(columns)
        for index in existing_indexes:
            index_columns_set = set(index.get('columns', []))
            if columns_set.issubset(index_columns_set):
                return True
        return False
    
    def _estimate_index_impact(self, total_cost: float, avg_execution_time: float, table_stats: Dict) -> float:
        """Estimate the performance impact of creating an index"""
        # Simplified impact calculation
        # In practice, this would be more sophisticated
        
        base_impact = min(total_cost / 10000, 50.0)  # Normalize cost impact
        
        # Factor in table size
        table_size = table_stats.get('live_tuples', 1000)
        if table_size > 100000:  # Large table
            base_impact *= 1.5
        elif table_size < 1000:  # Small table
            base_impact *= 0.5
        
        # Factor in sequential scan ratio
        seq_scans = table_stats.get('seq_scans', 0)
        idx_scans = table_stats.get('idx_scans', 0)
        
        if seq_scans > idx_scans * 2:  # High sequential scan ratio
            base_impact *= 1.3
        
        return min(base_impact, 80.0)  # Cap at 80% improvement
    
    def _calculate_priority(self, estimated_impact: float, frequency: int, table_stats: Dict) -> RecommendationPriority:
        """Calculate priority for an index recommendation"""
        score = estimated_impact + (frequency * 0.1)
        
        # Factor in table size
        table_size = table_stats.get('live_tuples', 1000)
        if table_size > 500000:
            score *= 1.2
        
        if score >= 60:
            return RecommendationPriority.CRITICAL
        elif score >= 40:
            return RecommendationPriority.HIGH
        elif score >= 20:
            return RecommendationPriority.MEDIUM
        else:
            return RecommendationPriority.LOW
    
    def _estimate_index_size(self, table_stats: Dict, columns: List[str]) -> float:
        """Estimate index size in MB"""
        # Simplified size estimation
        base_size = table_stats.get('live_tuples', 1000) * len(columns) * 8  # 8 bytes per column estimate
        return base_size / (1024 * 1024)  # Convert to MB
    
    def _estimate_maintenance_cost(self, table_stats: Dict) -> str:
        """Estimate index maintenance cost"""
        updates = table_stats.get('updates', 0)
        inserts = table_stats.get('inserts', 0)
        deletes = table_stats.get('deletes', 0)
        
        write_activity = updates + inserts + deletes
        
        if write_activity > 10000:
            return 'high'
        elif write_activity > 1000:
            return 'medium'
        else:
            return 'low'
    
    def _calculate_confidence(self, patterns: List[QueryPattern], table_stats: Dict) -> float:
        """Calculate confidence score for recommendation"""
        if not patterns:
            return 0.0
        
        # Base confidence on pattern frequency and consistency
        total_frequency = sum(p.frequency for p in patterns)
        avg_frequency = total_frequency / len(patterns)
        
        confidence = min(avg_frequency / 10.0, 0.8)  # Max 0.8 from frequency
        
        # Add confidence based on table statistics
        table_size = table_stats.get('live_tuples', 1000)
        if table_size > 10000:
            confidence += 0.1
        
        # Add confidence if there are multiple supporting patterns
        if len(patterns) > 1:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _filter_and_prioritize_recommendations(self, recommendations: List[IndexRecommendation], 
                                             existing_indexes: List[Dict], table_stats: Dict) -> List[IndexRecommendation]:
        """Filter and prioritize recommendations"""
        # Filter by confidence threshold
        filtered = [r for r in recommendations if r.confidence_score >= self.analysis_config['confidence_threshold']]
        
        # Filter by size limit
        filtered = [r for r in filtered if r.size_estimate_mb <= self.analysis_config['max_index_size_mb']]
        
        # Sort by priority and impact
        priority_order = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
        filtered.sort(key=lambda r: (priority_order.get(r.priority.value, 0), r.estimated_impact), reverse=True)
        
        # Limit number of recommendations per table
        return filtered[:self.analysis_config['max_recommendations_per_table']]
    
    def _store_recommendations(self, recommendations: Dict[str, List[IndexRecommendation]]):
        """Store recommendations in database"""
        try:
            with self.db_config.get_cursor() as cursor:
                for table_name, table_recommendations in recommendations.items():
                    for rec in table_recommendations:
                        cursor.execute("""
                            INSERT INTO index_recommendations.recommendations 
                            (recommendation_id, table_name, columns, index_type, priority,
                             estimated_impact, size_estimate_mb, maintenance_cost, 
                             create_statement, drop_statement, confidence_score, status)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            ON CONFLICT (recommendation_id) DO NOTHING
                        """, (
                            rec.recommendation_id,
                            rec.table_name,
                            rec.columns,
                            rec.index_type.value,
                            rec.priority.value,
                            rec.estimated_impact,
                            rec.size_estimate_mb,
                            rec.maintenance_cost,
                            rec.create_statement,
                            rec.drop_statement,
                            rec.confidence_score,
                            rec.status
                        ))
                
        except Exception as e:
            logger.error(f"Error storing recommendations: {e}")
    
    def get_recommendations_summary(self) -> Dict[str, Any]:
        """Get summary of all recommendations"""
        try:
            with self.db_config.get_cursor(commit=False) as cursor:
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_recommendations,
                        COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_recommendations,
                        COUNT(CASE WHEN priority = 'critical' THEN 1 END) as critical_recommendations,
                        COUNT(CASE WHEN priority = 'high' THEN 1 END) as high_recommendations,
                        AVG(estimated_impact) as avg_estimated_impact,
                        SUM(size_estimate_mb) as total_estimated_size_mb
                    FROM index_recommendations.recommendations
                    WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
                """)
                
                stats = cursor.fetchone()
                
                return {
                    'total_recommendations': stats[0] if stats else 0,
                    'pending_recommendations': stats[1] if stats else 0,
                    'critical_recommendations': stats[2] if stats else 0,
                    'high_recommendations': stats[3] if stats else 0,
                    'avg_estimated_impact': float(stats[4] or 0) if stats else 0,
                    'total_estimated_size_mb': float(stats[5] or 0) if stats else 0,
                    'active_recommendations_count': len(self.active_recommendations),
                    'analysis_config': self.analysis_config
                }
                
        except Exception as e:
            logger.error(f"Error getting recommendations summary: {e}")
            return {'error': str(e)}


def initialize_automated_index_recommendations(db_config: PostgreSQLConfig) -> AutomatedIndexRecommendationSystem:
    """
    Initialize the automated index recommendation system
    
    Args:
        db_config: PostgreSQL database configuration
        
    Returns:
        AutomatedIndexRecommendationSystem instance
    """
    system = AutomatedIndexRecommendationSystem(db_config)
    
    # Run initial analysis
    system.analyze_query_patterns()
    recommendations = system.generate_index_recommendations()
    
    total_recommendations = sum(len(table_recs) for table_recs in recommendations.values())
    logger.info(f"✅ Automated index recommendation system initialized with {total_recommendations} initial recommendations")
    
    return system