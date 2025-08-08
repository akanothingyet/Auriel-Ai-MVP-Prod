"""
Query Optimizer for Pattern Database
===================================

Advanced query optimization engine with caching, batch processing, and 
intelligent query planning for the pattern recognition database.
"""

from typing import List, Dict, Any, Optional, Tuple, Set, Union
import numpy as np
import faiss
from sklearn.metrics.pairwise import cosine_similarity
import redis
import pickle
import hashlib
import json
from datetime import datetime, timedelta
from collections import defaultdict, OrderedDict
import asyncio
from concurrent.futures import ThreadPoolExecutor
import threading
from functools import lru_cache
import re

from .pattern_types import PatternCategory, PatternMetadata
from .enhanced_pattern_database import EnhancedPatternDatabase
import logging

logger = logging.getLogger(__name__)


class QueryCache:
    """LRU cache for query results with intelligent invalidation."""
    
    def __init__(self, max_size: int = 10000, ttl_seconds: int = 3600):
        """
        Initialize query cache.
        
        Args:
            max_size: Maximum number of cached queries
            ttl_seconds: Time-to-live for cached results
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache = OrderedDict()
        self.access_times = {}
        self.hit_count = 0
        self.miss_count = 0
        self.lock = threading.Lock()
        
        # Try to connect to Redis for distributed caching
        try:
            self.redis_client = redis.Redis(
                host='localhost', 
                port=6379, 
                db=0,
                decode_responses=False
            )
            self.redis_client.ping()
            self.use_redis = True
            logger.info("Connected to Redis for distributed caching")
        except:
            self.redis_client = None
            self.use_redis = False
            logger.info("Redis not available, using local cache only")
    
    def get(self, query_key: str) -> Optional[Any]:
        """Get cached query result."""
        with self.lock:
            # Check Redis first if available
            if self.use_redis:
                try:
                    redis_key = f"pattern_query:{query_key}"
                    cached_data = self.redis_client.get(redis_key)
                    if cached_data:
                        self.hit_count += 1
                        return pickle.loads(cached_data)
                except Exception as e:
                    logger.error(f"Redis get error: {e}")
            
            # Check local cache
            if query_key in self.cache:
                # Check if expired
                if datetime.now() - self.access_times[query_key] > timedelta(seconds=self.ttl_seconds):
                    del self.cache[query_key]
                    del self.access_times[query_key]
                    self.miss_count += 1
                    return None
                
                # Move to end (LRU)
                self.cache.move_to_end(query_key)
                self.access_times[query_key] = datetime.now()
                self.hit_count += 1
                return self.cache[query_key]
            
            self.miss_count += 1
            return None
    
    def set(self, query_key: str, result: Any):
        """Cache query result."""
        with self.lock:
            # Store in Redis if available
            if self.use_redis:
                try:
                    redis_key = f"pattern_query:{query_key}"
                    self.redis_client.setex(
                        redis_key,
                        self.ttl_seconds,
                        pickle.dumps(result)
                    )
                except Exception as e:
                    logger.error(f"Redis set error: {e}")
            
            # Store in local cache
            if query_key in self.cache:
                self.cache.move_to_end(query_key)
            else:
                self.cache[query_key] = result
                
                # Evict oldest if over capacity
                if len(self.cache) > self.max_size:
                    oldest_key = next(iter(self.cache))
                    del self.cache[oldest_key]
                    del self.access_times[oldest_key]
            
            self.access_times[query_key] = datetime.now()
    
    def invalidate_pattern(self, pattern_id: str):
        """Invalidate all queries related to a pattern."""
        with self.lock:
            keys_to_remove = []
            
            # Find all cached queries containing this pattern
            for key in self.cache:
                if pattern_id in key:
                    keys_to_remove.append(key)
            
            # Remove from local cache
            for key in keys_to_remove:
                del self.cache[key]
                del self.access_times[key]
            
            # Remove from Redis
            if self.use_redis:
                try:
                    pattern_keys = self.redis_client.keys(f"pattern_query:*{pattern_id}*")
                    if pattern_keys:
                        self.redis_client.delete(*pattern_keys)
                except Exception as e:
                    logger.error(f"Redis invalidation error: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.hit_count + self.miss_count
        hit_rate = self.hit_count / total_requests if total_requests > 0 else 0
        
        return {
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': hit_rate,
            'cache_size': len(self.cache),
            'max_size': self.max_size,
            'redis_enabled': self.use_redis
        }


class QueryOptimizer:
    """Advanced query optimizer for pattern database."""
    
    def __init__(self, pattern_db: EnhancedPatternDatabase):
        """
        Initialize query optimizer.
        
        Args:
            pattern_db: Pattern database instance
        """
        self.pattern_db = pattern_db
        self.cache = QueryCache()
        
        # Query performance tracking
        self.query_metrics = defaultdict(lambda: {
            'count': 0,
            'total_time': 0,
            'avg_time': 0,
            'last_optimized': None
        })
        
        # Distance metrics
        self.distance_metrics = {
            'cosine': self._cosine_distance,
            'euclidean': self._euclidean_distance,
            'manhattan': self._manhattan_distance,
            'angular': self._angular_distance
        }
        
        # Thread pool for parallel queries
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Query planner
        self.query_planner = QueryPlanner(pattern_db)
    
    def search_patterns_optimized(self,
                                query_embedding: np.ndarray,
                                category: PatternCategory,
                                k: int = 10,
                                filters: Optional[Dict[str, Any]] = None,
                                distance_metric: str = 'cosine',
                                use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Optimized pattern search with caching and multiple distance metrics.
        
        Args:
            query_embedding: Query embedding vector
            category: Pattern category
            k: Number of results
            filters: Additional filters
            distance_metric: Distance metric to use
            use_cache: Whether to use cache
            
        Returns:
            List of matching patterns
        """
        # Generate cache key
        cache_key = self._generate_cache_key(
            query_embedding, category, k, filters, distance_metric
        )
        
        # Check cache
        if use_cache:
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                return cached_result
        
        # Track query performance
        start_time = datetime.now()
        
        # Execute optimized search
        if distance_metric == 'cosine' and not filters:
            # Use FAISS for fast cosine similarity
            results = self._faiss_search(query_embedding, category, k)
        else:
            # Use custom distance metric
            results = self._custom_search(
                query_embedding, category, k, filters, distance_metric
            )
        
        # Update metrics
        elapsed_time = (datetime.now() - start_time).total_seconds()
        self._update_query_metrics(category.value, elapsed_time)
        
        # Cache results
        if use_cache:
            self.cache.set(cache_key, results)
        
        return results
    
    def batch_search(self,
                    queries: List[Tuple[np.ndarray, PatternCategory, Dict[str, Any]]],
                    k: int = 10,
                    distance_metric: str = 'cosine') -> List[List[Dict[str, Any]]]:
        """
        Batch search for multiple queries.
        
        Args:
            queries: List of (embedding, category, filters) tuples
            k: Number of results per query
            distance_metric: Distance metric to use
            
        Returns:
            List of results for each query
        """
        # Group queries by category for efficiency
        category_groups = defaultdict(list)
        for i, (embedding, category, filters) in enumerate(queries):
            category_groups[category].append((i, embedding, filters))
        
        # Process each category group in parallel
        futures = []
        for category, group in category_groups.items():
            future = self.executor.submit(
                self._process_category_batch,
                category, group, k, distance_metric
            )
            futures.append(future)
        
        # Collect results
        all_results = [None] * len(queries)
        for future in futures:
            category_results = future.result()
            for original_idx, results in category_results:
                all_results[original_idx] = results
        
        return all_results
    
    def fuzzy_search(self,
                    query_text: str,
                    category: Optional[PatternCategory] = None,
                    limit: int = 20) -> List[Dict[str, Any]]:
        """
        Fuzzy text search for patterns.
        
        Args:
            query_text: Search query text
            category: Optional category filter
            limit: Maximum results
            
        Returns:
            List of matching patterns
        """
        # Normalize query
        query_text = query_text.lower().strip()
        
        # Generate cache key
        cache_key = f"fuzzy:{query_text}:{category}:{limit}"
        
        # Check cache
        cached_result = self.cache.get(cache_key)
        if cached_result is not None:
            return cached_result
        
        # Perform fuzzy search
        results = []
        conn = self.pattern_db.metadata_db.connect()
        cursor = conn.cursor()
        
        # Build query
        query = """
            SELECT *, 
                   (CASE 
                    WHEN LOWER(pattern_name) = ? THEN 1.0
                    WHEN LOWER(pattern_name) LIKE ? THEN 0.8
                    WHEN LOWER(description) LIKE ? THEN 0.6
                    WHEN LOWER(tags) LIKE ? THEN 0.4
                    ELSE 0.0
                   END) as relevance_score
            FROM patterns
            WHERE relevance_score > 0
        """
        
        params = [
            query_text,
            f"%{query_text}%",
            f"%{query_text}%",
            f"%{query_text}%"
        ]
        
        if category:
            query += " AND category = ?"
            params.append(category.value)
        
        query += " ORDER BY relevance_score DESC, success_score DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        for row in rows:
            pattern_data = self.pattern_db._row_to_pattern_dict(row)
            pattern_data['relevance_score'] = row[-1]
            results.append(pattern_data)
        
        conn.close()
        
        # Cache results
        self.cache.set(cache_key, results)
        
        return results
    
    def get_query_recommendations(self,
                                pattern_id: str,
                                recommendation_type: str = 'similar',
                                limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get pattern recommendations based on a source pattern.
        
        Args:
            pattern_id: Source pattern ID
            recommendation_type: Type of recommendation ('similar', 'complementary', 'next')
            limit: Maximum recommendations
            
        Returns:
            List of recommended patterns
        """
        # Get source pattern
        source_pattern = self.pattern_db.get_pattern(pattern_id)
        if not source_pattern:
            return []
        
        if recommendation_type == 'similar':
            # Find similar patterns in same category
            return self._find_similar_patterns(source_pattern, limit)
        
        elif recommendation_type == 'complementary':
            # Find patterns that work well together
            return self._find_complementary_patterns(source_pattern, limit)
        
        elif recommendation_type == 'next':
            # Find patterns commonly used after this one
            return self._find_next_patterns(source_pattern, limit)
        
        return []
    
    def optimize_query_performance(self):
        """Analyze and optimize query performance."""
        # Identify slow queries
        slow_queries = []
        for category, metrics in self.query_metrics.items():
            if metrics['avg_time'] > 0.5:  # Queries taking > 500ms
                slow_queries.append({
                    'category': category,
                    'avg_time': metrics['avg_time'],
                    'count': metrics['count']
                })
        
        # Optimize indices for slow queries
        for query_info in slow_queries:
            category = PatternCategory(query_info['category'])
            self._optimize_category_index(category)
        
        # Clear old cache entries
        self.cache.cleanup_expired()
        
        # Log optimization results
        logger.info(f"Optimized {len(slow_queries)} slow query categories")
    
    def _generate_cache_key(self,
                          embedding: np.ndarray,
                          category: PatternCategory,
                          k: int,
                          filters: Optional[Dict[str, Any]],
                          distance_metric: str) -> str:
        """Generate unique cache key for query."""
        # Hash embedding
        embedding_hash = hashlib.md5(embedding.tobytes()).hexdigest()[:8]
        
        # Create key components
        key_parts = [
            embedding_hash,
            category.value,
            str(k),
            distance_metric
        ]
        
        # Add filter hash if present
        if filters:
            filter_hash = hashlib.md5(
                json.dumps(filters, sort_keys=True).encode()
            ).hexdigest()[:8]
            key_parts.append(filter_hash)
        
        return ":".join(key_parts)
    
    def _faiss_search(self,
                     query_embedding: np.ndarray,
                     category: PatternCategory,
                     k: int) -> List[Dict[str, Any]]:
        """Fast FAISS-based search."""
        # Normalize embedding
        query_embedding = query_embedding.astype(np.float32)
        norm = np.linalg.norm(query_embedding)
        if norm > 0:
            query_embedding = query_embedding / norm
        
        # Search in FAISS index
        index = self.pattern_db.indices[category]
        if index.ntotal == 0:
            return []
        
        distances, indices = index.search(query_embedding.reshape(1, -1), k)
        
        # Convert to pattern data
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0:
                continue
            
            pattern_id = self.pattern_db.pattern_id_maps[category].get(int(idx))
            if pattern_id:
                pattern = self.pattern_db.get_pattern(pattern_id)
                if pattern:
                    pattern['similarity_score'] = float(dist)
                    results.append(pattern)
        
        return results
    
    def _custom_search(self,
                      query_embedding: np.ndarray,
                      category: PatternCategory,
                      k: int,
                      filters: Optional[Dict[str, Any]],
                      distance_metric: str) -> List[Dict[str, Any]]:
        """Custom search with filters and distance metrics."""
        # Get all patterns in category
        all_patterns = self._get_category_patterns(category, filters)
        
        if not all_patterns:
            return []
        
        # Calculate distances
        distance_func = self.distance_metrics.get(distance_metric, self._cosine_distance)
        pattern_distances = []
        
        for pattern_data in all_patterns:
            # Reconstruct embedding
            pattern_id = pattern_data['pattern_id']
            embedding = self._get_pattern_embedding(pattern_id, category)
            
            if embedding is not None:
                distance = distance_func(query_embedding, embedding)
                pattern_distances.append((distance, pattern_data))
        
        # Sort by distance and return top k
        pattern_distances.sort(key=lambda x: x[0])
        
        results = []
        for distance, pattern_data in pattern_distances[:k]:
            pattern_data['similarity_score'] = 1.0 - distance  # Convert distance to similarity
            results.append(pattern_data)
        
        return results
    
    def _process_category_batch(self,
                              category: PatternCategory,
                              queries: List[Tuple[int, np.ndarray, Dict[str, Any]]],
                              k: int,
                              distance_metric: str) -> List[Tuple[int, List[Dict[str, Any]]]]:
        """Process a batch of queries for a single category."""
        results = []
        
        for original_idx, embedding, filters in queries:
            query_results = self.search_patterns_optimized(
                embedding, category, k, filters, distance_metric, use_cache=True
            )
            results.append((original_idx, query_results))
        
        return results
    
    def _find_similar_patterns(self,
                             source_pattern: Dict[str, Any],
                             limit: int) -> List[Dict[str, Any]]:
        """Find patterns similar to source."""
        # Get source embedding
        category = PatternCategory(source_pattern['category'])
        source_embedding = self._get_pattern_embedding(
            source_pattern['pattern_id'], category
        )
        
        if source_embedding is None:
            return []
        
        # Search for similar patterns
        results = self.search_patterns_optimized(
            source_embedding, category, limit + 1
        )
        
        # Remove source pattern from results
        return [r for r in results if r['pattern_id'] != source_pattern['pattern_id']][:limit]
    
    def _find_complementary_patterns(self,
                                   source_pattern: Dict[str, Any],
                                   limit: int) -> List[Dict[str, Any]]:
        """Find patterns that complement the source."""
        # Query correlated patterns
        correlations = self.pattern_db.find_correlated_patterns(
            source_pattern['pattern_id'],
            min_correlation=0.6,
            limit=limit
        )
        
        # Get full pattern data
        results = []
        for correlation in correlations:
            pattern = self.pattern_db.get_pattern(correlation['pattern_id'])
            if pattern:
                pattern['correlation_score'] = correlation['correlation_score']
                pattern['synergy_score'] = correlation['synergy_score']
                results.append(pattern)
        
        return results
    
    def _find_next_patterns(self,
                          source_pattern: Dict[str, Any],
                          limit: int) -> List[Dict[str, Any]]:
        """Find patterns commonly used after source."""
        # This would require temporal sequence data
        # For now, return patterns from different categories
        results = []
        source_category = PatternCategory(source_pattern['category'])
        
        for category in PatternCategory:
            if category != source_category:
                # Get top patterns from this category
                category_patterns = self.pattern_db.get_trending_patterns_by_category(
                    category=category,
                    limit=limit // len(PatternCategory)
                )
                
                for patterns in category_patterns.values():
                    results.extend(patterns)
        
        return results[:limit]
    
    def _get_category_patterns(self,
                             category: PatternCategory,
                             filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get all patterns in category with filters."""
        conn = self.pattern_db.metadata_db.connect()
        cursor = conn.cursor()
        
        query = "SELECT * FROM patterns WHERE category = ?"
        params = [category.value]
        
        if filters:
            for key, value in filters.items():
                if key == 'min_success_score':
                    query += " AND success_score >= ?"
                    params.append(value)
                elif key == 'platform':
                    query += " AND platforms LIKE ?"
                    params.append(f'%"{value}"%')
                elif key == 'content_type':
                    query += " AND content_types LIKE ?"
                    params.append(f'%"{value}"%')
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        patterns = []
        for row in rows:
            patterns.append(self.pattern_db._row_to_pattern_dict(row))
        
        conn.close()
        return patterns
    
    def _get_pattern_embedding(self,
                             pattern_id: str,
                             category: PatternCategory) -> Optional[np.ndarray]:
        """Get pattern embedding from index."""
        # Find index position
        for pos, pid in self.pattern_db.pattern_id_maps[category].items():
            if pid == pattern_id:
                # Reconstruct embedding
                index = self.pattern_db.indices[category]
                if pos < index.ntotal:
                    return index.reconstruct(int(pos))
        
        return None
    
    def _update_query_metrics(self, category: str, elapsed_time: float):
        """Update query performance metrics."""
        metrics = self.query_metrics[category]
        metrics['count'] += 1
        metrics['total_time'] += elapsed_time
        metrics['avg_time'] = metrics['total_time'] / metrics['count']
        metrics['last_optimized'] = datetime.now()
    
    def _optimize_category_index(self, category: PatternCategory):
        """Optimize index for a category."""
        index = self.pattern_db.indices[category]
        
        if index.ntotal > 10000:
            # For large indices, consider using IVF index
            logger.info(f"Optimizing index for {category.value} with {index.ntotal} patterns")
            # This would involve rebuilding the index with better parameters
            # For now, just log the recommendation
    
    # Distance metric implementations
    def _cosine_distance(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Cosine distance (1 - cosine similarity)."""
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 1.0
        
        return 1.0 - np.dot(vec1, vec2) / (norm1 * norm2)
    
    def _euclidean_distance(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Normalized Euclidean distance."""
        return np.linalg.norm(vec1 - vec2) / np.sqrt(len(vec1))
    
    def _manhattan_distance(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Normalized Manhattan distance."""
        return np.sum(np.abs(vec1 - vec2)) / len(vec1)
    
    def _angular_distance(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Angular distance."""
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 1.0
        
        cos_angle = np.dot(vec1, vec2) / (norm1 * norm2)
        cos_angle = np.clip(cos_angle, -1.0, 1.0)
        return np.arccos(cos_angle) / np.pi


class QueryPlanner:
    """Intelligent query planning for complex pattern searches."""
    
    def __init__(self, pattern_db: EnhancedPatternDatabase):
        """Initialize query planner."""
        self.pattern_db = pattern_db
        self.query_templates = self._load_query_templates()
    
    def plan_complex_query(self,
                         query_spec: Dict[str, Any]) -> Dict[str, Any]:
        """
        Plan execution for complex queries.
        
        Args:
            query_spec: Query specification
            
        Returns:
            Optimized query execution plan
        """
        # Analyze query complexity
        complexity = self._analyze_query_complexity(query_spec)
        
        # Choose execution strategy
        if complexity['is_multi_category']:
            plan = self._plan_multi_category_query(query_spec)
        elif complexity['has_temporal_constraints']:
            plan = self._plan_temporal_query(query_spec)
        elif complexity['requires_aggregation']:
            plan = self._plan_aggregation_query(query_spec)
        else:
            plan = self._plan_simple_query(query_spec)
        
        # Estimate cost
        plan['estimated_cost'] = self._estimate_query_cost(plan)
        
        return plan
    
    def _analyze_query_complexity(self, query_spec: Dict[str, Any]) -> Dict[str, bool]:
        """Analyze query complexity factors."""
        return {
            'is_multi_category': len(query_spec.get('categories', [])) > 1,
            'has_temporal_constraints': 'time_range' in query_spec,
            'requires_aggregation': 'aggregations' in query_spec,
            'has_complex_filters': len(query_spec.get('filters', {})) > 3,
            'needs_correlation': 'correlation_analysis' in query_spec
        }
    
    def _plan_multi_category_query(self, query_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Plan query across multiple categories."""
        return {
            'type': 'multi_category',
            'steps': [
                {
                    'operation': 'parallel_category_search',
                    'categories': query_spec['categories'],
                    'parallelism': len(query_spec['categories'])
                },
                {
                    'operation': 'merge_results',
                    'sort_by': query_spec.get('sort_by', 'relevance')
                }
            ],
            'optimization_hints': ['use_category_sharding', 'enable_result_streaming']
        }
    
    def _plan_temporal_query(self, query_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Plan query with temporal constraints."""
        return {
            'type': 'temporal',
            'steps': [
                {
                    'operation': 'temporal_filter',
                    'time_range': query_spec['time_range']
                },
                {
                    'operation': 'pattern_search',
                    'use_temporal_index': True
                }
            ],
            'optimization_hints': ['use_time_partitioning']
        }
    
    def _plan_aggregation_query(self, query_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Plan query with aggregations."""
        return {
            'type': 'aggregation',
            'steps': [
                {
                    'operation': 'base_search',
                    'filters': query_spec.get('filters', {})
                },
                {
                    'operation': 'aggregate',
                    'aggregations': query_spec['aggregations']
                }
            ],
            'optimization_hints': ['use_pre_aggregated_views']
        }
    
    def _plan_simple_query(self, query_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Plan simple query."""
        return {
            'type': 'simple',
            'steps': [
                {
                    'operation': 'direct_search',
                    'use_cache': True
                }
            ],
            'optimization_hints': []
        }
    
    def _estimate_query_cost(self, plan: Dict[str, Any]) -> float:
        """Estimate query execution cost."""
        base_cost = 1.0
        
        # Factor in parallelism
        if plan['type'] == 'multi_category':
            base_cost *= 0.7  # Parallel execution reduces cost
        
        # Factor in caching
        if any('use_cache' in step for step in plan['steps']):
            base_cost *= 0.5
        
        # Factor in aggregations
        if plan['type'] == 'aggregation':
            base_cost *= 1.5
        
        return base_cost
    
    def _load_query_templates(self) -> Dict[str, Any]:
        """Load predefined query templates."""
        return {
            'viral_patterns': {
                'filters': {'min_viral_score': 0.8},
                'sort_by': 'viral_score',
                'limit': 20
            },
            'platform_specific': {
                'filters': {'platform': None},  # To be filled
                'sort_by': 'platform_performance',
                'limit': 50
            },
            'recent_trending': {
                'time_range': {'days': 7},
                'sort_by': 'trend_score',
                'limit': 30
            }
        }