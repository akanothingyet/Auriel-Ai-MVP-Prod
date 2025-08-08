"""
Pattern Database
================

Efficient storage and retrieval system for content patterns with indexing and search capabilities.
"""

from typing import List, Dict, Any, Optional, Tuple, Union
import numpy as np
import faiss
import sqlite3
import json
import pickle
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import threading

from ..features.feature_vector import FeatureVector
import logging

logger = logging.getLogger(__name__)


class PatternDatabase:
    """Database for storing and retrieving content patterns efficiently."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize pattern database.
        
        Args:
            db_path: Path to database directory
        """
        if db_path is None:
            db_path = Path("data/pattern_db")
        
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)
        
        # Database components
        self.index_path = self.db_path / "pattern_index.faiss"
        self.metadata_db = self.db_path / "pattern_metadata.db"
        self.pattern_store = self.db_path / "patterns.pkl"
        
        # FAISS index for similarity search
        self.dimension = 128  # Pattern embedding dimension
        self.index = None
        self.pattern_id_map = {}  # Maps index position to pattern ID
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Initialize database
        self._init_database()
        
        # Cache
        self.pattern_cache = {}
        self.cache_size = 1000
        
        # Statistics
        self.query_stats = defaultdict(int)
    
    def _init_database(self):
        """Initialize database components."""
        # Initialize FAISS index
        if self.index_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            
            # Load pattern ID map
            if self.pattern_store.exists():
                with open(self.pattern_store, 'rb') as f:
                    data = pickle.load(f)
                    self.pattern_id_map = data.get('id_map', {})
        else:
            # Create new index with inner product (cosine similarity after L2 norm)
            self.index = faiss.IndexFlatIP(self.dimension)
        
        # Initialize SQLite database
        self._init_metadata_db()
    
    def _init_metadata_db(self):
        """Initialize SQLite metadata database."""
        conn = sqlite3.connect(str(self.metadata_db))
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patterns (
                pattern_id TEXT PRIMARY KEY,
                pattern_type TEXT,
                success_score REAL,
                engagement_score REAL,
                viral_score REAL,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                usage_count INTEGER DEFAULT 0,
                platform TEXT,
                content_category TEXT,
                tags TEXT,
                metadata JSON
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_relationships (
                pattern_id1 TEXT,
                pattern_id2 TEXT,
                relationship_type TEXT,
                similarity_score REAL,
                created_at TIMESTAMP,
                FOREIGN KEY (pattern_id1) REFERENCES patterns(pattern_id),
                FOREIGN KEY (pattern_id2) REFERENCES patterns(pattern_id),
                PRIMARY KEY (pattern_id1, pattern_id2, relationship_type)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_performance (
                pattern_id TEXT,
                content_id TEXT,
                performance_score REAL,
                engagement_metrics JSON,
                timestamp TIMESTAMP,
                FOREIGN KEY (pattern_id) REFERENCES patterns(pattern_id)
            )
        """)
        
        # Create indices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_type ON patterns(pattern_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_success_score ON patterns(success_score)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON patterns(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_platform ON patterns(platform)")
        
        conn.commit()
        conn.close()
    
    def add_pattern(self, 
                   pattern_id: str,
                   pattern_embedding: np.ndarray,
                   pattern_type: str,
                   metrics: Dict[str, float],
                   metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add a new pattern to the database.
        
        Args:
            pattern_id: Unique pattern identifier
            pattern_embedding: Pattern embedding vector
            pattern_type: Type of pattern
            metrics: Performance metrics
            metadata: Additional metadata
            
        Returns:
            Success status
        """
        with self.lock:
            try:
                # Normalize embedding for cosine similarity
                pattern_embedding = pattern_embedding.astype(np.float32)
                norm = np.linalg.norm(pattern_embedding)
                if norm > 0:
                    pattern_embedding = pattern_embedding / norm
                
                # Add to FAISS index
                index_position = self.index.ntotal
                self.index.add(pattern_embedding.reshape(1, -1))
                
                # Update ID map
                self.pattern_id_map[index_position] = pattern_id
                
                # Store metadata in SQLite
                conn = sqlite3.connect(str(self.metadata_db))
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT OR REPLACE INTO patterns 
                    (pattern_id, pattern_type, success_score, engagement_score, 
                     viral_score, created_at, updated_at, platform, 
                     content_category, tags, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pattern_id,
                    pattern_type,
                    metrics.get('success_score', 0.0),
                    metrics.get('engagement_score', 0.0),
                    metrics.get('viral_score', 0.0),
                    datetime.now(),
                    datetime.now(),
                    metadata.get('platform', '') if metadata else '',
                    metadata.get('content_category', '') if metadata else '',
                    json.dumps(metadata.get('tags', [])) if metadata else '[]',
                    json.dumps(metadata) if metadata else '{}'
                ))
                
                conn.commit()
                conn.close()
                
                # Update cache
                self.pattern_cache[pattern_id] = {
                    'embedding': pattern_embedding,
                    'type': pattern_type,
                    'metrics': metrics,
                    'metadata': metadata
                }
                
                # Maintain cache size
                if len(self.pattern_cache) > self.cache_size:
                    # Remove oldest entries
                    oldest = sorted(self.pattern_cache.keys())[:len(self.pattern_cache) // 10]
                    for key in oldest:
                        del self.pattern_cache[key]
                
                return True
                
            except Exception as e:
                logger.error(f"Failed to add pattern: {e}")
                return False
    
    def search_similar_patterns(self, 
                               query_embedding: np.ndarray,
                               k: int = 10,
                               threshold: float = 0.7,
                               pattern_type: Optional[str] = None,
                               filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar patterns using embedding similarity.
        
        Args:
            query_embedding: Query embedding vector
            k: Number of results to return
            threshold: Similarity threshold
            pattern_type: Filter by pattern type
            filters: Additional filters
            
        Returns:
            List of similar patterns with scores
        """
        with self.lock:
            # Update query statistics
            self.query_stats['search_similar'] += 1
            
            # Normalize query embedding
            query_embedding = query_embedding.astype(np.float32)
            norm = np.linalg.norm(query_embedding)
            if norm > 0:
                query_embedding = query_embedding / norm
            
            # Search in FAISS index
            distances, indices = self.index.search(query_embedding.reshape(1, -1), k * 2)
            
            # Filter results
            results = []
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
                if idx < 0:  # Invalid index
                    continue
                
                similarity = float(dist)  # Inner product similarity
                
                if similarity < threshold:
                    continue
                
                # Get pattern ID
                pattern_id = self.pattern_id_map.get(int(idx))
                if not pattern_id:
                    continue
                
                # Apply filters
                query = "SELECT * FROM patterns WHERE pattern_id = ?"
                params = [pattern_id]
                
                if pattern_type:
                    query += " AND pattern_type = ?"
                    params.append(pattern_type)
                
                if filters:
                    if 'min_success_score' in filters:
                        query += " AND success_score >= ?"
                        params.append(filters['min_success_score'])
                    
                    if 'platform' in filters:
                        query += " AND platform = ?"
                        params.append(filters['platform'])
                    
                    if 'created_after' in filters:
                        query += " AND created_at >= ?"
                        params.append(filters['created_after'])
                
                cursor.execute(query, params)
                row = cursor.fetchone()
                
                if row:
                    results.append({
                        'pattern_id': pattern_id,
                        'similarity': similarity,
                        'pattern_type': row[1],
                        'success_score': row[2],
                        'engagement_score': row[3],
                        'viral_score': row[4],
                        'metadata': json.loads(row[10]) if row[10] else {}
                    })
                
                if len(results) >= k:
                    break
            
            conn.close()
            
            # Sort by similarity
            results.sort(key=lambda x: x['similarity'], reverse=True)
            
            return results
    
    def get_pattern(self, pattern_id: str) -> Optional[Dict[str, Any]]:
        """
        Get pattern details by ID.
        
        Args:
            pattern_id: Pattern identifier
            
        Returns:
            Pattern details or None
        """
        # Check cache first
        if pattern_id in self.pattern_cache:
            self.query_stats['cache_hits'] += 1
            return self.pattern_cache[pattern_id].copy()
        
        self.query_stats['cache_misses'] += 1
        
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM patterns WHERE pattern_id = ?", (pattern_id,))
            row = cursor.fetchone()
            
            if not row:
                conn.close()
                return None
            
            # Update usage count
            cursor.execute(
                "UPDATE patterns SET usage_count = usage_count + 1 WHERE pattern_id = ?",
                (pattern_id,)
            )
            conn.commit()
            
            result = {
                'pattern_id': pattern_id,
                'pattern_type': row[1],
                'success_score': row[2],
                'engagement_score': row[3],
                'viral_score': row[4],
                'created_at': row[5],
                'updated_at': row[6],
                'usage_count': row[7] + 1,
                'platform': row[8],
                'content_category': row[9],
                'tags': json.loads(row[10]) if row[10] else [],
                'metadata': json.loads(row[11]) if row[11] else {}
            }
            
            conn.close()
            
            # Update cache
            self.pattern_cache[pattern_id] = result.copy()
            
            return result
    
    def find_pattern_relationships(self, 
                                 pattern_id: str,
                                 relationship_type: Optional[str] = None,
                                 min_similarity: float = 0.5) -> List[Dict[str, Any]]:
        """
        Find relationships between patterns.
        
        Args:
            pattern_id: Pattern identifier
            relationship_type: Type of relationship to find
            min_similarity: Minimum similarity score
            
        Returns:
            List of related patterns
        """
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            query = """
                SELECT pr.*, p.pattern_type, p.success_score
                FROM pattern_relationships pr
                JOIN patterns p ON (
                    CASE 
                        WHEN pr.pattern_id1 = ? THEN pr.pattern_id2 
                        ELSE pr.pattern_id1 
                    END = p.pattern_id
                )
                WHERE (pr.pattern_id1 = ? OR pr.pattern_id2 = ?)
                AND pr.similarity_score >= ?
            """
            
            params = [pattern_id, pattern_id, pattern_id, min_similarity]
            
            if relationship_type:
                query += " AND pr.relationship_type = ?"
                params.append(relationship_type)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            relationships = []
            for row in rows:
                related_id = row[1] if row[0] == pattern_id else row[0]
                relationships.append({
                    'pattern_id': related_id,
                    'relationship_type': row[2],
                    'similarity_score': row[3],
                    'pattern_type': row[5],
                    'success_score': row[6]
                })
            
            conn.close()
            
            # Sort by similarity
            relationships.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            return relationships
    
    def add_pattern_performance(self, 
                              pattern_id: str,
                              content_id: str,
                              performance_score: float,
                              engagement_metrics: Dict[str, float]):
        """
        Add performance data for a pattern instance.
        
        Args:
            pattern_id: Pattern identifier
            content_id: Content identifier
            performance_score: Overall performance score
            engagement_metrics: Detailed engagement metrics
        """
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO pattern_performance 
                (pattern_id, content_id, performance_score, engagement_metrics, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                pattern_id,
                content_id,
                performance_score,
                json.dumps(engagement_metrics),
                datetime.now()
            ))
            
            # Update pattern's average scores
            cursor.execute("""
                UPDATE patterns 
                SET success_score = (
                    SELECT AVG(performance_score) 
                    FROM pattern_performance 
                    WHERE pattern_id = ?
                ),
                updated_at = ?
                WHERE pattern_id = ?
            """, (pattern_id, datetime.now(), pattern_id))
            
            conn.commit()
            conn.close()
    
    def get_trending_patterns(self, 
                            time_window: int = 7,
                            min_usage: int = 5,
                            limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get trending patterns based on recent usage and performance.
        
        Args:
            time_window: Time window in days
            min_usage: Minimum usage count
            limit: Maximum results to return
            
        Returns:
            List of trending patterns
        """
        cutoff_date = datetime.now() - timedelta(days=time_window)
        
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT p.*, 
                       COUNT(pp.content_id) as recent_usage,
                       AVG(pp.performance_score) as avg_performance
                FROM patterns p
                JOIN pattern_performance pp ON p.pattern_id = pp.pattern_id
                WHERE pp.timestamp >= ?
                GROUP BY p.pattern_id
                HAVING recent_usage >= ?
                ORDER BY avg_performance * recent_usage DESC
                LIMIT ?
            """, (cutoff_date, min_usage, limit))
            
            rows = cursor.fetchall()
            
            trending = []
            for row in rows:
                trending.append({
                    'pattern_id': row[0],
                    'pattern_type': row[1],
                    'success_score': row[2],
                    'recent_usage': row[12],
                    'avg_recent_performance': row[13],
                    'trend_score': row[13] * np.log1p(row[12]),  # Performance × log(usage)
                    'metadata': json.loads(row[11]) if row[11] else {}
                })
            
            conn.close()
            
            return trending
    
    def cluster_patterns(self, 
                        pattern_type: Optional[str] = None,
                        n_clusters: int = 10) -> Dict[int, List[str]]:
        """
        Cluster patterns to find pattern families.
        
        Args:
            pattern_type: Filter by pattern type
            n_clusters: Number of clusters
            
        Returns:
            Dictionary mapping cluster ID to pattern IDs
        """
        with self.lock:
            # Get all pattern embeddings
            embeddings = []
            pattern_ids = []
            
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            query = "SELECT pattern_id FROM patterns"
            params = []
            
            if pattern_type:
                query += " WHERE pattern_type = ?"
                params.append(pattern_type)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            # Reconstruct embeddings from FAISS index
            for row in rows:
                pattern_id = row[0]
                
                # Find index position
                index_pos = None
                for pos, pid in self.pattern_id_map.items():
                    if pid == pattern_id:
                        index_pos = pos
                        break
                
                if index_pos is not None and index_pos < self.index.ntotal:
                    # Reconstruct embedding
                    embedding = self.index.reconstruct(int(index_pos))
                    embeddings.append(embedding)
                    pattern_ids.append(pattern_id)
            
            if len(embeddings) < n_clusters:
                logger.warning(f"Not enough patterns for clustering: {len(embeddings)}")
                return {}
            
            # Perform k-means clustering
            embeddings = np.array(embeddings)
            kmeans = faiss.Kmeans(self.dimension, n_clusters, niter=20, verbose=False)
            kmeans.train(embeddings)
            
            # Assign patterns to clusters
            distances, labels = kmeans.index.search(embeddings, 1)
            
            clusters = defaultdict(list)
            for pattern_id, label in zip(pattern_ids, labels.flatten()):
                clusters[int(label)].append(pattern_id)
            
            return dict(clusters)
    
    def export_patterns(self, 
                       output_path: Path,
                       pattern_type: Optional[str] = None,
                       min_success_score: float = 0.0) -> int:
        """
        Export patterns to file.
        
        Args:
            output_path: Output file path
            pattern_type: Filter by pattern type
            min_success_score: Minimum success score
            
        Returns:
            Number of patterns exported
        """
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            query = "SELECT * FROM patterns WHERE success_score >= ?"
            params = [min_success_score]
            
            if pattern_type:
                query += " AND pattern_type = ?"
                params.append(pattern_type)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            patterns = []
            for row in rows:
                pattern_id = row[0]
                
                # Get embedding
                index_pos = None
                for pos, pid in self.pattern_id_map.items():
                    if pid == pattern_id:
                        index_pos = pos
                        break
                
                if index_pos is not None and index_pos < self.index.ntotal:
                    embedding = self.index.reconstruct(int(index_pos))
                    
                    patterns.append({
                        'pattern_id': pattern_id,
                        'pattern_type': row[1],
                        'embedding': embedding.tolist(),
                        'success_score': row[2],
                        'engagement_score': row[3],
                        'viral_score': row[4],
                        'metadata': json.loads(row[11]) if row[11] else {}
                    })
            
            conn.close()
            
            # Save to file
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w') as f:
                json.dump(patterns, f, indent=2)
            
            return len(patterns)
    
    def save(self):
        """Save database to disk."""
        with self.lock:
            # Save FAISS index
            faiss.write_index(self.index, str(self.index_path))
            
            # Save pattern ID map
            with open(self.pattern_store, 'wb') as f:
                pickle.dump({
                    'id_map': self.pattern_id_map,
                    'stats': dict(self.query_stats)
                }, f)
            
            logger.info(f"Saved pattern database with {len(self.pattern_id_map)} patterns")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        with self.lock:
            conn = sqlite3.connect(str(self.metadata_db))
            cursor = conn.cursor()
            
            # Total patterns
            cursor.execute("SELECT COUNT(*) FROM patterns")
            total_patterns = cursor.fetchone()[0]
            
            # Pattern type distribution
            cursor.execute("""
                SELECT pattern_type, COUNT(*) 
                FROM patterns 
                GROUP BY pattern_type
            """)
            type_distribution = dict(cursor.fetchall())
            
            # Performance statistics
            cursor.execute("""
                SELECT 
                    AVG(success_score) as avg_success,
                    MAX(success_score) as max_success,
                    AVG(engagement_score) as avg_engagement,
                    AVG(viral_score) as avg_viral
                FROM patterns
            """)
            perf_stats = cursor.fetchone()
            
            # Recent activity
            cursor.execute("""
                SELECT COUNT(*) 
                FROM patterns 
                WHERE created_at >= datetime('now', '-7 days')
            """)
            recent_patterns = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_patterns': total_patterns,
                'index_size': self.index.ntotal,
                'pattern_type_distribution': type_distribution,
                'performance_statistics': {
                    'avg_success_score': perf_stats[0],
                    'max_success_score': perf_stats[1],
                    'avg_engagement_score': perf_stats[2],
                    'avg_viral_score': perf_stats[3]
                },
                'recent_patterns_7d': recent_patterns,
                'cache_size': len(self.pattern_cache),
                'query_statistics': dict(self.query_stats)
            }