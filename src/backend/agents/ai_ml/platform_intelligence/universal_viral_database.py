"""
Universal Viral Pattern Database
===============================

Comprehensive database system that stores, indexes, and analyzes viral patterns
across all platforms to enable pattern matching and viral prediction.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Set, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import json
import sqlite3
import pickle
import hashlib
from collections import defaultdict, Counter
import threading
from concurrent.futures import ThreadPoolExecutor
import asyncio

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .federated_learning_system import GlobalPattern

logger = logging.getLogger(__name__)


class ViralityLevel(Enum):
    """Levels of virality for pattern classification."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    VIRAL = "viral"
    SUPER_VIRAL = "super_viral"


class PatternCategory(Enum):
    """Categories of viral patterns."""
    CONTENT_STRUCTURE = "content_structure"
    VISUAL_ELEMENTS = "visual_elements"
    AUDIO_PATTERNS = "audio_patterns"
    TIMING_PATTERNS = "timing_patterns"
    ENGAGEMENT_TRIGGERS = "engagement_triggers"
    PLATFORM_MECHANICS = "platform_mechanics"
    AUDIENCE_BEHAVIOR = "audience_behavior"
    TREND_ALIGNMENT = "trend_alignment"


class PatternSource(Enum):
    """Source of the viral pattern."""
    USER_GENERATED = "user_generated"
    ALGORITHM_DISCOVERED = "algorithm_discovered"
    FEDERATED_LEARNING = "federated_learning"
    TREND_ANALYSIS = "trend_analysis"
    COMPETITOR_ANALYSIS = "competitor_analysis"
    PLATFORM_API = "platform_api"


@dataclass
class ViralPattern:
    """Universal viral pattern that works across platforms."""
    pattern_id: str
    pattern_name: str
    category: PatternCategory
    source: PatternSource
    discovery_date: datetime
    
    # Pattern characteristics
    pattern_features: Dict[str, Any]
    vector_embedding: np.ndarray
    
    # Platform performance
    platform_performance: Dict[Platform, float]
    applicable_platforms: Set[Platform]
    
    # Virality metrics
    virality_score: float
    virality_level: ViralityLevel
    success_rate: float
    usage_count: int
    
    # Pattern metadata
    content_types: List[str]
    audience_segments: List[str]
    trending_periods: List[Tuple[datetime, datetime]]
    
    # Validation and confidence
    confidence_score: float
    validation_samples: int
    last_validated: datetime
    
    # Relationships
    related_patterns: List[str] = field(default_factory=list)
    evolution_chain: List[str] = field(default_factory=list)
    
    # Usage tracking
    successful_applications: List[Dict[str, Any]] = field(default_factory=list)
    failed_applications: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class PatternQuery:
    """Query for searching viral patterns."""
    platforms: Optional[List[Platform]] = None
    categories: Optional[List[PatternCategory]] = None
    content_types: Optional[List[str]] = None
    min_virality_score: Optional[float] = None
    min_success_rate: Optional[float] = None
    time_range: Optional[Tuple[datetime, datetime]] = None
    keywords: Optional[List[str]] = None
    similarity_vector: Optional[np.ndarray] = None
    limit: int = 50


@dataclass
class PatternInsight:
    """Insight derived from pattern analysis."""
    insight_id: str
    insight_type: str
    title: str
    description: str
    related_patterns: List[str]
    confidence: float
    actionable_recommendations: List[str]
    impact_potential: float
    discovery_date: datetime


