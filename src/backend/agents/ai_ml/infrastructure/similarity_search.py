"""
Similarity Search Engine
========================

Advanced cross-modal similarity search with real-time capabilities.
"""

from typing import Dict, List, Any, Optional, Union, Tuple, Callable
import numpy as np
import asyncio
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from collections import defaultdict, deque
import threading
import time
import json
from pathlib import Path

from .vector_database import VectorDatabase, VectorDocument, SearchResult
from .embedding_service import EmbeddingService, EmbeddingResult

logger = logging.getLogger(__name__)


@dataclass
class SearchQuery:
    """Search query specification."""
    content: Any
    content_type: str
    k: int = 10
    threshold: float = 0.5
    target_content_types: Optional[List[str]] = None
    filters: Optional[Dict[str, Any]] = None
    rerank: bool = True
    cross_modal: bool = True


@dataclass
class SearchResultEnriched:
    """Enriched search result with additional metadata."""
    result: SearchResult
    cross_modal_score: float = 0.0
    temporal_score: float = 0.0
    popularity_score: float = 0.0
    final_score: float = 0.0
    explanation: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchPerformanceMetrics:
    """Search performance tracking."""
    query_time: float
    index_hits: int
    rerank_time: float = 0.0
    total_time: float = 0.0
    cache_hits: int = 0
    cross_modal_matches: int = 0


class SimilarityScorer(ABC):
    """Abstract interface for similarity scoring."""
    
    @abstractmethod
    def score(self, 
             query_embedding: np.ndarray,
             candidate_embedding: np.ndarray,
             metadata: Optional[Dict[str, Any]] = None) -> float:
        """Compute similarity score between embeddings."""
        pass


class CosineSimilarityScorer(SimilarityScorer):
    """Cosine similarity scorer."""
    
    def score(self, 
             query_embedding: np.ndarray,
             candidate_embedding: np.ndarray,
             metadata: Optional[Dict[str, Any]] = None) -> float:
        """Compute cosine similarity."""
        # Normalize vectors
        query_norm = query_embedding / (np.linalg.norm(query_embedding) + 1e-8)
        candidate_norm = candidate_embedding / (np.linalg.norm(candidate_embedding) + 1e-8)
        
        # Cosine similarity
        return float(np.dot(query_norm, candidate_norm))


class EuclideanSimilarityScorer(SimilarityScorer):
    """Euclidean distance-based similarity scorer."""
    
    def score(self, 
             query_embedding: np.ndarray,
             candidate_embedding: np.ndarray,
             metadata: Optional[Dict[str, Any]] = None) -> float:
        """Compute similarity based on Euclidean distance."""
        distance = np.linalg.norm(query_embedding - candidate_embedding)
        # Convert distance to similarity (0-1 range)
        return 1.0 / (1.0 + distance)


class CrossModalSimilarityScorer(SimilarityScorer):
    """Cross-modal similarity scorer with domain adaptation."""
    
    def __init__(self, modality_weights: Optional[Dict[str, float]] = None):
        """Initialize cross-modal scorer."""
        self.modality_weights = modality_weights or {
            'text': 1.0,
            'image': 1.0,
            'audio': 0.8,
            'pattern': 0.9
        }
    
    def score(self, 
             query_embedding: np.ndarray,
             candidate_embedding: np.ndarray,
             metadata: Optional[Dict[str, Any]] = None) -> float:
        """Compute cross-modal similarity with modality-specific weighting."""
        # Base cosine similarity
        base_score = CosineSimilarityScorer().score(query_embedding, candidate_embedding)
        
        if metadata:
            # Apply modality-specific weights
            query_type = metadata.get('query_content_type', 'text')
            candidate_type = metadata.get('candidate_content_type', 'text')
            
            # Cross-modal penalty/bonus
            if query_type == candidate_type:
                # Same modality - full score
                weight = 1.0
            else:
                # Cross-modal - apply weights
                weight = min(
                    self.modality_weights.get(query_type, 0.5),
                    self.modality_weights.get(candidate_type, 0.5)
                )
            
            return base_score * weight
        
        return base_score


