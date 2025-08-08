"""
Audio Source Separation Data Models - Phase 9 Checkpoint 9.7
Comprehensive data models for 4-stem audio separation system.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any, Union
import numpy as np
from pathlib import Path

class StemType(Enum):
    """Audio stem types for separation"""
    DRUMS = "drums"
    BASS = "bass" 
    VOCALS = "vocals"
    OTHER = "other"
    MIXED = "mixed"  # Original audio

class SeparationQuality(Enum):
    """Quality settings for audio separation"""
    LOW = "low"       # Fast processing, lower quality
    MEDIUM = "medium" # Balanced quality/speed
    HIGH = "high"     # Best quality, slower processing
    ULTRA = "ultra"   # Maximum quality for professional use

class DemucsModel(Enum):
    """Available Demucs model variants"""
    HTDEMUCS = "htdemucs"           # Hybrid Transformer Demucs (best quality)
    HTDEMUCS_FT = "htdemucs_ft"     # Fine-tuned version
    HDEMUCS_MMI = "hdemucs_mmi"     # Multi-domain model
    MDXNET = "mdxnet"               # MDX-Net model
    REPRO_MDXNET = "repro_mdxnet"   # Reproduced MDX-Net

@dataclass
class StemQuality:
    """Quality metrics for separated stems"""
    sdr: float = 0.0  # Signal-to-Distortion Ratio (dB)
    sir: float = 0.0  # Signal-to-Interference Ratio (dB) 
    sar: float = 0.0  # Signal-to-Artifacts Ratio (dB)
    snr: float = 0.0  # Signal-to-Noise Ratio (dB)
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "sdr": self.sdr,
            "sir": self.sir,
            "sar": self.sar,
            "snr": self.snr
        }

@dataclass
class AudioStem:
    """Individual audio stem data"""
    stem_type: StemType
    audio_data: np.ndarray
    sample_rate: int
    quality_metrics: Optional[StemQuality] = None
    processing_time: float = 0.0
    file_path: Optional[str] = None
    duration: float = 0.0
    
    def __post_init__(self):
        if self.audio_data is not None and len(self.audio_data) > 0:
            self.duration = len(self.audio_data) / self.sample_rate

@dataclass
class SeparationConfig:
    """Configuration for audio separation processing"""
    # Model selection
    model_name: DemucsModel = DemucsModel.HTDEMUCS
    quality: SeparationQuality = SeparationQuality.HIGH
    
    # Processing options
    use_gpu: bool = True
    batch_size: int = 1
    segment_length: Optional[int] = None  # Auto-determine if None
    overlap: float = 0.25  # Overlap ratio for segmentation
    
    # Output options
    output_format: str = "wav"  # wav, flac, mp3
    output_quality: str = "24bit"  # 16bit, 24bit, 32bit
    normalize_stems: bool = True
    
    # Performance options
    num_workers: int = 4
    device: Optional[str] = None  # Auto-detect if None
    cache_directory: Optional[str] = None
    
    # Advanced options
    shifts: int = 1  # Number of random shifts for better separation
    split: bool = True  # Split stereo processing
    jobs: int = 0  # 0 for auto CPU core detection
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name.value,
            "quality": self.quality.value,
            "use_gpu": self.use_gpu,
            "batch_size": self.batch_size,
            "segment_length": self.segment_length,
            "overlap": self.overlap,
            "output_format": self.output_format,
            "output_quality": self.output_quality,
            "normalize_stems": self.normalize_stems,
            "num_workers": self.num_workers,
            "device": self.device,
            "shifts": self.shifts,
            "split": self.split,
            "jobs": self.jobs
        }

@dataclass
class AudioSeparationRequest:
    """Request for audio source separation"""
    request_id: str
    audio_file_path: Optional[str] = None
    audio_data: Optional[np.ndarray] = None
    sample_rate: Optional[int] = None
    
    # Separation options
    config: SeparationConfig = field(default_factory=SeparationConfig)
    target_stems: List[StemType] = field(default_factory=lambda: [
        StemType.DRUMS, StemType.BASS, StemType.VOCALS, StemType.OTHER
    ])
    
    # Output options
    output_directory: Optional[str] = None
    save_stems: bool = True
    return_audio_data: bool = True
    
    # Processing options
    enable_quality_metrics: bool = True
    enable_remixing: bool = False  # For remix culture enablement
    
    # Integration options
    integration_options: Dict[str, Any] = field(default_factory=dict)
    timestamp: Optional[float] = None
    
    def __post_init__(self):
        if not self.audio_file_path and self.audio_data is None:
            raise ValueError("Either audio_file_path or audio_data must be provided")
        
        if self.audio_data is not None and self.sample_rate is None:
            raise ValueError("sample_rate must be provided when using audio_data")

@dataclass
class AudioSeparationResult:
    """Result from audio source separation"""
    request_id: str
    stems: Dict[StemType, AudioStem]
    processing_time: float
    total_duration: float
    sample_rate: int
    
    # Quality metrics
    overall_quality: Optional[StemQuality] = None
    separation_success: bool = True
    
    # Model information
    model_used: str = ""
    config_used: Optional[Dict[str, Any]] = None
    
    # Performance metrics
    real_time_factor: float = 1.0  # Processing time vs audio duration
    gpu_utilization: float = 0.0
    memory_usage: float = 0.0  # MB
    
    # Output information
    output_files: Dict[StemType, str] = field(default_factory=dict)
    total_output_size: int = 0  # Bytes
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_stem(self, stem_type: StemType) -> Optional[AudioStem]:
        """Get specific stem by type"""
        return self.stems.get(stem_type)
    
    def get_quality_summary(self) -> Dict[str, float]:
        """Get overall quality summary"""
        if not self.overall_quality:
            return {}
        return self.overall_quality.to_dict()
    
    def is_high_quality(self, min_sdr: float = 5.0) -> bool:
        """Check if separation meets high quality standards"""
        if not self.overall_quality:
            return False
        return self.overall_quality.sdr >= min_sdr

@dataclass
class BatchSeparationRequest:
    """Batch processing request for multiple audio files"""
    batch_id: str
    audio_requests: List[AudioSeparationRequest]
    
    # Batch options
    max_parallel: int = 4
    preserve_order: bool = True
    continue_on_error: bool = True
    
    # Output options
    batch_output_directory: Optional[str] = None
    generate_batch_report: bool = True

@dataclass
class BatchSeparationResult:
    """Result from batch audio separation"""
    batch_id: str
    results: List[AudioSeparationResult]
    
    # Batch metrics
    total_processing_time: float = 0.0
    successful_separations: int = 0
    failed_separations: int = 0
    
    # Quality statistics
    average_sdr: float = 0.0
    quality_distribution: Dict[str, int] = field(default_factory=dict)
    
    # Performance statistics
    average_real_time_factor: float = 1.0
    total_audio_duration: float = 0.0
    throughput: float = 0.0  # Minutes of audio per minute of processing
    
    def get_success_rate(self) -> float:
        """Get batch success rate"""
        total = len(self.results)
        if total == 0:
            return 0.0
        return self.successful_separations / total
    
    def get_failed_requests(self) -> List[str]:
        """Get IDs of failed separation requests"""
        return [r.request_id for r in self.results if not r.separation_success]

# Utility types for integration
SeparationCallback = callable[[float], None]  # Progress callback
QualityValidator = callable[[AudioSeparationResult], bool]  # Quality validation