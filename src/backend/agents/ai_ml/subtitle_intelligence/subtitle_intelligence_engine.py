"""
Subtitle Intelligence Engine
===========================

Smart subtitle generation with intelligent timing, styling, and optimization for viral content.
Uses Whisper for transcription and advanced NLP for enhancement and viral optimization.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict
import json
from pathlib import Path
import asyncio
from datetime import datetime, timedelta
import re

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logging.warning("Whisper not available. Transcription features will be limited.")

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("Librosa not available. Audio analysis features will be limited.")

try:
    from transformers import pipeline, AutoTokenizer, AutoModel
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available. NLP features will be limited.")

try:
    from backend.core.gpu_manager import GPUManager
    from backend.core.base_model import BaseModel
except ImportError:
    # Fallback implementations
    class GPUManager:
        def get_device(self):
            return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    class BaseModel:
        def __init__(self, config=None, **kwargs):
            self.config = config or {}

logger = logging.getLogger(__name__)


class SubtitleStyle(Enum):
    """Different subtitle styling options."""
    STANDARD = "standard"
    MINIMAL = "minimal"
    BOLD = "bold"
    ANIMATED = "animated"
    HIGHLIGHT = "highlight"
    VIRAL = "viral"
    PLATFORM_OPTIMIZED = "platform_optimized"


class SubtitleTiming(Enum):
    """Subtitle timing strategies."""
    PRECISE = "precise"
    NATURAL = "natural"
    FAST_PACED = "fast_paced"
    DRAMATIC = "dramatic"
    VIRAL_OPTIMIZED = "viral_optimized"


@dataclass
class SubtitleSegment:
    """Represents a single subtitle segment with timing and styling."""
    start_time: float
    end_time: float
    text: str
    confidence: float
    style: SubtitleStyle
    words: List[Dict[str, Any]] = field(default_factory=list)
    emphasis_words: List[str] = field(default_factory=list)
    viral_score: float = 0.0
    engagement_metrics: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SubtitleConfiguration:
    """
    Configuration for subtitle generation with karaoke-style highlighting.
    
    Key Features:
    - Enforces 2-3 words per subtitle line for optimal readability
    - Enables precise word-level timing for karaoke-style highlighting
    - Yellow highlight for currently spoken words, white for completed words
    - Supports viral content optimization and platform-specific styling
    """
    max_chars_per_line: int = 42
    max_lines: int = 2
    min_display_time: float = 1.0
    max_display_time: float = 7.0
    reading_speed_wpm: int = 200
    language: str = "en"
    style: SubtitleStyle = SubtitleStyle.STANDARD
    timing: SubtitleTiming = SubtitleTiming.NATURAL
    viral_optimization: bool = True
    platform_specific: bool = True
    # Karaoke-style highlighting configuration
    max_words_per_chunk: int = 3  # STRICT: Never exceed 3 words per subtitle line
    target_words_per_chunk: int = 2  # Target 2 words for optimal karaoke highlighting
    enable_word_highlighting: bool = True  # Enable precise word-level highlighting


class ViralContentAnalyzer(nn.Module):
    """Neural network for analyzing viral potential of subtitle content."""
    
    def __init__(self, vocab_size: int = 10000, embed_dim: int = 256, hidden_dim: int = 512):
        super().__init__()
        
        self.embedding = nn.Embedding(vocab_size, embed_dim)
        
        # Bidirectional LSTM for sequence modeling
        self.lstm = nn.LSTM(
            embed_dim, hidden_dim, 
            num_layers=2, 
            bidirectional=True, 
            dropout=0.2, 
            batch_first=True
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim * 2,
            num_heads=8,
            dropout=0.1,
            batch_first=True
        )
        
        # Classification layers
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Emphasis detector
        self.emphasis_detector = nn.Sequential(
            nn.Linear(hidden_dim * 2, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass for viral content analysis.
        
        Args:
            x: Input token IDs (batch_size, seq_len)
            
        Returns:
            viral_scores: Viral potential scores
            emphasis_scores: Word emphasis scores
            attention_weights: Attention weights
        """
        # Embedding
        embedded = self.embedding(x)
        
        # LSTM processing
        lstm_out, _ = self.lstm(embedded)
        
        # Attention
        attended, attention_weights = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Global pooling for sentence-level prediction
        pooled = torch.mean(attended, dim=1)
        
        # Predictions
        viral_scores = self.classifier(pooled)
        
        # Word-level emphasis scores
        emphasis_scores = self.emphasis_detector(attended)
        
        return viral_scores, emphasis_scores, attention_weights