class PatternVectorizer:
    """Vectorizer for converting patterns to numerical representations."""
    
    def __init__(self, vector_dim: int = 512):
        """Initialize pattern vectorizer."""
        self.vector_dim = vector_dim
        self.feature_extractors = {
            'content_features': self._extract_content_features,
            'performance_features': self._extract_performance_features,
            'temporal_features': self._extract_temporal_features,
            'platform_features': self._extract_platform_features
        }
    
    def vectorize_pattern(self, pattern: ViralPattern) -> np.ndarray:
        """Convert pattern to vector representation."""
        feature_vectors = []
        
        for extractor_name, extractor_func in self.feature_extractors.items():
            features = extractor_func(pattern)
            feature_vectors.extend(features)
        
        # Pad or truncate to desired dimension
        if len(feature_vectors) < self.vector_dim:
            feature_vectors.extend([0.0] * (self.vector_dim - len(feature_vectors)))
        elif len(feature_vectors) > self.vector_dim:
            feature_vectors = feature_vectors[:self.vector_dim]
        
        return np.array(feature_vectors, dtype=np.float32)
    
    def _extract_content_features(self, pattern: ViralPattern) -> List[float]:
        """Extract content-related features."""
        features = []
        
        # Basic content metrics
        features.append(pattern.virality_score)
        features.append(pattern.success_rate)
        features.append(float(pattern.usage_count) / 1000.0)  # Normalized
        
        # Platform distribution
        total_platforms = len(Platform)
        platform_coverage = len(pattern.applicable_platforms) / total_platforms
        features.append(platform_coverage)
        
        # Performance variance
        if pattern.platform_performance:
            performances = list(pattern.platform_performance.values())
            features.append(np.mean(performances))
            features.append(np.std(performances))
        else:
            features.extend([0.0, 0.0])
        
        # Category encoding (one-hot style)
        category_map = {cat: i for i, cat in enumerate(PatternCategory)}
        category_vector = [0.0] * len(PatternCategory)
        if pattern.category in category_map:
            category_vector[category_map[pattern.category]] = 1.0
        features.extend(category_vector)
        
        return features
    
    def _extract_performance_features(self, pattern: ViralPattern) -> List[float]:
        """Extract performance-related features."""
        features = []
        
        # Virality level encoding
        virality_levels = {level: i for i, level in enumerate(ViralityLevel)}
        virality_vector = [0.0] * len(ViralityLevel)
        if pattern.virality_level in virality_levels:
            virality_vector[virality_levels[pattern.virality_level]] = 1.0
        features.extend(virality_vector)
        
        # Success/failure ratio
        total_applications = len(pattern.successful_applications) + len(pattern.failed_applications)
        if total_applications > 0:
            success_ratio = len(pattern.successful_applications) / total_applications
        else:
            success_ratio = 0.0
        features.append(success_ratio)
        
        # Confidence and validation
        features.append(pattern.confidence_score)
        features.append(min(pattern.validation_samples / 100.0, 1.0))  # Normalized
        
        return features
    
    def _extract_temporal_features(self, pattern: ViralPattern) -> List[float]:
        """Extract temporal features."""
        features = []
        
        # Age of pattern (days since discovery)
        age_days = (datetime.now() - pattern.discovery_date).days
        features.append(min(age_days / 365.0, 1.0))  # Normalized to years
        
        # Recency of validation
        validation_age = (datetime.now() - pattern.last_validated).days
        features.append(min(validation_age / 30.0, 1.0))  # Normalized to months
        
        # Trending periods frequency
        features.append(min(len(pattern.trending_periods) / 10.0, 1.0))
        
        # Current trend status
        current_time = datetime.now()
        currently_trending = any(
            start <= current_time <= end 
            for start, end in pattern.trending_periods
        )
        features.append(1.0 if currently_trending else 0.0)
        
        return features
    
    def _extract_platform_features(self, pattern: ViralPattern) -> List[float]:
        """Extract platform-specific features."""
        features = []
        
        # Platform performance encoding
        for platform in Platform:
            performance = pattern.platform_performance.get(platform, 0.0)
            features.append(performance)
        
        # Platform applicability
        for platform in Platform:
            applicable = 1.0 if platform in pattern.applicable_platforms else 0.0
            features.append(applicable)
        
        return features