class TemporalSimilarityBooster:
    """Boosts similarity based on temporal relevance."""
    
    def __init__(self, 
                 recency_weight: float = 0.1,
                 trend_weight: float = 0.15):
        """Initialize temporal booster."""
        self.recency_weight = recency_weight
        self.trend_weight = trend_weight
    
    def boost_score(self, 
                   base_score: float,
                   document: VectorDocument,
                   query_time: datetime = None) -> Tuple[float, Dict[str, float]]:
        """Apply temporal boosting to similarity score."""
        if query_time is None:
            query_time = datetime.now()
        
        boosts = {}
        final_score = base_score
        
        # Recency boost
        if document.created_at:
            days_old = (query_time - document.created_at).days
            recency_boost = np.exp(-days_old / 30.0)  # Exponential decay over 30 days
            boosts['recency'] = recency_boost * self.recency_weight
            final_score += boosts['recency']
        
        # Trending boost (based on recent activity)
        if document.metadata:
            recent_views = document.metadata.get('recent_views', 0)
            total_views = document.metadata.get('total_views', 1)
            
            if total_views > 0:
                trend_ratio = recent_views / total_views
                trend_boost = np.tanh(trend_ratio * 10)  # Saturate at high ratios
                boosts['trending'] = trend_boost * self.trend_weight
                final_score += boosts['trending']
        
        return final_score, boosts


class PopularityBooster:
    """Boosts similarity based on content popularity."""
    
    def __init__(self, weight: float = 0.1):
        """Initialize popularity booster."""
        self.weight = weight
    
    def boost_score(self, 
                   base_score: float,
                   document: VectorDocument) -> Tuple[float, float]:
        """Apply popularity boosting."""
        if not document.metadata:
            return base_score, 0.0
        
        # Engagement-based popularity
        engagement_score = 0.0
        engagement_factors = ['likes', 'shares', 'comments', 'views']
        
        for factor in engagement_factors:
            value = document.metadata.get(factor, 0)
            if value > 0:
                # Log scale to prevent dominance by viral content
                engagement_score += np.log1p(value) / 10.0
        
        # Success score
        success_score = document.metadata.get('success_score', 0.0)
        engagement_score += success_score
        
        # Apply boost
        popularity_boost = np.tanh(engagement_score) * self.weight
        return base_score + popularity_boost, popularity_boost


class SearchResultRanker:
    """Advanced ranking system for search results."""
    
    def __init__(self, 
                 similarity_scorer: Optional[SimilarityScorer] = None,
                 temporal_booster: Optional[TemporalSimilarityBooster] = None,
                 popularity_booster: Optional[PopularityBooster] = None):
        """Initialize result ranker."""
        self.similarity_scorer = similarity_scorer or CrossModalSimilarityScorer()
        self.temporal_booster = temporal_booster or TemporalSimilarityBooster()
        self.popularity_booster = popularity_booster or PopularityBooster()
    
    def rerank_results(self, 
                      query_embedding: np.ndarray,
                      query_content_type: str,
                      results: List[SearchResult]) -> List[SearchResultEnriched]:
        """Rerank search results with advanced scoring."""
        enriched_results = []
        
        for result in results:
            # Base similarity (already computed)
            base_similarity = result.similarity
            
            # Recompute with advanced scorer if embedding available
            if hasattr(result.document, 'embedding') and result.document.embedding is not None:
                metadata = {
                    'query_content_type': query_content_type,
                    'candidate_content_type': result.document.content_type
                }
                base_similarity = self.similarity_scorer.score(
                    query_embedding,
                    result.document.embedding,
                    metadata
                )
            
            # Apply temporal boosting
            temporal_score, temporal_boosts = self.temporal_booster.boost_score(
                base_similarity,
                result.document
            )
            
            # Apply popularity boosting
            final_score, popularity_boost = self.popularity_booster.boost_score(
                temporal_score,
                result.document
            )
            
            # Create enriched result
            enriched = SearchResultEnriched(
                result=result,
                cross_modal_score=base_similarity,
                temporal_score=temporal_score - base_similarity,
                popularity_score=popularity_boost,
                final_score=final_score,
                explanation={
                    'base_similarity': base_similarity,
                    'temporal_boosts': temporal_boosts,
                    'popularity_boost': popularity_boost,
                    'final_score': final_score
                }
            )
            
            enriched_results.append(enriched)
        
        # Sort by final score
        enriched_results.sort(key=lambda x: x.final_score, reverse=True)
        
        # Update ranks
        for i, result in enumerate(enriched_results):
            result.result.rank = i
        
        return enriched_results