class SubtitleIntelligenceEngine(BaseModel):
    """Main engine for intelligent subtitle generation and optimization."""
    
    def __init__(self, config: Optional[Dict] = None, gpu_manager: Optional[GPUManager] = None):
        super().__init__(config)
        
        self.gpu_manager = gpu_manager or GPUManager()
        self.device = self.gpu_manager.get_device()
        
        # Configuration
        self.config = config or {}
        self.subtitle_config = SubtitleConfiguration(**self.config.get('subtitle_config', {}))
        
        # Initialize models
        self._init_whisper_model()
        self._init_nlp_models()
        self._init_viral_analyzer()
        
        # Viral keywords and phrases
        self.viral_keywords = self._load_viral_keywords()
        self.emotion_keywords = self._load_emotion_keywords()
        
        logger.info(f"SubtitleIntelligenceEngine initialized on device: {self.device}")
    
    def _init_whisper_model(self):
        """Initialize Whisper model for transcription."""
        # Use shared Whisper service instead of loading individual model
        from backend.core.shared_whisper_service import get_shared_whisper_service
        self.shared_whisper = get_shared_whisper_service()
        
        model_size = self.config.get('whisper_model', 'base')
        if self.shared_whisper.initialize(model_size, self.device):
            logger.info(f"Using shared Whisper service '{model_size}' for subtitle intelligence")
            self.whisper_model = None  # Don't load individual model
        elif WHISPER_AVAILABLE:
            try:
                logger.warning("Shared Whisper service failed, falling back to individual model")
                self.whisper_model = whisper.load_model(model_size, device=self.device)
                logger.info(f"Whisper model '{model_size}' loaded successfully")
            except Exception as e:
                logger.error(f"Error loading Whisper model: {e}")
                self.whisper_model = None
        else:
            self.whisper_model = None
    
    def _init_nlp_models(self):
        """Initialize NLP models for text analysis."""
        if TRANSFORMERS_AVAILABLE:
            try:
                # Sentiment analysis
                self.sentiment_analyzer = pipeline(
                    "sentiment-analysis",
                    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                # Emotion detection
                self.emotion_analyzer = pipeline(
                    "text-classification",
                    model="j-hartmann/emotion-english-distilroberta-base",
                    device=0 if torch.cuda.is_available() else -1
                )
                
                logger.info("NLP models loaded successfully")
            except Exception as e:
                logger.error(f"Error loading NLP models: {e}")
                self.sentiment_analyzer = None
                self.emotion_analyzer = None
        else:
            self.sentiment_analyzer = None
            self.emotion_analyzer = None
    
    def _init_viral_analyzer(self):
        """Initialize viral content analyzer."""
        try:
            self.viral_analyzer = ViralContentAnalyzer().to(self.device)
            
            # Simple tokenizer for viral analysis
            self.vocab = self._build_vocab()
            
            logger.info("Viral content analyzer initialized")
        except Exception as e:
            logger.error(f"Error initializing viral analyzer: {e}")
            self.viral_analyzer = None
    
    def _build_vocab(self) -> Dict[str, int]:
        """Build simple vocabulary for viral analysis."""
        # Basic vocabulary with common words and viral terms
        common_words = [
            "the", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by",
            "amazing", "incredible", "unbelievable", "shocking", "viral", "trending",
            "wow", "omg", "literally", "actually", "basically", "honestly", "seriously",
            "love", "hate", "like", "dislike", "follow", "subscribe", "share", "comment"
        ]
        
        vocab = {"<UNK>": 0, "<PAD>": 1}
        for i, word in enumerate(common_words, 2):
            vocab[word] = i
        
        return vocab
    
    def _load_viral_keywords(self) -> List[str]:
        """Load viral keywords and phrases."""
        return [
            "amazing", "incredible", "unbelievable", "shocking", "mind-blowing",
            "viral", "trending", "epic", "insane", "crazy", "wild", "awesome",
            "wow", "omg", "literally", "actually", "basically", "honestly",
            "can't believe", "you won't believe", "wait for it", "plot twist",
            "breaking", "exclusive", "secret", "revealed", "exposed", "truth"
        ]
    
    def _load_emotion_keywords(self) -> Dict[str, List[str]]:
        """Load emotion-specific keywords."""
        return {
            "excitement": ["amazing", "incredible", "awesome", "fantastic", "unbelievable"],
            "surprise": ["wow", "omg", "shocking", "unexpected", "plot twist"],
            "urgency": ["breaking", "now", "urgent", "immediate", "quickly"],
            "curiosity": ["secret", "hidden", "revealed", "truth", "mystery"],
            "social": ["share", "tell", "show", "follow", "subscribe", "like"]
        }
    
    async def generate_subtitles(self, audio_path: str, video_path: Optional[str] = None, 
                               transcription_result: Optional[Dict] = None) -> List[SubtitleSegment]:
        """
        Generate intelligent subtitles with viral optimization.
        
        Args:
            audio_path: Path to audio file
            video_path: Optional path to video file for additional context
            transcription_result: Optional pre-existing transcription result with word-level timing
            
        Returns:
            List of optimized subtitle segments with word-level timing for highlighting
        """
        try:
            logger.info(f"Generating subtitles for: {audio_path}")
            
            # Step 1: Get transcription with word-level timing
            if transcription_result:
                logger.info("Using provided transcription result")
                transcription = transcription_result
            else:
                logger.info("Transcribing audio with word-level timing")
                transcription = await self._transcribe_audio_with_word_timing(audio_path)
                
            if not transcription:
                logger.error("No transcription available for subtitle generation")
                return []
            
            # Step 2: Process transcription into word-timed segments  
            raw_segments = self._process_transcription_with_word_timing(transcription)
            
            # Step 3: Create 2-3 second chunks with word-level timing
            chunked_segments = self._create_optimal_word_chunks(raw_segments)
            
            # Step 4: Optimize timing for readability
            timed_segments = self._optimize_subtitle_timing(chunked_segments)
            
            # Step 5: Analyze viral potential and content intelligence
            viral_segments = await self._analyze_viral_potential(timed_segments)
            
            # Step 6: Apply styling and emphasis
            styled_segments = self._apply_intelligent_styling(viral_segments)
            
            # Step 7: Final optimization and validation
            final_segments = self._final_optimization_with_highlighting(styled_segments)
            
            logger.info(f"Generated {len(final_segments)} subtitle segments with word-level timing")
            return final_segments
            
        except Exception as e:
            logger.error(f"Error generating subtitles: {e}")
            return []
    
    async def _transcribe_audio_with_word_timing(self, audio_path: str) -> Optional[Dict]:
        """Transcribe audio using Whisper with enhanced word-level timing."""
        # Check if we have access to Whisper (shared service or fallback model)
        if not (hasattr(self, 'shared_whisper') and self.shared_whisper.is_loaded) and not self.whisper_model:
            logger.warning("Whisper model not available (neither shared service nor fallback)")
            return None
        
        try:
            # Use shared Whisper service if available
            if hasattr(self, 'shared_whisper') and self.shared_whisper.is_loaded:
                result = self.shared_whisper.transcribe(
                    audio_path,
                    word_timestamps=True,
                    language=self.subtitle_config.language,
                    temperature=0,  # Deterministic output
                    compression_ratio_threshold=2.4,
                )
            elif self.whisper_model:
                # Load and transcribe audio with word-level timestamps using fallback model
                result = self.whisper_model.transcribe(
                    audio_path,
                    word_timestamps=True,
                    language=self.subtitle_config.language,
                    temperature=0,  # Deterministic output
                    compression_ratio_threshold=2.4,
                logprob_threshold=-1.0,
                no_speech_threshold=0.6,
                condition_on_previous_text=True
            )
            
            logger.info(f"Transcribed audio with {len(result.get('segments', []))} segments")
            return result
            
        except Exception as e:
            logger.error(f"Error transcribing audio with word timing: {e}")
            return None
    
    async def _transcribe_audio(self, audio_path: str) -> Optional[Dict]:
        """Legacy transcribe audio method - calls new word timing version."""
        return await self._transcribe_audio_with_word_timing(audio_path)
    
    def _process_transcription_with_word_timing(self, result: Dict) -> List[Dict]:
        """Process Whisper transcription result preserving word-level timing."""
        processed_segments = []
        
        try:
            for segment in result.get('segments', []):
                if not segment:
                    continue
                    
                # Extract segment information
                segment_data = {
                    'text': segment['text'].strip(),
                    'start_time': segment['start'],
                    'end_time': segment['end'],
                    'confidence': segment.get('avg_logprob', 0.0),
                    'words': []
                }
                
                # Extract word-level timing if available
                if 'words' in segment and segment['words']:
                    for word_info in segment['words']:
                        if word_info and 'word' in word_info:
                            word_data = {
                                'word': word_info['word'].strip(),
                                'start': word_info.get('start', segment_data['start_time']),
                                'end': word_info.get('end', segment_data['end_time']),
                                'probability': word_info.get('probability', 0.0)
                            }
                            segment_data['words'].append(word_data)
                else:
                    # Fallback: estimate word timing if not available
                    words = segment_data['text'].split()
                    if words:
                        duration = segment_data['end_time'] - segment_data['start_time']
                        word_duration = duration / len(words)
                        
                        for i, word in enumerate(words):
                            word_start = segment_data['start_time'] + (i * word_duration)
                            word_end = word_start + word_duration
                            
                            word_data = {
                                'word': word,
                                'start': word_start,
                                'end': word_end,
                                'probability': 0.5  # Estimated
                            }
                            segment_data['words'].append(word_data)
                
                processed_segments.append(segment_data)
                
        except Exception as e:
            logger.error(f"Error processing transcription with word timing: {e}")
        
        return processed_segments
    
    def _create_optimal_word_chunks(self, processed_segments: List[Dict]) -> List[SubtitleSegment]:
        """Create optimal 2-3 word subtitle chunks with precise word-level timing for karaoke-style highlighting."""
        chunks = []
        
        # Configuration for optimal chunking - PRIORITIZE WORD COUNT OVER DURATION
        target_words_per_chunk = 2    # Target 2 words per chunk for optimal readability
        max_words_per_chunk = 3       # Maximum 3 words per chunk - STRICT LIMIT
        min_words_per_chunk = 1       # Minimum 1 word per chunk (for short words/names)
        max_duration = 4.0            # Maximum 4 seconds per chunk (allow longer for fewer words)
        min_duration = 0.5            # Minimum 0.5 seconds per chunk
        
        try:
            # Collect all words from all segments
            all_words = []
            for segment in processed_segments:
                for word in segment['words']:
                    all_words.append({
                        'word': word['word'],
                        'start': word['start'],
                        'end': word['end'],
                        'probability': word['probability'],
                        'segment_confidence': segment['confidence']
                    })
            
            if not all_words:
                logger.warning("No words found for chunking")
                return chunks
            
            # Sort words by start time
            all_words.sort(key=lambda x: x['start'])
            
            # Create chunks
            current_chunk_words = []
            current_chunk_start = None
            
            for word in all_words:
                # Initialize first chunk
                if not current_chunk_words:
                    current_chunk_start = word['start']
                    current_chunk_words = [word]
                    continue
                
                # Calculate potential duration if we add this word
                potential_duration = word['end'] - current_chunk_start
                
                # Decide whether to end current chunk - PRIORITIZE WORD COUNT
                should_end_chunk = (
                    len(current_chunk_words) >= max_words_per_chunk or  # STRICT: Never exceed 3 words
                    (len(current_chunk_words) >= target_words_per_chunk and potential_duration > max_duration) or  # 2+ words AND too long
                    (len(current_chunk_words) >= min_words_per_chunk and potential_duration > max_duration * 1.5)  # Emergency duration cutoff
                )
                
                if should_end_chunk:
                    # Create chunk from current words
                    chunk = self._create_subtitle_segment_from_words(current_chunk_words, current_chunk_start)
                    if chunk:
                        chunks.append(chunk)
                    
                    # Start new chunk
                    current_chunk_start = word['start']
                    current_chunk_words = [word]
                else:
                    # Add word to current chunk
                    current_chunk_words.append(word)
            
            # Handle remaining words
            if current_chunk_words:
                chunk = self._create_subtitle_segment_from_words(current_chunk_words, current_chunk_start)
                if chunk:
                    chunks.append(chunk)
            
            logger.info(f"Created {len(chunks)} optimal word chunks")
            
        except Exception as e:
            logger.error(f"Error creating optimal word chunks: {e}")
        
        return chunks
    
    def _create_subtitle_segment_from_words(self, words: List[Dict], chunk_start: float) -> Optional[SubtitleSegment]:
        """Create SubtitleSegment from a list of words with timing."""
        if not words:
            return None
        
        try:
            # Calculate chunk properties
            chunk_end = words[-1]['end']
            chunk_text = ' '.join([word['word'].strip() for word in words])
            avg_confidence = sum([word.get('probability', 0.0) for word in words]) / len(words)
            
            # Create word timing data for highlighting
            word_timings = []
            for word in words:
                word_timings.append({
                    'word': word['word'].strip(),
                    'start': word['start'] - chunk_start,  # Relative to chunk start
                    'end': word['end'] - chunk_start,
                    'absolute_start': word['start'],
                    'absolute_end': word['end'],
                    'probability': word.get('probability', 0.0)
                })
            
            # Create subtitle segment
            segment = SubtitleSegment(
                start_time=chunk_start,
                end_time=chunk_end,
                text=chunk_text,
                confidence=avg_confidence,
                style=self.subtitle_config.style,
                words=word_timings,
                metadata={
                    'source': 'whisper_word_timed',
                    'chunk_type': 'word_optimal',
                    'chunk_duration': chunk_end - chunk_start,
                    'word_count': len(words),
                    'highlighting_enabled': True,
                    'generated_by': 'subtitle_intelligence_engine_v2'
                }
            )
            
            return segment
            
        except Exception as e:
            logger.error(f"Error creating subtitle segment from words: {e}")
            return None
    
    def _optimize_subtitle_timing(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Optimize subtitle timing for better readability while preserving word timing."""
        optimized_segments = []
        
        for segment in segments:
            try:
                # Calculate reading time requirements
                text_length = len(segment.text)
                reading_time = (text_length / 5) * (60 / self.subtitle_config.reading_speed_wpm)
                
                # Apply timing strategy adjustments
                if self.subtitle_config.timing == SubtitleTiming.FAST_PACED:
                    reading_time *= 0.8
                elif self.subtitle_config.timing == SubtitleTiming.DRAMATIC:
                    reading_time *= 1.2
                elif self.subtitle_config.timing == SubtitleTiming.VIRAL_OPTIMIZED:
                    reading_time *= 0.9
                elif self.subtitle_config.timing == SubtitleTiming.NATURAL:
                    reading_time *= 1.0
                
                # Ensure minimum and maximum display times
                current_duration = segment.end_time - segment.start_time
                optimal_duration = max(
                    self.subtitle_config.min_display_time,
                    min(self.subtitle_config.max_display_time, reading_time)
                )
                
                # Only adjust if significantly different and won't break word timing
                if abs(current_duration - optimal_duration) > 0.5:
                    # Extend or compress timing while keeping word relationships intact
                    if optimal_duration > current_duration:
                        # Extend end time
                        segment.end_time = segment.start_time + optimal_duration
                    # Note: We don't compress timing as it would break word timing accuracy
                
                # Update metadata
                segment.metadata['timing_optimized'] = True
                segment.metadata['optimal_duration'] = optimal_duration
                segment.metadata['reading_time_calculated'] = reading_time
                
                optimized_segments.append(segment)
                
            except Exception as e:
                logger.error(f"Error optimizing timing for segment: {e}")
                optimized_segments.append(segment)  # Keep original
        
        return optimized_segments
    
    def _apply_intelligent_styling(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Apply intelligent styling based on content analysis and viral potential."""
        for segment in segments:
            try:
                # Apply viral-based styling
                if segment.viral_score > 0.8:
                    segment.style = SubtitleStyle.VIRAL
                elif segment.viral_score > 0.6:
                    segment.style = SubtitleStyle.HIGHLIGHT
                elif segment.viral_score > 0.4:
                    segment.style = SubtitleStyle.BOLD
                elif len(segment.emphasis_words) > 2:
                    segment.style = SubtitleStyle.ANIMATED
                else:
                    segment.style = SubtitleStyle.STANDARD
                
                # Platform-specific optimizations
                if self.subtitle_config.platform_specific:
                    segment.style = SubtitleStyle.PLATFORM_OPTIMIZED
                
                # Update metadata for styling
                segment.metadata['styling_applied'] = True
                segment.metadata['style_reason'] = f"viral_score_{segment.viral_score:.2f}"
                
            except Exception as e:
                logger.error(f"Error applying intelligent styling: {e}")
        
        return segments
    
    def _final_optimization_with_highlighting(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Final optimization while preserving highlighting capabilities."""
        optimized = []
        
        for segment in segments:
            try:
                # Skip very low confidence segments
                if segment.confidence < -2.5:  # Whisper log probability threshold
                    logger.debug(f"Skipping low confidence segment: {segment.confidence}")
                    continue
                
                # Skip very short text segments
                if len(segment.text.strip()) < 2:
                    logger.debug("Skipping very short segment")
                    continue
                
                # Ensure word timing data integrity
                if segment.words:
                    # Validate word timing data
                    valid_words = []
                    for word_data in segment.words:
                        if (isinstance(word_data, dict) and 
                            'word' in word_data and 
                            'start' in word_data and 
                            'end' in word_data):
                            valid_words.append(word_data)
                    
                    segment.words = valid_words
                    
                    # Update highlighting metadata
                    segment.metadata['word_count_validated'] = len(valid_words)
                    segment.metadata['highlighting_ready'] = len(valid_words) > 0
                
                # Final quality check
                segment.metadata['final_optimization_applied'] = True
                segment.metadata['quality_score'] = self._calculate_segment_quality_score(segment)
                
                optimized.append(segment)
                
            except Exception as e:
                logger.error(f"Error in final optimization: {e}")
                # Keep the segment but mark as unoptimized
                segment.metadata['optimization_error'] = str(e)
                optimized.append(segment)
        
        logger.info(f"Final optimization: {len(optimized)} segments ready for highlighting")
        return optimized
    
    def _calculate_segment_quality_score(self, segment: SubtitleSegment) -> float:
        """Calculate a quality score for the subtitle segment."""
        try:
            score = 0.0
            
            # Confidence score (0-0.3)
            confidence_normalized = max(0, min(1, (segment.confidence + 1) / 2))  # Normalize Whisper logprob
            score += confidence_normalized * 0.3
            
            # Length appropriateness (0-0.2)
            text_len = len(segment.text)
            if 10 <= text_len <= 60:  # Good length range
                score += 0.2
            elif 5 <= text_len <= 80:  # Acceptable range
                score += 0.1
            
            # Duration appropriateness (0-0.2)
            duration = segment.end_time - segment.start_time
            if 1.0 <= duration <= 3.5:  # Good duration range
                score += 0.2
            elif 0.5 <= duration <= 5.0:  # Acceptable range
                score += 0.1
            
            # Word timing availability (0-0.2)
            if segment.words and len(segment.words) > 0:
                score += 0.2
            
            # Viral potential (0-0.1)
            score += segment.viral_score * 0.1
            
            return score
            
        except Exception:
            return 0.5  # Default moderate score
    
    def _process_transcription(self, result: Dict) -> List[SubtitleSegment]:
        """Process Whisper transcription into subtitle segments with word-level chunking."""
        segments = []
        
        try:
            for segment in result.get('segments', []):
                # Extract basic information
                start_time = segment['start']
                end_time = segment['end']
                text = segment['text'].strip()
                confidence = segment.get('avg_logprob', 0.0)
                
                # Extract word-level timing if available
                words = []
                if 'words' in segment:
                    for word_info in segment['words']:
                        words.append({
                            'word': word_info['word'],
                            'start': word_info['start'],
                            'end': word_info['end'],
                            'probability': word_info.get('probability', 0.0)
                        })
                
                # Create subtitle segments with 2-3 second chunking
                if words:
                    chunked_segments = self._create_word_chunks(words, confidence, segment)
                    segments.extend(chunked_segments)
                else:
                    # Fallback for segments without word timing
                    subtitle_segment = SubtitleSegment(
                        start_time=start_time,
                        end_time=end_time,
                        text=text,
                        confidence=confidence,
                        style=self.subtitle_config.style,
                        words=words,
                        metadata={'source': 'whisper', 'chunk_type': 'fallback'}
                    )
                    segments.append(subtitle_segment)
            
        except Exception as e:
            logger.error(f"Error processing transcription: {e}")
        
        return segments
    
    def _create_word_chunks(self, words: List[Dict], confidence: float, segment: Dict) -> List[SubtitleSegment]:
        """Create 2-3 word subtitle chunks with precise word-level timing for karaoke-style highlighting."""
        chunks = []
        current_chunk_words = []
        current_chunk_start = None
        target_words_per_chunk = 2   # Target 2 words per chunk
        max_words_per_chunk = 3      # Maximum 3 words per chunk - STRICT LIMIT
        max_chunk_duration = 4.0     # Maximum 4 seconds per chunk (flexible for fewer words)
        
        for word in words:
            word_start = word['start']
            word_end = word['end']
            
            # Start new chunk if this is the first word
            if current_chunk_start is None:
                current_chunk_start = word_start
                current_chunk_words = [word]
                continue
            
            # Calculate current chunk duration if we add this word
            potential_duration = word_end - current_chunk_start
            
            # Check if we should end the current chunk - PRIORITIZE WORD COUNT FOR KARAOKE STYLE
            should_end_chunk = (
                len(current_chunk_words) >= max_words_per_chunk or  # STRICT: Never exceed 3 words
                (len(current_chunk_words) >= target_words_per_chunk and potential_duration > max_chunk_duration)  # 2+ words AND too long
            )
            
            if should_end_chunk and current_chunk_words:
                # Create chunk from current words
                chunk_end = current_chunk_words[-1]['end']
                chunk_text = ' '.join([w['word'].strip() for w in current_chunk_words])
                
                # Add word-level highlighting metadata
                word_timings = []
                for w in current_chunk_words:
                    word_timings.append({
                        'word': w['word'].strip(),
                        'start': w['start'] - current_chunk_start,  # Relative to chunk start
                        'end': w['end'] - current_chunk_start,
                        'absolute_start': w['start'],
                        'absolute_end': w['end'],
                        'probability': w.get('probability', 0.0)
                    })
                
                chunk = SubtitleSegment(
                    start_time=current_chunk_start,
                    end_time=chunk_end,
                    text=chunk_text,
                    confidence=confidence,
                    style=self.subtitle_config.style,
                    words=word_timings,
                    metadata={
                        'source': 'whisper',
                        'chunk_type': 'word_timed',
                        'chunk_duration': chunk_end - current_chunk_start,
                        'word_count': len(current_chunk_words),
                        'segment_id': segment.get('id'),
                        'highlighting_enabled': True
                    }
                )
                chunks.append(chunk)
                
                # Start new chunk with current word
                current_chunk_start = word_start
                current_chunk_words = [word]
            else:
                # Add word to current chunk
                current_chunk_words.append(word)
        
        # Handle remaining words
        if current_chunk_words and current_chunk_start is not None:
            chunk_end = current_chunk_words[-1]['end']
            chunk_text = ' '.join([w['word'].strip() for w in current_chunk_words])
            
            word_timings = []
            for w in current_chunk_words:
                word_timings.append({
                    'word': w['word'].strip(),
                    'start': w['start'] - current_chunk_start,
                    'end': w['end'] - current_chunk_start,
                    'absolute_start': w['start'],
                    'absolute_end': w['end'],
                    'probability': w.get('probability', 0.0)
                })
            
            chunk = SubtitleSegment(
                start_time=current_chunk_start,
                end_time=chunk_end,
                text=chunk_text,
                confidence=confidence,
                style=self.subtitle_config.style,
                words=word_timings,
                metadata={
                    'source': 'whisper',
                    'chunk_type': 'word_timed',
                    'chunk_duration': chunk_end - current_chunk_start,
                    'word_count': len(current_chunk_words),
                    'segment_id': segment.get('id'),
                    'highlighting_enabled': True
                }
            )
            chunks.append(chunk)
        
        return chunks
    
    def _optimize_timing(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Optimize subtitle timing based on configuration."""
        optimized = []
        
        for segment in segments:
            # Calculate optimal timing based on reading speed
            text_length = len(segment.text)
            reading_time = (text_length / 5) * (60 / self.subtitle_config.reading_speed_wpm)
            
            # Apply timing strategy
            if self.subtitle_config.timing == SubtitleTiming.FAST_PACED:
                reading_time *= 0.8
            elif self.subtitle_config.timing == SubtitleTiming.DRAMATIC:
                reading_time *= 1.2
            elif self.subtitle_config.timing == SubtitleTiming.VIRAL_OPTIMIZED:
                reading_time *= 0.9
            
            # Ensure within bounds
            duration = segment.end_time - segment.start_time
            optimal_duration = max(
                self.subtitle_config.min_display_time,
                min(self.subtitle_config.max_display_time, reading_time)
            )
            
            # Adjust timing if needed
            if duration < optimal_duration:
                # Extend end time
                segment.end_time = segment.start_time + optimal_duration
            
            # Split long segments if needed
            if len(segment.text) > self.subtitle_config.max_chars_per_line * self.subtitle_config.max_lines:
                split_segments = self._split_long_segment(segment)
                optimized.extend(split_segments)
            else:
                optimized.append(segment)
        
        return optimized
    
    def _split_long_segment(self, segment: SubtitleSegment) -> List[SubtitleSegment]:
        """Split long subtitle segments into smaller ones."""
        words = segment.text.split()
        if len(words) <= 4:  # Don't split very short segments
            return [segment]
        
        # Calculate split points
        mid_point = len(words) // 2
        
        # Try to split at natural breaks
        split_indices = [i for i, word in enumerate(words) if word.endswith(('.', '!', '?', ','))]
        
        if split_indices:
            # Find split point closest to middle
            split_point = min(split_indices, key=lambda x: abs(x - mid_point))
        else:
            split_point = mid_point
        
        # Create two segments
        first_words = words[:split_point + 1]
        second_words = words[split_point + 1:]
        
        duration = segment.end_time - segment.start_time
        first_duration = duration * (len(first_words) / len(words))
        
        first_segment = SubtitleSegment(
            start_time=segment.start_time,
            end_time=segment.start_time + first_duration,
            text=' '.join(first_words),
            confidence=segment.confidence,
            style=segment.style,
            metadata=segment.metadata.copy()
        )
        
        second_segment = SubtitleSegment(
            start_time=segment.start_time + first_duration,
            end_time=segment.end_time,
            text=' '.join(second_words),
            confidence=segment.confidence,
            style=segment.style,
            metadata=segment.metadata.copy()
        )
        
        return [first_segment, second_segment]
    
    async def _analyze_viral_potential(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Analyze and score viral potential of subtitle segments."""
        for segment in segments:
            try:
                # Basic viral keyword matching
                viral_score = self._calculate_keyword_viral_score(segment.text)
                
                # Sentiment analysis
                if self.sentiment_analyzer:
                    sentiment = self.sentiment_analyzer(segment.text)[0]
                    sentiment_score = sentiment['score'] if sentiment['label'] in ['POSITIVE', 'LABEL_2'] else 0.0
                    viral_score += sentiment_score * 0.3
                
                # Emotion analysis
                if self.emotion_analyzer:
                    emotions = self.emotion_analyzer(segment.text)
                    if emotions:
                        emotion = emotions[0]
                        if emotion['label'] in ['joy', 'surprise', 'excitement']:
                            viral_score += emotion['score'] * 0.2
                
                # Neural network analysis
                if self.viral_analyzer:
                    nn_score = await self._get_neural_viral_score(segment.text)
                    viral_score += nn_score * 0.3
                
                # Normalize viral score
                segment.viral_score = min(1.0, viral_score)
                
                # Identify emphasis words
                segment.emphasis_words = self._identify_emphasis_words(segment.text)
                
                # Update engagement metrics
                segment.engagement_metrics.update({
                    'viral_potential': segment.viral_score,
                    'emphasis_count': len(segment.emphasis_words),
                    'text_length': len(segment.text),
                    'word_count': len(segment.text.split())
                })
                
            except Exception as e:
                logger.error(f"Error analyzing viral potential: {e}")
                segment.viral_score = 0.0
        
        return segments
    
    def _calculate_keyword_viral_score(self, text: str) -> float:
        """Calculate viral score based on keyword matching."""
        text_lower = text.lower()
        score = 0.0
        
        # Check for viral keywords
        for keyword in self.viral_keywords:
            if keyword in text_lower:
                score += 0.1
        
        # Check for emotion keywords
        for emotion, keywords in self.emotion_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    score += 0.05
        
        # Check for engagement patterns
        engagement_patterns = [
            r'\b(you|your)\b',  # Direct address
            r'[!]{2,}',         # Multiple exclamations
            r'[?]',             # Questions
            r'\b(now|today|urgent)\b',  # Urgency
            r'\b(free|secret|hack)\b'   # Attention grabbers
        ]
        
        for pattern in engagement_patterns:
            if re.search(pattern, text_lower):
                score += 0.05
        
        return score
    
    async def _get_neural_viral_score(self, text: str) -> float:
        """Get viral score from neural network."""
        try:
            # Tokenize text
            tokens = self._tokenize_text(text)
            if not tokens:
                return 0.0
            
            # Convert to tensor
            token_ids = torch.LongTensor([tokens]).to(self.device)
            
            # Get prediction
            with torch.no_grad():
                viral_scores, _, _ = self.viral_analyzer(token_ids)
                return float(viral_scores[0].cpu().numpy())
                
        except Exception as e:
            logger.error(f"Error getting neural viral score: {e}")
            return 0.0
    
    def _tokenize_text(self, text: str) -> List[int]:
        """Simple tokenization for viral analysis."""
        words = text.lower().split()
        tokens = []
        
        for word in words:
            # Clean word
            word = re.sub(r'[^\w]', '', word)
            if word:
                token_id = self.vocab.get(word, self.vocab["<UNK>"])
                tokens.append(token_id)
        
        return tokens
    
    def _identify_emphasis_words(self, text: str) -> List[str]:
        """Identify words that should be emphasized."""
        words = text.split()
        emphasis_words = []
        
        for word in words:
            word_clean = re.sub(r'[^\w]', '', word.lower())
            
            # Check if word is in viral keywords
            if word_clean in self.viral_keywords:
                emphasis_words.append(word)
            
            # Check for emotion keywords
            for keywords in self.emotion_keywords.values():
                if word_clean in keywords:
                    emphasis_words.append(word)
                    break
            
            # Check for capitalized words (excluding first word)
            if word.isupper() and len(word) > 1:
                emphasis_words.append(word)
        
        return emphasis_words
    
    def _apply_styling(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Apply styling based on viral potential and configuration."""
        for segment in segments:
            # Adjust style based on viral potential
            if segment.viral_score > 0.7:
                segment.style = SubtitleStyle.VIRAL
            elif segment.viral_score > 0.5:
                segment.style = SubtitleStyle.HIGHLIGHT
            elif len(segment.emphasis_words) > 0:
                segment.style = SubtitleStyle.BOLD
            
            # Platform-specific optimizations
            if self.subtitle_config.platform_specific:
                segment.style = SubtitleStyle.PLATFORM_OPTIMIZED
        
        return segments
    
    def _final_optimization(self, segments: List[SubtitleSegment]) -> List[SubtitleSegment]:
        """Final optimization and cleanup."""
        optimized = []
        
        for segment in segments:
            # Skip very low confidence segments
            if segment.confidence < -2.0:  # Whisper log probability threshold
                continue
            
            # Skip very short segments
            if len(segment.text.strip()) < 3:
                continue
            
            # Merge very short duration segments with adjacent ones
            if segment.end_time - segment.start_time < 0.5 and optimized:
                last_segment = optimized[-1]
                if segment.start_time - last_segment.end_time < 1.0:
                    # Merge with previous segment
                    last_segment.end_time = segment.end_time
                    last_segment.text += " " + segment.text
                    last_segment.viral_score = max(last_segment.viral_score, segment.viral_score)
                    continue
            
            optimized.append(segment)
        
        return optimized
    
    def export_subtitles(self, segments: List[SubtitleSegment], format: str = "srt") -> str:
        """Export subtitles in various formats."""
        if format.lower() == "srt":
            return self._export_srt(segments)
        elif format.lower() == "vtt":
            return self._export_vtt(segments)
        elif format.lower() == "json":
            return self._export_json(segments)
        elif format.lower() == "ass":
            return self.export_ass_with_karaoke(segments)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _export_srt(self, segments: List[SubtitleSegment]) -> str:
        """Export subtitles in SRT format."""
        srt_content = []
        
        for i, segment in enumerate(segments, 1):
            start_time = self._format_srt_time(segment.start_time)
            end_time = self._format_srt_time(segment.end_time)
            
            # Format text with emphasis
            text = self._format_text_with_emphasis(segment)
            
            srt_content.append(f"{i}")
            srt_content.append(f"{start_time} --> {end_time}")
            srt_content.append(text)
            srt_content.append("")  # Empty line between segments
        
        return "\n".join(srt_content)
    
    def _export_vtt(self, segments: List[SubtitleSegment]) -> str:
        """Export subtitles in WebVTT format."""
        vtt_content = ["WEBVTT", ""]
        
        for segment in segments:
            start_time = self._format_vtt_time(segment.start_time)
            end_time = self._format_vtt_time(segment.end_time)
            
            # Format text with emphasis and styling
            text = self._format_text_with_emphasis(segment, format="vtt")
            
            vtt_content.append(f"{start_time} --> {end_time}")
            vtt_content.append(text)
            vtt_content.append("")
        
        return "\n".join(vtt_content)
    
    def _export_json(self, segments: List[SubtitleSegment]) -> str:
        """Export subtitles in JSON format."""
        json_data = {
            "subtitles": [],
            "config": {
                "style": self.subtitle_config.style.value,
                "timing": self.subtitle_config.timing.value,
                "language": self.subtitle_config.language
            },
            "metadata": {
                "total_segments": len(segments),
                "avg_viral_score": np.mean([s.viral_score for s in segments]) if segments else 0.0,
                "generated_at": datetime.now().isoformat()
            }
        }
        
        for segment in segments:
            segment_data = {
                "start_time": segment.start_time,
                "end_time": segment.end_time,
                "text": segment.text,
                "confidence": segment.confidence,
                "style": segment.style.value,
                "viral_score": segment.viral_score,
                "emphasis_words": segment.emphasis_words,
                "engagement_metrics": segment.engagement_metrics,
                "words": segment.words,
                "metadata": segment.metadata
            }
            json_data["subtitles"].append(segment_data)
        
        return json.dumps(json_data, indent=2)
    
    def export_for_frontend(self, segments: List[SubtitleSegment]) -> Dict[str, Any]:
        """Export subtitles in frontend-compatible format with enhanced word-level highlighting."""
        return {
            "subtitle_chunks": [
                {
                    "id": f"chunk_{i}",
                    "start_time": segment.start_time,
                    "end_time": segment.end_time,
                    "duration": segment.end_time - segment.start_time,
                    "text": segment.text,
                    "confidence": segment.confidence,
                    "words": segment.words,  # Contains precise word-level timing for highlighting
                    "style": {
                        "base_color": "white",
                        "highlight_color": "yellow",
                        "font_size": "18px",
                        "font_weight": "bold" if segment.style in [SubtitleStyle.BOLD, SubtitleStyle.VIRAL] else "normal",
                        "position": "bottom",
                        "background": "rgba(0, 0, 0, 0.8)",
                        "border_radius": "4px",
                        "padding": "8px 12px",
                        "text_shadow": "2px 2px 4px rgba(0, 0, 0, 0.8)",
                        "animation": segment.style == SubtitleStyle.ANIMATED
                    },
                    "highlighting_enabled": segment.metadata.get('highlighting_ready', False),
                    "viral_score": segment.viral_score,
                    "emphasis_words": segment.emphasis_words,
                    "quality_score": segment.metadata.get('quality_score', 0.5),
                    "chunk_metadata": {
                        "chunk_type": segment.metadata.get('chunk_type', 'word_optimal'),
                        "word_count": segment.metadata.get('word_count_validated', len(segment.words)),
                        "optimal_display": segment.metadata.get('chunk_duration', 0) <= 3.0,
                        "generated_by": segment.metadata.get('generated_by', 'subtitle_intelligence_v2'),
                        "timing_optimized": segment.metadata.get('timing_optimized', False)
                    },
                    "highlighting_config": {
                        "word_by_word": True,
                        "karaoke_style": True,
                        "max_words_per_line": 3,  # ENFORCE 2-3 words per subtitle line
                        "fade_previous": True,
                        "highlight_duration_ms": 150,  # Smooth karaoke transition
                        "word_spacing": "4px",
                        "current_word_style": {
                            "color": "#FFD700",  # Bright gold/yellow for current word
                            "font_weight": "bold",
                            "text_shadow": "2px 2px 4px rgba(0, 0, 0, 0.9)",
                            "transform": "scale(1.1)"
                        },
                        "spoken_word_style": {
                            "color": "#FFFFFF",  # White for completed words
                            "font_weight": "normal",
                            "transform": "scale(1.0)"
                        },
                        "pending_word_style": {
                            "color": "#FFFFFF",  # Full white for upcoming words
                            "font_weight": "normal",
                            "transform": "scale(0.95)"
                        }
                    }
                }
                for i, segment in enumerate(segments)
            ],
            "config": {
                "total_chunks": len(segments),
                "avg_chunk_duration": np.mean([s.end_time - s.start_time for s in segments]) if segments else 0.0,
                "language": self.subtitle_config.language,
                "auto_highlighting": True,
                "fade_previous_words": True,
                "chunk_transition_ms": 200,
                "word_highlight_precision": "ms_level",
                "reading_speed_wpm": self.subtitle_config.reading_speed_wpm,
                "style_theme": self.subtitle_config.style.value
            },
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "processing_method": "enhanced_whisper_word_timed",
                "total_speech_duration": sum([s.end_time - s.start_time for s in segments]),
                "avg_confidence": np.mean([s.confidence for s in segments]) if segments else 0.0,
                "avg_quality_score": np.mean([s.metadata.get('quality_score', 0.5) for s in segments]) if segments else 0.0,
                "word_timing_available": sum([1 for s in segments if s.words]) / len(segments) if segments else 0.0,
                "version": "subtitle_intelligence_v2.0"
            }
        }
    
    def export_srt_with_word_highlighting(self, segments: List[SubtitleSegment]) -> str:
        """Export SRT format with embedded word-level timing metadata for players that support it."""
        srt_content = []
        
        for i, segment in enumerate(segments, 1):
            start_time = self._format_srt_time(segment.start_time)
            end_time = self._format_srt_time(segment.end_time)
            
            # Create SRT entry with word-level timing as metadata
            srt_content.append(f"{i}")
            srt_content.append(f"{start_time} --> {end_time}")
            
            # Add word timing metadata as SRT comment (for compatible players)
            if segment.words:
                word_timing_data = []
                for word in segment.words:
                    word_timing_data.append(f"{word['word']}:{word['absolute_start']:.3f}-{word['absolute_end']:.3f}")
                srt_content.append(f"NOTE word_timing:{','.join(word_timing_data)}")
            
            # Format text with emphasis
            text = self._format_text_with_emphasis(segment)
            srt_content.append(text)
            srt_content.append("")  # Empty line between segments
        
        return "\n".join(srt_content)
    
    def export_vtt_with_word_highlighting(self, segments: List[SubtitleSegment]) -> str:
        """Export WebVTT format with word-level cue timing for precise highlighting."""
        vtt_content = ["WEBVTT", ""]
        
        # Add styling information
        vtt_content.append("STYLE")
        vtt_content.append("::cue(.word-highlight) {")
        vtt_content.append("  background: rgba(255, 255, 0, 0.3);")
        vtt_content.append("  color: white;")
        vtt_content.append("  font-weight: bold;")
        vtt_content.append("}")
        vtt_content.append("")
        
        for segment in segments:
            if segment.words:
                # Create individual word cues for precise timing
                for word_data in segment.words:
                    word_start = self._format_vtt_time(word_data['absolute_start'])
                    word_end = self._format_vtt_time(word_data['absolute_end'])
                    
                    vtt_content.append(f"{word_start} --> {word_end}")
                    vtt_content.append(f"<c.word-highlight>{word_data['word']}</c>")
                    vtt_content.append("")
            else:
                # Fallback to regular subtitle timing
                start_time = self._format_vtt_time(segment.start_time)
                end_time = self._format_vtt_time(segment.end_time)
                
                vtt_content.append(f"{start_time} --> {end_time}")
                text = self._format_text_with_emphasis(segment, format="vtt")
                vtt_content.append(text)
                vtt_content.append("")
        
        return "\n".join(vtt_content)
    
    def export_ass_with_karaoke(self, segments: List[SubtitleSegment]) -> str:
        """Export ASS format with karaoke timing codes for FFmpeg burning optimized for 1080x1920 vertical video."""
        ass_content = []
        
        # ASS header optimized for vertical video
        ass_content.extend([
            "[Script Info]",
            "Title: Auriel AI Karaoke Subtitles - 9:16 Vertical",
            "ScriptType: v4.00+",
            "WrapStyle: 0",
            "ScaledBorderAndShadow: yes",
            "YCbCr Matrix: None",
            "PlayResX: 1080",
            "PlayResY: 1920",
            "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            # Karaoke style optimized for vertical video: 
            # White base text (&HFFFFFF), Yellow karaoke highlight (&H00FFD7), Black outline (&H000000), Semi-transparent shadow (&H80000000)
            # Font size 48 for mobile readability, bold font, bottom alignment (2), larger margins for vertical format
            "Style: Karaoke,Arial,48,&HFFFFFF,&H00FFD7,&H000000,&H80000000,1,0,0,0,100,100,2,0,1,3,2,2,40,40,120,1",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
        ])
        
        # Generate karaoke events
        for segment in segments:
            if not segment.words:
                # Fallback for segments without word timing
                start_time = self._format_ass_time(segment.start_time)
                end_time = self._format_ass_time(segment.end_time)
                text = segment.text
                ass_content.append(f"Dialogue: 0,{start_time},{end_time},Karaoke,,0,0,0,,{text}")
                continue
            
            # Create karaoke timing for each word
            start_time = self._format_ass_time(segment.start_time)
            end_time = self._format_ass_time(segment.end_time)
            
            # Build karaoke text with timing codes
            karaoke_text = ""
            for word_data in segment.words:
                # Calculate duration in centiseconds (ASS timing unit)
                word_duration = word_data.get('end', 0) - word_data.get('start', 0)
                word_duration_cs = max(10, int(word_duration * 100))  # Minimum 10cs (0.1s) per word
                
                # ASS karaoke tag: {\k<duration>} where duration is in centiseconds
                # The karaoke effect will highlight each word for the specified duration
                word_text = word_data.get('word', '').strip()
                if word_text:
                    karaoke_text += f"{{\\k{word_duration_cs}}}{word_text} "
            
            karaoke_text = karaoke_text.strip()
            if karaoke_text:
                ass_content.append(f"Dialogue: 0,{start_time},{end_time},Karaoke,,0,0,0,,{karaoke_text}")
        
        return "\n".join(ass_content)
    
    def _format_ass_time(self, seconds: float) -> str:
        """Format time for ASS format (H:MM:SS.CC)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int((seconds % 1) * 100)
        
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"
    
    async def generate_subtitles_from_transcription_engine(self, transcription_result, 
                                                         audio_path: Optional[str] = None) -> List[SubtitleSegment]:
        """
        Generate subtitles from external transcription engine results.
        
        Args:
            transcription_result: TranscriptionResult from transcription engine
            audio_path: Optional audio path for additional processing
            
        Returns:
            List of optimized subtitle segments with word-level timing
        """
        try:
            logger.info("Generating subtitles from external transcription engine")
            
            # Convert TranscriptionResult to our internal format
            if hasattr(transcription_result, 'segments'):
                # Convert TranscriptionSegment objects to our format
                processed_segments = []
                
                for trans_segment in transcription_result.segments:
                    segment_data = {
                        'text': trans_segment.text,
                        'start_time': trans_segment.start_time,
                        'end_time': trans_segment.end_time,
                        'confidence': trans_segment.confidence or 0.0,
                        'words': []
                    }
                    
                    # If the transcription doesn't have word-level timing, estimate it
                    words = segment_data['text'].split()
                    if words:
                        duration = segment_data['end_time'] - segment_data['start_time']
                        word_duration = duration / len(words)
                        
                        for i, word in enumerate(words):
                            word_start = segment_data['start_time'] + (i * word_duration)
                            word_end = word_start + word_duration
                            
                            word_data = {
                                'word': word,
                                'start': word_start,
                                'end': word_end,
                                'probability': segment_data['confidence'] / 2.0  # Estimated from segment confidence
                            }
                            segment_data['words'].append(word_data)
                    
                    processed_segments.append(segment_data)
                
                # Create optimal word chunks from processed segments
                chunked_segments = self._create_optimal_word_chunks(processed_segments)
                
                # Continue with standard processing pipeline
                timed_segments = self._optimize_subtitle_timing(chunked_segments)
                viral_segments = await self._analyze_viral_potential(timed_segments)
                styled_segments = self._apply_intelligent_styling(viral_segments)
                final_segments = self._final_optimization_with_highlighting(styled_segments)
                
                logger.info(f"Generated {len(final_segments)} subtitle segments from transcription engine")
                return final_segments
            
            else:
                logger.error("Invalid transcription result format")
                return []
                
        except Exception as e:
            logger.error(f"Error generating subtitles from transcription engine: {e}")
            return []
    
    async def enhance_with_contextual_intelligence(self, segments: List[SubtitleSegment], 
                                                 platform: str = 'general') -> List[SubtitleSegment]:
        """
        Enhance subtitle segments using Contextual Transcription Intelligence.
        
        Args:
            segments: List of subtitle segments to enhance
            platform: Target platform for optimization
            
        Returns:
            Enhanced subtitle segments with viral intelligence
        """
        try:
            # Import contextual transcription intelligence
            from ..contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence
            
            # Initialize contextual intelligence
            contextual_intel = ContextualTranscriptionIntelligence()
            
            # Combine all segment text for analysis
            full_text = ' '.join([segment.text for segment in segments])
            
            # Analyze with contextual intelligence
            analysis_result = contextual_intel.analyze_transcript(
                transcript=full_text,
                platform=platform,
                content_type='video_content',
                transcript_segments=[
                    {
                        'text': segment.text,
                        'start_time': segment.start_time,
                        'end_time': segment.end_time,
                        'words': segment.words
                    } for segment in segments
                ]
            )
            
            # Enhance segments with analysis results
            enhanced_segments = []
            for i, segment in enumerate(segments):
                # Update viral score based on analysis
                if 'shareability' in analysis_result.get('analyses', {}):
                    shareability_score = analysis_result['analyses']['shareability'].get('overall_score', 0)
                    segment.viral_score = max(segment.viral_score, shareability_score)
                
                # Update emphasis words based on viral phrases and engagement words
                if 'viral_phrases' in analysis_result.get('analyses', {}):
                    viral_phrases = analysis_result['analyses']['viral_phrases'].get('viral_phrases', [])
                    for phrase_data in viral_phrases:
                        if isinstance(phrase_data, dict) and 'phrase' in phrase_data:
                            phrase = phrase_data['phrase'].lower()
                            segment_text_lower = segment.text.lower()
                            if phrase in segment_text_lower:
                                # Add words from viral phrase to emphasis
                                phrase_words = phrase.split()
                                segment.emphasis_words.extend(phrase_words)
                
                if 'engagement_words' in analysis_result.get('analyses', {}):
                    engagement_data = analysis_result['analyses']['engagement_words']
                    if 'high_engagement_words' in engagement_data:
                        high_engagement = engagement_data['high_engagement_words']
                        for word_info in high_engagement:
                            word = word_info.get('word', '').lower()
                            if word in segment.text.lower():
                                segment.emphasis_words.append(word)
                
                # Remove duplicates from emphasis words
                segment.emphasis_words = list(set(segment.emphasis_words))
                
                # Update metadata with contextual intelligence results
                segment.metadata['contextual_analysis'] = True
                segment.metadata['platform_optimized'] = platform
                segment.metadata['viral_analysis_score'] = analysis_result.get('overall_score', {}).get('virality_potential', 0)
                
                enhanced_segments.append(segment)
            
            logger.info(f"Enhanced {len(enhanced_segments)} segments with contextual intelligence")
            return enhanced_segments
            
        except ImportError:
            logger.warning("Contextual Transcription Intelligence not available")
            return segments
        except Exception as e:
            logger.error(f"Error enhancing with contextual intelligence: {e}")
            return segments
    
    def _format_srt_time(self, seconds: float) -> str:
        """Format time for SRT format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    def _format_vtt_time(self, seconds: float) -> str:
        """Format time for WebVTT format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
    
    def _format_text_with_emphasis(self, segment: SubtitleSegment, format: str = "srt") -> str:
        """Format text with emphasis markers."""
        text = segment.text
        
        # Apply emphasis to identified words
        for word in segment.emphasis_words:
            if format == "vtt":
                text = text.replace(word, f"<b>{word}</b>")
            else:  # SRT format
                text = text.replace(word, f"<b>{word}</b>")
        
        # Apply style-based formatting
        if segment.style == SubtitleStyle.VIRAL:
            if format == "vtt":
                text = f"<c.viral>{text}</c>"
            else:
                text = f"<font color='#ff6b35'><b>{text}</b></font>"
        elif segment.style == SubtitleStyle.HIGHLIGHT:
            if format == "vtt":
                text = f"<c.highlight>{text}</c>"
            else:
                text = f"<font color='#ffbe0b'>{text}</font>"
        
        return text
    
    def get_subtitle_analytics(self, segments: List[SubtitleSegment]) -> Dict[str, Any]:
        """Generate analytics for subtitle performance."""
        if not segments:
            return {}
        
        analytics = {
            'total_segments': len(segments),
            'total_duration': sum(s.end_time - s.start_time for s in segments),
            'avg_segment_duration': np.mean([s.end_time - s.start_time for s in segments]),
            'avg_viral_score': np.mean([s.viral_score for s in segments]),
            'avg_confidence': np.mean([s.confidence for s in segments]),
            'total_emphasis_words': sum(len(s.emphasis_words) for s in segments),
            'style_distribution': {},
            'viral_score_distribution': {
                'high': len([s for s in segments if s.viral_score > 0.7]),
                'medium': len([s for s in segments if 0.3 < s.viral_score <= 0.7]),
                'low': len([s for s in segments if s.viral_score <= 0.3])
            }
        }
        
        # Style distribution
        for segment in segments:
            style = segment.style.value
            analytics['style_distribution'][style] = analytics['style_distribution'].get(style, 0) + 1
        
        return analytics


# Factory function for easy instantiation
def create_subtitle_intelligence_engine(config: Optional[Dict] = None) -> SubtitleIntelligenceEngine:
    """Create and return a configured SubtitleIntelligenceEngine instance."""
    return SubtitleIntelligenceEngine(config=config)


# Export main classes
__all__ = [
    'SubtitleIntelligenceEngine',
    'SubtitleSegment',
    'SubtitleConfiguration',
    'SubtitleStyle',
    'SubtitleTiming',
    'create_subtitle_intelligence_engine'
]