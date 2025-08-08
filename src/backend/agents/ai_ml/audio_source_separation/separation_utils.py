"""
Audio Separation Utilities - Phase 9 Checkpoint 9.7
Utility functions and helpers for audio source separation system.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple, Union
import numpy as np
import torch
import torchaudio
from pathlib import Path
import tempfile
import shutil
import json
import time

from .audio_separation_models import (
    AudioSeparationRequest,
    AudioSeparationResult,
    AudioStem,
    StemType,
    StemQuality,
    SeparationConfig,
    SeparationQuality,
    DemucsModel
)
from .separation_engine import AudioSeparationEngine

logger = logging.getLogger(__name__)

async def create_audio_separation_engine(config: Optional[SeparationConfig] = None) -> AudioSeparationEngine:
    """
    Factory function to create and initialize an AudioSeparationEngine.
    
    Args:
        config: Optional separation configuration
        
    Returns:
        Initialized AudioSeparationEngine instance
    """
    try:
        engine = AudioSeparationEngine(config)
        success = await engine.initialize()
        
        if not success:
            raise RuntimeError("Failed to initialize AudioSeparationEngine")
        
        return engine
        
    except Exception as e:
        logger.error(f"Failed to create audio separation engine: {e}")
        raise

def load_audio_file(file_path: Union[str, Path], 
                   target_sample_rate: Optional[int] = None) -> Tuple[np.ndarray, int]:
    """
    Load audio file with optional resampling.
    
    Args:
        file_path: Path to audio file
        target_sample_rate: Optional target sample rate for resampling
        
    Returns:
        Tuple of (audio_data, sample_rate)
    """
    try:
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        
        # Load audio using torchaudio
        waveform, sample_rate = torchaudio.load(str(file_path))
        
        # Resample if needed
        if target_sample_rate and sample_rate != target_sample_rate:
            resampler = torchaudio.transforms.Resample(sample_rate, target_sample_rate)
            waveform = resampler(waveform)
            sample_rate = target_sample_rate
        
        # Convert to numpy array
        audio_data = waveform.numpy()
        
        logger.info(f"Loaded audio: {file_path}, shape: {audio_data.shape}, SR: {sample_rate}")
        return audio_data, int(sample_rate)
        
    except Exception as e:
        logger.error(f"Failed to load audio file {file_path}: {e}")
        raise

def save_stems_to_files(stems: Dict[StemType, AudioStem], 
                       output_directory: Union[str, Path],
                       base_filename: str,
                       output_format: str = "wav",
                       quality: str = "24bit") -> Dict[StemType, str]:
    """
    Save separated audio stems to individual files.
    
    Args:
        stems: Dictionary of separated stems
        output_directory: Directory to save files
        base_filename: Base filename for stem files
        output_format: Output audio format (wav, flac, mp3)
        quality: Audio quality (16bit, 24bit, 32bit)
        
    Returns:
        Dictionary mapping stem types to saved file paths
    """
    try:
        output_dir = Path(output_directory)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        saved_files = {}
        
        for stem_type, stem in stems.items():
            # Generate filename
            filename = f"{base_filename}_{stem_type.value}.{output_format}"
            file_path = output_dir / filename
            
            # Convert audio data to tensor
            audio_tensor = torch.from_numpy(stem.audio_data).float()
            
            # Ensure correct shape (channels first)
            if len(audio_tensor.shape) == 1:
                audio_tensor = audio_tensor.unsqueeze(0)
            elif len(audio_tensor.shape) == 2 and audio_tensor.shape[0] > audio_tensor.shape[1]:
                # If shape suggests channels last, transpose
                audio_tensor = audio_tensor.transpose(0, 1)
            
            # Determine encoding parameters
            encoding = None
            bits_per_sample = None
            
            if output_format == "wav":
                encoding = "PCM_S"
                bits_per_sample = 24 if quality == "24bit" else 16
            elif output_format == "flac":
                bits_per_sample = 24 if quality == "24bit" else 16
            
            # Save audio file
            torchaudio.save(
                str(file_path),
                audio_tensor,
                stem.sample_rate,
                encoding=encoding,
                bits_per_sample=bits_per_sample
            )
            
            saved_files[stem_type] = str(file_path)
            logger.info(f"Saved {stem_type.value} stem to {file_path}")
        
        return saved_files
        
    except Exception as e:
        logger.error(f"Failed to save stems: {e}")
        raise

def measure_separation_quality(original_audio: np.ndarray,
                             separated_stems: Dict[StemType, np.ndarray],
                             sample_rate: int) -> Dict[StemType, StemQuality]:
    """
    Measure separation quality using standard metrics.
    
    Args:
        original_audio: Original mixed audio
        separated_stems: Dictionary of separated stems
        sample_rate: Audio sample rate
        
    Returns:
        Dictionary of quality metrics for each stem
    """
    try:
        # Import evaluation metrics
        try:
            from mir_eval.separation import bss_eval_sources
        except ImportError:
            logger.warning("mir_eval not available, returning default quality metrics")
            return {stem_type: StemQuality() for stem_type in separated_stems.keys()}
        
        quality_metrics = {}
        
        for stem_type, stem_audio in separated_stems.items():
            try:
                # Ensure same length for comparison
                min_len = min(len(original_audio[0] if len(original_audio.shape) > 1 else original_audio),
                            len(stem_audio[0] if len(stem_audio.shape) > 1 else stem_audio))
                
                # Extract segments for comparison
                orig_segment = original_audio[0][:min_len] if len(original_audio.shape) > 1 else original_audio[:min_len]
                stem_segment = stem_audio[0][:min_len] if len(stem_audio.shape) > 1 else stem_audio[:min_len]
                
                # Calculate BSS evaluation metrics
                sdr, sir, sar, perm = bss_eval_sources(
                    np.array([stem_segment]),
                    np.array([orig_segment])
                )
                
                quality_metrics[stem_type] = StemQuality(
                    sdr=float(sdr[0]),
                    sir=float(sir[0]),
                    sar=float(sar[0]),
                    snr=float(sdr[0])  # Use SDR as SNR approximation
                )
                
                logger.info(f"Quality metrics for {stem_type.value}: SDR={sdr[0]:.2f}dB")
                
            except Exception as e:
                logger.warning(f"Quality measurement failed for {stem_type}: {e}")
                quality_metrics[stem_type] = StemQuality()
        
        return quality_metrics
        
    except Exception as e:
        logger.error(f"Quality measurement failed: {e}")
        return {}

def create_separation_config(quality: SeparationQuality = SeparationQuality.HIGH,
                           model: DemucsModel = DemucsModel.HTDEMUCS,
                           use_gpu: bool = True,
                           **kwargs) -> SeparationConfig:
    """
    Create a separation configuration with sensible defaults.
    
    Args:
        quality: Separation quality level
        model: Demucs model to use
        use_gpu: Whether to use GPU acceleration
        **kwargs: Additional configuration options
        
    Returns:
        SeparationConfig instance
    """
    config = SeparationConfig(
        model_name=model,
        quality=quality,
        use_gpu=use_gpu
    )
    
    # Apply additional options
    for key, value in kwargs.items():
        if hasattr(config, key):
            setattr(config, key, value)
    
    return config

def analyze_audio_file(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Analyze audio file characteristics for separation optimization.
    
    Args:
        file_path: Path to audio file
        
    Returns:
        Dictionary of audio characteristics
    """
    try:
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        
        # Load audio metadata
        info = torchaudio.info(str(file_path))
        
        # Basic file information
        characteristics = {
            "file_path": str(file_path),
            "file_size_mb": file_path.stat().st_size / (1024 * 1024),
            "duration_seconds": info.num_frames / info.sample_rate,
            "sample_rate": info.sample_rate,
            "num_channels": info.num_channels,
            "bits_per_sample": info.bits_per_sample,
            "encoding": info.encoding
        }
        
        # Predict processing characteristics
        characteristics["estimated_processing_time"] = characteristics["duration_seconds"] * 0.3  # Rough estimate
        characteristics["recommended_quality"] = "high" if characteristics["duration_seconds"] < 300 else "medium"
        characteristics["gpu_memory_estimate_mb"] = characteristics["duration_seconds"] * info.num_channels * 2
        
        # Separation suitability analysis
        if characteristics["num_channels"] == 1:
            characteristics["separation_suitability"] = "limited"
            characteristics["notes"] = "Mono audio may have limited separation quality"
        elif characteristics["sample_rate"] < 22050:
            characteristics["separation_suitability"] = "poor"
            characteristics["notes"] = "Low sample rate may limit separation quality"
        else:
            characteristics["separation_suitability"] = "good"
            characteristics["notes"] = "Good candidate for high-quality separation"
        
        return characteristics
        
    except Exception as e:
        logger.error(f"Failed to analyze audio file {file_path}: {e}")
        return {"error": str(e)}

