"""
System 33: Caption & Hook Generator Engine
=========================================

AI-powered caption generation and hook creation system for viral content.
Supports platform-specific captions, A/B testing suggestions, and engagement optimization.
"""

import asyncio
import logging
import random
import re
import time
from typing import Dict, Any, List, Optional, Union, Tuple
import yaml
import os
from pathlib import Path
import numpy as np

# Import AI dependencies
try:
    import torch
    from transformers import GPT2LMHeadModel, GPT2Tokenizer, T5ForConditionalGeneration, T5Tokenizer
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available, falling back to template-based generation")

# Import base engine
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult


class CaptionHookEngine(BaseAIEngine):
    """
    AI-powered caption generation and hook creation system.
    
    Features:
    - AI-powered caption generation using transformer models
    - Engaging hook creation for viral content
    - Platform-specific captions with character limits
    - A/B testing suggestions for caption optimization
    - Hashtag recommendations and emoji suggestions
    - GPU acceleration when available
    """
    
    def __init__(self):
        super().__init__(engine_name="Caption & Hook Generator")
        self.system_id = "33"
        self.system_name = "Caption & Hook Generator"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        self.logger = logging.getLogger(__name__)
        
        # Model instances
        self.gpt2_model = None
        self.gpt2_tokenizer = None
        self.t5_model = None
        self.t5_tokenizer = None
        
        # Platform configurations
        self.platform_limits = self.config.get('caption_generation', {}).get('platform_limits', {})
        self.hook_styles = self.config.get('hooks', {}).get('styles', [])
        
        # Generation parameters
        generation_params = self.config.get('caption_generation', {}).get('generation_params', {})
        self.max_length = generation_params.get('max_length', 100)
        self.temperature = generation_params.get('temperature', 0.8)
        self.top_p = generation_params.get('top_p', 0.9)
        self.top_k = generation_params.get('top_k', 50)
        
        # Emoji patterns and hashtag patterns
        self.emoji_patterns = [
            "🔥", "💯", "✨", "🚀", "💪", "🎯", "⚡", "🌟", "💎", "🔥",
            "😍", "😮", "🤔", "😎", "🥰", "🤩", "😊", "🙌", "👀", "💯",
            "📺", "🎬", "🎥", "📱", "💻", "🎮", "🎵", "🎨", "📸", "🎭"
        ]
        
        # Hook templates
        self.hook_templates = {
            "Question Hook": [
                "Did you know that {}?",
                "What if I told you {}?",
                "Have you ever wondered {}?",
                "Why does everyone {}?",
                "What's the secret to {}?"
            ],
            "Statistic Hook": [
                "{}% of people don't know this...",
                "Scientists discovered that {}",
                "Studies show that {}",
                "Research reveals {}",
                "Data proves that {}"
            ],
            "Story Hook": [
                "This changed everything...",
                "I couldn't believe what happened next...",
                "This is the story of how {}",
                "It all started when {}",
                "Nobody expected {}"
            ],
            "Controversial Hook": [
                "Unpopular opinion: {}",
                "This will make you angry...",
                "People hate hearing this truth: {}",
                "Stop doing {} immediately!",
                "Everyone is wrong about {}"
            ],
            "How-to Hook": [
                "How to {} in 60 seconds",
                "The secret to {}",
                "How I {} (you won't believe it)",
                "Master {} with this trick",
                "The easiest way to {}"
            ]
        }
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _get_default_config(self) -> Dict:
        """Return default configuration if config.yaml doesn't exist."""
        return {
            'caption_generation': {
                'models': {
                    'primary_model': 'gpt2',
                    'fallback_model': 't5-small'
                },
                'platform_limits': {
                    'tiktok': 2200,
                    'instagram': 2200,
                    'youtube': 5000,
                    'twitter': 280,
                    'facebook': 63206
                },
                'generation_params': {
                    'max_length': 100,
                    'temperature': 0.8,
                    'top_p': 0.9,
                    'top_k': 50
                }
            },
            'hooks': {
                'styles': ["Question Hook", "Statistic Hook", "Story Hook", "How-to Hook"],
                'max_length': 30
            },
            'hashtags': {
                'max_hashtags': 30
            },
            'ab_testing': {
                'variations_per_caption': 3
            }
        }
    
    async def _load_model(self) -> bool:
        """Load the AI models for caption and hook generation."""
        try:
            if TRANSFORMERS_AVAILABLE:
                await self._load_transformer_models()
                return True
            else:
                self.logger.warning("Transformers not available, using template-based generation")
                return True
        except Exception as e:
            self.logger.error(f"Failed to load models: {e}")
            return False
    
    async def _load_transformer_models(self):
        """Load transformer models (GPT-2 and T5)."""
        try:
            # Load GPT-2 for creative caption generation
            self.logger.info("Loading GPT-2 model...")
            self.gpt2_tokenizer = GPT2Tokenizer.from_pretrained('gpt2')
            self.gpt2_model = GPT2LMHeadModel.from_pretrained('gpt2')
            
            # Add padding token
            if self.gpt2_tokenizer.pad_token is None:
                self.gpt2_tokenizer.pad_token = self.gpt2_tokenizer.eos_token
            
            # Load T5 for structured text generation
            self.logger.info("Loading T5 model...")
            self.t5_tokenizer = T5Tokenizer.from_pretrained('t5-small')
            self.t5_model = T5ForConditionalGeneration.from_pretrained('t5-small')
            
            # Set models to evaluation mode
            if self.gpt2_model:
                self.gpt2_model.eval()
            if self.t5_model:
                self.t5_model.eval()
            
            # Move to GPU if available and configured
            if torch.cuda.is_available() and self.config.get('processing', {}).get('use_gpu', False):
                if self.gpt2_model:
                    self.gpt2_model = self.gpt2_model.cuda()
                if self.t5_model:
                    self.t5_model = self.t5_model.cuda()
                self.logger.info("Models moved to GPU")
            
            self.logger.info("Transformer models loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to load transformer models: {e}")
            raise
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input to generate captions and hooks.
        
        Args:
            input_data: Dictionary containing:
                - content_description: Description of the video content
                - platform: Target platform ('tiktok', 'instagram', 'youtube', etc.)
                - style: Optional style preference
                - context: Additional context information
            **kwargs: Additional parameters
        
        Returns:
            ProcessingResult containing generated captions, hooks, hashtags, and A/B test variations
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, dict):
                content_description = input_data.get('content_description', '')
                platform = input_data.get('platform', 'tiktok').lower()
                style = input_data.get('style', 'engaging')
                context = input_data.get('context', {})
            elif isinstance(input_data, str):
                content_description = input_data
                platform = kwargs.get('platform', 'tiktok').lower()
                style = kwargs.get('style', 'engaging')
                context = kwargs.get('context', {})
            else:
                content_description = str(input_data)
                platform = 'tiktok'
                style = 'engaging'
                context = {}
            
            if not content_description:
                raise ValueError("Content description is required for caption generation")
            
            # Generate primary caption
            result = await self._generate_comprehensive_captions(
                content_description, platform, style, context
            )
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time
            )
            
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            # Fallback processing
            fallback_result = await self._fallback_process(input_data, kwargs)
            processing_time = time.time() - start_time
            fallback_result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=fallback_result,
                processing_time=processing_time
            )
    
    async def _generate_comprehensive_captions(self, 
                                            content_description: str, 
                                            platform: str, 
                                            style: str, 
                                            context: Dict) -> Dict[str, Any]:
        """Generate comprehensive captions with hooks, hashtags, and A/B variations."""
        
        # Get platform character limit
        char_limit = self.platform_limits.get(platform, 2200)
        
        # Generate main caption using AI
        if TRANSFORMERS_AVAILABLE and self.gpt2_model:
            main_caption = await self._generate_ai_caption(content_description, platform, style, char_limit)
        else:
            main_caption = await self._generate_template_caption(content_description, platform, style)
        
        # Generate hooks
        hooks = await self._generate_hooks(content_description, context)
        
        # Generate hashtags
        hashtags = await self._generate_hashtags(content_description, platform, context)
        
        # Generate A/B test variations
        ab_variations = await self._generate_ab_variations(main_caption, content_description, platform)
        
        # Generate emoji suggestions
        emojis = self._suggest_emojis(content_description, platform)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'content_description': content_description,
            'platform': platform,
            'style': style,
            'main_caption': main_caption,
            'hooks': hooks,
            'hashtags': hashtags,
            'emojis': emojis,
            'ab_variations': ab_variations,
            'platform_optimized': {
                'character_limit': char_limit,
                'caption_length': len(main_caption),
                'within_limit': len(main_caption) <= char_limit
            },
            'recommendations': self._generate_recommendations(main_caption, platform, char_limit)
        }
        
        return result
    
    async def _generate_ai_caption(self, 
                                 content_description: str, 
                                 platform: str, 
                                 style: str, 
                                 char_limit: int) -> str:
        """Generate caption using AI models (GPT-2)."""
        try:
            # Create prompt based on platform and style
            prompt = self._create_caption_prompt(content_description, platform, style)
            
            # Tokenize input
            inputs = self.gpt2_tokenizer.encode(prompt, return_tensors='pt')
            
            # Move to GPU if available
            if torch.cuda.is_available() and self.config.get('processing', {}).get('use_gpu', False):
                inputs = inputs.cuda()
            
            # Generate text
            with torch.no_grad():
                outputs = self.gpt2_model.generate(
                    inputs,
                    max_length=inputs.shape[1] + min(self.max_length, char_limit // 4),
                    temperature=self.temperature,
                    top_p=self.top_p,
                    top_k=self.top_k,
                    do_sample=True,
                    pad_token_id=self.gpt2_tokenizer.eos_token_id,
                    num_return_sequences=1
                )
            
            # Decode generated text
            generated_text = self.gpt2_tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract caption from generated text (remove prompt)
            caption = generated_text[len(prompt):].strip()
            
            # Clean and limit caption
            caption = self._clean_caption(caption, char_limit)
            
            return caption
            
        except Exception as e:
            self.logger.error(f"AI caption generation failed: {e}")
            return await self._generate_template_caption(content_description, platform, style)
    
    def _create_caption_prompt(self, content_description: str, platform: str, style: str) -> str:
        """Create a prompt for AI caption generation."""
        platform_instructions = {
            'tiktok': "Create a trendy, engaging TikTok caption that's fun and viral:",
            'instagram': "Write an inspiring Instagram caption with storytelling:",
            'youtube': "Create a YouTube description that hooks viewers:",
            'twitter': "Write a concise, punchy Twitter post:",
            'facebook': "Create an engaging Facebook post that encourages interaction:"
        }
        
        instruction = platform_instructions.get(platform, "Create an engaging social media caption:")
        
        prompt = f"{instruction}\nContent: {content_description}\nCaption:"
        return prompt
    
    async def _generate_template_caption(self, content_description: str, platform: str, style: str) -> str:
        """Generate caption using templates (fallback method)."""
        templates = {
            'engaging': [
                "Check out this amazing {}! You won't believe what happens next.",
                "This {} will blow your mind! Watch till the end.",
                "Can't get enough of this {}! What do you think?",
                "{} - this is why I love creating content!",
                "POV: You discover the best {} ever!"
            ],
            'informative': [
                "Learn about {} in this detailed breakdown.",
                "Everything you need to know about {}.",
                "The ultimate guide to {}.",
                "Here's what you should know about {}.",
                "Breaking down {} for you!"
            ],
            'casual': [
                "Just wanted to share this cool {} with you all.",
                "Spotted: {} and had to share!",
                "Random {} content because why not?",
                "Sharing some {} vibes today.",
                "Casual {} post for your feed!"
            ]
        }
        
        template_list = templates.get(style, templates['engaging'])
        template = random.choice(template_list)
        
        # Simple keyword extraction from content description
        keywords = content_description.split()[:3]
        keyword = ' '.join(keywords) if keywords else "content"
        
        caption = template.format(keyword)
        return caption
    
    async def _generate_hooks(self, content_description: str, context: Dict) -> List[Dict[str, Any]]:
        """Generate engaging hooks for the content."""
        hooks = []
        
        for hook_style in self.hook_styles[:5]:  # Limit to 5 styles
            templates = self.hook_templates.get(hook_style, [])
            if templates:
                template = random.choice(templates)
                
                # Extract key phrases from content description
                key_phrase = self._extract_key_phrase(content_description)
                
                try:
                    hook_text = template.format(key_phrase)
                except (ValueError, KeyError):
                    hook_text = template
                
                hooks.append({
                    'style': hook_style,
                    'text': hook_text,
                    'length': len(hook_text),
                    'estimated_attention_time': len(hook_text) * 0.1  # Rough estimate
                })
        
        return hooks
    
    def _extract_key_phrase(self, content_description: str) -> str:
        """Extract key phrases from content description."""
        # Simple extraction - take first meaningful words
        words = content_description.split()
        if len(words) >= 3:
            return ' '.join(words[:3])
        elif len(words) >= 1:
            return words[0]
        else:
            return "this amazing content"
    
    async def _generate_hashtags(self, content_description: str, platform: str, context: Dict) -> List[Dict[str, Any]]:
        """Generate relevant hashtags for the content."""
        # Base hashtags from content
        content_words = re.findall(r'\b\w+\b', content_description.lower())
        content_hashtags = [f"#{word}" for word in content_words[:5] if len(word) > 3]
        
        # Platform-specific hashtags
        platform_hashtags = {
            'tiktok': ['#fyp', '#viral', '#trending', '#foryou', '#tiktokmade'],
            'instagram': ['#insta', '#instagood', '#photooftheday', '#follow', '#instadaily'],
            'youtube': ['#youtube', '#subscribe', '#video', '#content', '#creator'],
            'twitter': ['#twitter', '#trending', '#viral', '#follow'],
            'facebook': ['#facebook', '#social', '#community', '#share']
        }
        
        # General engagement hashtags
        general_hashtags = ['#amazing', '#awesome', '#cool', '#wow', '#love', '#follow', '#like']
        
        # Combine hashtags
        all_hashtags = (
            content_hashtags + 
            platform_hashtags.get(platform, []) + 
            random.sample(general_hashtags, min(5, len(general_hashtags)))
        )
        
        # Remove duplicates and limit
        unique_hashtags = list(dict.fromkeys(all_hashtags))[:self.config.get('hashtags', {}).get('max_hashtags', 30)]
        
        hashtag_data = []
        for hashtag in unique_hashtags:
            hashtag_data.append({
                'tag': hashtag,
                'category': self._categorize_hashtag(hashtag),
                'estimated_reach': random.randint(1000, 100000)  # Mock reach data
            })
        
        return hashtag_data
    
    def _categorize_hashtag(self, hashtag: str) -> str:
        """Categorize hashtags."""
        trending_tags = ['#fyp', '#viral', '#trending', '#foryou']
        platform_tags = ['#tiktok', '#instagram', '#youtube', '#twitter', '#facebook']
        
        if hashtag.lower() in [tag.lower() for tag in trending_tags]:
            return 'trending'
        elif hashtag.lower() in [tag.lower() for tag in platform_tags]:
            return 'platform_specific'
        else:
            return 'content_specific'
    
    async def _generate_ab_variations(self, main_caption: str, content_description: str, platform: str) -> List[Dict[str, Any]]:
        """Generate A/B test variations of the main caption."""
        variations = []
        num_variations = self.config.get('ab_testing', {}).get('variations_per_caption', 3)
        
        # Variation strategies
        strategies = [
            ('tone', self._vary_tone),
            ('length', self._vary_length),
            ('emoji_usage', self._vary_emojis),
            ('hook_style', self._vary_hook_style)
        ]
        
        for i in range(min(num_variations, len(strategies))):
            strategy_name, strategy_func = strategies[i]
            varied_caption = strategy_func(main_caption, content_description)
            
            variations.append({
                'variation_id': f"var_{i+1}",
                'strategy': strategy_name,
                'caption': varied_caption,
                'length': len(varied_caption),
                'estimated_performance': random.uniform(0.6, 0.9)  # Mock performance score
            })
        
        return variations
    
    def _vary_tone(self, caption: str, content_description: str) -> str:
        """Create a variation with different tone."""
        # Simple tone variation - add excitement or make more casual
        if random.choice([True, False]):
            return f"{caption} 🔥✨"
        else:
            return caption.replace('!', '.').replace('amazing', 'cool')
    
    def _vary_length(self, caption: str, content_description: str) -> str:
        """Create a shorter or longer variation."""
        if len(caption) > 50:
            # Make shorter
            words = caption.split()
            return ' '.join(words[:len(words)//2]) + "..."
        else:
            # Make longer
            return f"{caption} Let me know what you think in the comments!"
    
    def _vary_emojis(self, caption: str, content_description: str) -> str:
        """Vary emoji usage."""
        if random.choice([True, False]):
            # Add emojis
            emojis = random.sample(self.emoji_patterns, 2)
            return f"{' '.join(emojis)} {caption}"
        else:
            # Remove emojis
            return re.sub(r'[^\w\s#@]', '', caption)
    
    def _vary_hook_style(self, caption: str, content_description: str) -> str:
        """Add a different hook style."""
        hooks = [
            "You won't believe this: ",
            "Plot twist: ",
            "Here's the thing: ",
            "Real talk: ",
            "Fun fact: "
        ]
        hook = random.choice(hooks)
        return f"{hook}{caption}"
    
    def _suggest_emojis(self, content_description: str, platform: str) -> List[str]:
        """Suggest relevant emojis for the content."""
        # Content-based emoji suggestions
        content_lower = content_description.lower()
        
        emoji_suggestions = []
        
        # Add relevant emojis based on content
        if any(word in content_lower for word in ['fire', 'hot', 'amazing']):
            emoji_suggestions.extend(['🔥', '💯', '✨'])
        
        if any(word in content_lower for word in ['love', 'heart', 'beautiful']):
            emoji_suggestions.extend(['❤️', '😍', '🥰'])
        
        if any(word in content_lower for word in ['fun', 'funny', 'laugh']):
            emoji_suggestions.extend(['😂', '🤣', '😄'])
        
        if any(word in content_lower for word in ['music', 'dance', 'song']):
            emoji_suggestions.extend(['🎵', '🎶', '💃'])
        
        if any(word in content_lower for word in ['food', 'eat', 'cooking']):
            emoji_suggestions.extend(['🍕', '🍔', '😋'])
        
        # Add general engaging emojis
        emoji_suggestions.extend(['🚀', '🎯', '⚡', '🌟', '💎'])
        
        # Remove duplicates and limit
        return list(dict.fromkeys(emoji_suggestions))[:10]
    
    def _clean_caption(self, caption: str, char_limit: int) -> str:
        """Clean and optimize caption text."""
        # Remove excessive whitespace
        caption = re.sub(r'\s+', ' ', caption.strip())
        
        # Remove incomplete sentences at the end
        sentences = caption.split('.')
        if sentences and not sentences[-1].strip().endswith(('.', '!', '?')):
            caption = '.'.join(sentences[:-1]) + '.'
        
        # Ensure within character limit
        if len(caption) > char_limit:
            caption = caption[:char_limit-3] + '...'
        
        return caption
    
    def _generate_recommendations(self, caption: str, platform: str, char_limit: int) -> List[str]:
        """Generate recommendations for caption optimization."""
        recommendations = []
        
        caption_length = len(caption)
        
        # Length recommendations
        if caption_length > char_limit * 0.9:
            recommendations.append("Consider shortening caption for better readability")
        elif caption_length < char_limit * 0.3:
            recommendations.append("Caption could be longer to provide more context")
        
        # Emoji recommendations
        emoji_count = len(re.findall(r'[^\w\s]', caption))
        if emoji_count == 0:
            recommendations.append("Consider adding emojis to increase engagement")
        elif emoji_count > 10:
            recommendations.append("Too many emojis might reduce readability")
        
        # Hashtag recommendations
        hashtag_count = len(re.findall(r'#\w+', caption))
        if hashtag_count == 0:
            recommendations.append("Add relevant hashtags to improve discoverability")
        elif hashtag_count > 15:
            recommendations.append("Consider reducing hashtag count for cleaner look")
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            recommendations.append("Use trending sounds and challenges for better reach")
        elif platform == 'instagram':
            recommendations.append("Consider adding a call-to-action in stories")
        elif platform == 'youtube':
            recommendations.append("Include keywords for better search visibility")
        
        return recommendations
    
    async def _fallback_process(self, input_data: Any, kwargs: Dict = None) -> Dict[str, Any]:
        """Fallback processing using template-based generation."""
        kwargs = kwargs or {}
        
        try:
            # Parse input data
            if isinstance(input_data, dict):
                content_description = input_data.get('content_description', '')
                platform = input_data.get('platform', 'tiktok').lower()
            elif isinstance(input_data, str):
                content_description = input_data
                platform = kwargs.get('platform', 'tiktok').lower()
            else:
                content_description = str(input_data)
                platform = 'tiktok'
            
            if not content_description:
                content_description = "Amazing content"
            
            # Generate simple caption
            caption = await self._generate_template_caption(content_description, platform, 'engaging')
            
            # Generate basic hashtags
            basic_hashtags = ['#viral', '#amazing', '#content', '#follow', '#like']
            
            # Generate simple hooks
            simple_hooks = [
                {'style': 'Question Hook', 'text': f"Did you see this {content_description}?", 'length': 25},
                {'style': 'Story Hook', 'text': 'This will surprise you...', 'length': 24}
            ]
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'content_description': content_description,
                'platform': platform,
                'main_caption': caption,
                'hooks': simple_hooks,
                'hashtags': [{'tag': tag, 'category': 'general'} for tag in basic_hashtags],
                'emojis': ['🔥', '💯', '✨', '🚀'],
                'ab_variations': [
                    {'variation_id': 'var_1', 'strategy': 'emoji', 'caption': f"🔥 {caption}"},
                    {'variation_id': 'var_2', 'strategy': 'length', 'caption': caption.split('.')[0]}
                ],
                'platform_optimized': {
                    'character_limit': self.platform_limits.get(platform, 2200),
                    'caption_length': len(caption),
                    'within_limit': True
                },
                'recommendations': ['Fallback mode: Limited AI features available'],
                'fallback_mode': True
            }
            
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'error': str(e),
                'main_caption': "Check out this amazing content! 🔥",
                'hooks': [],
                'hashtags': [],
                'emojis': [],
                'ab_variations': [],
                'recommendations': ['Error occurred during processing'],
                'fallback_mode': True
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for the caption and hook generation system."""
        health_status = {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'models_loaded': {
                'transformers_available': TRANSFORMERS_AVAILABLE,
                'gpt2_model': self.gpt2_model is not None,
                'gpt2_tokenizer': self.gpt2_tokenizer is not None,
                't5_model': self.t5_model is not None,
                't5_tokenizer': self.t5_tokenizer is not None
            },
            'configuration': {
                'platform_limits': len(self.platform_limits),
                'hook_styles': len(self.hook_styles),
                'emoji_patterns': len(self.emoji_patterns)
            },
            'gpu_available': torch.cuda.is_available() if TRANSFORMERS_AVAILABLE else False,
            'dependencies': self._check_dependencies()
        }
        
        # Determine overall health
        if not TRANSFORMERS_AVAILABLE:
            health_status['status'] = 'degraded'
            health_status['warnings'] = ['Running in template-only mode due to missing transformers']
        
        return health_status
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        
        try:
            import torch
            dependencies['torch'] = True
        except ImportError:
            dependencies['torch'] = False
        
        try:
            import transformers
            dependencies['transformers'] = True
        except ImportError:
            dependencies['transformers'] = False
        
        try:
            import yaml
            dependencies['yaml'] = True
        except ImportError:
            dependencies['yaml'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies