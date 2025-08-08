"""
Model Manager for Caption Generation - Phase 3 Checkpoint 3.1
Handles proper model loading, caching, and initialization for Llama 3.2 and Mistral 7B
"""

import os
import logging
import torch
from typing import Dict, Any, Optional, Union, Tuple
from pathlib import Path
import json
from dataclasses import dataclass
from datetime import datetime

# Core dependencies
try:
    from transformers import (
        AutoTokenizer, 
        AutoModelForCausalLM,
        LlamaTokenizer, 
        LlamaForCausalLM,
        MistralForCausalLM,
        GPT2LMHeadModel, 
        GPT2Tokenizer,
        BitsAndBytesConfig
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("transformers library not available")

try:
    from langchain_core.prompts import PromptTemplate
    from langchain_core.output_parsers import StrOutputParser
    from langchain_huggingface import HuggingFacePipeline
    LANGCHAIN_AVAILABLE = True
except ImportError:
    try:
        from langchain import PromptTemplate
        from langchain.chains import LLMChain
        from langchain.llms import HuggingFacePipeline
        LANGCHAIN_AVAILABLE = True
    except ImportError:
        LANGCHAIN_AVAILABLE = False
        logging.warning("langchain library not available")

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("openai library not available")

logger = logging.getLogger(__name__)

@dataclass
class ModelInfo:
    """Information about a loaded model"""
    name: str
    model_id: str
    tokenizer: Any
    model: Any
    device: str
    loaded_at: datetime
    memory_usage_mb: float
    parameters_count: int
    commercial_free: bool
    max_tokens: int

class CaptionModelManager:
    """
    Manages loading, caching, and initialization of language models for caption generation.
    Supports Llama 3.2, Mistral 7B, and fallback models with proper error handling.
    """
    
    def __init__(self, cache_dir: Optional[str] = None, use_gpu: bool = True):
        """Initialize Model Manager"""
        self.cache_dir = Path(cache_dir) if cache_dir else Path.home() / ".cache" / "auriel_caption_models"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.use_gpu = use_gpu and torch.cuda.is_available()
        self.device = "cuda" if self.use_gpu else "cpu"
        
        # Model registry
        self.loaded_models: Dict[str, ModelInfo] = {}
        self.model_configs = self._get_model_configs()
        
        # Performance settings
        self.use_8bit = True  # Enable 8-bit quantization for memory efficiency
        self.use_4bit = False  # Enable 4-bit quantization for very low memory
        
        logger.info(f"CaptionModelManager initialized with device: {self.device}")
    
    def _get_model_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get predefined model configurations"""
        return {
            "llama_3_2_8b": {
                "model_id": "meta-llama/Llama-3.2-8B-Instruct",
                "commercial_free": True,
                "max_tokens": 8192,
                "description": "Llama 3.2 8B Instruct - Best for creative captions",
                "template": "llama",
                "priority": 1,
                "memory_requirement_gb": 16
            },
            "llama_3_2_3b": {
                "model_id": "meta-llama/Llama-3.2-3B-Instruct", 
                "commercial_free": True,
                "max_tokens": 8192,
                "description": "Llama 3.2 3B Instruct - Lightweight alternative",
                "template": "llama",
                "priority": 2,
                "memory_requirement_gb": 6
            },
            "mistral_7b": {
                "model_id": "mistralai/Mistral-7B-Instruct-v0.3",
                "commercial_free": True,
                "max_tokens": 32768,
                "description": "Mistral 7B Instruct v0.3 - Excellent for hooks",
                "template": "mistral",
                "priority": 1,
                "memory_requirement_gb": 14
            },
            "mistral_nemo": {
                "model_id": "mistralai/Mistral-Nemo-Instruct-2407",
                "commercial_free": True,
                "max_tokens": 128000,
                "description": "Mistral Nemo Instruct - Latest model",
                "template": "mistral",
                "priority": 1,
                "memory_requirement_gb": 24
            },
            "gpt2_medium": {
                "model_id": "gpt2-medium",
                "commercial_free": True,
                "max_tokens": 1024,
                "description": "GPT-2 Medium - Lightweight fallback",
                "template": "gpt2",
                "priority": 3,
                "memory_requirement_gb": 3
            }
        }
    
    async def load_model(self, model_name: str, force_reload: bool = False) -> Optional[ModelInfo]:
        """
        Load a model by name with proper error handling and fallbacks
        
        Args:
            model_name: Name of model to load (from model_configs)
            force_reload: Force reload even if already loaded
            
        Returns:
            ModelInfo if successful, None otherwise
        """
        if not TRANSFORMERS_AVAILABLE:
            logger.error("transformers library not available")
            return None
        
        # Return cached model if available
        if model_name in self.loaded_models and not force_reload:
            logger.info(f"Using cached model: {model_name}")
            return self.loaded_models[model_name]
        
        # Get model config
        if model_name not in self.model_configs:
            logger.error(f"Unknown model: {model_name}")
            return None
        
        config = self.model_configs[model_name]
        model_id = config["model_id"]
        
        try:
            logger.info(f"Loading model: {model_name} ({model_id})")
            
            # Setup quantization config if using GPU and enabled
            quantization_config = None
            if self.use_gpu:
                if self.use_4bit:
                    quantization_config = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_compute_dtype=torch.float16,
                        bnb_4bit_use_double_quant=True,
                        bnb_4bit_quant_type="nf4"
                    )
                elif self.use_8bit:
                    quantization_config = BitsAndBytesConfig(
                        load_in_8bit=True
                    )
            
            # Load tokenizer
            try:
                tokenizer = AutoTokenizer.from_pretrained(
                    model_id,
                    cache_dir=str(self.cache_dir),
                    trust_remote_code=True
                )
                
                # Ensure pad token exists
                if tokenizer.pad_token is None:
                    tokenizer.pad_token = tokenizer.eos_token
                    
            except Exception as e:
                logger.error(f"Failed to load tokenizer for {model_id}: {e}")
                return None
            
            # Load model
            try:
                model_kwargs = {
                    "cache_dir": str(self.cache_dir),
                    "trust_remote_code": True,
                    "torch_dtype": torch.float16 if self.use_gpu else torch.float32,
                    "device_map": "auto" if self.use_gpu else "cpu"
                }
                
                if quantization_config:
                    model_kwargs["quantization_config"] = quantization_config
                
                model = AutoModelForCausalLM.from_pretrained(
                    model_id,
                    **model_kwargs
                )
                
                if not quantization_config and not self.use_gpu:
                    model = model.to(self.device)
                    
            except Exception as e:
                logger.error(f"Failed to load model {model_id}: {e}")
                return None
            
            # Calculate memory usage and parameters
            try:
                if hasattr(model, 'get_memory_footprint'):
                    memory_usage_mb = model.get_memory_footprint() / 1e6
                else:
                    # Rough estimation
                    param_count = sum(p.numel() for p in model.parameters())
                    memory_usage_mb = param_count * 4 / 1e6  # Assuming float32
                
                parameters_count = sum(p.numel() for p in model.parameters())
                
            except Exception as e:
                logger.warning(f"Could not calculate memory usage: {e}")
                memory_usage_mb = 0.0
                parameters_count = 0
            
            # Create model info
            model_info = ModelInfo(
                name=model_name,
                model_id=model_id,
                tokenizer=tokenizer,
                model=model,
                device=str(next(model.parameters()).device) if hasattr(model, 'parameters') else self.device,
                loaded_at=datetime.now(),
                memory_usage_mb=memory_usage_mb,
                parameters_count=parameters_count,
                commercial_free=config["commercial_free"],
                max_tokens=config["max_tokens"]
            )
            
            # Cache the model
            self.loaded_models[model_name] = model_info
            
            logger.info(f"Successfully loaded {model_name}: {parameters_count:,} parameters, {memory_usage_mb:.1f}MB")
            return model_info
            
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {e}")
            return None
    
    async def load_best_available_model(self) -> Optional[ModelInfo]:
        """
        Load the best available model based on system resources and availability
        
        Returns:
            ModelInfo of the best loaded model, None if all fail
        """
        # Get available memory
        if torch.cuda.is_available():
            gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
            logger.info(f"Available GPU memory: {gpu_memory_gb:.1f}GB")
        else:
            gpu_memory_gb = 0
            
        # Sort models by priority and memory requirements
        sorted_models = sorted(
            self.model_configs.items(),
            key=lambda x: (x[1]["priority"], x[1]["memory_requirement_gb"])
        )
        
        # Try loading models in order of preference
        for model_name, config in sorted_models:
            # Skip if model requires too much memory
            if self.use_gpu and config["memory_requirement_gb"] > gpu_memory_gb * 0.8:
                logger.info(f"Skipping {model_name} - requires {config['memory_requirement_gb']}GB, available: {gpu_memory_gb:.1f}GB")
                continue
            
            logger.info(f"Trying to load: {model_name}")
            model_info = await self.load_model(model_name)
            
            if model_info:
                logger.info(f"Successfully loaded best available model: {model_name}")
                return model_info
            else:
                logger.warning(f"Failed to load {model_name}, trying next...")
                continue
        
        logger.error("Failed to load any model")
        return None
    
    def get_model(self, model_name: str) -> Optional[ModelInfo]:
        """Get a loaded model by name"""
        return self.loaded_models.get(model_name)
    
    def list_loaded_models(self) -> Dict[str, ModelInfo]:
        """Get all loaded models"""
        return self.loaded_models.copy()
    
    def unload_model(self, model_name: str) -> bool:
        """Unload a model to free memory"""
        if model_name not in self.loaded_models:
            return False
        
        try:
            model_info = self.loaded_models[model_name]
            
            # Delete model and tokenizer
            del model_info.model
            del model_info.tokenizer
            del self.loaded_models[model_name]
            
            # Clear CUDA cache if using GPU
            if self.use_gpu:
                torch.cuda.empty_cache()
            
            logger.info(f"Unloaded model: {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to unload model {model_name}: {e}")
            return False
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get status of model manager and loaded models"""
        status = {
            "device": self.device,
            "use_gpu": self.use_gpu,
            "transformers_available": TRANSFORMERS_AVAILABLE,
            "langchain_available": LANGCHAIN_AVAILABLE,
            "openai_available": OPENAI_AVAILABLE,
            "loaded_models": len(self.loaded_models),
            "available_models": list(self.model_configs.keys()),
            "cache_dir": str(self.cache_dir)
        }
        
        if self.use_gpu and torch.cuda.is_available():
            status["gpu_memory_gb"] = torch.cuda.get_device_properties(0).total_memory / 1e9
            status["gpu_memory_allocated_mb"] = torch.cuda.memory_allocated() / 1e6
        
        return status
    
    def get_chat_template(self, model_name: str) -> str:
        """Get the appropriate chat template for a model"""
        if model_name not in self.model_configs:
            return "default"
        
        template_type = self.model_configs[model_name]["template"]
        
        templates = {
            "llama": "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n{user_prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n",
            "mistral": "[INST] {system_prompt}\n{user_prompt} [/INST]",
            "gpt2": "{system_prompt}\n\nUser: {user_prompt}\nAssistant:",
            "default": "System: {system_prompt}\nUser: {user_prompt}\nAssistant:"
        }
        
        return templates.get(template_type, templates["default"])

# Singleton instance
_model_manager: Optional[CaptionModelManager] = None

def get_model_manager() -> CaptionModelManager:
    """Get singleton model manager instance"""
    global _model_manager
    if _model_manager is None:
        _model_manager = CaptionModelManager()
    return _model_manager

async def initialize_caption_models() -> bool:
    """Initialize caption generation models"""
    try:
        manager = get_model_manager()
        model_info = await manager.load_best_available_model()
        
        if model_info:
            logger.info(f"Caption models initialized successfully with {model_info.name}")
            return True
        else:
            logger.error("Failed to initialize any caption models")
            return False
            
    except Exception as e:
        logger.error(f"Failed to initialize caption models: {e}")
        return False