class SearchCache:
    """Intelligent caching for search results."""
    
    def __init__(self, 
                 max_size: int = 1000,
                 ttl_seconds: int = 3600):
        """Initialize search cache."""
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache: Dict[str, Tuple[List[SearchResultEnriched], datetime]] = {}
        self.access_times: deque = deque()
        self.lock = threading.Lock()
    
    def _make_cache_key(self, 
                       query_embedding: np.ndarray,
                       query: SearchQuery) -> str:
        """Generate cache key for query."""
        embedding_hash = hash(query_embedding.tobytes())
        query_hash = hash((
            query.content_type,
            query.k,
            query.threshold,
            tuple(query.target_content_types or []),
            str(sorted((query.filters or {}).items())),
            query.rerank,
            query.cross_modal
        ))
        return f"{embedding_hash}_{query_hash}"
    
    def get(self, 
           query_embedding: np.ndarray,
           query: SearchQuery) -> Optional[List[SearchResultEnriched]]:
        """Get cached search results."""
        with self.lock:
            cache_key = self._make_cache_key(query_embedding, query)
            
            if cache_key in self.cache:
                results, timestamp = self.cache[cache_key]
                
                # Check TTL
                if datetime.now() - timestamp < timedelta(seconds=self.ttl_seconds):
                    self.access_times.append((cache_key, datetime.now()))
                    return results
                else:
                    # Remove expired entry
                    del self.cache[cache_key]
            
            return None
    
    def put(self, 
           query_embedding: np.ndarray,
           query: SearchQuery,
           results: List[SearchResultEnriched]):
        """Cache search results."""
        with self.lock:
            cache_key = self._make_cache_key(query_embedding, query)
            
            # Evict if necessary
            if len(self.cache) >= self.max_size:
                self._evict_oldest()
            
            self.cache[cache_key] = (results, datetime.now())
            self.access_times.append((cache_key, datetime.now()))
    
    def _evict_oldest(self):
        """Evict oldest cache entry."""
        if self.access_times:
            oldest_key, _ = self.access_times.popleft()
            self.cache.pop(oldest_key, None)
    
    def clear(self):
        """Clear cache."""
        with self.lock:
            self.cache.clear()
            self.access_times.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.lock:
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'ttl_seconds': self.ttl_seconds
            }


