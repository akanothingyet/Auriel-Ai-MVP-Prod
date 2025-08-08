"""
Zero-Shot Classifier
===================

CLIP-based zero-shot classification system for new content types and categories.
Provides flexible classification without requiring training data.
"""

import torch
import torch.nn.functional as F
import numpy as np
from typing import Dict, Any, List, Union, Tuple, Optional, Set
from dataclasses import dataclass
from pathlib import Path
import json
import logging
from collections import defaultdict

from .clip_vision_language_model import CLIPVisionLanguageModel
from ..core.base_model import BaseIntelligentModel
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Zero-shot classification result."""
    content_id: str
    predictions: List[Tuple[str, float]]  # (class_name, confidence)
    top_prediction: str
    top_confidence: float
    classification_type: str  # 'single', 'multi_label'
    metadata: Dict[str, Any]


@dataclass
class ClassDefinition:
    """Definition of a classification class."""
    name: str
    description: str
    templates: List[str]  # Template phrases for classification
    examples: List[str]  # Example descriptions
    parent_class: Optional[str] = None
    aliases: List[str] = None


class ZeroShotClassifier(BaseIntelligentModel):
    """
    Zero-shot classifier using CLIP embeddings.
    
    Features:
    - Flexible class definition without training data
    - Multi-label classification support
    - Hierarchical classification
    - Template-based classification prompts
    - Confidence calibration
    - Custom class creation
    - Batch classification
    """
    
    def __init__(self, config: Optional[ModelConfig] = None, clip_model: Optional[CLIPVisionLanguageModel] = None):
        """
        Initialize zero-shot classifier.
        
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
        
        # Classification configuration
        self.confidence_threshold = self.config.get('confidence_threshold', 0.1)
        self.multi_label_threshold = self.config.get('multi_label_threshold', 0.3)
        self.top_k = self.config.get('top_k', 5)
        self.temperature = self.config.get('temperature', 1.0)
        
        # Class definitions and templates
        self.class_definitions: Dict[str, ClassDefinition] = {}
        self.class_embeddings: Dict[str, torch.Tensor] = {}
        
        # Initialize predefined classes
        self._initialize_predefined_classes()
        self._build_class_embeddings()
        
        # Classification caches
        self.classification_cache: Dict[str, ClassificationResult] = {}
        
        logger.info("Zero-Shot Classifier initialized")
    
    def _initialize_predefined_classes(self) -> None:
        """Initialize predefined classification classes."""
        
        # Content type classification
        self.add_class_definition(ClassDefinition(
            name='tutorial',
            description='Educational content that teaches how to do something',
            templates=[
                'a tutorial showing {}',
                'educational content about {}',
                'how to {} tutorial',
                'instructional content for {}'
            ],
            examples=[
                'step by step guide', 'how to tutorial', 'educational video',
                'instructional content', 'learning material'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='entertainment',
            description='Content designed to entertain and amuse',
            templates=[
                'entertaining content about {}',
                'funny {} content',
                'amusing {} video',
                'entertainment featuring {}'
            ],
            examples=[
                'comedy sketch', 'funny video', 'entertainment show',
                'amusing content', 'humorous material'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='review',
            description='Content reviewing or evaluating products, services, or experiences',
            templates=[
                'review of {}',
                '{} review and evaluation',
                'assessment of {}',
                'critique of {}'
            ],
            examples=[
                'product review', 'movie review', 'service evaluation',
                'experience assessment', 'critical analysis'
            ]
        ))
        
        # Audience classification
        self.add_class_definition(ClassDefinition(
            name='children',
            description='Content appropriate for children',
            templates=[
                'content for children about {}',
                'kid-friendly {} content',
                'children\'s {} material',
                'family-safe {} content'
            ],
            examples=[
                'kids video', 'children content', 'family friendly',
                'educational for kids', 'child appropriate'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='professional',
            description='Content for professional or business context',
            templates=[
                'professional {} content',
                'business-related {}',
                'corporate {} material',
                'workplace {} content'
            ],
            examples=[
                'business presentation', 'professional training', 'corporate video',
                'workplace content', 'business communication'
            ]
        ))
        
        # Quality classification
        self.add_class_definition(ClassDefinition(
            name='high_production_value',
            description='Content with high production quality',
            templates=[
                'high quality {} content',
                'professionally produced {}',
                'high production value {}',
                'polished {} content'
            ],
            examples=[
                'professional video', 'high quality production', 'polished content',
                'studio quality', 'broadcast standard'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='user_generated',
            description='Content created by regular users',
            templates=[
                'user generated {} content',
                'amateur {} video',
                'casual {} content',
                'homemade {} material'
            ],
            examples=[
                'homemade video', 'amateur content', 'user created',
                'casual recording', 'personal video'
            ]
        ))
        
        # Emotional tone classification
        self.add_class_definition(ClassDefinition(
            name='inspirational',
            description='Content that inspires and motivates',
            templates=[
                'inspirational {} content',
                'motivational {} material',
                'uplifting {} video',
                'encouraging {} content'
            ],
            examples=[
                'motivational speech', 'inspirational story', 'uplifting content',
                'encouraging message', 'positive motivation'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='dramatic',
            description='Content with dramatic or intense emotional content',
            templates=[
                'dramatic {} content',
                'intense {} material',
                'emotional {} video',
                'powerful {} content'
            ],
            examples=[
                'dramatic scene', 'emotional content', 'intense moment',
                'powerful story', 'moving experience'
            ]
        ))
        
        # Format classification
        self.add_class_definition(ClassDefinition(
            name='vlog',
            description='Personal video blog content',
            templates=[
                'vlog about {}',
                'personal video blog on {}',
                'video diary of {}',
                'personal {} vlog'
            ],
            examples=[
                'daily vlog', 'personal video blog', 'video diary',
                'lifestyle vlog', 'personal story'
            ]
        ))
        
        self.add_class_definition(ClassDefinition(
            name='documentary',
            description='Factual documentary content',
            templates=[
                'documentary about {}',
                'factual content on {}',
                'informative {} documentary',
                'educational documentary about {}'
            ],
            examples=[
                'documentary film', 'factual content', 'informative video',
                'educational documentary', 'real-life story'
            ]
        ))
    
    def add_class_definition(self, class_def: ClassDefinition) -> None:
        """
        Add a new class definition.
        
        Args:
            class_def: Class definition to add
        """
        self.class_definitions[class_def.name] = class_def
        
        # Generate embedding for this class
        self._generate_class_embedding(class_def.name)
        
        logger.debug(f"Added class definition: {class_def.name}")
    
    def _generate_class_embedding(self, class_name: str) -> None:
        """
        Generate embedding for a class definition.
        
        Args:
            class_name: Name of the class
        """
        if class_name not in self.class_definitions:
            return
        
        class_def = self.class_definitions[class_name]
        
        # Create comprehensive class description
        description_texts = []
        
        # Add main description
        description_texts.append(class_def.description)
        
        # Add template-based descriptions
        for template in class_def.templates:
            # Fill template with class name and description
            filled_template = template.format(class_def.name)
            description_texts.append(filled_template)
        
        # Add examples
        for example in class_def.examples:
            description_texts.append(f"content like {example}")
        
        # Encode all descriptions
        embeddings = []
        for text in description_texts:
            embedding = self.clip_model.encode_text([text])
            embeddings.append(embedding.squeeze(0))
        
        # Average embeddings for class representation
        if embeddings:
            class_embedding = torch.stack(embeddings).mean(dim=0)
            self.class_embeddings[class_name] = class_embedding
    
    def _build_class_embeddings(self) -> None:
        """Build embeddings for all defined classes."""
        for class_name in self.class_definitions.keys():
            self._generate_class_embedding(class_name)
    
    def classify_content(self, content_id: str, content_data: Any,
                        content_type: str = 'image', text_description: Optional[str] = None,
                        class_names: Optional[List[str]] = None,
                        multi_label: bool = False) -> ClassificationResult:
        """
        Classify content using zero-shot classification.
        
        Args:
            content_id: Unique content identifier
            content_data: Content to classify (image, video, text)
            content_type: Type of content ('image', 'video', 'text')
            text_description: Optional text description
            class_names: Specific classes to classify against (None for all)
            multi_label: Whether to perform multi-label classification
            
        Returns:
            Classification result
        """
        try:
            # Check cache
            cache_key = f"{content_id}_{content_type}_{hash(str(class_names))}"
            if cache_key in self.classification_cache:
                return self.classification_cache[cache_key]
            
            # Generate content embedding
            if content_type == 'text':
                if isinstance(content_data, str):
                    content_embedding = self.clip_model.encode_text([content_data])
                else:
                    raise ValueError("Text content must be a string")
            elif content_type == 'image':
                content_embedding = self.clip_model.encode_image([content_data])
            elif content_type == 'video':
                frames = self._extract_video_frames(content_data)
                content_embedding = self.clip_model.encode_video_frames(frames).mean(dim=0, keepdim=True)
            else:
                raise ValueError(f"Unsupported content type: {content_type}")
            
            content_embedding = content_embedding.squeeze(0)
            
            # Use specified classes or all available classes
            target_classes = class_names if class_names else list(self.class_definitions.keys())
            
            # Calculate similarities
            predictions = []
            for class_name in target_classes:
                if class_name not in self.class_embeddings:
                    logger.warning(f"Class {class_name} not found, skipping")
                    continue
                
                class_embedding = self.class_embeddings[class_name]
                
                # Calculate similarity
                similarity = torch.cosine_similarity(
                    F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1),
                    F.normalize(class_embedding.unsqueeze(0), p=2, dim=-1)
                ).item()
                
                # Apply temperature scaling
                similarity = similarity / self.temperature
                
                predictions.append((class_name, similarity))
            
            # Sort by confidence
            predictions.sort(key=lambda x: x[1], reverse=True)
            
            # Apply softmax for probability-like scores
            if predictions:
                confidences = torch.tensor([pred[1] for pred in predictions])
                softmax_confidences = F.softmax(confidences, dim=0)
                predictions = [(pred[0], float(softmax_confidences[i])) 
                             for i, pred in enumerate(predictions)]
            
            # Filter by confidence threshold
            if not multi_label:
                # Single label: take top prediction above threshold
                filtered_predictions = [(name, conf) for name, conf in predictions 
                                      if conf > self.confidence_threshold]
                if not filtered_predictions:
                    filtered_predictions = predictions[:1] if predictions else []
            else:
                # Multi-label: take all predictions above multi-label threshold
                filtered_predictions = [(name, conf) for name, conf in predictions 
                                      if conf > self.multi_label_threshold]
            
            # Boost predictions with text description if available
            if text_description:
                filtered_predictions = self._boost_with_text_analysis(
                    filtered_predictions, text_description
                )
            
            # Create result
            top_prediction = filtered_predictions[0][0] if filtered_predictions else 'unknown'
            top_confidence = filtered_predictions[0][1] if filtered_predictions else 0.0
            
            result = ClassificationResult(
                content_id=content_id,
                predictions=filtered_predictions[:self.top_k],
                top_prediction=top_prediction,
                top_confidence=top_confidence,
                classification_type='multi_label' if multi_label else 'single',
                metadata={
                    'content_type': content_type,
                    'total_classes_considered': len(target_classes),
                    'text_description_used': text_description is not None
                }
            )
            
            # Cache result
            self.classification_cache[cache_key] = result
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to classify content {content_id}: {e}")
            raise
    
    def _boost_with_text_analysis(self, predictions: List[Tuple[str, float]], 
                                text_description: str) -> List[Tuple[str, float]]:
        """
        Boost predictions using text analysis.
        
        Args:
            predictions: Current predictions
            text_description: Text description to analyze
            
        Returns:
            Boosted predictions
        """
        text_lower = text_description.lower()
        boosted_predictions = []
        
        for class_name, confidence in predictions:
            boost = 0.0
            
            if class_name in self.class_definitions:
                class_def = self.class_definitions[class_name]
                
                # Check for class name mentions
                if class_name.lower() in text_lower:
                    boost += 0.15
                
                # Check for aliases
                if class_def.aliases:
                    for alias in class_def.aliases:
                        if alias.lower() in text_lower:
                            boost += 0.1
                
                # Check for example keywords
                for example in class_def.examples:
                    example_words = example.lower().split()
                    for word in example_words:
                        if len(word) > 3 and word in text_lower:
                            boost += 0.05
                
                # Check description keywords
                desc_words = class_def.description.lower().split()
                for word in desc_words:
                    if len(word) > 4 and word in text_lower:
                        boost += 0.03
            
            # Apply boost with diminishing returns
            boosted_confidence = confidence + (boost * (1 - confidence))
            boosted_predictions.append((class_name, min(1.0, boosted_confidence)))
        
        # Re-sort by boosted confidence
        boosted_predictions.sort(key=lambda x: x[1], reverse=True)
        
        return boosted_predictions
    
    def classify_with_custom_classes(self, content_id: str, content_data: Any,
                                   custom_classes: List[str], content_type: str = 'image',
                                   text_description: Optional[str] = None) -> ClassificationResult:
        """
        Classify content against custom class names.
        
        Args:
            content_id: Unique content identifier
            content_data: Content to classify
            custom_classes: List of custom class names/descriptions
            content_type: Type of content
            text_description: Optional text description
            
        Returns:
            Classification result
        """
        # Create temporary embeddings for custom classes
        custom_embeddings = {}
        
        for class_name in custom_classes:
            # Generate embedding using class name as description
            class_texts = [
                f"content that is {class_name}",
                f"image showing {class_name}",
                f"{class_name} content",
                f"video about {class_name}"
            ]
            
            embeddings = []
            for text in class_texts:
                embedding = self.clip_model.encode_text([text])
                embeddings.append(embedding.squeeze(0))
            
            # Average embeddings
            custom_embeddings[class_name] = torch.stack(embeddings).mean(dim=0)
        
        # Generate content embedding
        if content_type == 'text':
            content_embedding = self.clip_model.encode_text([content_data])
        elif content_type == 'image':
            content_embedding = self.clip_model.encode_image([content_data])
        elif content_type == 'video':
            frames = self._extract_video_frames(content_data)
            content_embedding = self.clip_model.encode_video_frames(frames).mean(dim=0, keepdim=True)
        
        content_embedding = content_embedding.squeeze(0)
        
        # Calculate similarities
        predictions = []
        for class_name, class_embedding in custom_embeddings.items():
            similarity = torch.cosine_similarity(
                F.normalize(content_embedding.unsqueeze(0), p=2, dim=-1),
                F.normalize(class_embedding.unsqueeze(0), p=2, dim=-1)
            ).item()
            
            predictions.append((class_name, similarity))
        
        # Sort and apply softmax
        predictions.sort(key=lambda x: x[1], reverse=True)
        
        if predictions:
            confidences = torch.tensor([pred[1] for pred in predictions])
            softmax_confidences = F.softmax(confidences / self.temperature, dim=0)
            predictions = [(pred[0], float(softmax_confidences[i])) 
                         for i, pred in enumerate(predictions)]
        
        # Create result
        top_prediction = predictions[0][0] if predictions else 'unknown'
        top_confidence = predictions[0][1] if predictions else 0.0
        
        return ClassificationResult(
            content_id=content_id,
            predictions=predictions,
            top_prediction=top_prediction,
            top_confidence=top_confidence,
            classification_type='custom',
            metadata={
                'content_type': content_type,
                'custom_classes': custom_classes,
                'text_description_used': text_description is not None
            }
        )
    
    def batch_classify(self, content_items: List[Dict[str, Any]], 
                      class_names: Optional[List[str]] = None,
                      multi_label: bool = False) -> List[ClassificationResult]:
        """
        Classify multiple content items in batch.
        
        Args:
            content_items: List of content item dictionaries
            class_names: Specific classes to use
            multi_label: Whether to perform multi-label classification
            
        Returns:
            List of classification results
        """
        results = []
        
        for item in content_items:
            try:
                result = self.classify_content(
                    content_id=item['content_id'],
                    content_data=item['content_data'],
                    content_type=item.get('content_type', 'image'),
                    text_description=item.get('text_description'),
                    class_names=class_names,
                    multi_label=multi_label
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to classify {item.get('content_id', 'unknown')}: {e}")
                continue
        
        return results
    
    def get_class_definitions(self) -> Dict[str, Dict[str, Any]]:
        """Get all class definitions."""
        return {
            name: {
                'description': class_def.description,
                'templates': class_def.templates,
                'examples': class_def.examples,
                'parent_class': class_def.parent_class,
                'aliases': class_def.aliases or []
            }
            for name, class_def in self.class_definitions.items()
        }
    
    def get_classification_statistics(self, results: List[ClassificationResult]) -> Dict[str, Any]:
        """
        Generate statistics from classification results.
        
        Args:
            results: List of classification results
            
        Returns:
            Dictionary containing classification statistics
        """
        if not results:
            return {}
        
        # Count predictions
        all_predictions = []
        confidence_scores = []
        
        for result in results:
            all_predictions.append(result.top_prediction)
            confidence_scores.append(result.top_confidence)
        
        from collections import Counter
        prediction_counts = Counter(all_predictions)
        
        # Calculate confidence distribution
        avg_confidence = np.mean(confidence_scores)
        confidence_distribution = {
            'high': sum(1 for c in confidence_scores if c > 0.7),
            'medium': sum(1 for c in confidence_scores if 0.3 <= c <= 0.7),
            'low': sum(1 for c in confidence_scores if c < 0.3)
        }
        
        return {
            'total_classified': len(results),
            'prediction_distribution': dict(prediction_counts),
            'most_common_prediction': prediction_counts.most_common(1)[0] if prediction_counts else None,
            'average_confidence': float(avg_confidence),
            'confidence_distribution': confidence_distribution,
            'unique_predictions': len(set(all_predictions))
        }
    
    def _extract_video_frames(self, video_path: str, max_frames: int = 8) -> torch.Tensor:
        """Extract representative frames from video."""
        # Placeholder implementation - would integrate with video processing
        return torch.zeros(max_frames, 3, 224, 224)
    
    def forward(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Forward pass for zero-shot classification.
        
        Args:
            inputs: Dictionary containing classification parameters
            
        Returns:
            Dictionary containing classification results
        """
        content_id = inputs.get('content_id')
        content_data = inputs.get('content_data')
        content_type = inputs.get('content_type', 'image')
        text_description = inputs.get('text_description')
        class_names = inputs.get('class_names')
        multi_label = inputs.get('multi_label', False)
        
        if not content_id or content_data is None:
            raise ValueError("content_id and content_data are required")
        
        result = self.classify_content(
            content_id=content_id,
            content_data=content_data,
            content_type=content_type,
            text_description=text_description,
            class_names=class_names,
            multi_label=multi_label
        )
        
        return {
            'content_id': result.content_id,
            'predictions': result.predictions,
            'top_prediction': result.top_prediction,
            'top_confidence': result.top_confidence,
            'classification_type': result.classification_type,
            'metadata': result.metadata
        }