class PatternSimilarityEngine:
    """Engine for calculating pattern similarities."""
    
    def __init__(self, vectorizer: PatternVectorizer):
        """Initialize similarity engine."""
        self.vectorizer = vectorizer
        
    def calculate_similarity(self, pattern1: ViralPattern, pattern2: ViralPattern) -> float:
        """Calculate similarity between two patterns."""
        # Get vector embeddings
        vec1 = pattern1.vector_embedding
        if vec1 is None:
            vec1 = self.vectorizer.vectorize_pattern(pattern1)
        
        vec2 = pattern2.vector_embedding
        if vec2 is None:
            vec2 = self.vectorizer.vectorize_pattern(pattern2)
        
        # Cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def find_similar_patterns(self, target_pattern: ViralPattern, 
                            candidate_patterns: List[ViralPattern],
                            threshold: float = 0.7,
                            limit: int = 10) -> List[Tuple[ViralPattern, float]]:
        """Find patterns similar to target pattern."""
        similarities = []
        
        for candidate in candidate_patterns:
            if candidate.pattern_id != target_pattern.pattern_id:
                similarity = self.calculate_similarity(target_pattern, candidate)
                if similarity >= threshold:
                    similarities.append((candidate, similarity))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:limit]
    
    def cluster_patterns(self, patterns: List[ViralPattern], 
                        num_clusters: int = 10) -> Dict[int, List[ViralPattern]]:
        """Cluster patterns by similarity."""
        if not patterns:
            return {}
        
        # Get all pattern vectors
        vectors = []
        for pattern in patterns:
            if pattern.vector_embedding is not None:
                vectors.append(pattern.vector_embedding)
            else:
                vectors.append(self.vectorizer.vectorize_pattern(pattern))
        
        vectors = np.array(vectors)
        
        # Simple K-means clustering (in production, use sklearn)
        clusters = self._simple_kmeans(vectors, num_clusters)
        
        # Group patterns by cluster
        clustered_patterns = defaultdict(list)
        for i, cluster_id in enumerate(clusters):
            clustered_patterns[cluster_id].append(patterns[i])
        
        return dict(clustered_patterns)
    
    def _simple_kmeans(self, vectors: np.ndarray, k: int, max_iters: int = 100) -> List[int]:
        """Simple K-means implementation."""
        n_samples, n_features = vectors.shape
        
        # Initialize centroids randomly
        centroids = vectors[np.random.choice(n_samples, k, replace=False)]
        
        for _ in range(max_iters):
            # Assign points to nearest centroid
            distances = np.sqrt(((vectors - centroids[:, np.newaxis])**2).sum(axis=2))
            clusters = np.argmin(distances, axis=0)
            
            # Update centroids
            new_centroids = np.array([vectors[clusters == i].mean(axis=0) for i in range(k)])
            
            # Check convergence
            if np.allclose(centroids, new_centroids):
                break
            
            centroids = new_centroids
        
        return clusters.tolist()


