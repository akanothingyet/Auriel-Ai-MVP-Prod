"""
Mobile Audio Support - Audio Intelligence System

Native mobile support for iOS and Android audio features.
Provides optimized audio processing for mobile devices with power and performance constraints.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import logging
import platform
import os
import json
import threading
import time

logger = logging.getLogger(__name__)

class MobileOS(Enum):
    """Mobile operating systems"""
    IOS = "ios"
    ANDROID = "android"
    UNKNOWN = "unknown"

class ProcessingMode(Enum):
    """Processing modes for mobile optimization"""
    REAL_TIME = "real_time"
    BATCH = "batch"
    BACKGROUND = "background"
    LOW_POWER = "low_power"

class AudioFormat(Enum):
    """Supported mobile audio formats"""
    WAV = "wav"
    MP3 = "mp3"
    AAC = "aac"
    M4A = "m4a"
    OPUS = "opus"

@dataclass
class MobileDeviceInfo:
    """Mobile device information"""
    os_type: MobileOS
    os_version: str
    device_model: str
    cpu_cores: int
    available_memory: int  # MB
    battery_level: float  # 0-1
    is_charging: bool
    network_type: str  # wifi, cellular, etc.
    performance_tier: str  # high, medium, low

@dataclass
class MobileAudioConfig:
    """Mobile-optimized audio configuration"""
    sample_rate: int
    channels: int
    bit_depth: int
    buffer_size: int
    processing_mode: ProcessingMode
    quality_level: str  # high, medium, low
    enable_gpu: bool
    max_processing_time: float  # seconds
    power_optimization: bool

@dataclass
class MobileProcessingResult:
    """Result of mobile audio processing"""
    processed_audio: Optional[np.ndarray]
    processing_time: float
    battery_usage: float  # estimated %
    memory_usage: int  # MB
    success: bool
    error_message: Optional[str]
    optimizations_applied: List[str]

class MobileOptimizedModel(nn.Module):
    """Lightweight neural network optimized for mobile devices"""
    
    def __init__(self, input_size: int = 128, hidden_size: int = 64):
        super().__init__()
        
        # Smaller, more efficient architecture
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, 32)
        )
        
        # Quantization-friendly layers
        self.classifier = nn.Sequential(
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 8),
            nn.Sigmoid()
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        features = self.feature_extractor(x)
        output = self.classifier(features)
        return output

class MobileAudioSupport:
    """Native mobile audio support system"""
    
    def __init__(self):
        self.mobile_model = MobileOptimizedModel()
        self.device_info = self._detect_mobile_device()
        self.audio_config = self._get_optimal_config()
        self.performance_monitor = MobilePerformanceMonitor()
        
        # Mobile-specific optimizations
        self.processing_cache = {}
        self.background_processing_queue = []
        self.is_background_processing = False
        
        # Platform-specific handlers
        self.ios_handler = IOSAudioHandler() if self.device_info.os_type == MobileOS.IOS else None
        self.android_handler = AndroidAudioHandler() if self.device_info.os_type == MobileOS.ANDROID else None
        
        # Initialize mobile optimization
        self._initialize_mobile_optimization()
    
    def _detect_mobile_device(self) -> MobileDeviceInfo:
        """Detect mobile device information"""
        try:
            system = platform.system().lower()
            
            if system == "darwin" and "iphone" in platform.machine().lower():
                os_type = MobileOS.IOS
            elif system == "linux" and "android" in platform.release().lower():
                os_type = MobileOS.ANDROID
            else:
                os_type = MobileOS.UNKNOWN
            
            # Get device specifications (simplified for demo)
            device_info = MobileDeviceInfo(
                os_type=os_type,
                os_version=platform.release(),
                device_model=platform.machine(),
                cpu_cores=os.cpu_count() or 4,
                available_memory=self._get_available_memory(),
                battery_level=self._get_battery_level(),
                is_charging=self._is_device_charging(),
                network_type=self._get_network_type(),
                performance_tier=self._determine_performance_tier()
            )
            
            return device_info
            
        except Exception as e:
            logger.error(f"Error detecting mobile device: {e}")
            return MobileDeviceInfo(
                os_type=MobileOS.UNKNOWN,
                os_version="unknown",
                device_model="unknown",
                cpu_cores=4,
                available_memory=2048,
                battery_level=1.0,
                is_charging=True,
                network_type="wifi",
                performance_tier="medium"
            )
    
    def _get_available_memory(self) -> int:
        """Get available memory in MB"""
        try:
            # Platform-specific memory detection
            if self.device_info and self.device_info.os_type == MobileOS.IOS:
                return self._get_ios_memory()
            elif self.device_info and self.device_info.os_type == MobileOS.ANDROID:
                return self._get_android_memory()
            else:
                return 2048  # Default 2GB
        except:
            return 2048
    
    def _get_ios_memory(self) -> int:
        """Get iOS device memory"""
        # Simplified - would use iOS-specific APIs
        return 4096  # Assume 4GB for modern iOS devices
    
    def _get_android_memory(self) -> int:
        """Get Android device memory"""
        try:
            # Try to read from /proc/meminfo
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    if 'MemAvailable' in line:
                        mem_kb = int(line.split()[1])
                        return mem_kb // 1024  # Convert to MB
            return 2048
        except:
            return 2048
    
    def _get_battery_level(self) -> float:
        """Get current battery level"""
        try:
            if self.device_info and self.device_info.os_type == MobileOS.ANDROID:
                return self._get_android_battery()
            elif self.device_info and self.device_info.os_type == MobileOS.IOS:
                return self._get_ios_battery()
            else:
                return 1.0  # Default full battery
        except:
            return 1.0
    
    def _get_android_battery(self) -> float:
        """Get Android battery level"""
        try:
            # Try to read battery level from system
            battery_path = '/sys/class/power_supply/battery/capacity'
            if os.path.exists(battery_path):
                with open(battery_path, 'r') as f:
                    level = int(f.read().strip())
                    return level / 100.0
            return 1.0
        except:
            return 1.0
    
    def _get_ios_battery(self) -> float:
        """Get iOS battery level"""
        # Would use iOS-specific APIs
        return 1.0
    
    def _is_device_charging(self) -> bool:
        """Check if device is charging"""
        try:
            if self.device_info and self.device_info.os_type == MobileOS.ANDROID:
                charging_path = '/sys/class/power_supply/battery/status'
                if os.path.exists(charging_path):
                    with open(charging_path, 'r') as f:
                        status = f.read().strip().lower()
                        return status in ['charging', 'full']
            return True  # Default assume charging
        except:
            return True
    
    def _get_network_type(self) -> str:
        """Get network connection type"""
        # Simplified - would use platform-specific APIs
        return "wifi"
    
    def _determine_performance_tier(self) -> str:
        """Determine device performance tier"""
        try:
            cpu_cores = self.device_info.cpu_cores if self.device_info else 4
            memory = self.device_info.available_memory if self.device_info else 2048
            
            if cpu_cores >= 8 and memory >= 6144:  # 6GB+
                return "high"
            elif cpu_cores >= 4 and memory >= 3072:  # 3GB+
                return "medium"
            else:
                return "low"
        except:
            return "medium"
    
    def _get_optimal_config(self) -> MobileAudioConfig:
        """Get optimal audio configuration for device"""
        if not self.device_info:
            return self._get_default_config()
        
        # Adjust based on performance tier
        if self.device_info.performance_tier == "high":
            return MobileAudioConfig(
                sample_rate=44100,
                channels=2,
                bit_depth=16,
                buffer_size=1024,
                processing_mode=ProcessingMode.REAL_TIME,
                quality_level="high",
                enable_gpu=True,
                max_processing_time=2.0,
                power_optimization=False
            )
        elif self.device_info.performance_tier == "medium":
            return MobileAudioConfig(
                sample_rate=22050,
                channels=2,
                bit_depth=16,
                buffer_size=2048,
                processing_mode=ProcessingMode.BATCH,
                quality_level="medium",
                enable_gpu=True,
                max_processing_time=5.0,
                power_optimization=True
            )
        else:  # low performance
            return MobileAudioConfig(
                sample_rate=16000,
                channels=1,
                bit_depth=16,
                buffer_size=4096,
                processing_mode=ProcessingMode.LOW_POWER,
                quality_level="low",
                enable_gpu=False,
                max_processing_time=10.0,
                power_optimization=True
            )
    
    def _get_default_config(self) -> MobileAudioConfig:
        """Get default configuration"""
        return MobileAudioConfig(
            sample_rate=22050,
            channels=2,
            bit_depth=16,
            buffer_size=2048,
            processing_mode=ProcessingMode.BATCH,
            quality_level="medium",
            enable_gpu=False,
            max_processing_time=5.0,
            power_optimization=True
        )
    
    def _initialize_mobile_optimization(self):
        """Initialize mobile-specific optimizations"""
        try:
            # Enable mobile-optimized PyTorch settings
            if torch.backends.mkldnn.is_available():
                torch.backends.mkldnn.enabled = True
            
            # Optimize for mobile inference
            self.mobile_model.eval()
            
            # Apply quantization if supported
            if hasattr(torch.quantization, 'quantize_dynamic'):
                self.mobile_model = torch.quantization.quantize_dynamic(
                    self.mobile_model, {nn.Linear}, dtype=torch.qint8
                )
            
            logger.info("Mobile optimization initialized")
            
        except Exception as e:
            logger.error(f"Error initializing mobile optimization: {e}")
    
    def process_audio_mobile(self, audio_data: np.ndarray,
                           sample_rate: int,
                           processing_type: str = "enhancement") -> MobileProcessingResult:
        """
        Process audio with mobile optimizations
        
        Args:
            audio_data: Input audio data
            sample_rate: Sample rate
            processing_type: Type of processing to apply
            
        Returns:
            MobileProcessingResult with processed audio and metrics
        """
        start_time = time.time()
        start_battery = self.device_info.battery_level
        optimizations_applied = []
        
        try:
            # Check if processing should be deferred
            if self._should_defer_processing():
                return self._defer_to_background(audio_data, sample_rate, processing_type)
            
            # Apply mobile-specific preprocessing
            processed_audio, preprocess_opts = self._mobile_preprocess(audio_data, sample_rate)
            optimizations_applied.extend(preprocess_opts)
            
            # Select processing method based on type and device capabilities
            if processing_type == "enhancement":
                result_audio = self._mobile_audio_enhancement(processed_audio, sample_rate)
            elif processing_type == "analysis":
                result_audio = self._mobile_audio_analysis(processed_audio, sample_rate)
            elif processing_type == "compression":
                result_audio = self._mobile_audio_compression(processed_audio, sample_rate)
            else:
                result_audio = processed_audio
            
            # Apply mobile-specific postprocessing
            final_audio, postprocess_opts = self._mobile_postprocess(result_audio, sample_rate)
            optimizations_applied.extend(postprocess_opts)
            
            # Calculate metrics
            processing_time = time.time() - start_time
            battery_usage = max(0.0, start_battery - self.device_info.battery_level)
            memory_usage = self._estimate_memory_usage(len(audio_data))
            
            return MobileProcessingResult(
                processed_audio=final_audio,
                processing_time=processing_time,
                battery_usage=battery_usage,
                memory_usage=memory_usage,
                success=True,
                error_message=None,
                optimizations_applied=optimizations_applied
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Error in mobile audio processing: {e}")
            
            return MobileProcessingResult(
                processed_audio=None,
                processing_time=processing_time,
                battery_usage=0.0,
                memory_usage=0,
                success=False,
                error_message=str(e),
                optimizations_applied=optimizations_applied
            )
    
    def _should_defer_processing(self) -> bool:
        """Check if processing should be deferred based on device state"""
        # Defer if battery is low and not charging
        if self.device_info.battery_level < 0.2 and not self.device_info.is_charging:
            return True
        
        # Defer if memory is low
        if self.device_info.available_memory < 512:  # Less than 512MB
            return True
        
        # Defer if device is in low power mode
        if self.audio_config.power_optimization and self.device_info.battery_level < 0.3:
            return True
        
        return False
    
    def _defer_to_background(self, audio_data: np.ndarray, 
                           sample_rate: int, 
                           processing_type: str) -> MobileProcessingResult:
        """Defer processing to background queue"""
        task = {
            'audio_data': audio_data,
            'sample_rate': sample_rate,
            'processing_type': processing_type,
            'timestamp': datetime.now()
        }
        
        self.background_processing_queue.append(task)
        
        return MobileProcessingResult(
            processed_audio=None,
            processing_time=0.0,
            battery_usage=0.0,
            memory_usage=0,
            success=False,
            error_message="Processing deferred to background due to device constraints",
            optimizations_applied=["background_deferral"]
        )
    
    def _mobile_preprocess(self, audio_data: np.ndarray, 
                         sample_rate: int) -> Tuple[np.ndarray, List[str]]:
        """Apply mobile-specific preprocessing"""
        optimizations = []
        processed_audio = audio_data.copy()
        
        # Resample if needed for mobile optimization
        if sample_rate != self.audio_config.sample_rate:
            processed_audio = librosa.resample(
                processed_audio, 
                orig_sr=sample_rate, 
                target_sr=self.audio_config.sample_rate
            )
            optimizations.append("resampling")
        
        # Convert to mono if device has low performance
        if (self.audio_config.channels == 1 and 
            len(processed_audio.shape) > 1):
            processed_audio = np.mean(processed_audio, axis=1)
            optimizations.append("mono_conversion")
        
        # Apply mobile-specific audio normalization
        if np.max(np.abs(processed_audio)) > 0.8:
            processed_audio = processed_audio / np.max(np.abs(processed_audio)) * 0.8
            optimizations.append("mobile_normalization")
        
        return processed_audio, optimizations
    
    def _mobile_postprocess(self, audio_data: np.ndarray, 
                          sample_rate: int) -> Tuple[np.ndarray, List[str]]:
        """Apply mobile-specific postprocessing"""
        optimizations = []
        processed_audio = audio_data.copy()
        
        # Apply mobile-friendly loudness
        target_lufs = -16.0 if self.device_info.performance_tier == "high" else -14.0
        processed_audio = self._apply_mobile_loudness(processed_audio, target_lufs)
        optimizations.append("mobile_loudness")
        
        # Apply mobile-specific filtering
        if self.audio_config.power_optimization:
            processed_audio = self._apply_power_efficient_filtering(processed_audio, sample_rate)
            optimizations.append("power_efficient_filtering")
        
        return processed_audio, optimizations
    
    def _mobile_audio_enhancement(self, audio_data: np.ndarray, 
                                sample_rate: int) -> np.ndarray:
        """Mobile-optimized audio enhancement"""
        try:
            # Extract lightweight features
            features = self._extract_mobile_features(audio_data, sample_rate)
            
            # Use mobile model for enhancement parameters
            feature_tensor = torch.tensor(features, dtype=torch.float32).unsqueeze(0)
            
            with torch.no_grad():
                enhancement_params = self.mobile_model(feature_tensor)
                params = enhancement_params.cpu().numpy().flatten()
            
            # Apply lightweight enhancements
            enhanced_audio = audio_data.copy()
            
            # Simple EQ (mobile-optimized)
            enhanced_audio = self._apply_mobile_eq(enhanced_audio, sample_rate, params[:3])
            
            # Simple compression
            enhanced_audio = self._apply_mobile_compression(enhanced_audio, params[3])
            
            # Simple noise gate
            enhanced_audio = self._apply_mobile_noise_gate(enhanced_audio, params[4])
            
            return enhanced_audio
            
        except Exception as e:
            logger.error(f"Error in mobile audio enhancement: {e}")
            return audio_data
    
    def _mobile_audio_analysis(self, audio_data: np.ndarray, 
                             sample_rate: int) -> np.ndarray:
        """Mobile-optimized audio analysis"""
        try:
            # Lightweight feature extraction for analysis
            features = self._extract_mobile_features(audio_data, sample_rate)
            
            # Store analysis results
            analysis_result = {
                'tempo': features[0] * 200,  # Denormalize tempo
                'energy': features[1],
                'spectral_centroid': features[2] * 4000,  # Denormalize
                'mobile_optimized': True,
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache results for future use
            audio_hash = hash(audio_data.tobytes()) % 100000
            self.processing_cache[audio_hash] = analysis_result
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Error in mobile audio analysis: {e}")
            return audio_data
    
    def _mobile_audio_compression(self, audio_data: np.ndarray, 
                                sample_rate: int) -> np.ndarray:
        """Mobile-optimized audio compression"""
        try:
            # Simple but effective compression for mobile
            
            # Dynamic range compression
            threshold = 0.7
            ratio = 3.0
            
            compressed_audio = audio_data.copy()
            over_threshold = np.abs(compressed_audio) > threshold
            
            compressed_audio[over_threshold] = np.sign(compressed_audio[over_threshold]) * (
                threshold + (np.abs(compressed_audio[over_threshold]) - threshold) / ratio
            )
            
            # Makeup gain
            makeup_gain = 1.0 / (1.0 - 0.3)
            compressed_audio *= makeup_gain
            
            # Prevent clipping
            compressed_audio = np.clip(compressed_audio, -0.95, 0.95)
            
            return compressed_audio
            
        except Exception as e:
            logger.error(f"Error in mobile audio compression: {e}")
            return audio_data
    
    def _extract_mobile_features(self, audio_data: np.ndarray, 
                               sample_rate: int) -> np.ndarray:
        """Extract lightweight features optimized for mobile"""
        try:
            # Basic features that don't require heavy computation
            rms_energy = np.sqrt(np.mean(audio_data**2))
            peak_amplitude = np.max(np.abs(audio_data))
            
            # Simplified spectral features
            stft = librosa.stft(audio_data, hop_length=1024)  # Larger hop for efficiency
            magnitude = np.abs(stft)
            
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(
                y=audio_data, sr=sample_rate, hop_length=1024
            )) / 4000.0  # Normalize
            
            # Basic tempo estimation
            try:
                tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sample_rate)
                tempo_normalized = tempo / 200.0  # Normalize
            except:
                tempo_normalized = 0.6  # Default
            
            # Zero crossing rate
            zcr = np.mean(librosa.feature.zero_crossing_rate(audio_data, hop_length=1024))
            
            # Create feature vector (much smaller than desktop version)
            features = np.array([
                tempo_normalized,
                rms_energy,
                spectral_centroid,
                peak_amplitude,
                zcr
            ])
            
            # Pad to expected size for mobile model
            target_size = 128
            if len(features) < target_size:
                features = np.pad(features, (0, target_size - len(features)), 'constant')
            
            return features[:target_size]
            
        except Exception as e:
            logger.error(f"Error extracting mobile features: {e}")
            return np.zeros(128)
    
    def _apply_mobile_eq(self, audio_data: np.ndarray, 
                        sample_rate: int, 
                        eq_params: np.ndarray) -> np.ndarray:
        """Apply mobile-optimized EQ"""
        try:
            # Simple 3-band EQ optimized for mobile
            fft = np.fft.fft(audio_data)
            freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)
            
            # Low band (0-250 Hz)
            low_mask = np.abs(freqs) <= 250
            fft[low_mask] *= (1.0 + eq_params[0] * 0.3)
            
            # Mid band (250-2000 Hz)
            mid_mask = (np.abs(freqs) > 250) & (np.abs(freqs) <= 2000)
            fft[mid_mask] *= (1.0 + eq_params[1] * 0.3)
            
            # High band (2000+ Hz)
            high_mask = np.abs(freqs) > 2000
            fft[high_mask] *= (1.0 + eq_params[2] * 0.3)
            
            return np.real(np.fft.ifft(fft))
            
        except Exception as e:
            logger.error(f"Error applying mobile EQ: {e}")
            return audio_data
    
    def _apply_mobile_compression(self, audio_data: np.ndarray, 
                                compression_param: float) -> np.ndarray:
        """Apply mobile-optimized compression"""
        try:
            threshold = 0.6
            ratio = 1.0 + compression_param * 4.0  # 1:1 to 5:1
            
            compressed = audio_data.copy()
            over_threshold = np.abs(compressed) > threshold
            
            compressed[over_threshold] = np.sign(compressed[over_threshold]) * (
                threshold + (np.abs(compressed[over_threshold]) - threshold) / ratio
            )
            
            # Makeup gain
            makeup = 1.0 + compression_param * 0.2
            compressed *= makeup
            
            return compressed
            
        except Exception as e:
            logger.error(f"Error applying mobile compression: {e}")
            return audio_data
    
    def _apply_mobile_noise_gate(self, audio_data: np.ndarray, 
                               gate_param: float) -> np.ndarray:
        """Apply mobile-optimized noise gate"""
        try:
            threshold = gate_param * 0.1  # 0-10% threshold
            
            gated = audio_data.copy()
            below_threshold = np.abs(gated) < threshold
            gated[below_threshold] *= 0.1  # Reduce by 90%
            
            return gated
            
        except Exception as e:
            logger.error(f"Error applying mobile noise gate: {e}")
            return audio_data
    
    def _apply_mobile_loudness(self, audio_data: np.ndarray, 
                             target_lufs: float) -> np.ndarray:
        """Apply mobile-friendly loudness normalization"""
        try:
            # Simplified loudness normalization
            current_rms = np.sqrt(np.mean(audio_data**2))
            target_rms = 0.3 if target_lufs == -16.0 else 0.4  # Simplified mapping
            
            if current_rms > 0:
                gain = target_rms / current_rms
                normalized = audio_data * gain
                
                # Prevent clipping
                if np.max(np.abs(normalized)) > 0.95:
                    normalized = normalized / np.max(np.abs(normalized)) * 0.95
                
                return normalized
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Error applying mobile loudness: {e}")
            return audio_data
    
    def _apply_power_efficient_filtering(self, audio_data: np.ndarray, 
                                       sample_rate: int) -> np.ndarray:
        """Apply power-efficient filtering"""
        try:
            # Simple high-pass filter to remove DC offset and subsonic content
            # This saves processing power on mobile devices
            
            from scipy.signal import butter, filtfilt
            
            # High-pass filter at 40 Hz
            nyquist = sample_rate // 2
            cutoff = 40 / nyquist
            
            b, a = butter(2, cutoff, btype='high')
            filtered = filtfilt(b, a, audio_data)
            
            return filtered
            
        except Exception as e:
            logger.error(f"Error applying power efficient filtering: {e}")
            return audio_data
    
    def _estimate_memory_usage(self, audio_length: int) -> int:
        """Estimate memory usage in MB"""
        # Rough estimation based on audio length and processing complexity
        base_memory = audio_length * 4 / (1024 * 1024)  # 4 bytes per sample, convert to MB
        processing_overhead = base_memory * 2  # Processing typically doubles memory usage
        
        return int(base_memory + processing_overhead)
    
    def get_mobile_status(self) -> Dict[str, Any]:
        """Get current mobile device status"""
        return {
            'device_info': {
                'os_type': self.device_info.os_type.value,
                'os_version': self.device_info.os_version,
                'device_model': self.device_info.device_model,
                'cpu_cores': self.device_info.cpu_cores,
                'available_memory': self.device_info.available_memory,
                'performance_tier': self.device_info.performance_tier
            },
            'current_status': {
                'battery_level': self.device_info.battery_level,
                'is_charging': self.device_info.is_charging,
                'network_type': self.device_info.network_type
            },
            'audio_config': {
                'sample_rate': self.audio_config.sample_rate,
                'channels': self.audio_config.channels,
                'processing_mode': self.audio_config.processing_mode.value,
                'quality_level': self.audio_config.quality_level,
                'power_optimization': self.audio_config.power_optimization
            },
            'background_queue': len(self.background_processing_queue),
            'cache_size': len(self.processing_cache)
        }
    
    def optimize_for_battery(self, enable: bool = True):
        """Optimize settings for battery conservation"""
        if enable:
            self.audio_config.processing_mode = ProcessingMode.LOW_POWER
            self.audio_config.sample_rate = min(self.audio_config.sample_rate, 22050)
            self.audio_config.channels = 1
            self.audio_config.power_optimization = True
            self.audio_config.enable_gpu = False
        else:
            # Restore optimal settings based on device
            self.audio_config = self._get_optimal_config()
    
    def process_background_queue(self):
        """Process queued background tasks"""
        if self.is_background_processing or not self.background_processing_queue:
            return
        
        self.is_background_processing = True
        
        try:
            while self.background_processing_queue:
                # Check if we should continue processing
                if (self.device_info.battery_level < 0.15 or 
                    not self.device_info.is_charging):
                    break
                
                task = self.background_processing_queue.pop(0)
                
                # Process the deferred task
                result = self.process_audio_mobile(
                    task['audio_data'],
                    task['sample_rate'],
                    task['processing_type']
                )
                
                # Store result if successful
                if result.success:
                    task_hash = hash(task['audio_data'].tobytes()) % 100000
                    self.processing_cache[task_hash] = result
                
        finally:
            self.is_background_processing = False

class MobilePerformanceMonitor:
    """Monitor mobile performance metrics"""
    
    def __init__(self):
        self.metrics = {
            'total_processing_time': 0.0,
            'total_battery_usage': 0.0,
            'total_memory_usage': 0,
            'successful_processes': 0,
            'failed_processes': 0,
            'optimizations_applied': []
        }
    
    def record_processing(self, result: MobileProcessingResult):
        """Record processing result"""
        self.metrics['total_processing_time'] += result.processing_time
        self.metrics['total_battery_usage'] += result.battery_usage
        self.metrics['total_memory_usage'] += result.memory_usage
        
        if result.success:
            self.metrics['successful_processes'] += 1
        else:
            self.metrics['failed_processes'] += 1
        
        self.metrics['optimizations_applied'].extend(result.optimizations_applied)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get performance report"""
        total_processes = self.metrics['successful_processes'] + self.metrics['failed_processes']
        
        return {
            'total_processes': total_processes,
            'success_rate': self.metrics['successful_processes'] / max(1, total_processes),
            'average_processing_time': self.metrics['total_processing_time'] / max(1, total_processes),
            'average_battery_usage': self.metrics['total_battery_usage'] / max(1, total_processes),
            'average_memory_usage': self.metrics['total_memory_usage'] / max(1, total_processes),
            'most_common_optimizations': self._get_common_optimizations()
        }
    
    def _get_common_optimizations(self) -> Dict[str, int]:
        """Get most commonly applied optimizations"""
        from collections import Counter
        return dict(Counter(self.metrics['optimizations_applied']).most_common(5))

