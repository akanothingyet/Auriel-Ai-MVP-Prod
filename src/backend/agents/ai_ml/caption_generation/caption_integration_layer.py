"""
Caption Integration Layer - Phase 3 Checkpoint 3.1 Complete Implementation
Unified interface for caption generation with all dependencies properly integrated
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field
import json
from datetime import datetime
import os

from .model_manager import get_model_manager, initialize_caption_models
from .llm_orchestrator import get_llm_orchestrator, initialize_llm_orchestrator, CaptionRequest, CaptionResponse

logger = logging.getLogger(__name__)

@dataclass
class CaptionGenerationRequest:
    """Unified request for caption generation with all features"""
    # Basic content
    content: str
    platform: str
    
    # Generation options
    max_length: int = 150
    style: str = "viral"
    include_hooks: bool = True
    include_emojis: bool = True
    num_variations: int = 1
    
    # Targeting
    target_audience: str = "general"
    brand_voice: str = "engaging"
    language: str = "en"
    
    # A/B Testing
    enable_ab_testing: bool = False
    ab_variations: int = 3
    
    # Advanced features
    analyze_context: bool = True
    detect_hooks: bool = True
    optimize_for_platform: bool = True
    
    # API preferences
    preferred_model: Optional[str] = None
    openai_api_key: Optional[str] = None
    
    # Metadata
    request_id: str = ""
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if not self.request_id:
            self.request_id = f"caption_{int(datetime.now().timestamp())}"
        if not self.timestamp:
            self.timestamp = datetime.now()

@dataclass
class CaptionGenerationResult:
    """Unified result from caption generation"""
    request_id: str
    primary_caption: str
    variations: List[CaptionResponse] = field(default_factory=list)
    
    # Analysis results
    hooks_detected: List[Dict[str, Any]] = field(default_factory=list)
    context_analysis: Optional[Dict[str, Any]] = None
    platform_optimization: Optional[Dict[str, Any]] = None
    
    # Performance metrics
    generation_time: float = 0.0
    model_used: str = ""
    confidence_score: float = 0.0
    
    # Success indicators
    generation_successful: bool = False
    error_message: Optional[str] = None
    
    # A/B Testing
    ab_test_ready: bool = False
    recommended_variation: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "request_id": self.request_id,
            "primary_caption": self.primary_caption,
            "variations": [
                {
                    "caption": v.caption,
                    "hook_type": v.hook_type,
                    "engagement_score": v.engagement_score,
                    "confidence": v.confidence
                } for v in self.variations
            ],
            "hooks_detected": self.hooks_detected,
            "context_analysis": self.context_analysis,
            "generation_time": self.generation_time,
            "model_used": self.model_used,
            "confidence_score": self.confidence_score,
            "generation_successful": self.generation_successful,
            "ab_test_ready": self.ab_test_ready,
            "recommended_variation": self.recommended_variation
        }

class CaptionGenerationSystem:
    """
    Complete caption generation system integrating all components:
    - Model management (Llama 3.2, Mistral 7B, GPT-4)
    - LLM orchestration (LangChain, OpenAI)
    - Hook detection and analysis
    - Platform optimization
    - A/B testing support
    - Contextual analysis
    """
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize complete caption generation system"""
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        
        # Component managers
        self.model_manager = None
        self.llm_orchestrator = None
        
        # Optional components
        self.contextual_transcription = None
        self.hook_detector = None
        self.hook_language_id = None
        
        # System state
        self.is_initialized = False
        self.available_models = []
        
        # Performance tracking
        self.generation_stats = {
            "total_requests": 0,
            "successful_generations": 0,
            "failed_generations": 0,
            "average_generation_time": 0.0,
            "models_used": {}
        }
        
        logger.info("CaptionGenerationSystem initialized")
    
    async def initialize(self) -> bool:
        """Initialize all components of the caption generation system"""
        try:
            logger.info("Initializing Caption Generation System...")
            
            # Initialize model manager and load models
            logger.info("Loading language models...")
            models_loaded = await initialize_caption_models()
            if models_loaded:
                self.model_manager = get_model_manager()
                self.available_models = list(self.model_manager.list_loaded_models().keys())
                logger.info(f"Models loaded: {self.available_models}")
            else:
                logger.warning("No local models loaded, will use API-only methods")
            
            # Initialize LLM orchestrator
            logger.info("Initializing LLM orchestrator...")
            orchestrator_ready = await initialize_llm_orchestrator(self.openai_api_key)
            if orchestrator_ready:
                self.llm_orchestrator = get_llm_orchestrator(self.openai_api_key)
                logger.info("LLM orchestrator initialized successfully")
            else:
                logger.error("Failed to initialize LLM orchestrator")
                return False
            
            # Try to initialize optional components
            await self._initialize_optional_components()
            
            self.is_initialized = True
            logger.info("Caption Generation System initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Caption Generation System: {e}")
            return False
    
    async def _initialize_optional_components(self):
        """Initialize optional components with fallbacks"""
        try:
            # Try to initialize contextual transcription
            try:
                from ..contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
                self.contextual_transcription = ContextualTranscriptionIntelligence()
                logger.info("Contextual transcription initialized")
            except ImportError:
                logger.info("Contextual transcription not available")
            
            # Try to initialize hook detector
            try:
                from ..clip_selection.hook_detector import HookDetector
                self.hook_detector = HookDetector()
                logger.info("Hook detector initialized")
            except ImportError:
                logger.info("Hook detector not available")
            
            # Try to initialize hook language identifier
            try:
                from ..contextual_transcription.hook_language_identifier import HookLanguageIdentifier
                self.hook_language_id = HookLanguageIdentifier()
                logger.info("Hook language identifier initialized")
            except ImportError:
                logger.info("Hook language identifier not available")
                
        except Exception as e:
            logger.warning(f"Some optional components failed to initialize: {e}")
    
    async def generate_caption(self, request: CaptionGenerationRequest) -> CaptionGenerationResult:
        """
        Generate caption with full feature support
        
        Args:
            request: Caption generation request with all options
            
        Returns:
            Complete caption generation result
        """
        start_time = datetime.now()
        
        if not self.is_initialized:
            logger.warning("System not initialized, attempting initialization...")
            if not await self.initialize():
                return CaptionGenerationResult(
                    request_id=request.request_id,
                    primary_caption="",
                    generation_successful=False,
                    error_message="System initialization failed"
                )
        
        try:
            logger.info(f"Generating caption for request: {request.request_id}")
            
            # Update stats
            self.generation_stats["total_requests"] += 1
            
            # Step 1: Analyze context if enabled
            context_analysis = None
            if request.analyze_context and self.contextual_transcription:
                try:
                    context = await self.contextual_transcription.analyze_context(
                        request.content, request.platform
                    )
                    context_analysis = self.contextual_transcription.get_context_summary(context)
                    logger.info("Context analysis completed")
                except Exception as e:
                    logger.warning(f"Context analysis failed: {e}")
            
            # Step 2: Detect hooks if enabled
            hooks_detected = []
            if request.detect_hooks and self.hook_detector:
                try:
                    detected_hooks = self.hook_detector.detect_hooks(request.content, request.platform)
                    hooks_detected = [
                        self.hook_detector.analyze_hook_performance(hook) 
                        for hook in detected_hooks[:3]  # Top 3 hooks
                    ]
                    logger.info(f"Detected {len(hooks_detected)} hooks")
                except Exception as e:
                    logger.warning(f"Hook detection failed: {e}")
            
            # Step 3: Create optimized caption request
            caption_request = CaptionRequest(
                content=request.content,
                platform=request.platform,
                style=request.style,
                max_length=request.max_length,
                include_hooks=request.include_hooks,
                include_emojis=request.include_emojis,
                target_audience=request.target_audience,
                brand_voice=request.brand_voice
            )
            
            # Step 4: Generate primary caption
            primary_response = await self.llm_orchestrator.generate_caption(
                caption_request, prefer_method="auto"
            )
            
            if not primary_response:
                raise ValueError("Failed to generate primary caption")
            
            # Step 5: Generate variations if requested
            variations = []
            if request.num_variations > 1 or request.enable_ab_testing:
                num_vars = max(request.num_variations, request.ab_variations if request.enable_ab_testing else 1)
                try:
                    variations = await self.llm_orchestrator.generate_ab_variations(
                        caption_request, num_vars
                    )
                    logger.info(f"Generated {len(variations)} variations")
                except Exception as e:
                    logger.warning(f"Variation generation failed: {e}")
            
            # Step 6: Platform optimization analysis
            platform_optimization = None
            if request.optimize_for_platform:
                platform_optimization = {
                    "platform": request.platform,
                    "length_compliance": len(primary_response.caption) <= request.max_length,
                    "recommended_hashtags": self._get_platform_hashtags(request.platform),
                    "optimal_posting_time": self._get_optimal_posting_time(request.platform),
                    "engagement_prediction": primary_response.engagement_score
                }
            
            # Step 7: Prepare result
            generation_time = (datetime.now() - start_time).total_seconds()
            
            result = CaptionGenerationResult(
                request_id=request.request_id,
                primary_caption=primary_response.caption,
                variations=variations,
                hooks_detected=hooks_detected,
                context_analysis=context_analysis,
                platform_optimization=platform_optimization,
                generation_time=generation_time,
                model_used=primary_response.generated_by,
                confidence_score=primary_response.confidence,
                generation_successful=True,
                ab_test_ready=len(variations) >= 2,
                recommended_variation="A" if variations else None
            )
            
            # Update stats
            self.generation_stats["successful_generations"] += 1
            self._update_model_stats(primary_response.generated_by)
            self._update_average_time(generation_time)
            
            logger.info(f"Caption generation completed successfully in {generation_time:.2f}s")
            return result
            
        except Exception as e:
            # Update error stats
            self.generation_stats["failed_generations"] += 1
            
            logger.error(f"Caption generation failed: {e}")
            return CaptionGenerationResult(
                request_id=request.request_id,
                primary_caption="",
                generation_successful=False,
                error_message=str(e),
                generation_time=(datetime.now() - start_time).total_seconds()
            )
    
    def _get_platform_hashtags(self, platform: str) -> List[str]:
        """Get recommended hashtags for platform"""
        hashtag_suggestions = {
            'tiktok': ['#fyp', '#foryoupage', '#viral', '#trending', '#tiktok'],
            'instagram': ['#instagram', '#insta', '#photo', '#love', '#instagood'],
            'youtube': ['#youtube', '#subscribe', '#like', '#comment', '#share'],
            'twitter': ['#twitter', '#trending', '#news', '#update', '#follow'],
            'linkedin': ['#linkedin', '#professional', '#business', '#career', '#networking']
        }
        return hashtag_suggestions.get(platform, ['#content', '#social', '#media'])
    
    def _get_optimal_posting_time(self, platform: str) -> str:
        """Get optimal posting time for platform"""
        optimal_times = {
            'tiktok': "6-10pm weekdays, 9am-12pm weekends",
            'instagram': "11am-1pm and 7-9pm weekdays",
            'youtube': "2-4pm weekdays, 9-11am weekends", 
            'twitter': "9am-10am and 7-9pm weekdays",
            'linkedin': "8-10am and 12-2pm weekdays"
        }
        return optimal_times.get(platform, "Peak audience hours")
    
    def _update_model_stats(self, model_used: str):
        """Update statistics for model usage"""
        if model_used in self.generation_stats["models_used"]:
            self.generation_stats["models_used"][model_used] += 1
        else:
            self.generation_stats["models_used"][model_used] = 1
    
    def _update_average_time(self, generation_time: float):
        """Update average generation time"""
        current_avg = self.generation_stats["average_generation_time"]
        total_successful = self.generation_stats["successful_generations"]
        
        if total_successful > 1:
            new_avg = ((current_avg * (total_successful - 1)) + generation_time) / total_successful
            self.generation_stats["average_generation_time"] = new_avg
        else:
            self.generation_stats["average_generation_time"] = generation_time
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "initialized": self.is_initialized,
            "available_models": self.available_models,
            "components": {
                "model_manager": bool(self.model_manager),
                "llm_orchestrator": bool(self.llm_orchestrator),
                "contextual_transcription": bool(self.contextual_transcription),
                "hook_detector": bool(self.hook_detector),
                "hook_language_id": bool(self.hook_language_id)
            },
            "generation_stats": self.generation_stats.copy(),
            "openai_available": bool(self.openai_api_key)
        }
        
        # Add model manager status if available
        if self.model_manager:
            status["model_manager_status"] = self.model_manager.get_model_status()
        
        # Add orchestrator status if available
        if self.llm_orchestrator:
            status["orchestrator_status"] = self.llm_orchestrator.get_orchestrator_status()
        
        return status
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            if self.model_manager:
                # Unload models to free memory
                for model_name in self.available_models:
                    self.model_manager.unload_model(model_name)
            
            logger.info("Caption Generation System cleanup completed")
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")

# Singleton instance
_caption_system: Optional[CaptionGenerationSystem] = None

def get_caption_system(openai_api_key: Optional[str] = None) -> CaptionGenerationSystem:
    """Get singleton caption generation system"""
    global _caption_system
    if _caption_system is None:
        _caption_system = CaptionGenerationSystem(openai_api_key)
    return _caption_system

async def initialize_caption_system(openai_api_key: Optional[str] = None) -> bool:
    """Initialize complete caption generation system"""
    try:
        system = get_caption_system(openai_api_key)
        success = await system.initialize()
        
        if success:
            logger.info("Complete Caption Generation System initialized successfully")
        else:
            logger.error("Caption Generation System initialization failed")
        
        return success
        
    except Exception as e:
        logger.error(f"Failed to initialize caption system: {e}")
        return False