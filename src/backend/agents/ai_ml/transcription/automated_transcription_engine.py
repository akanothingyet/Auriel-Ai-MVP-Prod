"""
Automated Transcription Engine
=============================

High-accuracy speech-to-text transcription system with speaker diarization,
sentiment analysis, keyword extraction, and viral phrase detection for
video content optimization.

Features:
- Multi-language speech recognition
- Real-time and batch transcription
- Speaker diarization and identification
- Punctuation and formatting
- Confidence scoring and quality assessment
- Viral phrase and keyword extraction
- Sentiment analysis of spoken content
- Timestamp synchronization
"""

import numpy as np
import torch
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import re
import json
from pathlib import Path
from collections import Counter, defaultdict

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

import librosa
from ..core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class TranscriptSegment:
    """Individual transcript segment with metadata"""
    text: str
    start_time: float
    end_time: float
    confidence: float
    speaker_id: Optional[str] = None
    language: str = 'en'
    segment_type: str = 'speech'  # 'speech', 'music', 'noise', 'silence'
    
@dataclass
class SpeakerInfo:
    """Speaker information and characteristics"""
    speaker_id: str
    total_speaking_time: float
    segment_count: int
    average_confidence: float
    estimated_gender: Optional[str] = None
    estimated_age_range: Optional[str] = None
    speaking_rate: float = 0.0  # words per minute
    
@dataclass
class ViralPhrase:
    """Viral phrase detection result"""
    phrase: str
    start_time: float
    end_time: float
    viral_score: float
    category: str  # 'call_to_action', 'trending_phrase', 'emotional_peak', 'hook'
    context: str
    
@dataclass
class ContentSentiment:
    """Sentiment analysis of spoken content"""
    overall_sentiment: str  # 'positive', 'negative', 'neutral'
    sentiment_score: float  # -1 to 1
    emotional_peaks: List[Tuple[float, str, float]]  # (timestamp, emotion, intensity)
    engagement_indicators: List[str]
    
@dataclass  
class TranscriptionResult:
    """Complete transcription analysis result"""
    video_id: str
    full_transcript: str
    segments: List[TranscriptSegment]
    speakers: List[SpeakerInfo]
    viral_phrases: List[ViralPhrase]
    sentiment_analysis: ContentSentiment
    keywords: List[Tuple[str, float]]  # (keyword, frequency)
    language_distribution: Dict[str, float]
    quality_metrics: Dict[str, float]
    processing_time: float
    transcription_method: str

