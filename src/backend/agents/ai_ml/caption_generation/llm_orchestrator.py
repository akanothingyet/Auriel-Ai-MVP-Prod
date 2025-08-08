"""
LLM Orchestrator for Caption Generation - Phase 3 Checkpoint 3.1
Handles LangChain and OpenAI integration for caption generation workflows
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
import json
from datetime import datetime

# Core dependencies with fallbacks
try:
    from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
    from langchain_core.runnables import RunnableSequence
    from langchain_huggingface import HuggingFacePipeline
    from langchain_openai import ChatOpenAI
    LANGCHAIN_AVAILABLE = True
    LANGCHAIN_VERSION = "new"
except ImportError:
    try:
        from langchain import PromptTemplate, LLMChain
        from langchain.llms import HuggingFacePipeline
        from langchain.chat_models import ChatOpenAI
        from langchain.output_parsers import OutputFixingParser, PydanticOutputParser
        LANGCHAIN_AVAILABLE = True
        LANGCHAIN_VERSION = "legacy"
    except ImportError:
        LANGCHAIN_AVAILABLE = False
        LANGCHAIN_VERSION = None
        logging.warning("LangChain not available")

try:
    import openai
    from openai import AsyncOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI library not available")

try:
    from transformers import pipeline
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from .model_manager import get_model_manager, ModelInfo

logger = logging.getLogger(__name__)

@dataclass
class CaptionRequest:
    """Request for caption generation"""
    content: str
    platform: str
    style: str = "viral"
    max_length: int = 150
    include_hooks: bool = True
    include_emojis: bool = True
    target_audience: str = "general"
    brand_voice: str = "engaging"

@dataclass
class CaptionResponse:
    """Response from caption generation"""
    caption: str
    hook_type: str
    engagement_score: float
    platform_optimized: bool
    emoji_count: int
    word_count: int
    generated_by: str
    confidence: float

class LLMOrchestrator:
    """
    Orchestrates various language models for caption generation using LangChain and OpenAI.
    Provides unified interface for different LLM providers with proper fallbacks.
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize LLM Orchestrator"""
        self.model_manager = get_model_manager()
        self.openai_api_key = openai_api_key
        
        # Initialize clients
        self.openai_client = None
        if OPENAI_AVAILABLE and openai_api_key:
            try:
                self.openai_client = AsyncOpenAI(api_key=openai_api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
        
        # LangChain chains cache
        self.langchain_chains = {}
        
        # Prompt templates
        self.prompt_templates = self._initialize_prompt_templates()
        
        logger.info(f"LLMOrchestrator initialized - LangChain: {LANGCHAIN_AVAILABLE}, OpenAI: {bool(self.openai_client)}")
    
    def _initialize_prompt_templates(self) -> Dict[str, str]:
        """Initialize prompt templates for different caption types"""
        return {
            "viral_hook": """You are an expert social media caption writer specializing in viral content.

Create an engaging caption for {platform} with these requirements:
- Platform: {platform}
- Max length: {max_length} characters
- Style: {style}
- Target audience: {target_audience}
- Brand voice: {brand_voice}

Content to caption: {content}

Requirements:
1. Start with a strong hook that grabs attention in the first 3 words
2. Include relevant emojis naturally throughout (not just at the end)
3. Use platform-specific best practices
4. Create urgency or curiosity
5. End with a clear call-to-action

Respond in JSON format:
{{
    "caption": "your caption here",
    "hook_type": "question|challenge|promise|story|surprise|authority",
    "engagement_score": 0.0-1.0,
    "emoji_count": number,
    "word_count": number,
    "confidence": 0.0-1.0
}}""",
            
            "platform_optimized": """Create a platform-optimized caption for {platform}:

Content: {content}
Platform: {platform}
Max length: {max_length}
Style: {style}

