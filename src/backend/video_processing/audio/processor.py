"""
Audio Processor - Audio extraction, noise reduction, normalization, speech/music detection
"""

import os
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass
from datetime import datetime
import logging
import wave
import subprocess
import json
import tempfile

try:
    import librosa
    import soundfile as sf
    import noisereduce as nr
    AUDIO_LIBS_AVAILABLE = True
except ImportError:
    AUDIO_LIBS_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Audio processing libraries not available. Install with: pip install librosa soundfile noisereduce")

from backend.core.filesystem import SafePath
from backend.core.platform import Platform

logger = logging.getLogger(__name__)

@dataclass
class AudioMetadata:
    """Audio stream metadata"""
    sample_rate: int
    channels: int
    duration: float
    codec: str
    bitrate: int
    
@dataclass
class AudioSegment:
    """Audio segment with classification"""
    start_time: float
    end_time: float
    segment_type: str  # 'speech', 'music', 'silence', 'noise'
    confidence: float
    
@dataclass
class AudioAnalysis:
    """Complete audio analysis result"""
    metadata: AudioMetadata
    segments: List[AudioSegment]
    has_speech: bool
    has_music: bool
    noise_level: float
    peak_amplitude: float
    rms_energy: float

class AudioProcessor:
    """Audio processing and analysis engine"""
    
    def __init__(self, working_directory: str = None):
        self.platform = Platform()
        self.safe_path = SafePath()
        
        if working_directory:
            self.working_dir = self.safe_path.validate(working_directory)
        else:
            self.working_dir = self.safe_path.get_temp_dir() / "auriel_audio_processing"
            
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
    def extract_audio(self, video_path: Union[str, Path], 
                     output_path: Optional[Union[str, Path]] = None,
                     audio_format: str = "wav") -> Optional[str]:
        """Extract audio from video file"""
        video_path = self.safe_path.validate(video_path)
        
        if output_path is None:
            output_path = self.working_dir / f"{video_path.stem}_audio.{audio_format}"
        else:
            output_path = self.safe_path.validate(output_path)
            
        try:
            # Use ffmpeg to extract audio
            cmd = [
                'ffmpeg',
                '-i', str(video_path),
                '-vn',  # No video
                '-acodec', 'pcm_s16le' if audio_format == 'wav' else 'copy',
                '-ar', '44100',  # Sample rate
                '-ac', '2',  # Stereo
                '-y',
                str(output_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Audio extracted successfully: {output_path}")
                return str(output_path)
            else:
                logger.error(f"Audio extraction failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting audio: {e}")
            return None
            
    def get_audio_metadata(self, audio_path: Union[str, Path]) -> Optional[AudioMetadata]:
        """Get audio file metadata"""
        audio_path = self.safe_path.validate(audio_path)
        
        try:
            # Use ffprobe to get metadata
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_streams',
                '-select_streams', 'a:0',
                str(audio_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                stream = data['streams'][0]
                
                return AudioMetadata(
                    sample_rate=int(stream.get('sample_rate', 0)),
                    channels=int(stream.get('channels', 0)),
                    duration=float(stream.get('duration', 0)),
                    codec=stream.get('codec_name', 'unknown'),
                    bitrate=int(stream.get('bit_rate', 0))
                )
            else:
                logger.error(f"Failed to get audio metadata: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting audio metadata: {e}")
            return None
            
    def reduce_noise(self, audio_path: Union[str, Path], 
                    output_path: Optional[Union[str, Path]] = None,
                    noise_duration: float = 1.0) -> Optional[str]:
        """Reduce noise in audio file"""
        if not AUDIO_LIBS_AVAILABLE:
            logger.error("Audio libraries not available for noise reduction")
            return None
            
        audio_path = self.safe_path.validate(audio_path)
        
        if output_path is None:
            output_path = self.working_dir / f"{audio_path.stem}_denoised{audio_path.suffix}"
        else:
            output_path = self.safe_path.validate(output_path)
            
        try:
            # Load audio
            audio, sr = librosa.load(str(audio_path), sr=None)
            
            # Use first second as noise profile
            noise_sample = audio[:int(noise_duration * sr)]
            
            # Reduce noise
            reduced_audio = nr.reduce_noise(
                y=audio, 
                sr=sr,
                y_noise=noise_sample,
                prop_decrease=0.8
            )
            
            # Save denoised audio
            sf.write(str(output_path), reduced_audio, sr)
            
            logger.info(f"Noise reduction completed: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error reducing noise: {e}")
            return None
            
    def normalize_volume(self, audio_path: Union[str, Path], 
                        output_path: Optional[Union[str, Path]] = None,
                        target_db: float = -20.0) -> Optional[str]:
        """Normalize audio volume"""
        audio_path = self.safe_path.validate(audio_path)
        
        if output_path is None:
            output_path = self.working_dir / f"{audio_path.stem}_normalized{audio_path.suffix}"
        else:
            output_path = self.safe_path.validate(output_path)
            
        try:
            # Use ffmpeg for normalization
            cmd = [
                'ffmpeg',
                '-i', str(audio_path),
                '-af', f'loudnorm=I={target_db}:TP=-2.0:LRA=11.0',
                '-y',
                str(output_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Volume normalization completed: {output_path}")
                return str(output_path)
            else:
                logger.error(f"Volume normalization failed: {result.stderr}")
                return None
                
        except Exception as e:
            logger.error(f"Error normalizing volume: {e}")
            return None
            
    def detect_speech(self, audio_path: Union[str, Path], 
                     segment_duration: float = 1.0) -> List[AudioSegment]:
        """Detect speech segments in audio"""
        if not AUDIO_LIBS_AVAILABLE:
            logger.error("Audio libraries not available for speech detection")
            return []
            
        audio_path = self.safe_path.validate(audio_path)
        segments = []
        
        try:
            # Load audio
            audio, sr = librosa.load(str(audio_path), sr=None)
            
            # Calculate energy for each segment
            hop_length = int(segment_duration * sr)
            energy = []
            
            for i in range(0, len(audio), hop_length):
                segment = audio[i:i+hop_length]
                if len(segment) > 0:
                    rms = np.sqrt(np.mean(segment**2))
                    energy.append(rms)
                    
            # Detect speech based on energy threshold
            energy_array = np.array(energy)
            threshold = np.mean(energy_array) + 0.5 * np.std(energy_array)
            
            in_speech = False
            speech_start = 0
            
            for i, e in enumerate(energy):
                timestamp = i * segment_duration
                
                if e > threshold and not in_speech:
                    # Speech started
                    in_speech = True
                    speech_start = timestamp
                elif e <= threshold and in_speech:
                    # Speech ended
                    in_speech = False
                    segments.append(AudioSegment(
                        start_time=speech_start,
                        end_time=timestamp,
                        segment_type='speech',
                        confidence=0.7
                    ))
                    
            # Handle case where speech continues to end
            if in_speech:
                segments.append(AudioSegment(
                    start_time=speech_start,
                    end_time=len(energy) * segment_duration,
                    segment_type='speech',
                    confidence=0.7
                ))
                
            return segments
            
        except Exception as e:
            logger.error(f"Error detecting speech: {e}")
            return []
            
    def detect_music(self, audio_path: Union[str, Path], 
                    segment_duration: float = 3.0) -> List[AudioSegment]:
        """Detect music segments in audio"""
        if not AUDIO_LIBS_AVAILABLE:
            logger.error("Audio libraries not available for music detection")
            return []
            
        audio_path = self.safe_path.validate(audio_path)
        segments = []
        
        try:
            # Load audio
            audio, sr = librosa.load(str(audio_path), sr=None)
            
            # Calculate features for music detection
            hop_length = int(segment_duration * sr)
            
            for i in range(0, len(audio), hop_length):
                segment = audio[i:i+hop_length]
                if len(segment) < hop_length:
                    continue
                    
                # Extract features
                tempo, beats = librosa.beat.beat_track(y=segment, sr=sr)
                spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=segment, sr=sr))
                zero_crossing_rate = np.mean(librosa.feature.zero_crossing_rate(segment))
                
                # Simple heuristic for music detection
                # Music typically has regular beats, higher spectral centroid
                is_music = (
                    tempo > 60 and tempo < 200 and
                    spectral_centroid > 1500 and
                    zero_crossing_rate < 0.1
                )
                
                if is_music:
                    segments.append(AudioSegment(
                        start_time=i / sr,
                        end_time=(i + hop_length) / sr,
                        segment_type='music',
                        confidence=0.6
                    ))
                    
            # Merge adjacent music segments
            merged_segments = []
            if segments:
                current = segments[0]
                for segment in segments[1:]:
                    if segment.start_time - current.end_time < 1.0:
                        # Merge
                        current.end_time = segment.end_time
                    else:
                        merged_segments.append(current)
                        current = segment
                merged_segments.append(current)
                
            return merged_segments
            
        except Exception as e:
            logger.error(f"Error detecting music: {e}")
            return []
            
    def analyze_audio(self, audio_path: Union[str, Path]) -> Optional[AudioAnalysis]:
        """Perform complete audio analysis"""
        audio_path = self.safe_path.validate(audio_path)
        
        # Get metadata
        metadata = self.get_audio_metadata(audio_path)
        if not metadata:
            return None
            
        # Initialize analysis result
        analysis = AudioAnalysis(
            metadata=metadata,
            segments=[],
            has_speech=False,
            has_music=False,
            noise_level=0.0,
            peak_amplitude=0.0,
            rms_energy=0.0
        )
        
        if AUDIO_LIBS_AVAILABLE:
            try:
                # Load audio for analysis
                audio, sr = librosa.load(str(audio_path), sr=None)
                
                # Calculate audio statistics
                analysis.peak_amplitude = float(np.max(np.abs(audio)))
                analysis.rms_energy = float(np.sqrt(np.mean(audio**2)))
                
                # Estimate noise level (using quiet parts)
                sorted_audio = np.sort(np.abs(audio))
                noise_percentile = int(0.1 * len(sorted_audio))
                analysis.noise_level = float(np.mean(sorted_audio[:noise_percentile]))
                
                # Detect speech and music
                speech_segments = self.detect_speech(audio_path)
                music_segments = self.detect_music(audio_path)
                
                analysis.segments = speech_segments + music_segments
                analysis.has_speech = len(speech_segments) > 0
                analysis.has_music = len(music_segments) > 0
                
                # Sort segments by start time
                analysis.segments.sort(key=lambda x: x.start_time)
                
            except Exception as e:
                logger.error(f"Error analyzing audio: {e}")
                
        return analysis
        
    def extract_audio_features(self, audio_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract detailed audio features for ML applications"""
        if not AUDIO_LIBS_AVAILABLE:
            logger.error("Audio libraries not available for feature extraction")
            return {}
            
        audio_path = self.safe_path.validate(audio_path)
        features = {}
        
        try:
            # Load audio
            audio, sr = librosa.load(str(audio_path), sr=None)
            
            # Time-domain features
            features['duration'] = len(audio) / sr
            features['rms_energy'] = float(np.sqrt(np.mean(audio**2)))
            features['zero_crossing_rate'] = float(np.mean(librosa.feature.zero_crossing_rate(audio)))
            
            # Frequency-domain features
            features['spectral_centroid'] = float(np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr)))
            features['spectral_rolloff'] = float(np.mean(librosa.feature.spectral_rolloff(y=audio, sr=sr)))
            features['spectral_bandwidth'] = float(np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr)))
            
            # Rhythm features
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            features['tempo'] = float(tempo)
            features['beat_count'] = len(beats)
            
            # MFCC features (commonly used for speech/music classification)
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
            for i in range(13):
                features[f'mfcc_{i}_mean'] = float(np.mean(mfccs[i]))
                features[f'mfcc_{i}_std'] = float(np.std(mfccs[i]))
                
        except Exception as e:
            logger.error(f"Error extracting audio features: {e}")
            
        return features
        
    def split_audio_channels(self, audio_path: Union[str, Path], 
                           output_dir: Optional[Union[str, Path]] = None) -> List[str]:
        """Split multi-channel audio into separate files"""
        audio_path = self.safe_path.validate(audio_path)
        
        if output_dir is None:
            output_dir = self.working_dir
        else:
            output_dir = self.safe_path.validate(output_dir)
            
        output_paths = []
        
        # Get audio info
        metadata = self.get_audio_metadata(audio_path)
        if not metadata or metadata.channels <= 1:
            logger.warning("Audio has only one channel, no splitting needed")
            return [str(audio_path)]
            
        try:
            # Split channels using ffmpeg
            for i in range(metadata.channels):
                output_path = output_dir / f"{audio_path.stem}_channel_{i}{audio_path.suffix}"
                
                cmd = [
                    'ffmpeg',
                    '-i', str(audio_path),
                    '-map_channel', f'0.0.{i}',
                    '-y',
                    str(output_path)
                ]
                
                result = subprocess.run(cmd, capture_output=True)
                
                if result.returncode == 0:
                    output_paths.append(str(output_path))
                else:
                    logger.error(f"Failed to extract channel {i}: {result.stderr}")
                    
        except Exception as e:
            logger.error(f"Error splitting audio channels: {e}")
            
        return output_paths
        
    def enhance_audio(self, audio_path: Union[str, Path], 
                     output_path: Optional[Union[str, Path]] = None) -> Optional[str]:
        """Apply audio enhancement pipeline"""
        audio_path = self.safe_path.validate(audio_path)
        
        if output_path is None:
            output_path = self.working_dir / f"{audio_path.stem}_enhanced{audio_path.suffix}"
        else:
            output_path = self.safe_path.validate(output_path)
            
        try:
            # Step 1: Reduce noise
            denoised = self.reduce_noise(audio_path)
            if not denoised:
                denoised = str(audio_path)
                
            # Step 2: Normalize volume
            normalized = self.normalize_volume(denoised, output_path)
            
            # Cleanup intermediate files
            if denoised != str(audio_path) and Path(denoised).exists():
                Path(denoised).unlink()
                
            return normalized
            
        except Exception as e:
            logger.error(f"Error enhancing audio: {e}")
            return None