"""
Pattern Cache Warming System

Preloads frequently used patterns for fast access:
- Hook patterns
- Emotional arc templates
- Platform-specific patterns
- Success patterns
- Trend patterns
"""

import os
import json
import time
import logging
import threading
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict, OrderedDict
import numpy as np
import hashlib
import hmac

from ...database.managers.pattern_manager import PatternManager
from ...database.connection import DatabaseConnection
from backend.python.core.security.secure_file_handler import SecureFileHandler
from backend.python.core.security.input_validator import InputValidator
from ...filesystem.paths import SafePath

logger = logging.getLogger(__name__)


class PatternMetadata:
    """Metadata for cached patterns"""
    
    def __init__(self, pattern_id: str, pattern_type: str, 
                 success_rate: float, usage_count: int,
                 last_used: datetime, platform: Optional[str] = None):
        self.pattern_id = pattern_id
        self.pattern_type = pattern_type
        self.success_rate = success_rate
        self.usage_count = usage_count
        self.last_used = last_used
        self.platform = platform
        self.cache_priority = self._calculate_priority()
    
    def _calculate_priority(self) -> float:
        """Calculate cache priority based on success rate and usage"""
        recency_weight = 0.3
        success_weight = 0.5
        usage_weight = 0.2
        
        # Recency score (0-1)
        days_since_use = (datetime.now() - self.last_used).days
        recency_score = max(0, 1 - (days_since_use / 30))  # 30-day decay
        
        # Normalize usage count (assume 1000 is high usage)
        usage_score = min(1, self.usage_count / 1000)
        
        priority = (recency_score * recency_weight + 
                   self.success_rate * success_weight + 
                   usage_score * usage_weight)
        
        return priority


