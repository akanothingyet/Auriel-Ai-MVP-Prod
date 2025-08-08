"""
Transcription Engine - Multi-language support with speaker diarization
"""

import os
import json
import wave
import subprocess
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union, Any, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from concurrent.futures import ThreadPoolExecutor
import tempfile
import re

try:
    import whisper
    import torch
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Whisper not available. Install with: pip install openai-whisper")

try:
    from pyannote.audio import Pipeline
    from pyannote.audio.pipelines.speaker_verification import PretrainedSpeakerEmbedding
    PYANNOTE_AVAILABLE = True
except ImportError:
    PYANNOTE_AVAILABLE = False
    if 'logger' not in locals():
        logger = logging.getLogger(__name__)
    logger.warning("pyannote.audio not available. Install with: pip install pyannote-audio")

from backend.core.filesystem import SafePath
from backend.core.platform import Platform
from backend.core.gpu import GPUManager

logger = logging.getLogger(__name__)

@dataclass
class TranscriptionSegment:
    """Transcription segment with timing"""
    text: str
    start_time: float
    end_time: float
    speaker_id: Optional[int] = None
    confidence: Optional[float] = None
    language: Optional[str] = None
    
@dataclass
class TranscriptionResult:
    """Complete transcription result"""
    segments: List[TranscriptionSegment]
    full_text: str
    language: str
    duration: float
    word_count: int
    confidence: float
    speakers_detected: int
    custom_vocabulary_used: List[str]