class AutomatedTranscriptionEngine(BaseAISystem):
    """Advanced automated transcription system"""
    
    # Viral phrase patterns and keywords
    VIRAL_PATTERNS = {
        'call_to_action': [
            r'\b(subscribe|like|follow|share|comment)\b',
            r'\bdon\'t forget to\b',
            r'\bmake sure to\b',
            r'\bif you enjoyed\b',
            r'\bsmash that\b',
            r'\bhit the bell\b'
        ],
        'trending_phrase': [
            r'\bviral\b',
            r'\btrending\b',
            r'\bgone wrong\b',
            r'\byou won\'t believe\b',
            r'\bthis is crazy\b',
            r'\bomg\b',
            r'\bno way\b'
        ],
        'hook': [
            r'\bwait for it\b',
            r'\bwatch this\b',
            r'\bcheck this out\b',
            r'\bguess what\b',
            r'\byou need to see\b',
            r'\bthis will blow your mind\b'
        ],
        'emotional_peak': [
            r'\bamazing\b',
            r'\bincredible\b',
            r'\bunbelievable\b',
            r'\bshocking\b',
            r'\bawesome\b',
            r'\bwow\b'
        ]
    }
    
    # Sentiment indicators
    SENTIMENT_WORDS = {
        'positive': [
            'amazing', 'awesome', 'great', 'fantastic', 'wonderful', 'excellent',
            'love', 'like', 'happy', 'excited', 'fun', 'good', 'best', 'perfect'
        ],
        'negative': [
            'terrible', 'awful', 'bad', 'worst', 'hate', 'dislike', 'sad',
            'angry', 'frustrated', 'disappointing', 'horrible'
        ]
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.config = config or {}
        
        # Model selection
        self.whisper_model_size = self.config.get('whisper_model_size', 'base')
        self.use_gpu = self.config.get('use_gpu', torch.cuda.is_available())
        
        # Language settings
        self.primary_language = self.config.get('primary_language', 'en')
        self.detect_language = self.config.get('detect_language', True)
        
        # Quality settings
        self.min_confidence = self.config.get('min_confidence', 0.3)
        self.enable_speaker_diarization = self.config.get('enable_speaker_diarization', True)
        
        # Initialize models
        self.whisper_model = None
        self.speech_recognizer = None
        self._initialize_models()
        
    def _initialize_models(self):
        """Initialize transcription models"""
        try:
            # Use shared Whisper service instead of loading individual model
            from backend.core.shared_whisper_service import get_shared_whisper_service
            self.shared_whisper = get_shared_whisper_service()
            
            # Initialize shared service with our preferred settings
            device = 'cuda' if self.use_gpu else 'cpu'
            if self.shared_whisper.initialize(self.whisper_model_size, device):
                logger.info(f"Using shared Whisper service '{self.whisper_model_size}' on {'GPU' if self.use_gpu else 'CPU'}")
                self.whisper_model = None  # Don't load individual model
            else:
                logger.warning("Shared Whisper service failed, falling back to individual model")
                if WHISPER_AVAILABLE:
                    self.whisper_model = whisper.load_model(
                        self.whisper_model_size,
                        device='cuda' if self.use_gpu else 'cpu'
                    )
                    logger.info(f"Fallback: Whisper model '{self.whisper_model_size}' initialized on {'GPU' if self.use_gpu else 'CPU'}")
            
            if SPEECH_RECOGNITION_AVAILABLE:
                self.speech_recognizer = sr.Recognizer()
                logger.info("SpeechRecognition initialized as fallback")
                
        except Exception as e:
            logger.error(f"Failed to initialize transcription models: {e}")
    
    def transcribe_video(self, video_path: str, audio_path: Optional[str] = None) -> TranscriptionResult:
        """
        Transcribe video with comprehensive analysis
        
        Args:
            video_path: Path to video file
            audio_path: Optional path to extracted audio file
            
        Returns:
            Complete transcription result
        """
        start_time = datetime.now()
        video_id = Path(video_path).stem
        
        try:
            # Extract audio if not provided
            if not audio_path:
                audio_path = self._extract_audio_from_video(video_path)
            
            logger.info(f"Starting transcription of {video_id}")
            
            # Perform transcription
            if self.whisper_model and WHISPER_AVAILABLE:
                transcription_data = self._transcribe_with_whisper(audio_path)
                method = f"whisper_{self.whisper_model_size}"
            else:
                transcription_data = self._transcribe_with_speech_recognition(audio_path)
                method = "speech_recognition"
            
            # Process transcription results
            segments = self._process_transcription_segments(transcription_data)
            
            # Speaker diarization (simplified)
            speakers = self._perform_speaker_diarization(segments, audio_path)
            
            # Generate full transcript
            full_transcript = self._generate_full_transcript(segments)
            
            # Extract viral phrases
            viral_phrases = self._extract_viral_phrases(segments)
            
            # Perform sentiment analysis
            sentiment_analysis = self._analyze_sentiment(segments)
            
            # Extract keywords
            keywords = self._extract_keywords(full_transcript)
            
            # Detect language distribution
            language_distribution = self._detect_language_distribution(segments)
            
            # Calculate quality metrics
            quality_metrics = self._calculate_quality_metrics(segments)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = TranscriptionResult(
                video_id=video_id,
                full_transcript=full_transcript,
                segments=segments,
                speakers=speakers,
                viral_phrases=viral_phrases,
                sentiment_analysis=sentiment_analysis,
                keywords=keywords,
                language_distribution=language_distribution,
                quality_metrics=quality_metrics,
                processing_time=processing_time,
                transcription_method=method
            )
            
            logger.info(f"Transcription complete: {len(segments)} segments, {len(speakers)} speakers")
            return result
            
        except Exception as e:
            logger.error(f"Error in transcription: {e}")
            return self._create_empty_result(video_id, (datetime.now() - start_time).total_seconds())
    
    def _extract_audio_from_video(self, video_path: str) -> str:
        """Extract audio from video file"""
        try:
            # Load video and extract audio
            y, sr = librosa.load(video_path, sr=16000)  # 16kHz for speech recognition
            
            # Save as temporary audio file
            output_path = video_path.replace('.mp4', '_audio.wav').replace('.mov', '_audio.wav').replace('.avi', '_audio.wav')
            import soundfile as sf
            sf.write(output_path, y, sr)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to extract audio: {e}")
            return video_path  # Return original path as fallback
    
    def _transcribe_with_whisper(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe using Whisper model (shared service or fallback)"""
        try:
            # Use shared Whisper service if available
            if hasattr(self, 'shared_whisper') and self.shared_whisper.is_loaded:
                result = self.shared_whisper.transcribe(
                    audio_path,
                    language=self.primary_language if not self.detect_language else None,
                    word_timestamps=True,
                    verbose=False
                )
                if result:
                    return result
                else:
                    logger.warning("Shared Whisper service failed, trying fallback")
            
            # Fallback to individual model if shared service fails
            if self.whisper_model:
                result = self.whisper_model.transcribe(
                    audio_path,
                    language=self.primary_language if not self.detect_language else None,
                    word_timestamps=True,
                    verbose=False
                )
                return result
            else:
                logger.error("No Whisper model available (shared service failed and no fallback)")
                return {'segments': [], 'text': '', 'language': self.primary_language}
            
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            return {'segments': [], 'text': '', 'language': self.primary_language}
    
    def _transcribe_with_speech_recognition(self, audio_path: str) -> Dict[str, Any]:
        """Fallback transcription using SpeechRecognition"""
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=16000)
            
            # Simple segmentation (every 30 seconds)
            segment_duration = 30
            segments = []
            
            for i in range(0, len(y), segment_duration * sr):
                segment_audio = y[i:i + segment_duration * sr]
                start_time = i / sr
                end_time = min((i + segment_duration * sr) / sr, len(y) / sr)
                
                # Convert to format for speech recognition
                import io
                import wave
                import tempfile
                
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                    # Write audio segment
                    import soundfile as sf
                    sf.write(tmp_file.name, segment_audio, sr)
                    
                    # Recognize speech
                    with sr.AudioFile(tmp_file.name) as source:
                        audio_data = self.speech_recognizer.record(source)
                        try:
                            text = self.speech_recognizer.recognize_google(audio_data)
                            confidence = 0.7  # Estimated confidence
                        except sr.UnknownValueError:
                            text = ""
                            confidence = 0.0
                        except sr.RequestError:
                            text = ""
                            confidence = 0.0
                
                if text:
                    segments.append({
                        'text': text,
                        'start': start_time,
                        'end': end_time,
                        'confidence': confidence
                    })
            
            full_text = ' '.join([seg['text'] for seg in segments])
            
            return {
                'segments': segments,
                'text': full_text,
                'language': self.primary_language
            }
            
        except Exception as e:
            logger.error(f"SpeechRecognition transcription failed: {e}")
            return {'segments': [], 'text': '', 'language': self.primary_language}
    
    def _process_transcription_segments(self, transcription_data: Dict[str, Any]) -> List[TranscriptSegment]:
        """Process raw transcription data into segments"""
        segments = []
        
        if 'segments' in transcription_data:
            for i, segment in enumerate(transcription_data['segments']):
                # Handle different data formats
                text = segment.get('text', '').strip()
                start_time = segment.get('start', 0.0)
                end_time = segment.get('end', start_time + 1.0)
                confidence = segment.get('confidence', 0.8)
                
                if text:  # Only add segments with text
                    segments.append(TranscriptSegment(
                        text=text,
                        start_time=float(start_time),
                        end_time=float(end_time),
                        confidence=float(confidence),
                        speaker_id=f"speaker_1",  # Default single speaker
                        language=transcription_data.get('language', self.primary_language),
                        segment_type='speech'
                    ))
        
        return segments
    
    def _perform_speaker_diarization(self, segments: List[TranscriptSegment], audio_path: str) -> List[SpeakerInfo]:
        """Perform speaker diarization (simplified implementation)"""
        if not self.enable_speaker_diarization:
            return []
        
        # Simple speaker grouping based on audio characteristics
        speakers = {}
        
        try:
            # Load audio for analysis
            y, sr = librosa.load(audio_path)
            
            for segment in segments:
                # Extract audio segment
                start_sample = int(segment.start_time * sr)
                end_sample = int(segment.end_time * sr)
                segment_audio = y[start_sample:end_sample]
                
                if len(segment_audio) > 0:
                    # Simple speaker characteristics (pitch, energy)
                    pitch = librosa.piptrack(y=segment_audio, sr=sr)
                    pitch_mean = np.mean(pitch[pitch > 0]) if np.any(pitch > 0) else 100
                    
                    energy = np.mean(librosa.feature.rms(y=segment_audio))
                    
                    # Very simple speaker clustering based on pitch
                    if pitch_mean < 150:  # Lower pitch
                        speaker_id = "speaker_1"
                        gender = "male"
                    else:  # Higher pitch
                        speaker_id = "speaker_2" 
                        gender = "female"
                    
                    segment.speaker_id = speaker_id
                    
                    if speaker_id not in speakers:
                        speakers[speaker_id] = {
                            'segments': [],
                            'total_time': 0.0,
                            'confidences': [],
                            'gender': gender,
                            'word_count': 0
                        }
                    
                    speakers[speaker_id]['segments'].append(segment)
                    speakers[speaker_id]['total_time'] += segment.end_time - segment.start_time
                    speakers[speaker_id]['confidences'].append(segment.confidence)
                    speakers[speaker_id]['word_count'] += len(segment.text.split())
            
        except Exception as e:
            logger.error(f"Speaker diarization failed: {e}")
        
        # Convert to SpeakerInfo objects
        speaker_infos = []
        for speaker_id, data in speakers.items():
            speaking_rate = (data['word_count'] / (data['total_time'] / 60)) if data['total_time'] > 0 else 0
            
            speaker_info = SpeakerInfo(
                speaker_id=speaker_id,
                total_speaking_time=data['total_time'],
                segment_count=len(data['segments']),
                average_confidence=np.mean(data['confidences']) if data['confidences'] else 0,
                estimated_gender=data.get('gender'),
                estimated_age_range='unknown',
                speaking_rate=speaking_rate
            )
            speaker_infos.append(speaker_info)
        
        return speaker_infos
    
    def _generate_full_transcript(self, segments: List[TranscriptSegment]) -> str:
        """Generate full transcript with proper formatting"""
        if not segments:
            return ""
        
        # Sort segments by start time
        sorted_segments = sorted(segments, key=lambda x: x.start_time)
        
        # Combine text with speaker identification
        transcript_parts = []
        current_speaker = None
        
        for segment in sorted_segments:
            if segment.speaker_id != current_speaker:
                if transcript_parts:  # Add newline between speakers
                    transcript_parts.append("\\n")
                transcript_parts.append(f"[{segment.speaker_id}]: ")
                current_speaker = segment.speaker_id
            
            transcript_parts.append(segment.text + " ")
        
        return "".join(transcript_parts).strip()
    
    def _extract_viral_phrases(self, segments: List[TranscriptSegment]) -> List[ViralPhrase]:
        """Extract phrases with viral potential"""
        viral_phrases = []
        
        for segment in segments:
            text_lower = segment.text.lower()
            
            for category, patterns in self.VIRAL_PATTERNS.items():
                for pattern in patterns:
                    matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                    
                    for match in matches:
                        phrase = match.group(0)
                        
                        # Calculate viral score based on category and context
                        viral_score = self._calculate_viral_score(phrase, category, segment.text)
                        
                        if viral_score > 0.3:  # Only include high-potential phrases
                            viral_phrases.append(ViralPhrase(
                                phrase=phrase,
                                start_time=segment.start_time,
                                end_time=segment.end_time,
                                viral_score=viral_score,
                                category=category,
                                context=segment.text
                            ))
        
        # Remove duplicates and sort by viral score
        unique_phrases = {}
        for phrase in viral_phrases:
            key = (phrase.phrase, phrase.category)
            if key not in unique_phrases or phrase.viral_score > unique_phrases[key].viral_score:
                unique_phrases[key] = phrase
        
        return sorted(unique_phrases.values(), key=lambda x: x.viral_score, reverse=True)
    
    def _calculate_viral_score(self, phrase: str, category: str, context: str) -> float:
        """Calculate viral potential score for a phrase"""
        base_scores = {
            'call_to_action': 0.8,
            'trending_phrase': 0.9,
            'hook': 0.7,
            'emotional_peak': 0.6
        }
        
        score = base_scores.get(category, 0.5)
        
        # Boost score based on context
        context_lower = context.lower()
        
        # High-energy words boost viral potential
        energy_words = ['amazing', 'incredible', 'wow', 'crazy', 'unbelievable']
        energy_boost = sum(0.1 for word in energy_words if word in context_lower)
        score += min(0.3, energy_boost)
        
        # Numbers and superlatives
        if re.search(r'\b\d+\b', context) or any(word in context_lower for word in ['best', 'worst', 'first', 'last']):
            score += 0.1
        
        return min(1.0, score)
    
    def _analyze_sentiment(self, segments: List[TranscriptSegment]) -> ContentSentiment:
        """Analyze sentiment of spoken content"""
        if not segments:
            return ContentSentiment(
                overall_sentiment='neutral',
                sentiment_score=0.0,
                emotional_peaks=[],
                engagement_indicators=[]
            )
        
        # Simple word-based sentiment analysis
        positive_count = 0
        negative_count = 0
        total_words = 0
        emotional_peaks = []
        engagement_indicators = []
        
        for segment in segments:
            words = segment.text.lower().split()
            total_words += len(words)
            
            segment_positive = 0
            segment_negative = 0
            
            for word in words:
                if word in self.SENTIMENT_WORDS['positive']:
                    positive_count += 1
                    segment_positive += 1
                elif word in self.SENTIMENT_WORDS['negative']:
                    negative_count += 1
                    segment_negative += 1
            
            # Detect emotional peaks (high sentiment density)
            segment_sentiment_density = (segment_positive + segment_negative) / len(words) if words else 0
            if segment_sentiment_density > 0.2:
                emotion = 'positive' if segment_positive > segment_negative else 'negative'
                emotional_peaks.append((segment.start_time, emotion, segment_sentiment_density))
            
            # Engagement indicators
            if any(indicator in segment.text.lower() for indicator in ['wow', 'amazing', 'incredible', 'omg']):
                engagement_indicators.append('high_excitement')
            if any(question in segment.text for question in ['?', 'what', 'how', 'why']):
                engagement_indicators.append('questions')
        
        # Calculate overall sentiment
        if positive_count + negative_count == 0:
            sentiment_score = 0.0
            overall_sentiment = 'neutral'
        else:
            sentiment_score = (positive_count - negative_count) / (positive_count + negative_count)
            if sentiment_score > 0.2:
                overall_sentiment = 'positive'
            elif sentiment_score < -0.2:
                overall_sentiment = 'negative'
            else:
                overall_sentiment = 'neutral'
        
        return ContentSentiment(
            overall_sentiment=overall_sentiment,
            sentiment_score=sentiment_score,
            emotional_peaks=emotional_peaks,
            engagement_indicators=list(set(engagement_indicators))
        )
    
    def _extract_keywords(self, transcript: str) -> List[Tuple[str, float]]:
        """Extract keywords with frequency analysis"""
        if not transcript:
            return []
        
        # Simple keyword extraction
        words = re.findall(r'\\b\\w+\\b', transcript.lower())
        
        # Filter out common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'among', 'throughout', 'despite', 'towards', 'upon', 'concerning', 'to', 'in', 'for', 'on', 'by', 'about', 'like', 'through', 'over', 'before', 'between', 'out', 'against', 'during', 'without', 'under', 'around', 'among'}
        
        filtered_words = [word for word in words if len(word) > 2 and word not in stop_words]
        
        # Count frequency
        word_counts = Counter(filtered_words)
        
        # Calculate relative frequency
        total_words = len(filtered_words)
        keywords = [(word, count / total_words) for word, count in word_counts.most_common(20)]
        
        return keywords
    
    def _detect_language_distribution(self, segments: List[TranscriptSegment]) -> Dict[str, float]:
        """Calculate language distribution across segments"""
        if not segments:
            return {}
        
        language_counts = Counter(segment.language for segment in segments)
        total_segments = len(segments)
        
        return {lang: count / total_segments for lang, count in language_counts.items()}
    
    def _calculate_quality_metrics(self, segments: List[TranscriptSegment]) -> Dict[str, float]:
        """Calculate transcription quality metrics"""
        if not segments:
            return {'average_confidence': 0.0, 'coverage': 0.0, 'clarity': 0.0}
        
        # Average confidence
        confidences = [segment.confidence for segment in segments]
        average_confidence = np.mean(confidences)
        
        # Coverage (percentage of time with speech)
        total_speech_time = sum(segment.end_time - segment.start_time for segment in segments)
        total_time = max(segment.end_time for segment in segments) if segments else 1
        coverage = total_speech_time / total_time
        
        # Clarity (based on segment length and confidence)
        clarity_scores = []
        for segment in segments:
            # Segments with good length and high confidence indicate clarity
            length_score = min(1.0, len(segment.text.split()) / 10.0)  # Normalize to 10 words
            clarity_scores.append(segment.confidence * length_score)
        
        clarity = np.mean(clarity_scores) if clarity_scores else 0.0
        
        return {
            'average_confidence': float(average_confidence),
            'coverage': float(coverage),
            'clarity': float(clarity),
            'segments_count': len(segments)
        }
    
    def _create_empty_result(self, video_id: str, processing_time: float) -> TranscriptionResult:
        """Create empty result for error cases"""
        return TranscriptionResult(
            video_id=video_id,
            full_transcript="",
            segments=[],
            speakers=[],
            viral_phrases=[],
            sentiment_analysis=ContentSentiment(
                overall_sentiment='neutral',
                sentiment_score=0.0,
                emotional_peaks=[],
                engagement_indicators=[]
            ),
            keywords=[],
            language_distribution={},
            quality_metrics={'average_confidence': 0.0, 'coverage': 0.0, 'clarity': 0.0},
            processing_time=processing_time,
            transcription_method='error'
        )
    
    def _process_request(self, request_data: Any) -> Any:
        """Process transcription request"""
        if isinstance(request_data, dict):
            video_path = request_data.get('video_path')
            audio_path = request_data.get('audio_path')
            
            if video_path:
                result = self.transcribe_video(video_path, audio_path)
                return {
                    'success': True,
                    'transcription': result,
                    'segments_count': len(result.segments),
                    'speakers_count': len(result.speakers),
                    'viral_phrases_count': len(result.viral_phrases),
                    'processing_time': result.processing_time
                }
        
        return {'success': False, 'error': 'Invalid request data'}

# Export for system registry
AutomatedTranscriptionSystem = AutomatedTranscriptionEngine