Platform-specific guidelines:
- TikTok: Use trending hashtags, ask questions, create mystery
- Instagram: Use story-telling, lifestyle focus, visual descriptions
- YouTube: Focus on value proposition, what viewers will learn
- Twitter: Be concise, use threads for longer content, trending topics
- LinkedIn: Professional tone, industry insights, thought leadership

Create an engaging caption that follows these guidelines and includes:
1. Platform-appropriate hook
2. Value proposition
3. Relevant emojis
4. Call-to-action
5. Strategic hashtags (if applicable)

Format as JSON:
{{
    "caption": "optimized caption",
    "hook_type": "hook category",
    "engagement_score": 0.85,
    "platform_optimized": true,
    "emoji_count": 3,
    "word_count": 25,
    "confidence": 0.9
}}""",
            
            "a_b_variation": """Create {num_variations} different caption variations for A/B testing:

Content: {content}
Platform: {platform}
Base style: {style}

Create variations with different:
1. Hook types (question vs statement vs challenge)
2. Emoji placement and quantity
3. Call-to-action styles
4. Urgency levels

Each variation should be distinctly different in approach while maintaining quality.

Format as JSON array:
[
    {{
        "variation": "A",
        "caption": "first variation",
        "hook_type": "question",
        "style_approach": "curiosity-driven"
    }},
    {{
        "variation": "B", 
        "caption": "second variation",
        "hook_type": "challenge",
        "style_approach": "action-oriented"
    }}
]"""
        }
    
    async def generate_caption_with_langchain(self, request: CaptionRequest, model_name: str) -> Optional[CaptionResponse]:
        """Generate caption using LangChain orchestration"""
        if not LANGCHAIN_AVAILABLE:
            logger.warning("LangChain not available")
            return None
        
        try:
            # Get model info
            model_info = self.model_manager.get_model(model_name)
            if not model_info:
                logger.error(f"Model not loaded: {model_name}")
                return None
            
            # Create HuggingFace pipeline
            hf_pipeline = pipeline(
                "text-generation",
                model=model_info.model,
                tokenizer=model_info.tokenizer,
                max_new_tokens=300,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                device=model_info.device
            )
            
            # Create LangChain LLM
            if LANGCHAIN_VERSION == "new":
                llm = HuggingFacePipeline(pipeline=hf_pipeline)
                
                # Create prompt template
                prompt = PromptTemplate(
                    input_variables=["content", "platform", "max_length", "style", "target_audience", "brand_voice"],
                    template=self.prompt_templates["viral_hook"]
                )
                
                # Create chain
                chain = prompt | llm | StrOutputParser()
                
                # Generate
                response = await chain.ainvoke({
                    "content": request.content,
                    "platform": request.platform,
                    "max_length": request.max_length,
                    "style": request.style,
                    "target_audience": request.target_audience,
                    "brand_voice": request.brand_voice
                })
                
            else:  # Legacy LangChain
                llm = HuggingFacePipeline(pipeline=hf_pipeline)
                
                prompt = PromptTemplate(
                    input_variables=["content", "platform", "max_length", "style", "target_audience", "brand_voice"],
                    template=self.prompt_templates["viral_hook"]
                )
                
                chain = LLMChain(llm=llm, prompt=prompt)
                
                response = await chain.arun({
                    "content": request.content,
                    "platform": request.platform,
                    "max_length": request.max_length,
                    "style": request.style,
                    "target_audience": request.target_audience,
                    "brand_voice": request.brand_voice
                })
            
            # Parse JSON response
            try:
                response_data = json.loads(response.strip())
                return CaptionResponse(
                    caption=response_data.get("caption", ""),
                    hook_type=response_data.get("hook_type", "unknown"),
                    engagement_score=float(response_data.get("engagement_score", 0.5)),
                    platform_optimized=True,
                    emoji_count=int(response_data.get("emoji_count", 0)),
                    word_count=int(response_data.get("word_count", 0)),
                    generated_by=f"langchain_{model_name}",
                    confidence=float(response_data.get("confidence", 0.5))
                )
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return CaptionResponse(
                    caption=response.strip(),
                    hook_type="generated",
                    engagement_score=0.6,
                    platform_optimized=True,
                    emoji_count=response.count('📱') + response.count('🎬') + response.count('✨'),  # Simple emoji count
                    word_count=len(response.split()),
                    generated_by=f"langchain_{model_name}",
                    confidence=0.7
                )
                
        except Exception as e:
            logger.error(f"LangChain generation failed: {e}")
            return None
    
    async def generate_caption_with_openai(self, request: CaptionRequest) -> Optional[CaptionResponse]:
        """Generate caption using OpenAI API"""
        if not self.openai_client:
            logger.warning("OpenAI client not available")
            return None
        
        try:
            # Format prompt
            prompt = self.prompt_templates["viral_hook"].format(
                content=request.content,
                platform=request.platform,
                max_length=request.max_length,
                style=request.style,
                target_audience=request.target_audience,
                brand_voice=request.brand_voice
            )
            
            # Generate with OpenAI
            response = await self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert social media caption writer."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.7,
                response_format={"type": "json_object"}
            )
            
            response_text = response.choices[0].message.content
            response_data = json.loads(response_text)
            
            return CaptionResponse(
                caption=response_data.get("caption", ""),
                hook_type=response_data.get("hook_type", "unknown"),
                engagement_score=float(response_data.get("engagement_score", 0.7)),
                platform_optimized=True,
                emoji_count=int(response_data.get("emoji_count", 0)),
                word_count=int(response_data.get("word_count", 0)),
                generated_by="openai_gpt4",
                confidence=float(response_data.get("confidence", 0.8))
            )
            
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            return None
    
    async def generate_caption_direct(self, request: CaptionRequest, model_name: str) -> Optional[CaptionResponse]:
        """Generate caption using direct model inference (fallback)"""
        try:
            model_info = self.model_manager.get_model(model_name)
            if not model_info:
                return None
            
            # Format prompt
            chat_template = self.model_manager.get_chat_template(model_name)
            
            system_prompt = "You are an expert social media caption writer specializing in viral content."
            user_prompt = f"""Create an engaging caption for {request.platform}:

