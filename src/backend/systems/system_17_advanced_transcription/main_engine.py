"""
Advanced Transcription Engine (System 17) - New Modular Architecture
=====================================================================

High-accuracy speech-to-text system using OpenAI Whisper with GPU acceleration,
multi-language support, word-level timestamps, and quality scoring.
"""

import whisper
import torch
import numpy as np
import logging
import time
import asyncio
import librosa
import soundfile as sf
import yaml
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

# Import base engine
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

# Try multiple import strategies
try:
    from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
except ImportError:
    try:
        from backend.agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
    except ImportError:
        # Fallback to direct import
        import os
        base_engine_path = os.path.join(os.path.dirname(__file__), '..', '..', 'agents', 'ai_ml', 'base_engine.py')
        import importlib.util
        spec = importlib.util.spec_from_file_location("base_engine", base_engine_path)
        base_engine_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(base_engine_module)
        BaseAIEngine = base_engine_module.BaseAIEngine
        ProcessingResult = base_engine_module.ProcessingResult

logger = logging.getLogger(__name__)

@dataclass
class TranscriptionSegment:
    """Represents a single transcription segment"""
    id: int
    start: float
    end: float
    text: str
    confidence: float
    no_speech_prob: float
    words: List[Dict[str, Any]]

@dataclass
class TranscriptionResult:
    """Complete transcription result"""
    text: str
    language: str
    language_probability: float
    segments: List[TranscriptionSegment]
    word_timestamps: List[Dict[str, Any]]
    insights: Dict[str, Any]
    processing_time: float