class UniversalViralDatabase:
    """Main database for storing and querying viral patterns."""
    
    def __init__(self, db_path: str = "viral_patterns.db", vector_dim: int = 512):
        """Initialize viral pattern database."""
        self.db_path = db_path
        self.vector_dim = vector_dim
        
        # Initialize components
        self.vectorizer = PatternVectorizer(vector_dim)
        self.similarity_engine = PatternSimilarityEngine(self.vectorizer)
        
        # In-memory cache for fast access
        self.pattern_cache: Dict[str, ViralPattern] = {}
        self.pattern_index: Dict[str, List[str]] = defaultdict(list)  # Category -> pattern_ids
        
        # Threading for concurrent access
        self.lock = threading.RLock()
        
        # Initialize database
        self._initialize_database()
        self._load_patterns_to_cache()
        
        logger.info(f"Universal viral database initialized with {len(self.pattern_cache)} patterns")
    
    def _initialize_database(self):
        """Initialize SQLite database schema."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Main patterns table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patterns (
                    pattern_id TEXT PRIMARY KEY,
                    pattern_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    discovery_date TEXT NOT NULL,
                    pattern_features TEXT,
                    vector_embedding BLOB,
                    platform_performance TEXT,
                    applicable_platforms TEXT,
                    virality_score REAL NOT NULL,
                    virality_level TEXT NOT NULL,
                    success_rate REAL NOT NULL,
                    usage_count INTEGER DEFAULT 0,
                    content_types TEXT,
                    audience_segments TEXT,
                    trending_periods TEXT,
                    confidence_score REAL NOT NULL,
                    validation_samples INTEGER DEFAULT 0,
                    last_validated TEXT,
                    related_patterns TEXT,
                    evolution_chain TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Pattern applications table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pattern_applications (
                    application_id TEXT PRIMARY KEY,
                    pattern_id TEXT NOT NULL,
                    application_type TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    success BOOLEAN NOT NULL,
                    performance_metrics TEXT,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (pattern_id) REFERENCES patterns (pattern_id)
                )
            """)
            
            # Pattern insights table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pattern_insights (
                    insight_id TEXT PRIMARY KEY,
                    insight_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    related_patterns TEXT,
                    confidence REAL NOT NULL,
                    recommendations TEXT,
                    impact_potential REAL NOT NULL,
                    discovery_date TEXT NOT NULL
                )
            """)
            
            # Create indexes for faster queries
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON patterns (category)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_virality_score ON patterns (virality_score)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_platform_apps ON pattern_applications (platform)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_success ON pattern_applications (success)")
            
            conn.commit()
    
    def _load_patterns_to_cache(self):
        """Load patterns from database to in-memory cache."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM patterns")
            
            for row in cursor.fetchall():
                pattern = self._row_to_pattern(row)
                self.pattern_cache[pattern.pattern_id] = pattern
                
                # Update index
                self.pattern_index[pattern.category.value].append(pattern.pattern_id)
    
    def _row_to_pattern(self, row: Tuple) -> ViralPattern:
        """Convert database row to ViralPattern object."""
        (pattern_id, pattern_name, category, source, discovery_date,
         pattern_features, vector_embedding, platform_performance, applicable_platforms,
         virality_score, virality_level, success_rate, usage_count,
         content_types, audience_segments, trending_periods,
         confidence_score, validation_samples, last_validated,
         related_patterns, evolution_chain, created_at, updated_at) = row
        
        return ViralPattern(
            pattern_id=pattern_id,
            pattern_name=pattern_name,
            category=PatternCategory(category),
            source=PatternSource(source),
            discovery_date=datetime.fromisoformat(discovery_date),
            pattern_features=json.loads(pattern_features) if pattern_features else {},
            vector_embedding=pickle.loads(vector_embedding) if vector_embedding else None,
            platform_performance={
                Platform(k): v for k, v in json.loads(platform_performance).items()
            } if platform_performance else {},
            applicable_platforms={
                Platform(p) for p in json.loads(applicable_platforms)
            } if applicable_platforms else set(),
            virality_score=virality_score,
            virality_level=ViralityLevel(virality_level),
            success_rate=success_rate,
            usage_count=usage_count,
            content_types=json.loads(content_types) if content_types else [],
            audience_segments=json.loads(audience_segments) if audience_segments else [],
            trending_periods=[
                (datetime.fromisoformat(start), datetime.fromisoformat(end))
                for start, end in json.loads(trending_periods)
            ] if trending_periods else [],
            confidence_score=confidence_score,
            validation_samples=validation_samples,
            last_validated=datetime.fromisoformat(last_validated),
            related_patterns=json.loads(related_patterns) if related_patterns else [],
            evolution_chain=json.loads(evolution_chain) if evolution_chain else []
        )
    
    def _pattern_to_row(self, pattern: ViralPattern) -> Tuple:
        """Convert ViralPattern to database row."""
        return (
            pattern.pattern_id,
            pattern.pattern_name,
            pattern.category.value,
            pattern.source.value,
            pattern.discovery_date.isoformat(),
            json.dumps(pattern.pattern_features),
            pickle.dumps(pattern.vector_embedding) if pattern.vector_embedding is not None else None,
            json.dumps({k.value: v for k, v in pattern.platform_performance.items()}),
            json.dumps([p.value for p in pattern.applicable_platforms]),
            pattern.virality_score,
            pattern.virality_level.value,
            pattern.success_rate,
            pattern.usage_count,
            json.dumps(pattern.content_types),
            json.dumps(pattern.audience_segments),
            json.dumps([
                (start.isoformat(), end.isoformat())
                for start, end in pattern.trending_periods
            ]),
            pattern.confidence_score,
            pattern.validation_samples,
            pattern.last_validated.isoformat(),
            json.dumps(pattern.related_patterns),
            json.dumps(pattern.evolution_chain)
        )
    
    def add_pattern(self, pattern: ViralPattern) -> bool:
        """Add a new viral pattern to the database."""
        try:
            with self.lock:
                # Generate vector embedding if not present
                if pattern.vector_embedding is None:
                    pattern.vector_embedding = self.vectorizer.vectorize_pattern(pattern)
                
                # Store in database
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT OR REPLACE INTO patterns VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, self._pattern_to_row(pattern))
                    conn.commit()
                
                # Update cache
                self.pattern_cache[pattern.pattern_id] = pattern
                self.pattern_index[pattern.category.value].append(pattern.pattern_id)
                
                logger.info(f"Added pattern: {pattern.pattern_id} ({pattern.category.value})")
                return True
                
        except Exception as e:
            logger.error(f"Error adding pattern {pattern.pattern_id}: {str(e)}")
            return False
    
    def get_pattern(self, pattern_id: str) -> Optional[ViralPattern]:
        """Get a pattern by ID."""
        with self.lock:
            return self.pattern_cache.get(pattern_id)
    
    def search_patterns(self, query: PatternQuery) -> List[ViralPattern]:
        """Search patterns based on query criteria."""
        with self.lock:
            candidates = list(self.pattern_cache.values())
            results = []
            
            for pattern in candidates:
                if self._matches_query(pattern, query):
                    results.append(pattern)
            
            # Sort by relevance
            results = self._sort_by_relevance(results, query)
            
            return results[:query.limit]
    
    def _matches_query(self, pattern: ViralPattern, query: PatternQuery) -> bool:
        """Check if pattern matches query criteria."""
        # Platform filter
        if query.platforms:
            if not any(platform in pattern.applicable_platforms for platform in query.platforms):
                return False
        
        # Category filter
        if query.categories:
            if pattern.category not in query.categories:
                return False
        
        # Content type filter
        if query.content_types:
            if not any(ct in pattern.content_types for ct in query.content_types):
                return False
        
        # Virality score filter
        if query.min_virality_score:
            if pattern.virality_score < query.min_virality_score:
                return False
        
        # Success rate filter
        if query.min_success_rate:
            if pattern.success_rate < query.min_success_rate:
                return False
        
        # Time range filter
        if query.time_range:
            start_time, end_time = query.time_range
            if not (start_time <= pattern.discovery_date <= end_time):
                return False
        
        # Keyword filter
        if query.keywords:
            text_to_search = f"{pattern.pattern_name} {pattern.pattern_features}".lower()
            if not any(keyword.lower() in text_to_search for keyword in query.keywords):
                return False
        
        return True
    
    def _sort_by_relevance(self, patterns: List[ViralPattern], query: PatternQuery) -> List[ViralPattern]:
        """Sort patterns by relevance to query."""
        def relevance_score(pattern: ViralPattern) -> float:
            score = 0.0
            
            # Virality score weight
            score += pattern.virality_score * 0.3
            
            # Success rate weight
            score += pattern.success_rate * 0.2
            
            # Usage count weight (normalized)
            score += min(pattern.usage_count / 1000.0, 0.2) * 0.1
            
            # Confidence score weight
            score += pattern.confidence_score * 0.2
            
            # Recency weight
            age_days = (datetime.now() - pattern.discovery_date).days
            recency_score = max(0, 1 - age_days / 365.0)  # Decay over a year
            score += recency_score * 0.1
            
            # Vector similarity weight (if provided)
            if query.similarity_vector is not None and pattern.vector_embedding is not None:
                similarity = np.dot(query.similarity_vector, pattern.vector_embedding) / (
                    np.linalg.norm(query.similarity_vector) * np.linalg.norm(pattern.vector_embedding)
                )
                score += max(0, similarity) * 0.1
            
            return score
        
        return sorted(patterns, key=relevance_score, reverse=True)
    
    def find_similar_patterns(self, pattern_id: str, limit: int = 10, 
                            threshold: float = 0.7) -> List[Tuple[ViralPattern, float]]:
        """Find patterns similar to given pattern."""
        target_pattern = self.get_pattern(pattern_id)
        if not target_pattern:
            return []
        
        with self.lock:
            candidates = [p for p in self.pattern_cache.values() if p.pattern_id != pattern_id]
            
        return self.similarity_engine.find_similar_patterns(
            target_pattern, candidates, threshold, limit
        )
    
    def get_trending_patterns(self, platform: Optional[Platform] = None,
                            days: int = 30) -> List[ViralPattern]:
        """Get currently trending patterns."""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        with self.lock:
            trending_patterns = []
            
            for pattern in self.pattern_cache.values():
                # Check if pattern is currently trending
                currently_trending = any(
                    start <= datetime.now() <= end
                    for start, end in pattern.trending_periods
                )
                
                # Check if pattern has recent activity
                recent_activity = pattern.last_validated >= cutoff_date
                
                # Platform filter
                platform_matches = True
                if platform:
                    platform_matches = platform in pattern.applicable_platforms
                
                if (currently_trending or recent_activity) and platform_matches:
                    trending_patterns.append(pattern)
            
            # Sort by virality score and recency
            trending_patterns.sort(
                key=lambda p: (p.virality_score, -((datetime.now() - p.last_validated).days)),
                reverse=True
            )
            
            return trending_patterns
    
    def record_pattern_application(self, pattern_id: str, platform: Platform,
                                 success: bool, performance_metrics: Dict[str, Any]) -> bool:
        """Record an application of a pattern."""
        try:
            application_id = f"app_{pattern_id}_{datetime.now().timestamp()}"
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO pattern_applications VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    application_id,
                    pattern_id,
                    "content_optimization",
                    platform.value,
                    success,
                    json.dumps(performance_metrics),
                    datetime.now().isoformat()
                ))
                conn.commit()
            
            # Update pattern usage statistics
            with self.lock:
                if pattern_id in self.pattern_cache:
                    pattern = self.pattern_cache[pattern_id]
                    pattern.usage_count += 1
                    
                    application_data = {
                        "platform": platform.value,
                        "success": success,
                        "metrics": performance_metrics,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    if success:
                        pattern.successful_applications.append(application_data)
                    else:
                        pattern.failed_applications.append(application_data)
                    
                    # Update success rate
                    total_apps = len(pattern.successful_applications) + len(pattern.failed_applications)
                    if total_apps > 0:
                        pattern.success_rate = len(pattern.successful_applications) / total_apps
                    
                    # Save updated pattern
                    self.add_pattern(pattern)
            
            return True
            
        except Exception as e:
            logger.error(f"Error recording pattern application: {str(e)}")
            return False
    
    def analyze_pattern_evolution(self, pattern_id: str) -> Dict[str, Any]:
        """Analyze how a pattern has evolved over time."""
        pattern = self.get_pattern(pattern_id)
        if not pattern:
            return {}
        
        # Get application history
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM pattern_applications 
                WHERE pattern_id = ? 
                ORDER BY timestamp
            """, (pattern_id,))
            
            applications = cursor.fetchall()
        
        if not applications:
            return {"error": "No application history found"}
        
        # Analyze trends
        success_over_time = []
        platform_distribution = Counter()
        performance_trends = defaultdict(list)
        
        for app in applications:
            (app_id, pat_id, app_type, platform, success, metrics, timestamp) = app
            
            success_over_time.append({
                "timestamp": timestamp,
                "success": success,
                "platform": platform
            })
            
            platform_distribution[platform] += 1
            
            if metrics:
                try:
                    metrics_data = json.loads(metrics)
                    for key, value in metrics_data.items():
                        if isinstance(value, (int, float)):
                            performance_trends[key].append(value)
                except json.JSONDecodeError:
                    continue
        
        # Calculate evolution metrics
        total_applications = len(applications)
        successful_applications = sum(1 for app in applications if app[4])  # success column
        current_success_rate = successful_applications / total_applications if total_applications > 0 else 0
        
        # Performance trend analysis
        trend_analysis = {}
        for metric, values in performance_trends.items():
            if len(values) > 1:
                trend_analysis[metric] = {
                    "average": np.mean(values),
                    "trend": "improving" if values[-1] > values[0] else "declining",
                    "volatility": np.std(values)
                }
        
        return {
            "pattern_id": pattern_id,
            "total_applications": total_applications,
            "success_rate": current_success_rate,
            "platform_distribution": dict(platform_distribution),
            "performance_trends": trend_analysis,
            "evolution_summary": {
                "is_improving": current_success_rate > 0.6,
                "most_successful_platform": platform_distribution.most_common(1)[0][0] if platform_distribution else None,
                "trending_status": "active" if total_applications > 10 else "emerging"
            }
        }
    
    def generate_insights(self, category: Optional[PatternCategory] = None,
                         platform: Optional[Platform] = None) -> List[PatternInsight]:
        """Generate actionable insights from pattern analysis."""
        insights = []
        
        with self.lock:
            patterns = list(self.pattern_cache.values())
            
            # Filter patterns if criteria specified
            if category:
                patterns = [p for p in patterns if p.category == category]
            if platform:
                patterns = [p for p in patterns if platform in p.applicable_platforms]
        
        if not patterns:
            return insights
        
        # Insight 1: High-performing underutilized patterns
        underutilized = [
            p for p in patterns
            if p.virality_score > 0.8 and p.usage_count < 50
        ]
        
        if underutilized:
            insight = PatternInsight(
                insight_id=f"insight_underutilized_{datetime.now().timestamp()}",
                insight_type="opportunity",
                title="High-Potential Underutilized Patterns",
                description=f"Found {len(underutilized)} high-virality patterns that are underutilized",
                related_patterns=[p.pattern_id for p in underutilized[:5]],
                confidence=0.8,
                actionable_recommendations=[
                    "Promote these patterns to content creators",
                    "Create tutorials for implementation",
                    "Add these to recommended patterns list"
                ],
                impact_potential=0.9,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Insight 2: Declining pattern performance
        declining_patterns = []
        for pattern in patterns:
            if len(pattern.successful_applications) >= 5 and len(pattern.failed_applications) >= 5:
                recent_success_rate = sum(1 for app in pattern.successful_applications[-10:]) / min(10, len(pattern.successful_applications))
                if recent_success_rate < pattern.success_rate * 0.8:
                    declining_patterns.append(pattern)
        
        if declining_patterns:
            insight = PatternInsight(
                insight_id=f"insight_declining_{datetime.now().timestamp()}",
                insight_type="warning",
                title="Declining Pattern Performance",
                description=f"Found {len(declining_patterns)} patterns with declining success rates",
                related_patterns=[p.pattern_id for p in declining_patterns[:5]],
                confidence=0.7,
                actionable_recommendations=[
                    "Review and update declining patterns",
                    "Investigate platform algorithm changes",
                    "Consider pattern evolution or retirement"
                ],
                impact_potential=0.6,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Insight 3: Cross-platform success patterns
        cross_platform = [
            p for p in patterns
            if len(p.applicable_platforms) >= 3 and p.success_rate > 0.7
        ]
        
        if cross_platform:
            insight = PatternInsight(
                insight_id=f"insight_cross_platform_{datetime.now().timestamp()}",
                insight_type="optimization",
                title="Universal High-Success Patterns",
                description=f"Found {len(cross_platform)} patterns with high success across multiple platforms",
                related_patterns=[p.pattern_id for p in cross_platform[:5]],
                confidence=0.9,
                actionable_recommendations=[
                    "Use these as template patterns",
                    "Focus optimization efforts on these patterns",
                    "Study what makes them universally successful"
                ],
                impact_potential=0.8,
                discovery_date=datetime.now()
            )
            insights.append(insight)
        
        # Store insights in database
        for insight in insights:
            self._store_insight(insight)
        
        return insights
    
    def _store_insight(self, insight: PatternInsight):
        """Store insight in database."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO pattern_insights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    insight.insight_id,
                    insight.insight_type,
                    insight.title,
                    insight.description,
                    json.dumps(insight.related_patterns),
                    insight.confidence,
                    json.dumps(insight.actionable_recommendations),
                    insight.impact_potential,
                    insight.discovery_date.isoformat()
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Error storing insight: {str(e)}")
    
    def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics."""
        with self.lock:
            patterns = list(self.pattern_cache.values())
        
        if not patterns:
            return {"total_patterns": 0}
        
        # Basic statistics
        total_patterns = len(patterns)
        avg_virality = np.mean([p.virality_score for p in patterns])
        avg_success_rate = np.mean([p.success_rate for p in patterns])
        
        # Category distribution
        category_dist = Counter(p.category.value for p in patterns)
        
        # Platform distribution
        platform_dist = Counter()
        for pattern in patterns:
            for platform in pattern.applicable_platforms:
                platform_dist[platform.value] += 1
        
        # Virality level distribution
        virality_dist = Counter(p.virality_level.value for p in patterns)
        
        # Usage statistics
        total_usage = sum(p.usage_count for p in patterns)
        most_used = max(patterns, key=lambda p: p.usage_count) if patterns else None
        
        # Recent activity
        recent_patterns = [
            p for p in patterns
            if (datetime.now() - p.discovery_date).days <= 30
        ]
        
        return {
            "total_patterns": total_patterns,
            "average_virality_score": avg_virality,
            "average_success_rate": avg_success_rate,
            "category_distribution": dict(category_dist),
            "platform_distribution": dict(platform_dist),
            "virality_distribution": dict(virality_dist),
            "total_usage_count": total_usage,
            "most_used_pattern": {
                "pattern_id": most_used.pattern_id,
                "usage_count": most_used.usage_count
            } if most_used else None,
            "recent_patterns_30_days": len(recent_patterns),
            "cache_size": len(self.pattern_cache),
            "database_path": self.db_path
        }
    
    def export_patterns(self, filepath: str, format: str = "json") -> bool:
        """Export patterns to file."""
        try:
            with self.lock:
                patterns_data = [
                    {
                        "pattern_id": p.pattern_id,
                        "pattern_name": p.pattern_name,
                        "category": p.category.value,
                        "source": p.source.value,
                        "discovery_date": p.discovery_date.isoformat(),
                        "virality_score": p.virality_score,
                        "success_rate": p.success_rate,
                        "platform_performance": {k.value: v for k, v in p.platform_performance.items()},
                        "applicable_platforms": [pl.value for pl in p.applicable_platforms],
                        "confidence_score": p.confidence_score
                    }
                    for p in self.pattern_cache.values()
                ]
            
            if format.lower() == "json":
                with open(filepath, 'w') as f:
                    json.dump(patterns_data, f, indent=2)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            logger.info(f"Exported {len(patterns_data)} patterns to {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Export failed: {str(e)}")
            return False


def create_universal_viral_database(db_path: str = "universal_viral_patterns.db") -> UniversalViralDatabase:
    """Create and initialize universal viral pattern database."""
    database = UniversalViralDatabase(db_path)
    
    logger.info("Universal viral pattern database created and initialized")
    
    return database