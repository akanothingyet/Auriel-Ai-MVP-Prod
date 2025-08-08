"""
Multi-Modal Understanding Engine
===============================

Main orchestrator for the multi-modal understanding system.
Coordinates CLIP models, search engines, semantic analysis, and classification.
"""

import torch
import numpy as np
from typing import Dict, Any, List, Union, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
import json
import logging
from concurrent.futures import ThreadPoolExecutor
import asyncio

from .clip_vision_language_model import CLIPVisionLanguageModel
from .cross_modal_search_engine import CrossModalSearchEngine, SearchResult
from .semantic_content_analyzer import SemanticContentAnalyzer, SemanticAnalysisResult
from .visual_text_relationship_analyzer import VisualTextRelationshipAnalyzer, RelationshipAnalysisResult
from .zero_shot_classifier import ZeroShotClassifier, ClassificationResult
from ..core.base_model import BaseIntelligentModel
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


@dataclass
class MultiModalAnalysisResult:
    """Comprehensive multi-modal analysis result."""
    content_id: str
    semantic_analysis: SemanticAnalysisResult
    classification_result: ClassificationResult
    relationship_analysis: Optional[RelationshipAnalysisResult] = None
    search_similarities: List[SearchResult] = None
    metadata: Dict[str, Any] = None


