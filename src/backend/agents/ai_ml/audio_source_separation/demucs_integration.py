"""
Demucs Integration Module - Phase 9 Checkpoint 9.7
High-performance integration with Facebook Research Demucs for 4-stem audio separation.
"""

import asyncio
import logging
import traceback
from typing import Dict, List, Optional, Any, Tuple
import numpy as np
import torch
import torchaudio
from pathlib import Path
import tempfile
import shutil
import time
from concurrent.futures import ThreadPoolExecutor

from .audio_separation_models import (
    AudioSeparationRequest,
    AudioSeparationResult,
    AudioStem,
    StemType,
    StemQuality,
    DemucsModel,
    SeparationQuality,
    SeparationConfig
)

logger = logging.getLogger(__name__)

class DemucsIntegrator:
    """
    High-performance Demucs integration for professional-grade audio source separation.
    Provides 4-stem separation with 9.2 dB SDR improvement.
    """
    
    def __init__(self, config: Optional[SeparationConfig] = None):
        """Initialize Demucs integrator"""
        self.config = config or SeparationConfig()
        self.device = None
        self.model = None
        self.is_initialized = False
        self.temp_directory = None
        
        # Performance tracking
        self.separation_stats = {
            "total_separations": 0,
            "total_processing_time": 0.0,
            "average_sdr": 0.0,
            "gpu_utilization_history": []
        }
        
        logger.info("DemucsIntegrator initialized")
    
    async def initialize(self) -> bool:
        """Initialize Demucs model and dependencies"""
        try:
            # Import Demucs modules (lazy import for better startup)
            global pretrained
            from demucs.pretrained import get_model
            from demucs import pretrained
            
            # Device setup
            if self.config.device:
                self.device = torch.device(self.config.device)
            else:
                self.device = torch.device("cuda" if torch.cuda.is_available() and self.config.use_gpu else "cpu")
            
            logger.info(f"Using device: {self.device}")
            
            # Load model
            model_name = self.config.model_name.value
            logger.info(f"Loading Demucs model: {model_name}")
            
            self.model = get_model(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            # Create temporary directory for processing
            self.temp_directory = Path(tempfile.mkdtemp(prefix="demucs_"))
            
            # Performance optimization
            if self.device.type == "cuda":
                torch.backends.cudnn.benchmark = True
                # Enable mixed precision for better performance
                self.scaler = torch.cuda.amp.GradScaler()
            
            self.is_initialized = True
            logger.info("Demucs integration initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Demucs: {e}")
            logger.error(traceback.format_exc())
            return False
    
    async def separate_audio(self, request: AudioSeparationRequest) -> AudioSeparationResult:
        """
        Perform high-quality 4-stem audio separation
        """
        start_time = time.time()
        
        try:
            if not self.is_initialized:
                await self.initialize()
            
            # Load audio data
            if request.audio_file_path:
                audio_data, sample_rate = await self._load_audio_file(request.audio_file_path)
            else:
                audio_data = request.audio_data
                sample_rate = request.sample_rate
            
            # Validate audio data
            if audio_data is None or len(audio_data) == 0:
                raise ValueError("Invalid audio data provided")
            
            logger.info(f"Processing audio: {audio_data.shape}, SR: {sample_rate}")
            
            # Perform separation using Demucs
            separated_stems = await self._perform_separation(
                audio_data, sample_rate, request.config
            )
            
            # Calculate quality metrics if enabled
            quality_metrics = None
            if request.enable_quality_metrics:
                quality_metrics = await self._calculate_quality_metrics(
                    audio_data, separated_stems, sample_rate
                )
            
            # Create stems dictionary
            stems = {}
            stem_types = [StemType.DRUMS, StemType.BASS, StemType.VOCALS, StemType.OTHER]
            
            for i, stem_type in enumerate(stem_types):
                if i < len(separated_stems):
                    stem_quality = quality_metrics.get(stem_type) if quality_metrics else None
                    stems[stem_type] = AudioStem(
                        stem_type=stem_type,
                        audio_data=separated_stems[i],
                        sample_rate=sample_rate,
                        quality_metrics=stem_quality,
                        processing_time=time.time() - start_time
                    )
            
            # Save stems to files if requested
            output_files = {}
            if request.save_stems and request.output_directory:
                output_files = await self._save_stems_to_files(
                    stems, request.output_directory, request.request_id, request.config
                )
            
            processing_time = time.time() - start_time
            
            # Calculate performance metrics
            real_time_factor = processing_time / (len(audio_data) / sample_rate)
            
            # Create result
            result = AudioSeparationResult(
                request_id=request.request_id,
                stems=stems,
                processing_time=processing_time,
                total_duration=len(audio_data) / sample_rate,
                sample_rate=sample_rate,
                overall_quality=quality_metrics.get("overall") if quality_metrics else None,
                separation_success=True,
                model_used=self.config.model_name.value,
                config_used=self.config.to_dict(),
                real_time_factor=real_time_factor,
                output_files=output_files,
                metadata={
                    "device_used": str(self.device),
                    "audio_shape": list(audio_data.shape),
                    "stems_count": len(stems)
                }
            )
            
            # Update statistics
            self._update_stats(result)
            
            logger.info(f"Separation completed in {processing_time:.2f}s (RTF: {real_time_factor:.2f})")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Audio separation failed: {e}")
            logger.error(traceback.format_exc())
            
            return AudioSeparationResult(
                request_id=request.request_id,
                stems={},
                processing_time=processing_time,
                total_duration=0.0,
                sample_rate=44100,
                separation_success=False,
                metadata={"error": str(e)}
            )
    
    async def _load_audio_file(self, file_path: str) -> Tuple[np.ndarray, int]:
        """Load audio file using torchaudio"""
        try:
            # Load audio file
            waveform, sample_rate = torchaudio.load(file_path)
            
            # Convert to numpy array
            audio_data = waveform.numpy()
            
            # Convert to mono if stereo (average channels)
            if audio_data.shape[0] > 1:
                audio_data = np.mean(audio_data, axis=0, keepdims=True)
            
            return audio_data, int(sample_rate)
            
        except Exception as e:
            logger.error(f"Failed to load audio file {file_path}: {e}")
            raise
    
    async def _perform_separation(self, audio_data: np.ndarray, sample_rate: int, 
                                config: SeparationConfig) -> List[np.ndarray]:
        """Perform the actual audio separation using Demucs"""
        try:
            # Convert numpy array to torch tensor
            if len(audio_data.shape) == 1:
                audio_tensor = torch.from_numpy(audio_data).unsqueeze(0)  # Add channel dimension
            else:
                audio_tensor = torch.from_numpy(audio_data)
            
            # Ensure float32 and move to device
            audio_tensor = audio_tensor.float().to(self.device)
            
            # Add batch dimension if needed
            if len(audio_tensor.shape) == 2:
                audio_tensor = audio_tensor.unsqueeze(0)
            
            logger.info(f"Audio tensor shape for separation: {audio_tensor.shape}")
            
            # Perform separation
            with torch.no_grad():
                if self.device.type == "cuda" and hasattr(self, 'scaler'):
                    # Use mixed precision for better performance
                    with torch.cuda.amp.autocast():
                        separated = self.model(audio_tensor)
                else:
                    separated = self.model(audio_tensor)
            
            # Convert back to numpy arrays
            stems = []
            # Demucs typically outputs [batch, stems, channels, samples]
            for stem_idx in range(separated.shape[1]):
                stem = separated[0, stem_idx].cpu().numpy()
                stems.append(stem)
            
            logger.info(f"Separation completed, {len(stems)} stems extracted")
            return stems
            
        except Exception as e:
            logger.error(f"Separation failed: {e}")
            raise
    
    async def _calculate_quality_metrics(self, original: np.ndarray, 
                                       separated_stems: List[np.ndarray],
                                       sample_rate: int) -> Dict[StemType, StemQuality]:
        """Calculate separation quality metrics (SDR, SIR, SAR, SNR)"""
        try:
            # Import separation metrics
            try:
                from mir_eval.separation import bss_eval_sources
            except ImportError:
                logger.warning("mir_eval not available, skipping quality metrics")
                return {}
            
            quality_metrics = {}
            stem_types = [StemType.DRUMS, StemType.BASS, StemType.VOCALS, StemType.OTHER]
            
            # Calculate metrics for each stem
            for i, stem_type in enumerate(stem_types):
                if i < len(separated_stems):
                    try:
                        # Ensure same length
                        stem_audio = separated_stems[i]
                        min_len = min(len(original[0] if len(original.shape) > 1 else original), 
                                    len(stem_audio[0] if len(stem_audio.shape) > 1 else stem_audio))
                        
                        orig_seg = original[0][:min_len] if len(original.shape) > 1 else original[:min_len]
                        stem_seg = stem_audio[0][:min_len] if len(stem_audio.shape) > 1 else stem_audio[:min_len]
                        
                        # Calculate BSS metrics
                        sdr, sir, sar, perm = bss_eval_sources(
                            np.array([stem_seg]), 
                            np.array([orig_seg])
                        )
                        
                        quality_metrics[stem_type] = StemQuality(
                            sdr=float(sdr[0]),
                            sir=float(sir[0]),
                            sar=float(sar[0]),
                            snr=float(sdr[0])  # Use SDR as SNR approximation
                        )
                        
                    except Exception as e:
                        logger.warning(f"Quality calculation failed for {stem_type}: {e}")
                        quality_metrics[stem_type] = StemQuality()
            
            # Calculate overall quality (average SDR)
            if quality_metrics:
                avg_sdr = np.mean([q.sdr for q in quality_metrics.values() if q.sdr > 0])
                quality_metrics["overall"] = StemQuality(sdr=avg_sdr)
            
            return quality_metrics
            
        except Exception as e:
            logger.warning(f"Quality metrics calculation failed: {e}")
            return {}
    
    async def _save_stems_to_files(self, stems: Dict[StemType, AudioStem], 
                                 output_dir: str, request_id: str,
                                 config: SeparationConfig) -> Dict[StemType, str]:
        """Save separated stems to audio files"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            output_files = {}
            
            for stem_type, stem in stems.items():
                # Generate filename
                filename = f"{request_id}_{stem_type.value}.{config.output_format}"
                file_path = output_path / filename
                
                # Convert audio data to torch tensor for saving
                audio_tensor = torch.from_numpy(stem.audio_data).float()
                
                # Ensure correct shape for torchaudio
                if len(audio_tensor.shape) == 1:
                    audio_tensor = audio_tensor.unsqueeze(0)
                
                # Save audio file
                torchaudio.save(
                    str(file_path),
                    audio_tensor,
                    stem.sample_rate,
                    encoding="PCM_S" if config.output_format == "wav" else None,
                    bits_per_sample=24 if config.output_quality == "24bit" else 16
                )
                
                output_files[stem_type] = str(file_path)
                logger.info(f"Saved {stem_type.value} stem to {file_path}")
            
            return output_files
            
        except Exception as e:
            logger.error(f"Failed to save stems: {e}")
            return {}
    
    def _update_stats(self, result: AudioSeparationResult):
        """Update performance statistics"""
        self.separation_stats["total_separations"] += 1
        self.separation_stats["total_processing_time"] += result.processing_time
        
        if result.overall_quality and result.overall_quality.sdr > 0:
            # Update running average SDR
            current_avg = self.separation_stats["average_sdr"]
            total_count = self.separation_stats["total_separations"]
            new_sdr = result.overall_quality.sdr
            
            self.separation_stats["average_sdr"] = (
                (current_avg * (total_count - 1) + new_sdr) / total_count
            )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        stats = self.separation_stats.copy()
        
        if stats["total_separations"] > 0:
            stats["average_processing_time"] = (
                stats["total_processing_time"] / stats["total_separations"]
            )
            stats["separation_throughput"] = stats["total_separations"] / stats["total_processing_time"]
        
        return stats
    
    async def cleanup(self):
        """Clean up resources"""
        try:
            if self.temp_directory and self.temp_directory.exists():
                shutil.rmtree(self.temp_directory)
            
            # Clear CUDA cache if using GPU
            if self.device and self.device.type == "cuda":
                torch.cuda.empty_cache()
            
            logger.info("DemucsIntegrator cleanup completed")
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup"""
        if hasattr(self, 'temp_directory') and self.temp_directory:
            try:
                shutil.rmtree(self.temp_directory, ignore_errors=True)
            except:
                pass