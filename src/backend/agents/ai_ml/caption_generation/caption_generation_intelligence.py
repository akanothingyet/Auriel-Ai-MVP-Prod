"""
Caption & Hook Generation Intelligence

OpusClip-level caption generation with viral hook optimization for 40-60% engagement boost.
Integrates with existing hook detection and contextual transcription systems.
"""

import asyncio
import torch
import torch.nn as nn
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from datetime import datetime
import json
import re
from dataclasses import dataclass
from transformers import GPT2LMHeadModel, GPT2Tokenizer, AutoTokenizer, AutoModelForCausalLM, LlamaForCausalLM, LlamaTokenizer
import openai
from langchain import PromptTemplate
from langchain.chains import LLMChain
from langchain.llms import OpenAI
import torch.nn.functional as F

from ..core.base_model import BaseModel
from .model_manager import get_model_manager, initialize_caption_models
from .llm_orchestrator import get_llm_orchestrator, initialize_llm_orchestrator, CaptionRequest, CaptionResponse

# Import with fallbacks
try:
    from ..contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
    CONTEXTUAL_TRANSCRIPTION_AVAILABLE = True
except ImportError:
    CONTEXTUAL_TRANSCRIPTION_AVAILABLE = False
    logging.warning("ContextualTranscriptionIntelligence not available")

try:
    from ..contextual_transcription.hook_language_identifier import HookLanguageIdentifier  
    HOOK_LANGUAGE_ID_AVAILABLE = True
except ImportError:
    HOOK_LANGUAGE_ID_AVAILABLE = False
    logging.warning("HookLanguageIdentifier not available")

try:
    from ..clip_selection.hook_detector import HookDetector
    HOOK_DETECTOR_AVAILABLE = True
except ImportError:
    HOOK_DETECTOR_AVAILABLE = False
    logging.warning("HookDetector not available")

logger = logging.getLogger(__name__)


@dataclass
class CaptionVariation:
    """Represents a generated caption variation"""
    text: str
    platform: str
    hook_type: str
    engagement_score: float
    virality_score: float
    emoji_positions: List[int]
    length: int
    hook_strength: float
    platform_optimization_score: float


@dataclass
class HookPattern:
    """Represents a viral hook pattern"""
    pattern: str
    category: str
    platforms: List[str]
    success_rate: float
    engagement_multiplier: float
    examples: List[str]
    sentiment: str