def export_separation_result(result: AudioSeparationResult, 
                           output_path: Union[str, Path],
                           include_metadata: bool = True) -> str:
    """
    Export separation result to JSON with optional metadata.
    
    Args:
        result: AudioSeparationResult to export
        output_path: Path for output JSON file
        include_metadata: Whether to include detailed metadata
        
    Returns:
        Path to exported JSON file
    """
    try:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare export data
        export_data = {
            "request_id": result.request_id,
            "processing_time": result.processing_time,
            "total_duration": result.total_duration,
            "sample_rate": result.sample_rate,
            "separation_success": result.separation_success,
            "model_used": result.model_used,
            "real_time_factor": result.real_time_factor
        }
        
        # Add stem information
        export_data["stems"] = {}
        for stem_type, stem in result.stems.items():
            stem_info = {
                "stem_type": stem_type.value,
                "duration": stem.duration,
                "processing_time": stem.processing_time
            }
            
            if stem.quality_metrics:
                stem_info["quality_metrics"] = stem.quality_metrics.to_dict()
            
            if stem.file_path:
                stem_info["file_path"] = stem.file_path
            
            export_data["stems"][stem_type.value] = stem_info
        
        # Add quality information
        if result.overall_quality:
            export_data["overall_quality"] = result.overall_quality.to_dict()
        
        # Add metadata if requested
        if include_metadata and result.metadata:
            export_data["metadata"] = result.metadata
        
        # Add performance classification
        export_data["performance_classification"] = _classify_performance(result.real_time_factor)
        export_data["quality_classification"] = _classify_quality(result.overall_quality)
        
        # Export to JSON
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        logger.info(f"Separation result exported to {output_path}")
        return str(output_path)
        
    except Exception as e:
        logger.error(f"Failed to export separation result: {e}")
        raise

