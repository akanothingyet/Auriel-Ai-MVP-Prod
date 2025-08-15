"""
Shared Whisper Service - Single instance for all AI systems
===========================================================

This service provides a single Whisper model instance that can be shared
across all 52 AI systems to prevent memory issues and improve startup time.
"""

import logging
import threading
from typing import Optional, Dict, Any, List
import os
import tempfile
from pathlib import Path

try:
    import whisper
    import torch
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    whisper = None
    torch = None

logger = logging.getLogger(__name__)


class SharedWhisperService:
    """Singleton Whisper service shared across all AI systems"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        # Only initialize once
        if hasattr(self, '_initialized'):
            return
            
        self._initialized = True
        self.model = None
        self.model_size = "base"  # Default model size
        self.device = None
        self.is_loaded = False
        self._loading_lock = threading.Lock()
        
        logger.info("[WHISPER] Initializing Shared Whisper Service")
        
    def initialize(self, model_size: str = "base", device: Optional[str] = None):
        """Initialize the Whisper model (lazy loading)"""
        with self._loading_lock:
            if self.is_loaded:
                logger.info(f"[OK] Whisper already loaded ({self.model_size} on {self.device})")
                return True
                
            if not WHISPER_AVAILABLE:
                logger.error("[ERROR] Whisper not available. Install with: pip install openai-whisper")
                return False
                
            # Determine device
            if device is None:
                if torch and torch.cuda.is_available():
                    self.device = "cuda"
                else:
                    self.device = "cpu"
            else:
                self.device = device
                
            try:
                logger.info(f"[LOADING] Whisper model: {model_size} on {self.device}")
                self.model = whisper.load_model(model_size, device=self.device)
                self.model_size = model_size
                self.is_loaded = True
                logger.info(f"[OK] Whisper model loaded successfully: {model_size} on {self.device}")
                return True
                
            except Exception as e:
                logger.error(f"[ERROR] Failed to load Whisper model: {e}")
                # Try CPU fallback
                if self.device != "cpu":
                    try:
                        logger.info("[FALLBACK] Falling back to CPU...")
                        self.model = whisper.load_model(model_size, device="cpu")
                        self.device = "cpu"
                        self.model_size = model_size
                        self.is_loaded = True
                        logger.info("[OK] Whisper model loaded on CPU fallback")
                        return True
                    except Exception as cpu_error:
                        logger.error(f"[ERROR] CPU fallback also failed: {cpu_error}")
                        
                # Try smaller model
                if model_size != "tiny":
                    try:
                        logger.info("[FALLBACK] Trying smaller 'tiny' model...")
                        self.model = whisper.load_model("tiny", device="cpu")
                        self.device = "cpu"
                        self.model_size = "tiny"
                        self.is_loaded = True
                        logger.info("[OK] Loaded 'tiny' model as fallback")
                        return True
                    except Exception as tiny_error:
                        logger.error(f"[ERROR] Tiny model also failed: {tiny_error}")
                        
                return False
    
    def transcribe(self, audio_path, **kwargs) -> Optional[Dict[str, Any]]:
        """Transcribe audio file using the shared Whisper model"""
        if not self.is_loaded:
            logger.warning("[WARN] Whisper not loaded - attempting lazy initialization")
            if not self.initialize():
                logger.error("[ERROR] Failed to initialize Whisper")
                return None
                
        if not self.model:
            logger.error("[ERROR] No Whisper model available")
            return None
            
        try:
            # Convert Path object to string if needed
            audio_path_str = str(audio_path)
            word_timestamps_enabled = kwargs.get('word_timestamps', False)
            logger.info(f"[TRANSCRIBING] {audio_path_str} (word_timestamps={word_timestamps_enabled})")
            result = self.model.transcribe(audio_path_str, **kwargs)
            
            # Log word-level timing status
            if result and 'segments' in result:
                segments_with_words = sum(1 for s in result['segments'] if s.get('words'))
                logger.info(f"[OK] Transcription completed: {len(result['segments'])} segments, {segments_with_words} with word timing")
            else:
                logger.info("[OK] Transcription completed")
            return result
        except Exception as e:
            logger.error(f"[ERROR] Transcription failed: {e}")
            return None
            
    def transcribe_file(self, audio_path, **kwargs) -> Optional[Dict[str, Any]]:
        """Transcribe audio file using the shared Whisper model (alias for transcribe method)"""
        return self.transcribe(audio_path, **kwargs)
            
    def transcribe_from_array(self, audio_array, sample_rate: int = 16000, **kwargs) -> Optional[Dict[str, Any]]:
        """Transcribe audio from numpy array"""
        if not self.is_loaded:
            logger.warning("[WARN] Whisper not loaded - attempting lazy initialization")
            if not self.initialize():
                logger.error("[ERROR] Failed to initialize Whisper")
                return None
                
        if not self.model:
            logger.error("[ERROR] No Whisper model available")
            return None
            
        try:
            # Save array to temporary file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                import wave
                import numpy as np
                
                # Ensure audio is in the right format
                if audio_array.dtype != np.int16:
                    audio_array = (audio_array * 32767).astype(np.int16)
                    
                # Write WAV file
                with wave.open(tmp_file.name, 'wb') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(sample_rate)
                    wav_file.writeframes(audio_array.tobytes())
                    
                # Transcribe
                result = self.transcribe(tmp_file.name, **kwargs)
                
                # Clean up
                os.unlink(tmp_file.name)
                
                return result
                
        except Exception as e:
            logger.error(f"[ERROR] Array transcription failed: {e}")
            return None
            
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the Whisper service"""
        return {
            "available": WHISPER_AVAILABLE,
            "loaded": self.is_loaded,
            "model_size": self.model_size if self.is_loaded else None,
            "device": self.device if self.is_loaded else None,
            "model_present": self.model is not None
        }
        
    def unload(self):
        """Unload the model to free memory"""
        with self._loading_lock:
            if self.model:
                del self.model
                self.model = None
                self.is_loaded = False
                logger.info("[UNLOADED] Whisper model unloaded")
                
                # Clear CUDA cache if using GPU
                if self.device == "cuda" and torch:
                    torch.cuda.empty_cache()
                    

# Global instance getter
def get_shared_whisper_service() -> SharedWhisperService:
    """Get the shared Whisper service instance"""
    return SharedWhisperService()