class MultiModalUnderstandingEngine(BaseIntelligentModel):
    """
    Main orchestrator for multi-modal understanding.
    
    Features:
    - Unified interface for all multi-modal operations
    - Content ingestion and indexing
    - Semantic analysis and categorization
    - Cross-modal search and retrieval
    - Visual-text relationship analysis
    - Zero-shot classification
    - Batch processing capabilities
    - Integration with external APIs
    """
    
    def __init__(self, config: Optional[ModelConfig] = None):
        """
        Initialize multi-modal understanding engine.
        
        Args:
            config: Model configuration
        """
        super().__init__(config)
        
        # Initialize core components
        self.clip_model = CLIPVisionLanguageModel(config)
        self.search_engine = CrossModalSearchEngine(config, self.clip_model)
        self.semantic_analyzer = SemanticContentAnalyzer(config, self.clip_model)
        self.relationship_analyzer = VisualTextRelationshipAnalyzer(config, self.clip_model)
        self.zero_shot_classifier = ZeroShotClassifier(config, self.clip_model)
        
        # Engine configuration
        self.enable_parallel_processing = self.config.get('enable_parallel_processing', True)
        self.max_workers = self.config.get('max_workers', 4)
        self.enable_caching = self.config.get('enable_caching', True)
        
        # Content registry
        self.content_registry: Dict[str, Dict[str, Any]] = {}
        self.analysis_cache: Dict[str, MultiModalAnalysisResult] = {}
        
        logger.info("Multi-Modal Understanding Engine initialized")
    
    def ingest_content(self, content_id: str, content_data: Any, content_type: str,
                      text_description: Optional[str] = None, 
                      metadata: Optional[Dict[str, Any]] = None,
                      auto_analyze: bool = True) -> MultiModalAnalysisResult:
        """
        Ingest content into the system and perform analysis.
        
        Args:
            content_id: Unique content identifier
            content_data: Content data (image, video path, text, etc.)
            content_type: Type of content ('image', 'video', 'text')
            text_description: Optional text description
            metadata: Optional metadata dictionary
            auto_analyze: Whether to perform automatic analysis
            
        Returns:
            Comprehensive analysis result
        """
        try:
            logger.info(f"Ingesting content: {content_id} ({content_type})")
            
            # Register content
            self.content_registry[content_id] = {
                'content_data': content_data,
                'content_type': content_type,
                'text_description': text_description,
                'metadata': metadata or {},
                'ingestion_timestamp': torch.tensor(0).item()  # Placeholder timestamp
            }
            
            # Add to search engine
            self.search_engine.add_content(
                content_id=content_id,
                content_type=content_type,
                content_data=content_data,
                metadata=metadata,
                text_description=text_description
            )
            
            # Perform comprehensive analysis if requested
            if auto_analyze:
                return self.analyze_content(content_id)
            else:
                # Return minimal result
                return MultiModalAnalysisResult(
                    content_id=content_id,
                    semantic_analysis=None,
                    classification_result=None,
                    metadata={'ingested_only': True}
                )
                
        except Exception as e:
            logger.error(f"Failed to ingest content {content_id}: {e}")
            raise
    
    def analyze_content(self, content_id: str, force_refresh: bool = False) -> MultiModalAnalysisResult:
        """
        Perform comprehensive analysis of content.
        
        Args:
            content_id: Content identifier
            force_refresh: Whether to force refresh cached results
            
        Returns:
            Comprehensive analysis result
        """
        try:
            # Check cache
            if not force_refresh and self.enable_caching and content_id in self.analysis_cache:
                return self.analysis_cache[content_id]
            
            # Get content info
            if content_id not in self.content_registry:
                raise ValueError(f"Content {content_id} not found in registry")
            
            content_info = self.content_registry[content_id]
            content_data = content_info['content_data']
            content_type = content_info['content_type']
            text_description = content_info['text_description']
            metadata = content_info['metadata']
            
            logger.info(f"Analyzing content: {content_id}")
            
            # Prepare analysis tasks
            analysis_tasks = []
            
            if self.enable_parallel_processing:
                # Run analysis components in parallel
                with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    # Semantic analysis
                    semantic_future = executor.submit(
                        self.semantic_analyzer.analyze_content,
                        content_id, content_data, content_type, text_description, metadata
                    )
                    
                    # Zero-shot classification
                    classification_future = executor.submit(
                        self.zero_shot_classifier.classify_content,
                        content_id, content_data, content_type, text_description
                    )
                    
                    # Visual-text relationship analysis (if text description available)
                    relationship_future = None
                    if text_description and content_type in ['image', 'video']:
                        relationship_future = executor.submit(
                            self.relationship_analyzer.analyze_visual_text_relationship,
                            content_id, content_data, text_description, content_type, metadata
                        )
                    
                    # Get results
                    semantic_result = semantic_future.result()
                    classification_result = classification_future.result()
                    relationship_result = relationship_future.result() if relationship_future else None
            else:
                # Sequential analysis
                semantic_result = self.semantic_analyzer.analyze_content(
                    content_id, content_data, content_type, text_description, metadata
                )
                
                classification_result = self.zero_shot_classifier.classify_content(
                    content_id, content_data, content_type, text_description
                )
                
                relationship_result = None
                if text_description and content_type in ['image', 'video']:
                    relationship_result = self.relationship_analyzer.analyze_visual_text_relationship(
                        content_id, content_data, text_description, content_type, metadata
                    )
            
            # Create comprehensive result
            analysis_result = MultiModalAnalysisResult(
                content_id=content_id,
                semantic_analysis=semantic_result,
                classification_result=classification_result,
                relationship_analysis=relationship_result,
                metadata={
                    'content_type': content_type,
                    'has_text_description': text_description is not None,
                    'analysis_components': ['semantic', 'classification', 'relationship'] if relationship_result else ['semantic', 'classification'],
                    'processing_mode': 'parallel' if self.enable_parallel_processing else 'sequential'
                }
            )
            
            # Cache result
            if self.enable_caching:
                self.analysis_cache[content_id] = analysis_result
            
            logger.info(f"Completed analysis for content: {content_id}")
            return analysis_result
            
        except Exception as e:
            logger.error(f"Failed to analyze content {content_id}: {e}")
            raise
    
    def search_content(self, query: str, query_type: str = 'text',
                      content_types: Optional[List[str]] = None,
                      top_k: int = 10, category_filter: Optional[str] = None) -> List[SearchResult]:
        """
        Search for content using cross-modal search.
        
        Args:
            query: Search query (text, image path, etc.)
            query_type: Type of query ('text', 'image', 'video')
            content_types: Filter by content types
            top_k: Number of results to return
            category_filter: Filter by content category
            
        Returns:
            List of search results
        """
        try:
            if query_type == 'text':
                return self.search_engine.search_by_text(query, content_types, top_k, category_filter)
            elif query_type == 'image':
                from PIL import Image
                image = Image.open(query) if isinstance(query, str) else query
                return self.search_engine.search_by_image(image, content_types, top_k, category_filter)
            elif query_type == 'video':
                return self.search_engine.search_by_video(query, content_types, top_k, category_filter)
            else:
                raise ValueError(f"Unsupported query type: {query_type}")
                
        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            raise
    
    def get_similar_content(self, content_id: str, top_k: int = 5) -> List[SearchResult]:
        """
        Get content similar to a specific content item.
        
        Args:
            content_id: Reference content ID
            top_k: Number of similar items to return
            
        Returns:
            List of similar content items
        """
        return self.search_engine.get_similar_content(content_id, top_k)
    
    def classify_content_with_custom_classes(self, content_id: str, 
                                           custom_classes: List[str]) -> ClassificationResult:
        """
        Classify content using custom class definitions.
        
        Args:
            content_id: Content identifier
            custom_classes: List of custom class names
            
        Returns:
            Classification result
        """
        if content_id not in self.content_registry:
            raise ValueError(f"Content {content_id} not found")
        
        content_info = self.content_registry[content_id]
        
        return self.zero_shot_classifier.classify_with_custom_classes(
            content_id=content_id,
            content_data=content_info['content_data'],
            custom_classes=custom_classes,
            content_type=content_info['content_type'],
            text_description=content_info['text_description']
        )
    
    def batch_process_content(self, content_items: List[Dict[str, Any]], 
                            operations: List[str] = None) -> List[MultiModalAnalysisResult]:
        """
        Process multiple content items in batch.
        
        Args:
            content_items: List of content item dictionaries
            operations: List of operations to perform ['ingest', 'analyze', 'search']
            
        Returns:
            List of analysis results
        """
        if operations is None:
            operations = ['ingest', 'analyze']
        
        results = []
        
        # Process ingestion first if requested
        if 'ingest' in operations:
            for item in content_items:
                try:
                    result = self.ingest_content(
                        content_id=item['content_id'],
                        content_data=item['content_data'],
                        content_type=item['content_type'],
                        text_description=item.get('text_description'),
                        metadata=item.get('metadata'),
                        auto_analyze='analyze' in operations
                    )
                    
                    if 'analyze' not in operations:
                        # Perform analysis separately if not auto-analyzed
                        result = self.analyze_content(item['content_id'])
                    
                    results.append(result)
                    
                except Exception as e:
                    logger.error(f"Failed to process content {item.get('content_id', 'unknown')}: {e}")
                    continue
        
        # Perform analysis on existing content if requested
        elif 'analyze' in operations:
            content_ids = [item['content_id'] for item in content_items 
                          if item['content_id'] in self.content_registry]
            
            if self.enable_parallel_processing:
                with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    futures = {executor.submit(self.analyze_content, cid): cid 
                             for cid in content_ids}
                    
                    for future in futures:
                        try:
                            result = future.result()
                            results.append(result)
                        except Exception as e:
                            content_id = futures[future]
                            logger.error(f"Failed to analyze content {content_id}: {e}")
            else:
                for content_id in content_ids:
                    try:
                        result = self.analyze_content(content_id)
                        results.append(result)
                    except Exception as e:
                        logger.error(f"Failed to analyze content {content_id}: {e}")
        
        return results
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Get comprehensive system statistics."""
        search_stats = self.search_engine.get_content_statistics()
        
        # Analysis statistics
        analysis_count = len(self.analysis_cache)
        semantic_results = [r.semantic_analysis for r in self.analysis_cache.values() if r.semantic_analysis]
        
        if semantic_results:
            semantic_insights = self.semantic_analyzer.get_content_insights(semantic_results)
        else:
            semantic_insights = {}
        
        # Classification statistics
        classification_results = [r.classification_result for r in self.analysis_cache.values() 
                                if r.classification_result]
        
        if classification_results:
            classification_stats = self.zero_shot_classifier.get_classification_statistics(classification_results)
        else:
            classification_stats = {}
        
        # Relationship analysis statistics
        relationship_results = [r.relationship_analysis for r in self.analysis_cache.values() 
                              if r.relationship_analysis]
        
        if relationship_results:
            relationship_stats = self.relationship_analyzer.get_relationship_statistics(relationship_results)
        else:
            relationship_stats = {}
        
        return {
            'total_content_ingested': len(self.content_registry),
            'total_analyzed': analysis_count,
            'search_engine_stats': search_stats,
            'semantic_insights': semantic_insights,
            'classification_stats': classification_stats,
            'relationship_stats': relationship_stats,
            'system_config': {
                'parallel_processing': self.enable_parallel_processing,
                'max_workers': self.max_workers,
                'caching_enabled': self.enable_caching
            }
        }
    
    def export_analysis_results(self, output_path: str, content_ids: Optional[List[str]] = None) -> None:
        """
        Export analysis results to JSON file.
        
        Args:
            output_path: Path to save results
            content_ids: Specific content IDs to export (None for all)
        """
        try:
            results_to_export = {}
            
            target_ids = content_ids if content_ids else list(self.analysis_cache.keys())
            
            for content_id in target_ids:
                if content_id in self.analysis_cache:
                    result = self.analysis_cache[content_id]
                    
                    # Convert to serializable format
                    export_data = {
                        'content_id': result.content_id,
                        'semantic_analysis': {
                            'primary_category': result.semantic_analysis.primary_category,
                            'category_confidence': result.semantic_analysis.category_confidence,
                            'themes': result.semantic_analysis.themes,
                            'emotions': result.semantic_analysis.emotions,
                            'concepts': result.semantic_analysis.concepts,
                            'complexity_score': result.semantic_analysis.complexity_score,
                            'engagement_prediction': result.semantic_analysis.engagement_prediction,
                            'semantic_tags': result.semantic_analysis.semantic_tags,
                            'content_summary': result.semantic_analysis.content_summary
                        } if result.semantic_analysis else None,
                        'classification_result': {
                            'predictions': result.classification_result.predictions,
                            'top_prediction': result.classification_result.top_prediction,
                            'top_confidence': result.classification_result.top_confidence,
                            'classification_type': result.classification_result.classification_type
                        } if result.classification_result else None,
                        'relationship_analysis': {
                            'visual_text_coherence': result.relationship_analysis.visual_text_coherence,
                            'semantic_alignment': result.relationship_analysis.semantic_alignment,
                            'complementarity_score': result.relationship_analysis.complementarity_score,
                            'contradiction_score': result.relationship_analysis.contradiction_score,
                            'relationship_type': result.relationship_analysis.relationship_type,
                            'key_alignments': result.relationship_analysis.key_alignments,
                            'missing_elements': result.relationship_analysis.missing_elements,
                            'redundant_elements': result.relationship_analysis.redundant_elements,
                            'relationship_insights': result.relationship_analysis.relationship_insights
                        } if result.relationship_analysis else None,
                        'metadata': result.metadata
                    }
                    
                    results_to_export[content_id] = export_data
            
            # Write to file
            with open(output_path, 'w') as f:
                json.dump(results_to_export, f, indent=2)
            
            logger.info(f"Exported {len(results_to_export)} analysis results to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to export analysis results: {e}")
            raise
    
    def save_search_index(self, index_path: str) -> None:
        """Save search index to disk."""
        self.search_engine.save_index(index_path)
    
    def load_search_index(self, index_path: str) -> None:
        """Load search index from disk."""
        self.search_engine.load_index(index_path)
    
    def forward(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Forward pass for multi-modal understanding operations.
        
        Args:
            inputs: Dictionary containing operation parameters
            
        Returns:
            Dictionary containing operation results
        """
        operation = inputs.get('operation', 'analyze')
        
        if operation == 'analyze':
            content_id = inputs.get('content_id')
            if not content_id:
                raise ValueError("content_id required for analyze operation")
            
            result = self.analyze_content(content_id)
            
            return {
                'operation': 'analyze',
                'content_id': result.content_id,
                'semantic_analysis': result.semantic_analysis.__dict__ if result.semantic_analysis else None,
                'classification_result': result.classification_result.__dict__ if result.classification_result else None,
                'relationship_analysis': result.relationship_analysis.__dict__ if result.relationship_analysis else None,
                'metadata': result.metadata
            }
        
        elif operation == 'search':
            query = inputs.get('query')
            query_type = inputs.get('query_type', 'text')
            top_k = inputs.get('top_k', 10)
            
            if not query:
                raise ValueError("query required for search operation")
            
            results = self.search_content(query, query_type, top_k=top_k)
            
            return {
                'operation': 'search',
                'query': query,
                'results': [
                    {
                        'content_id': r.content_id,
                        'similarity_score': r.similarity_score,
                        'content_type': r.content_type,
                        'metadata': r.metadata
                    }
                    for r in results
                ]
            }
        
        elif operation == 'ingest':
            content_id = inputs.get('content_id')
            content_data = inputs.get('content_data')
            content_type = inputs.get('content_type')
            
            if not all([content_id, content_data, content_type]):
                raise ValueError("content_id, content_data, and content_type required for ingest operation")
            
            result = self.ingest_content(
                content_id=content_id,
                content_data=content_data,
                content_type=content_type,
                text_description=inputs.get('text_description'),
                metadata=inputs.get('metadata'),
                auto_analyze=inputs.get('auto_analyze', True)
            )
            
            return {
                'operation': 'ingest',
                'content_id': result.content_id,
                'success': True,
                'auto_analyzed': result.semantic_analysis is not None
            }
        
        else:
            raise ValueError(f"Unsupported operation: {operation}")
    
    def get_api_endpoints(self) -> Dict[str, Dict[str, Any]]:
        """
        Get API endpoints for Phase 6 integration.
        
        Returns:
            Dictionary of API endpoint definitions
        """
        return {
            'analyze_content': {
                'method': 'POST',
                'path': '/api/v1/multimodal/analyze',
                'description': 'Analyze content semantically and classify',
                'parameters': {
                    'content_id': 'string',
                    'content_data': 'any',
                    'content_type': 'string',
                    'text_description': 'string (optional)',
                    'metadata': 'object (optional)'
                },
                'returns': 'MultiModalAnalysisResult'
            },
            'search_content': {
                'method': 'POST',
                'path': '/api/v1/multimodal/search',
                'description': 'Search content using cross-modal queries',
                'parameters': {
                    'query': 'string or binary',
                    'query_type': 'string (text|image|video)',
                    'content_types': 'array (optional)',
                    'top_k': 'integer (optional)',
                    'category_filter': 'string (optional)'
                },
                'returns': 'List[SearchResult]'
            },
            'ingest_content': {
                'method': 'POST', 
                'path': '/api/v1/multimodal/ingest',
                'description': 'Ingest new content into the system',
                'parameters': {
                    'content_id': 'string',
                    'content_data': 'any',
                    'content_type': 'string',
                    'text_description': 'string (optional)',
                    'metadata': 'object (optional)',
                    'auto_analyze': 'boolean (optional)'
                },
                'returns': 'MultiModalAnalysisResult'
            },
            'get_statistics': {
                'method': 'GET',
                'path': '/api/v1/multimodal/statistics',
                'description': 'Get system statistics and insights',
                'parameters': {},
                'returns': 'Dict[str, Any]'
            },
            'classify_custom': {
                'method': 'POST',
                'path': '/api/v1/multimodal/classify',
                'description': 'Classify content with custom classes',
                'parameters': {
                    'content_id': 'string',
                    'custom_classes': 'array'
                },
                'returns': 'ClassificationResult'
            }
        }