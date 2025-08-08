"""
High-Performance Video Processing Cache
=====================================

Specialized cache for video processing operations with intelligent
warming strategies and performance optimizations.
"""

import logging
import json
import hashlib
import time
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import pickle
import lz4.frame
import numpy as np

from .redis_cache import RedisCache

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    data: Any
    created_at: datetime
    last_accessed: datetime
    access_count: int
    size_bytes: int
    compression_ratio: float = 1.0
    processing_time_saved: float = 0.0


class VideoProcessingCache:
    """
    High-performance cache optimized for video processing operations
    with compression, intelligent warming, and performance tracking.
    """
    
    def __init__(self, redis_cache: RedisCache, max_memory_mb: int = 2048):
        self.redis_cache = redis_cache
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        
        # Cache namespaces for different types of data
        self.namespaces = {
            'frames': 'vp:frames:',
            'analysis': 'vp:analysis:',
            'clips': 'vp:clips:',
            'metadata': 'vp:metadata:',
            'models': 'vp:models:',
            'thumbnails': 'vp:thumbnails:'
        }
        
        # Performance tracking
        self.stats = {
            'cache_hits': 0,
            'cache_misses': 0,
            'total_requests': 0,
            'bytes_stored': 0,
            'bytes_retrieved': 0,
            'compression_ratio': 1.0,
            'avg_response_time_ms': 0.0,
            'processing_time_saved_seconds': 0.0
        }
        
        # Cache configuration optimized for >80% hit ratio
        self.config = {
            'frame_cache_ttl': 3600,  # 1 hour for frames
            'analysis_cache_ttl': 7200,  # 2 hours for analysis
            'clip_cache_ttl': 1800,  # 30 minutes for clips
            'metadata_cache_ttl': 86400,  # 24 hours for metadata
            'model_cache_ttl': 43200,  # 12 hours for model results
            'thumbnail_cache_ttl': 86400,  # 24 hours for thumbnails
            'compression_enabled': True,
            'compression_threshold': 1024,  # Compress if >1KB
            'max_key_length': 200,
            'warming_batch_size': 50
        }
        
        logger.info("VideoProcessingCache initialized")
    
    def _generate_cache_key(self, namespace: str, identifier: str, 
                          params: Optional[Dict[str, Any]] = None) -> str:
        """Generate optimized cache key"""
        # Create base key
        key_parts = [namespace, identifier]
        
        # Add parameter hash if provided
        if params:
            param_str = json.dumps(params, sort_keys=True)
            param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
            key_parts.append(param_hash)
        
        key = ':'.join(key_parts)
        
        # Truncate if too long
        if len(key) > self.config['max_key_length']:
            key_hash = hashlib.md5(key.encode()).hexdigest()
            key = f"{namespace}{key_hash}"
        
        return key
    
    def _serialize_data(self, data: Any) -> Tuple[bytes, float]:
        """Serialize and optionally compress data"""
        try:
            # Serialize data
            serialized = pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL)
            
            compression_ratio = 1.0
            
            # Compress if enabled and data is large enough
            if (self.config['compression_enabled'] and 
                len(serialized) > self.config['compression_threshold']):
                
                compressed = lz4.frame.compress(serialized)
                compression_ratio = len(serialized) / len(compressed)
                serialized = compressed
            
            return serialized, compression_ratio
            
        except Exception as e:
            logger.error(f"Error serializing data: {e}")
            return b'', 1.0
    
    def _deserialize_data(self, data: bytes, was_compressed: bool = True) -> Any:
        """Deserialize and decompress data"""
        try:
            if was_compressed and self.config['compression_enabled']:
                try:
                    data = lz4.frame.decompress(data)
                except:
                    # Data might not be compressed
                    pass
            
            return pickle.loads(data)
            
        except Exception as e:
            logger.error(f"Error deserializing data: {e}")
            return None
    
    def cache_frame_analysis(self, video_id: str, frame_index: int, 
                           analysis_data: Dict[str, Any], 
                           processing_time: float = 0.0) -> bool:
        """Cache frame analysis results"""
        try:
            namespace = self.namespaces['analysis']
            key = self._generate_cache_key(
                namespace, 
                f"{video_id}:frame:{frame_index}"
            )
            
            # Add metadata
            cache_data = {
                'analysis': analysis_data,
                'video_id': video_id,
                'frame_index': frame_index,
                'cached_at': datetime.now().isoformat(),
                'processing_time': processing_time
            }
            
            serialized, compression_ratio = self._serialize_data(cache_data)
            
            # Store in Redis with TTL
            success = self.redis_cache.set(
                key, 
                serialized, 
                ex=self.config['analysis_cache_ttl']
            )
            
            if success:
                self.stats['bytes_stored'] += len(serialized)
                self.stats['compression_ratio'] = (
                    (self.stats['compression_ratio'] + compression_ratio) / 2
                )
                self.stats['processing_time_saved_seconds'] += processing_time
            
            return success
            
        except Exception as e:
            logger.error(f"Error caching frame analysis: {e}")
            return False
    
    def get_frame_analysis(self, video_id: str, frame_index: int) -> Optional[Dict[str, Any]]:
        """Retrieve cached frame analysis"""
        start_time = time.time()
        
        try:
            namespace = self.namespaces['analysis']
            key = self._generate_cache_key(
                namespace, 
                f"{video_id}:frame:{frame_index}"
            )
            
            cached_data = self.redis_cache.get(key)
            
            response_time = (time.time() - start_time) * 1000
            self._update_response_time(response_time)
            
            if cached_data:
                self.stats['cache_hits'] += 1
                self.stats['bytes_retrieved'] += len(cached_data)
                
                data = self._deserialize_data(cached_data)
                if data and 'analysis' in data:
                    # Track processing time saved
                    saved_time = data.get('processing_time', 0.0)
                    self.stats['processing_time_saved_seconds'] += saved_time
                    
                    return data['analysis']
            
            self.stats['cache_misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving frame analysis: {e}")
            self.stats['cache_misses'] += 1
            return None
        
        finally:
            self.stats['total_requests'] += 1
    
    def cache_video_metadata(self, video_id: str, metadata: Dict[str, Any]) -> bool:
        """Cache video metadata"""
        try:
            namespace = self.namespaces['metadata']
            key = self._generate_cache_key(namespace, video_id)
            
            cache_data = {
                'metadata': metadata,
                'video_id': video_id,
                'cached_at': datetime.now().isoformat()
            }
            
            serialized, _ = self._serialize_data(cache_data)
            
            return self.redis_cache.set(
                key, 
                serialized, 
                ex=self.config['metadata_cache_ttl']
            )
            
        except Exception as e:
            logger.error(f"Error caching video metadata: {e}")
            return False
    
    def get_video_metadata(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached video metadata"""
        start_time = time.time()
        
        try:
            namespace = self.namespaces['metadata']
            key = self._generate_cache_key(namespace, video_id)
            
            cached_data = self.redis_cache.get(key)
            
            response_time = (time.time() - start_time) * 1000
            self._update_response_time(response_time)
            
            if cached_data:
                self.stats['cache_hits'] += 1
                data = self._deserialize_data(cached_data)
                if data and 'metadata' in data:
                    return data['metadata']
            
            self.stats['cache_misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving video metadata: {e}")
            self.stats['cache_misses'] += 1
            return None
        
        finally:
            self.stats['total_requests'] += 1
    
    def cache_clip_analysis(self, video_id: str, clip_id: str, 
                          analysis_data: Dict[str, Any], 
                          processing_time: float = 0.0) -> bool:
        """Cache clip analysis results"""
        try:
            namespace = self.namespaces['clips']
            key = self._generate_cache_key(
                namespace, 
                f"{video_id}:clip:{clip_id}"
            )
            
            cache_data = {
                'analysis': analysis_data,
                'video_id': video_id,
                'clip_id': clip_id,
                'cached_at': datetime.now().isoformat(),
                'processing_time': processing_time
            }
            
            serialized, compression_ratio = self._serialize_data(cache_data)
            
            success = self.redis_cache.set(
                key, 
                serialized, 
                ex=self.config['clip_cache_ttl']
            )
            
            if success:
                self.stats['processing_time_saved_seconds'] += processing_time
            
            return success
            
        except Exception as e:
            logger.error(f"Error caching clip analysis: {e}")
            return False
    
    def get_clip_analysis(self, video_id: str, clip_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached clip analysis"""
        start_time = time.time()
        
        try:
            namespace = self.namespaces['clips']
            key = self._generate_cache_key(
                namespace, 
                f"{video_id}:clip:{clip_id}"
            )
            
            cached_data = self.redis_cache.get(key)
            
            response_time = (time.time() - start_time) * 1000
            self._update_response_time(response_time)
            
            if cached_data:
                self.stats['cache_hits'] += 1
                data = self._deserialize_data(cached_data)
                if data and 'analysis' in data:
                    saved_time = data.get('processing_time', 0.0)
                    self.stats['processing_time_saved_seconds'] += saved_time
                    return data['analysis']
            
            self.stats['cache_misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving clip analysis: {e}")
            self.stats['cache_misses'] += 1
            return None
        
        finally:
            self.stats['total_requests'] += 1
    
    def cache_model_result(self, model_name: str, input_hash: str, 
                         result: Any, processing_time: float = 0.0) -> bool:
        """Cache AI model inference results"""
        try:
            namespace = self.namespaces['models']
            key = self._generate_cache_key(
                namespace, 
                f"{model_name}:{input_hash}"
            )
            
            cache_data = {
                'result': result,
                'model_name': model_name,
                'input_hash': input_hash,
                'cached_at': datetime.now().isoformat(),
                'processing_time': processing_time
            }
            
            serialized, _ = self._serialize_data(cache_data)
            
            success = self.redis_cache.set(
                key, 
                serialized, 
                ex=self.config['model_cache_ttl']
            )
            
            if success:
                self.stats['processing_time_saved_seconds'] += processing_time
            
            return success
            
        except Exception as e:
            logger.error(f"Error caching model result: {e}")
            return False
    
    def get_model_result(self, model_name: str, input_hash: str) -> Optional[Any]:
        """Retrieve cached model result"""
        start_time = time.time()
        
        try:
            namespace = self.namespaces['models']
            key = self._generate_cache_key(
                namespace, 
                f"{model_name}:{input_hash}"
            )
            
            cached_data = self.redis_cache.get(key)
            
            response_time = (time.time() - start_time) * 1000
            self._update_response_time(response_time)
            
            if cached_data:
                self.stats['cache_hits'] += 1
                data = self._deserialize_data(cached_data)
                if data and 'result' in data:
                    saved_time = data.get('processing_time', 0.0)
                    self.stats['processing_time_saved_seconds'] += saved_time
                    return data['result']
            
            self.stats['cache_misses'] += 1
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving model result: {e}")
            self.stats['cache_misses'] += 1
            return None
        
        finally:
            self.stats['total_requests'] += 1
    
    def warm_cache_for_video(self, video_id: str, video_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Proactively warm cache for a video"""
        warming_stats = {
            'video_id': video_id,
            'items_warmed': 0,
            'warming_time': 0.0,
            'strategies_applied': []
        }
        
        start_time = time.time()
        
        try:
            # 1. Cache video metadata
            if self.cache_video_metadata(video_id, video_metadata):
                warming_stats['items_warmed'] += 1
                warming_stats['strategies_applied'].append('metadata')
            
            # 2. Pre-cache common analysis patterns
            duration = video_metadata.get('duration', 0)
            if duration > 0:
                # Cache frame analysis for strategic positions
                strategic_frames = [0, int(duration * 0.25), int(duration * 0.5), 
                                  int(duration * 0.75), int(duration - 1)]
                
                for frame_idx in strategic_frames:
                    # Placeholder analysis that would typically come from AI models
                    placeholder_analysis = {
                        'frame_index': frame_idx,
                        'timestamp': frame_idx,
                        'features_detected': ['face', 'motion', 'scene_change'],
                        'confidence': 0.85,
                        'processing_placeholder': True
                    }
                    
                    if self.cache_frame_analysis(video_id, frame_idx, placeholder_analysis):
                        warming_stats['items_warmed'] += 1
                
                warming_stats['strategies_applied'].append('strategic_frames')
            
            # 3. Cache thumbnail placeholders
            thumbnail_data = {
                'video_id': video_id,
                'thumbnail_url': f"/thumbnails/{video_id}.jpg",
                'generated_at': datetime.now().isoformat()
            }
            
            namespace = self.namespaces['thumbnails']
            key = self._generate_cache_key(namespace, video_id)
            serialized, _ = self._serialize_data(thumbnail_data)
            
            if self.redis_cache.set(key, serialized, ex=self.config['thumbnail_cache_ttl']):
                warming_stats['items_warmed'] += 1
                warming_stats['strategies_applied'].append('thumbnails')
            
            warming_stats['warming_time'] = time.time() - start_time
            
        except Exception as e:
            logger.error(f"Error warming cache for video {video_id}: {e}")
        
        return warming_stats
    
    def _update_response_time(self, response_time_ms: float):
        """Update average response time"""
        current_avg = self.stats['avg_response_time_ms']
        total_requests = self.stats['total_requests']
        
        if total_requests > 0:
            self.stats['avg_response_time_ms'] = (
                (current_avg * total_requests + response_time_ms) / (total_requests + 1)
            )
        else:
            self.stats['avg_response_time_ms'] = response_time_ms
    
    def get_cache_hit_ratio(self) -> float:
        """Calculate current cache hit ratio"""
        total = self.stats['cache_hits'] + self.stats['cache_misses']
        if total == 0:
            return 0.0
        return (self.stats['cache_hits'] / total) * 100
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache performance statistics"""
        hit_ratio = self.get_cache_hit_ratio()
        
        return {
            'cache_hit_ratio_percent': hit_ratio,
            'cache_hits': self.stats['cache_hits'],
            'cache_misses': self.stats['cache_misses'],
            'total_requests': self.stats['total_requests'],
            'avg_response_time_ms': self.stats['avg_response_time_ms'],
            'bytes_stored': self.stats['bytes_stored'],
            'bytes_retrieved': self.stats['bytes_retrieved'],
            'compression_ratio': self.stats['compression_ratio'],
            'processing_time_saved_seconds': self.stats['processing_time_saved_seconds'],
            'estimated_cost_savings_dollars': self.stats['processing_time_saved_seconds'] * 0.01,  # $0.01/second estimate
            'memory_usage_mb': self.stats['bytes_stored'] / (1024 * 1024),
            'status': 'excellent' if hit_ratio >= 85 else 'good' if hit_ratio >= 75 else 'needs_improvement'
        }
    
    def optimize_cache(self):
        """Optimize cache performance"""
        try:
            # Clear expired entries
            self._cleanup_expired_entries()
            
            # Adjust TTL based on hit ratios
            hit_ratio = self.get_cache_hit_ratio()
            
            if hit_ratio < 75:  # Below target, increase TTL
                for cache_type in ['analysis_cache_ttl', 'clip_cache_ttl']:
                    self.config[cache_type] = min(
                        self.config[cache_type] * 1.2, 
                        86400  # Max 24 hours
                    )
            elif hit_ratio > 90:  # Very high, can reduce TTL to save memory
                for cache_type in ['analysis_cache_ttl', 'clip_cache_ttl']:
                    self.config[cache_type] = max(
                        self.config[cache_type] * 0.9,
                        1800  # Min 30 minutes
                    )
            
            logger.info(f"Cache optimization completed. Hit ratio: {hit_ratio:.1f}%")
            
        except Exception as e:
            logger.error(f"Error optimizing cache: {e}")
    
    def _cleanup_expired_entries(self):
        """Clean up expired cache entries"""
        try:
            # This would be handled by Redis TTL automatically
            # But we can track memory usage here
            current_memory = self.stats['bytes_stored']
            
            if current_memory > self.max_memory_bytes:
                logger.warning(f"Cache memory usage ({current_memory / 1024 / 1024:.1f}MB) "
                             f"exceeds limit ({self.max_memory_bytes / 1024 / 1024:.1f}MB)")
                # Could implement LRU cleanup here if needed
                
        except Exception as e:
            logger.error(f"Error cleaning up cache: {e}")