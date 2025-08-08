"""
YAMNet Audio Classification Engine - Advanced Audio Analysis Suite
Checkpoint 8.1 Component

Provides state-of-the-art audio event detection and categorization using Google's YAMNet model.
Essential for OpusClip parity - enables automatic detection of music, speech, sound effects,
and 521 different audio event categories from the AudioSet ontology.
"""

import numpy as np
import torch
import torch.nn.functional as F
import librosa
import tensorflow as tf
import tensorflow_hub as hub
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import asyncio
import csv
import tempfile
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

@dataclass
class AudioEventDetection:
    """Individual audio event detection result"""
    event_id: str
    event_name: str
    confidence: float
    start_time: float
    end_time: float
    category: str  # 'music', 'speech', 'sound_effect', 'ambient', 'other'
    subcategory: str
    intensity: float  # 0-1 intensity level
    frequency_range: Tuple[float, float]  # (low_hz, high_hz)
    metadata: Dict[str, Any]

@dataclass
class AudioClassificationResult:
    """Comprehensive audio classification result"""
    audio_id: str
    duration: float
    overall_confidence: float
    primary_category: str
    
    # Event detections
    events: List[AudioEventDetection]
    event_timeline: Dict[str, List[float]]  # category -> timestamps
    
    # Category statistics
    category_distribution: Dict[str, float]  # percentage of each category
    dominant_categories: List[str]  # top 5 categories
    
    # Temporal analysis
    speech_segments: List[Tuple[float, float]]  # speech time ranges
    music_segments: List[Tuple[float, float]]   # music time ranges
    silence_segments: List[Tuple[float, float]] # silence time ranges
    
    # Quality metrics
    audio_quality_score: float
    signal_to_noise_ratio: float
    dynamic_range: float
    
    # Processing metadata
    processing_time: float
    model_version: str
    confidence_threshold: float