Content: {request.content}
Platform: {request.platform}
Max length: {request.max_length} characters
Style: {request.style}

Create a caption with a strong hook, relevant emojis, and clear call-to-action."""
            
            formatted_prompt = chat_template.format(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            
            # Tokenize
            inputs = model_info.tokenizer(
                formatted_prompt,
                return_tensors="pt",
                max_length=1024,
                truncation=True
            ).to(model_info.model.device)
            
            # Generate
            with torch.no_grad():
                outputs = model_info.model.generate(
                    **inputs,
                    max_new_tokens=200,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.9,
                    pad_token_id=model_info.tokenizer.eos_token_id
                )
            
            # Decode
            generated_text = model_info.tokenizer.decode(
                outputs[0][inputs['input_ids'].shape[1]:],
                skip_special_tokens=True
            ).strip()
            
            # Simple metrics calculation
            emoji_count = len([c for c in generated_text if ord(c) > 0x1F300])
            word_count = len(generated_text.split())
            
            return CaptionResponse(
                caption=generated_text,
                hook_type="generated",
                engagement_score=0.6,
                platform_optimized=True,
                emoji_count=emoji_count,
                word_count=word_count,
                generated_by=f"direct_{model_name}",
                confidence=0.7
            )
            
        except Exception as e:
            logger.error(f"Direct generation failed: {e}")
            return None
    
    async def generate_caption(self, request: CaptionRequest, prefer_method: str = "auto") -> Optional[CaptionResponse]:
        """
        Generate caption using the best available method
        
        Args:
            request: Caption generation request
            prefer_method: Preferred method ("langchain", "openai", "direct", "auto")
            
        Returns:
            CaptionResponse or None if all methods fail
        """
        methods = []
        
        if prefer_method == "auto":
            # Try methods in order of preference
            if LANGCHAIN_AVAILABLE:
                methods.append("langchain")
            if self.openai_client:
                methods.append("openai")
            methods.append("direct")
        else:
            methods = [prefer_method]
        
        # Get available models
        loaded_models = self.model_manager.list_loaded_models()
        if not loaded_models:
            logger.warning("No models loaded, trying to load best available")
            model_info = await self.model_manager.load_best_available_model()
            if not model_info:
                logger.error("Failed to load any model")
                return None
            loaded_models = {model_info.name: model_info}
        
        # Try each method
        for method in methods:
            try:
                if method == "langchain" and LANGCHAIN_AVAILABLE:
                    for model_name in loaded_models:
                        result = await self.generate_caption_with_langchain(request, model_name)
                        if result:
                            logger.info(f"Caption generated successfully with LangChain + {model_name}")
                            return result
                
                elif method == "openai" and self.openai_client:
                    result = await self.generate_caption_with_openai(request)
                    if result:
                        logger.info("Caption generated successfully with OpenAI")
                        return result
                
                elif method == "direct":
                    for model_name in loaded_models:
                        result = await self.generate_caption_direct(request, model_name)
                        if result:
                            logger.info(f"Caption generated successfully with direct {model_name}")
                            return result
                        
            except Exception as e:
                logger.error(f"Method {method} failed: {e}")
                continue
        
        logger.error("All caption generation methods failed")
        return None
    
    async def generate_ab_variations(self, request: CaptionRequest, num_variations: int = 3) -> List[CaptionResponse]:
        """Generate multiple caption variations for A/B testing"""
        variations = []
        
        # Generate different styles
        styles = ["viral", "professional", "casual", "urgent", "storytelling"]
        hook_types = ["question", "challenge", "promise", "story", "surprise"]
        
        for i in range(min(num_variations, len(styles))):
            variation_request = CaptionRequest(
                content=request.content,
                platform=request.platform,
                style=styles[i],
                max_length=request.max_length,
                include_hooks=request.include_hooks,
                include_emojis=request.include_emojis,
                target_audience=request.target_audience,
                brand_voice=request.brand_voice
            )
            
            result = await self.generate_caption(variation_request)
            if result:
                # Modify hook type for variation
                if i < len(hook_types):
                    result.hook_type = hook_types[i]
                variations.append(result)
        
        return variations
    
    def get_orchestrator_status(self) -> Dict[str, Any]:
        """Get status of LLM orchestrator"""
        return {
            "langchain_available": LANGCHAIN_AVAILABLE,
            "langchain_version": LANGCHAIN_VERSION,
            "openai_available": bool(self.openai_client),
            "loaded_models": len(self.model_manager.list_loaded_models()),
            "prompt_templates": list(self.prompt_templates.keys()),
            "model_manager_status": self.model_manager.get_model_status()
        }

# Singleton instance
_llm_orchestrator: Optional[LLMOrchestrator] = None

def get_llm_orchestrator(openai_api_key: Optional[str] = None) -> LLMOrchestrator:
    """Get singleton LLM orchestrator instance"""
    global _llm_orchestrator
    if _llm_orchestrator is None:
        _llm_orchestrator = LLMOrchestrator(openai_api_key)
    return _llm_orchestrator

async def initialize_llm_orchestrator(openai_api_key: Optional[str] = None) -> bool:
    """Initialize LLM orchestrator with models"""
    try:
        orchestrator = get_llm_orchestrator(openai_api_key)
        
        # Ensure at least one model is loaded
        model_manager = get_model_manager()
        loaded_models = model_manager.list_loaded_models()
        
        if not loaded_models:
            logger.info("Loading best available model for orchestrator")
            model_info = await model_manager.load_best_available_model()
            if not model_info:
                logger.warning("No models could be loaded, orchestrator will use API-only methods")
                return bool(orchestrator.openai_client)
        
        logger.info("LLM Orchestrator initialized successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize LLM orchestrator: {e}")
        return False