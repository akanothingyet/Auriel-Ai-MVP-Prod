"""
Tests for Query Optimizer
========================

Comprehensive test suite for pattern database query optimization.
"""

import pytest
import numpy as np
from datetime import datetime, timedelta
import tempfile
from pathlib import Path
import time

from backend.agents.ai_ml.patterns.enhanced_pattern_database import EnhancedPatternDatabase
from backend.agents.ai_ml.patterns.query_optimizer import QueryOptimizer, QueryCache, QueryPlanner
from backend.agents.ai_ml.patterns.pattern_types import PatternCategory, PatternMetadata


class TestQueryCache:
    """Test query cache functionality."""
    
    def test_cache_basic_operations(self):
        """Test basic cache operations."""
        cache = QueryCache(max_size=10, ttl_seconds=60)
        
        # Test set and get
        cache.set("key1", {"data": "value1"})
        result = cache.get("key1")
        assert result == {"data": "value1"}
        
        # Test cache miss
        result = cache.get("nonexistent")
        assert result is None
        
        # Test cache stats
        stats = cache.get_stats()
        assert stats['hit_count'] == 1
        assert stats['miss_count'] == 1
        assert stats['cache_size'] == 1
    
    def test_cache_expiration(self):
        """Test cache TTL expiration."""
        cache = QueryCache(max_size=10, ttl_seconds=1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        time.sleep(2)
        assert cache.get("key1") is None
    
    def test_cache_lru_eviction(self):
        """Test LRU eviction policy."""
        cache = QueryCache(max_size=3, ttl_seconds=3600)
        
        # Fill cache
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        
        # Access key1 and key2 to make them more recent
        cache.get("key1")
        cache.get("key2")
        
        # Add new item, should evict key3
        cache.set("key4", "value4")
        
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"
        assert cache.get("key3") is None
        assert cache.get("key4") == "value4"
    
    def test_cache_invalidation(self):
        """Test pattern invalidation."""
        cache = QueryCache()
        
        # Add multiple cache entries
        cache.set("pattern_123_search", "result1")
        cache.set("pattern_123_similar", "result2")
        cache.set("pattern_456_search", "result3")
        
        # Invalidate pattern_123
        cache.invalidate_pattern("pattern_123")
        
        assert cache.get("pattern_123_search") is None
        assert cache.get("pattern_123_similar") is None
        assert cache.get("pattern_456_search") == "result3"


class TestQueryOptimizer:
    """Test query optimizer functionality."""
    
    @pytest.fixture
    def setup_optimizer(self):
        """Set up test optimizer."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            pattern_db = EnhancedPatternDatabase(db_path)
            optimizer = QueryOptimizer(pattern_db)
            
            # Add test patterns
            for i in range(20):
                metadata = PatternMetadata(
                    pattern_id=f"test_pattern_{i}",
                    category=PatternCategory.VISUAL,
                    subcategory="test_subcategory",
                    name=f"Test Pattern {i}",
                    description=f"Test description {i}",
                    platforms=["tiktok", "instagram"],
                    content_types=["video"],
                    success_metrics={
                        "success_score": np.random.random(),
                        "engagement_score": np.random.random(),
                        "viral_score": np.random.random()
                    }
                )
                embedding = np.random.randn(256)  # Visual category dimension
                pattern_db.add_pattern(metadata, embedding)
            
            yield optimizer, pattern_db
    
    def test_basic_search(self, setup_optimizer):
        """Test basic pattern search."""
        optimizer, db = setup_optimizer
        
        query_embedding = np.random.randn(256)
        results = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=5
        )
        
        assert len(results) <= 5
        assert all('pattern_id' in r for r in results)
        assert all('similarity_score' in r for r in results)
    
    def test_search_with_filters(self, setup_optimizer):
        """Test search with filters."""
        optimizer, db = setup_optimizer
        
        query_embedding = np.random.randn(256)
        filters = {
            'min_success_score': 0.5,
            'platform': 'tiktok'
        }
        
        results = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=10,
            filters=filters
        )
        
        # All results should meet filter criteria
        for result in results:
            assert result['success_score'] >= 0.5
            assert 'tiktok' in result['platforms']
    
    def test_distance_metrics(self, setup_optimizer):
        """Test different distance metrics."""
        optimizer, db = setup_optimizer
        
        query_embedding = np.random.randn(256)
        
        # Test cosine distance
        results_cosine = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=5,
            distance_metric='cosine'
        )
        
        # Test euclidean distance
        results_euclidean = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=5,
            distance_metric='euclidean'
        )
        
        # Results should be different due to different metrics
        cosine_ids = [r['pattern_id'] for r in results_cosine]
        euclidean_ids = [r['pattern_id'] for r in results_euclidean]
        assert cosine_ids != euclidean_ids
    
    def test_batch_search(self, setup_optimizer):
        """Test batch search functionality."""
        optimizer, db = setup_optimizer
        
        # Create batch queries
        queries = []
        for i in range(5):
            embedding = np.random.randn(256)
            queries.append((embedding, PatternCategory.VISUAL, {}))
        
        results = optimizer.batch_search(queries, k=3)
        
        assert len(results) == 5
        for batch_result in results:
            assert len(batch_result) <= 3
    
    def test_fuzzy_search(self, setup_optimizer):
        """Test fuzzy text search."""
        optimizer, db = setup_optimizer
        
        results = optimizer.fuzzy_search("Test Pattern", limit=5)
        
        assert len(results) <= 5
        assert all('relevance_score' in r for r in results)
        # Results should be sorted by relevance
        scores = [r['relevance_score'] for r in results]
        assert scores == sorted(scores, reverse=True)
    
    def test_query_recommendations(self, setup_optimizer):
        """Test pattern recommendations."""
        optimizer, db = setup_optimizer
        
        # Get similar patterns
        similar = optimizer.get_query_recommendations(
            pattern_id="test_pattern_0",
            recommendation_type='similar',
            limit=5
        )
        
        assert len(similar) <= 5
        assert all(r['pattern_id'] != "test_pattern_0" for r in similar)
    
    def test_cache_effectiveness(self, setup_optimizer):
        """Test query caching effectiveness."""
        optimizer, db = setup_optimizer
        
        query_embedding = np.random.randn(256)
        
        # First query - cache miss
        start = time.time()
        results1 = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=10,
            use_cache=True
        )
        time1 = time.time() - start
        
        # Second identical query - cache hit
        start = time.time()
        results2 = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=10,
            use_cache=True
        )
        time2 = time.time() - start
        
        # Cached query should be faster
        assert time2 < time1
        assert results1 == results2
        
        # Check cache stats
        stats = optimizer.cache.get_stats()
        assert stats['hit_count'] >= 1


class TestQueryPlanner:
    """Test query planning functionality."""
    
    @pytest.fixture
    def planner(self):
        """Set up test planner."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            pattern_db = EnhancedPatternDatabase(db_path)
            return QueryPlanner(pattern_db)
    
    def test_simple_query_planning(self, planner):
        """Test planning for simple queries."""
        query_spec = {
            'category': 'visual',
            'filters': {'min_success_score': 0.7},
            'limit': 10
        }
        
        plan = planner.plan_complex_query(query_spec)
        
        assert plan['type'] == 'simple'
        assert len(plan['steps']) == 1
        assert plan['steps'][0]['operation'] == 'direct_search'
    
    def test_multi_category_query_planning(self, planner):
        """Test planning for multi-category queries."""
        query_spec = {
            'categories': ['visual', 'audio', 'temporal'],
            'filters': {},
            'limit': 30
        }
        
        plan = planner.plan_complex_query(query_spec)
        
        assert plan['type'] == 'multi_category'
        assert any(step['operation'] == 'parallel_category_search' for step in plan['steps'])
        assert any(step['operation'] == 'merge_results' for step in plan['steps'])
    
    def test_temporal_query_planning(self, planner):
        """Test planning for temporal queries."""
        query_spec = {
            'time_range': {'days': 7},
            'filters': {},
            'limit': 20
        }
        
        plan = planner.plan_complex_query(query_spec)
        
        assert plan['type'] == 'temporal'
        assert any(step['operation'] == 'temporal_filter' for step in plan['steps'])
    
    def test_aggregation_query_planning(self, planner):
        """Test planning for aggregation queries."""
        query_spec = {
            'aggregations': ['count', 'avg_success_score'],
            'filters': {'platform': 'tiktok'},
            'limit': 100
        }
        
        plan = planner.plan_complex_query(query_spec)
        
        assert plan['type'] == 'aggregation'
        assert any(step['operation'] == 'aggregate' for step in plan['steps'])
    
    def test_query_cost_estimation(self, planner):
        """Test query cost estimation."""
        simple_query = {
            'category': 'visual',
            'limit': 10
        }
        
        complex_query = {
            'categories': ['visual', 'audio', 'temporal'],
            'aggregations': ['count', 'avg'],
            'filters': {'min_success_score': 0.8},
            'limit': 100
        }
        
        simple_plan = planner.plan_complex_query(simple_query)
        complex_plan = planner.plan_complex_query(complex_query)
        
        # Complex query should have higher estimated cost
        assert complex_plan['estimated_cost'] > simple_plan['estimated_cost']


class TestOptimizationPerformance:
    """Test query optimization performance."""
    
    @pytest.fixture
    def large_dataset(self):
        """Create large test dataset."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_db"
            pattern_db = EnhancedPatternDatabase(db_path)
            optimizer = QueryOptimizer(pattern_db)
            
            # Add many patterns
            for i in range(1000):
                for category in [PatternCategory.VISUAL, PatternCategory.AUDIO]:
                    metadata = PatternMetadata(
                        pattern_id=f"{category.value}_pattern_{i}",
                        category=category,
                        subcategory=f"subcat_{i % 10}",
                        name=f"{category.value.title()} Pattern {i}",
                        description=f"Description for pattern {i}",
                        platforms=["tiktok"] if i % 2 == 0 else ["instagram"],
                        content_types=["video"],
                        success_metrics={
                            "success_score": np.random.random(),
                            "engagement_score": np.random.random(),
                            "viral_score": np.random.random()
                        }
                    )
                    
                    dimension = pattern_db.dimensions[category]
                    embedding = np.random.randn(dimension)
                    pattern_db.add_pattern(metadata, embedding)
            
            yield optimizer, pattern_db
    
    def test_search_performance(self, large_dataset):
        """Test search performance on large dataset."""
        optimizer, db = large_dataset
        
        # Warm up cache
        query_embedding = np.random.randn(256)
        optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=10
        )
        
        # Measure search time
        start = time.time()
        results = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=50,
            filters={'platform': 'tiktok'}
        )
        search_time = time.time() - start
        
        # Should complete within reasonable time
        assert search_time < 1.0  # Less than 1 second
        assert len(results) <= 50
    
    def test_batch_performance(self, large_dataset):
        """Test batch search performance."""
        optimizer, db = large_dataset
        
        # Create batch of 20 queries
        queries = []
        for i in range(20):
            embedding = np.random.randn(256)
            queries.append((embedding, PatternCategory.VISUAL, {}))
        
        start = time.time()
        results = optimizer.batch_search(queries, k=10)
        batch_time = time.time() - start
        
        # Batch should be more efficient than individual queries
        assert batch_time < 20 * 0.5  # Less than 20 * individual query time
        assert len(results) == 20
    
    def test_cache_hit_performance(self, large_dataset):
        """Test cache hit performance improvement."""
        optimizer, db = large_dataset
        
        query_embedding = np.random.randn(256)
        
        # Clear cache
        optimizer.cache = QueryCache()
        
        # First query - no cache
        start = time.time()
        results1 = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=100
        )
        cold_time = time.time() - start
        
        # Second query - with cache
        start = time.time()
        results2 = optimizer.search_patterns_optimized(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=100
        )
        warm_time = time.time() - start
        
        # Cache hit should be at least 10x faster
        assert warm_time < cold_time / 10
        assert results1 == results2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])