"""
System 27: Viral Intelligence Engine
Analyzes videos for viral potential using multiple factors
"""

import numpy as np
import logging
from typing import List, Dict, Any, Optional
import yaml
import os
from pathlib import Path

# Optional imports - may not be available
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

# Don't import transformers at module level - causes issues
TRANSFORMERS_AVAILABLE = False

# Import base class
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
    BASE_ENGINE_AVAILABLE = True
except ImportError:
    # Fallback to a simple base class
    class BaseAIEngine:
        def __init__(self, engine_name="", config=None, enable_metrics=True):
            self.engine_name = engine_name
            self.config = config or {}
            self.logger = logging.getLogger(__name__)
        
        def _get_timestamp(self):
            from datetime import datetime
            return datetime.now().isoformat()
    
    class ProcessingResult:
        def __init__(self, success=True, data=None, error=None, processing_time=None, metadata=None):
            self.success = success
            self.data = data
            self.error = error
            self.processing_time = processing_time
            self.metadata = metadata or {}
    
    BASE_ENGINE_AVAILABLE = False


class ViralIntelligenceEngine(BaseAIEngine):
    """System 27: Viral Intelligence Engine - Analyzes videos for viral potential."""
    
    def __init__(self):
        # Load configuration first
        config_path = Path(__file__).parent / 'system_config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = self._get_default_config()
        
        super().__init__(
            engine_name="Viral Intelligence Engine",
            config=config,
            enable_metrics=True
        )
        
        self.system_id = "27"
        self.system_name = "Viral Intelligence Engine"
        self.version = "1.0.0"
        self.requires_gpu = True
        self.pipeline_stage = "analysis"
        
        # Initialize models
        self._initialize_models()
        
        # Viral factors and their weights
        self.viral_factors = {
            'emotional_impact': 0.25,
            'uniqueness': 0.20,
            'shareability': 0.20,
            'timing_relevance': 0.15,
            'visual_appeal': 0.10,
            'trend_alignment': 0.10
        }
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For viral intelligence, we primarily use pre-trained models.
        """
        try:
            # Initialize models if BASE_ENGINE_AVAILABLE
            if BASE_ENGINE_AVAILABLE:
                # Verify optional dependencies
                if TORCH_AVAILABLE:
                    self.logger.info("PyTorch available for advanced features")
                
                self.logger.info("Required dependencies loaded successfully")
                return True
            else:
                self.logger.warning("BaseEngine not available, using fallback mode")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result
        """
        import time
        start_time = time.time()
        
        try:
            # Extract video path and metadata
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
                metadata = input_data.get('metadata', {})
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            # Process using existing sync method
            result = self.process_video(video_path, metadata)
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"Processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    def _initialize_models(self):
        """Initialize ML models for viral analysis."""
        try:
            # Try to load sentiment analysis model
            # For now, skip if transformers has issues
            self.sentiment_analyzer = None
            self.models_loaded = False
            
            # Try simple import test first
            try:
                from transformers import pipeline as tf_pipeline
                self.sentiment_analyzer = tf_pipeline(
                    'sentiment-analysis',
                    model='distilbert-base-uncased-finetuned-sst-2-english',
                    device=0 if TORCH_AVAILABLE and torch.cuda.is_available() and self.requires_gpu else -1
                )
                self.models_loaded = True
            except:
                # Fallback to rule-based sentiment
                self.logger.info("Using rule-based sentiment analysis fallback")
                self.sentiment_analyzer = None
                self.models_loaded = False
                
        except Exception as e:
            self.logger.warning(f"Could not load models: {e}. Using fallback mode.")
            self.sentiment_analyzer = None
            self.models_loaded = False
    
    def _get_default_config(self) -> Dict:
        """Get default configuration."""
        return {
            'viral_threshold': 0.7,
            'min_confidence': 0.5,
            'enable_gpu': True,
            'batch_size': 8,
            'max_text_length': 512
        }
    
    def process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Analyze video for viral potential.
        
        Args:
            video_path: Path to video file
            metadata: Optional metadata including transcripts, tags, etc.
            
        Returns:
            Dictionary with viral analysis results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Primary viral analysis processing."""
        
        if metadata is None:
            metadata = {}
        
        # Analyze different viral factors
        factor_scores = {}
        
        # Emotional Impact Analysis
        factor_scores['emotional_impact'] = self._analyze_emotional_impact(metadata)
        
        # Uniqueness Analysis
        factor_scores['uniqueness'] = self._analyze_uniqueness(metadata)
        
        # Shareability Analysis
        factor_scores['shareability'] = self._analyze_shareability(metadata)
        
        # Timing and Relevance
        factor_scores['timing_relevance'] = self._analyze_timing_relevance(metadata)
        
        # Visual Appeal
        factor_scores['visual_appeal'] = self._analyze_visual_appeal(video_path, metadata)
        
        # Trend Alignment
        factor_scores['trend_alignment'] = self._analyze_trend_alignment(metadata)
        
        # Calculate overall viral score
        viral_score = self._calculate_viral_score(factor_scores)
        
        # Generate recommendations
        recommendations = self._generate_viral_recommendations(factor_scores)
        
        # Identify viral moments
        viral_moments = self._identify_viral_moments(metadata)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'viral_score': viral_score,
            'factor_scores': factor_scores,
            'viral_potential': self._categorize_viral_potential(viral_score),
            'recommendations': recommendations,
            'viral_moments': viral_moments,
            'confidence': self._calculate_confidence(factor_scores),
            'processing_method': 'primary',
            'timestamp': self._get_timestamp()
        }
        
        return result
    
    def _analyze_emotional_impact(self, metadata: Dict) -> float:
        """Analyze emotional impact of content."""
        score = 0.5
        
        # Try model-based sentiment if available
        if self.models_loaded and self.sentiment_analyzer is not None:
            # Analyze transcript sentiment
            if 'transcript' in metadata:
                try:
                    text = metadata['transcript'][:self.config.get('max_text_length', 512)]
                    sentiment_result = self.sentiment_analyzer(text)[0]
                    
                    # High confidence positive or negative emotions score higher
                    confidence = sentiment_result['score']
                    label = sentiment_result['label']
                    
                    if label in ['POSITIVE', 'NEGATIVE'] and confidence > 0.8:
                        score = 0.9
                    elif confidence > 0.6:
                        score = 0.7
                except Exception as e:
                    self.logger.debug(f"Sentiment analysis failed: {e}")
        else:
            # Fallback to rule-based sentiment analysis
            emotional_words = {
                'positive': ['amazing', 'incredible', 'awesome', 'fantastic', 'wonderful', 
                           'excellent', 'great', 'love', 'happy', 'joy', 'excited'],
                'negative': ['terrible', 'awful', 'horrible', 'bad', 'hate', 'angry', 
                           'sad', 'disappointed', 'frustrated', 'disgusting'],
                'intense': ['shocking', 'unbelievable', 'mind-blowing', 'insane', 'crazy',
                          'epic', 'extreme', 'intense', 'dramatic']
            }
            
            text = ''
            if 'title' in metadata:
                text += metadata['title'].lower() + ' '
            if 'description' in metadata:
                text += metadata['description'].lower() + ' '
            if 'transcript' in metadata:
                text += metadata.get('transcript', '')[:500].lower()
            
            # Count emotional words
            positive_count = sum(1 for word in emotional_words['positive'] if word in text)
            negative_count = sum(1 for word in emotional_words['negative'] if word in text)
            intense_count = sum(1 for word in emotional_words['intense'] if word in text)
            
            # Calculate emotional impact score
            total_emotional = positive_count + negative_count + (intense_count * 2)
            if total_emotional > 5:
                score = 0.9
            elif total_emotional > 3:
                score = 0.7
            elif total_emotional > 1:
                score = 0.6
        
        return score
    
    def _analyze_uniqueness(self, metadata: Dict) -> float:
        """Analyze content uniqueness."""
        score = 0.5
        
        # Check for unique elements in metadata
        if 'tags' in metadata:
            unique_tags = ['innovative', 'first', 'exclusive', 'never before', 'unique']
            for tag in metadata.get('tags', []):
                if any(ut in str(tag).lower() for ut in unique_tags):
                    score += 0.1
        
        # Check title for uniqueness indicators
        if 'title' in metadata:
            title = metadata['title'].lower()
            if any(word in title for word in ['first', 'exclusive', 'breaking', 'never']):
                score += 0.2
        
        return min(score, 1.0)
    
    def _analyze_shareability(self, metadata: Dict) -> float:
        """Analyze shareability factors."""
        shareability_score = 0.5
        
        # Check for shareable elements
        if 'tags' in metadata:
            # More tags = more shareable
            shareability_score += min(len(metadata['tags']) * 0.05, 0.3)
        
        if 'title' in metadata:
            title = metadata['title'].lower()
            shareable_words = ['amazing', 'incredible', 'must watch', 'viral', 
                              'trending', 'shocking', 'unbelievable', 'wow']
            for word in shareable_words:
                if word in title:
                    shareability_score += 0.1
        
        # Check for call-to-action
        if 'description' in metadata:
            desc = metadata['description'].lower()
            cta_words = ['share', 'subscribe', 'like', 'comment', 'tag']
            for word in cta_words:
                if word in desc:
                    shareability_score += 0.05
        
        return min(shareability_score, 1.0)
    
    def _analyze_timing_relevance(self, metadata: Dict) -> float:
        """Analyze timing and current relevance."""
        score = 0.6
        
        # Check for timing-related keywords
        if 'tags' in metadata:
            timing_tags = ['trending', 'current', 'today', 'latest', 'breaking']
            for tag in metadata.get('tags', []):
                if any(tt in str(tag).lower() for tt in timing_tags):
                    score += 0.1
        
        # Check for seasonal relevance
        if 'title' in metadata or 'description' in metadata:
            text = metadata.get('title', '') + ' ' + metadata.get('description', '')
            seasonal_words = ['christmas', 'holiday', 'summer', 'winter', 'spring', 'fall']
            if any(word in text.lower() for word in seasonal_words):
                score += 0.1
        
        return min(score, 1.0)
    
    def _analyze_visual_appeal(self, video_path: str, metadata: Dict) -> float:
        """Analyze visual appeal of video."""
        score = 0.6
        
        # Check for visual quality indicators in metadata
        if 'resolution' in metadata:
            res = metadata['resolution']
            if '4K' in str(res) or '2160' in str(res):
                score = 0.9
            elif '1080' in str(res):
                score = 0.8
            elif '720' in str(res):
                score = 0.7
        
        # Check for visual effects mentions
        if 'effects' in metadata or 'filters' in metadata:
            score += 0.1
        
        return min(score, 1.0)
    
    def _analyze_trend_alignment(self, metadata: Dict) -> float:
        """Analyze alignment with current trends."""
        score = 0.5
        
        # Trending topics (would be dynamically updated in production)
        trending_topics = ['ai', 'viral', 'challenge', 'reaction', 'tutorial', 
                          'review', 'unboxing', 'life hack', 'diy']
        
        # Check title and tags for trending topics
        text_to_check = ''
        if 'title' in metadata:
            text_to_check += metadata['title'].lower() + ' '
        if 'tags' in metadata:
            text_to_check += ' '.join(str(tag).lower() for tag in metadata['tags'])
        
        for topic in trending_topics:
            if topic in text_to_check:
                score += 0.1
        
        return min(score, 1.0)
    
    def _calculate_viral_score(self, factor_scores: Dict[str, float]) -> float:
        """Calculate weighted viral score."""
        total_score = 0.0
        
        for factor, score in factor_scores.items():
            if factor in self.viral_factors:
                total_score += score * self.viral_factors[factor]
        
        return round(total_score, 3)
    
    def _categorize_viral_potential(self, viral_score: float) -> str:
        """Categorize viral potential based on score."""
        if viral_score >= 0.8:
            return 'Very High'
        elif viral_score >= 0.7:
            return 'High'
        elif viral_score >= 0.6:
            return 'Medium-High'
        elif viral_score >= 0.5:
            return 'Medium'
        elif viral_score >= 0.4:
            return 'Low'
        else:
            return 'Very Low'
    
    def _generate_viral_recommendations(self, factor_scores: Dict[str, float]) -> List[str]:
        """Generate recommendations to improve viral potential."""
        recommendations = []
        
        # Analyze weak points and provide recommendations
        for factor, score in factor_scores.items():
            if score < 0.6:
                if factor == 'emotional_impact':
                    recommendations.append("Add more emotionally engaging content or stronger call-to-action")
                elif factor == 'uniqueness':
                    recommendations.append("Consider adding unique elements or fresh perspective")
                elif factor == 'shareability':
                    recommendations.append("Add shareable moments or explicit call-to-action for sharing")
                elif factor == 'timing_relevance':
                    recommendations.append("Align content with current events or trending topics")
                elif factor == 'visual_appeal':
                    recommendations.append("Improve visual quality, lighting, or add visual effects")
                elif factor == 'trend_alignment':
                    recommendations.append("Incorporate trending topics or hashtags relevant to your niche")
        
        # Add positive reinforcement for strong factors
        strong_factors = [f for f, s in factor_scores.items() if s >= 0.8]
        if strong_factors:
            recommendations.append(f"Leverage strengths: {', '.join(strong_factors)}")
        
        if not recommendations:
            recommendations.append("Content has excellent viral potential! Consider immediate release.")
        
        return recommendations
    
    def _identify_viral_moments(self, metadata: Dict) -> List[Dict]:
        """Identify specific moments with high viral potential."""
        viral_moments = []
        
        # Analyze clips if available
        if 'clips' in metadata:
            for i, clip in enumerate(metadata['clips']):
                moment = {
                    'clip_index': i,
                    'timestamp': clip.get('timestamp', f"Clip {i+1}"),
                    'viral_score': 0.5,
                    'reason': []
                }
                
                # Check clip attributes
                if 'emotional_peak' in clip:
                    moment['viral_score'] += 0.2
                    moment['reason'].append('Emotional peak')
                
                if 'action_scene' in clip:
                    moment['viral_score'] += 0.1
                    moment['reason'].append('High action')
                
                if moment['viral_score'] > 0.5:
                    viral_moments.append(moment)
        
        return viral_moments
    
    def _calculate_confidence(self, factor_scores: Dict[str, float]) -> float:
        """Calculate confidence in the viral prediction."""
        # Higher variance in scores = lower confidence
        scores = list(factor_scores.values())
        variance = np.var(scores)
        
        # Convert variance to confidence (inverse relationship)
        confidence = 1.0 - min(variance * 2, 0.5)
        
        return round(confidence, 2)
    
    def _fallback_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing when primary fails."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'viral_score': 0.5,
            'viral_potential': 'Medium',
            'factor_scores': {factor: 0.5 for factor in self.viral_factors},
            'recommendations': ['Manual review recommended - automated analysis unavailable'],
            'confidence': 0.3,
            'processing_method': 'fallback',
            'timestamp': self._get_timestamp()
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check system health."""
        return {
            'status': 'healthy' if self.models_loaded else 'degraded',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'models_loaded': self.models_loaded,
            'gpu_available': TORCH_AVAILABLE and torch.cuda.is_available(),
            'dependencies': self._check_dependencies()
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check required dependencies."""
        dependencies = {}
        
        try:
            import transformers
            dependencies['transformers'] = True
        except ImportError:
            dependencies['transformers'] = False
        
        dependencies['torch'] = TORCH_AVAILABLE
        if TORCH_AVAILABLE:
            dependencies['cuda'] = torch.cuda.is_available()
        else:
            dependencies['cuda'] = False
        
        return dependencies


# Auto-registration when module is imported
engine_instance = ViralIntelligenceEngine()