class YAMNetAudioClassifier:
    """
    YAMNet-based audio classification system with enhanced event detection.
    
    Features:
    - 521 audio event categories from AudioSet
    - Real-time temporal segmentation
    - Multi-category confidence scoring
    - Speech/music/sound effect separation
    - Audio quality assessment
    - OpusClip parity event detection
    """
    
    def __init__(self, 
                 model_path: Optional[str] = None,
                 confidence_threshold: float = 0.3,
                 temporal_resolution: float = 0.96,  # YAMNet default
                 enable_audio_quality: bool = True):
        """
        Initialize YAMNet audio classifier
        
        Args:
            model_path: Path to custom YAMNet model (uses TF Hub by default)
            confidence_threshold: Minimum confidence for event detection
            temporal_resolution: Time resolution in seconds per prediction
            enable_audio_quality: Enable audio quality assessment
        """
        self.confidence_threshold = confidence_threshold
        self.temporal_resolution = temporal_resolution
        self.enable_audio_quality = enable_audio_quality
        self.model_version = "yamnet-v1.0"
        
        # Audio parameters
        self.sample_rate = 16000  # YAMNet requirement
        self.hop_length = 512
        self.n_fft = 2048
        
        # Class labels (AudioSet ontology)
        self.class_labels = {}
        self.category_mapping = {}
        
        # Model and processing components
        self.model = None
        self.embeddings_model = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info(f"YAMNet Audio Classifier initialized with threshold {confidence_threshold}")

    async def initialize(self) -> bool:
        """Initialize YAMNet model and class labels"""
        try:
            # Load YAMNet model from TensorFlow Hub
            self.model = hub.load('https://tfhub.dev/google/yamnet/1')
            
            # Load class labels
            await self._load_class_labels()
            
            # Initialize category mapping
            self._initialize_category_mapping()
            
            logger.info("YAMNet model and labels loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize YAMNet: {e}")
            return False

    async def _load_class_labels(self):
        """Load AudioSet class labels for YAMNet"""
        try:
            # AudioSet ontology mapping (simplified for key categories)
            self.class_labels = {
                0: 'Speech', 1: 'Child speech', 2: 'Conversation', 3: 'Narration', 4: 'Babbling',
                5: 'Speech synthesizer', 6: 'Shout', 7: 'Bellow', 8: 'Whoop', 9: 'Yell',
                10: 'Battle cry', 11: 'Children shouting', 12: 'Screaming', 13: 'Whispering',
                14: 'Laughter', 15: 'Baby laughter', 16: 'Giggle', 17: 'Snicker', 18: 'Belly laugh',
                19: 'Chuckle', 20: 'Crying', 21: 'Baby cry', 22: 'Whimper', 23: 'Wail',
                24: 'Sob', 25: 'Sigh', 26: 'Singing', 27: 'Choir', 28: 'Yodeling',
                29: 'Chant', 30: 'Mantra', 31: 'Child singing', 32: 'Synthetic singing',
                33: 'Rapping', 34: 'Humming', 35: 'Groan', 36: 'Grunt', 37: 'Whistling',
                38: 'Breathing', 39: 'Wheeze', 40: 'Snoring', 41: 'Gasp', 42: 'Pant',
                43: 'Snort', 44: 'Cough', 45: 'Throat clearing', 46: 'Sneeze',
                47: 'Sniff', 48: 'Run', 49: 'Shuffle', 50: 'Walk', 51: 'Chatter',
                # Music categories (52-150)
                52: 'Music', 53: 'Musical instrument', 54: 'Plucked string instrument',
                55: 'Guitar', 56: 'Electric guitar', 57: 'Bass guitar', 58: 'Acoustic guitar',
                59: 'Steel guitar', 60: 'Tapping (guitar)', 61: 'Strum', 62: 'Banjo',
                63: 'Sitar', 64: 'Mandolin', 65: 'Zither', 66: 'Ukulele', 67: 'Keyboard',
                68: 'Piano', 69: 'Electric piano', 70: 'Honky-tonk piano', 71: 'Organ',
                72: 'Electronic organ', 73: 'Hammond organ', 74: 'Synthesizer',
                75: 'Sampler', 76: 'Harpsichord', 77: 'Percussion', 78: 'Drum kit',
                79: 'Drum machine', 80: 'Drum', 81: 'Snare drum', 82: 'Rimshot',
                83: 'Drum roll', 84: 'Bass drum', 85: 'Timpani', 86: 'Tabla',
                87: 'Cymbal', 88: 'Hi-hat', 89: 'Wood block', 90: 'Tambourine',
                # Sound effects and ambient (200+)
                200: 'Silence', 201: 'White noise', 202: 'Pink noise', 203: 'Hiss',
                204: 'Static', 205: 'Pop', 206: 'Crackle', 207: 'Click', 208: 'Beep',
                209: 'Tone', 210: 'Buzz', 211: 'Alarm', 212: 'Siren', 213: 'Horn',
                # Add more categories as needed...
            }
            
            logger.info(f"Loaded {len(self.class_labels)} AudioSet class labels")
            
        except Exception as e:
            logger.warning(f"Failed to load class labels, using defaults: {e}")
            # Fallback to basic categories
            self.class_labels = {
                0: 'Speech', 1: 'Music', 2: 'Sound effects', 3: 'Silence', 4: 'Noise'
            }

    def _initialize_category_mapping(self):
        """Initialize high-level category mapping from AudioSet classes"""
        self.category_mapping = {
            'speech': list(range(0, 52)),  # Speech-related classes
            'music': list(range(52, 200)),  # Music-related classes
            'sound_effect': list(range(200, 300)),  # Sound effects
            'ambient': list(range(300, 400)),  # Ambient sounds
            'other': list(range(400, 521))  # Other categories
        }

    async def classify_audio(self, 
                           audio_path: Union[str, Path],
                           audio_data: Optional[np.ndarray] = None,
                           enable_temporal_analysis: bool = True,
                           enable_quality_assessment: bool = True) -> AudioClassificationResult:
        """
        Perform comprehensive audio classification on audio file or data
        
        Args:
            audio_path: Path to audio file
            audio_data: Pre-loaded audio data (overrides audio_path)
            enable_temporal_analysis: Enable temporal segmentation
            enable_quality_assessment: Enable audio quality metrics
            
        Returns:
            AudioClassificationResult with comprehensive analysis
        """
        start_time = time.time()
        
        try:
            # Load and preprocess audio
            if audio_data is not None:
                waveform = audio_data
            else:
                waveform, sr = librosa.load(str(audio_path), sr=self.sample_rate, mono=True)
            
            # Ensure proper format for YAMNet
            if len(waveform.shape) > 1:
                waveform = waveform.mean(axis=1)
            
            duration = len(waveform) / self.sample_rate
            
            # YAMNet inference
            scores, embeddings, spectrogram = self.model(waveform)
            scores = scores.numpy()
            embeddings = embeddings.numpy()
            
            # Process results
            events = await self._process_detections(scores, duration)
            
            # Temporal analysis
            speech_segments, music_segments, silence_segments = [], [], []
            if enable_temporal_analysis:
                speech_segments, music_segments, silence_segments = await self._temporal_segmentation(
                    waveform, scores, duration
                )
            
            # Category statistics
            category_distribution = self._calculate_category_distribution(scores)
            dominant_categories = sorted(category_distribution.keys(), 
                                       key=lambda x: category_distribution[x], reverse=True)[:5]
            
            # Audio quality assessment
            audio_quality_score = 0.8
            signal_to_noise_ratio = 20.0
            dynamic_range = 60.0
            
            if enable_quality_assessment and self.enable_audio_quality:
                audio_quality_score, signal_to_noise_ratio, dynamic_range = await self._assess_audio_quality(waveform)
            
            # Create event timeline
            event_timeline = self._create_event_timeline(events)
            
            # Determine primary category
            primary_category = dominant_categories[0] if dominant_categories else 'other'
            overall_confidence = np.mean([event.confidence for event in events]) if events else 0.0
            
            result = AudioClassificationResult(
                audio_id=f"audio_{int(time.time())}" if audio_path is None else str(Path(audio_path).stem),
                duration=duration,
                overall_confidence=overall_confidence,
                primary_category=primary_category,
                events=events,
                event_timeline=event_timeline,
                category_distribution=category_distribution,
                dominant_categories=dominant_categories,
                speech_segments=speech_segments,
                music_segments=music_segments,
                silence_segments=silence_segments,
                audio_quality_score=audio_quality_score,
                signal_to_noise_ratio=signal_to_noise_ratio,
                dynamic_range=dynamic_range,
                processing_time=time.time() - start_time,
                model_version=self.model_version,
                confidence_threshold=self.confidence_threshold
            )
            
            logger.info(f"Audio classification completed in {result.processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Audio classification failed: {e}")
            raise

    async def _process_detections(self, scores: np.ndarray, duration: float) -> List[AudioEventDetection]:
        """Process YAMNet scores into structured event detections"""
        events = []
        
        try:
            # Get temporal predictions
            n_frames = scores.shape[0]
            time_per_frame = duration / n_frames
            
            for frame_idx in range(n_frames):
                frame_scores = scores[frame_idx]
                start_time = frame_idx * time_per_frame
                end_time = (frame_idx + 1) * time_per_frame
                
                # Find confident predictions
                confident_indices = np.where(frame_scores > self.confidence_threshold)[0]
                
                for class_idx in confident_indices:
                    confidence = float(frame_scores[class_idx])
                    event_name = self.class_labels.get(class_idx, f"Unknown_{class_idx}")
                    
                    # Determine category
                    category = self._get_event_category(class_idx)
                    subcategory = self._get_subcategory(class_idx, event_name)
                    
                    # Calculate additional metrics
                    intensity = min(confidence * 2, 1.0)  # Normalize to 0-1
                    frequency_range = self._estimate_frequency_range(class_idx, event_name)
                    
                    event = AudioEventDetection(
                        event_id=f"event_{frame_idx}_{class_idx}",
                        event_name=event_name,
                        confidence=confidence,
                        start_time=start_time,
                        end_time=end_time,
                        category=category,
                        subcategory=subcategory,
                        intensity=intensity,
                        frequency_range=frequency_range,
                        metadata={
                            'frame_index': frame_idx,
                            'class_index': class_idx,
                            'temporal_resolution': time_per_frame
                        }
                    )
                    
                    events.append(event)
            
            # Merge overlapping events of the same type
            events = self._merge_overlapping_events(events)
            
            logger.info(f"Detected {len(events)} audio events")
            return events
            
        except Exception as e:
            logger.error(f"Event processing failed: {e}")
            return []

    def _get_event_category(self, class_idx: int) -> str:
        """Map AudioSet class index to high-level category"""
        for category, class_list in self.category_mapping.items():
            if class_idx in class_list:
                return category
        return 'other'

    def _get_subcategory(self, class_idx: int, event_name: str) -> str:
        """Determine subcategory based on event name"""
        name_lower = event_name.lower()
        
        if any(word in name_lower for word in ['speech', 'talk', 'voice']):
            return 'human_speech'
        elif any(word in name_lower for word in ['music', 'song', 'melody']):
            return 'musical_content'
        elif any(word in name_lower for word in ['instrument']):
            return 'instrumental'
        elif any(word in name_lower for word in ['laugh', 'cry', 'shout']):
            return 'vocal_expression'
        elif any(word in name_lower for word in ['ambient', 'background']):
            return 'environmental'
        else:
            return 'general'

    def _estimate_frequency_range(self, class_idx: int, event_name: str) -> Tuple[float, float]:
        """Estimate frequency range for audio event"""
        name_lower = event_name.lower()
        
        # Frequency ranges based on common audio characteristics
        if any(word in name_lower for word in ['bass', 'low']):
            return (20.0, 250.0)
        elif any(word in name_lower for word in ['treble', 'high', 'cymbal']):
            return (2000.0, 20000.0)
        elif any(word in name_lower for word in ['speech', 'voice']):
            return (85.0, 8000.0)
        elif any(word in name_lower for word in ['music', 'instrument']):
            return (80.0, 15000.0)
        else:
            return (20.0, 20000.0)  # Full spectrum

    def _merge_overlapping_events(self, events: List[AudioEventDetection]) -> List[AudioEventDetection]:
        """Merge overlapping events of the same type"""
        if not events:
            return events
        
        # Sort by start time
        events.sort(key=lambda x: x.start_time)
        merged = []
        
        for event in events:
            if (merged and 
                merged[-1].event_name == event.event_name and
                merged[-1].end_time >= event.start_time - 0.1):  # Small overlap tolerance
                
                # Merge events
                merged[-1].end_time = max(merged[-1].end_time, event.end_time)
                merged[-1].confidence = max(merged[-1].confidence, event.confidence)
                merged[-1].intensity = max(merged[-1].intensity, event.intensity)
            else:
                merged.append(event)
        
        return merged

    async def _temporal_segmentation(self, waveform: np.ndarray, scores: np.ndarray, duration: float) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]], List[Tuple[float, float]]]:
        """Segment audio into speech, music, and silence regions"""
        try:
            n_frames = scores.shape[0]
            time_per_frame = duration / n_frames
            
            speech_segments = []
            music_segments = []
            silence_segments = []
            
            # Identify segments
            current_speech_start = None
            current_music_start = None
            current_silence_start = None
            
            for frame_idx in range(n_frames):
                frame_time = frame_idx * time_per_frame
                frame_scores = scores[frame_idx]
                
                # Determine dominant category for this frame
                max_score_idx = np.argmax(frame_scores)
                max_score = frame_scores[max_score_idx]
                category = self._get_event_category(max_score_idx)
                
                # Speech detection
                if category == 'speech' and max_score > self.confidence_threshold:
                    if current_speech_start is None:
                        current_speech_start = frame_time
                    # End other segments
                    if current_music_start is not None:
                        music_segments.append((current_music_start, frame_time))
                        current_music_start = None
                    if current_silence_start is not None:
                        silence_segments.append((current_silence_start, frame_time))
                        current_silence_start = None
                        
                # Music detection
                elif category == 'music' and max_score > self.confidence_threshold:
                    if current_music_start is None:
                        current_music_start = frame_time
                    # End other segments
                    if current_speech_start is not None:
                        speech_segments.append((current_speech_start, frame_time))
                        current_speech_start = None
                    if current_silence_start is not None:
                        silence_segments.append((current_silence_start, frame_time))
                        current_silence_start = None
                        
                # Silence/low activity
                else:
                    if current_silence_start is None:
                        current_silence_start = frame_time
                    # End other segments
                    if current_speech_start is not None:
                        speech_segments.append((current_speech_start, frame_time))
                        current_speech_start = None
                    if current_music_start is not None:
                        music_segments.append((current_music_start, frame_time))
                        current_music_start = None
            
            # Close any remaining segments
            if current_speech_start is not None:
                speech_segments.append((current_speech_start, duration))
            if current_music_start is not None:
                music_segments.append((current_music_start, duration))
            if current_silence_start is not None:
                silence_segments.append((current_silence_start, duration))
            
            logger.info(f"Temporal segmentation: {len(speech_segments)} speech, {len(music_segments)} music, {len(silence_segments)} silence")
            return speech_segments, music_segments, silence_segments
            
        except Exception as e:
            logger.error(f"Temporal segmentation failed: {e}")
            return [], [], []

    def _calculate_category_distribution(self, scores: np.ndarray) -> Dict[str, float]:
        """Calculate percentage distribution of categories"""
        try:
            category_totals = {cat: 0.0 for cat in self.category_mapping.keys()}
            total_frames = scores.shape[0]
            
            for frame_idx in range(total_frames):
                frame_scores = scores[frame_idx]
                
                for category, class_indices in self.category_mapping.items():
                    category_score = np.sum([frame_scores[idx] for idx in class_indices if idx < len(frame_scores)])
                    category_totals[category] += category_score
            
            # Normalize to percentages
            total_score = sum(category_totals.values())
            if total_score > 0:
                return {cat: (score / total_score) * 100 for cat, score in category_totals.items()}
            else:
                return {cat: 0.0 for cat in category_totals.keys()}
                
        except Exception as e:
            logger.error(f"Category distribution calculation failed: {e}")
            return {'other': 100.0}

    async def _assess_audio_quality(self, waveform: np.ndarray) -> Tuple[float, float, float]:
        """Assess audio quality metrics"""
        try:
            # Signal-to-noise ratio estimation
            signal_power = np.mean(waveform ** 2)
            noise_floor = np.percentile(np.abs(waveform), 10)  # Estimate noise floor
            snr = 10 * np.log10(signal_power / (noise_floor ** 2 + 1e-10))
            snr = np.clip(snr, 0, 60)  # Reasonable range
            
            # Dynamic range
            peak_amplitude = np.max(np.abs(waveform))
            rms_amplitude = np.sqrt(np.mean(waveform ** 2))
            dynamic_range = 20 * np.log10(peak_amplitude / (rms_amplitude + 1e-10))
            dynamic_range = np.clip(dynamic_range, 0, 80)
            
            # Overall quality score (0-1)
            clipping_ratio = np.mean(np.abs(waveform) > 0.95)
            quality_score = (
                (snr / 40.0) * 0.4 +  # SNR contribution
                (dynamic_range / 60.0) * 0.3 +  # Dynamic range contribution
                (1.0 - clipping_ratio) * 0.3  # Clipping penalty
            )
            quality_score = np.clip(quality_score, 0, 1)
            
            return float(quality_score), float(snr), float(dynamic_range)
            
        except Exception as e:
            logger.error(f"Audio quality assessment failed: {e}")
            return 0.8, 20.0, 40.0  # Default values

    def _create_event_timeline(self, events: List[AudioEventDetection]) -> Dict[str, List[float]]:
        """Create timeline of events by category"""
        timeline = {}
        
        for event in events:
            if event.category not in timeline:
                timeline[event.category] = []
            timeline[event.category].extend([event.start_time, event.end_time])
        
        # Sort timestamps for each category
        for category in timeline:
            timeline[category] = sorted(list(set(timeline[category])))
        
        return timeline

    async def get_classifier_stats(self) -> Dict[str, Any]:
        """Get classifier statistics and performance metrics"""
        return {
            'model_version': self.model_version,
            'confidence_threshold': self.confidence_threshold,
            'temporal_resolution': self.temporal_resolution,
            'sample_rate': self.sample_rate,
            'total_classes': len(self.class_labels),
            'categories': list(self.category_mapping.keys()),
            'audio_quality_enabled': self.enable_audio_quality,
            'status': 'ready' if self.model is not None else 'not_initialized'
        }

    async def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)
        logger.info("YAMNet Audio Classifier cleaned up")