class TranscriptionEngine:
    """Multi-language transcription engine with advanced features"""
    
    # Supported languages (50+ languages for advanced ASR)
    SUPPORTED_LANGUAGES = {
        'en': 'English', 'es': 'Spanish', 'fr': 'French', 'de': 'German', 
        'it': 'Italian', 'pt': 'Portuguese', 'ru': 'Russian', 'ja': 'Japanese', 
        'ko': 'Korean', 'zh': 'Chinese', 'ar': 'Arabic', 'hi': 'Hindi',
        'nl': 'Dutch', 'pl': 'Polish', 'tr': 'Turkish', 'sv': 'Swedish', 
        'da': 'Danish', 'no': 'Norwegian', 'fi': 'Finnish', 'cs': 'Czech', 
        'he': 'Hebrew', 'th': 'Thai', 'vi': 'Vietnamese', 'id': 'Indonesian',
        'ms': 'Malay', 'tl': 'Filipino', 'uk': 'Ukrainian', 'bg': 'Bulgarian',
        'ro': 'Romanian', 'hu': 'Hungarian', 'hr': 'Croatian', 'sk': 'Slovak',
        'sl': 'Slovenian', 'et': 'Estonian', 'lv': 'Latvian', 'lt': 'Lithuanian',
        'mt': 'Maltese', 'cy': 'Welsh', 'ga': 'Irish', 'is': 'Icelandic',
        'mk': 'Macedonian', 'sq': 'Albanian', 'az': 'Azerbaijani', 'be': 'Belarusian',
        'bn': 'Bengali', 'bs': 'Bosnian', 'ca': 'Catalan', 'eu': 'Basque',
        'gl': 'Galician', 'ka': 'Georgian', 'gu': 'Gujarati', 'ha': 'Hausa',
        'kn': 'Kannada', 'kk': 'Kazakh', 'ml': 'Malayalam', 'mr': 'Marathi',
        'ne': 'Nepali', 'pa': 'Punjabi', 'si': 'Sinhala', 'ta': 'Tamil',
        'te': 'Telugu', 'ur': 'Urdu', 'uz': 'Uzbek', 'zu': 'Zulu'
    }
    
    # All available Whisper model sizes
    MODEL_SIZES = {
        'tiny': {'params': '39M', 'vram': '1GB', 'speed': 'fastest', 'accuracy': 'low'},
        'base': {'params': '74M', 'vram': '1GB', 'speed': 'fast', 'accuracy': 'medium'},
        'small': {'params': '244M', 'vram': '2GB', 'speed': 'medium', 'accuracy': 'good'},
        'medium': {'params': '769M', 'vram': '5GB', 'speed': 'slow', 'accuracy': 'very good'},
        'large': {'params': '1550M', 'vram': '10GB', 'speed': 'slowest', 'accuracy': 'best'},
        'large-v2': {'params': '1550M', 'vram': '10GB', 'speed': 'slowest', 'accuracy': 'best'},
        'large-v3': {'params': '1550M', 'vram': '10GB', 'speed': 'slowest', 'accuracy': 'best'}
    }
    
    def __init__(self, model_size: str = "base", device: str = None, enable_streaming: bool = False):
        self.platform = Platform()
        self.gpu_manager = GPUManager()
        self.safe_path = SafePath()
        
        # Set device
        if device is None:
            if self.gpu_manager.initialize():
                if torch and torch.cuda.is_available():
                    self.device = "cuda"
                elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                    self.device = "mps"  # Apple Silicon GPU
                else:
                    self.device = "cpu"
            else:
                self.device = "cpu"
        else:
            self.device = device
            
        # Validate model size
        if model_size not in self.MODEL_SIZES:
            logger.warning(f"Unknown model size: {model_size}. Using 'base'")
            model_size = "base"
            
        # Initialize Whisper models
        self.model = None
        self.models = {}  # Cache for multiple models
        self.model_size = model_size
        self.enable_streaming = enable_streaming
        
        if WHISPER_AVAILABLE:
            self._load_model()
            
        # Enhanced custom vocabulary with confidence scores
        self.custom_vocabulary = {}
        self.vocabulary_confidence = {}
        
        # Speaker diarization pipeline
        self.diarization_pipeline = None
        if PYANNOTE_AVAILABLE:
            self._load_diarization_pipeline()
        
        # Thread pool for parallel processing
        max_workers = min(4, (os.cpu_count() or 1) // 2)
        self.thread_pool = ThreadPoolExecutor(max_workers=max_workers)
        
        # Streaming configuration
        self.streaming_config = {
            'chunk_duration': 5.0,  # seconds
            'overlap_duration': 1.0,  # seconds
            'vad_threshold': 0.5,  # voice activity detection threshold
            'silence_duration': 2.0  # seconds of silence to trigger segment end
        }
        
        # Performance metrics
        self.performance_metrics = {
            'total_audio_processed': 0.0,
            'total_processing_time': 0.0,
            'average_rtf': 0.0  # Real-time factor
        }
        
    def _load_model(self, model_size: Optional[str] = None):
        """Load Whisper model with caching and multi-model support"""
        model_to_load = model_size or self.model_size
        
        try:
            # Check if model already loaded
            if model_to_load in self.models:
                self.model = self.models[model_to_load]
                logger.info(f"Using cached Whisper model: {model_to_load}")
                return
                
            logger.info(f"Loading Whisper model: {model_to_load} on {self.device}")
            
            # Check available VRAM and recommend optimal model
            if self.device == "cuda" and torch and torch.cuda.is_available():
                try:
                    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
                    optimal_model = self._recommend_model_for_vram(vram_gb)
                    if optimal_model != model_to_load:
                        logger.warning(f"Recommended model {optimal_model} for {vram_gb:.1f}GB VRAM, but loading {model_to_load}")
                except Exception as gpu_error:
                    logger.warning(f"GPU check failed: {gpu_error}, using CPU")
                    self.device = "cpu"
            
            # Try loading model with better error handling
            try:
                logger.info(f"Attempting to load Whisper model '{model_to_load}'...")
                model = whisper.load_model(model_to_load, device=self.device)
            except RuntimeError as e:
                if "CUDA" in str(e) and self.device == "cuda":
                    logger.warning(f"CUDA error, falling back to CPU: {e}")
                    self.device = "cpu"
                    model = whisper.load_model(model_to_load, device="cpu")
                else:
                    raise
            
            # Cache the model
            self.models[model_to_load] = model
            self.model = model
            
            if model_to_load in self.MODEL_SIZES:
                model_info = self.MODEL_SIZES[model_to_load]
                logger.info(f"Successfully loaded {model_to_load} ({model_info['params']}) - {model_info['accuracy']} accuracy")
            else:
                logger.info(f"Successfully loaded {model_to_load} model")
            
        except Exception as e:
            logger.error(f"Error loading Whisper model {model_to_load}: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            
            # Try CPU if not already
            if self.device != "cpu":
                logger.info("Attempting to load on CPU...")
                try:
                    self.device = "cpu"
                    model = whisper.load_model(model_to_load, device="cpu")
                    self.models[model_to_load] = model
                    self.model = model
                    logger.info(f"Successfully loaded {model_to_load} on CPU")
                    return
                except Exception as cpu_error:
                    logger.error(f"CPU loading also failed: {cpu_error}")
            
            # Fallback to smaller model
            if model_to_load != 'tiny':
                logger.info("Attempting fallback to 'tiny' model...")
                self._load_model('tiny')
            else:
                logger.error("Failed to load any Whisper model")
                self.model = None
                
    def _recommend_model_for_vram(self, vram_gb: float) -> str:
        """Recommend optimal model size based on available VRAM"""
        if vram_gb >= 10:
            return 'large-v3'
        elif vram_gb >= 5:
            return 'medium'
        elif vram_gb >= 2:
            return 'small'
        else:
            return 'base'
            
    def switch_model(self, new_model_size: str) -> bool:
        """Switch to a different model size"""
        if new_model_size not in self.MODEL_SIZES:
            logger.error(f"Invalid model size: {new_model_size}")
            return False
            
        try:
            old_model = self.model_size
            self.model_size = new_model_size
            self._load_model(new_model_size)
            logger.info(f"Successfully switched from {old_model} to {new_model_size}")
            return True
        except Exception as e:
            logger.error(f"Failed to switch model: {e}")
            return False
            
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about current model"""
        if not self.model:
            return {}
            
        model_info = self.MODEL_SIZES.get(self.model_size, {})
        return {
            'model_size': self.model_size,
            'device': self.device,
            'parameters': model_info.get('params'),
            'vram_requirement': model_info.get('vram'),
            'speed': model_info.get('speed'),
            'accuracy': model_info.get('accuracy'),
            'languages_supported': len(self.SUPPORTED_LANGUAGES),
            'streaming_enabled': self.enable_streaming,
            'diarization_available': PYANNOTE_AVAILABLE and self.diarization_pipeline is not None
        }
        
    def _load_diarization_pipeline(self):
        """Load pyannote.audio speaker diarization pipeline"""
        try:
            logger.info("Loading speaker diarization pipeline...")
            
            # Load pretrained pipeline for speaker diarization
            # Note: This requires a HuggingFace token for some models
            self.diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=None  # Add HF token if needed
            )
            
            if self.device != "cpu":
                self.diarization_pipeline = self.diarization_pipeline.to(torch.device(self.device))
                
            logger.info("Speaker diarization pipeline loaded successfully")
            
        except Exception as e:
            logger.warning(f"Could not load diarization pipeline: {e}")
            logger.info("Speaker diarization will use simple energy-based method")
            self.diarization_pipeline = None
            
    def transcribe(self, audio_path: Union[str, Path], 
                  language: Optional[str] = None,
                  task: str = "transcribe",
                  enable_timestamps: bool = True,
                  enable_diarization: bool = False) -> Optional[TranscriptionResult]:
        """Transcribe audio file"""
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper model not available")
            return None
            
        audio_path = self.safe_path.validate(audio_path)
        
        try:
            # Transcribe with Whisper
            logger.info(f"Transcribing {audio_path.name}")
            
            options = {
                "task": task,  # "transcribe" or "translate"
                "verbose": False,
                "temperature": 0,
                "compression_ratio_threshold": 2.4,
                "logprob_threshold": -1.0,
                "no_speech_threshold": 0.6,
                "condition_on_previous_text": True,
            }
            
            if language:
                options["language"] = language
                
            # Perform transcription
            result = self.model.transcribe(str(audio_path), **options)
            
            # Process segments
            segments = []
            for segment in result["segments"]:
                # Skip None segments
                if segment is None:
                    logger.warning("Skipping None segment in transcription result")
                    continue
                
                # Validate segment has required fields
                if not all(key in segment for key in ["text", "start", "end"]):
                    logger.warning(f"Skipping malformed segment: {segment}")
                    continue
                
                transcription_segment = TranscriptionSegment(
                    text=segment["text"].strip(),
                    start_time=segment["start"],
                    end_time=segment["end"],
                    confidence=segment.get("avg_logprob", 0)
                )
                
                # Apply custom vocabulary
                transcription_segment.text = self._apply_custom_vocabulary(
                    transcription_segment.text
                )
                
                segments.append(transcription_segment)
                
            # Speaker diarization if enabled
            if enable_diarization:
                segments = self._apply_speaker_diarization(audio_path, segments)
                
            # Add punctuation if needed
            segments = self._improve_punctuation(segments)
            
            # Compile results
            full_text = " ".join(s.text for s in segments)
            word_count = len(full_text.split())
            
            # Get audio duration
            duration = self._get_audio_duration(audio_path)
            
            # Count unique speakers
            speakers = set(s.speaker_id for s in segments if s.speaker_id is not None)
            
            return TranscriptionResult(
                segments=segments,
                full_text=full_text,
                language=result["language"],
                duration=duration,
                word_count=word_count,
                confidence=sum(s.confidence or 0 for s in segments) / len(segments),
                speakers_detected=len(speakers),
                custom_vocabulary_used=list(self.custom_vocabulary.keys())
            )
            
        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            return None
            
    def transcribe_realtime(self, audio_stream, 
                          language: Optional[str] = None,
                          chunk_callback: Optional[callable] = None) -> List[TranscriptionSegment]:
        """Real-time transcription from audio stream"""
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper model not available")
            return []
            
        if not self.enable_streaming:
            logger.error("Streaming not enabled. Initialize with enable_streaming=True")
            return []
            
        segments = []
        chunk_duration = self.streaming_config['chunk_duration']
        overlap_duration = self.streaming_config['overlap_duration']
        
        try:
            import soundfile as sf
            import numpy as np
            from collections import deque
            
            # Buffer for overlapping chunks
            audio_buffer = deque(maxlen=int(16000 * (chunk_duration + overlap_duration)))
            chunk_count = 0
            
            logger.info("Starting real-time transcription...")
            
            while True:
                # Read audio chunk
                try:
                    audio_chunk = next(audio_stream)
                    if audio_chunk is None:
                        break
                        
                    # Add to buffer
                    audio_buffer.extend(audio_chunk)
                    
                    # Process when we have enough audio
                    if len(audio_buffer) >= int(16000 * chunk_duration):
                        # Convert to numpy array
                        audio_data = np.array(list(audio_buffer), dtype=np.float32)
                        
                        # Transcribe chunk
                        chunk_result = self._transcribe_chunk(
                            audio_data, 
                            language, 
                            chunk_count * chunk_duration
                        )
                        
                        if chunk_result:
                            segments.extend(chunk_result)
                            
                            # Call callback with new segments
                            if chunk_callback:
                                chunk_callback(chunk_result)
                                
                        # Remove processed audio (keeping overlap)
                        overlap_samples = int(16000 * overlap_duration)
                        for _ in range(len(audio_buffer) - overlap_samples):
                            audio_buffer.popleft()
                            
                        chunk_count += 1
                        
                except StopIteration:
                    break
                except Exception as e:
                    logger.error(f"Error processing audio chunk: {e}")
                    continue
                    
        except ImportError:
            logger.error("soundfile required for streaming. Install with: pip install soundfile")
            return []
        except Exception as e:
            logger.error(f"Error in real-time transcription: {e}")
            
        logger.info(f"Completed real-time transcription: {len(segments)} segments")
        return segments
        
    def _transcribe_chunk(self, audio_data: np.ndarray, 
                         language: Optional[str], 
                         time_offset: float) -> List[TranscriptionSegment]:
        """Transcribe a single audio chunk"""
        try:
            # Ensure audio is in the right format for Whisper
            if len(audio_data) < 16000:  # Less than 1 second
                return []
                
            # Apply voice activity detection
            if self._is_silence(audio_data):
                return []
                
            # Transcribe with Whisper
            options = {
                "task": "transcribe",
                "verbose": False,
                "temperature": 0,
                "compression_ratio_threshold": 2.4,
                "logprob_threshold": -1.0,
                "no_speech_threshold": 0.6,
                "condition_on_previous_text": False,  # Better for streaming
            }
            
            if language:
                options["language"] = language
                
            result = self.model.transcribe(audio_data, **options)
            
            # Convert segments
            segments = []
            for segment in result["segments"]:
                if segment and segment.get("text", "").strip():
                    transcription_segment = TranscriptionSegment(
                        text=segment["text"].strip(),
                        start_time=segment["start"] + time_offset,
                        end_time=segment["end"] + time_offset,
                        confidence=segment.get("avg_logprob", 0),
                        language=result.get("language")
                    )
                    
                    # Apply custom vocabulary
                    transcription_segment.text = self._apply_custom_vocabulary(
                        transcription_segment.text
                    )
                    
                    segments.append(transcription_segment)
                    
            return segments
            
        except Exception as e:
            logger.error(f"Error transcribing chunk: {e}")
            return []
            
    def _is_silence(self, audio_data: np.ndarray) -> bool:
        """Simple voice activity detection"""
        try:
            # Calculate RMS energy
            rms = np.sqrt(np.mean(audio_data ** 2))
            
            # Check against threshold
            return rms < self.streaming_config['vad_threshold']
            
        except Exception:
            return False
            
    def create_streaming_generator(self, audio_file_path: Union[str, Path],
                                 chunk_size: int = 1024) -> Iterator[np.ndarray]:
        """Create audio stream generator from file for testing streaming"""
        try:
            import soundfile as sf
            
            audio_path = self.safe_path.validate(audio_file_path)
            
            with sf.SoundFile(str(audio_path)) as f:
                while True:
                    data = f.read(chunk_size, dtype='float32')
                    if len(data) == 0:
                        break
                    yield data
                    
        except ImportError:
            logger.error("soundfile required. Install with: pip install soundfile")
        except Exception as e:
            logger.error(f"Error creating stream: {e}")
            
    def benchmark_model(self, test_audio_path: Union[str, Path]) -> Dict[str, float]:
        """Benchmark transcription performance"""
        audio_path = self.safe_path.validate(test_audio_path)
        
        if not audio_path.exists():
            logger.error(f"Test audio file not found: {audio_path}")
            return {}
            
        try:
            import time
            
            # Get audio duration
            duration = self._get_audio_duration(audio_path)
            
            # Benchmark transcription
            start_time = time.time()
            result = self.transcribe(audio_path)
            processing_time = time.time() - start_time
            
            if not result:
                return {}
                
            # Calculate metrics
            rtf = processing_time / duration  # Real-time factor
            words_per_second = result.word_count / processing_time
            
            # Update performance metrics
            self.performance_metrics['total_audio_processed'] += duration
            self.performance_metrics['total_processing_time'] += processing_time
            self.performance_metrics['average_rtf'] = (
                self.performance_metrics['total_processing_time'] / 
                self.performance_metrics['total_audio_processed']
            )
            
            benchmark_results = {
                'audio_duration': duration,
                'processing_time': processing_time,
                'real_time_factor': rtf,
                'words_per_second': words_per_second,
                'accuracy_estimate': result.confidence,
                'model_size': self.model_size,
                'device': self.device
            }
            
            logger.info(f"Benchmark - RTF: {rtf:.2f}, WPS: {words_per_second:.1f}")
            return benchmark_results
            
        except Exception as e:
            logger.error(f"Error benchmarking model: {e}")
            return {}
        
    def _apply_speaker_diarization(self, audio_path: Path, 
                                  segments: List[TranscriptionSegment]) -> List[TranscriptionSegment]:
        """Apply advanced speaker diarization to segments"""
        try:
            if PYANNOTE_AVAILABLE and self.diarization_pipeline is not None:
                return self._apply_pyannote_diarization(audio_path, segments)
            else:
                return self._apply_simple_diarization(segments)
                
        except Exception as e:
            logger.error(f"Error in speaker diarization: {e}")
            # Fallback to simple method
            return self._apply_simple_diarization(segments)
            
    def _apply_pyannote_diarization(self, audio_path: Path, 
                                  segments: List[TranscriptionSegment]) -> List[TranscriptionSegment]:
        """Apply pyannote.audio speaker diarization"""
        try:
            logger.info("Applying pyannote.audio speaker diarization...")
            
            # Run diarization
            diarization_result = self.diarization_pipeline(str(audio_path))
            
            # Create speaker mapping
            speaker_segments = []
            for turn, _, speaker in diarization_result.itertracks(yield_label=True):
                speaker_segments.append({
                    'start': turn.start,
                    'end': turn.end,
                    'speaker': speaker
                })
                
            # Map speakers to transcription segments
            for segment in segments:
                segment.speaker_id = self._find_speaker_for_segment(
                    segment.start_time, segment.end_time, speaker_segments
                )
                
            # Count unique speakers
            unique_speakers = len(set(seg.speaker_id for seg in segments if seg.speaker_id is not None))
            logger.info(f"Identified {unique_speakers} unique speakers")
            
            return segments
            
        except Exception as e:
            logger.error(f"Error in pyannote diarization: {e}")
            return self._apply_simple_diarization(segments)
            
    def _apply_simple_diarization(self, segments: List[TranscriptionSegment]) -> List[TranscriptionSegment]:
        """Apply simple energy-based speaker diarization"""
        logger.info("Applying simple energy-based speaker diarization...")
        
        # Assign speakers based on segment gaps and pause patterns
        current_speaker = 0
        last_end_time = 0
        speaker_count = 0
        
        for i, segment in enumerate(segments):
            # If gap > 2 seconds or significant pause, consider speaker change
            gap = segment.start_time - last_end_time
            
            if gap > 2.0 or (i > 0 and gap > 0.8):
                # Look at context to decide if speaker changed
                if i > 0:
                    # Simple heuristics for speaker change detection
                    prev_text = segments[i-1].text.lower()
                    curr_text = segment.text.lower()
                    
                    # Check for conversation patterns
                    if (any(word in curr_text for word in ['yes', 'no', 'well', 'ok', 'right']) or
                        any(word in prev_text for word in ['what', 'how', 'why', 'when', '?']) or
                        gap > 3.0):
                        current_speaker = (current_speaker + 1) % 4  # Max 4 speakers
                        speaker_count = max(speaker_count, current_speaker + 1)
                        
            segment.speaker_id = current_speaker
            last_end_time = segment.end_time
            
        logger.info(f"Assigned {speaker_count + 1} speakers using simple method")
        return segments
        
    def _find_speaker_for_segment(self, start_time: float, end_time: float, 
                                speaker_segments: List[Dict]) -> Optional[int]:
        """Find the most likely speaker for a transcription segment"""
        segment_center = (start_time + end_time) / 2
        best_overlap = 0
        best_speaker = None
        
        for speaker_seg in speaker_segments:
            # Calculate overlap
            overlap_start = max(start_time, speaker_seg['start'])
            overlap_end = min(end_time, speaker_seg['end'])
            
            if overlap_end > overlap_start:
                overlap = overlap_end - overlap_start
                if overlap > best_overlap:
                    best_overlap = overlap
                    best_speaker = speaker_seg['speaker']
                    
        # Convert speaker label to integer ID
        if best_speaker is not None:
            # Extract speaker number from label (e.g., "SPEAKER_01" -> 1)
            try:
                if isinstance(best_speaker, str):
                    speaker_id = int(best_speaker.split('_')[-1]) if '_' in best_speaker else 0
                else:
                    speaker_id = int(best_speaker)
                return speaker_id
            except (ValueError, IndexError):
                return 0
                
        return 0
        
    def get_speaker_statistics(self, segments: List[TranscriptionSegment]) -> Dict[str, Any]:
        """Get speaker statistics from transcription segments"""
        if not segments:
            return {}
            
        speaker_stats = {}
        total_duration = 0
        
        for segment in segments:
            speaker_id = segment.speaker_id or 0
            duration = segment.end_time - segment.start_time
            
            if speaker_id not in speaker_stats:
                speaker_stats[speaker_id] = {
                    'speaking_time': 0,
                    'word_count': 0,
                    'segment_count': 0,
                    'avg_segment_length': 0
                }
                
            speaker_stats[speaker_id]['speaking_time'] += duration
            speaker_stats[speaker_id]['word_count'] += len(segment.text.split())
            speaker_stats[speaker_id]['segment_count'] += 1
            total_duration += duration
            
        # Calculate percentages and averages
        for speaker_id, stats in speaker_stats.items():
            stats['speaking_percentage'] = (stats['speaking_time'] / total_duration) * 100 if total_duration > 0 else 0
            stats['avg_segment_length'] = stats['speaking_time'] / stats['segment_count'] if stats['segment_count'] > 0 else 0
            stats['words_per_minute'] = (stats['word_count'] / stats['speaking_time']) * 60 if stats['speaking_time'] > 0 else 0
            
        return {
            'total_speakers': len(speaker_stats),
            'total_duration': total_duration,
            'speaker_breakdown': speaker_stats,
            'dominant_speaker': max(speaker_stats.keys(), key=lambda x: speaker_stats[x]['speaking_time']) if speaker_stats else None
        }
        
    def _improve_punctuation(self, segments: List[TranscriptionSegment]) -> List[TranscriptionSegment]:
        """Improve punctuation in transcribed text"""
        for segment in segments:
            text = segment.text
            
            # Basic punctuation rules
            # Capitalize first letter
            if text and text[0].islower():
                text = text[0].upper() + text[1:]
                
            # Add period at end if missing
            if text and not text[-1] in '.!?':
                text += '.'
                
            # Fix common issues
            text = re.sub(r'\s+([,.!?])', r'\1', text)  # Remove space before punctuation
            text = re.sub(r'([,.!?])([a-zA-Z])', r'\1 \2', text)  # Add space after punctuation
            
            segment.text = text
            
        return segments
        
    def add_custom_vocabulary(self, vocabulary: Dict[str, str]):
        """Add custom vocabulary for domain-specific terms"""
        self.custom_vocabulary.update(vocabulary)
        logger.info(f"Added {len(vocabulary)} custom vocabulary terms")
        
    def _apply_custom_vocabulary(self, text: str) -> str:
        """Apply custom vocabulary replacements"""
        for original, replacement in self.custom_vocabulary.items():
            # Case-insensitive replacement
            pattern = re.compile(re.escape(original), re.IGNORECASE)
            text = pattern.sub(replacement, text)
            
        return text
        
    def optimize_for_accuracy(self, audio_path: Union[str, Path]) -> Optional[str]:
        """Pre-process audio for better transcription accuracy"""
        audio_path = self.safe_path.validate(audio_path)
        
        try:
            # Create optimized version
            output_path = audio_path.parent / f"{audio_path.stem}_optimized.wav"
            
            # Apply audio enhancements
            cmd = [
                'ffmpeg',
                '-i', str(audio_path),
                '-af', 'highpass=f=200,lowpass=f=3000,volume=1.5',  # Speech frequency range
                '-ar', '16000',  # Optimal sample rate for speech
                '-ac', '1',  # Mono
                '-y',
                str(output_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0:
                return str(output_path)
            else:
                logger.error(f"Audio optimization failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error optimizing audio: {e}")
            return None
            
    def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds"""
        try:
            with wave.open(str(audio_path), 'rb') as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
                return frames / float(rate)
        except:
            # Fallback to ffprobe
            try:
                cmd = ['ffprobe', '-v', 'error', '-show_entries', 
                      'format=duration', '-of', 'default=nw=1:nk=1', str(audio_path)]
                result = subprocess.run(cmd, capture_output=True, text=True)
                return float(result.stdout.strip())
            except:
                return 0.0
                
    def export_subtitles(self, result: TranscriptionResult, 
                        output_path: Union[str, Path],
                        format: str = "srt") -> bool:
        """Export transcription as subtitles"""
        output_path = self.safe_path.validate(output_path)
        
        try:
            if format == "srt":
                self._export_srt(result, output_path)
            elif format == "vtt":
                self._export_vtt(result, output_path)
            elif format == "ass":
                self._export_ass(result, output_path)
            else:
                logger.error(f"Unsupported subtitle format: {format}")
                return False
                
            logger.info(f"Subtitles exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting subtitles: {e}")
            return False
            
    def _export_srt(self, result: TranscriptionResult, output_path: Path):
        """Export as SRT format"""
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(result.segments, 1):
                # Format timestamps
                start = self._format_timestamp(segment.start_time)
                end = self._format_timestamp(segment.end_time)
                
                # Write SRT entry
                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                
                # Add speaker label if available
                if segment.speaker_id is not None:
                    f.write(f"[Speaker {segment.speaker_id + 1}] ")
                    
                f.write(f"{segment.text}\n\n")
                
    def _export_vtt(self, result: TranscriptionResult, output_path: Path):
        """Export as WebVTT format"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            
            for segment in result.segments:
                # Format timestamps
                start = self._format_timestamp(segment.start_time, vtt=True)
                end = self._format_timestamp(segment.end_time, vtt=True)
                
                # Write VTT entry
                f.write(f"{start} --> {end}\n")
                
                # Add speaker label if available
                if segment.speaker_id is not None:
                    f.write(f"<v Speaker {segment.speaker_id + 1}>")
                    
                f.write(f"{segment.text}\n\n")
                
    def _export_ass(self, result: TranscriptionResult, output_path: Path):
        """Export as Advanced SubStation Alpha format"""
        with open(output_path, 'w', encoding='utf-8') as f:
            # Write ASS header
            f.write("[Script Info]\n")
            f.write("Title: Transcription\n")
            f.write("ScriptType: v4.00+\n\n")
            
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
                   "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                   "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
                   "Alignment, MarginL, MarginR, MarginV, Encoding\n")
            f.write("Style: Default,Arial,20,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,"
                   "0,0,0,0,100,100,0,0,1,2,0,2,10,10,10,1\n\n")
            
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
                   "Effect, Text\n")
            
            for segment in result.segments:
                # Format timestamps for ASS
                start = self._format_timestamp_ass(segment.start_time)
                end = self._format_timestamp_ass(segment.end_time)
                
                speaker = f"Speaker{segment.speaker_id + 1}" if segment.speaker_id else ""
                
                f.write(f"Dialogue: 0,{start},{end},Default,{speaker},0,0,0,,{segment.text}\n")
                
    def _format_timestamp(self, seconds: float, vtt: bool = False) -> str:
        """Format timestamp for subtitles"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        
        if vtt:
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
        else:
            # SRT uses comma for milliseconds
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')
            
    def _format_timestamp_ass(self, seconds: float) -> str:
        """Format timestamp for ASS format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centisecs = int((seconds % 1) * 100)
        
        return f"{hours}:{minutes:02d}:{secs:02d}.{centisecs:02d}"
        
    def batch_transcribe(self, audio_files: List[Union[str, Path]], 
                        **kwargs) -> Dict[str, TranscriptionResult]:
        """Transcribe multiple audio files in parallel"""
        results = {}
        
        # Use thread pool for parallel processing
        futures = []
        for audio_file in audio_files:
            future = self.thread_pool.submit(self.transcribe, audio_file, **kwargs)
            futures.append((audio_file, future))
            
        # Collect results
        for audio_file, future in futures:
            try:
                result = future.result()
                if result:
                    results[str(audio_file)] = result
            except Exception as e:
                logger.error(f"Error transcribing {audio_file}: {e}")
                
        return results
        
    def detect_language(self, audio_path: Union[str, Path]) -> Optional[str]:
        """Detect language of audio"""
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper model not available")
            return None
            
        audio_path = self.safe_path.validate(audio_path)
        
        try:
            # Use first 30 seconds for language detection
            audio = whisper.load_audio(str(audio_path))
            audio = whisper.pad_or_trim(audio)
            
            # Make log-Mel spectrogram
            mel = whisper.log_mel_spectrogram(audio).to(self.model.device)
            
            # Detect language
            _, probs = self.model.detect_language(mel)
            
            # Get most likely language
            language = max(probs, key=probs.get)
            confidence = probs[language]
            
            logger.info(f"Detected language: {language} (confidence: {confidence:.2f})")
            return language
            
        except Exception as e:
            logger.error(f"Error detecting language: {e}")
            return None