class IOSAudioHandler:
    """iOS-specific audio handling"""
    
    def __init__(self):
        self.ios_optimizations = {
            'use_accelerate_framework': True,
            'use_core_audio': True,
            'use_metal_performance_shaders': True
        }
    
    def optimize_for_ios(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply iOS-specific optimizations"""
        # Placeholder for iOS-specific optimizations
        # Would use iOS frameworks like Accelerate, Core Audio, etc.
        return audio_data

class AndroidAudioHandler:
    """Android-specific audio handling"""
    
    def __init__(self):
        self.android_optimizations = {
            'use_ndk_audio': True,
            'use_oboe_library': True,
            'use_nnapi': True
        }
    
    def optimize_for_android(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply Android-specific optimizations"""
        # Placeholder for Android-specific optimizations
        # Would use Android NDK, Oboe, NNAPI, etc.
        return audio_data

# Utility functions for mobile audio support
def detect_mobile_capabilities() -> Dict[str, bool]:
    """Detect mobile device capabilities"""
    capabilities = {
        'gpu_acceleration': False,
        'hardware_encoding': False,
        'low_latency_audio': False,
        'high_quality_audio': False,
        'background_processing': False
    }
    
    try:
        # Check for GPU acceleration
        if torch.cuda.is_available() or hasattr(torch.backends, 'mps'):
            capabilities['gpu_acceleration'] = True
        
        # Check for other capabilities (platform-specific)
        system = platform.system().lower()
        
        if system == "darwin":  # iOS
            capabilities['hardware_encoding'] = True
            capabilities['high_quality_audio'] = True
            capabilities['low_latency_audio'] = True
        elif "android" in platform.release().lower():
            capabilities['background_processing'] = True
            capabilities['hardware_encoding'] = True
        
    except Exception as e:
        logger.error(f"Error detecting mobile capabilities: {e}")
    
    return capabilities

def get_optimal_mobile_settings(device_info: MobileDeviceInfo) -> Dict[str, Any]:
    """Get optimal settings for mobile device"""
    settings = {
        'max_processing_threads': min(4, device_info.cpu_cores),
        'buffer_size': 2048,
        'enable_real_time': device_info.performance_tier == "high",
        'enable_background_processing': device_info.performance_tier in ["high", "medium"],
        'max_memory_usage': device_info.available_memory * 0.3,  # Use max 30% of available memory
        'enable_power_optimization': device_info.battery_level < 0.5
    }
    
    return settings