def _classify_performance(real_time_factor: float) -> str:
    """Classify performance based on real-time factor"""
    if real_time_factor < 0.5:
        return "excellent"
    elif real_time_factor < 1.0:
        return "good"
    elif real_time_factor < 2.0:
        return "acceptable"
    else:
        return "slow"

def _classify_quality(quality: Optional[StemQuality]) -> str:
    """Classify quality based on SDR"""
    if not quality:
        return "unknown"
    
    if quality.sdr >= 10.0:
        return "excellent"
    elif quality.sdr >= 7.0:
        return "good"
    elif quality.sdr >= 5.0:
        return "acceptable"
    else:
        return "poor"

def validate_audio_format(file_path: Union[str, Path]) -> bool:
    """
    Validate if audio file format is supported for separation.
    
    Args:
        file_path: Path to audio file
        
    Returns:
        True if format is supported
    """
    try:
        supported_formats = {'.wav', '.mp3', '.flac', '.m4a', '.aac', '.ogg'}
        file_path = Path(file_path)
        
        if file_path.suffix.lower() not in supported_formats:
            logger.warning(f"Unsupported audio format: {file_path.suffix}")
            return False
        
        # Try to load metadata
        info = torchaudio.info(str(file_path))
        
        # Basic validation
        if info.sample_rate < 8000:
            logger.warning(f"Sample rate too low: {info.sample_rate}")
            return False
        
        if info.num_frames == 0:
            logger.warning("Empty audio file")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Audio format validation failed: {e}")
        return False

async def batch_convert_audio_format(input_files: List[Union[str, Path]],
                                   output_directory: Union[str, Path],
                                   output_format: str = "wav",
                                   target_sample_rate: Optional[int] = None) -> List[str]:
    """
    Convert multiple audio files to specified format for separation processing.
    
    Args:
        input_files: List of input file paths
        output_directory: Directory for converted files
        output_format: Target format (wav, flac, etc.)
        target_sample_rate: Optional target sample rate
        
    Returns:
        List of converted file paths
    """
    try:
        output_dir = Path(output_directory)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        converted_files = []
        
        for input_file in input_files:
            try:
                input_path = Path(input_file)
                output_path = output_dir / f"{input_path.stem}.{output_format}"
                
                # Load audio
                waveform, sample_rate = torchaudio.load(str(input_path))
                
                # Resample if needed
                if target_sample_rate and sample_rate != target_sample_rate:
                    resampler = torchaudio.transforms.Resample(sample_rate, target_sample_rate)
                    waveform = resampler(waveform)
                    sample_rate = target_sample_rate
                
                # Save in target format
                torchaudio.save(str(output_path), waveform, sample_rate)
                converted_files.append(str(output_path))
                
                logger.info(f"Converted {input_path} to {output_path}")
                
            except Exception as e:
                logger.error(f"Failed to convert {input_file}: {e}")
                continue
        
        return converted_files
        
    except Exception as e:
        logger.error(f"Batch conversion failed: {e}")
        return []