class AdvancedTranscriptionEngine(BaseAIEngine):
    """
    System 17: Advanced Transcription Engine using Whisper
    
    Features:
    - OpenAI Whisper integration with multiple model sizes
    - GPU acceleration with automatic fallback
    - Multi-language detection and transcription
    - Word-level timestamps for precise editing
    - Quality scoring and confidence metrics
    - Speech pattern analysis
    - Intelligent fallback processing
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Advanced Transcription Engine
        
        Args:
            config: Optional configuration dictionary
        """
        # Load system configuration
        config_path = Path(__file__).parent / 'config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = self._get_default_config()
        
        # Merge with provided config
        if config:
            system_config.update(config)
        
        # Initialize base engine
        super().__init__(
            engine_name="Advanced Transcription Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "17"
        self.system_name = "Advanced Transcription (Whisper)"
        self.version = "2.0.0"
        self.system_type = "audio_processing"
        
        # Model parameters
        self.model_size = self.get_config('whisper.model_size', 'base')
        self.language = self.get_config('whisper.language', 'auto')
        self.device = self._get_device()
        
        # Processing parameters
        self.sample_rate = self.get_config('processing.sample_rate', 16000)
        self.chunk_duration = self.get_config('processing.chunk_duration', 30.0)
        self.min_confidence = self.get_config('quality.min_confidence_threshold', 0.6)
        
        # Initialize models
        self.whisper_model = None
        self.fallback_model = None
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
        logger.info(f"Using device: {self.device}, Model size: {self.model_size}")
    
    async def _load_model(self) -> bool:
        """Load Whisper models"""
        try:
            # Load primary model
            logger.info(f"Loading Whisper model: {self.model_size}")
            self.whisper_model = whisper.load_model(self.model_size, device=self.device)
            
            # Load fallback model (tiny for speed)
            if self.model_size != "tiny":
                logger.info("Loading fallback model (tiny)")
                self.fallback_model = whisper.load_model("tiny", device=self.device)
            
            logger.info("Whisper models loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load Whisper models: {e}")
            # Try CPU fallback
            try:
                logger.info("Attempting CPU fallback")
                self.device = "cpu"
                self.whisper_model = whisper.load_model("tiny", device="cpu")
                return True
            except Exception as e2:
                logger.error(f"CPU fallback failed: {e2}")
                return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data (video path) for transcription
        
        Args:
            input_data: Video file path or path-like object
            **kwargs: Additional processing options
            
        Returns:
            ProcessingResult with transcription data
        """
        # Handle different input types
        if isinstance(input_data, (str, Path)):
            video_path = str(input_data)
        elif hasattr(input_data, 'get') and 'video_path' in input_data:
            video_path = input_data['video_path']
        else:
            return ProcessingResult(
                success=False,
                error=f"Invalid input data type: {type(input_data)}. Expected video path string."
            )
        
        options = kwargs.get('options', {})
        return await self.process_video(video_path, options)
    
    async def process_video(self, video_path: str, options: Optional[Dict[str, Any]] = None) -> ProcessingResult:
        """
        Process video for transcription
        
        Args:
            video_path: Path to the video file
            options: Processing options
            
        Returns:
            ProcessingResult with transcription data
        """
        start_time = time.time()
        
        try:
            # Ensure models are loaded
            if self.whisper_model is None:
                success = await self._load_model()
                if not success:
                    return ProcessingResult(
                        success=False,
                        error="Failed to load Whisper models"
                    )
            
            # Extract audio from video
            audio_data = await self._extract_audio(video_path)
            
            # Perform transcription
            transcription = await self._transcribe_audio(audio_data, options)
            
            # Post-process results
            processed_result = self._post_process_transcription(transcription)
            
            # Generate insights
            insights = self._generate_insights(processed_result)
            
            # Create word timestamps
            word_timestamps = self._extract_word_timestamps(transcription)
            
            processing_time = time.time() - start_time
            
            result_data = {
                'system_id': self.system_id,
                'video_path': video_path,
                'transcription': {
                    'text': processed_result['text'],
                    'language': processed_result['language'],
                    'language_probability': processed_result['language_probability'],
                    'segments': processed_result['segments']
                },
                'word_timestamps': word_timestamps,
                'insights': insights,
                'model_info': {
                    'model_size': self.model_size,
                    'device': self.device
                },
                'processing_time': processing_time
            }
            
            # Update metrics
            if self.metrics_enabled:
                self.metrics['processing_time'].observe(processing_time)
                self.metrics['requests_total'].inc()
                self.metrics['success_total'].inc()
            
            return ProcessingResult(
                success=True,
                data=result_data,
                processing_time=processing_time,
                confidence_score=insights.get('quality_metrics', {}).get('overall_confidence', 0.0)
            )
            
        except Exception as e:
            logger.error(f"Transcription processing failed: {e}")
            if self.metrics_enabled:
                self.metrics['errors_total'].inc()
            
            # Try fallback processing
            return await self._fallback_process(video_path, options)
    
    async def _extract_audio(self, video_path: str) -> np.ndarray:
        """Extract audio from video file"""
        try:
            # Load audio using librosa
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            return audio
        except Exception as e:
            logger.error(f"Audio extraction failed: {e}")
            raise
    
    async def _transcribe_audio(self, audio: np.ndarray, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Perform transcription using Whisper"""
        options = options or {}
        
        # Prepare transcription parameters
        transcribe_options = {
            'language': None if self.language == 'auto' else self.language,
            'task': 'transcribe',
            'verbose': False,
            'word_timestamps': True,
            'initial_prompt': options.get('initial_prompt', None)
        }
        
        # Add temperature scheduling for better accuracy
        if self.get_config('whisper.temperature_scheduling', True):
            transcribe_options['temperature'] = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
        
        # Run transcription
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: self.whisper_model.transcribe(audio, **transcribe_options)
        )
        
        return result
    
    def _post_process_transcription(self, raw_result: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process raw transcription result"""
        processed = {
            'text': raw_result['text'].strip(),
            'language': raw_result.get('language', 'unknown'),
            'language_probability': raw_result.get('language_probability', 0.0),
            'segments': []
        }
        
        # Process segments
        for segment in raw_result.get('segments', []):
            seg_data = {
                'id': segment['id'],
                'start': segment['start'],
                'end': segment['end'],
                'text': segment['text'].strip(),
                'confidence': 1.0 - segment.get('no_speech_prob', 0.0),
                'no_speech_prob': segment.get('no_speech_prob', 0.0),
                'words': segment.get('words', [])
            }
            processed['segments'].append(seg_data)
        
        # Clean transcription text
        processed['text'] = self._clean_text(processed['text'])
        
        return processed
    
    def _clean_text(self, text: str) -> str:
        """Clean transcription text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Fix punctuation spacing
        text = re.sub(r'\s+([.,!?])', r'\1', text)
        text = re.sub(r'([.,!?])\s*([.,!?])', r'\1', text)
        
        # Capitalize sentences
        sentences = re.split(r'([.!?]+)', text)
        cleaned = []
        for i, part in enumerate(sentences):
            if i % 2 == 0 and part:  # Text parts (not punctuation)
                part = part.strip()
                if part:
                    part = part[0].upper() + part[1:] if len(part) > 1 else part.upper()
                cleaned.append(part)
            else:
                cleaned.append(part)
        
        return ''.join(cleaned)
    
    def _extract_word_timestamps(self, transcription: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract word-level timestamps"""
        word_timestamps = []
        
        for segment in transcription.get('segments', []):
            if 'words' in segment:
                for word_info in segment['words']:
                    word_timestamps.append({
                        'word': word_info.get('word', '').strip(),
                        'start': word_info.get('start', 0),
                        'end': word_info.get('end', 0),
                        'probability': word_info.get('probability', 0.0)
                    })
        
        return word_timestamps
    
    def _generate_insights(self, transcription: Dict[str, Any]) -> Dict[str, Any]:
        """Generate transcription insights"""
        text = transcription['text']
        segments = transcription['segments']
        
        # Basic statistics
        words = text.split()
        total_duration = segments[-1]['end'] - segments[0]['start'] if segments else 0
        
        # Quality metrics
        avg_confidence = np.mean([s['confidence'] for s in segments]) if segments else 0
        
        # Speech rate
        speaking_rate = (len(words) / total_duration * 60) if total_duration > 0 else 0
        
        # Filler words
        filler_words = ['um', 'uh', 'like', 'you know', 'so', 'well', 'actually']
        filler_count = sum(text.lower().count(filler) for filler in filler_words)
        
        return {
            'statistics': {
                'total_words': len(words),
                'total_duration': total_duration,
                'total_segments': len(segments),
                'speaking_rate_wpm': round(speaking_rate, 1)
            },
            'quality_metrics': {
                'overall_confidence': round(avg_confidence, 3),
                'language': transcription['language'],
                'language_confidence': round(transcription['language_probability'], 3)
            },
            'content_analysis': {
                'filler_word_count': filler_count,
                'filler_density': round(filler_count / len(words), 3) if words else 0
            }
        }
    
    async def _fallback_process(self, video_path: str, options: Optional[Dict[str, Any]] = None) -> ProcessingResult:
        """Fallback processing with tiny model"""
        try:
            logger.info("Attempting fallback transcription")
            
            # Use fallback model or load tiny model
            if self.fallback_model is None:
                self.fallback_model = whisper.load_model("tiny", device="cpu")
            
            # Extract and transcribe
            audio = await self._extract_audio(video_path)
            result = self.fallback_model.transcribe(audio)
            
            return ProcessingResult(
                success=True,
                data={
                    'system_id': self.system_id,
                    'transcription': {
                        'text': result['text'],
                        'language': result.get('language', 'unknown')
                    },
                    'fallback_mode': True,
                    'model_info': {'model_size': 'tiny', 'device': 'cpu'}
                },
                metadata={'fallback': True}
            )
            
        except Exception as e:
            logger.error(f"Fallback processing failed: {e}")
            return ProcessingResult(
                success=False,
                error=str(e)
            )
    
    def _get_device(self) -> str:
        """Determine best available device"""
        if torch.cuda.is_available():
            return "cuda"
        elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            return "mps"
        else:
            return "cpu"
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'system': {
                'id': '17',
                'name': 'Advanced Transcription (Whisper)',
                'version': '2.0.0'
            },
            'processing': {
                'sample_rate': 16000,
                'chunk_duration': 30.0,
                'batch_size': 1
            },
            'whisper': {
                'model_size': 'base',
                'language': 'auto',
                'temperature_scheduling': True,
                'word_timestamps': True
            },
            'quality': {
                'min_confidence_threshold': 0.6,
                'max_no_speech_prob': 0.8
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """System health check"""
        try:
            model_status = 'loaded' if self.whisper_model is not None else 'not_loaded'
            
            # Check dependencies
            dependencies = {
                'whisper': True,
                'torch': True,
                'librosa': True,
                'device': self.device,
                'cuda_available': torch.cuda.is_available()
            }
            
            return {
                'status': 'healthy' if self.whisper_model else 'degraded',
                'system_id': self.system_id,
                'system_name': self.system_name,
                'version': self.version,
                'model_status': model_status,
                'model_size': self.model_size,
                'dependencies': dependencies,
                'metrics': self._get_metrics_summary() if self.metrics_enabled else {}
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'unhealthy',
                'error': str(e)
            }
    
    def get_capabilities(self) -> Dict[str, Any]:
        """Get system capabilities"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'capabilities': {
                'languages': 'Multi-language (99+ languages)',
                'word_timestamps': True,
                'speaker_diarization': False,
                'real_time': False,
                'batch_processing': True,
                'gpu_acceleration': torch.cuda.is_available(),
                'confidence_scoring': True,
                'quality_metrics': True
            },
            'models': {
                'available': ['tiny', 'base', 'small', 'medium', 'large'],
                'current': self.model_size
            },
            'performance': {
                'real_time_factor': '0.1-0.5x' if self.device == 'cuda' else '0.5-2x',
                'max_duration': '10 hours',
                'recommended_chunk': '30 seconds'
            }
        }

# Auto-registration support
def get_engine_class():
    """Return the engine class for auto-registration"""
    return AdvancedTranscriptionEngine

if __name__ == "__main__":
    # Test initialization
    async def test():
        engine = AdvancedTranscriptionEngine()
        await engine._load_model()
        health = await engine.health_check()
        print(f"Health check: {health}")
        capabilities = engine.get_capabilities()
        print(f"Capabilities: {capabilities}")
    
    asyncio.run(test())