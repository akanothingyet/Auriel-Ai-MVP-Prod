"""
Pre-processing Intelligence System
Determines optimal processing settings based on content analysis
"""

import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
import logging

from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from backend.video_processing.core.processor import VideoProcessor
from backend.core.platform import Platform

logger = logging.getLogger(__name__)

@dataclass
class ProcessingProfile:
    """Processing profile with optimized settings"""
    profile_name: str
    encoding_preset: str
    target_resolution: Tuple[int, int]
    target_fps: int
    target_bitrate: int
    audio_bitrate: int
    codec: str
    container: str
    additional_flags: List[str]
    gpu_acceleration: bool
    
@dataclass
class ProcessingRecommendation:
    """Recommended processing settings"""
    primary_profile: ProcessingProfile
    alternative_profiles: List[ProcessingProfile]
    quality_score: float  # Expected quality 0-1
    processing_time_estimate: float  # Minutes
    resource_requirements: Dict[str, Any]
    optimization_rationale: List[str]

class PreProcessingIntelligence:
    """Intelligent pre-processing settings detector"""
    
    # Predefined processing profiles
    PROCESSING_PROFILES = {
        'high_quality_4k': ProcessingProfile(
            profile_name='high_quality_4k',
            encoding_preset='slow',
            target_resolution=(3840, 2160),
            target_fps=60,
            target_bitrate=35000000,  # 35 Mbps
            audio_bitrate=320000,      # 320 kbps
            codec='h265',
            container='mp4',
            additional_flags=['-crf', '18', '-preset', 'slow'],
            gpu_acceleration=True
        ),
        'standard_hd': ProcessingProfile(
            profile_name='standard_hd',
            encoding_preset='medium',
            target_resolution=(1920, 1080),
            target_fps=30,
            target_bitrate=8000000,    # 8 Mbps
            audio_bitrate=192000,      # 192 kbps
            codec='h264',
            container='mp4',
            additional_flags=['-crf', '23', '-preset', 'medium'],
            gpu_acceleration=True
        ),
        'fast_processing': ProcessingProfile(
            profile_name='fast_processing',
            encoding_preset='fast',
            target_resolution=(1280, 720),
            target_fps=30,
            target_bitrate=5000000,    # 5 Mbps
            audio_bitrate=128000,      # 128 kbps
            codec='h264',
            container='mp4',
            additional_flags=['-crf', '28', '-preset', 'fast'],
            gpu_acceleration=True
        ),
        'mobile_optimized': ProcessingProfile(
            profile_name='mobile_optimized',
            encoding_preset='medium',
            target_resolution=(854, 480),
            target_fps=30,
            target_bitrate=2500000,    # 2.5 Mbps
            audio_bitrate=128000,      # 128 kbps
            codec='h264',
            container='mp4',
            additional_flags=['-crf', '28', '-profile:v', 'baseline'],
            gpu_acceleration=False
        ),
        'shorts_vertical': ProcessingProfile(
            profile_name='shorts_vertical',
            encoding_preset='medium',
            target_resolution=(1080, 1920),  # 9:16 vertical
            target_fps=30,
            target_bitrate=6000000,    # 6 Mbps
            audio_bitrate=192000,      # 192 kbps
            codec='h264',
            container='mp4',
            additional_flags=['-crf', '23', '-preset', 'medium'],
            gpu_acceleration=True
        )
    }
    
    def __init__(self):
        self.pattern_db = PatternDatabase()
        self.platform = Platform()
        self._profile_cache = {}
        
    async def analyze_preprocessing_needs(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        success_prediction: float,
        optimization_suggestions: List[Any]
    ) -> ProcessingRecommendation:
        """Analyze and recommend preprocessing settings"""
        
        # Determine primary processing goals
        goals = self._determine_processing_goals(
            metadata, content_analysis, success_prediction
        )
        
        # Select primary profile
        primary_profile = await self._select_optimal_profile(
            metadata, content_analysis, goals
        )
        
        # Generate alternative profiles
        alternative_profiles = self._generate_alternatives(
            primary_profile, metadata, content_analysis
        )
        
        # Calculate quality score
        quality_score = self._calculate_expected_quality(
            primary_profile, metadata
        )
        
        # Estimate processing time
        time_estimate = self._estimate_processing_time(
            metadata, primary_profile
        )
        
        # Determine resource requirements
        resources = self._calculate_resource_requirements(
            metadata, primary_profile
        )
        
        # Generate rationale
        rationale = self._generate_optimization_rationale(
            metadata, content_analysis, primary_profile, goals
        )
        
        return ProcessingRecommendation(
            primary_profile=primary_profile,
            alternative_profiles=alternative_profiles,
            quality_score=quality_score,
            processing_time_estimate=time_estimate,
            resource_requirements=resources,
            optimization_rationale=rationale
        )
        
    def _determine_processing_goals(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        success_prediction: float
    ) -> Dict[str, Any]:
        """Determine processing goals based on analysis"""
        
        goals = {
            'quality_priority': 0.5,
            'speed_priority': 0.5,
            'compatibility_priority': 0.5,
            'optimization_targets': []
        }
        
        # High success prediction = prioritize quality
        if success_prediction > 0.7:
            goals['quality_priority'] = 0.8
            goals['speed_priority'] = 0.2
            goals['optimization_targets'].append('maximize_quality')
            
        # Low quality source = balance quality and compatibility
        current_resolution = metadata.get('resolution', [0, 0])[1]
        if current_resolution < 720:
            goals['quality_priority'] = 0.6
            goals['compatibility_priority'] = 0.7
            goals['optimization_targets'].append('enhance_quality')
            
        # Gaming content = high quality + performance
        if content_analysis.get('content_type') == 'gaming':
            goals['quality_priority'] = 0.7
            goals['optimization_targets'].append('gaming_optimization')
            
        # Tutorial content = clarity + compatibility
        elif content_analysis.get('content_type') == 'tutorial':
            goals['quality_priority'] = 0.6
            goals['compatibility_priority'] = 0.8
            goals['optimization_targets'].append('clarity_focus')
            
        # Short duration = can afford higher quality
        duration = metadata.get('duration', 0)
        if duration < 300:  # < 5 minutes
            goals['quality_priority'] += 0.1
            goals['optimization_targets'].append('short_form_optimization')
            
        return goals
        
    async def _select_optimal_profile(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        goals: Dict[str, Any]
    ) -> ProcessingProfile:
        """Select optimal processing profile"""
        
        current_resolution = metadata.get('resolution', [0, 0])[1]
        duration = metadata.get('duration', 0)
        content_type = content_analysis.get('content_type')
        
        # Check for vertical video (shorts/reels)
        aspect_ratio = metadata.get('resolution', [16, 9])[0] / metadata.get('resolution', [16, 9])[1]
        if aspect_ratio < 1 and duration <= 60:
            return self.PROCESSING_PROFILES['shorts_vertical']
            
        # High quality priority + good source
        if goals['quality_priority'] > 0.7 and current_resolution >= 2160:
            return self.PROCESSING_PROFILES['high_quality_4k']
            
        # Standard processing for most content
        if current_resolution >= 1080 and goals['quality_priority'] >= 0.5:
            return self.PROCESSING_PROFILES['standard_hd']
            
        # Fast processing for long videos or speed priority
        if duration > 1800 or goals['speed_priority'] > 0.7:
            return self.PROCESSING_PROFILES['fast_processing']
            
        # Mobile optimization for compatibility
        if goals['compatibility_priority'] > 0.7:
            return self.PROCESSING_PROFILES['mobile_optimized']
            
        # Default to standard HD
        return self.PROCESSING_PROFILES['standard_hd']
        
    def _generate_alternatives(
        self,
        primary: ProcessingProfile,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any]
    ) -> List[ProcessingProfile]:
        """Generate alternative processing profiles"""
        
        alternatives = []
        
        # Always offer a fast alternative
        if primary.profile_name != 'fast_processing':
            alternatives.append(self.PROCESSING_PROFILES['fast_processing'])
            
        # Offer mobile-optimized if not primary
        if primary.profile_name != 'mobile_optimized':
            alternatives.append(self.PROCESSING_PROFILES['mobile_optimized'])
            
        # Offer higher quality if source supports it
        current_resolution = metadata.get('resolution', [0, 0])[1]
        if primary.profile_name == 'standard_hd' and current_resolution >= 2160:
            alternatives.append(self.PROCESSING_PROFILES['high_quality_4k'])
            
        return alternatives[:2]  # Limit to 2 alternatives
        
    def _calculate_expected_quality(
        self,
        profile: ProcessingProfile,
        metadata: Dict[str, Any]
    ) -> float:
        """Calculate expected output quality score"""
        
        base_quality = 0.5
        
        # Resolution impact
        source_res = metadata.get('resolution', [0, 0])[1]
        target_res = profile.target_resolution[1]
        
        if target_res >= source_res:
            # Not upscaling = good
            base_quality += 0.2
        else:
            # Downscaling = quality preserved
            base_quality += 0.15
            
        # Bitrate adequacy
        bitrate_ratio = profile.target_bitrate / (target_res * profile.target_fps * 0.1)
        if bitrate_ratio > 40:
            base_quality += 0.2
        elif bitrate_ratio > 20:
            base_quality += 0.1
            
        # Codec efficiency
        if profile.codec == 'h265':
            base_quality += 0.1
            
        # Encoding preset
        if profile.encoding_preset == 'slow':
            base_quality += 0.05
        elif profile.encoding_preset == 'fast':
            base_quality -= 0.05
            
        return min(1.0, base_quality)
        
    def _estimate_processing_time(
        self,
        metadata: Dict[str, Any],
        profile: ProcessingProfile
    ) -> float:
        """Estimate processing time in minutes"""
        
        duration = metadata.get('duration', 0) / 60  # Convert to minutes
        source_pixels = metadata.get('resolution', [1920, 1080])[0] * metadata.get('resolution', [1920, 1080])[1]
        target_pixels = profile.target_resolution[0] * profile.target_resolution[1]
        
        # Base time factor
        if profile.encoding_preset == 'slow':
            time_factor = 0.5  # 2x realtime
        elif profile.encoding_preset == 'medium':
            time_factor = 1.0  # 1x realtime
        else:  # fast
            time_factor = 2.0  # 0.5x realtime
            
        # GPU acceleration bonus
        if profile.gpu_acceleration and self.platform.has_gpu():
            time_factor *= 2.0  # 2x speed with GPU
            
        # Resolution scaling impact
        pixel_ratio = target_pixels / source_pixels
        if pixel_ratio > 1:  # Upscaling
            time_factor *= 0.8
        elif pixel_ratio < 0.5:  # Significant downscaling
            time_factor *= 1.2
            
        # Calculate estimate
        estimated_time = duration / time_factor
        
        # Add overhead
        estimated_time += 2  # 2 minutes overhead
        
        return round(estimated_time, 1)
        
    def _calculate_resource_requirements(
        self,
        metadata: Dict[str, Any],
        profile: ProcessingProfile
    ) -> Dict[str, Any]:
        """Calculate resource requirements for processing"""
        
        # Base requirements
        requirements = {
            'cpu_cores': 4,
            'memory_gb': 8,
            'gpu_required': profile.gpu_acceleration,
            'disk_space_gb': 0,
            'estimated_temp_space_gb': 0
        }
        
        # Resolution-based adjustments
        target_pixels = profile.target_resolution[0] * profile.target_resolution[1]
        if target_pixels > 8294400:  # 4K
            requirements['cpu_cores'] = 8
            requirements['memory_gb'] = 16
        elif target_pixels > 2073600:  # 1080p
            requirements['cpu_cores'] = 6
            requirements['memory_gb'] = 12
            
        # Duration-based adjustments
        duration_hours = metadata.get('duration', 0) / 3600
        if duration_hours > 1:
            requirements['memory_gb'] = int(requirements['memory_gb'] * 1.5)
            
        # Calculate disk space
        estimated_output_size = (profile.target_bitrate / 8) * metadata.get('duration', 0) / (1024**3)
        requirements['disk_space_gb'] = round(estimated_output_size * 1.2, 1)  # 20% overhead
        requirements['estimated_temp_space_gb'] = round(estimated_output_size * 2, 1)  # Temp files
        
        return requirements
        
    def _generate_optimization_rationale(
        self,
        metadata: Dict[str, Any],
        content_analysis: Dict[str, Any],
        profile: ProcessingProfile,
        goals: Dict[str, Any]
    ) -> List[str]:
        """Generate rationale for selected optimization"""
        
        rationale = []
        
        # Profile selection reasoning
        if profile.profile_name == 'high_quality_4k':
            rationale.append("4K processing selected for maximum quality preservation")
        elif profile.profile_name == 'shorts_vertical':
            rationale.append("Vertical format optimized for short-form platforms")
        elif profile.profile_name == 'fast_processing':
            rationale.append("Fast processing selected for quick turnaround")
            
        # Quality vs speed tradeoff
        if goals['quality_priority'] > 0.7:
            rationale.append(f"Prioritizing quality (score: {goals['quality_priority']:.1f})")
        elif goals['speed_priority'] > 0.7:
            rationale.append(f"Prioritizing processing speed (score: {goals['speed_priority']:.1f})")
            
        # Content-specific optimizations
        content_type = content_analysis.get('content_type')
        if content_type == 'gaming':
            rationale.append("Gaming content: maintaining high framerate and clarity")
        elif content_type == 'tutorial':
            rationale.append("Tutorial content: optimizing for clarity and compatibility")
            
        # Technical optimizations
        if profile.gpu_acceleration and self.platform.has_gpu():
            rationale.append("GPU acceleration enabled for faster processing")
            
        if profile.codec == 'h265':
            rationale.append("H.265 codec for better compression efficiency")
            
        return rationale
        
    def get_processing_command(self, profile: ProcessingProfile, 
                             input_path: str, 
                             output_path: str) -> List[str]:
        """Generate FFmpeg command for processing profile"""
        
        cmd = ['ffmpeg', '-i', input_path]
        
        # Hardware acceleration
        if profile.gpu_acceleration and self.platform.has_gpu():
            if self.platform.gpu_type == 'nvidia':
                cmd.extend(['-hwaccel', 'nvenc'])
                codec_name = f"{profile.codec}_nvenc"
            elif self.platform.gpu_type == 'amd':
                cmd.extend(['-hwaccel', 'amf'])
                codec_name = f"{profile.codec}_amf"
            else:
                codec_name = f"lib{profile.codec}"
        else:
            codec_name = f"lib{profile.codec}"
            
        # Video encoding
        cmd.extend([
            '-c:v', codec_name,
            '-b:v', str(profile.target_bitrate),
            '-r', str(profile.target_fps),
            '-s', f"{profile.target_resolution[0]}x{profile.target_resolution[1]}"
        ])
        
        # Audio encoding
        cmd.extend([
            '-c:a', 'aac',
            '-b:a', str(profile.audio_bitrate)
        ])
        
        # Additional flags
        cmd.extend(profile.additional_flags)
        
        # Output
        cmd.extend(['-y', output_path])
        
        return cmd
        
    async def update_profile_performance(
        self,
        profile_name: str,
        processing_time: float,
        output_quality: float,
        success_metrics: Dict[str, float]
    ):
        """Update profile performance metrics for learning"""
        
        # Store performance data for future optimization
        performance_data = {
            'profile': profile_name,
            'processing_time': processing_time,
            'output_quality': output_quality,
            'success_metrics': success_metrics,
            'timestamp': datetime.now()
        }
        
        # This would update the pattern database with performance data
        await self.pattern_db.store_processing_performance(performance_data)