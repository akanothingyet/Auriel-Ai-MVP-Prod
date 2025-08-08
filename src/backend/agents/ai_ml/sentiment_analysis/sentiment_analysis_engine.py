"""
Sentiment Analysis Engine
========================

Advanced sentiment analysis system for video content emotional understanding.
Analyzes emotional tone, engagement potential, and audience reaction prediction.

Features:
- Multi-modal sentiment analysis (text, audio, visual)
- Real-time emotion detection
- Engagement prediction modeling
- Platform-specific sentiment optimization
- Temporal sentiment tracking
- Audience reaction forecasting
- Cultural sentiment adaptation

Performance Targets:
- Real-time sentiment scoring
- Multi-dimensional emotion analysis
- Engagement prediction accuracy >85%
- Cross-platform sentiment adaptation
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
import json
import numpy as np
from enum import Enum

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

from ..core.base_model import BaseIntelligentModel
from ..core.gpu_manager import GPUManager
from ..core.interfaces import InferenceInterface

logger = logging.getLogger(__name__)


class SentimentPolarity(Enum):
    """Sentiment polarity classifications."""
    VERY_NEGATIVE = "very_negative"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    VERY_POSITIVE = "very_positive"


class EmotionCategory(Enum):
    """Primary emotion categories."""
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    SURPRISE = "surprise"
    DISGUST = "disgust"
    TRUST = "trust"
    ANTICIPATION = "anticipation"


@dataclass
class SentimentScore:
    """Individual sentiment score with confidence."""
    polarity: SentimentPolarity
    confidence: float
    score: float  # -1.0 to 1.0
    emotions: Dict[EmotionCategory, float]
    intensity: float  # 0.0 to 1.0


@dataclass
class TemporalSentiment:
    """Sentiment analysis for a specific time segment."""
    start_time: float
    end_time: float
    text_sentiment: Optional[SentimentScore]
    audio_sentiment: Optional[SentimentScore]
    visual_sentiment: Optional[SentimentScore]
    combined_sentiment: SentimentScore
    key_phrases: List[str]
    emotional_triggers: List[str]


@dataclass
class EngagementPrediction:
    """Engagement prediction based on sentiment analysis."""
    overall_engagement_score: float  # 0.0 to 1.0
    viral_potential: float  # 0.0 to 1.0
    platform_scores: Dict[str, float]  # Platform-specific engagement scores
    peak_moments: List[Tuple[float, float, str]]  # (time, score, reason)
    retention_prediction: float  # Predicted watch-through rate
    share_likelihood: float  # Likelihood of sharing
    comment_triggers: List[str]  # Phrases likely to generate comments


@dataclass
class AudienceReaction:
    """Predicted audience reaction analysis."""
    primary_reaction: str
    reaction_distribution: Dict[str, float]
    demographic_variations: Dict[str, SentimentScore]
    cultural_considerations: List[str]
    potential_controversies: List[str]
    positive_highlights: List[str]


@dataclass
class SentimentAnalysisRequest:
    """Request for sentiment analysis."""
    video_path: str
    analyze_text: bool = True
    analyze_audio: bool = True
    analyze_visual: bool = False  # Requires face/expression analysis
    transcription_text: Optional[str] = None
    segment_length: float = 5.0  # seconds
    platform_optimization: str = "universal"  # tiktok, youtube, instagram, universal
    target_audience: str = "general"  # general, teen, adult, senior
    cultural_context: str = "western"  # western, eastern, global
    gpu_enabled: bool = True


@dataclass
class SentimentAnalysisResult:
    """Result from sentiment analysis."""
    video_path: str
    overall_sentiment: SentimentScore
    temporal_segments: List[TemporalSentiment]
    engagement_prediction: EngagementPrediction
    audience_reaction: AudienceReaction
    processing_time: float
    sentiment_timeline: List[Tuple[float, float, str]]  # (time, score, emotion)
    key_insights: List[str]
    recommendations: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


class SentimentAnalysisEngine(BaseIntelligentModel):
    """
    High-performance sentiment analysis engine for video content.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize the Sentiment Analysis Engine."""
        super().__init__(config or {})
        self.model_name = "sentiment_analysis_engine"
        self.version = "1.0.0"
        self.gpu_manager = GPUManager()
        
        # Model configurations
        self.device = 'cuda' if torch.cuda.is_available() and TORCH_AVAILABLE else 'cpu'
        
        # Sentiment models
        self.text_sentiment_model = None
        self.emotion_model = None
        self.engagement_model = None
        
        # Platform-specific configurations
        self.platform_weights = {
            'tiktok': {
                'energy': 0.4,
                'surprise': 0.3,
                'joy': 0.2,
                'engagement_threshold': 0.7
            },
            'youtube': {
                'trust': 0.3,
                'interest': 0.3,
                'joy': 0.2,
                'engagement_threshold': 0.6
            },
            'instagram': {
                'joy': 0.4,
                'surprise': 0.2,
                'aesthetics': 0.3,
                'engagement_threshold': 0.65
            }
        }
        
        # Engagement prediction features
        self.engagement_keywords = {
            'high_engagement': [
                'amazing', 'incredible', 'unbelievable', 'shocking', 'wow',
                'can\'t believe', 'mind-blowing', 'game-changing', 'revolutionary'
            ],
            'viral_triggers': [
                'wait for it', 'plot twist', 'but then', 'suddenly', 'unexpected',
                'you won\'t believe', 'this changed everything', 'secret'
            ],
            'comment_triggers': [
                'what do you think', 'comment below', 'let me know',
                'controversial', 'unpopular opinion', 'hot take'
            ]
        }
        
        self.is_initialized = False
        
        logger.info(f"SentimentAnalysisEngine initialized with device: {self.device}")
    
    async def initialize(self):
        """Initialize the sentiment analysis models."""
        try:
            logger.info("Loading sentiment analysis models...")
            
            if TRANSFORMERS_AVAILABLE:
                try:
                    # Main sentiment analysis model
                    self.text_sentiment_model = pipeline(
                        "sentiment-analysis",
                        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                        device=0 if self.device == 'cuda' else -1
                    )
                    logger.info("Text sentiment model loaded")
                except Exception as e:
                    logger.warning(f"Could not load advanced sentiment model: {e}")
                    try:
                        # Fallback sentiment model
                        self.text_sentiment_model = pipeline(
                            "sentiment-analysis",
                            device=0 if self.device == 'cuda' else -1
                        )
                        logger.info("Fallback sentiment model loaded")
                    except Exception as e2:
                        logger.warning(f"Could not load fallback sentiment model: {e2}")
                
                try:
                    # Emotion classification model
                    self.emotion_model = pipeline(
                        "text-classification",
                        model="j-hartmann/emotion-english-distilroberta-base",
                        device=0 if self.device == 'cuda' else -1
                    )
                    logger.info("Emotion classification model loaded")
                except Exception as e:
                    logger.warning(f"Could not load emotion model: {e}")
            
            self.is_initialized = True
            logger.info("Sentiment analysis engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing sentiment analysis engine: {e}")
            self.is_initialized = False
            raise
    
    async def analyze_sentiment_comprehensive(self, request: SentimentAnalysisRequest) -> SentimentAnalysisResult:
        """
        Comprehensive sentiment analysis with engagement prediction.
        """
        start_time = time.time()
        
        if not self.is_initialized:
            await self.initialize()
        
        try:
            logger.info(f"Starting sentiment analysis for: {request.video_path}")
            
            # Get transcription text
            transcription_text = await self._get_transcription_text(request)
            
            # Analyze sentiment in temporal segments
            temporal_segments = await self._analyze_temporal_sentiment(
                transcription_text, request
            )
            
            # Calculate overall sentiment
            overall_sentiment = await self._calculate_overall_sentiment(temporal_segments)
            
            # Predict engagement
            engagement_prediction = await self._predict_engagement(
                temporal_segments, request
            )
            
            # Analyze audience reaction
            audience_reaction = await self._analyze_audience_reaction(
                temporal_segments, overall_sentiment, request
            )
            
            # Create sentiment timeline
            sentiment_timeline = [
                (seg.start_time, seg.combined_sentiment.score, seg.combined_sentiment.polarity.value)
                for seg in temporal_segments
            ]
            
            # Generate insights and recommendations
            key_insights = await self._generate_insights(temporal_segments, engagement_prediction)
            recommendations = await self._generate_recommendations(
                overall_sentiment, engagement_prediction, request
            )
            
            processing_time = time.time() - start_time
            
            result = SentimentAnalysisResult(
                video_path=request.video_path,
                overall_sentiment=overall_sentiment,
                temporal_segments=temporal_segments,
                engagement_prediction=engagement_prediction,
                audience_reaction=audience_reaction,
                processing_time=processing_time,
                sentiment_timeline=sentiment_timeline,
                key_insights=key_insights,
                recommendations=recommendations,
                metadata={
                    'model_version': self.version,
                    'device_used': self.device,
                    'platform_optimization': request.platform_optimization,
                    'segments_analyzed': len(temporal_segments)
                }
            )
            
            logger.info(f"Sentiment analysis completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Error in sentiment analysis: {e}")
            raise
    
    async def _get_transcription_text(self, request: SentimentAnalysisRequest) -> str:
        """Get transcription text from request or extract from video."""
        if request.transcription_text:
            return request.transcription_text
        
        # In production, this would call the transcription service
        # For now, return sample text
        logger.warning("No transcription provided, using sample text")
        return "This is a sample transcription for sentiment analysis testing."
    
    async def _analyze_temporal_sentiment(
        self, 
        transcription_text: str, 
        request: SentimentAnalysisRequest
    ) -> List[TemporalSentiment]:
        """Analyze sentiment across temporal segments."""
        segments = []
        
        try:
            # Split text into time-based segments
            # This is simplified - in production, would use actual timing data
            words = transcription_text.split()
            words_per_segment = max(10, len(words) // max(1, int(len(transcription_text) / 100)))
            
            segment_duration = request.segment_length
            current_time = 0.0
            
            for i in range(0, len(words), words_per_segment):
                segment_words = words[i:i + words_per_segment]
                segment_text = ' '.join(segment_words)
                
                if not segment_text.strip():
                    continue
                
                start_time = current_time
                end_time = current_time + segment_duration
                
                # Analyze text sentiment
                text_sentiment = await self._analyze_text_sentiment(segment_text) if request.analyze_text else None
                
                # Analyze audio sentiment (placeholder)
                audio_sentiment = await self._analyze_audio_sentiment(
                    request.video_path, start_time, end_time
                ) if request.analyze_audio else None
                
                # Combine sentiments
                combined_sentiment = await self._combine_sentiments(
                    text_sentiment, audio_sentiment, None
                )
                
                # Extract key phrases and triggers
                key_phrases = await self._extract_key_phrases(segment_text)
                emotional_triggers = await self._find_emotional_triggers(segment_text)
                
                segment = TemporalSentiment(
                    start_time=start_time,
                    end_time=end_time,
                    text_sentiment=text_sentiment,
                    audio_sentiment=audio_sentiment,
                    visual_sentiment=None,
                    combined_sentiment=combined_sentiment,
                    key_phrases=key_phrases,
                    emotional_triggers=emotional_triggers
                )
                
                segments.append(segment)
                current_time = end_time
            
        except Exception as e:
            logger.error(f"Error analyzing temporal sentiment: {e}")
        
        return segments
    
    async def _analyze_text_sentiment(self, text: str) -> SentimentScore:
        """Analyze sentiment of text content."""
        try:
            if self.text_sentiment_model is not None:
                # Use transformer model
                sentiment_result = self.text_sentiment_model(text)
                
                if sentiment_result and len(sentiment_result) > 0:
                    result = sentiment_result[0]
                    label = result['label'].lower()
                    confidence = result['score']
                    
                    # Map labels to polarity
                    if 'positive' in label:
                        polarity = SentimentPolarity.POSITIVE if confidence > 0.7 else SentimentPolarity.NEUTRAL
                        score = confidence
                    elif 'negative' in label:
                        polarity = SentimentPolarity.NEGATIVE if confidence > 0.7 else SentimentPolarity.NEUTRAL
                        score = -confidence
                    else:
                        polarity = SentimentPolarity.NEUTRAL
                        score = 0.0
                else:
                    polarity = SentimentPolarity.NEUTRAL
                    score = 0.0
                    confidence = 0.5
            
            elif TEXTBLOB_AVAILABLE:
                # Use TextBlob as fallback
                blob = TextBlob(text)
                polarity_score = blob.sentiment.polarity
                confidence = abs(polarity_score)
                
                if polarity_score > 0.1:
                    polarity = SentimentPolarity.POSITIVE
                elif polarity_score < -0.1:
                    polarity = SentimentPolarity.NEGATIVE
                else:
                    polarity = SentimentPolarity.NEUTRAL
                
                score = polarity_score
            
            else:
                # Basic fallback
                positive_words = ['good', 'great', 'amazing', 'awesome', 'love', 'like', 'happy']
                negative_words = ['bad', 'terrible', 'hate', 'awful', 'sad', 'angry']
                
                text_lower = text.lower()
                pos_count = sum([1 for word in positive_words if word in text_lower])
                neg_count = sum([1 for word in negative_words if word in text_lower])
                
                if pos_count > neg_count:
                    polarity = SentimentPolarity.POSITIVE
                    score = 0.6
                    confidence = 0.6
                elif neg_count > pos_count:
                    polarity = SentimentPolarity.NEGATIVE
                    score = -0.6
                    confidence = 0.6
                else:
                    polarity = SentimentPolarity.NEUTRAL
                    score = 0.0
                    confidence = 0.5
            
            # Analyze emotions
            emotions = await self._analyze_emotions(text)
            
            return SentimentScore(
                polarity=polarity,
                confidence=confidence,
                score=score,
                emotions=emotions,
                intensity=abs(score)
            )
            
        except Exception as e:
            logger.error(f"Error analyzing text sentiment: {e}")
            return SentimentScore(
                polarity=SentimentPolarity.NEUTRAL,
                confidence=0.5,
                score=0.0,
                emotions={},
                intensity=0.0
            )
    
    async def _analyze_emotions(self, text: str) -> Dict[EmotionCategory, float]:
        """Analyze emotions in text."""
        emotions = {}
        
        try:
            if self.emotion_model is not None:
                emotion_results = self.emotion_model(text)
                
                # Map results to emotion categories
                emotion_mapping = {
                    'joy': EmotionCategory.JOY,
                    'happiness': EmotionCategory.JOY,
                    'sadness': EmotionCategory.SADNESS,
                    'anger': EmotionCategory.ANGER,
                    'fear': EmotionCategory.FEAR,
                    'surprise': EmotionCategory.SURPRISE,
                    'disgust': EmotionCategory.DISGUST,
                    'trust': EmotionCategory.TRUST,
                    'anticipation': EmotionCategory.ANTICIPATION
                }
                
                for result in emotion_results:
                    emotion_label = result['label'].lower()
                    score = result['score']
                    
                    if emotion_label in emotion_mapping:
                        emotions[emotion_mapping[emotion_label]] = score
            
            # Ensure all emotion categories have values
            for category in EmotionCategory:
                if category not in emotions:
                    emotions[category] = 0.0
                    
        except Exception as e:
            logger.error(f"Error analyzing emotions: {e}")
            # Default emotions
            for category in EmotionCategory:
                emotions[category] = 0.1
        
        return emotions
    
    async def _analyze_audio_sentiment(
        self, 
        video_path: str, 
        start_time: float, 
        end_time: float
    ) -> SentimentScore:
        """Analyze sentiment from audio features."""
        try:
            # This is a placeholder for audio sentiment analysis
            # In production, would analyze prosodic features, tone, etc.
            
            # Simple audio-based sentiment estimation
            # Would use librosa to extract audio features and classify emotions
            
            return SentimentScore(
                polarity=SentimentPolarity.NEUTRAL,
                confidence=0.6,
                score=0.1,
                emotions={category: 0.1 for category in EmotionCategory},
                intensity=0.5
            )
            
        except Exception as e:
            logger.error(f"Error analyzing audio sentiment: {e}")
            return SentimentScore(
                polarity=SentimentPolarity.NEUTRAL,
                confidence=0.3,
                score=0.0,
                emotions={category: 0.1 for category in EmotionCategory},
                intensity=0.0
            )
    
    async def _combine_sentiments(
        self, 
        text_sentiment: Optional[SentimentScore],
        audio_sentiment: Optional[SentimentScore],
        visual_sentiment: Optional[SentimentScore]
    ) -> SentimentScore:
        """Combine multiple sentiment scores into unified score."""
        
        # Weights for different modalities
        text_weight = 0.6
        audio_weight = 0.3
        visual_weight = 0.1
        
        total_score = 0.0
        total_confidence = 0.0
        combined_emotions = {category: 0.0 for category in EmotionCategory}
        
        weight_sum = 0.0
        
        if text_sentiment:
            total_score += text_sentiment.score * text_weight
            total_confidence += text_sentiment.confidence * text_weight
            for emotion, score in text_sentiment.emotions.items():
                combined_emotions[emotion] += score * text_weight
            weight_sum += text_weight
        
        if audio_sentiment:
            total_score += audio_sentiment.score * audio_weight
            total_confidence += audio_sentiment.confidence * audio_weight
            for emotion, score in audio_sentiment.emotions.items():
                combined_emotions[emotion] += score * audio_weight
            weight_sum += audio_weight
        
        if visual_sentiment:
            total_score += visual_sentiment.score * visual_weight
            total_confidence += visual_sentiment.confidence * visual_weight
            for emotion, score in visual_sentiment.emotions.items():
                combined_emotions[emotion] += score * visual_weight
            weight_sum += visual_weight
        
        # Normalize by weight sum
        if weight_sum > 0:
            total_score /= weight_sum
            total_confidence /= weight_sum
            for emotion in combined_emotions:
                combined_emotions[emotion] /= weight_sum
        
        # Determine polarity
        if total_score > 0.2:
            polarity = SentimentPolarity.POSITIVE
        elif total_score < -0.2:
            polarity = SentimentPolarity.NEGATIVE
        else:
            polarity = SentimentPolarity.NEUTRAL
        
        return SentimentScore(
            polarity=polarity,
            confidence=total_confidence,
            score=total_score,
            emotions=combined_emotions,
            intensity=abs(total_score)
        )
    
    async def _calculate_overall_sentiment(self, segments: List[TemporalSentiment]) -> SentimentScore:
        """Calculate overall sentiment from temporal segments."""
        if not segments:
            return SentimentScore(
                polarity=SentimentPolarity.NEUTRAL,
                confidence=0.5,
                score=0.0,
                emotions={category: 0.1 for category in EmotionCategory},
                intensity=0.0
            )
        
        # Weight segments by duration
        total_score = 0.0
        total_confidence = 0.0
        total_duration = 0.0
        combined_emotions = {category: 0.0 for category in EmotionCategory}
        
        for segment in segments:
            duration = segment.end_time - segment.start_time
            
            total_score += segment.combined_sentiment.score * duration
            total_confidence += segment.combined_sentiment.confidence * duration
            
            for emotion, score in segment.combined_sentiment.emotions.items():
                combined_emotions[emotion] += score * duration
            
            total_duration += duration
        
        if total_duration > 0:
            avg_score = total_score / total_duration
            avg_confidence = total_confidence / total_duration
            
            for emotion in combined_emotions:
                combined_emotions[emotion] /= total_duration
        else:
            avg_score = 0.0
            avg_confidence = 0.5
        
        # Determine overall polarity
        if avg_score > 0.3:
            polarity = SentimentPolarity.VERY_POSITIVE
        elif avg_score > 0.1:
            polarity = SentimentPolarity.POSITIVE
        elif avg_score < -0.3:
            polarity = SentimentPolarity.VERY_NEGATIVE
        elif avg_score < -0.1:
            polarity = SentimentPolarity.NEGATIVE
        else:
            polarity = SentimentPolarity.NEUTRAL
        
        return SentimentScore(
            polarity=polarity,
            confidence=avg_confidence,
            score=avg_score,
            emotions=combined_emotions,
            intensity=abs(avg_score)
        )
    
    async def _predict_engagement(
        self, 
        segments: List[TemporalSentiment], 
        request: SentimentAnalysisRequest
    ) -> EngagementPrediction:
        """Predict engagement based on sentiment analysis."""
        try:
            # Calculate base engagement score
            engagement_scores = []
            viral_indicators = []
            peak_moments = []
            
            for segment in segments:
                # Calculate engagement for this segment
                sentiment_score = segment.combined_sentiment.score
                intensity = segment.combined_sentiment.intensity
                
                # Check for viral triggers
                viral_score = 0.0
                for phrase in segment.key_phrases:
                    for trigger_list in self.engagement_keywords.values():
                        if any(trigger.lower() in phrase.lower() for trigger in trigger_list):
                            viral_score += 0.2
                
                # Emotion-based engagement
                joy_score = segment.combined_sentiment.emotions.get(EmotionCategory.JOY, 0.0)
                surprise_score = segment.combined_sentiment.emotions.get(EmotionCategory.SURPRISE, 0.0)
                
                segment_engagement = (
                    abs(sentiment_score) * 0.3 +
                    intensity * 0.3 +
                    viral_score * 0.2 +
                    (joy_score + surprise_score) * 0.2
                )
                
                engagement_scores.append(segment_engagement)
                
                # Identify peak moments
                if segment_engagement > 0.7:
                    peak_moments.append((
                        segment.start_time,
                        segment_engagement,
                        f"High engagement: {segment.combined_sentiment.polarity.value}"
                    ))
            
            overall_engagement = np.mean(engagement_scores) if engagement_scores else 0.5
            viral_potential = min(1.0, np.max(engagement_scores) * 1.2) if engagement_scores else 0.3
            
            # Platform-specific scores
            platform_scores = {}
            platform_weights = self.platform_weights.get(request.platform_optimization, {})
            
            for platform, weights in self.platform_weights.items():
                platform_score = overall_engagement
                
                # Adjust based on platform preferences
                if platform == 'tiktok' and viral_potential > 0.6:
                    platform_score *= 1.3
                elif platform == 'youtube' and overall_engagement > 0.5:
                    platform_score *= 1.1
                
                platform_scores[platform] = min(1.0, platform_score)
            
            # Predict retention and sharing
            retention_prediction = 0.6 + (overall_engagement * 0.4)
            share_likelihood = viral_potential * 0.8
            
            # Find comment triggers
            comment_triggers = []
            for segment in segments:
                for phrase in segment.key_phrases:
                    for trigger in self.engagement_keywords['comment_triggers']:
                        if trigger.lower() in phrase.lower():
                            comment_triggers.append(phrase)
            
            return EngagementPrediction(
                overall_engagement_score=overall_engagement,
                viral_potential=viral_potential,
                platform_scores=platform_scores,
                peak_moments=peak_moments,
                retention_prediction=min(1.0, retention_prediction),
                share_likelihood=min(1.0, share_likelihood),
                comment_triggers=list(set(comment_triggers))
            )
            
        except Exception as e:
            logger.error(f"Error predicting engagement: {e}")
            return EngagementPrediction(
                overall_engagement_score=0.5,
                viral_potential=0.3,
                platform_scores={'universal': 0.5},
                peak_moments=[],
                retention_prediction=0.6,
                share_likelihood=0.3,
                comment_triggers=[]
            )
    
    async def _analyze_audience_reaction(
        self, 
        segments: List[TemporalSentiment],
        overall_sentiment: SentimentScore,
        request: SentimentAnalysisRequest
    ) -> AudienceReaction:
        """Analyze predicted audience reaction."""
        try:
            # Determine primary reaction
            if overall_sentiment.polarity == SentimentPolarity.VERY_POSITIVE:
                primary_reaction = "enthusiastic"
            elif overall_sentiment.polarity == SentimentPolarity.POSITIVE:
                primary_reaction = "positive"
            elif overall_sentiment.polarity == SentimentPolarity.NEGATIVE:
                primary_reaction = "critical"
            elif overall_sentiment.polarity == SentimentPolarity.VERY_NEGATIVE:
                primary_reaction = "negative"
            else:
                primary_reaction = "neutral"
            
            # Reaction distribution
            reaction_distribution = {
                'positive': max(0.0, overall_sentiment.score + 0.1),
                'neutral': 0.3,
                'negative': max(0.0, -overall_sentiment.score + 0.1),
                'confused': 0.1,
                'engaged': overall_sentiment.intensity
            }
            
            # Normalize distribution
            total = sum(reaction_distribution.values())
            if total > 0:
                reaction_distribution = {k: v/total for k, v in reaction_distribution.items()}
            
            # Find potential highlights and controversies
            positive_highlights = []
            potential_controversies = []
            
            for segment in segments:
                if segment.combined_sentiment.score > 0.6:
                    positive_highlights.extend(segment.key_phrases[:2])
                elif segment.combined_sentiment.score < -0.4:
                    for phrase in segment.key_phrases:
                        if any(word in phrase.lower() for word in ['controversial', 'disagree', 'wrong']):
                            potential_controversies.append(phrase)
            
            return AudienceReaction(
                primary_reaction=primary_reaction,
                reaction_distribution=reaction_distribution,
                demographic_variations={},  # Placeholder
                cultural_considerations=[],  # Placeholder
                potential_controversies=potential_controversies[:3],
                positive_highlights=positive_highlights[:5]
            )
            
        except Exception as e:
            logger.error(f"Error analyzing audience reaction: {e}")
            return AudienceReaction(
                primary_reaction="neutral",
                reaction_distribution={'neutral': 1.0},
                demographic_variations={},
                cultural_considerations=[],
                potential_controversies=[],
                positive_highlights=[]
            )
    
    async def _extract_key_phrases(self, text: str) -> List[str]:
        """Extract key phrases from text."""
        try:
            # Simple phrase extraction (in production, would use NLP libraries)
            sentences = text.split('.')
            key_phrases = []
            
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 20 and len(sentence) < 100:
                    key_phrases.append(sentence)
            
            return key_phrases[:5]  # Return top 5 phrases
            
        except Exception as e:
            logger.error(f"Error extracting key phrases: {e}")
            return []
    
    async def _find_emotional_triggers(self, text: str) -> List[str]:
        """Find emotional trigger words/phrases in text."""
        triggers = []
        text_lower = text.lower()
        
        # Define emotional trigger words
        emotional_words = [
            'amazing', 'incredible', 'shocking', 'unbelievable', 'wow',
            'terrible', 'awful', 'fantastic', 'devastating', 'heartbreaking',
            'hilarious', 'stunning', 'breathtaking', 'mind-blowing'
        ]
        
        for word in emotional_words:
            if word in text_lower:
                triggers.append(word)
        
        return triggers
    
    async def _generate_insights(
        self, 
        segments: List[TemporalSentiment],
        engagement_prediction: EngagementPrediction
    ) -> List[str]:
        """Generate key insights from sentiment analysis."""
        insights = []
        
        try:
            # Overall sentiment insights
            avg_sentiment = np.mean([seg.combined_sentiment.score for seg in segments]) if segments else 0
            
            if avg_sentiment > 0.3:
                insights.append("Content maintains a consistently positive tone throughout")
            elif avg_sentiment < -0.3:
                insights.append("Content has predominantly negative sentiment")
            else:
                insights.append("Content maintains balanced sentiment")
            
            # Engagement insights
            if engagement_prediction.viral_potential > 0.7:
                insights.append("High viral potential detected - content likely to be shared")
            elif engagement_prediction.viral_potential < 0.3:
                insights.append("Low viral potential - consider adding more engaging elements")
            
            # Peak moment insights
            if len(engagement_prediction.peak_moments) > 2:
                insights.append(f"Multiple engagement peaks detected ({len(engagement_prediction.peak_moments)} high-interest moments)")
            elif len(engagement_prediction.peak_moments) == 0:
                insights.append("No clear engagement peaks - content may lack emotional hooks")
            
            # Platform insights
            best_platform = max(engagement_prediction.platform_scores.items(), key=lambda x: x[1])
            insights.append(f"Content best suited for {best_platform[0]} platform")
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            insights.append("Analysis completed with basic sentiment detection")
        
        return insights
    
    async def _generate_recommendations(
        self, 
        overall_sentiment: SentimentScore,
        engagement_prediction: EngagementPrediction,
        request: SentimentAnalysisRequest
    ) -> List[str]:
        """Generate recommendations based on sentiment analysis."""
        recommendations = []
        
        try:
            # Sentiment-based recommendations
            if overall_sentiment.polarity == SentimentPolarity.NEUTRAL:
                recommendations.append("Consider adding more emotional elements to increase engagement")
            
            if overall_sentiment.intensity < 0.4:
                recommendations.append("Content could benefit from stronger emotional expression")
            
            # Engagement recommendations
            if engagement_prediction.overall_engagement_score < 0.5:
                recommendations.append("Add more surprising or unexpected elements to boost engagement")
                recommendations.append("Consider including call-to-action phrases to encourage interaction")
            
            if engagement_prediction.viral_potential < 0.4:
                recommendations.append("Include trending topics or viral elements to increase shareability")
            
            # Platform-specific recommendations
            if request.platform_optimization == 'tiktok':
                if overall_sentiment.emotions.get(EmotionCategory.SURPRISE, 0) < 0.3:
                    recommendations.append("Add more surprising moments for TikTok optimization")
            elif request.platform_optimization == 'youtube':
                if len(engagement_prediction.comment_triggers) < 2:
                    recommendations.append("Include more discussion-prompting content for YouTube engagement")
            
            # Retention recommendations
            if engagement_prediction.retention_prediction < 0.6:
                recommendations.append("Consider restructuring content to maintain viewer attention")
                recommendations.append("Add hooks at regular intervals to improve retention")
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            recommendations.append("Continue creating content with authentic emotional expression")
        
        return recommendations


async def create_sentiment_analysis_engine(config: Optional[Dict[str, Any]] = None) -> SentimentAnalysisEngine:
    """Factory function to create and initialize SentimentAnalysisEngine."""
    engine = SentimentAnalysisEngine(config)
    await engine.initialize()
    return engine


# Example usage and testing
if __name__ == "__main__":
    async def test_sentiment_analysis():
        """Test the sentiment analysis engine."""
        
        # Create engine
        engine = await create_sentiment_analysis_engine()
        
        # Create test request
        request = SentimentAnalysisRequest(
            video_path="test_video.mp4",
            transcription_text="This is an amazing video that will blow your mind! The content is incredible and you won't believe what happens next. It's absolutely fantastic!",
            analyze_text=True,
            analyze_audio=True,
            platform_optimization="tiktok",
            segment_length=5.0
        )
        
        try:
            # Analyze sentiment
            result = await engine.analyze_sentiment_comprehensive(request)
            
            print(f"Sentiment Analysis Results:")
            print(f"- Overall sentiment: {result.overall_sentiment.polarity.value}")
            print(f"- Sentiment score: {result.overall_sentiment.score:.2f}")
            print(f"- Confidence: {result.overall_sentiment.confidence:.2f}")
            print(f"- Processing time: {result.processing_time:.2f}s")
            print(f"- Temporal segments: {len(result.temporal_segments)}")
            
            print(f"\nEngagement Prediction:")
            print(f"- Overall engagement: {result.engagement_prediction.overall_engagement_score:.2f}")
            print(f"- Viral potential: {result.engagement_prediction.viral_potential:.2f}")
            print(f"- Retention prediction: {result.engagement_prediction.retention_prediction:.2f}")
            print(f"- Share likelihood: {result.engagement_prediction.share_likelihood:.2f}")
            print(f"- Peak moments: {len(result.engagement_prediction.peak_moments)}")
            
            print(f"\nAudience Reaction:")
            print(f"- Primary reaction: {result.audience_reaction.primary_reaction}")
            print(f"- Positive highlights: {len(result.audience_reaction.positive_highlights)}")
            
            print(f"\nKey Insights:")
            for insight in result.key_insights:
                print(f"  • {insight}")
            
            print(f"\nRecommendations:")
            for rec in result.recommendations:
                print(f"  • {rec}")
            
        except Exception as e:
            print(f"Error in test: {e}")
    
    # Run test
    asyncio.run(test_sentiment_analysis())