class PatternCache:
    """High-performance pattern cache with intelligent preloading"""
    
    def __init__(self, max_size: int = 10000, cache_dir: Optional[str] = None):
        self.max_size = max_size
        self.cache_dir = cache_dir or "cache/patterns"
        self.patterns: OrderedDict[str, Tuple[Any, PatternMetadata]] = OrderedDict()
        self.pattern_embeddings: Dict[str, np.ndarray] = {}
        self.access_stats: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.RLock()
        
        # Create cache directory
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # Load persistent cache
        self._load_persistent_cache()
    
    def get(self, pattern_id: str) -> Optional[Any]:
        """Get pattern from cache with access tracking"""
        with self._lock:
            if pattern_id in self.patterns:
                # Move to end (LRU)
                pattern, metadata = self.patterns.pop(pattern_id)
                self.patterns[pattern_id] = (pattern, metadata)
                
                # Track access
                self.access_stats[pattern_id].append(time.time())
                
                return pattern
            return None
    
    def put(self, pattern_id: str, pattern: Any, metadata: PatternMetadata):
        """Add pattern to cache with eviction if needed"""
        with self._lock:
            # Remove if already exists
            if pattern_id in self.patterns:
                self.patterns.pop(pattern_id)
            
            # Evict if at capacity
            while len(self.patterns) >= self.max_size:
                self._evict_lru()
            
            # Add new pattern
            self.patterns[pattern_id] = (pattern, metadata)
            
            # Extract and cache embeddings if applicable
            if hasattr(pattern, 'embedding'):
                self.pattern_embeddings[pattern_id] = pattern.embedding
    
    def get_similar_patterns(self, pattern_id: str, top_k: int = 5) -> List[str]:
        """Find similar patterns using embeddings"""
        if pattern_id not in self.pattern_embeddings:
            return []
        
        query_embedding = self.pattern_embeddings[pattern_id]
        similarities = []
        
        for pid, embedding in self.pattern_embeddings.items():
            if pid != pattern_id:
                # Cosine similarity
                similarity = np.dot(query_embedding, embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(embedding)
                )
                similarities.append((pid, similarity))
        
        # Sort by similarity
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return [pid for pid, _ in similarities[:top_k]]
    
    def get_patterns_by_type(self, pattern_type: str) -> List[Tuple[str, Any]]:
        """Get all patterns of a specific type"""
        with self._lock:
            results = []
            for pattern_id, (pattern, metadata) in self.patterns.items():
                if metadata.pattern_type == pattern_type:
                    results.append((pattern_id, pattern))
            return results
    
    def get_patterns_by_platform(self, platform: str) -> List[Tuple[str, Any]]:
        """Get all patterns for a specific platform"""
        with self._lock:
            results = []
            for pattern_id, (pattern, metadata) in self.patterns.items():
                if metadata.platform == platform:
                    results.append((pattern_id, pattern))
            return results
    
    def get_high_performance_patterns(self, min_success_rate: float = 0.8) -> List[Tuple[str, Any]]:
        """Get patterns with high success rates"""
        with self._lock:
            results = []
            for pattern_id, (pattern, metadata) in self.patterns.items():
                if metadata.success_rate >= min_success_rate:
                    results.append((pattern_id, pattern))
            return results
    
    def _evict_lru(self):
        """Evict least recently used pattern"""
        if self.patterns:
            pattern_id, _ = self.patterns.popitem(last=False)
            if pattern_id in self.pattern_embeddings:
                del self.pattern_embeddings[pattern_id]
            if pattern_id in self.access_stats:
                del self.access_stats[pattern_id]
    
    def _load_persistent_cache(self):
        """Load cache from disk using secure JSON format"""
        # Use SafePath to prevent directory traversal
        safe_path = SafePath(self.cache_dir)
        cache_file = safe_path.join("pattern_cache.json").path
        
        if os.path.exists(cache_file):
            try:
                # Validate file size before loading
                file_size = os.path.getsize(cache_file)
                max_size = 100 * 1024 * 1024  # 100MB max
                if file_size > max_size:
                    raise ValueError(f"Cache file too large: {file_size} bytes")
                
                # Load using secure JSON instead of pickle
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    
                # Validate and reconstruct patterns
                patterns = data.get('patterns', {})
                embeddings = data.get('embeddings', {})
                
                # Validate data structure
                if not isinstance(patterns, dict) or not isinstance(embeddings, dict):
                    raise ValueError("Invalid cache data structure")
                
                # Reconstruct with validation
                for pattern_id, pattern_data in patterns.items():
                    if not InputValidator.validate_string(pattern_id, max_length=255):
                        logger.warning(f"Invalid pattern ID: {pattern_id}")
                        continue
                        
                    pattern, metadata_dict = pattern_data
                    metadata = PatternMetadata(
                        pattern_id=metadata_dict['pattern_id'],
                        pattern_type=metadata_dict['pattern_type'],
                        success_rate=float(metadata_dict['success_rate']),
                        usage_count=int(metadata_dict['usage_count']),
                        last_used=datetime.fromisoformat(metadata_dict['last_used']),
                        platform=metadata_dict.get('platform')
                    )
                    self.patterns[pattern_id] = (pattern, metadata)
                
                # Reconstruct embeddings with validation
                for pattern_id, embedding_list in embeddings.items():
                    if pattern_id in self.patterns:
                        self.pattern_embeddings[pattern_id] = np.array(embedding_list)
                
                logger.info(f"Loaded {len(self.patterns)} patterns from cache")
            except Exception as e:
                logger.warning(f"Failed to load pattern cache: {e}")
                # Start with empty cache on error
                self.patterns = OrderedDict()
                self.pattern_embeddings = {}
    
    def save_persistent_cache(self):
        """Save cache to disk using secure JSON format"""
        # Use SafePath to prevent directory traversal
        safe_path = SafePath(self.cache_dir)
        cache_file = safe_path.join("pattern_cache.json").path
        
        # Use secure temporary file creation
        secure_handler = SecureFileHandler()
        
        try:
            # Convert patterns to JSON-serializable format
            patterns_data = {}
            for pattern_id, (pattern, metadata) in self.patterns.items():
                # Validate pattern ID
                if not InputValidator.validate_string(pattern_id, max_length=255):
                    logger.warning(f"Skipping invalid pattern ID: {pattern_id}")
                    continue
                
                metadata_dict = {
                    'pattern_id': metadata.pattern_id,
                    'pattern_type': metadata.pattern_type,
                    'success_rate': metadata.success_rate,
                    'usage_count': metadata.usage_count,
                    'last_used': metadata.last_used.isoformat(),
                    'platform': metadata.platform,
                    'cache_priority': metadata.cache_priority
                }
                patterns_data[pattern_id] = (pattern, metadata_dict)
            
            # Convert embeddings to list format
            embeddings_data = {}
            for pattern_id, embedding in self.pattern_embeddings.items():
                if pattern_id in patterns_data:
                    embeddings_data[pattern_id] = embedding.tolist()
            
            data = {
                'version': '2.0',  # Version for future compatibility
                'patterns': patterns_data,
                'embeddings': embeddings_data,
                'saved_at': datetime.now().isoformat()
            }
            
            # Create temporary file securely
            with secure_handler.secure_temp_file(suffix='.json') as temp_file:
                # Write JSON data
                json.dump(data, temp_file, indent=2)
                temp_file.flush()
                
                # Move atomically to final location
                secure_handler.secure_move(temp_file.name, cache_file)
            
            logger.info(f"Saved {len(self.patterns)} patterns to cache")
        except Exception as e:
            logger.error(f"Failed to save pattern cache: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_patterns = len(self.patterns)
            patterns_by_type = defaultdict(int)
            avg_success_rate = 0
            
            for _, (_, metadata) in self.patterns.items():
                patterns_by_type[metadata.pattern_type] += 1
                avg_success_rate += metadata.success_rate
            
            if total_patterns > 0:
                avg_success_rate /= total_patterns
            
            return {
                'total_patterns': total_patterns,
                'patterns_by_type': dict(patterns_by_type),
                'average_success_rate': avg_success_rate,
                'cache_hit_rate': self._calculate_hit_rate(),
                'memory_usage_mb': self._estimate_memory_usage() / 1024 / 1024
            }
    
    def _calculate_hit_rate(self) -> float:
        """Calculate cache hit rate from access stats"""
        if not self.access_stats:
            return 0.0
        
        # Simple hit rate based on repeated accesses
        total_accesses = sum(len(accesses) for accesses in self.access_stats.values())
        unique_patterns = len(self.access_stats)
        
        if total_accesses == 0:
            return 0.0
        
        return 1.0 - (unique_patterns / total_accesses)
    
    def _estimate_memory_usage(self) -> int:
        """Estimate memory usage in bytes"""
        # Rough estimation
        pattern_size = 1024  # 1KB average per pattern
        embedding_size = 512 * 4  # 512 floats * 4 bytes
        
        pattern_memory = len(self.patterns) * pattern_size
        embedding_memory = len(self.pattern_embeddings) * embedding_size
        
        return pattern_memory + embedding_memory


class CacheWarmer:
    """Warms up pattern cache with frequently used patterns"""
    
    def __init__(self, pattern_cache: PatternCache, db_connection: Optional[DatabaseConnection] = None):
        self.pattern_cache = pattern_cache
        self.db_connection = db_connection or DatabaseConnection()
        self.pattern_manager = PatternManager(self.db_connection)
        self.warming_stats = {
            'patterns_loaded': 0,
            'load_time': 0.0,
            'errors': 0
        }
    
    def warm_cache(self, strategies: Optional[List[str]] = None):
        """Warm cache using multiple strategies"""
        start_time = time.time()
        
        if strategies is None:
            strategies = ['recent', 'popular', 'successful', 'trending']
        
        logger.info(f"Starting cache warming with strategies: {strategies}")
        
        for strategy in strategies:
            try:
                if strategy == 'recent':
                    self._load_recent_patterns()
                elif strategy == 'popular':
                    self._load_popular_patterns()
                elif strategy == 'successful':
                    self._load_successful_patterns()
                elif strategy == 'trending':
                    self._load_trending_patterns()
                else:
                    logger.warning(f"Unknown warming strategy: {strategy}")
            except Exception as e:
                logger.error(f"Error in warming strategy {strategy}: {e}")
                self.warming_stats['errors'] += 1
        
        self.warming_stats['load_time'] = time.time() - start_time
        
        # Save cache after warming
        self.pattern_cache.save_persistent_cache()
        
        logger.info(f"Cache warming completed: {self.warming_stats}")
    
    def _load_recent_patterns(self, days: int = 7):
        """Load recently used patterns"""
        # In real implementation, this would query the database
        # For now, create sample patterns
        sample_patterns = [
            {
                'id': f'recent_{i}',
                'type': 'hook',
                'data': {'hook_type': 'opening', 'duration': 3},
                'success_rate': 0.85,
                'usage_count': 100 + i * 10,
                'last_used': datetime.now() - timedelta(days=i),
                'platform': 'tiktok'
            }
            for i in range(5)
        ]
        
        for pattern_data in sample_patterns:
            metadata = PatternMetadata(
                pattern_id=pattern_data['id'],
                pattern_type=pattern_data['type'],
                success_rate=pattern_data['success_rate'],
                usage_count=pattern_data['usage_count'],
                last_used=pattern_data['last_used'],
                platform=pattern_data['platform']
            )
            
            self.pattern_cache.put(pattern_data['id'], pattern_data['data'], metadata)
            self.warming_stats['patterns_loaded'] += 1
    
    def _load_popular_patterns(self, min_usage: int = 100):
        """Load frequently used patterns"""
        # Sample implementation
        sample_patterns = [
            {
                'id': f'popular_{i}',
                'type': 'emotional_arc',
                'data': {'arc_type': 'tension_release', 'peaks': [10, 25, 45]},
                'success_rate': 0.75 + i * 0.02,
                'usage_count': 500 + i * 100,
                'last_used': datetime.now() - timedelta(days=i),
                'platform': 'youtube'
            }
            for i in range(5)
        ]
        
        for pattern_data in sample_patterns:
            metadata = PatternMetadata(
                pattern_id=pattern_data['id'],
                pattern_type=pattern_data['type'],
                success_rate=pattern_data['success_rate'],
                usage_count=pattern_data['usage_count'],
                last_used=pattern_data['last_used'],
                platform=pattern_data['platform']
            )
            
            self.pattern_cache.put(pattern_data['id'], pattern_data['data'], metadata)
            self.warming_stats['patterns_loaded'] += 1
    
    def _load_successful_patterns(self, min_success_rate: float = 0.8):
        """Load high-performing patterns"""
        # Sample implementation
        sample_patterns = [
            {
                'id': f'successful_{i}',
                'type': 'visual',
                'data': {'style': 'fast_cuts', 'transition_count': 15},
                'success_rate': 0.85 + i * 0.02,
                'usage_count': 200 + i * 50,
                'last_used': datetime.now() - timedelta(days=i * 2),
                'platform': 'instagram'
            }
            for i in range(5)
        ]
        
        for pattern_data in sample_patterns:
            metadata = PatternMetadata(
                pattern_id=pattern_data['id'],
                pattern_type=pattern_data['type'],
                success_rate=pattern_data['success_rate'],
                usage_count=pattern_data['usage_count'],
                last_used=pattern_data['last_used'],
                platform=pattern_data['platform']
            )
            
            self.pattern_cache.put(pattern_data['id'], pattern_data['data'], metadata)
            self.warming_stats['patterns_loaded'] += 1
    
    def _load_trending_patterns(self, trend_window_days: int = 3):
        """Load currently trending patterns"""
        # Sample implementation
        sample_patterns = [
            {
                'id': f'trending_{i}',
                'type': 'audio',
                'data': {'trend_audio_id': f'audio_{i}', 'sync_points': [1, 3, 5]},
                'success_rate': 0.9,
                'usage_count': 50 + i * 20,
                'last_used': datetime.now() - timedelta(hours=i * 12),
                'platform': 'tiktok'
            }
            for i in range(3)
        ]
        
        for pattern_data in sample_patterns:
            metadata = PatternMetadata(
                pattern_id=pattern_data['id'],
                pattern_type=pattern_data['type'],
                success_rate=pattern_data['success_rate'],
                usage_count=pattern_data['usage_count'],
                last_used=pattern_data['last_used'],
                platform=pattern_data['platform']
            )
            
            self.pattern_cache.put(pattern_data['id'], pattern_data['data'], metadata)
            self.warming_stats['patterns_loaded'] += 1
    
    def get_warming_stats(self) -> Dict[str, Any]:
        """Get cache warming statistics"""
        return self.warming_stats.copy()
    
    def schedule_periodic_warming(self, interval_hours: int = 6):
        """Schedule periodic cache warming"""
        import schedule
        
        def warm_cache_job():
            logger.info("Running scheduled cache warming")
            self.warm_cache()
        
        schedule.every(interval_hours).hours.do(warm_cache_job)
        logger.info(f"Scheduled cache warming every {interval_hours} hours")