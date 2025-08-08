"""
Infrastructure Orchestrator
============================

Scalable orchestration system for vector database infrastructure.
"""

from typing import Dict, List, Any, Optional, Union
import asyncio
import logging
from datetime import datetime
from pathlib import Path
import json
from dataclasses import dataclass, asdict
from contextlib import asynccontextmanager

from .vector_database import VectorDatabase
from .embedding_service import EmbeddingService
from .similarity_search import SimilaritySearchEngine, SearchQuery

logger = logging.getLogger(__name__)


@dataclass
class InfrastructureConfig:
    """Infrastructure configuration."""
    vector_db_backend: str = "faiss"
    vector_dimension: int = 512
    embedding_providers: List[str] = None
    cache_enabled: bool = True
    real_time_indexing: bool = True
    storage_path: str = "data/infrastructure"
    performance_monitoring: bool = True
    
    def __post_init__(self):
        if self.embedding_providers is None:
            self.embedding_providers = ["clip", "text", "audio", "pattern"]


class InfrastructureOrchestrator:
    """
    Orchestrates all Phase 6 infrastructure components.
    Provides unified APIs for all other Claude instances.
    """
    
    def __init__(self, config: Optional[InfrastructureConfig] = None):
        """Initialize infrastructure orchestrator."""
        self.config = config or InfrastructureConfig()
        self.storage_path = Path(self.config.storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Core components
        self.vector_db: Optional[VectorDatabase] = None
        self.embedding_service: Optional[EmbeddingService] = None
        self.search_engine: Optional[SimilaritySearchEngine] = None
        
        # Status tracking
        self.is_initialized = False
        self.initialization_time: Optional[datetime] = None
        self.performance_metrics = {}
        
        logger.info("Infrastructure orchestrator created")
    
    async def initialize(self) -> bool:
        """
        Initialize all infrastructure components.
        
        Returns:
            Success status
        """
        try:
            start_time = datetime.now()
            logger.info("Initializing Phase 6 infrastructure...")
            
            # Initialize vector database
            await self._initialize_vector_db()
            
            # Initialize embedding service
            await self._initialize_embedding_service()
            
            # Initialize search engine
            await self._initialize_search_engine()
            
            # Start background services
            if self.config.real_time_indexing:
                self.search_engine.start_real_time_indexing()
            
            self.is_initialized = True
            self.initialization_time = start_time
            
            # Save configuration
            self._save_config()
            
            logger.info(f"Infrastructure initialized in {(datetime.now() - start_time).total_seconds():.2f}s")
            return True
            
        except Exception as e:
            logger.error(f"Infrastructure initialization failed: {e}")
            self.is_initialized = False
            return False
    
    async def _initialize_vector_db(self):
        """Initialize vector database."""
        config = {
            "storage_path": self.storage_path / "vector_db",
            "index_type": "IVF" if self.config.vector_db_backend == "faiss" else None
        }
        
        self.vector_db = VectorDatabase(
            backend=self.config.vector_db_backend,
            dimension=self.config.vector_dimension,
            config=config
        )
        
        logger.info(f"Initialized vector database: {self.config.vector_db_backend}")
    
    async def _initialize_embedding_service(self):
        """Initialize embedding service."""
        config_path = self.storage_path / "embedding_config.json"
        
        # Create embedding config if it doesn't exist
        if not config_path.exists():
            embedding_config = {
                "providers": {
                    "clip": {
                        "enabled": "clip" in self.config.embedding_providers,
                        "model_name": "openai/clip-vit-base-patch32"
                    },
                    "text": {
                        "enabled": "text" in self.config.embedding_providers,
                        "model_name": "all-MiniLM-L6-v2"
                    },
                    "audio": {
                        "enabled": "audio" in self.config.embedding_providers
                    },
                    "pattern": {
                        "enabled": "pattern" in self.config.embedding_providers,
                        "dimension": 256
                    }
                }
            }
            
            with open(config_path, 'w') as f:
                json.dump(embedding_config, f, indent=2)
        
        self.embedding_service = EmbeddingService(config_path)
        logger.info("Initialized embedding service")
    
    async def _initialize_search_engine(self):
        """Initialize similarity search engine."""
        cache_config = {
            "max_size": 1000,
            "ttl_seconds": 3600
        } if self.config.cache_enabled else None
        
        self.search_engine = SimilaritySearchEngine(
            vector_database=self.vector_db,
            embedding_service=self.embedding_service,
            enable_cache=self.config.cache_enabled,
            cache_config=cache_config
        )
        
        logger.info("Initialized similarity search engine")
    
    def _save_config(self):
        """Save configuration to disk."""
        config_path = self.storage_path / "infrastructure_config.json"
        
        config_dict = asdict(self.config)
        config_dict["initialization_time"] = self.initialization_time.isoformat()
        
        with open(config_path, 'w') as f:
            json.dump(config_dict, f, indent=2)
    
    def _ensure_initialized(self):
        """Ensure infrastructure is initialized."""
        if not self.is_initialized:
            raise RuntimeError("Infrastructure not initialized. Call initialize() first.")
    
    # ==========================================
    # PUBLIC APIS FOR OTHER CLAUDE INSTANCES
    # ==========================================
    
    async def add_content(self, 
                         content: Any,
                         content_type: str,
                         content_id: Optional[str] = None,
                         metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Add content to the vector database.
        
        This is the primary API for all other Claude instances to add content.
        
        Args:
            content: Content to add (text, image path, audio path, pattern dict, etc.)
            content_type: Type of content ('text', 'image', 'audio', 'pattern', 'video_segment')
            content_id: Optional content ID
            metadata: Additional metadata
            
        Returns:
            Content ID
            
        Example:
            # From Claude #1 (Phase 3)
            content_id = await orchestrator.add_content(
                content="This is a viral hook",
                content_type="text",
                metadata={
                    "platform": "tiktok",
                    "success_score": 0.85,
                    "engagement_metrics": {"likes": 1000, "shares": 50}
                }
            )
        """
        self._ensure_initialized()
        
        return await self.search_engine.add_content_async(
            content=content,
            content_type=content_type,
            content_id=content_id,
            metadata=metadata
        )
    
    async def search_similar_content(self, 
                                   query_content: Any,
                                   query_content_type: str,
                                   target_content_types: Optional[List[str]] = None,
                                   k: int = 10,
                                   threshold: float = 0.5,
                                   filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Search for similar content across all modalities.
        
        This is the primary search API for all other Claude instances.
        
        Args:
            query_content: Query content
            query_content_type: Type of query content
            target_content_types: Types of content to search (None = all types)
            k: Number of results to return
            threshold: Similarity threshold
            filters: Additional filters
            
        Returns:
            List of similar content with metadata
            
        Example:
            # From Claude #2 (Phase 4)
            similar_hooks = await orchestrator.search_similar_content(
                query_content="How to make viral content",
                query_content_type="text",
                target_content_types=["text", "pattern"],
                k=5,
                filters={"platform": "tiktok", "min_success_score": 0.7}
            )
        """
        self._ensure_initialized()
        
        query = SearchQuery(
            content=query_content,
            content_type=query_content_type,
            k=k,
            threshold=threshold,
            target_content_types=target_content_types,
            filters=filters,
            cross_modal=True,
            rerank=True
        )
        
        results, metrics = await self.search_engine.search(query)
        
        # Convert to simple format for API consumers
        formatted_results = []
        for enriched_result in results:
            result_dict = {
                "content_id": enriched_result.result.document.id,
                "content": enriched_result.result.document.content,
                "content_type": enriched_result.result.document.content_type,
                "similarity": enriched_result.final_score,
                "metadata": enriched_result.result.document.metadata or {},
                "created_at": enriched_result.result.document.created_at.isoformat() if enriched_result.result.document.created_at else None,
                "explanation": enriched_result.explanation
            }
            formatted_results.append(result_dict)
        
        return formatted_results
    
    async def find_content_patterns(self, 
                                  content_type: str,
                                  success_threshold: float = 0.7,
                                  min_cluster_size: int = 3) -> Dict[str, List[Dict[str, Any]]]:
        """
        Find patterns in content for pattern recognition systems.
        
        Used by Pattern Recognition systems to discover content clusters.
        
        Args:
            content_type: Type of content to analyze
            success_threshold: Minimum success score for patterns
            min_cluster_size: Minimum items per cluster
            
        Returns:
            Dictionary mapping pattern types to content lists
            
        Example:
            # From Claude #1 (Phase 3) - Pattern Recognition
            patterns = await orchestrator.find_content_patterns(
                content_type="text",
                success_threshold=0.8,
                min_cluster_size=5
            )
        """
        self._ensure_initialized()
        
        # Search for high-performing content
        high_performers = await self.search_similar_content(
            query_content="high performing content",  # Generic query
            query_content_type="text",
            target_content_types=[content_type],
            k=100,
            threshold=0.1,  # Low threshold to get many results
            filters={"min_success_score": success_threshold}
        )
        
        # Group by metadata patterns
        patterns = {}
        
        for content in high_performers:
            metadata = content.get("metadata", {})
            
            # Create pattern keys based on metadata
            platform = metadata.get("platform", "unknown")
            category = metadata.get("category", "unknown")
            pattern_key = f"{platform}_{category}"
            
            if pattern_key not in patterns:
                patterns[pattern_key] = []
            
            patterns[pattern_key].append(content)
        
        # Filter by minimum cluster size
        filtered_patterns = {
            k: v for k, v in patterns.items()
            if len(v) >= min_cluster_size
        }
        
        return filtered_patterns
    
    async def get_trending_content(self, 
                                 content_type: Optional[str] = None,
                                 time_window_days: int = 7,
                                 limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get trending content for trend analysis systems.
        
        Used by Trend Prediction and Analysis systems.
        
        Args:
            content_type: Type of content (None = all types)
            time_window_days: Time window for trending analysis
            limit: Maximum results to return
            
        Returns:
            List of trending content
            
        Example:
            # From Claude #2 (Phase 4) - Trend Prediction
            trending = await orchestrator.get_trending_content(
                content_type="text",
                time_window_days=3,
                limit=10
            )
        """
        self._ensure_initialized()
        
        # Search with recent time filter
        cutoff_date = (datetime.now().date() - timedelta(days=time_window_days)).isoformat()
        
        filters = {"created_after": cutoff_date}
        if content_type:
            filters["content_type"] = content_type
        
        trending = await self.search_similar_content(
            query_content="trending viral content",
            query_content_type="text",
            target_content_types=[content_type] if content_type else None,
            k=limit,
            threshold=0.3,
            filters=filters
        )
        
        # Sort by engagement and recency
        def trending_score(item):
            metadata = item.get("metadata", {})
            engagement = sum([
                metadata.get("likes", 0),
                metadata.get("shares", 0) * 2,
                metadata.get("comments", 0),
                metadata.get("views", 0) * 0.01
            ])
            success_score = metadata.get("success_score", 0.0)
            return engagement * success_score
        
        trending.sort(key=trending_score, reverse=True)
        return trending
    
    async def analyze_content_performance(self, 
                                        content_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Analyze performance metrics for specific content.
        
        Used by Analytics and Performance systems.
        
        Args:
            content_ids: List of content IDs to analyze
            
        Returns:
            Dictionary mapping content ID to performance analysis
            
        Example:
            # From Claude #4 (Phase 6) - Analytics
            analysis = await orchestrator.analyze_content_performance(
                content_ids=["content_123", "content_456"]
            )
        """
        self._ensure_initialized()
        
        analysis = {}
        
        for content_id in content_ids:
            # Get content details
            content = await self.vector_db.get_content(content_id)
            
            if content:
                metadata = content.metadata or {}
                
                # Basic performance metrics
                performance = {
                    "content_type": content.content_type,
                    "success_score": metadata.get("success_score", 0.0),
                    "engagement_metrics": metadata.get("engagement_metrics", {}),
                    "viral_score": metadata.get("viral_score", 0.0),
                    "platform": metadata.get("platform", "unknown"),
                    "created_at": content.created_at.isoformat() if content.created_at else None,
                    "age_days": (datetime.now() - content.created_at).days if content.created_at else None
                }
                
                # Find similar content for benchmarking
                similar = await self.search_similar_content(
                    query_content=content.content,
                    query_content_type=content.content_type,
                    k=10,
                    threshold=0.7
                )
                
                # Compute relative performance
                if similar:
                    similar_scores = [s.get("metadata", {}).get("success_score", 0.0) for s in similar]
                    avg_similar_score = sum(similar_scores) / len(similar_scores)
                    performance["relative_performance"] = performance["success_score"] / (avg_similar_score + 0.001)
                    performance["percentile_rank"] = sum(1 for s in similar_scores if performance["success_score"] > s) / len(similar_scores) * 100
                else:
                    performance["relative_performance"] = 1.0
                    performance["percentile_rank"] = 50.0
                
                analysis[content_id] = performance
        
        return analysis
    
    def queue_content_for_indexing(self, 
                                  content: Any,
                                  content_type: str,
                                  metadata: Optional[Dict[str, Any]] = None):
        """
        Queue content for background indexing (non-blocking).
        
        Used for high-throughput content ingestion.
        
        Args:
            content: Content to index
            content_type: Type of content
            metadata: Additional metadata
        """
        self._ensure_initialized()
        
        if self.config.real_time_indexing:
            self.search_engine.queue_for_indexing(
                content=content,
                content_type=content_type,
                metadata=metadata
            )
        else:
            logger.warning("Real-time indexing is disabled")
    
    def get_infrastructure_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive infrastructure statistics.
        
        Returns:
            Infrastructure status and performance metrics
        """
        if not self.is_initialized:
            return {"status": "not_initialized"}
        
        stats = {
            "status": "initialized",
            "initialization_time": self.initialization_time.isoformat(),
            "config": asdict(self.config),
            "components": {}
        }
        
        # Vector database stats
        if self.vector_db:
            stats["components"]["vector_database"] = self.vector_db.get_statistics()
        
        # Embedding service stats
        if self.embedding_service:
            stats["components"]["embedding_service"] = self.embedding_service.get_statistics()
        
        # Search engine stats
        if self.search_engine:
            stats["components"]["search_engine"] = self.search_engine.get_statistics()
        
        return stats
    
    @asynccontextmanager
    async def managed_lifecycle(self):
        """
        Context manager for infrastructure lifecycle.
        
        Example:
            async with orchestrator.managed_lifecycle():
                # Use infrastructure
                await orchestrator.add_content(...)
        """
        try:
            if not self.is_initialized:
                await self.initialize()
            yield self
        finally:
            await self.cleanup()
    
    async def cleanup(self):
        """Cleanup infrastructure resources."""
        try:
            if self.search_engine:
                await self.search_engine.cleanup()
            
            # Save vector database state
            if self.vector_db:
                self.vector_db.save()
            
            logger.info("Infrastructure cleanup complete")
            
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
    
    # ==========================================
    # INTEGRATION HELPERS FOR OTHER PHASES
    # ==========================================
    
    async def integrate_with_pattern_recognition(self, pattern_data: Dict[str, Any]) -> str:
        """
        Helper for Phase 3 Pattern Recognition systems.
        
        Args:
            pattern_data: Pattern data from recognition systems
            
        Returns:
            Content ID for the stored pattern
        """
        return await self.add_content(
            content=pattern_data,
            content_type="pattern",
            metadata={
                "source": "pattern_recognition",
                "success_score": pattern_data.get("confidence", 0.0),
                "pattern_type": pattern_data.get("type", "unknown")
            }
        )
    
    async def integrate_with_content_analysis(self, 
                                            video_path: str,
                                            analysis_results: Dict[str, Any]) -> List[str]:
        """
        Helper for Phase 4 Content Analysis systems.
        
        Args:
            video_path: Path to analyzed video
            analysis_results: Analysis results from content systems
            
        Returns:
            List of content IDs for stored segments/features
        """
        content_ids = []
        
        # Store video-level features
        video_id = await self.add_content(
            content=video_path,
            content_type="video",
            metadata={
                "source": "content_analysis",
                "analysis": analysis_results.get("video_level", {}),
                "duration": analysis_results.get("duration", 0.0)
            }
        )
        content_ids.append(video_id)
        
        # Store segment-level features
        for i, segment in enumerate(analysis_results.get("segments", [])):
            segment_id = await self.add_content(
                content=f"{video_path}#segment_{i}",
                content_type="video_segment",
                metadata={
                    "source": "content_analysis",
                    "parent_video": video_id,
                    "segment_index": i,
                    "start_time": segment.get("start_time", 0.0),
                    "end_time": segment.get("end_time", 0.0),
                    "features": segment.get("features", {})
                }
            )
            content_ids.append(segment_id)
        
        return content_ids
    
    async def integrate_with_learning_systems(self, 
                                            model_predictions: Dict[str, Any],
                                            ground_truth: Optional[Dict[str, Any]] = None) -> str:
        """
        Helper for Phase 5 Learning systems.
        
        Args:
            model_predictions: Model prediction results
            ground_truth: Optional ground truth for training
            
        Returns:
            Content ID for stored predictions
        """
        metadata = {
            "source": "learning_system",
            "model_name": model_predictions.get("model", "unknown"),
            "confidence": model_predictions.get("confidence", 0.0),
            "prediction_type": model_predictions.get("type", "unknown")
        }
        
        if ground_truth:
            metadata["ground_truth"] = ground_truth
            # Compute accuracy if possible
            if "success" in model_predictions and "success" in ground_truth:
                metadata["accuracy"] = 1.0 if model_predictions["success"] == ground_truth["success"] else 0.0
        
        return await self.add_content(
            content=model_predictions,
            content_type="prediction",
            metadata=metadata
        )