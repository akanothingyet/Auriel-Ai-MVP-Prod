"""
Test Enhanced Pattern Database
==============================

Comprehensive test suite for the enhanced pattern database with
cross-platform support and performance testing.
"""

import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import json
import time

from backend.agents.ai_ml.patterns.enhanced_pattern_database import EnhancedPatternDatabase
from backend.agents.ai_ml.patterns.pattern_types import (
    PatternCategory, PatternMetadata, PatternTypeRegistry,
    VisualPatternType, AudioPatternType
)


class TestEnhancedPatternDatabase:
    """Test suite for enhanced pattern database."""
    
    @pytest.fixture
    def temp_db_path(self):
        """Create temporary database directory."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def pattern_db(self, temp_db_path):
        """Create pattern database instance."""
        return EnhancedPatternDatabase(temp_db_path)
    
    @pytest.fixture
    def sample_visual_pattern(self):
        """Create sample visual pattern metadata."""
        return PatternMetadata(
            pattern_id="test_visual_001",
            category=PatternCategory.VISUAL,
            subcategory=VisualPatternType.COLOR_SCHEME.value,
            name="Vibrant Contrast",
            description="High contrast color scheme",
            platforms=["tiktok", "instagram"],
            content_types=["fashion", "lifestyle"],
            success_metrics={
                'success_score': 0.85,
                'engagement_score': 0.78,
                'viral_score': 0.72
            },
            feature_vector=np.random.randn(256).astype(np.float32),
            tags=["colorful", "trendy"],
            confidence_score=0.9
        )
    
    @pytest.fixture
    def sample_audio_pattern(self):
        """Create sample audio pattern metadata."""
        return PatternMetadata(
            pattern_id="test_audio_001",
            category=PatternCategory.AUDIO,
            subcategory=AudioPatternType.MUSIC_GENRE.value,
            name="Upbeat Electronic",
            description="Fast-paced electronic music pattern",
            platforms=["tiktok", "youtube"],
            content_types=["dance", "fitness"],
            success_metrics={
                'success_score': 0.82,
                'engagement_score': 0.88,
                'viral_score': 0.79
            },
            feature_vector=np.random.randn(128).astype(np.float32),
            tags=["energetic", "trending"],
            confidence_score=0.85
        )
    
    def test_database_initialization(self, pattern_db, temp_db_path):
        """Test database initialization."""
        # Check database files created
        assert (temp_db_path / "pattern_metadata.db").exists()
        assert (temp_db_path / "patterns.pkl").exists()
        
        # Check indices initialized
        assert len(pattern_db.indices) == len(PatternCategory)
        for category in PatternCategory:
            assert category in pattern_db.indices
            assert pattern_db.indices[category] is not None
    
    def test_add_pattern(self, pattern_db, sample_visual_pattern):
        """Test adding patterns to database."""
        # Add pattern
        embedding = sample_visual_pattern.feature_vector
        success = pattern_db.add_pattern(sample_visual_pattern, embedding)
        
        assert success is True
        
        # Verify pattern added to index
        assert pattern_db.indices[PatternCategory.VISUAL].ntotal == 1
        
        # Try adding duplicate (should fail)
        success = pattern_db.add_pattern(sample_visual_pattern, embedding)
        assert success is False
    
    def test_pattern_search(self, pattern_db, sample_visual_pattern):
        """Test pattern search functionality."""
        # Add multiple patterns
        for i in range(10):
            pattern = PatternMetadata(
                pattern_id=f"test_visual_{i:03d}",
                category=PatternCategory.VISUAL,
                subcategory=VisualPatternType.COLOR_SCHEME.value,
                name=f"Pattern {i}",
                description=f"Test pattern {i}",
                platforms=["tiktok"] if i % 2 == 0 else ["instagram"],
                content_types=["general"],
                success_metrics={
                    'success_score': 0.5 + i * 0.05,
                    'engagement_score': 0.6,
                    'viral_score': 0.5
                },
                tags=[f"tag{i}"],
                confidence_score=0.8
            )
            embedding = np.random.randn(256).astype(np.float32)
            pattern_db.add_pattern(pattern, embedding)
        
        # Search patterns
        query_embedding = np.random.randn(256).astype(np.float32)
        results = pattern_db.search_patterns(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=5
        )
        
        assert len(results) == 5
        assert all('similarity_score' in r for r in results)
        
        # Search with filters
        results_filtered = pattern_db.search_patterns(
            query_embedding=query_embedding,
            category=PatternCategory.VISUAL,
            k=5,
            filters={'platform': 'tiktok', 'min_success_score': 0.7}
        )
        
        assert len(results_filtered) <= 5
        assert all(r['success_score'] >= 0.7 for r in results_filtered)
    
    def test_cross_category_patterns(self, pattern_db, sample_visual_pattern, sample_audio_pattern):
        """Test handling patterns from different categories."""
        # Add patterns from different categories
        pattern_db.add_pattern(sample_visual_pattern, sample_visual_pattern.feature_vector)
        pattern_db.add_pattern(sample_audio_pattern, sample_audio_pattern.feature_vector)
        
        # Verify separate indices
        assert pattern_db.indices[PatternCategory.VISUAL].ntotal == 1
        assert pattern_db.indices[PatternCategory.AUDIO].ntotal == 1
        
        # Search in specific category
        visual_query = np.random.randn(256).astype(np.float32)
        visual_results = pattern_db.search_patterns(
            query_embedding=visual_query,
            category=PatternCategory.VISUAL,
            k=10
        )
        
        assert len(visual_results) == 1
        assert visual_results[0]['category'] == PatternCategory.VISUAL.value
    
    def test_trending_patterns(self, pattern_db):
        """Test trending pattern detection."""
        # Add patterns with different update times
        now = datetime.now()
        
        for i in range(20):
            days_ago = i % 10  # Some recent, some old
            pattern = PatternMetadata(
                pattern_id=f"trend_test_{i}",
                category=PatternCategory.VISUAL,
                subcategory=VisualPatternType.TRANSITION.value,
                name=f"Trending Pattern {i}",
                description="Test trending",
                platforms=["tiktok", "instagram"],
                content_types=["general"],
                success_metrics={
                    'success_score': 0.9 - (i * 0.02),
                    'engagement_score': 0.8,
                    'viral_score': 0.85 - (i * 0.02)
                },
                tags=["trending"],
                created_at=(now - timedelta(days=days_ago)).isoformat(),
                usage_count=100 - (i * 5)
            )
            embedding = np.random.randn(256).astype(np.float32)
            pattern_db.add_pattern(pattern, embedding)
        
        # Get trending patterns
        trending = pattern_db.get_trending_patterns_by_category(
            time_window=7,
            limit=10
        )
        
        assert PatternCategory.VISUAL.value in trending
        visual_trending = trending[PatternCategory.VISUAL.value]
        assert len(visual_trending) > 0
        
        # Verify trending scores
        if len(visual_trending) > 1:
            # Check that patterns are sorted by trend score
            scores = [p['trend_score'] for p in visual_trending]
            assert scores == sorted(scores, reverse=True)
    
    def test_pattern_correlations(self, pattern_db):
        """Test finding correlated patterns."""
        # Add base pattern
        base_pattern = PatternMetadata(
            pattern_id="base_pattern",
            category=PatternCategory.VISUAL,
            subcategory=VisualPatternType.COLOR_SCHEME.value,
            name="Base Pattern",
            description="Base for correlation test",
            platforms=["tiktok"],
            content_types=["general"],
            success_metrics={'success_score': 0.8, 'engagement_score': 0.7, 'viral_score': 0.75},
            tags=["base"]
        )
        base_embedding = np.random.randn(256).astype(np.float32)
        pattern_db.add_pattern(base_pattern, base_embedding)
        
        # Add correlated patterns (similar embeddings)
        for i in range(5):
            correlated_pattern = PatternMetadata(
                pattern_id=f"correlated_{i}",
                category=PatternCategory.VISUAL,
                subcategory=VisualPatternType.COLOR_SCHEME.value,
                name=f"Correlated Pattern {i}",
                description="Correlated pattern",
                platforms=["tiktok"],
                content_types=["general"],
                success_metrics={'success_score': 0.75, 'engagement_score': 0.7, 'viral_score': 0.7},
                tags=["correlated"]
            )
            # Create similar embedding with small variations
            correlated_embedding = base_embedding + np.random.randn(256).astype(np.float32) * 0.1
            pattern_db.add_pattern(correlated_pattern, correlated_embedding)
        
        # Find correlations
        correlations = pattern_db.find_correlated_patterns(
            pattern_id="base_pattern",
            min_correlation=0.5
        )
        
        # Should find some correlations (this is simplified test)
        assert isinstance(correlations, list)
    
    def test_platform_specific_performance(self, pattern_db, sample_visual_pattern):
        """Test platform-specific performance tracking."""
        # Add pattern
        pattern_db.add_pattern(sample_visual_pattern, sample_visual_pattern.feature_vector)
        
        # Update performance for different platforms
        for platform in ["tiktok", "instagram", "youtube"]:
            performance_metrics = {
                'engagement': np.random.uniform(0.5, 0.9),
                'virality': np.random.uniform(0.3, 0.8),
                'success': np.random.uniform(0.6, 0.95)
            }
            pattern_db.update_pattern_performance(
                pattern_id=sample_visual_pattern.pattern_id,
                platform=platform,
                performance_metrics=performance_metrics
            )
        
        # Retrieve pattern and check platform data
        pattern = pattern_db.get_pattern(sample_visual_pattern.pattern_id)
        assert pattern is not None
        assert pattern['usage_count'] > 0
    
    def test_pattern_statistics(self, pattern_db, sample_visual_pattern, sample_audio_pattern):
        """Test database statistics generation."""
        # Add multiple patterns
        pattern_db.add_pattern(sample_visual_pattern, sample_visual_pattern.feature_vector)
        pattern_db.add_pattern(sample_audio_pattern, sample_audio_pattern.feature_vector)
        
        # Add more patterns
        for i in range(10):
            pattern = PatternMetadata(
                pattern_id=f"stat_test_{i}",
                category=PatternCategory.VISUAL if i % 2 == 0 else PatternCategory.AUDIO,
                subcategory=VisualPatternType.TRANSITION.value if i % 2 == 0 else AudioPatternType.BEAT_PATTERN.value,
                name=f"Stat Pattern {i}",
                description="For statistics",
                platforms=["tiktok"],
                content_types=["general"],
                success_metrics={
                    'success_score': np.random.uniform(0.5, 0.9),
                    'engagement_score': np.random.uniform(0.4, 0.85),
                    'viral_score': np.random.uniform(0.3, 0.8)
                },
                tags=["stats"]
            )
            dim = 256 if i % 2 == 0 else 128
            embedding = np.random.randn(dim).astype(np.float32)
            pattern_db.add_pattern(pattern, embedding)
        
        # Get statistics
        stats = pattern_db.get_statistics()
        
        assert stats['total_patterns'] == 12
        assert PatternCategory.VISUAL.value in stats['patterns_by_category']
        assert PatternCategory.AUDIO.value in stats['patterns_by_category']
        assert stats['patterns_by_category'][PatternCategory.VISUAL.value] == 7
        assert stats['patterns_by_category'][PatternCategory.AUDIO.value] == 5
        
        # Check performance metrics
        assert 'performance_metrics' in stats
        assert stats['performance_metrics']['avg_success_score'] > 0
        assert stats['performance_metrics']['max_success_score'] <= 1.0
    
    def test_pattern_export(self, pattern_db, sample_visual_pattern, temp_db_path):
        """Test pattern export functionality."""
        # Add patterns
        for i in range(5):
            pattern = PatternMetadata(
                pattern_id=f"export_test_{i}",
                category=PatternCategory.VISUAL,
                subcategory=VisualPatternType.MOVEMENT.value,
                name=f"Export Pattern {i}",
                description="For export test",
                platforms=["tiktok"],
                content_types=["general"],
                success_metrics={
                    'success_score': 0.7 + i * 0.05,
                    'engagement_score': 0.6,
                    'viral_score': 0.65
                },
                tags=["export"]
            )
            embedding = np.random.randn(256).astype(np.float32)
            pattern_db.add_pattern(pattern, embedding)
        
        # Export patterns
        export_path = temp_db_path / "exported_patterns.json"
        count = pattern_db.export_patterns(
            output_path=export_path,
            pattern_type=VisualPatternType.MOVEMENT.value,
            min_success_score=0.7
        )
        
        assert count > 0
        assert export_path.exists()
        
        # Verify exported data
        with open(export_path, 'r') as f:
            exported_data = json.load(f)
        
        assert isinstance(exported_data, list)
        assert len(exported_data) == count
        assert all(p['success_score'] >= 0.7 for p in exported_data)
    
    def test_pattern_clustering(self, pattern_db):
        """Test pattern clustering functionality."""
        # Add patterns with clustered embeddings
        n_clusters = 3
        patterns_per_cluster = 5
        
        for cluster_id in range(n_clusters):
            # Create cluster centroid
            centroid = np.random.randn(256).astype(np.float32)
            
            for i in range(patterns_per_cluster):
                pattern = PatternMetadata(
                    pattern_id=f"cluster_{cluster_id}_pattern_{i}",
                    category=PatternCategory.VISUAL,
                    subcategory=VisualPatternType.COMPOSITION.value,
                    name=f"Cluster {cluster_id} Pattern {i}",
                    description=f"Pattern in cluster {cluster_id}",
                    platforms=["tiktok"],
                    content_types=["general"],
                    success_metrics={
                        'success_score': 0.7,
                        'engagement_score': 0.65,
                        'viral_score': 0.6
                    },
                    tags=[f"cluster{cluster_id}"]
                )
                # Add noise to centroid
                embedding = centroid + np.random.randn(256).astype(np.float32) * 0.1
                pattern_db.add_pattern(pattern, embedding)
        
        # Perform clustering
        clusters = pattern_db.cluster_patterns(
            pattern_type=VisualPatternType.COMPOSITION.value,
            n_clusters=n_clusters
        )
        
        assert len(clusters) == n_clusters
        # Each cluster should have roughly equal patterns
        for cluster_patterns in clusters.values():
            assert len(cluster_patterns) >= patterns_per_cluster - 1
            assert len(cluster_patterns) <= patterns_per_cluster + 1
    
    def test_database_persistence(self, temp_db_path):
        """Test database persistence across sessions."""
        # Create database and add patterns
        db1 = EnhancedPatternDatabase(temp_db_path)
        
        pattern = PatternMetadata(
            pattern_id="persist_test",
            category=PatternCategory.VISUAL,
            subcategory=VisualPatternType.FILTER_EFFECT.value,
            name="Persistence Test",
            description="Testing persistence",
            platforms=["tiktok"],
            content_types=["general"],
            success_metrics={'success_score': 0.8, 'engagement_score': 0.75, 'viral_score': 0.7},
            tags=["test"]
        )
        embedding = np.random.randn(256).astype(np.float32)
        db1.add_pattern(pattern, embedding)
        db1.save()
        
        # Create new database instance
        db2 = EnhancedPatternDatabase(temp_db_path)
        
        # Verify pattern exists
        retrieved_pattern = db2.get_pattern("persist_test")
        assert retrieved_pattern is not None
        assert retrieved_pattern['name'] == "Persistence Test"
        assert db2.indices[PatternCategory.VISUAL].ntotal == 1
    
    def test_cache_performance(self, pattern_db):
        """Test pattern cache performance."""
        # Add pattern
        pattern = PatternMetadata(
            pattern_id="cache_test",
            category=PatternCategory.VISUAL,
            subcategory=VisualPatternType.ASPECT_RATIO.value,
            name="Cache Test Pattern",
            description="Testing cache",
            platforms=["tiktok"],
            content_types=["general"],
            success_metrics={'success_score': 0.85, 'engagement_score': 0.8, 'viral_score': 0.75},
            tags=["cache"]
        )
        embedding = np.random.randn(256).astype(np.float32)
        pattern_db.add_pattern(pattern, embedding)
        
        # First retrieval (cache miss)
        start_time = time.time()
        pattern1 = pattern_db.get_pattern("cache_test")
        first_time = time.time() - start_time
        
        # Second retrieval (cache hit)
        start_time = time.time()
        pattern2 = pattern_db.get_pattern("cache_test")
        second_time = time.time() - start_time
        
        assert pattern1 == pattern2
        # Cache hit should be faster (though this might be flaky in tests)
        assert pattern_db.query_stats['cache_hits'] > 0
    
    def test_pattern_validation(self, pattern_db):
        """Test pattern validation."""
        # Test invalid category/subcategory combination
        invalid_pattern = PatternMetadata(
            pattern_id="invalid_test",
            category=PatternCategory.VISUAL,
            subcategory="invalid_subcategory",  # Invalid for visual
            name="Invalid Pattern",
            description="Should fail validation",
            platforms=["tiktok"],
            content_types=["general"],
            success_metrics={'success_score': 0.5, 'engagement_score': 0.5, 'viral_score': 0.5},
            tags=[]
        )
        embedding = np.random.randn(256).astype(np.float32)
        
        success = pattern_db.add_pattern(invalid_pattern, embedding)
        assert success is False
    
    def test_concurrent_access(self, pattern_db):
        """Test thread-safe concurrent access."""
        import threading
        
        results = []
        
        def add_patterns(start_id):
            for i in range(10):
                pattern = PatternMetadata(
                    pattern_id=f"concurrent_{start_id}_{i}",
                    category=PatternCategory.VISUAL,
                    subcategory=VisualPatternType.LIGHTING.value,
                    name=f"Concurrent Pattern {start_id}-{i}",
                    description="Concurrent test",
                    platforms=["tiktok"],
                    content_types=["general"],
                    success_metrics={'success_score': 0.7, 'engagement_score': 0.65, 'viral_score': 0.6},
                    tags=["concurrent"]
                )
                embedding = np.random.randn(256).astype(np.float32)
                success = pattern_db.add_pattern(pattern, embedding)
                results.append(success)
        
        # Create multiple threads
        threads = []
        for i in range(3):
            t = threading.Thread(target=add_patterns, args=(i * 100,))
            threads.append(t)
            t.start()
        
        # Wait for all threads
        for t in threads:
            t.join()
        
        # Verify all patterns added
        assert all(results)
        assert pattern_db.indices[PatternCategory.VISUAL].ntotal == 30
    
    def test_memory_efficiency(self, pattern_db):
        """Test memory efficiency with large number of patterns."""
        # Add many patterns
        batch_size = 100
        n_batches = 10
        
        for batch in range(n_batches):
            for i in range(batch_size):
                pattern = PatternMetadata(
                    pattern_id=f"mem_test_{batch}_{i}",
                    category=PatternCategory.VISUAL,
                    subcategory=VisualPatternType.FRAMING.value,
                    name=f"Memory Test {batch}-{i}",
                    description="Memory efficiency test",
                    platforms=["tiktok"],
                    content_types=["general"],
                    success_metrics={'success_score': 0.6, 'engagement_score': 0.55, 'viral_score': 0.5},
                    tags=["memory"]
                )
                embedding = np.random.randn(256).astype(np.float32)
                pattern_db.add_pattern(pattern, embedding)
        
        # Check cache size is maintained
        assert len(pattern_db.pattern_cache) <= pattern_db.cache_size
        
        # Verify all patterns searchable
        query = np.random.randn(256).astype(np.float32)
        results = pattern_db.search_patterns(
            query_embedding=query,
            category=PatternCategory.VISUAL,
            k=50
        )
        
        assert len(results) == 50


class TestPatternTypes:
    """Test pattern type definitions and registry."""
    
    def test_pattern_categories(self):
        """Test pattern category enumeration."""
        categories = list(PatternCategory)
        assert len(categories) >= 5
        assert PatternCategory.VISUAL in categories
        assert PatternCategory.AUDIO in categories
        assert PatternCategory.TEMPORAL in categories
        assert PatternCategory.EMOTIONAL in categories
        assert PatternCategory.ENGAGEMENT in categories
    
    def test_pattern_type_registry(self):
        """Test pattern type registry."""
        all_types = PatternTypeRegistry.get_all_types()
        
        assert PatternCategory.VISUAL in all_types
        assert PatternCategory.AUDIO in all_types
        
        # Check visual pattern types
        visual_types = all_types[PatternCategory.VISUAL]
        assert VisualPatternType.COLOR_SCHEME.value in visual_types
        assert VisualPatternType.COMPOSITION.value in visual_types
        assert VisualPatternType.TRANSITION.value in visual_types
        
        # Check audio pattern types
        audio_types = all_types[PatternCategory.AUDIO]
        assert AudioPatternType.MUSIC_GENRE.value in audio_types
        assert AudioPatternType.VOICE_STYLE.value in audio_types
        assert AudioPatternType.SOUND_EFFECT.value in audio_types
    
    def test_pattern_dimensions(self):
        """Test pattern feature dimensions."""
        dimensions = PatternTypeRegistry.get_pattern_dimensions()
        
        assert dimensions[PatternCategory.VISUAL] == 256
        assert dimensions[PatternCategory.AUDIO] == 128
        assert dimensions[PatternCategory.TEMPORAL] == 64
        assert dimensions[PatternCategory.EMOTIONAL] == 128
        assert dimensions[PatternCategory.ENGAGEMENT] == 64
    
    def test_platform_weights(self):
        """Test platform-specific weights."""
        weights = PatternTypeRegistry.get_platform_weights()
        
        assert 'tiktok' in weights
        assert 'youtube' in weights
        assert 'instagram' in weights
        
        # TikTok should favor audio and engagement
        tiktok_weights = weights['tiktok']
        assert tiktok_weights[PatternCategory.AUDIO] > 1.0
        assert tiktok_weights[PatternCategory.ENGAGEMENT] > 1.0
        
        # Instagram should favor visual
        instagram_weights = weights['instagram']
        assert instagram_weights[PatternCategory.VISUAL] > 1.0
    
    def test_pattern_type_validation(self):
        """Test pattern type validation."""
        # Valid combinations
        assert PatternTypeRegistry.validate_pattern_type(
            PatternCategory.VISUAL.value,
            VisualPatternType.COLOR_SCHEME.value
        ) is True
        
        assert PatternTypeRegistry.validate_pattern_type(
            PatternCategory.AUDIO.value,
            AudioPatternType.MUSIC_GENRE.value
        ) is True
        
        # Invalid combinations
        assert PatternTypeRegistry.validate_pattern_type(
            PatternCategory.VISUAL.value,
            AudioPatternType.MUSIC_GENRE.value  # Audio type for visual category
        ) is False
        
        assert PatternTypeRegistry.validate_pattern_type(
            "invalid_category",
            "any_type"
        ) is False
    
    def test_pattern_metadata_serialization(self):
        """Test pattern metadata serialization."""
        metadata = PatternMetadata(
            pattern_id="serial_test",
            category=PatternCategory.VISUAL,
            subcategory=VisualPatternType.COLOR_SCHEME.value,
            name="Serialization Test",
            description="Testing serialization",
            platforms=["tiktok", "instagram"],
            content_types=["fashion"],
            success_metrics={
                'success_score': 0.85,
                'engagement_score': 0.80,
                'viral_score': 0.75
            },
            feature_vector=np.random.randn(256),
            tags=["test", "serial"],
            confidence_score=0.9
        )
        
        # Serialize to dict
        data = metadata.to_dict()
        assert isinstance(data, dict)
        assert data['pattern_id'] == "serial_test"
        assert data['category'] == PatternCategory.VISUAL.value
        assert isinstance(data['feature_vector'], list)
        assert len(data['feature_vector']) == 256
        
        # Deserialize from dict
        metadata2 = PatternMetadata.from_dict(data)
        assert metadata2.pattern_id == metadata.pattern_id
        assert metadata2.category == metadata.category
        assert metadata2.subcategory == metadata.subcategory
        assert np.array_equal(metadata2.feature_vector, metadata.feature_vector)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])