class SimilaritySearchEngine:
    """Advanced similarity search engine with cross-modal capabilities."""
    
    def __init__(self, 
                 vector_database: VectorDatabase,
                 embedding_service: EmbeddingService,
                 enable_cache: bool = True,
                 cache_config: Optional[Dict[str, Any]] = None):
        """Initialize similarity search engine."""
        self.vector_db = vector_database
        self.embedding_service = embedding_service
        
        # Initialize components
        self.ranker = SearchResultRanker()
        
        # Cache
        self.cache_enabled = enable_cache
        if self.cache_enabled:
            cache_config = cache_config or {}
            self.cache = SearchCache(**cache_config)
        
        # Performance tracking
        self.search_stats = defaultdict(int)
        self.performance_history: deque = deque(maxlen=1000)
        
        # Real-time indexing queue
        self.index_queue: asyncio.Queue = asyncio.Queue()
        self.indexing_task: Optional[asyncio.Task] = None
        
        logger.info("Initialized similarity search engine")
    
    async def search(self, 
                    query: SearchQuery) -> Tuple[List[SearchResultEnriched], SearchPerformanceMetrics]:
        """
        Execute advanced similarity search.
        
        Args:
            query: Search query specification
            
        Returns:
            Tuple of (search results, performance metrics)
        """
        start_time = time.time()
        metrics = SearchPerformanceMetrics(query_time=0.0, index_hits=0)
        
        try:
            # Generate query embedding
            query_start = time.time()
            embedding_result = await self.embedding_service.embed(
                query.content,
                query.content_type
            )
            query_embedding = embedding_result.embedding
            metrics.query_time = time.time() - query_start
            
            # Check cache
            cache_results = None
            if self.cache_enabled:
                cache_results = self.cache.get(query_embedding, query)
                if cache_results is not None:
                    metrics.cache_hits = 1
                    metrics.total_time = time.time() - start_time
                    self.search_stats['cache_hits'] += 1
                    return cache_results, metrics
            
            # Search vector database
            search_start = time.time()
            
            # Prepare filters
            filters = query.filters or {}
            if query.target_content_types:
                # This would need to be implemented in the vector store
                filters['content_types'] = query.target_content_types
            
            # Execute search
            raw_results = await self.vector_db.search_similar(
                query_embedding,
                k=min(query.k * 2, 100),  # Get more results for reranking
                threshold=max(query.threshold - 0.1, 0.0),  # Lower threshold for reranking
                filters=filters
            )
            
            metrics.index_hits = len(raw_results)
            
            # Cross-modal matching
            if query.cross_modal and query.target_content_types:
                cross_modal_results = await self._cross_modal_search(
                    query_embedding,
                    query.content_type,
                    query.target_content_types,
                    query.k // 2
                )
                raw_results.extend(cross_modal_results)
                metrics.cross_modal_matches = len(cross_modal_results)
            
            # Rerank results
            rerank_start = time.time()
            enriched_results = []
            
            if query.rerank and raw_results:
                enriched_results = self.ranker.rerank_results(
                    query_embedding,
                    query.content_type,
                    raw_results
                )
            else:
                # Simple conversion without reranking
                for result in raw_results:
                    enriched = SearchResultEnriched(
                        result=result,
                        final_score=result.similarity
                    )
                    enriched_results.append(enriched)
            
            # Apply threshold and limit
            filtered_results = [
                r for r in enriched_results 
                if r.final_score >= query.threshold
            ][:query.k]
            
            metrics.rerank_time = time.time() - rerank_start
            metrics.total_time = time.time() - start_time
            
            # Update statistics
            self.search_stats['total_searches'] += 1
            self.search_stats['results_returned'] += len(filtered_results)
            self.performance_history.append(metrics)
            
            # Cache results
            if self.cache_enabled:
                self.cache.put(query_embedding, query, filtered_results)
            
            return filtered_results, metrics
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            metrics.total_time = time.time() - start_time
            return [], metrics
    
    async def _cross_modal_search(self, 
                                 query_embedding: np.ndarray,
                                 query_content_type: str,
                                 target_content_types: List[str],
                                 k: int) -> List[SearchResult]:
        """Perform cross-modal search across different content types."""
        cross_modal_results = []
        
        # Project query embedding to unified space if needed
        unified_embedding = await self.embedding_service.project_to_unified_space(
            query_embedding,
            query_content_type
        )
        
        # Search each target content type
        for target_type in target_content_types:
            if target_type != query_content_type:
                type_results = await self.vector_db.search_similar(
                    unified_embedding,
                    k=k,
                    content_types=[target_type],
                    threshold=0.3  # Lower threshold for cross-modal
                )
                cross_modal_results.extend(type_results)
        
        return cross_modal_results
    
    async def add_content_async(self, 
                               content: Any,
                               content_type: str,
                               content_id: Optional[str] = None,
                               metadata: Optional[Dict[str, Any]] = None) -> str:
        """Add content for real-time indexing."""
        # Generate embedding
        embedding_result = await self.embedding_service.embed(content, content_type)
        
        # Add to vector database
        content_id = await self.vector_db.add_content(
            content=content,
            content_type=content_type,
            content_id=content_id,
            metadata=metadata,
            embedding=embedding_result.embedding
        )
        
        # Invalidate relevant cache entries
        if self.cache_enabled:
            # Simple cache invalidation - in production, use more sophisticated strategy
            self.cache.clear()
        
        return content_id
    
    def start_real_time_indexing(self):
        """Start real-time indexing background task."""
        if self.indexing_task is None or self.indexing_task.done():
            self.indexing_task = asyncio.create_task(self._indexing_worker())
            logger.info("Started real-time indexing")
    
    async def _indexing_worker(self):
        """Background worker for real-time indexing."""
        while True:
            try:
                # Get items from queue
                items = []
                timeout = 5.0  # Process queue every 5 seconds
                
                try:
                    # Get first item (blocking)
                    item = await asyncio.wait_for(self.index_queue.get(), timeout=timeout)
                    items.append(item)
                    
                    # Get additional items (non-blocking)
                    while not self.index_queue.empty() and len(items) < 100:
                        items.append(self.index_queue.get_nowait())
                        
                except asyncio.TimeoutError:
                    continue
                
                # Batch process items
                if items:
                    await self._batch_index_items(items)
                    
            except Exception as e:
                logger.error(f"Indexing worker error: {e}")
                await asyncio.sleep(1.0)
    
    async def _batch_index_items(self, items: List[Tuple[Any, str, Optional[str], Optional[Dict[str, Any]]]]):
        """Batch process indexing items."""
        try:
            # Generate embeddings in batch
            contents_for_embedding = [(item[0], item[1]) for item in items]
            embedding_results = await self.embedding_service.embed_batch(contents_for_embedding)
            
            # Add to vector database in batch
            batch_content = []
            for i, (content, content_type, content_id, metadata) in enumerate(items):
                if i < len(embedding_results):
                    embedding = embedding_results[i].embedding
                else:
                    embedding = None
                
                batch_content.append((content, content_type, metadata, embedding))
            
            content_ids = await self.vector_db.batch_add_content(batch_content)
            
            logger.debug(f"Batch indexed {len(content_ids)} items")
            
        except Exception as e:
            logger.error(f"Batch indexing failed: {e}")
    
    def queue_for_indexing(self, 
                          content: Any,
                          content_type: str,
                          content_id: Optional[str] = None,
                          metadata: Optional[Dict[str, Any]] = None):
        """Queue content for background indexing."""
        try:
            self.index_queue.put_nowait((content, content_type, content_id, metadata))
        except asyncio.QueueFull:
            logger.warning("Indexing queue is full, dropping item")
    
    async def batch_search(self, 
                          queries: List[SearchQuery]) -> List[Tuple[List[SearchResultEnriched], SearchPerformanceMetrics]]:
        """Execute multiple searches in batch."""
        tasks = [self.search(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Batch search error: {result}")
                processed_results.append(([], SearchPerformanceMetrics(query_time=0.0, index_hits=0)))
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get search engine statistics."""
        stats = {
            'search_stats': dict(self.search_stats),
            'vector_db_stats': self.vector_db.get_statistics(),
            'embedding_service_stats': self.embedding_service.get_statistics()
        }
        
        if self.cache_enabled:
            stats['cache_stats'] = self.cache.get_stats()
        
        # Performance statistics
        if self.performance_history:
            recent_metrics = list(self.performance_history)
            stats['performance'] = {
                'avg_query_time': np.mean([m.query_time for m in recent_metrics]),
                'avg_total_time': np.mean([m.total_time for m in recent_metrics]),
                'avg_results': np.mean([m.index_hits for m in recent_metrics]),
                'cache_hit_rate': np.mean([m.cache_hits for m in recent_metrics]) * 100
            }
        
        return stats
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.indexing_task and not self.indexing_task.done():
            self.indexing_task.cancel()
            try:
                await self.indexing_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Similarity search engine cleanup complete")