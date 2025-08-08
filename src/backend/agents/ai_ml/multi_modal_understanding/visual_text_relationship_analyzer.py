"""
Visual-Text Relationship Analyzer
=================================

Analyzes relationships between visual content and textual descriptions,
providing insights into content coherence and cross-modal understanding.
"""

import torch
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Union, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
import json
import logging
from collections import defaultdict
import re

from .clip_vision_language_model import CLIPVisionLanguageModel
from ..core.base_model import BaseIntelligentModel
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


@dataclass
class RelationshipAnalysisResult:
    """Result of visual-text relationship analysis."""
    content_id: str
    visual_text_coherence: float  # How well text describes visual content
    semantic_alignment: float     # Semantic alignment between modalities
    complementarity_score: float  # How well text complements visual
    contradiction_score: float    # Presence of contradictions
    relationship_type: str        # 'descriptive', 'complementary', 'contradictory', 'unrelated'
    key_alignments: List[Tuple[str, str, float]]  # (visual_concept, text_concept, alignment)
    missing_elements: List[str]   # Visual elements not described in text
    redundant_elements: List[str] # Text elements not present visually
    relationship_insights: Dict[str, Any]


@dataclass
class ConceptAlignment:
    """Alignment between visual and textual concepts."""
    visual_concept: str
    text_concept: str
    alignment_score: float
    relationship_type: str  # 'exact', 'similar', 'related', 'contradictory'