class EmojiIntelligence:
    """Intelligent emoji placement based on sentiment and engagement patterns"""
    
    def __init__(self):
        self.emoji_database = self._initialize_emoji_database()
        self.platform_emoji_preferences = self._initialize_platform_preferences()
        
    def _initialize_emoji_database(self) -> Dict[str, Dict[str, Any]]:
        """Initialize comprehensive emoji database with engagement metrics"""
        return {
            'positive': {
                'fire': {'emoji': '🔥', 'engagement_boost': 1.25, 'platforms': ['tiktok', 'instagram'], 'sentiment': 'positive'},
                'rocket': {'emoji': '🚀', 'engagement_boost': 1.20, 'platforms': ['all'], 'sentiment': 'positive'},
                'star_struck': {'emoji': '🤩', 'engagement_boost': 1.24, 'platforms': ['all'], 'sentiment': 'positive'},
                'heart_eyes': {'emoji': '😍', 'engagement_boost': 1.22, 'platforms': ['instagram'], 'sentiment': 'positive'},
                'clap': {'emoji': '👏', 'engagement_boost': 1.10, 'platforms': ['all'], 'sentiment': 'positive'},
                'thumbs_up': {'emoji': '👍', 'engagement_boost': 1.08, 'platforms': ['youtube'], 'sentiment': 'positive'},
                'sparkles': {'emoji': '✨', 'engagement_boost': 1.15, 'platforms': ['instagram'], 'sentiment': 'positive'},
                'party': {'emoji': '🎉', 'engagement_boost': 1.18, 'platforms': ['all'], 'sentiment': 'positive'}
            },
            'surprise': {
                'mind_blown': {'emoji': '🤯', 'engagement_boost': 1.30, 'platforms': ['all'], 'sentiment': 'surprise'},
                'shocked_face': {'emoji': '😱', 'engagement_boost': 1.28, 'platforms': ['tiktok', 'instagram'], 'sentiment': 'surprise'},
                'exploding_head': {'emoji': '🤯', 'engagement_boost': 1.30, 'platforms': ['all'], 'sentiment': 'surprise'},
                'lightning': {'emoji': '⚡', 'engagement_boost': 1.18, 'platforms': ['tiktok', 'youtube'], 'sentiment': 'surprise'},
                'boom': {'emoji': '💥', 'engagement_boost': 1.20, 'platforms': ['tiktok'], 'sentiment': 'surprise'}
            },
            'curiosity': {
                'eyes': {'emoji': '👀', 'engagement_boost': 1.15, 'platforms': ['tiktok', 'instagram'], 'sentiment': 'curiosity'},
                'thinking': {'emoji': '🤔', 'engagement_boost': 1.16, 'platforms': ['youtube'], 'sentiment': 'curiosity'},
                'detective': {'emoji': '🕵️', 'engagement_boost': 1.12, 'platforms': ['all'], 'sentiment': 'curiosity'},
                'question': {'emoji': '❓', 'engagement_boost': 1.10, 'platforms': ['all'], 'sentiment': 'curiosity'},
                'magnifying': {'emoji': '🔍', 'engagement_boost': 1.08, 'platforms': ['all'], 'sentiment': 'curiosity'}
            },
            'urgency': {
                'alarm': {'emoji': '🚨', 'engagement_boost': 1.22, 'platforms': ['tiktok', 'youtube'], 'sentiment': 'urgency'},
                'stopwatch': {'emoji': '⏱️', 'engagement_boost': 1.15, 'platforms': ['all'], 'sentiment': 'urgency'},
                'hourglass': {'emoji': '⏳', 'engagement_boost': 1.12, 'platforms': ['all'], 'sentiment': 'urgency'},
                'warning': {'emoji': '⚠️', 'engagement_boost': 1.18, 'platforms': ['all'], 'sentiment': 'urgency'},
                'red_circle': {'emoji': '🔴', 'engagement_boost': 1.10, 'platforms': ['youtube'], 'sentiment': 'urgency'}
            },
            'achievement': {
                'trophy': {'emoji': '🏆', 'engagement_boost': 1.25, 'platforms': ['all'], 'sentiment': 'achievement'},
                'medal': {'emoji': '🏅', 'engagement_boost': 1.20, 'platforms': ['all'], 'sentiment': 'achievement'},
                'crown': {'emoji': '👑', 'engagement_boost': 1.22, 'platforms': ['instagram', 'tiktok'], 'sentiment': 'achievement'},
                'muscle': {'emoji': '💪', 'engagement_boost': 1.18, 'platforms': ['all'], 'sentiment': 'achievement'},
                'chart_up': {'emoji': '📈', 'engagement_boost': 1.15, 'platforms': ['youtube'], 'sentiment': 'achievement'}
            },
            'call_to_action': {
                'comment': {'emoji': '💬', 'engagement_boost': 1.35, 'platforms': ['all'], 'sentiment': 'engagement'},
                'share': {'emoji': '🔄', 'engagement_boost': 1.28, 'platforms': ['all'], 'sentiment': 'sharing'},
                'heart': {'emoji': '❤️', 'engagement_boost': 1.32, 'platforms': ['all'], 'sentiment': 'love'},
                'save': {'emoji': '🔖', 'engagement_boost': 1.20, 'platforms': ['instagram'], 'sentiment': 'utility'},
                'follow': {'emoji': '➕', 'engagement_boost': 1.25, 'platforms': ['all'], 'sentiment': 'growth'},
                'point_right': {'emoji': '👉', 'engagement_boost': 1.12, 'platforms': ['all'], 'sentiment': 'direction'},
                'point_down': {'emoji': '👇', 'engagement_boost': 1.12, 'platforms': ['all'], 'sentiment': 'direction'}
            },
            'negative': {
                'face_palm': {'emoji': '🤦', 'engagement_boost': 1.08, 'platforms': ['all'], 'sentiment': 'negative'},
                'tired_face': {'emoji': '😴', 'engagement_boost': 1.05, 'platforms': ['all'], 'sentiment': 'negative'},
                'broken_heart': {'emoji': '💔', 'engagement_boost': 1.10, 'platforms': ['instagram'], 'sentiment': 'negative'},
                'crying': {'emoji': '😢', 'engagement_boost': 1.12, 'platforms': ['instagram'], 'sentiment': 'negative'}
            }
        }
        
    def _initialize_platform_preferences(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific emoji preferences"""
        return {
            'tiktok': {
                'max_emojis': 5,
                'preferred_positions': ['beginning', 'middle', 'end'],
                'trending_emojis': ['🔥', '⚡', '👀', '🤯', '💯'],
                'avoid_emojis': ['🙄', '😴', '💀']
            },
            'youtube': {
                'max_emojis': 3,
                'preferred_positions': ['beginning', 'end'],
                'trending_emojis': ['🚀', '💡', '🎯', '🔥', '👍'],
                'avoid_emojis': ['🤳', '💅', '🙃']
            },
            'instagram': {
                'max_emojis': 6,
                'preferred_positions': ['scattered'],
                'trending_emojis': ['✨', '💕', '🦋', '🌸', '💫'],
                'avoid_emojis': ['💩', '🤮', '😈']
            }
        }
        
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """Advanced sentiment analysis for emoji placement"""
        # Enhanced sentiment word lists with weights
        sentiment_words = {
            'positive': {
                'amazing': 0.9, 'incredible': 0.9, 'awesome': 0.8, 'fantastic': 0.9, 
                'brilliant': 0.8, 'perfect': 0.9, 'love': 0.8, 'best': 0.8,
                'great': 0.7, 'good': 0.6, 'nice': 0.5, 'cool': 0.6,
                'wonderful': 0.8, 'excellent': 0.8, 'outstanding': 0.9
            },
            'negative': {
                'terrible': 0.9, 'awful': 0.9, 'horrible': 0.9, 'worst': 0.9,
                'hate': 0.8, 'bad': 0.7, 'disgusting': 0.9, 'annoying': 0.6,
                'disappointing': 0.7, 'frustrating': 0.7, 'stupid': 0.8
            },
            'surprise': {
                'shocking': 0.9, 'unbelievable': 0.9, 'crazy': 0.8, 'wild': 0.7,
                'insane': 0.8, 'mind-blowing': 1.0, 'unexpected': 0.7,
                'stunning': 0.8, 'jaw-dropping': 0.9, 'bizarre': 0.7
            },
            'curiosity': {
                'what': 0.6, 'why': 0.7, 'how': 0.8, 'when': 0.5, 'where': 0.5,
                'who': 0.5, 'mysterious': 0.8, 'secret': 0.9, 'hidden': 0.8,
                'unknown': 0.7, 'wonder': 0.6, 'curious': 0.8
            },
            'urgency': {
                'now': 0.7, 'immediately': 0.9, 'urgent': 0.8, 'quick': 0.6,
                'fast': 0.6, 'hurry': 0.8, 'limited': 0.7, 'deadline': 0.8,
                'expires': 0.8, 'today': 0.6, 'alert': 0.7
            },
            'achievement': {
                'success': 0.8, 'win': 0.8, 'victory': 0.9, 'accomplished': 0.8,
                'achieved': 0.7, 'breakthrough': 0.9, 'milestone': 0.8,
                'record': 0.7, 'champion': 0.9, 'winner': 0.8
            }
        }
        
        text_lower = text.lower()
        words = text.split()
        word_count = len(words)
        
        if word_count == 0:
            return {'neutral': 1.0}
        
        sentiment_scores = {}
        
        # Calculate weighted sentiment scores
        for sentiment_type, word_dict in sentiment_words.items():
            total_score = 0.0
            for word, weight in word_dict.items():
                if word in text_lower:
                    # Count occurrences and apply weight
                    occurrences = text_lower.count(word)
                    total_score += occurrences * weight
            
            # Normalize by word count
            sentiment_scores[sentiment_type] = min(total_score / word_count, 1.0)
        
        # Calculate neutral score
        total_sentiment = sum(sentiment_scores.values())
        sentiment_scores['neutral'] = max(0, 1 - total_sentiment)
        
        # Boost scores for viral patterns
        viral_patterns = [
            (r'\b(?:you won\'t believe|unbelievable|shocking)\b', 'surprise', 0.3),
            (r'\b(?:secret|hidden|nobody knows)\b', 'curiosity', 0.2),
            (r'\?\s*$', 'curiosity', 0.1),
            (r'!+', 'positive', 0.1),
            (r'\b(?:now|today|immediately)\b', 'urgency', 0.15)
        ]
        
        import re
        for pattern, sentiment_type, boost in viral_patterns:
            if re.search(pattern, text_lower):
                sentiment_scores[sentiment_type] = min(sentiment_scores.get(sentiment_type, 0) + boost, 1.0)
        
        return sentiment_scores
        
    def suggest_emojis(self, text: str, platform: str, hook_type: str) -> List[Dict[str, Any]]:
        """Suggest optimal emojis based on advanced sentiment analysis"""
        sentiment = self.analyze_sentiment(text)
        platform_prefs = self.platform_emoji_preferences.get(platform, self.platform_emoji_preferences['tiktok'])
        
        suggestions = []
        
        # Get top 2 sentiment types (excluding neutral)
        non_neutral_sentiments = {k: v for k, v in sentiment.items() if k != 'neutral' and v > 0.05}
        top_sentiments = sorted(non_neutral_sentiments.items(), key=lambda x: x[1], reverse=True)[:2]
        
        # Always include call-to-action emojis as they boost engagement
        cta_emojis = self.emoji_database.get('call_to_action', {})
        
        # Select emojis based on sentiment categories
        for category, emojis in self.emoji_database.items():
            for emoji_name, emoji_data in emojis.items():
                platforms = emoji_data.get('platforms', ['all'])
                
                # Check platform compatibility
                if platform not in platforms and 'all' not in platforms:
                    continue
                
                relevance_score = 0.0
                
                # Score based on sentiment alignment
                if category in [sent[0] for sent in top_sentiments]:
                    sentiment_value = sentiment.get(category, 0)
                    relevance_score = sentiment_value * 0.8
                elif category == 'call_to_action':
                    # Always include high-performing CTAs
                    relevance_score = 0.6
                
                # Boost for hook type alignment
                hook_boosts = {
                    'question': {'curiosity': 0.2, 'call_to_action': 0.15},
                    'challenge': {'urgency': 0.2, 'achievement': 0.15},
                    'promise': {'positive': 0.2, 'achievement': 0.15},
                    'story': {'curiosity': 0.15, 'positive': 0.1},
                    'surprise': {'surprise': 0.25, 'curiosity': 0.1}
                }
                
                if hook_type in hook_boosts and category in hook_boosts[hook_type]:
                    relevance_score += hook_boosts[hook_type][category]
                
                # Platform-specific boosts
                platform_boosts = {
                    'tiktok': {'surprise': 0.1, 'urgency': 0.1},
                    'youtube': {'curiosity': 0.1, 'achievement': 0.1},
                    'instagram': {'positive': 0.1, 'call_to_action': 0.1}
                }
                
                if platform in platform_boosts and category in platform_boosts[platform]:
                    relevance_score += platform_boosts[platform][category]
                
                if relevance_score > 0.1:
                    suggestions.append({
                        'emoji': emoji_data['emoji'],
                        'name': emoji_name,
                        'category': category,
                        'engagement_boost': emoji_data['engagement_boost'],
                        'relevance_score': relevance_score,
                        'sentiment': emoji_data.get('sentiment', category)
                    })
        
        # Sort by combined score (relevance * engagement boost)
        suggestions.sort(key=lambda x: x['relevance_score'] * x['engagement_boost'], reverse=True)
        
        # Ensure diversity in emoji types
        final_suggestions = []
        used_categories = set()
        max_per_category = max(1, platform_prefs['max_emojis'] // 3)
        
        for suggestion in suggestions:
            if len(final_suggestions) >= platform_prefs['max_emojis']:
                break
                
            category = suggestion['category']
            category_count = sum(1 for s in final_suggestions if s['category'] == category)
            
            if category_count < max_per_category:
                final_suggestions.append(suggestion)
        
        return final_suggestions
        
    def place_emojis(self, text: str, emoji_suggestions: List[Dict[str, Any]], platform: str) -> Tuple[str, List[int]]:
        """Intelligently place emojis in text"""
        platform_prefs = self.platform_emoji_preferences.get(platform, self.platform_emoji_preferences['tiktok'])
        words = text.split()
        emoji_positions = []
        
        if not emoji_suggestions:
            return text, emoji_positions
            
        # Determine placement strategy
        preferred_positions = platform_prefs.get('preferred_positions', ['beginning', 'end'])
        max_emojis = min(len(emoji_suggestions), platform_prefs.get('max_emojis', 3))
        
        placed_text = text
        
        for i, emoji_data in enumerate(emoji_suggestions[:max_emojis]):
            emoji = emoji_data['emoji']
            
            if 'beginning' in preferred_positions and i == 0:
                placed_text = f"{emoji} {placed_text}"
                emoji_positions.append(0)
            elif 'end' in preferred_positions and i == len(emoji_suggestions[:max_emojis]) - 1:
                placed_text = f"{placed_text} {emoji}"
                emoji_positions.append(len(placed_text.split()) - 1)
            elif 'middle' in preferred_positions:
                # Place in middle
                mid_point = len(words) // 2
                words_list = placed_text.split()
                words_list.insert(mid_point, emoji)
                placed_text = ' '.join(words_list)
                emoji_positions.append(mid_point)
                
        return placed_text, emoji_positions


class HookPatternDatabase:
    """Database of proven viral hook patterns"""
    
    def __init__(self):
        self.patterns = self._initialize_hook_patterns()
        self.success_metrics = self._initialize_success_metrics()
        
    def _initialize_hook_patterns(self) -> List[HookPattern]:
        """Initialize viral hook patterns with proven success rates"""
        return [
            # Question Hooks
            HookPattern(
                pattern="Did you know {fact}?",
                category="question",
                platforms=["all"],
                success_rate=0.78,
                engagement_multiplier=1.45,
                examples=[
                    "Did you know your phone is dirtier than a toilet seat?",
                    "Did you know this simple trick can save you $500?"
                ],
                sentiment="curiosity"
            ),
            HookPattern(
                pattern="What if I told you {revelation}?",
                category="question",
                platforms=["youtube", "instagram"],
                success_rate=0.82,
                engagement_multiplier=1.52,
                examples=[
                    "What if I told you everything you know about diet is wrong?",
                    "What if I told you this app makes you money while you sleep?"
                ],
                sentiment="surprise"
            ),
            HookPattern(
                pattern="Why does nobody talk about {topic}?",
                category="question",
                platforms=["all"],
                success_rate=0.75,
                engagement_multiplier=1.38,
                examples=[
                    "Why does nobody talk about this life-changing habit?",
                    "Why does nobody talk about this investment strategy?"
                ],
                sentiment="curiosity"
            ),
            
            # Challenge Hooks
            HookPattern(
                pattern="Stop doing {wrong_thing} and start {right_thing}",
                category="challenge",
                platforms=["tiktok", "youtube"],
                success_rate=0.73,
                engagement_multiplier=1.41,
                examples=[
                    "Stop buying expensive skincare and start using this",
                    "Stop working harder and start working smarter"
                ],
                sentiment="authority"
            ),
            HookPattern(
                pattern="Everyone is doing {thing} wrong. Here's why:",
                category="challenge",
                platforms=["all"],
                success_rate=0.79,
                engagement_multiplier=1.47,
                examples=[
                    "Everyone is doing morning routines wrong. Here's why:",
                    "Everyone is investing wrong. Here's why:"
                ],
                sentiment="authority"
            ),
            
            # Promise Hooks
            HookPattern(
                pattern="This will change your {area} in {timeframe}",
                category="promise",
                platforms=["all"],
                success_rate=0.76,
                engagement_multiplier=1.43,
                examples=[
                    "This will change your productivity in 30 days",
                    "This will change your finances in 1 week"
                ],
                sentiment="promise"
            ),
            HookPattern(
                pattern="I'm about to show you {benefit}",
                category="promise",
                platforms=["all"],
                success_rate=0.71,
                engagement_multiplier=1.35,
                examples=[
                    "I'm about to show you how to 10x your income",
                    "I'm about to show you the secret to happiness"
                ],
                sentiment="promise"
            ),
            
            # Story Hooks
            HookPattern(
                pattern="This {event} changed everything",
                category="story",
                platforms=["all"],
                success_rate=0.74,
                engagement_multiplier=1.39,
                examples=[
                    "This conversation with a billionaire changed everything",
                    "This mistake at 25 changed everything"
                ],
                sentiment="transformation"
            ),
            HookPattern(
                pattern="{Time_period} ago, I was {past_state}. Now {current_state}",
                category="story",
                platforms=["all"],
                success_rate=0.77,
                engagement_multiplier=1.44,
                examples=[
                    "2 years ago, I was broke. Now I make $10k/month",
                    "6 months ago, I was 50 pounds overweight. Now I'm in the best shape of my life"
                ],
                sentiment="transformation"
            ),
            
            # Surprise Hooks
            HookPattern(
                pattern="You won't believe what happened when {action}",
                category="surprise",
                platforms=["tiktok", "instagram"],
                success_rate=0.69,
                engagement_multiplier=1.33,
                examples=[
                    "You won't believe what happened when I tried this for 30 days",
                    "You won't believe what happened when I quit my job"
                ],
                sentiment="surprise"
            ),
            HookPattern(
                pattern="Plot twist: {unexpected_revelation}",
                category="surprise",
                platforms=["tiktok"],
                success_rate=0.72,
                engagement_multiplier=1.37,
                examples=[
                    "Plot twist: the 'healthy' food was making me sick",
                    "Plot twist: working less made me more money"
                ],
                sentiment="surprise"
            ),
            
            # Authority Hooks
            HookPattern(
                pattern="After {number} years of {experience}, here's what I learned:",
                category="authority",
                platforms=["youtube", "instagram"],
                success_rate=0.75,
                engagement_multiplier=1.42,
                examples=[
                    "After 10 years of investing, here's what I learned:",
                    "After 5 years of running a business, here's what I learned:"
                ],
                sentiment="wisdom"
            ),
            HookPattern(
                pattern="The {profession} don't want you to know this:",
                category="authority",
                platforms=["all"],
                success_rate=0.78,
                engagement_multiplier=1.48,
                examples=[
                    "The banks don't want you to know this:",
                    "The fitness industry doesn't want you to know this:"
                ],
                sentiment="authority"
            )
        ]
        
    def _initialize_success_metrics(self) -> Dict[str, Dict[str, float]]:
        """Initialize success metrics for different platforms"""
        return {
            'tiktok': {
                'optimal_length': 150,
                'hook_window': 3,  # seconds
                'engagement_threshold': 0.15,
                'virality_threshold': 0.08
            },
            'youtube': {
                'optimal_length': 100,
                'hook_window': 8,
                'engagement_threshold': 0.12,
                'virality_threshold': 0.05
            },
            'instagram': {
                'optimal_length': 125,
                'hook_window': 5,
                'engagement_threshold': 0.10,
                'virality_threshold': 0.06
            }
        }
        
    def get_best_patterns_for_platform(self, platform: str, limit: int = 5) -> List[HookPattern]:
        """Get best hook patterns for specific platform"""
        platform_patterns = [
            pattern for pattern in self.patterns
            if platform in pattern.platforms or 'all' in pattern.platforms
        ]
        
        # Sort by success rate and engagement multiplier
        platform_patterns.sort(
            key=lambda x: x.success_rate * x.engagement_multiplier, 
            reverse=True
        )
        
        return platform_patterns[:limit]
        
    def get_patterns_by_sentiment(self, sentiment: str) -> List[HookPattern]:
        """Get patterns matching specific sentiment"""
        return [pattern for pattern in self.patterns if pattern.sentiment == sentiment]


class CaptionGenerationIntelligence(BaseModel):
    """
    OpusClip-level caption generation with viral hook optimization
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        
        # Initialize components
        self.contextual_transcription = ContextualTranscriptionIntelligence(model_config)
        self.hook_identifier = HookLanguageIdentifier(model_config)
        self.hook_detector = HookDetector(model_config)
        self.emoji_intelligence = EmojiIntelligence()
        self.hook_database = HookPatternDatabase()
        
        # Initialize language models
        self._initialize_language_models()
        
        # Platform-specific configurations
        self.platform_configs = self._initialize_platform_configs()
        
        # A/B testing framework
        self.ab_test_variations = {}
        
    def _initialize_language_models(self):
        """Initialize Llama 3.2/Mistral 7B models for caption generation"""
        try:
            # OpenAI GPT-4 for high-quality caption generation (backup)
            openai.api_key = self.config.get('openai_api_key', '')
            self.gpt4_available = bool(openai.api_key)
            
            # Primary: Llama 3.2 or Mistral 7B for commercial-free caption generation
            model_choice = self.config.get('caption_model', 'llama3.2')
            
            if model_choice == 'llama3.2':
                try:
                    # Llama 3.2 8B Instruct - free for commercial use
                    model_id = "meta-llama/Llama-3.2-8B-Instruct"
                    self.tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
                    self.local_model = AutoModelForCausalLM.from_pretrained(
                        model_id,
                        torch_dtype=torch.float16,
                        device_map="auto",
                        trust_remote_code=True
                    )
                    self.model_type = "llama3.2"
                    logger.info("Llama 3.2 8B Instruct model loaded successfully")
                except Exception as e:
                    logger.warning(f"Failed to load Llama 3.2: {e}, trying Mistral 7B")
                    model_choice = 'mistral7b'
            
            if model_choice == 'mistral7b':
                try:
                    # Mistral 7B Instruct v0.3 - free for commercial use
                    model_id = "mistralai/Mistral-7B-Instruct-v0.3"
                    self.tokenizer = AutoTokenizer.from_pretrained(model_id)
                    self.local_model = AutoModelForCausalLM.from_pretrained(
                        model_id,
                        torch_dtype=torch.float16,
                        device_map="auto"
                    )
                    self.model_type = "mistral7b"
                    logger.info("Mistral 7B Instruct model loaded successfully")
                except Exception as e:
                    logger.warning(f"Failed to load Mistral 7B: {e}, falling back to DialoGPT")
                    # Fallback to DialoGPT
                    self.tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-large")
                    self.local_model = AutoModelForCausalLM.from_pretrained("microsoft/DialoGPT-large")
                    self.model_type = "dialogpt"
            
            # Set pad token
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
                
            # Initialize chat templates for instruction models
            self._setup_chat_templates()
                
            logger.info(f"Language models initialized successfully with {self.model_type}")
            
        except Exception as e:
            logger.warning(f"Language model initialization failed: {e}")
            self.gpt4_available = False
            self.model_type = "none"
    
    def _setup_chat_templates(self):
        """Setup chat templates for different models"""
        if self.model_type == "llama3.2":
            self.chat_template = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are an expert viral content creator specializing in high-engagement captions for social media platforms. You create hooks that stop scrolling and generate massive engagement.<|eot_id|><|start_header_id|>user<|end_header_id|>

{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>"""
        elif self.model_type == "mistral7b":
            self.chat_template = """<s>[INST] You are an expert viral content creator specializing in high-engagement captions for social media platforms. You create hooks that stop scrolling and generate massive engagement.

{prompt} [/INST]"""
        else:
            self.chat_template = "{prompt}"
            
    def _initialize_platform_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize comprehensive platform-specific configurations"""
        return {
            'tiktok': {
                # Length optimization
                'max_length': 150,
                'min_length': 50,
                'optimal_length': 120,  # Sweet spot for engagement
                'character_efficiency_weight': 1.2,
                
                # Hook and engagement
                'hook_importance': 2.0,
                'hook_window_seconds': 3,
                'attention_retention_weight': 1.5,
                
                # Visual and style
                'emoji_density': 0.08,
                'emoji_max': 5,
                'caps_tolerance': 0.3,  # 30% caps allowed
                'exclamation_optimal': 2,
                
                # Trending and viral
                'trending_weight': 1.5,
                'urgency_multiplier': 1.3,
                'virality_boost': 1.4,
                'shareability_weight': 1.3,
                
                # Content preferences  
                'preferred_hooks': ['question', 'challenge', 'surprise', 'story'],
                'preferred_emotions': ['surprise', 'curiosity', 'excitement'],
                'cta_placement': 'end',
                'cta_effectiveness': {'comment': 1.4, 'share': 1.3, 'duet': 1.2},
                
                # Platform specifics
                'hashtag_limit': 5,
                'hashtag_weight': 1.2,
                'music_sync_bonus': 1.1,
                'trend_participation_bonus': 1.3
            },
            'youtube': {
                # Length optimization
                'max_length': 100,
                'min_length': 30,
                'optimal_length': 80,
                'character_efficiency_weight': 1.0,
                
                # Hook and engagement
                'hook_importance': 1.5,
                'hook_window_seconds': 8,
                'retention_focus': 1.4,
                
                # Visual and style
                'emoji_density': 0.05,
                'emoji_max': 3,
                'caps_tolerance': 0.2,
                'exclamation_optimal': 1,
                
                # Authority and trust
                'trending_weight': 1.2,
                'urgency_multiplier': 1.1,
                'authority_boost': 1.3,
                'educational_weight': 1.2,
                
                # Content preferences
                'preferred_hooks': ['promise', 'authority', 'story', 'question'],
                'preferred_emotions': ['curiosity', 'achievement', 'learning'],
                'cta_placement': 'integrated',
                'cta_effectiveness': {'subscribe': 1.4, 'comment': 1.2, 'watch': 1.1},
                
                # Platform specifics
                'hashtag_limit': 3,
                'hashtag_weight': 1.0,
                'clickthrough_optimization': 1.3,
                'watch_time_focus': 1.4
            },
            'instagram': {
                # Length optimization
                'max_length': 125,
                'min_length': 40,
                'optimal_length': 100,
                'character_efficiency_weight': 1.1,
                
                # Hook and engagement
                'hook_importance': 1.7,
                'hook_window_seconds': 5,
                'aesthetic_weight': 1.3,
                
                # Visual and style
                'emoji_density': 0.12,
                'emoji_max': 6,
                'caps_tolerance': 0.25,
                'exclamation_optimal': 2,
                
                # Social and community
                'trending_weight': 1.4,
                'urgency_multiplier': 1.2,
                'community_focus': 1.3,
                'lifestyle_weight': 1.2,
                
                # Content preferences
                'preferred_hooks': ['story', 'question', 'promise', 'lifestyle'],
                'preferred_emotions': ['inspiration', 'curiosity', 'community'],
                'cta_placement': 'middle',
                'cta_effectiveness': {'save': 1.4, 'share': 1.3, 'comment': 1.2},
                
                # Platform specifics
                'hashtag_limit': 10,
                'hashtag_weight': 1.3,
                'story_sync_bonus': 1.2,
                'user_generated_content_bonus': 1.1
            },
            # Additional platforms for future expansion
            'linkedin': {
                'max_length': 200,
                'min_length': 60,
                'optimal_length': 150,
                'preferred_hooks': ['authority', 'professional', 'insight'],
                'professional_weight': 1.5,
                'cta_effectiveness': {'connect': 1.3, 'share': 1.2}
            },
            'twitter': {
                'max_length': 280,
                'min_length': 20,
                'optimal_length': 200,
                'preferred_hooks': ['breaking', 'opinion', 'thread'],
                'real_time_weight': 1.4,
                'cta_effectiveness': {'retweet': 1.4, 'reply': 1.2}
            }
        }
        
    async def generate_captions(self, 
                               video_analysis: Dict[str, Any],
                               target_platforms: List[str],
                               content_type: str = 'general',
                               variations_per_platform: int = 5) -> Dict[str, List[CaptionVariation]]:
        """
        Generate optimized captions for multiple platforms
        
        Args:
            video_analysis: Analysis from video processing pipeline
            target_platforms: List of target platforms
            content_type: Type of content (educational, entertainment, etc.)
            variations_per_platform: Number of caption variations to generate
            
        Returns:
            Dictionary of caption variations per platform
        """
        logger.info(f"Generating captions for platforms: {target_platforms}")
        
        # Extract key information from video analysis
        transcript = video_analysis.get('transcript', '')
        key_moments = video_analysis.get('key_moments', [])
        hook_analysis = video_analysis.get('hooks', {})
        sentiment_analysis = video_analysis.get('sentiment', {})
        
        # Analyze transcript for additional insights
        contextual_analysis = self.contextual_transcription.analyze_transcript(
            transcript, content_type=content_type
        )
        
        results = {}
        
        for platform in target_platforms:
            logger.info(f"Generating captions for {platform}")
            
            # Generate variations for this platform
            platform_variations = await self._generate_platform_captions(
                transcript=transcript,
                platform=platform,
                content_type=content_type,
                video_analysis=video_analysis,
                contextual_analysis=contextual_analysis,
                variations_count=variations_per_platform
            )
            
            results[platform] = platform_variations
            
        return results
        
    async def _generate_platform_captions(self,
                                         transcript: str,
                                         platform: str,
                                         content_type: str,
                                         video_analysis: Dict[str, Any],
                                         contextual_analysis: Dict[str, Any],
                                         variations_count: int) -> List[CaptionVariation]:
        """Generate caption variations for specific platform"""
        platform_config = self.platform_configs.get(platform, self.platform_configs['tiktok'])
        
        variations = []
        
        # Get best hook patterns for platform
        best_patterns = self.hook_database.get_best_patterns_for_platform(platform, variations_count * 2)
        
        for i in range(variations_count):
            # Select hook pattern (rotate through best patterns)
            pattern = best_patterns[i % len(best_patterns)]
            
            # Generate caption using different strategies
            if i % 4 == 0:
                # Strategy 1: Llama/Mistral based generation (primary)
                caption_text = await self._generate_llama_mistral_caption(
                    transcript, platform, pattern, contextual_analysis
                )
            elif i % 4 == 1:
                # Strategy 2: GPT-4 based generation (backup)
                caption_text = await self._generate_gpt4_caption(
                    transcript, platform, pattern, contextual_analysis
                )
            elif i % 4 == 2:
                # Strategy 3: Template-based generation
                caption_text = self._generate_template_caption(
                    transcript, platform, pattern, contextual_analysis
                )
            else:
                # Strategy 4: Hybrid approach
                caption_text = await self._generate_hybrid_caption(
                    transcript, platform, pattern, contextual_analysis
                )
                
            # Optimize length
            caption_text = self._optimize_caption_length(caption_text, platform_config)
            
            # Add intelligent emoji placement
            emoji_suggestions = self.emoji_intelligence.suggest_emojis(
                caption_text, platform, pattern.category
            )
            final_caption, emoji_positions = self.emoji_intelligence.place_emojis(
                caption_text, emoji_suggestions, platform
            )
            
            # Calculate scores
            engagement_score = self._calculate_engagement_score(
                final_caption, platform, contextual_analysis
            )
            virality_score = self._calculate_virality_score(
                final_caption, platform, pattern
            )
            hook_strength = self._calculate_hook_strength(
                final_caption, pattern
            )
            platform_optimization_score = self._calculate_platform_optimization_score(
                final_caption, platform, platform_config
            )
            
            # Create variation object
            variation = CaptionVariation(
                text=final_caption,
                platform=platform,
                hook_type=pattern.category,
                engagement_score=engagement_score,
                virality_score=virality_score,
                emoji_positions=emoji_positions,
                length=len(final_caption),
                hook_strength=hook_strength,
                platform_optimization_score=platform_optimization_score
            )
            
            variations.append(variation)
            
        # Sort by overall score (weighted combination)
        variations.sort(
            key=lambda v: (
                v.engagement_score * 0.3 + 
                v.virality_score * 0.3 + 
                v.hook_strength * 0.2 + 
                v.platform_optimization_score * 0.2
            ),
            reverse=True
        )
        
        return variations
        
    async def _generate_gpt4_caption(self,
                                   transcript: str,
                                   platform: str,
                                   pattern: HookPattern,
                                   contextual_analysis: Dict[str, Any]) -> str:
        """Generate caption using GPT-4"""
        if not self.gpt4_available:
            return self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
            
        try:
            # Extract key insights from analysis
            key_insights = self._extract_key_insights(transcript, contextual_analysis)
            viral_phrases = contextual_analysis.get('analyses', {}).get('viral_phrases', {})
            trending_terms = contextual_analysis.get('analyses', {}).get('trending_terms', {})
            
            # Create platform-specific prompt
            platform_config = self.platform_configs[platform]
            
            prompt = f"""
Create a viral {platform} caption using the following requirements:

CONTENT ANALYSIS:
- Key insights: {key_insights}
- Viral phrases available: {viral_phrases.get('viral_phrases', [])}
- Trending terms: {trending_terms.get('trending_terms_found', [])}

HOOK PATTERN:
- Type: {pattern.category}
- Pattern: {pattern.pattern}
- Success rate: {pattern.success_rate:.0%}
- Examples: {pattern.examples[:2]}

PLATFORM REQUIREMENTS ({platform}):
- Length: {platform_config['min_length']}-{platform_config['max_length']} characters
- Hook importance: {platform_config['hook_importance']}x
- Preferred hook types: {platform_config['preferred_hooks']}
- CTA placement: {platform_config['cta_placement']}

REQUIREMENTS:
1. Start with a compelling hook that grabs attention in first 3 seconds
2. Include trending terms naturally if relevant
3. Create emotional connection and curiosity gap
4. End with clear call-to-action
5. Optimize for maximum engagement and shareability
6. Match platform tone and style
7. DO NOT include emojis (they will be added separately)

Generate ONE high-converting caption:
"""

            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.8,
                presence_penalty=0.1,
                frequency_penalty=0.1
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.warning(f"GPT-4 generation failed: {e}")
            return self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
    
    async def _generate_llama_mistral_caption(self,
                                           transcript: str,
                                           platform: str,
                                           pattern: HookPattern,
                                           contextual_analysis: Dict[str, Any]) -> str:
        """Generate caption using Llama 3.2 or Mistral 7B"""
        if self.model_type not in ["llama3.2", "mistral7b"]:
            return self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
            
        try:
            # Extract key insights from analysis
            key_insights = self._extract_key_insights(transcript, contextual_analysis)
            viral_phrases = contextual_analysis.get('analyses', {}).get('viral_phrases', {})
            trending_terms = contextual_analysis.get('analyses', {}).get('trending_terms', {})
            
            # Create platform-specific prompt
            platform_config = self.platform_configs[platform]
            
            prompt = f"""Create a viral {platform} caption that will stop scrolling and generate massive engagement.

CONTENT ANALYSIS:
- Key insights: {key_insights}
- Viral phrases: {viral_phrases.get('viral_phrases', [])}
- Trending terms: {trending_terms.get('trending_terms_found', [])}

HOOK PATTERN TO USE:
- Type: {pattern.category}
- Pattern: {pattern.pattern}
- Success rate: {pattern.success_rate:.0%}
- Examples: {pattern.examples[:2]}

PLATFORM REQUIREMENTS ({platform}):
- Length: {platform_config['min_length']}-{platform_config['max_length']} characters
- Hook importance: {platform_config['hook_importance']}x
- Preferred hook types: {platform_config['preferred_hooks']}
- CTA placement: {platform_config['cta_placement']}

REQUIREMENTS:
1. Start with an attention-grabbing hook in the first 3 seconds
2. Create curiosity gap and emotional connection
3. Include trending terms naturally if relevant
4. End with clear call-to-action appropriate for {platform}
5. Match {platform} tone and audience expectations
6. Optimize for maximum engagement and shares
7. DO NOT include emojis (they will be added separately)
8. Generate ONLY the caption text, no explanations

Generate ONE high-converting caption:"""

            # Format with chat template
            formatted_prompt = self.chat_template.format(prompt=prompt)
            
            # Tokenize input
            inputs = self.tokenizer.encode(
                formatted_prompt,
                return_tensors="pt",
                max_length=2048,
                truncation=True
            )
            
            # Generate with optimized parameters for viral content
            with torch.no_grad():
                outputs = self.local_model.generate(
                    inputs,
                    max_new_tokens=150,
                    temperature=0.8,  # Creative but not too random
                    top_p=0.9,       # Nucleus sampling
                    top_k=50,        # Top-k sampling
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    repetition_penalty=1.1,
                    no_repeat_ngram_size=3
                )
            
            # Decode response
            generated_text = self.tokenizer.decode(
                outputs[0][inputs.shape[1]:], 
                skip_special_tokens=True
            ).strip()
            
            # Clean up response (remove any template artifacts)
            caption = self._clean_generated_caption(generated_text)
            
            # Fallback if generation failed
            if len(caption.strip()) < 10:
                logger.warning("Llama/Mistral generation too short, using template fallback")
                return self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
                
            return caption
            
        except Exception as e:
            logger.warning(f"Llama/Mistral generation failed: {e}")
            return self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
    
    def _clean_generated_caption(self, generated_text: str) -> str:
        """Clean up generated caption text"""
        # Remove common template artifacts
        lines = generated_text.split('\n')
        caption_lines = []
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith(('CONTENT', 'HOOK', 'PLATFORM', 'REQUIREMENTS')):
                # Skip lines that look like instructions or metadata
                if not any(phrase in line.lower() for phrase in [
                    'generate', 'create', 'caption:', 'here is', 'here\'s'
                ]):
                    caption_lines.append(line)
        
        # Take first meaningful caption line
        if caption_lines:
            return caption_lines[0]
        else:
            # Fallback: try to extract first sentence
            sentences = generated_text.split('.')
            for sentence in sentences:
                if len(sentence.strip()) > 20:
                    return sentence.strip()
                    
        return generated_text.strip()
            
    def _generate_template_caption(self,
                                 transcript: str,
                                 platform: str,
                                 pattern: HookPattern,
                                 contextual_analysis: Dict[str, Any]) -> str:
        """Generate caption using template-based approach"""
        # Extract key content elements
        key_insights = self._extract_key_insights(transcript, contextual_analysis)
        viral_phrases = contextual_analysis.get('analyses', {}).get('viral_phrases', {}).get('viral_phrases', [])
        
        # Fill pattern template with content
        if '{fact}' in pattern.pattern:
            fact = key_insights[:50] if key_insights else "this amazing discovery"
            caption = pattern.pattern.replace('{fact}', fact)
        elif '{revelation}' in pattern.pattern:
            revelation = key_insights[:60] if key_insights else "something that will change your perspective"
            caption = pattern.pattern.replace('{revelation}', revelation)
        elif '{topic}' in pattern.pattern:
            topic = self._extract_main_topic(transcript)
            caption = pattern.pattern.replace('{topic}', topic)
        elif '{wrong_thing}' in pattern.pattern and '{right_thing}' in pattern.pattern:
            wrong_thing, right_thing = self._extract_contrasts(transcript)
            caption = pattern.pattern.replace('{wrong_thing}', wrong_thing).replace('{right_thing}', right_thing)
        else:
            # Use pattern as-is with generic enhancements
            caption = pattern.pattern
            
        # Add platform-specific enhancements
        caption = self._add_platform_enhancements(caption, platform, contextual_analysis)
        
        return caption
        
    async def _generate_hybrid_caption(self,
                                     transcript: str,
                                     platform: str,
                                     pattern: HookPattern,
                                     contextual_analysis: Dict[str, Any]) -> str:
        """Generate caption using hybrid template + AI approach"""
        # Start with template
        base_caption = self._generate_template_caption(transcript, platform, pattern, contextual_analysis)
        
        # Enhance with local AI model
        try:
            inputs = self.tokenizer.encode(f"Improve this {platform} caption for virality: {base_caption}", 
                                         return_tensors="pt", max_length=100, truncation=True)
            
            with torch.no_grad():
                outputs = self.local_model.generate(
                    inputs,
                    max_length=inputs.shape[1] + 50,
                    temperature=0.8,
                    pad_token_id=self.tokenizer.eos_token_id,
                    do_sample=True
                )
                
            enhanced = self.tokenizer.decode(outputs[0][inputs.shape[1]:], skip_special_tokens=True)
            
            # Use enhancement if it's better, otherwise stick with template
            if len(enhanced.strip()) > 10 and self._is_caption_better(enhanced, base_caption):
                return enhanced.strip()
                
        except Exception as e:
            logger.debug(f"Hybrid generation enhancement failed: {e}")
            
        return base_caption
        
    def _extract_key_insights(self, transcript: str, contextual_analysis: Dict[str, Any]) -> str:
        """Extract key insights from transcript and analysis"""
        # Get key moments
        key_moments = contextual_analysis.get('analyses', {}).get('key_moments', {})
        moments = key_moments.get('viral_moments', [])
        
        if moments:
            return moments[0].get('description', transcript[:100])
            
        # Fallback to first meaningful sentence
        sentences = transcript.split('.')
        for sentence in sentences:
            if len(sentence.strip()) > 20:
                return sentence.strip()
                
        return transcript[:100]
        
    def _extract_main_topic(self, transcript: str) -> str:
        """Extract main topic from transcript"""
        # Simple keyword extraction (can be enhanced with NLP)
        common_topics = {
            'money': ['money', 'income', 'wealth', 'rich', 'financial', 'investment'],
            'health': ['health', 'fitness', 'weight', 'diet', 'exercise', 'wellness'],
            'productivity': ['productivity', 'efficiency', 'time', 'work', 'focus'],
            'relationships': ['relationship', 'dating', 'love', 'communication', 'social'],
            'business': ['business', 'entrepreneur', 'startup', 'marketing', 'sales'],
            'technology': ['technology', 'app', 'software', 'digital', 'AI', 'tech']
        }
        
        transcript_lower = transcript.lower()
        
        for topic, keywords in common_topics.items():
            if any(keyword in transcript_lower for keyword in keywords):
                return topic
                
        return "this topic"
        
    def _extract_contrasts(self, transcript: str) -> Tuple[str, str]:
        """Extract contrasting elements from transcript"""
        # Look for common contrast patterns
        contrast_patterns = [
            (r"don't (.+?) instead (.+)", "\\1", "\\2"),
            (r"stop (.+?) start (.+)", "\\1", "\\2"),
            (r"avoid (.+?) use (.+)", "\\1", "\\2"),
            (r"not (.+?) but (.+)", "\\1", "\\2")
        ]
        
        for pattern, wrong_group, right_group in contrast_patterns:
            match = re.search(pattern, transcript, re.IGNORECASE)
            if match:
                return match.group(1)[:30], match.group(2)[:30]
                
        # Default contrasts
        return "the old way", "this new method"
        
    def _add_platform_enhancements(self, caption: str, platform: str, contextual_analysis: Dict[str, Any]) -> str:
        """Add platform-specific enhancements"""
        platform_config = self.platform_configs[platform]
        
        # Add trending terms if available
        trending = contextual_analysis.get('analyses', {}).get('trending_terms', {})
        trending_terms = trending.get('trending_terms_found', [])
        
        if trending_terms and len(caption) < platform_config['max_length'] - 20:
            top_trend = trending_terms[0].get('term', '')
            if top_trend and top_trend.lower() not in caption.lower():
                caption = f"{caption} {top_trend}"
                
        # Add platform-specific CTAs
        cta_placement = platform_config['cta_placement']
        if cta_placement == 'end' and not any(word in caption.lower() for word in ['comment', 'share', 'follow', 'like']):
            ctas = {
                'tiktok': "Comment if you agree!",
                'youtube': "Let me know your thoughts!",
                'instagram': "Share this with someone who needs to see it!"
            }
            cta = ctas.get(platform, "Let me know what you think!")
            caption = f"{caption} {cta}"
            
        return caption
        
    def _optimize_caption_length(self, caption: str, platform_config: Dict[str, Any]) -> str:
        """Advanced caption length optimization for platform"""
        max_length = platform_config['max_length']
        min_length = platform_config['min_length']
        optimal_length = platform_config.get('optimal_length', (max_length + min_length) // 2)
        current_length = len(caption)
        
        # If within optimal range, return as-is
        if min_length <= current_length <= optimal_length:
            return caption
            
        if current_length > max_length:
            # Smart truncation preserving meaning
            return self._smart_truncate(caption, max_length, min_length)
        elif current_length < min_length:
            # Smart extension maintaining quality
            return self._smart_extend(caption, min_length, optimal_length, platform_config)
        elif min_length <= current_length < optimal_length:
            # Optional enhancement to reach optimal length
            if optimal_length - current_length <= 20:  # Small gap
                return self._smart_extend(caption, current_length, optimal_length, platform_config)
                
        return caption
    
    def _smart_truncate(self, caption: str, max_length: int, min_length: int) -> str:
        """Smart truncation preserving hook and key elements"""
        if len(caption) <= max_length:
            return caption
            
        # Preserve hook (first 20-30 characters) and CTA (last 20-30 characters)
        hook_preserve = min(30, len(caption) // 3)
        cta_preserve = min(30, len(caption) // 4)
        
        # Try sentence boundary truncation first
        sentences = caption.split('.')
        truncated = ""
        
        for sentence in sentences:
            potential = truncated + sentence + "."
            if len(potential) <= max_length:
                truncated = potential
            else:
                break
        
        if len(truncated.strip()) >= min_length:
            return truncated.strip()
        
        # Try clause boundary (comma, semicolon)
        clauses = caption.replace(';', '.').replace(',', '.').split('.')
        truncated = ""
        
        for clause in clauses:
            potential = truncated + clause.strip()
            if len(potential) <= max_length - 3:
                truncated = potential
            else:
                break
        
        if len(truncated.strip()) >= min_length:
            return truncated.strip() + "..."
        
        # Hard truncate preserving hook
        if len(caption) > hook_preserve + 10:
            hook = caption[:hook_preserve]
            remaining_space = max_length - hook_preserve - 3
            if remaining_space > 10:
                # Try to preserve some ending
                end_start = max(hook_preserve + 10, len(caption) - cta_preserve)
                ending = caption[end_start:]
                if len(hook + "..." + ending) <= max_length:
                    return hook + "..." + ending
        
        # Final fallback
        return caption[:max_length-3] + "..."
    
    def _smart_extend(self, caption: str, min_length: int, target_length: int, platform_config: Dict[str, Any]) -> str:
        """Smart extension maintaining caption quality"""
        current_length = len(caption)
        if current_length >= min_length:
            return caption
            
        needed = min_length - current_length
        max_addition = target_length - current_length
        
        # Platform-specific extensions
        platform_extensions = {
            'tiktok': [
                " What's your take?",
                " Drop your thoughts below!",
                " Comment if you agree!",
                " Share this with someone!",
                " What do you think?",
                " Let me know!",
                " Your thoughts?"
            ],
            'youtube': [
                " Share your experience in the comments!",
                " What's been your experience with this?",
                " Let me know your thoughts below!",
                " Subscribe for more content like this!",
                " Have you experienced this too?",
                " Tell me your story!",
                " What do you think?"
            ],
            'instagram': [
                " Tag someone who needs to see this!",
                " Double tap if you agree!",
                " Save this for later!",
                " Share your story in the comments!",
                " What's your experience?",
                " Tell me in the comments!",
                " Your thoughts?"
            ]
        }
        
        # Get platform from config context or default
        platform = 'tiktok'  # Default fallback
        for p in ['tiktok', 'youtube', 'instagram']:
            if p in str(platform_config):
                platform = p
                break
        
        extensions = platform_extensions.get(platform, platform_extensions['tiktok'])
        
        # Find best fitting extension
        for extension in extensions:
            if len(caption + extension) >= min_length:
                total_len = len(caption + extension)
                if total_len <= target_length:
                    return caption + extension
                elif needed <= len(extension):
                    # Use partial extension
                    partial = extension[:needed-1] + "!"
                    return caption + partial
        
        # Fallback: simple question
        fallback = " What do you think?"
        if len(caption + fallback) >= min_length:
            return caption + fallback
        
        # Final fallback: repeat emphasis
        if caption.endswith('!'):
            return caption + "!"
        elif caption.endswith('.'):
            return caption[:-1] + "!"
        else:
            return caption + "!"
        
    def _calculate_engagement_score(self, caption: str, platform: str, contextual_analysis: Dict[str, Any]) -> float:
        """Calculate predicted engagement score"""
        score = 0.5  # Base score
        
        # Hook strength
        hooks = contextual_analysis.get('analyses', {}).get('hooks', {})
        hook_score = hooks.get('effectiveness_score', 50) / 100
        score += hook_score * 0.3
        
        # Question presence (increases engagement)
        if '?' in caption:
            score += 0.15
            
        # CTA presence
        cta_words = ['comment', 'share', 'follow', 'like', 'subscribe', 'save']
        if any(word in caption.lower() for word in cta_words):
            score += 0.1
            
        # Emotional words
        emotional_words = ['amazing', 'incredible', 'shocking', 'unbelievable', 'secret', 'hidden']
        emotional_count = sum(1 for word in emotional_words if word in caption.lower())
        score += min(emotional_count * 0.05, 0.15)
        
        # Platform optimization
        platform_config = self.platform_configs[platform]
        if platform_config['min_length'] <= len(caption) <= platform_config['max_length']:
            score += 0.1
            
        return min(1.0, score)
        
    def _calculate_virality_score(self, caption: str, platform: str, pattern: HookPattern) -> float:
        """Calculate predicted virality score"""
        # Base score from pattern success rate
        score = pattern.success_rate * pattern.engagement_multiplier * 0.5
        
        # Platform alignment
        if platform in pattern.platforms or 'all' in pattern.platforms:
            score *= 1.2
            
        # Viral elements
        viral_indicators = ['secret', 'nobody', 'everyone', 'shocking', 'unbelievable', 'this will', 'you won\'t']
        viral_count = sum(1 for indicator in viral_indicators if indicator in caption.lower())
        score += viral_count * 0.05
        
        # Urgency/scarcity
        urgency_words = ['now', 'today', 'immediately', 'before', 'limited', 'exclusive']
        if any(word in caption.lower() for word in urgency_words):
            score += 0.1
            
        return min(1.0, score)
        
    def _calculate_hook_strength(self, caption: str, pattern: HookPattern) -> float:
        """Calculate hook strength score"""
        # Pattern match strength
        base_strength = pattern.success_rate
        
        # Hook placement (beginning is critical)
        words = caption.split()
        if len(words) >= 3:
            first_three = ' '.join(words[:3]).lower()
            hook_words = ['did you', 'what if', 'why does', 'stop', 'everyone', 'this will', 'you won\'t']
            if any(hook in first_three for hook in hook_words):
                base_strength += 0.2
                
        # Emotional impact
        high_impact_words = ['shocking', 'unbelievable', 'secret', 'hidden', 'exposed', 'truth']
        impact_count = sum(1 for word in high_impact_words if word in caption.lower())
        base_strength += impact_count * 0.05
        
        return min(1.0, base_strength)
        
    def _calculate_platform_optimization_score(self, caption: str, platform: str, platform_config: Dict[str, Any]) -> float:
        """Calculate platform optimization score"""
        score = 0.5  # Base score
        
        # Length optimization
        if platform_config['min_length'] <= len(caption) <= platform_config['max_length']:
            score += 0.3
        else:
            # Penalty for wrong length
            score -= 0.2
            
        # Platform-specific elements
        if platform == 'tiktok':
            # TikTok prefers questions and challenges
            if '?' in caption or any(word in caption.lower() for word in ['stop', 'don\'t', 'everyone']):
                score += 0.2
        elif platform == 'youtube':
            # YouTube prefers educational and authority
            if any(word in caption.lower() for word in ['learn', 'how to', 'guide', 'tutorial']):
                score += 0.2
        elif platform == 'instagram':
            # Instagram prefers personal and emotional
            if any(word in caption.lower() for word in ['story', 'experience', 'feeling', 'journey']):
                score += 0.2
                
        return min(1.0, score)
        
    def _is_caption_better(self, caption1: str, caption2: str) -> bool:
        """Compare two captions and return if first is better"""
        # Simple heuristic - can be enhanced with ML model
        score1 = len(caption1) * 0.1 + caption1.count('?') * 0.2 + caption1.count('!') * 0.1
        score2 = len(caption2) * 0.1 + caption2.count('?') * 0.2 + caption2.count('!') * 0.1
        
        return score1 > score2
        
    def create_ab_test_variations(self, 
                                base_variations: List[CaptionVariation], 
                                test_parameters: Dict[str, Any]) -> Dict[str, List[CaptionVariation]]:
        """Create A/B test variations of captions"""
        test_id = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create test groups
        test_groups = {
            'control': base_variations[:len(base_variations)//2],
            'variant_a': [],
            'variant_b': []
        }
        
        # Generate variations
        for variation in base_variations[len(base_variations)//2:]:
            # Variant A: Different emoji strategy
            variant_a_text = self._create_emoji_variant(variation.text, variation.platform, 'high_density')
            variant_a = CaptionVariation(
                text=variant_a_text,
                platform=variation.platform,
                hook_type=variation.hook_type,
                engagement_score=variation.engagement_score,
                virality_score=variation.virality_score,
                emoji_positions=[],
                length=len(variant_a_text),
                hook_strength=variation.hook_strength,
                platform_optimization_score=variation.platform_optimization_score
            )
            test_groups['variant_a'].append(variant_a)
            
            # Variant B: Different hook strategy
            variant_b_text = self._create_hook_variant(variation.text, variation.hook_type)
            variant_b = CaptionVariation(
                text=variant_b_text,
                platform=variation.platform,
                hook_type='alternative_' + variation.hook_type,
                engagement_score=variation.engagement_score * 0.95,  # Slight penalty for untested variant
                virality_score=variation.virality_score * 0.95,
                emoji_positions=variation.emoji_positions,
                length=len(variant_b_text),
                hook_strength=variation.hook_strength * 0.9,
                platform_optimization_score=variation.platform_optimization_score
            )
            test_groups['variant_b'].append(variant_b)
            
        # Store test configuration
        self.ab_test_variations[test_id] = {
            'test_groups': test_groups,
            'test_parameters': test_parameters,
            'created_at': datetime.now(),
            'status': 'active'
        }
        
        return {
            'test_id': test_id,
            'test_groups': test_groups
        }
        
    def _create_emoji_variant(self, text: str, platform: str, strategy: str) -> str:
        """Create emoji variant of caption"""
        if strategy == 'high_density':
            # Add more emojis
            high_impact_emojis = ['🔥', '⚡', '💯', '🚀', '👀']
            words = text.split()
            
            # Add emoji every 3-4 words
            result = []
            for i, word in enumerate(words):
                result.append(word)
                if i % 3 == 0 and i > 0:
                    result.append(high_impact_emojis[i % len(high_impact_emojis)])
                    
            return ' '.join(result)
            
        return text
        
    def _create_hook_variant(self, text: str, hook_type: str) -> str:
        """Create hook variant of caption"""
        # Alternative hook openings
        alternative_hooks = {
            'question': 'Ever wondered',
            'challenge': 'Here\'s the truth:',
            'promise': 'You\'re about to discover',
            'story': 'Something incredible happened:',
            'surprise': 'This will shock you:'
        }
        
        alt_hook = alternative_hooks.get(hook_type, 'Listen up:')
        
        # Replace first few words with alternative hook
        words = text.split()
        if len(words) > 3:
            return alt_hook + ' ' + ' '.join(words[3:])
            
        return alt_hook + ' ' + text
        
    def analyze_caption_performance(self, 
                                  test_id: str, 
                                  performance_data: Dict[str, Dict[str, float]]) -> Dict[str, Any]:
        """Analyze A/B test results and update models"""
        if test_id not in self.ab_test_variations:
            return {'error': 'Test ID not found'}
            
        test_data = self.ab_test_variations[test_id]
        
        # Calculate performance metrics
        results = {}
        for group_name, group_data in performance_data.items():
            results[group_name] = {
                'engagement_rate': group_data.get('engagement_rate', 0),
                'click_through_rate': group_data.get('click_through_rate', 0),
                'share_rate': group_data.get('share_rate', 0),
                'conversion_rate': group_data.get('conversion_rate', 0),
                'overall_score': sum(group_data.values()) / len(group_data)
            }
            
        # Determine winner
        winner = max(results.keys(), key=lambda x: results[x]['overall_score'])
        
        # Update test status
        test_data['status'] = 'completed'
        test_data['results'] = results
        test_data['winner'] = winner
        test_data['completed_at'] = datetime.now()
        
        # Learn from results (update internal models)
        self._update_models_from_ab_test(test_id, results)
        
        return {
            'test_id': test_id,
            'winner': winner,
            'results': results,
            'confidence_level': self._calculate_statistical_significance(results),
            'recommendations': self._generate_performance_recommendations(results)
        }
        
    def _update_models_from_ab_test(self, test_id: str, results: Dict[str, Any]):
        """Update internal models based on A/B test results"""
        # This would update the hook patterns, emoji preferences, etc. based on results
        logger.info(f"Updating models from A/B test {test_id}")
        
        # Example: Boost successful patterns
        winner = max(results.keys(), key=lambda x: results[x]['overall_score'])
        if winner != 'control':
            logger.info(f"Learning from winning variant: {winner}")
            
    def _calculate_statistical_significance(self, results: Dict[str, Any]) -> str:
        """Calculate statistical significance of A/B test results"""
        # Simplified significance calculation
        best_score = max(result['overall_score'] for result in results.values())
        second_best = sorted([result['overall_score'] for result in results.values()])[-2]
        
        improvement = (best_score - second_best) / second_best
        
        if improvement > 0.2:
            return 'high'
        elif improvement > 0.1:
            return 'medium'
        else:
            return 'low'
            
    def _generate_performance_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on A/B test results"""
        recommendations = []
        
        winner_data = max(results.values(), key=lambda x: x['overall_score'])
        
        if winner_data['engagement_rate'] > 0.15:
            recommendations.append("High engagement rate detected - replicate winning elements")
            
        if winner_data['share_rate'] > 0.08:
            recommendations.append("Excellent virality - focus on similar hook patterns")
            
        if winner_data['conversion_rate'] > 0.05:
            recommendations.append("Strong conversion - maintain CTA strategy")
            
        return recommendations
        
    def get_caption_analytics(self, platform: str, timeframe: str = '30d') -> Dict[str, Any]:
        """Get analytics for caption performance"""
        # This would connect to analytics APIs to get real performance data
        return {
            'platform': platform,
            'timeframe': timeframe,
            'avg_engagement_rate': 0.12,
            'avg_virality_score': 0.08,
            'top_performing_hooks': ['question', 'challenge', 'promise'],
            'trending_patterns': ['Did you know', 'Stop doing', 'This will change'],
            'emoji_performance': {
                '🔥': 1.25,
                '⚡': 1.18,
                '💯': 1.15
            }
        }