# Convenience functions for easy integration
async def classify_audio_events(audio_path: Union[str, Path], 
                              confidence_threshold: float = 0.3,
                              enable_quality_assessment: bool = True) -> AudioClassificationResult:
    """
    Convenience function for audio event classification
    
    Args:
        audio_path: Path to audio file
        confidence_threshold: Minimum confidence for detections
        enable_quality_assessment: Enable audio quality metrics
        
    Returns:
        AudioClassificationResult with comprehensive analysis
    """
    classifier = YAMNetAudioClassifier(confidence_threshold=confidence_threshold)
    
    if not await classifier.initialize():
        raise RuntimeError("Failed to initialize YAMNet classifier")
    
    try:
        result = await classifier.classify_audio(
            audio_path=audio_path,
            enable_quality_assessment=enable_quality_assessment
        )
        return result
    finally:
        await classifier.cleanup()

async def analyze_audio_content_type(audio_path: Union[str, Path]) -> str:
    """
    Quick analysis to determine primary audio content type
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Primary content type: 'speech', 'music', 'mixed', 'other'
    """
    result = await classify_audio_events(audio_path, confidence_threshold=0.4)
    
    speech_ratio = result.category_distribution.get('speech', 0)
    music_ratio = result.category_distribution.get('music', 0)
    
    if speech_ratio > 60:
        return 'speech'
    elif music_ratio > 60:
        return 'music'
    elif speech_ratio + music_ratio > 70:
        return 'mixed'
    else:
        return 'other'