class VisualTextRelationshipAnalyzer(BaseIntelligentModel):
    """
    Analyzes relationships between visual and textual content.
    
    Features:
    - Visual-text coherence assessment
    - Semantic alignment measurement
    - Contradiction detection
    - Complementarity analysis
    - Missing element identification
    - Relationship type classification
    - Cross-modal concept mapping
    """
    
    def __init__(self, config: Optional[ModelConfig] = None, clip_model: Optional[CLIPVisionLanguageModel] = None):
        """
        Initialize visual-text relationship analyzer.
        
        Args:
            config: Model configuration
            clip_model: Pre-initialized CLIP model
        """
        super().__init__(config)
        
        # Initialize CLIP model
        if clip_model is None:
            self.clip_model = CLIPVisionLanguageModel(config)
        else:
            self.clip_model = clip_model
        
        # Analysis thresholds
        self.coherence_threshold = self.config.get('coherence_threshold', 0.3)
        self.alignment_threshold = self.config.get('alignment_threshold', 0.4)
        self.contradiction_threshold = self.config.get('contradiction_threshold', 0.6)
        
        # Initialize concept vocabularies
        self._initialize_concept_vocabularies()
        self._initialize_relationship_patterns()
        
        # Analysis caches
        self.concept_embeddings: Dict[str, torch.Tensor] = {}
        self.relationship_cache: Dict[str, RelationshipAnalysisResult] = {}
        
        logger.info("Visual-Text Relationship Analyzer initialized")
    
    def _initialize_concept_vocabularies(self) -> None:
        """Initialize vocabularies for different concept types."""
        self.visual_concepts = {
            # Objects
            'objects': [
                'person', 'people', 'man', 'woman', 'child', 'baby',
                'car', 'vehicle', 'bike', 'motorcycle', 'truck',
                'house', 'building', 'room', 'door', 'window',
                'tree', 'flower', 'plant', 'grass', 'mountain',
                'water', 'lake', 'ocean', 'river', 'beach',
                'food', 'plate', 'cup', 'bottle', 'table',
                'chair', 'bed', 'sofa', 'computer', 'phone'
            ],
            
            # Actions
            'actions': [
                'running', 'walking', 'jumping', 'dancing', 'singing',
                'eating', 'drinking', 'cooking', 'reading', 'writing',
                'driving', 'riding', 'flying', 'swimming', 'playing',
                'working', 'studying', 'sleeping', 'laughing', 'crying',
                'talking', 'listening', 'watching', 'looking', 'smiling'
            ],
            
            # Attributes
            'attributes': [
                'big', 'small', 'large', 'tiny', 'huge', 'massive',
                'red', 'blue', 'green', 'yellow', 'black', 'white',
                'bright', 'dark', 'light', 'colorful', 'vibrant',
                'happy', 'sad', 'angry', 'excited', 'calm', 'peaceful',
                'fast', 'slow', 'quick', 'rapid', 'moving', 'still',
                'beautiful', 'ugly', 'pretty', 'gorgeous', 'stunning'
            ],
            
            # Settings/Locations
            'locations': [
                'indoor', 'outdoor', 'inside', 'outside', 'home', 'office',
                'park', 'street', 'city', 'countryside', 'forest', 'beach',
                'restaurant', 'shop', 'school', 'hospital', 'church',
                'kitchen', 'bedroom', 'living room', 'bathroom', 'garage'
            ],
            
            # Time/Weather
            'temporal': [
                'day', 'night', 'morning', 'afternoon', 'evening',
                'sunny', 'cloudy', 'rainy', 'snowy', 'windy',
                'spring', 'summer', 'autumn', 'winter', 'holiday'
            ]
        }
        
        # Build comprehensive concept list
        self.all_visual_concepts = []
        for concept_type, concepts in self.visual_concepts.items():
            self.all_visual_concepts.extend(concepts)
    
    def _initialize_relationship_patterns(self) -> None:
        """Initialize patterns for relationship detection."""
        self.relationship_patterns = {
            'descriptive': {
                'indicators': ['shows', 'depicts', 'displays', 'contains', 'features', 'includes'],
                'weight': 1.0
            },
            'complementary': {
                'indicators': ['also', 'additionally', 'furthermore', 'moreover', 'plus'],
                'weight': 0.8
            },
            'contradictory': {
                'indicators': ['but', 'however', 'although', 'despite', 'contrary', 'opposite'],
                'weight': 0.6
            },
            'temporal': {
                'indicators': ['before', 'after', 'during', 'while', 'when', 'then'],
                'weight': 0.7
            }
        }
        
        # Contradiction patterns
        self.contradiction_pairs = [
            ('day', 'night'), ('sunny', 'rainy'), ('big', 'small'),
            ('happy', 'sad'), ('old', 'young'), ('fast', 'slow'),
            ('inside', 'outside'), ('hot', 'cold'), ('clean', 'dirty')
        ]
    
    def analyze_visual_text_relationship(self, content_id: str, visual_data: Any,
                                       text_description: str, visual_type: str = 'image',
                                       metadata: Optional[Dict[str, Any]] = None) -> RelationshipAnalysisResult:
        """
        Analyze relationship between visual content and text description.
        
        Args:
            content_id: Unique content identifier
            visual_data: Visual content (image, video frames, etc.)
            text_description: Text description to analyze
            visual_type: Type of visual content ('image', 'video')
            metadata: Optional metadata
            
        Returns:
            Comprehensive relationship analysis result
        """
        try:
            # Check cache
            cache_key = f"{content_id}_{hash(text_description)}"
            if cache_key in self.relationship_cache:
                return self.relationship_cache[cache_key]
            
            # Generate embeddings
            if visual_type == 'image':
                visual_embedding = self.clip_model.encode_image([visual_data])
            elif visual_type == 'video':
                visual_embedding = self.clip_model.encode_video_frames(visual_data).mean(dim=0, keepdim=True)
            else:
                raise ValueError(f"Unsupported visual type: {visual_type}")
            
            text_embedding = self.clip_model.encode_text([text_description])
            
            visual_embedding = visual_embedding.squeeze(0)
            text_embedding = text_embedding.squeeze(0)
            
            # Perform analysis components
            coherence_score = self._calculate_visual_text_coherence(visual_embedding, text_embedding)
            alignment_score = self._calculate_semantic_alignment(visual_embedding, text_embedding, text_description)
            complementarity_score = self._calculate_complementarity(visual_embedding, text_embedding, text_description)
            contradiction_score = self._detect_contradictions(visual_embedding, text_description)
            relationship_type = self._classify_relationship_type(coherence_score, complementarity_score, contradiction_score)
            
            key_alignments = self._find_concept_alignments(visual_embedding, text_description)
            missing_elements = self._identify_missing_elements(visual_embedding, text_description)
            redundant_elements = self._identify_redundant_elements(visual_embedding, text_description)
            
            relationship_insights = self._generate_relationship_insights(
                coherence_score, alignment_score, complementarity_score, 
                contradiction_score, key_alignments
            )
            
            # Create result
            result = RelationshipAnalysisResult(
                content_id=content_id,
                visual_text_coherence=coherence_score,
                semantic_alignment=alignment_score,
                complementarity_score=complementarity_score,
                contradiction_score=contradiction_score,
                relationship_type=relationship_type,
                key_alignments=key_alignments,
                missing_elements=missing_elements,
                redundant_elements=redundant_elements,
                relationship_insights=relationship_insights
            )
            
            # Cache result
            self.relationship_cache[cache_key] = result
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to analyze visual-text relationship for {content_id}: {e}")
            raise
    
    def _calculate_visual_text_coherence(self, visual_embedding: torch.Tensor,
                                       text_embedding: torch.Tensor) -> float:
        """
        Calculate how well text describes visual content.
        
        Args:
            visual_embedding: Visual content embedding
            text_embedding: Text description embedding
            
        Returns:
            Coherence score (0.0 to 1.0)
        """
        # Normalize embeddings
        visual_norm = F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1)
        text_norm = F.normalize(text_embedding.unsqueeze(0), p=2, dim=-1)
        
        # Calculate cosine similarity
        coherence = torch.cosine_similarity(visual_norm, text_norm).item()
        
        # Apply sigmoid to normalize score
        coherence = torch.sigmoid(torch.tensor(coherence * 3.0)).item()
        
        return max(0.0, min(1.0, coherence))
    
    def _calculate_semantic_alignment(self, visual_embedding: torch.Tensor,
                                    text_embedding: torch.Tensor,
                                    text_description: str) -> float:
        """
        Calculate semantic alignment between visual and text content.
        
        Args:
            visual_embedding: Visual content embedding
            text_embedding: Text description embedding
            text_description: Text description
            
        Returns:
            Semantic alignment score (0.0 to 1.0)
        """
        # Base alignment from embeddings
        base_alignment = self._calculate_visual_text_coherence(visual_embedding, text_embedding)
        
        # Boost alignment based on concept matching
        concept_boost = 0.0
        text_lower = text_description.lower()
        
        matched_concepts = 0
        total_concepts = 0
        
        for concept_type, concepts in self.visual_concepts.items():
            type_matches = 0
            for concept in concepts:
                total_concepts += 1
                if concept in text_lower:
                    # Test if concept aligns with visual
                    concept_text = f"image showing {concept}"
                    concept_embedding = self.clip_model.encode_text([concept_text]).squeeze(0)
                    concept_similarity = torch.cosine_similarity(
                        F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                        F.normalize(concept_embedding.unsqueeze(0), p=2, dim=-1)
                    ).item()
                    
                    if concept_similarity > self.alignment_threshold:
                        matched_concepts += 1
                        type_matches += 1
            
            # Boost for concept type coverage
            if type_matches > 0:
                concept_boost += (type_matches / len(concepts)) * 0.1
        
        # Overall concept alignment
        if total_concepts > 0:
            concept_alignment = matched_concepts / len(self.all_visual_concepts)
            concept_boost += concept_alignment * 0.3
        
        return min(1.0, base_alignment + concept_boost)
    
    def _calculate_complementarity(self, visual_embedding: torch.Tensor,
                                 text_embedding: torch.Tensor,
                                 text_description: str) -> float:
        """
        Calculate how well text complements visual content.
        
        Args:
            visual_embedding: Visual content embedding
            text_embedding: Text description embedding
            text_description: Text description
            
        Returns:
            Complementarity score (0.0 to 1.0)
        """
        complementarity_score = 0.0
        text_lower = text_description.lower()
        
        # Check for complementary indicators
        for pattern_type, pattern_info in self.relationship_patterns.items():
            if pattern_type == 'complementary':
                for indicator in pattern_info['indicators']:
                    if indicator in text_lower:
                        complementarity_score += pattern_info['weight'] * 0.1
        
        # Check for additional information in text
        additional_info_indicators = [
            'also', 'additionally', 'furthermore', 'moreover', 'context',
            'background', 'story', 'meaning', 'significance', 'purpose'
        ]
        
        for indicator in additional_info_indicators:
            if indicator in text_lower:
                complementarity_score += 0.05
        
        # Check for narrative elements
        narrative_indicators = [
            'because', 'since', 'reason', 'why', 'how', 'when', 'where',
            'feeling', 'thinking', 'emotion', 'mood', 'atmosphere'
        ]
        
        for indicator in narrative_indicators:
            if indicator in text_lower:
                complementarity_score += 0.08
        
        # Semantic complementarity - check if text adds semantic depth
        descriptive_words = [
            'beautiful', 'amazing', 'stunning', 'incredible', 'wonderful',
            'peaceful', 'chaotic', 'energetic', 'calm', 'vibrant'
        ]
        
        for word in descriptive_words:
            if word in text_lower:
                # Check if this adds semantic value
                word_embedding = self.clip_model.encode_text([f"image that is {word}"]).squeeze(0)
                semantic_addition = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(word_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if semantic_addition > 0.3:
                    complementarity_score += semantic_addition * 0.1
        
        return min(1.0, complementarity_score)
    
    def _detect_contradictions(self, visual_embedding: torch.Tensor,
                             text_description: str) -> float:
        """
        Detect contradictions between visual content and text.
        
        Args:
            visual_embedding: Visual content embedding
            text_description: Text description
            
        Returns:
            Contradiction score (0.0 to 1.0)
        """
        contradiction_score = 0.0
        text_lower = text_description.lower()
        
        # Check explicit contradiction indicators
        contradiction_indicators = ['but', 'however', 'although', 'despite', 'contrary']
        for indicator in contradiction_indicators:
            if indicator in text_lower:
                contradiction_score += 0.15
        
        # Check for contradictory concept pairs
        for concept1, concept2 in self.contradiction_pairs:
            if concept1 in text_lower:
                # Check if visual shows concept2
                concept2_text = f"image showing {concept2}"
                concept2_embedding = self.clip_model.encode_text([concept2_text]).squeeze(0)
                similarity = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(concept2_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if similarity > self.contradiction_threshold:
                    contradiction_score += similarity * 0.2
            
            if concept2 in text_lower:
                # Check if visual shows concept1
                concept1_text = f"image showing {concept1}"
                concept1_embedding = self.clip_model.encode_text([concept1_text]).squeeze(0)
                similarity = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(concept1_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if similarity > self.contradiction_threshold:
                    contradiction_score += similarity * 0.2
        
        # Check for temporal contradictions
        time_indicators = {
            'day': ['day', 'daylight', 'morning', 'afternoon'],
            'night': ['night', 'evening', 'dark', 'nighttime']
        }
        
        for time_period, indicators in time_indicators.items():
            text_has_time = any(ind in text_lower for ind in indicators)
            if text_has_time:
                # Check visual for opposite time
                opposite = 'night' if time_period == 'day' else 'day'
                opposite_text = f"image taken during {opposite}time"
                opposite_embedding = self.clip_model.encode_text([opposite_text]).squeeze(0)
                similarity = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(opposite_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if similarity > 0.5:
                    contradiction_score += similarity * 0.3
        
        return min(1.0, contradiction_score)
    
    def _classify_relationship_type(self, coherence: float, complementarity: float,
                                  contradiction: float) -> str:
        """
        Classify the type of visual-text relationship.
        
        Args:
            coherence: Coherence score
            complementarity: Complementarity score
            contradiction: Contradiction score
            
        Returns:
            Relationship type string
        """
        if contradiction > 0.4:
            return 'contradictory'
        elif coherence > 0.7 and complementarity < 0.3:
            return 'descriptive'
        elif coherence > 0.4 and complementarity > 0.4:
            return 'complementary'
        elif coherence < 0.3:
            return 'unrelated'
        else:
            return 'partial'
    
    def _find_concept_alignments(self, visual_embedding: torch.Tensor,
                               text_description: str) -> List[Tuple[str, str, float]]:
        """
        Find alignments between visual and text concepts.
        
        Args:
            visual_embedding: Visual content embedding
            text_description: Text description
            
        Returns:
            List of (visual_concept, text_concept, alignment_score) tuples
        """
        alignments = []
        text_lower = text_description.lower()
        text_words = set(text_lower.split())
        
        # Find concepts mentioned in text
        mentioned_concepts = []
        for concept in self.all_visual_concepts:
            if concept in text_lower:
                mentioned_concepts.append(concept)
        
        # Check alignment for each mentioned concept
        for concept in mentioned_concepts:
            concept_text = f"image showing {concept}"
            concept_embedding = self.clip_model.encode_text([concept_text]).squeeze(0)
            
            alignment_score = torch.cosine_similarity(
                F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                F.normalize(concept_embedding.unsqueeze(0), p=2, dim=-1)
            ).item()
            
            if alignment_score > self.alignment_threshold:
                alignments.append((concept, concept, alignment_score))
        
        # Sort by alignment score
        alignments.sort(key=lambda x: x[2], reverse=True)
        
        return alignments[:10]  # Return top 10 alignments
    
    def _identify_missing_elements(self, visual_embedding: torch.Tensor,
                                 text_description: str) -> List[str]:
        """
        Identify visual elements not described in text.
        
        Args:
            visual_embedding: Visual content embedding
            text_description: Text description
            
        Returns:
            List of missing visual elements
        """
        missing_elements = []
        text_lower = text_description.lower()
        
        # Check for visual concepts that might be present but not mentioned
        for concept in self.all_visual_concepts[:50]:  # Limit for performance
            if concept not in text_lower:
                # Check if concept is visually present
                concept_text = f"image showing {concept}"
                concept_embedding = self.clip_model.encode_text([concept_text]).squeeze(0)
                
                similarity = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(concept_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if similarity > 0.6:  # High confidence threshold
                    missing_elements.append(concept)
        
        return missing_elements[:5]  # Return top 5 missing elements
    
    def _identify_redundant_elements(self, visual_embedding: torch.Tensor,
                                   text_description: str) -> List[str]:
        """
        Identify text elements not present visually.
        
        Args:
            visual_embedding: Visual content embedding
            text_description: Text description
            
        Returns:
            List of redundant text elements
        """
        redundant_elements = []
        text_lower = text_description.lower()
        text_words = text_lower.split()
        
        # Find concepts mentioned in text
        for concept in self.all_visual_concepts:
            if concept in text_lower:
                # Check if concept is visually supported
                concept_text = f"image showing {concept}"
                concept_embedding = self.clip_model.encode_text([concept_text]).squeeze(0)
                
                similarity = torch.cosine_similarity(
                    F.normalize(visual_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(concept_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                if similarity < 0.3:  # Low visual support
                    redundant_elements.append(concept)
        
        return redundant_elements[:5]  # Return top 5 redundant elements
    
    def _generate_relationship_insights(self, coherence: float, alignment: float,
                                      complementarity: float, contradiction: float,
                                      alignments: List[Tuple[str, str, float]]) -> Dict[str, Any]:
        """
        Generate insights about the visual-text relationship.
        
        Args:
            coherence: Coherence score
            alignment: Semantic alignment score
            complementarity: Complementarity score
            contradiction: Contradiction score
            alignments: Key concept alignments
            
        Returns:
            Dictionary of relationship insights
        """
        insights = {
            'overall_quality': 'poor',
            'strengths': [],
            'weaknesses': [],
            'recommendations': [],
            'confidence_level': 'low'
        }
        
        # Determine overall quality
        overall_score = (coherence + alignment + complementarity) / 3
        if overall_score > 0.8:
            insights['overall_quality'] = 'excellent'
            insights['confidence_level'] = 'high'
        elif overall_score > 0.6:
            insights['overall_quality'] = 'good'
            insights['confidence_level'] = 'medium'
        elif overall_score > 0.4:
            insights['overall_quality'] = 'fair'
            insights['confidence_level'] = 'medium'
        
        # Identify strengths
        if coherence > 0.7:
            insights['strengths'].append('High visual-text coherence')
        if alignment > 0.6:
            insights['strengths'].append('Strong semantic alignment')
        if complementarity > 0.5:
            insights['strengths'].append('Text provides additional context')
        if len(alignments) > 3:
            insights['strengths'].append('Multiple concept alignments')
        
        # Identify weaknesses
        if coherence < 0.4:
            insights['weaknesses'].append('Low visual-text coherence')
        if contradiction > 0.3:
            insights['weaknesses'].append('Contains contradictory information')
        if alignment < 0.3:
            insights['weaknesses'].append('Poor semantic alignment')
        if complementarity < 0.2:
            insights['weaknesses'].append('Text does not add meaningful context')
        
        # Generate recommendations
        if coherence < 0.5:
            insights['recommendations'].append('Improve text description to better match visual content')
        if contradiction > 0.2:
            insights['recommendations'].append('Resolve contradictions between visual and text')
        if complementarity < 0.3:
            insights['recommendations'].append('Add more contextual information in text')
        if len(alignments) < 2:
            insights['recommendations'].append('Include more specific visual elements in description')
        
        return insights
    
    def batch_analyze_relationships(self, content_items: List[Dict[str, Any]]) -> List[RelationshipAnalysisResult]:
        """
        Analyze relationships for multiple content items.
        
        Args:
            content_items: List of content item dictionaries
            
        Returns:
            List of relationship analysis results
        """
        results = []
        
        for item in content_items:
            try:
                result = self.analyze_visual_text_relationship(
                    content_id=item['content_id'],
                    visual_data=item['visual_data'],
                    text_description=item['text_description'],
                    visual_type=item.get('visual_type', 'image'),
                    metadata=item.get('metadata')
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to analyze relationship for {item.get('content_id', 'unknown')}: {e}")
                continue
        
        return results
    
    def get_relationship_statistics(self, results: List[RelationshipAnalysisResult]) -> Dict[str, Any]:
        """
        Generate statistics from relationship analysis results.
        
        Args:
            results: List of relationship analysis results
            
        Returns:
            Dictionary containing relationship statistics
        """
        if not results:
            return {}
        
        # Calculate averages
        avg_coherence = np.mean([r.visual_text_coherence for r in results])
        avg_alignment = np.mean([r.semantic_alignment for r in results])
        avg_complementarity = np.mean([r.complementarity_score for r in results])
        avg_contradiction = np.mean([r.contradiction_score for r in results])
        
        # Count relationship types
        relationship_types = [r.relationship_type for r in results]
        type_counts = {
            rtype: relationship_types.count(rtype) 
            for rtype in set(relationship_types)
        }
        
        # Find most aligned concepts
        all_alignments = []
        for result in results:
            all_alignments.extend(result.key_alignments)
        
        concept_alignment_scores = defaultdict(list)
        for visual_concept, text_concept, score in all_alignments:
            concept_alignment_scores[visual_concept].append(score)
        
        top_aligned_concepts = {
            concept: np.mean(scores) 
            for concept, scores in concept_alignment_scores.items()
        }
        
        return {
            'total_analyzed': len(results),
            'average_coherence': float(avg_coherence),
            'average_alignment': float(avg_alignment),
            'average_complementarity': float(avg_complementarity),
            'average_contradiction': float(avg_contradiction),
            'relationship_type_distribution': type_counts,
            'top_aligned_concepts': dict(sorted(top_aligned_concepts.items(), 
                                               key=lambda x: x[1], reverse=True)[:10]),
            'quality_distribution': {
                'excellent': sum(1 for r in results if r.visual_text_coherence > 0.8),
                'good': sum(1 for r in results if 0.6 < r.visual_text_coherence <= 0.8),
                'fair': sum(1 for r in results if 0.4 < r.visual_text_coherence <= 0.6),
                'poor': sum(1 for r in results if r.visual_text_coherence <= 0.4)
            }
        }
    
    def forward(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Forward pass for visual-text relationship analysis.
        
        Args:
            inputs: Dictionary containing analysis parameters
            
        Returns:
            Dictionary containing analysis results
        """
        content_id = inputs.get('content_id')
        visual_data = inputs.get('visual_data')
        text_description = inputs.get('text_description')
        visual_type = inputs.get('visual_type', 'image')
        metadata = inputs.get('metadata')
        
        if not all([content_id, visual_data is not None, text_description]):
            raise ValueError("content_id, visual_data, and text_description are required")
        
        result = self.analyze_visual_text_relationship(
            content_id=content_id,
            visual_data=visual_data,
            text_description=text_description,
            visual_type=visual_type,
            metadata=metadata
        )
        
        return {
            'content_id': result.content_id,
            'visual_text_coherence': result.visual_text_coherence,
            'semantic_alignment': result.semantic_alignment,
            'complementarity_score': result.complementarity_score,
            'contradiction_score': result.contradiction_score,
            'relationship_type': result.relationship_type,
            'key_alignments': result.key_alignments,
            'missing_elements': result.missing_elements,
            'redundant_elements': result.redundant_elements,
            'relationship_insights': result.relationship_insights
        }