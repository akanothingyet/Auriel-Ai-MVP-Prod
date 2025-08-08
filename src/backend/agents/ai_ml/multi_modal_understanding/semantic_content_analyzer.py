"""
Semantic Content Analyzer
=========================

Advanced semantic understanding and categorization system for multi-modal content.
Provides content insights, theme detection, and automatic categorization.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Union, Tuple, Optional, Set
from dataclasses import dataclass
from pathlib import Path
import json
import logging
from collections import defaultdict, Counter
import re

from .clip_vision_language_model import CLIPVisionLanguageModel
from ..core.base_model import BaseIntelligentModel
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


@dataclass
class SemanticAnalysisResult:
    """Result of semantic content analysis."""
    content_id: str
    primary_category: str
    category_confidence: float
    themes: List[Tuple[str, float]]  # (theme, confidence)
    emotions: List[Tuple[str, float]]  # (emotion, confidence)
    concepts: List[Tuple[str, float]]  # (concept, confidence)
    complexity_score: float
    engagement_prediction: float
    semantic_tags: List[str]
    content_summary: str


@dataclass
class ContentCategory:
    """Content category definition."""
    name: str
    keywords: List[str]
    description_templates: List[str]
    parent_category: Optional[str] = None
    subcategories: List[str] = None


class SemanticContentAnalyzer(BaseIntelligentModel):
    """
    Semantic content analyzer for multi-modal understanding.
    
    Features:
    - Automatic content categorization with hierarchical taxonomy
    - Theme and concept extraction
    - Emotion and sentiment analysis
    - Content complexity assessment
    - Engagement potential prediction
    - Multi-modal semantic tagging
    - Content summarization
    """
    
    def __init__(self, config: Optional[ModelConfig] = None, clip_model: Optional[CLIPVisionLanguageModel] = None):
        """
        Initialize semantic content analyzer.
        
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
        
        # Analysis configuration
        self.confidence_threshold = self.config.get('confidence_threshold', 0.3)
        self.max_themes = self.config.get('max_themes', 5)
        self.max_concepts = self.config.get('max_concepts', 10)
        
        # Initialize content categories and taxonomies
        self._initialize_content_taxonomy()
        self._initialize_theme_templates()
        self._initialize_emotion_keywords()
        self._initialize_engagement_factors()
        
        # Analysis caches
        self.category_cache: Dict[str, SemanticAnalysisResult] = {}
        self.concept_embeddings: Dict[str, torch.Tensor] = {}
        
        logger.info("Semantic Content Analyzer initialized")
    
    def _initialize_content_taxonomy(self) -> None:
        """Initialize hierarchical content taxonomy."""
        self.content_categories = {
            # Entertainment Categories
            'entertainment': ContentCategory(
                name='entertainment',
                keywords=['funny', 'comedy', 'humor', 'laugh', 'joke', 'meme', 'viral'],
                description_templates=[
                    'funny {}', 'comedy {}', 'hilarious {}', 'entertaining {}'
                ]
            ),
            'music': ContentCategory(
                name='music',
                keywords=['song', 'music', 'beat', 'rhythm', 'dance', 'audio', 'sound'],
                description_templates=[
                    'music {}', 'song {}', 'musical {}', 'audio {}'
                ]
            ),
            'dance': ContentCategory(
                name='dance',
                keywords=['dance', 'dancing', 'choreography', 'movement', 'performance'],
                description_templates=[
                    'dance {}', 'dancing {}', 'choreography {}', 'performance {}'
                ]
            ),
            
            # Educational Categories
            'educational': ContentCategory(
                name='educational',
                keywords=['learn', 'tutorial', 'how-to', 'guide', 'explain', 'teach'],
                description_templates=[
                    'educational {}', 'tutorial {}', 'how to {}', 'guide {}'
                ]
            ),
            'tutorial': ContentCategory(
                name='tutorial',
                keywords=['tutorial', 'how-to', 'step-by-step', 'guide', 'instruction'],
                description_templates=[
                    'tutorial {}', 'how to {}', 'guide to {}', 'instruction {}'
                ]
            ),
            
            # Lifestyle Categories
            'lifestyle': ContentCategory(
                name='lifestyle',
                keywords=['life', 'daily', 'routine', 'style', 'fashion', 'beauty'],
                description_templates=[
                    'lifestyle {}', 'daily {}', 'life {}', 'personal {}'
                ]
            ),
            'fashion': ContentCategory(
                name='fashion',
                keywords=['fashion', 'style', 'outfit', 'clothing', 'trend', 'look'],
                description_templates=[
                    'fashion {}', 'style {}', 'outfit {}', 'clothing {}'
                ]
            ),
            'food': ContentCategory(
                name='food',
                keywords=['food', 'cooking', 'recipe', 'eat', 'meal', 'dish'],
                description_templates=[
                    'food {}', 'cooking {}', 'recipe {}', 'meal {}'
                ]
            ),
            
            # Technology Categories
            'technology': ContentCategory(
                name='technology',
                keywords=['tech', 'gadget', 'app', 'software', 'digital', 'internet'],
                description_templates=[
                    'technology {}', 'tech {}', 'digital {}', 'gadget {}'
                ]
            ),
            
            # Sports Categories
            'sports': ContentCategory(
                name='sports',
                keywords=['sport', 'game', 'match', 'player', 'team', 'competition'],
                description_templates=[
                    'sports {}', 'game {}', 'competition {}', 'athletic {}'
                ]
            ),
            
            # Travel Categories
            'travel': ContentCategory(
                name='travel',
                keywords=['travel', 'trip', 'vacation', 'destination', 'explore'],
                description_templates=[
                    'travel {}', 'trip {}', 'vacation {}', 'destination {}'
                ]
            )
        }
        
        # Build category embedding cache
        self._build_category_embeddings()
    
    def _initialize_theme_templates(self) -> None:
        """Initialize theme detection templates."""
        self.theme_keywords = {
            'motivation': ['motivation', 'inspire', 'success', 'goal', 'achieve', 'dream'],
            'creativity': ['creative', 'art', 'design', 'imagination', 'artistic'],
            'relationship': ['love', 'friendship', 'family', 'couple', 'relationship'],
            'challenge': ['challenge', 'difficult', 'overcome', 'struggle', 'hard'],
            'celebration': ['celebrate', 'party', 'festival', 'holiday', 'special'],
            'nature': ['nature', 'outdoor', 'environment', 'natural', 'wildlife'],
            'transformation': ['change', 'transform', 'before', 'after', 'makeover'],
            'community': ['community', 'together', 'group', 'social', 'sharing'],
            'innovation': ['new', 'innovative', 'breakthrough', 'discovery', 'invention'],
            'nostalgia': ['memory', 'childhood', 'past', 'remember', 'nostalgic']
        }
    
    def _initialize_emotion_keywords(self) -> None:
        """Initialize emotion detection keywords."""
        self.emotion_keywords = {
            'joy': ['happy', 'joy', 'cheerful', 'excited', 'pleased', 'delighted'],
            'sadness': ['sad', 'cry', 'tears', 'melancholy', 'sorrowful', 'grief'],
            'anger': ['angry', 'mad', 'furious', 'rage', 'irritated', 'annoyed'],
            'fear': ['scared', 'afraid', 'frightened', 'terrified', 'anxious'],
            'surprise': ['surprised', 'shocked', 'amazed', 'astonished', 'unexpected'],
            'disgust': ['disgusted', 'revolted', 'repulsed', 'grossed'],
            'anticipation': ['excited', 'eager', 'anticipating', 'looking forward'],
            'trust': ['trust', 'confident', 'secure', 'reliable', 'faith']
        }
    
    def _initialize_engagement_factors(self) -> None:
        """Initialize engagement prediction factors."""
        self.engagement_factors = {
            # Visual factors
            'visual_appeal': ['beautiful', 'stunning', 'gorgeous', 'amazing', 'incredible'],
            'action': ['action', 'fast', 'quick', 'dynamic', 'movement', 'energy'],
            'contrast': ['bright', 'colorful', 'vivid', 'bold', 'striking'],
            
            # Content factors
            'novelty': ['new', 'first', 'never', 'unique', 'rare', 'exclusive'],
            'relatability': ['everyone', 'anyone', 'we all', 'relatable', 'common'],
            'controversy': ['controversial', 'debate', 'opinion', 'argue', 'disagree'],
            'humor': ['funny', 'hilarious', 'laugh', 'comedy', 'joke', 'witty'],
            
            # Emotional factors
            'emotional_impact': ['touching', 'heartwarming', 'emotional', 'moving'],
            'curiosity': ['how', 'why', 'what', 'secret', 'mystery', 'unknown'],
            'urgency': ['now', 'urgent', 'immediately', 'quick', 'fast', 'hurry']
        }
    
    def _build_category_embeddings(self) -> None:
        """Build embeddings for content categories."""
        self.category_embeddings = {}
        
        for category_name, category in self.content_categories.items():
            # Create category description
            category_text = f"{category_name} content about {', '.join(category.keywords)}"
            
            # Generate embedding
            embedding = self.clip_model.encode_text([category_text])
            self.category_embeddings[category_name] = embedding.squeeze(0)
    
    def analyze_content(self, content_id: str, content_data: Any, 
                       content_type: str, text_description: Optional[str] = None,
                       metadata: Optional[Dict[str, Any]] = None) -> SemanticAnalysisResult:
        """
        Perform comprehensive semantic analysis of content.
        
        Args:
            content_id: Unique content identifier
            content_data: Content data (image, video path, text, etc.)
            content_type: Type of content ('image', 'video', 'text')
            text_description: Optional text description
            metadata: Optional metadata
            
        Returns:
            Comprehensive semantic analysis result
        """
        try:
            # Check cache
            if content_id in self.category_cache:
                return self.category_cache[content_id]
            
            # Generate content embedding
            if content_type == 'text':
                content_embedding = self.clip_model.encode_text([content_data])
            elif content_type == 'image':
                content_embedding = self.clip_model.encode_image([content_data])
            elif content_type == 'video':
                frames = self._extract_video_frames(content_data)
                content_embedding = self.clip_model.encode_video_frames(frames).mean(dim=0, keepdim=True)
            else:
                raise ValueError(f"Unsupported content type: {content_type}")
            
            content_embedding = content_embedding.squeeze(0)
            
            # Perform different analysis components
            primary_category, category_confidence = self._classify_content_category(content_embedding, text_description)
            themes = self._extract_themes(content_embedding, text_description)
            emotions = self._analyze_emotions(content_embedding, text_description)
            concepts = self._extract_concepts(content_embedding, text_description)
            complexity_score = self._assess_complexity(content_embedding, text_description)
            engagement_prediction = self._predict_engagement(content_embedding, text_description, themes)
            semantic_tags = self._generate_semantic_tags(themes, emotions, concepts)
            content_summary = self._generate_summary(primary_category, themes, concepts)
            
            # Create analysis result
            result = SemanticAnalysisResult(
                content_id=content_id,
                primary_category=primary_category,
                category_confidence=category_confidence,
                themes=themes,
                emotions=emotions,
                concepts=concepts,
                complexity_score=complexity_score,
                engagement_prediction=engagement_prediction,
                semantic_tags=semantic_tags,
                content_summary=content_summary
            )
            
            # Cache result
            self.category_cache[content_id] = result
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to analyze content {content_id}: {e}")
            raise
    
    def _classify_content_category(self, content_embedding: torch.Tensor, 
                                 text_description: Optional[str] = None) -> Tuple[str, float]:
        """
        Classify content into primary category.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            
        Returns:
            Tuple of (category_name, confidence)
        """
        best_category = 'general'
        best_similarity = 0.0
        
        # Compare with category embeddings
        content_embedding = F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1)
        
        for category_name, category_embedding in self.category_embeddings.items():
            category_embedding = F.normalize(category_embedding.unsqueeze(0), p=2, dim=-1)
            similarity = torch.cosine_similarity(content_embedding, category_embedding).item()
            
            if similarity > best_similarity:
                best_similarity = similarity
                best_category = category_name
        
        # Boost confidence with text analysis if available
        if text_description:
            text_boost = self._analyze_text_for_category(text_description, best_category)
            best_similarity = min(1.0, best_similarity + text_boost * 0.2)
        
        return best_category, best_similarity
    
    def _extract_themes(self, content_embedding: torch.Tensor, 
                       text_description: Optional[str] = None) -> List[Tuple[str, float]]:
        """
        Extract themes from content.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            
        Returns:
            List of (theme, confidence) tuples
        """
        themes = []
        
        # Analyze themes using keyword matching and embedding similarity
        for theme_name, keywords in self.theme_keywords.items():
            # Create theme embedding
            theme_text = f"content about {theme_name} with {', '.join(keywords)}"
            theme_embedding = self.clip_model.encode_text([theme_text]).squeeze(0)
            
            # Compute similarity
            content_norm = F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1)
            theme_norm = F.normalize(theme_embedding.unsqueeze(0), p=2, dim=-1)
            similarity = torch.cosine_similarity(content_norm, theme_norm).item()
            
            # Boost with text analysis
            if text_description:
                text_boost = self._count_keywords_in_text(text_description, keywords)
                similarity = min(1.0, similarity + text_boost * 0.3)
            
            if similarity > self.confidence_threshold:
                themes.append((theme_name, similarity))
        
        # Sort by confidence and return top themes
        themes.sort(key=lambda x: x[1], reverse=True)
        return themes[:self.max_themes]
    
    def _analyze_emotions(self, content_embedding: torch.Tensor,
                         text_description: Optional[str] = None) -> List[Tuple[str, float]]:
        """
        Analyze emotional content.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            
        Returns:
            List of (emotion, confidence) tuples
        """
        emotions = []
        
        for emotion_name, keywords in self.emotion_keywords.items():
            # Create emotion embedding
            emotion_text = f"content expressing {emotion_name} with {', '.join(keywords)}"
            emotion_embedding = self.clip_model.encode_text([emotion_text]).squeeze(0)
            
            # Compute similarity
            content_norm = F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1)
            emotion_norm = F.normalize(emotion_embedding.unsqueeze(0), p=2, dim=-1)
            similarity = torch.cosine_similarity(content_norm, emotion_norm).item()
            
            # Boost with text analysis
            if text_description:
                text_boost = self._count_keywords_in_text(text_description, keywords)
                similarity = min(1.0, similarity + text_boost * 0.4)
            
            if similarity > self.confidence_threshold:
                emotions.append((emotion_name, similarity))
        
        # Sort by confidence
        emotions.sort(key=lambda x: x[1], reverse=True)
        return emotions[:5]  # Return top 5 emotions
    
    def _extract_concepts(self, content_embedding: torch.Tensor,
                         text_description: Optional[str] = None) -> List[Tuple[str, float]]:
        """
        Extract key concepts from content.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            
        Returns:
            List of (concept, confidence) tuples
        """
        concepts = []
        
        # Define concept keywords
        concept_keywords = {
            'person': ['person', 'people', 'human', 'individual', 'character'],
            'object': ['object', 'thing', 'item', 'product', 'tool'],
            'animal': ['animal', 'pet', 'wildlife', 'creature', 'beast'],
            'place': ['place', 'location', 'building', 'room', 'area'],
            'action': ['action', 'movement', 'activity', 'doing', 'performing'],
            'text': ['text', 'words', 'writing', 'message', 'sign'],
            'vehicle': ['car', 'vehicle', 'transportation', 'truck', 'bike'],
            'food': ['food', 'meal', 'eating', 'cooking', 'dish'],
            'technology': ['technology', 'device', 'electronic', 'digital', 'screen'],
            'nature': ['nature', 'outdoor', 'tree', 'plant', 'landscape']
        }
        
        for concept_name, keywords in concept_keywords.items():
            # Create concept embedding
            concept_text = f"image showing {concept_name} with {', '.join(keywords)}"
            concept_embedding = self.clip_model.encode_text([concept_text]).squeeze(0)
            
            # Compute similarity
            content_norm = F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1)
            concept_norm = F.normalize(concept_embedding.unsqueeze(0), p=2, dim=-1)
            similarity = torch.cosine_similarity(content_norm, concept_norm).item()
            
            # Boost with text analysis
            if text_description:
                text_boost = self._count_keywords_in_text(text_description, keywords)
                similarity = min(1.0, similarity + text_boost * 0.3)
            
            if similarity > self.confidence_threshold:
                concepts.append((concept_name, similarity))
        
        # Sort by confidence
        concepts.sort(key=lambda x: x[1], reverse=True)
        return concepts[:self.max_concepts]
    
    def _assess_complexity(self, content_embedding: torch.Tensor,
                          text_description: Optional[str] = None) -> float:
        """
        Assess content complexity.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            
        Returns:
            Complexity score (0.0 to 1.0)
        """
        complexity_score = 0.0
        
        # Base complexity from embedding variance
        embedding_variance = torch.var(content_embedding).item()
        complexity_score += min(0.3, embedding_variance)
        
        # Text-based complexity indicators
        if text_description:
            text_lower = text_description.lower()
            
            # Word count complexity
            word_count = len(text_description.split())
            word_complexity = min(0.3, word_count / 100.0)
            complexity_score += word_complexity
            
            # Vocabulary complexity
            unique_words = set(text_description.split())
            vocab_complexity = min(0.2, len(unique_words) / word_count) if word_count > 0 else 0
            complexity_score += vocab_complexity
            
            # Technical terms
            technical_keywords = ['algorithm', 'method', 'technique', 'process', 'system']
            technical_score = self._count_keywords_in_text(text_description, technical_keywords)
            complexity_score += min(0.2, technical_score * 0.1)
        
        return min(1.0, complexity_score)
    
    def _predict_engagement(self, content_embedding: torch.Tensor,
                          text_description: Optional[str] = None,
                          themes: List[Tuple[str, float]] = None) -> float:
        """
        Predict engagement potential.
        
        Args:
            content_embedding: Content embedding tensor
            text_description: Optional text description
            themes: Detected themes
            
        Returns:
            Engagement prediction score (0.0 to 1.0)
        """
        engagement_score = 0.0
        
        # Base engagement from themes
        if themes:
            high_engagement_themes = ['humor', 'novelty', 'controversy', 'emotional_impact']
            for theme, confidence in themes:
                if theme in high_engagement_themes:
                    engagement_score += confidence * 0.2
        
        # Engagement factors from text
        if text_description:
            for factor_name, keywords in self.engagement_factors.items():
                factor_score = self._count_keywords_in_text(text_description, keywords)
                
                # Weight different factors
                weights = {
                    'visual_appeal': 0.15,
                    'action': 0.12,
                    'novelty': 0.18,
                    'humor': 0.20,
                    'emotional_impact': 0.15,
                    'curiosity': 0.10,
                    'relatability': 0.08,
                    'controversy': 0.12
                }
                
                weight = weights.get(factor_name, 0.05)
                engagement_score += factor_score * weight
        
        # Embedding-based engagement prediction
        engagement_keywords = ['viral', 'trending', 'popular', 'engaging', 'interesting']
        engagement_text = f"highly engaging and {', '.join(engagement_keywords)} content"
        engagement_embedding = self.clip_model.encode_text([engagement_text]).squeeze(0)
        
        content_norm = F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1)
        engagement_norm = F.normalize(engagement_embedding.unsqueeze(0), p=2, dim=-1)
        semantic_engagement = torch.cosine_similarity(content_norm, engagement_norm).item()
        
        engagement_score += semantic_engagement * 0.3
        
        return min(1.0, engagement_score)
    
    def _generate_semantic_tags(self, themes: List[Tuple[str, float]],
                              emotions: List[Tuple[str, float]],
                              concepts: List[Tuple[str, float]]) -> List[str]:
        """
        Generate semantic tags from analysis results.
        
        Args:
            themes: Detected themes
            emotions: Detected emotions  
            concepts: Detected concepts
            
        Returns:
            List of semantic tags
        """
        tags = set()
        
        # Add theme tags
        for theme, confidence in themes:
            if confidence > 0.4:
                tags.add(f"theme:{theme}")
        
        # Add emotion tags
        for emotion, confidence in emotions:
            if confidence > 0.4:
                tags.add(f"emotion:{emotion}")
        
        # Add concept tags
        for concept, confidence in concepts:
            if confidence > 0.5:
                tags.add(f"concept:{concept}")
        
        return sorted(list(tags))
    
    def _generate_summary(self, primary_category: str, 
                         themes: List[Tuple[str, float]],
                         concepts: List[Tuple[str, float]]) -> str:
        """
        Generate content summary.
        
        Args:
            primary_category: Primary content category
            themes: Detected themes
            concepts: Detected concepts
            
        Returns:
            Content summary string
        """
        summary_parts = [f"{primary_category} content"]
        
        if themes:
            top_themes = [theme for theme, conf in themes[:2] if conf > 0.4]
            if top_themes:
                summary_parts.append(f"featuring {', '.join(top_themes)}")
        
        if concepts:
            top_concepts = [concept for concept, conf in concepts[:3] if conf > 0.5]
            if top_concepts:
                summary_parts.append(f"showing {', '.join(top_concepts)}")
        
        return " ".join(summary_parts)
    
    def _analyze_text_for_category(self, text: str, category: str) -> float:
        """Analyze text for category-specific keywords."""
        if category not in self.content_categories:
            return 0.0
        
        keywords = self.content_categories[category].keywords
        return self._count_keywords_in_text(text, keywords)
    
    def _count_keywords_in_text(self, text: str, keywords: List[str]) -> float:
        """Count keyword occurrences in text."""
        text_lower = text.lower()
        matches = sum(1 for keyword in keywords if keyword in text_lower)
        return min(1.0, matches / len(keywords)) if keywords else 0.0
    
    def _extract_video_frames(self, video_path: str, max_frames: int = 8) -> torch.Tensor:
        """Extract representative frames from video."""
        # This is a placeholder - would integrate with video processing
        # For now, return dummy frames
        return torch.zeros(max_frames, 3, 224, 224)
    
    def get_content_insights(self, analysis_results: List[SemanticAnalysisResult]) -> Dict[str, Any]:
        """
        Generate insights from multiple content analysis results.
        
        Args:
            analysis_results: List of semantic analysis results
            
        Returns:
            Dictionary containing content insights
        """
        if not analysis_results:
            return {}
        
        # Aggregate statistics
        categories = [result.primary_category for result in analysis_results]
        category_counts = Counter(categories)
        
        all_themes = []
        all_emotions = []
        all_concepts = []
        
        for result in analysis_results:
            all_themes.extend([theme for theme, conf in result.themes if conf > 0.4])
            all_emotions.extend([emotion for emotion, conf in result.emotions if conf > 0.4])
            all_concepts.extend([concept for concept, conf in result.concepts if conf > 0.5])
        
        theme_counts = Counter(all_themes)
        emotion_counts = Counter(all_emotions)
        concept_counts = Counter(all_concepts)
        
        # Calculate average metrics
        avg_complexity = np.mean([result.complexity_score for result in analysis_results])
        avg_engagement = np.mean([result.engagement_prediction for result in analysis_results])
        
        return {
            'total_content': len(analysis_results),
            'category_distribution': dict(category_counts),
            'top_themes': dict(theme_counts.most_common(10)),
            'top_emotions': dict(emotion_counts.most_common(5)),
            'top_concepts': dict(concept_counts.most_common(10)),
            'average_complexity': float(avg_complexity),
            'average_engagement_potential': float(avg_engagement),
            'most_common_category': category_counts.most_common(1)[0][0] if category_counts else None,
            'content_diversity': len(set(categories)) / len(categories) if categories else 0
        }
    
    def forward(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Forward pass for semantic analysis.
        
        Args:
            inputs: Dictionary containing analysis parameters
            
        Returns:
            Dictionary containing analysis results
        """
        content_id = inputs.get('content_id')
        content_data = inputs.get('content_data')
        content_type = inputs.get('content_type', 'text')
        text_description = inputs.get('text_description')
        metadata = inputs.get('metadata')
        
        if not content_id or content_data is None:
            raise ValueError("content_id and content_data are required")
        
        result = self.analyze_content(
            content_id=content_id,
            content_data=content_data,
            content_type=content_type,
            text_description=text_description,
            metadata=metadata
        )
        
        return {
            'content_id': result.content_id,
            'primary_category': result.primary_category,
            'category_confidence': result.category_confidence,
            'themes': result.themes,
            'emotions': result.emotions,
            'concepts': result.concepts,
            'complexity_score': result.complexity_score,
            'engagement_prediction': result.engagement_prediction,
            'semantic_tags': result.semantic_tags,
            'content_summary': result.content_summary
        }