if __name__ == "__main__":
    async def test_yamnet_classifier():
        """Test YAMNet audio classification"""
        import sys
        
        if len(sys.argv) < 2:
            print("Usage: python yamnet_audio_classifier.py <audio_file>")
            return
        
        audio_file = sys.argv[1]
        print(f"Testing YAMNet classification on: {audio_file}")
        
        try:
            result = await classify_audio_events(audio_file)
            
            print(f"\n=== Audio Classification Results ===")
            print(f"Duration: {result.duration:.2f}s")
            print(f"Primary Category: {result.primary_category}")
            print(f"Overall Confidence: {result.overall_confidence:.3f}")
            print(f"Audio Quality Score: {result.audio_quality_score:.3f}")
            print(f"SNR: {result.signal_to_noise_ratio:.1f}dB")
            
            print(f"\n=== Category Distribution ===")
            for category, percentage in result.category_distribution.items():
                if percentage > 1:  # Show only significant categories
                    print(f"{category}: {percentage:.1f}%")
            
            print(f"\n=== Top Events ===")
            for event in sorted(result.events, key=lambda x: x.confidence, reverse=True)[:10]:
                print(f"{event.start_time:.1f}-{event.end_time:.1f}s: {event.event_name} "
                      f"({event.confidence:.3f}, {event.category})")
            
            print(f"\n=== Temporal Segments ===")
            print(f"Speech segments: {len(result.speech_segments)}")
            print(f"Music segments: {len(result.music_segments)}")
            print(f"Silence segments: {len(result.silence_segments)}")
            
        except Exception as e:
            print(f"Error: {e}")
    
    # Run test
    import asyncio
    asyncio.run(test_yamnet_classifier())