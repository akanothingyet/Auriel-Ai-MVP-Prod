"""
Enhanced Pattern Database
========================

Advanced pattern storage and retrieval system with comprehensive pattern categorization,
multi-index support, and cross-platform optimization.
"""

from typing import List, Dict, Any, Optional, Tuple, Union, Set
import numpy as np
import faiss
import sqlite3
import json
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import threading
import hashlib
from dataclasses import asdict

from .pattern_types import (
    PatternCategory, PatternMetadata, PatternTypeRegistry,
    VisualPatternType, AudioPatternType, TemporalPatternType,
    EmotionalPatternType, EngagementPatternType
)
from ..features.feature_vector import FeatureVector
import logging

logger = logging.getLogger(__name__)


class EnhancedPatternDatabase:
    """Enhanced database for comprehensive pattern storage and retrieval."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize enhanced pattern database.
        
        Args:
            db_path: Path to database directory
        """
        if db_path is None:
            db_path = Path("data/enhanced_pattern_db")
        
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Database components
        self.metadata_db = self.db_path / "pattern_metadata.db"
        self.pattern_store = self.db_path / "patterns.pkl"
        
        # Multiple FAISS indices for different pattern categories
        self.indices: Dict[PatternCategory, faiss.Index] = {}
        self.index_paths: Dict[PatternCategory, Path] = {}
        self.pattern_id_maps: Dict[PatternCategory, Dict[int, str]] = {}
        
        # Get dimensions for each category
        self.dimensions = PatternTypeRegistry.get_pattern_dimensions()
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Initialize database
        self._init_database()
        
        # Cache configuration
        self.pattern_cache = {}
        self.cache_size = 5000  # Increased cache size
        self.cache_stats = defaultdict(int)
        
        # Performance tracking
        self.query_stats = defaultdict(int)
        self.performance_metrics = defaultdict(float)
    
    def _init_database(self):
        """Initialize database components with enhanced schema."""
        # Initialize FAISS indices for each pattern category
        for category in PatternCategory:
            self._init_category_index(category)
        
        # Initialize enhanced SQLite database
        self._init_enhanced_metadata_db()
    
    def _init_category_index(self, category: PatternCategory):
        """Initialize FAISS index for a specific pattern category."""
        index_path = self.db_path / f"pattern_index_{category.value}.faiss"
        self.index_paths[category] = index_path
        
        if index_path.exists():
            self.indices[category] = faiss.read_index(str(index_path))
            
            # Load pattern ID map
            map_path = self.db_path / f"pattern_map_{category.value}.pkl"
            if map_path.exists():
                with open(map_path, 'rb') as f:
                    self.pattern_id_maps[category] = pickle.load(f)
            else:
                self.pattern_id_maps[category] = {}
        else:
            # Create new index with inner product (cosine similarity)
            dimension = self.dimensions.get(category, 128)
            self.indices[category] = faiss.IndexFlatIP(dimension)
            self.pattern_id_maps[category] = {}
    
    def _init_enhanced_metadata_db(self):
        """Initialize enhanced SQLite metadata database."""
        conn = sqlite3.connect(str(self.metadata_db))
        cursor = conn.cursor()
        
        # Enhanced patterns table with categorization
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patterns (
                pattern_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                subcategory TEXT NOT NULL,
                pattern_name TEXT NOT NULL,
                description TEXT,
                pattern_type TEXT,
                success_score REAL,
                engagement_score REAL,
                viral_score REAL,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                usage_count INTEGER DEFAULT 0,
                confidence_score REAL DEFAULT 0.0,
                platforms TEXT,
                content_types TEXT,
                tags TEXT,
                metadata JSON,
                feature_hash TEXT,
                version INTEGER DEFAULT 1
            )
        """)
        
        # Platform-specific pattern performance
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS platform_pattern_performance (
                pattern_id TEXT,
                platform TEXT,
                avg_engagement REAL,
                avg_virality REAL,
                success_rate REAL,
                usage_count INTEGER,
                last_updated TIMESTAMP,
                platform_metadata JSON,
                FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id),
                PRIMARY KEY (pattern_id, platform)
            )
        """)
        
        # Pattern evolution tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_evolution (
                evolution_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_id TEXT,
                version INTEGER,
                change_type TEXT,
                change_description TEXT,
                performance_delta REAL,
                timestamp TIMESTAMP,
                FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id)
            )
        """)
        
        # Cross-pattern correlations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_correlations (
                pattern_id1 TEXT,
                pattern_id2 TEXT,
                correlation_score REAL,
                correlation_type TEXT,
                co_occurrence_count INTEGER,
                synergy_score REAL,
                last_updated TIMESTAMP,
                FOREIGN KEY (pattern_id1) REFERENCES patterns(pattern_id),
                FOREIGN KEY (pattern_id2) REFERENCES patterns(pattern_id),
                PRIMARY KEY (pattern_id1, pattern_id2)
            )
        """)
        
        # Pattern clustering
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_clusters (
                cluster_id TEXT PRIMARY KEY,
                category TEXT,
                cluster_name TEXT,
                centroid_pattern_id TEXT,
                member_count INTEGER,
                avg_performance REAL,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                cluster_metadata JSON
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_cluster_members (
                cluster_id TEXT,
                pattern_id TEXT,
                distance_to_centroid REAL,
                joined_at TIMESTAMP,
                FOREIGN KEY (cluster_id) REFERENCES pattern_clusters(cluster_id),
                FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id),
                PRIMARY KEY (cluster_id, pattern_id)
            )
        """)
        
        # Enhanced indices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_category ON patterns(category, subcategory)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_success ON patterns(success_score DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_viral ON patterns(viral_score DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_usage ON patterns(usage_count DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_updated ON patterns(updated_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_platform_perf ON platform_pattern_performance(platform, avg_engagement DESC)")
        
        conn.commit()
        conn.close()
    
    def add_pattern(self,
                   pattern_metadata: PatternMetadata,
                   pattern_embedding: np.ndarray) -> bool:
        """
        Add a new pattern to the database with enhanced metadata.
        
        Args:
            pattern_metadata: Pattern metadata object
            pattern_embedding: Pattern embedding vector
            
        Returns:
            Success status
        """
        with self.lock:
            try:
                # Validate pattern type
                if not PatternTypeRegistry.validate_pattern_type(
                    pattern_metadata.category.value,
                    pattern_metadata.subcategory
                ):
                    logger.error(f"Invalid pattern type: {pattern_metadata.category}/{pattern_metadata.subcategory}")
                    return False
                
                # Normalize embedding
                pattern_embedding = pattern_embedding.astype(np.float32)
                norm = np.linalg.norm(pattern_embedding)
                if norm > 0:
                    pattern_embedding = pattern_embedding / norm
                
                # Generate feature hash for deduplication
                feature_hash = hashlib.md5(pattern_embedding.tobytes()).hexdigest()
                
                # Check if pattern already exists
                if self._pattern_exists(feature_hash):
                    logger.info(f"Pattern with identical features already exists: {feature_hash}")
                    return False
                
                # Add to appropriate FAISS index
                category = pattern_metadata.category
                index = self.indices[category]
                index_position = index.ntotal
                index.add(pattern_embedding.reshape(1, -1))
                
                # Update ID map
                self.pattern_id_maps[category][index_position] = pattern_metadata.pattern_id
                
                # Store metadata in SQLite
                self._store_pattern_metadata(pattern_metadata, feature_hash)
                
                # Update cache
                self._update_cache(pattern_metadata, pattern_embedding)
                
                # Track performance
                self.performance_metrics['patterns_added'] += 1
                
                return True
                
            except Exception as e:
                logger.error(f"Failed to add pattern: {e}")
                return False
    
    def _pattern_exists(self, feature_hash: str) -> bool:
        """Check if pattern with given feature hash exists."""
        conn = sqlite3.connect(str(self.metadata_db))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM patterns WHERE feature_hash = ?", (feature_hash,))
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    
    def _store_pattern_metadata(self, metadata: PatternMetadata, feature_hash: str):
        """Store pattern metadata in database."""
        conn = sqlite3.connect(str(self.metadata_db))
        cursor = conn.cursor()
        
        # Convert lists to JSON strings
        platforms_json = json.dumps(metadata.platforms)
        content_types_json = json.dumps(metadata.content_types)
        tags_json = json.dumps(metadata.tags or [])
        
        cursor.execute("""
            INSERT OR REPLACE INTO patterns 
            (pattern_id, category, subcategory, pattern_name, description,
             success_score, engagement_score, viral_score, created_at, updated_at,
             usage_count, confidence_score, platforms, content_types, tags,
             metadata, feature_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            metadata.pattern_id,
            metadata.category.value,
            metadata.subcategory,
            metadata.name,
            metadata.description,
            metadata.success_metrics.get('success_score', 0.0),
            metadata.success_metrics.get('engagement_score', 0.0),
            metadata.success_metrics.get('viral_score', 0.0),
            metadata.created_at or datetime.now().isoformat(),
            datetime.now().isoformat(),
            metadata.usage_count,
            metadata.confidence_score,
            platforms_json,
            content_types_json,
            tags_json,
            json.dumps(metadata.to_dict()),
            feature_hash
        ))
        
        # Store platform-specific performance
        for platform in metadata.platforms:
            cursor.execute("""
                INSERT OR IGNORE INTO platform_pattern_performance
                (pattern_id, platform, avg_engagement, avg_virality, success_rate,
                 usage_count, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                metadata.pattern_id,
                platform,
                metadata.success_metrics.get(f'{platform}_engagement', 0.0),
                metadata.success_metrics.get(f'{platform}_virality', 0.0),
                metadata.success_metrics.get(f'{platform}_success_rate', 0.0),
                0,
                datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def search_patterns(self,
                       query_embedding: np.ndarray,
                       category: PatternCategory,
                       k: int = 10,
                       filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar patterns with enhanced filtering.
        
        Args:
            query_embedding: Query embedding vector
            category: Pattern category to search
            k: Number of results
            filters: Additional filters
            
        Returns:
            List of similar patterns
        """
        with self.lock:
            self.query_stats['search_patterns'] += 1
            
            # Normalize query embedding
            query_embedding = query_embedding.astype(np.float32)
            norm = np.linalg.norm(query_embedding)
            if norm > 0:
                query_embedding = query_embedding / norm
            
            # Search in category-specific index
            index = self.indices[category]
            if index.ntotal == 0:
                return []
            
            # Search with larger k for filtering
            search_k = min(k * 3, index.ntotal)
            distances, indices = index.search(query_embedding.reshape(1, -1), search_k)
            
            # Filter and retrieve results
            results = self._filter_search_results(
                distances[0], indices[0], category, filters, k
            )
            
            return results
    
    def _filter_search_results(self,
                             distances: np.ndarray,
                             indices: np.ndarray,
                             category: PatternCategory,
                             filters: Optional[Dict[str, Any]],
                             k: int) -> List[Dict[str, Any]]:
        """Apply filters to search results."""
        results = []
        conn = sqlite3.connect(str(self.metadata_db))
        cursor = conn.cursor()
        
        for dist, idx in zip(distances, indices):
            if idx < 0:  # Invalid index
                continue
            
            # Get pattern ID
            pattern_id = self.pattern_id_maps[category].get(int(idx))
            if not pattern_id:
                continue
            
            # Build query with filters
            query = "SELECT * FROM patterns WHERE pattern_id = ?"
            params = [pattern_id]
            
            if filters:
                if 'subcategory' in filters:
                    query += " AND subcategory = ?"
                    params.append(filters['subcategory'])
                
                if 'min_success_score' in filters:
                    query += " AND success_score >= ?"
                    params.append(filters['min_success_score'])
                
                if 'platform' in filters:
                    query += " AND platforms LIKE ?"
                    params.append(f'%"{filters["platform"]}"%')
                
                if 'content_type' in filters:
                    query += " AND content_types LIKE ?"
                    params.append(f'%"{filters["content_type"]}"%')
            
            cursor.execute(query, params)
            row = cursor.fetchone()
            
            if row:
                pattern_data = self._row_to_pattern_dict(row)
                pattern_data['similarity_score'] = float(dist)
                results.append(pattern_data)
                
                if len(results) >= k:
                    break
        
        conn.close()
        return results
    
    def _row_to_pattern_dict(self, row: tuple) -> Dict[str, Any]:
        """Convert database row to pattern dictionary."""
        return {
            'pattern_id': row[0],
            'category': row[1],
            'subcategory': row[2],
            'name': row[3],
            'description': row[4],
            'success_score': row[6],
            'engagement_score': row[7],
            'viral_score': row[8],
            'usage_count': row[11],
            'confidence_score': row[12],
            'platforms': json.loads(row[13]),
            'content_types': json.loads(row[14]),
            'tags': json.loads(row[15]),
            'metadata': json.loads(row[16]) if row[16] else {}
        }
    
    def get_trending_patterns_by_category(self,
                                        category: Optional[PatternCategory] = None,
                                        platform: Optional[str] = None,
                                        time_window: int = 7,
                                        limit: int = 20) -> Dict[str, List[Dict[str, Any]]]:
        """Get trending patterns organized by category."""
        cutoff_date = (datetime.now() - timedelta(days=time_window)).isoformat()
        
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            query = """
                SELECT p.*, 
                       COUNT(DISTINCT pp.platform) as platform_count,
                       AVG(pp.avg_engagement) as cross_platform_engagement
                FROM patterns p
                LEFT JOIN platform_pattern_performance pp ON p.pattern_id = pp.pattern_id
                WHERE p.updated_at >= ?
            """
            params = [cutoff_date]
            
            if category:
                query += " AND p.category = ?"
                params.append(category.value)
            
            if platform:
                query += " AND pp.platform = ?"
                params.append(platform)
            
            query += """
                GROUP BY p.pattern_id
                HAVING p.usage_count >= 5
                ORDER BY p.viral_score * p.usage_count DESC
                LIMIT ?
            """
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Organize by category
            trending = defaultdict(list)
            for row in rows:
                pattern_data = self._row_to_pattern_dict(row)
                pattern_data['platform_count'] = row[-2]
                pattern_data['cross_platform_engagement'] = row[-1]
                trending[pattern_data['category']].append(pattern_data)
            
            conn.close()
            return dict(trending)
    
    def find_correlated_patterns(self,
                               pattern_id: str,
                               min_correlation: float = 0.7,
                               limit: int = 10) -> List[Dict[str, Any]]:
        """Find patterns that work well together."""
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT pc.*, p1.category, p1.subcategory, p1.pattern_name,
                       p2.category, p2.subcategory, p2.pattern_name
                FROM pattern_correlations pc
                JOIN patterns p1 ON pc.pattern_id1 = p1.pattern_id
                JOIN patterns p2 ON pc.pattern_id2 = p2.pattern_id
                WHERE (pc.pattern_id1 = ? OR pc.pattern_id2 = ?)
                AND pc.correlation_score >= ?
                ORDER BY pc.synergy_score DESC
                LIMIT ?
            """, (pattern_id, pattern_id, min_correlation, limit))
            
            rows = cursor.fetchall()
            
            correlations = []
            for row in rows:
                other_pattern_id = row[1] if row[0] == pattern_id else row[0]
                correlations.append({
                    'pattern_id': other_pattern_id,
                    'correlation_score': row[2],
                    'correlation_type': row[3],
                    'co_occurrence_count': row[4],
                    'synergy_score': row[5],
                    'category': row[8] if row[0] == pattern_id else row[11],
                    'subcategory': row[9] if row[0] == pattern_id else row[12],
                    'name': row[10] if row[0] == pattern_id else row[13]
                })
            
            conn.close()
            return correlations
    
    def update_pattern_performance(self,
                                 pattern_id: str,
                                 platform: str,
                                 performance_metrics: Dict[str, float]):
        """Update pattern performance metrics."""
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            # Update platform-specific performance
            cursor.execute("""
                UPDATE platform_pattern_performance
                SET avg_engagement = (avg_engagement * usage_count + ?) / (usage_count + 1),
                    avg_virality = (avg_virality * usage_count + ?) / (usage_count + 1),
                    success_rate = (success_rate * usage_count + ?) / (usage_count + 1),
                    usage_count = usage_count + 1,
                    last_updated = ?
                WHERE pattern_id = ? AND platform = ?
            """, (
                performance_metrics.get('engagement', 0.0),
                performance_metrics.get('virality', 0.0),
                performance_metrics.get('success', 0.0),
                datetime.now().isoformat(),
                pattern_id,
                platform
            ))
            
            # Update overall pattern scores
            cursor.execute("""
                UPDATE patterns
                SET usage_count = usage_count + 1,
                    updated_at = ?
                WHERE pattern_id = ?
            """, (datetime.now().isoformat(), pattern_id))
            
            # Recalculate average scores
            cursor.execute("""
                UPDATE patterns
                SET success_score = (
                    SELECT AVG(success_rate) FROM platform_pattern_performance
                    WHERE pattern_id = ?
                ),
                engagement_score = (
                    SELECT AVG(avg_engagement) FROM platform_pattern_performance
                    WHERE pattern_id = ?
                ),
                viral_score = (
                    SELECT AVG(avg_virality) FROM platform_pattern_performance
                    WHERE pattern_id = ?
                )
                WHERE pattern_id = ?
            """, (pattern_id, pattern_id, pattern_id, pattern_id))
            
            conn.commit()
            conn.close()
    
    def _update_cache(self, metadata: PatternMetadata, embedding: np.ndarray):
        """Update pattern cache."""
        cache_key = f"{metadata.category.value}:{metadata.pattern_id}"
        self.pattern_cache[cache_key] = {
            'metadata': metadata,
            'embedding': embedding,
            'timestamp': datetime.now()
        }
        
        # Maintain cache size with LRU eviction
        if len(self.pattern_cache) > self.cache_size:
            # Remove oldest entries
            sorted_items = sorted(
                self.pattern_cache.items(),
                key=lambda x: x[1]['timestamp']
            )
            for key, _ in sorted_items[:len(self.pattern_cache) // 10]:
                del self.pattern_cache[key]
    
    def save(self):
        """Save all database components to disk."""
        with self.lock:
            # Save FAISS indices
            for category, index in self.indices.items():
                faiss.write_index(index, str(self.index_paths[category]))
                
                # Save pattern ID maps
                map_path = self.db_path / f"pattern_map_{category.value}.pkl"
                with open(map_path, 'wb') as f:
                    pickle.dump(self.pattern_id_maps[category], f)
            
            # Save cache statistics
            stats_path = self.db_path / "database_stats.json"
            with open(stats_path, 'w') as f:
                json.dump({
                    'query_stats': dict(self.query_stats),
                    'cache_stats': dict(self.cache_stats),
                    'performance_metrics': dict(self.performance_metrics)
                }, f, indent=2)
            
            logger.info(f"Saved enhanced pattern database with {sum(idx.ntotal for idx in self.indices.values())} patterns")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics."""
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            # Category distribution
            cursor.execute("""
                SELECT category, subcategory, COUNT(*) 
                FROM patterns 
                GROUP BY category, subcategory
            """)
            category_dist = {}
            for cat, subcat, count in cursor.fetchall():
                if cat not in category_dist:
                    category_dist[cat] = {}
                category_dist[cat][subcat] = count
            
            # Platform distribution
            cursor.execute("""
                SELECT platform, COUNT(*), AVG(avg_engagement), AVG(avg_virality)
                FROM platform_pattern_performance
                GROUP BY platform
            """)
            platform_stats = {
                row[0]: {
                    'count': row[1],
                    'avg_engagement': row[2],
                    'avg_virality': row[3]
                }
                for row in cursor.fetchall()
            }
            
            # Performance metrics
            cursor.execute("""
                SELECT 
                    AVG(success_score) as avg_success,
                    MAX(success_score) as max_success,
                    AVG(engagement_score) as avg_engagement,
                    AVG(viral_score) as avg_viral,
                    SUM(usage_count) as total_usage
                FROM patterns
            """)
            perf_stats = cursor.fetchone()
            
            conn.close()
            
            return {
                'total_patterns': sum(idx.ntotal for idx in self.indices.values()),
                'patterns_by_category': {
                    cat.value: self.indices[cat].ntotal 
                    for cat in self.indices
                },
                'category_distribution': category_dist,
                'platform_statistics': platform_stats,
                'performance_metrics': {
                    'avg_success_score': perf_stats[0],
                    'max_success_score': perf_stats[1],
                    'avg_engagement_score': perf_stats[2],
                    'avg_viral_score': perf_stats[3],
                    'total_pattern_usage': perf_stats[4]
                },
                'cache_stats': dict(self.cache_stats),
                'query_stats': dict(self.query_stats)
            }