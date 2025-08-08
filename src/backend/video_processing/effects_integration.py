"""
Effects Integration Module
=========================

Integrates the intelligent effects engine with the existing video processing pipeline.
Handles effect application, rendering, and optimization within the video workflow.
"""

import os
import sys
import cv2
import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import subprocess
import threading
import time

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.agents.ai_ml.intelligent_effects.intelligent_effect_selector import (
    IntelligentEffectSelector, SelectionCriteria, SelectionStrategy
)
from backend.agents.ai_ml.intelligent_effects.effect_engagement_mapper import (
    EffectType, EffectApplication, EngagementMetrics
)
from backend.agents.ai_ml.intelligent_effects.secure_effects_manager import (
    SecureEffectsManager
)
from backend.agents.ai_ml.intelligent_effects.effect_intensity_optimizer import (
    EffectIntensityOptimizer, OptimizationObjective
)
from backend.agents.ai_ml.intelligent_effects.effect_timing_analyzer import (
    EffectTimingAnalyzer, TimingStrategy
)
from backend.core.platform import Platform
from backend.core.gpu import GPUManager

logger = logging.getLogger(__name__)


class ProcessingStage(Enum):
    """Video processing stages"""
    INPUT_ANALYSIS = "input_analysis"
    EFFECT_SELECTION = "effect_selection"
    EFFECT_OPTIMIZATION = "effect_optimization"
    TIMING_ANALYSIS = "timing_analysis"
    EFFECT_APPLICATION = "effect_application"
    RENDERING = "rendering"
    OUTPUT_VALIDATION = "output_validation"


@dataclass
class EffectJob:
    """Effect processing job"""
    job_id: str
    input_path: str
    output_path: str
    effects: List[EffectApplication]
    metadata: Dict[str, Any]
    stage: ProcessingStage
    progress: float
    start_time: float
    estimated_completion: Optional[float] = None
    error: Optional[str] = None


class VideoEffectRenderer:
    """Renders video effects using OpenCV and FFmpeg"""
    
    def __init__(self, gpu_acceleration: bool = True):
        self.platform = Platform()
        self.gpu_manager = GPUManager()
        self.gpu_acceleration = gpu_acceleration and self.gpu_manager.initialize()
        
        logger.info(f"Video effect renderer initialized (GPU: {self.gpu_acceleration})")
    
    def apply_color_filter(self, frame: np.ndarray, intensity: float, 
                          parameters: Dict[str, Any]) -> np.ndarray:
        """Apply color filter effect"""
        if intensity <= 0:
            return frame
        
        # Convert to HSV for color manipulation
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        
        # Apply warmth (hue shift)
        warmth = parameters.get('warmth', 0.0)
        if warmth != 0:
            hsv[:, :, 0] = (hsv[:, :, 0] + warmth * 10 * intensity) % 180
        
        # Apply saturation
        saturation_boost = parameters.get('saturation', 0.0)
        if saturation_boost != 0:
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1 + saturation_boost * intensity), 0, 255)
        
        # Apply brightness
        brightness = parameters.get('brightness', 0.0)
        if brightness != 0:
            hsv[:, :, 2] = np.clip(hsv[:, :, 2] + brightness * 50 * intensity, 0, 255)
        
        # Convert back to BGR
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        
        # Blend with original based on intensity
        return cv2.addWeighted(frame, 1 - intensity, result, intensity, 0)
    
    def apply_brightness(self, frame: np.ndarray, intensity: float,
                        parameters: Dict[str, Any]) -> np.ndarray:
        """Apply brightness adjustment"""
        if intensity <= 0:
            return frame
        
        brightness_delta = parameters.get('brightness', 0.0) * intensity * 100
        
        # Apply brightness adjustment
        adjusted = cv2.convertScaleAbs(frame, alpha=1.0, beta=brightness_delta)
        
        # Blend with original
        return cv2.addWeighted(frame, 1 - intensity, adjusted, intensity, 0)
    
    def apply_contrast(self, frame: np.ndarray, intensity: float,
                      parameters: Dict[str, Any]) -> np.ndarray:
        """Apply contrast adjustment"""
        if intensity <= 0:
            return frame
        
        contrast_factor = 1.0 + parameters.get('contrast', 0.0) * intensity
        
        # Apply contrast adjustment
        adjusted = cv2.convertScaleAbs(frame, alpha=contrast_factor, beta=0)
        
        # Blend with original
        return cv2.addWeighted(frame, 1 - intensity, adjusted, intensity, 0)
    
    def apply_blur(self, frame: np.ndarray, intensity: float,
                   parameters: Dict[str, Any]) -> np.ndarray:
        """Apply blur effect"""
        if intensity <= 0:
            return frame
        
        kernel_size = int(parameters.get('radius', 5) * intensity * 2) * 2 + 1  # Ensure odd
        kernel_size = max(3, min(kernel_size, 51))  # Clamp to reasonable range
        
        blurred = cv2.GaussianBlur(frame, (kernel_size, kernel_size), 0)
        
        # Blend with original
        return cv2.addWeighted(frame, 1 - intensity, blurred, intensity, 0)
    
    def apply_vignette(self, frame: np.ndarray, intensity: float,
                      parameters: Dict[str, Any]) -> np.ndarray:
        """Apply vignette effect"""
        if intensity <= 0:
            return frame
        
        height, width = frame.shape[:2]
        
        # Create vignette mask
        center_x, center_y = width // 2, height // 2
        max_radius = np.sqrt(center_x**2 + center_y**2)
        
        y, x = np.ogrid[:height, :width]
        distance = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        
        # Vignette strength based on parameters
        vignette_strength = parameters.get('strength', 0.5) * intensity
        mask = 1 - np.clip((distance / max_radius) ** 2 * vignette_strength, 0, 1)
        
        # Apply vignette
        result = frame.copy()
        for channel in range(frame.shape[2]):
            result[:, :, channel] = frame[:, :, channel] * mask
        
        return result.astype(np.uint8)
    
    def apply_zoom(self, frame: np.ndarray, intensity: float,
                   parameters: Dict[str, Any]) -> np.ndarray:
        """Apply zoom effect"""
        if intensity <= 0:
            return frame
        
        height, width = frame.shape[:2]
        
        # Zoom factor
        zoom_factor = 1.0 + parameters.get('zoom_amount', 0.2) * intensity
        
        # Calculate crop region
        crop_width = int(width / zoom_factor)
        crop_height = int(height / zoom_factor)
        
        x_offset = (width - crop_width) // 2
        y_offset = (height - crop_height) // 2
        
        # Crop and resize
        cropped = frame[y_offset:y_offset + crop_height, x_offset:x_offset + crop_width]
        zoomed = cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LINEAR)
        
        return zoomed
    
    def apply_effect(self, frame: np.ndarray, effect: EffectApplication) -> np.ndarray:
        """Apply a single effect to a frame"""
        try:
            if effect.effect_type == EffectType.COLOR_FILTER:
                return self.apply_color_filter(frame, effect.intensity, effect.parameters)
            elif effect.effect_type == EffectType.BRIGHTNESS:
                return self.apply_brightness(frame, effect.intensity, effect.parameters)
            elif effect.effect_type == EffectType.CONTRAST:
                return self.apply_contrast(frame, effect.intensity, effect.parameters)
            elif effect.effect_type == EffectType.BLUR:
                return self.apply_blur(frame, effect.intensity, effect.parameters)
            elif effect.effect_type == EffectType.VIGNETTE:
                return self.apply_vignette(frame, effect.intensity, effect.parameters)
            elif effect.effect_type == EffectType.ZOOM:
                return self.apply_zoom(frame, effect.intensity, effect.parameters)
            else:
                logger.warning(f"Effect type {effect.effect_type} not implemented")
                return frame
                
        except Exception as e:
            logger.error(f"Error applying effect {effect.effect_type}: {e}")
            return frame


class EffectsProcessor:
    """Main effects processing coordinator"""
    
    def __init__(self, temp_dir: Optional[str] = None):
        """
        Initialize effects processor.
        
        Args:
            temp_dir: Temporary directory for processing files
        """
        # Initialize components
        self.effect_selector = IntelligentEffectSelector()
        self.security_manager = SecureEffectsManager()
        self.intensity_optimizer = EffectIntensityOptimizer()
        self.timing_analyzer = EffectTimingAnalyzer()
        self.renderer = VideoEffectRenderer()
        
        # Setup directories
        if temp_dir:
            self.temp_dir = Path(temp_dir)
        else:
            self.temp_dir = Path.cwd() / 'temp' / 'effects'
        
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Job tracking
        self.active_jobs = {}
        self.job_lock = threading.Lock()
        
        logger.info("Effects processor initialized")
    
    def process_video_with_effects(self, input_path: str, output_path: str,
                                 content_type: str, platform: str,
                                 user_id: str = 'system',
                                 source_ip: str = '127.0.0.1',
                                 custom_effects: Optional[List[EffectApplication]] = None,
                                 strategy: SelectionStrategy = SelectionStrategy.BALANCED) -> str:
        """
        Process video with intelligent effects.
        
        Args:
            input_path: Input video path
            output_path: Output video path
            content_type: Type of content
            platform: Target platform
            user_id: User identifier
            source_ip: Source IP address
            custom_effects: Custom effects to apply (overrides AI selection)
            strategy: Effect selection strategy
            
        Returns:
            Job ID for tracking progress
        """
        job_id = f"effects_{int(time.time())}_{np.random.randint(1000, 9999)}"
        
        # Create job
        job = EffectJob(
            job_id=job_id,
            input_path=input_path,
            output_path=output_path,
            effects=[],
            metadata={
                'content_type': content_type,
                'platform': platform,
                'user_id': user_id,
                'source_ip': source_ip,
                'strategy': strategy.value,
                'custom_effects': custom_effects is not None
            },
            stage=ProcessingStage.INPUT_ANALYSIS,
            progress=0.0,
            start_time=time.time()
        )
        
        with self.job_lock:
            self.active_jobs[job_id] = job
        
        # Start processing in background
        threading.Thread(
            target=self._process_job,
            args=(job, custom_effects, strategy),
            daemon=True
        ).start()
        
        return job_id
    
    def _process_job(self, job: EffectJob, custom_effects: Optional[List[EffectApplication]],
                    strategy: SelectionStrategy):
        """Process job in background thread"""
        try:
            # Stage 1: Input Analysis
            self._update_job_stage(job, ProcessingStage.INPUT_ANALYSIS, 10)
            video_analysis = self._analyze_video_input(job.input_path)
            
            # Stage 2: Effect Selection
            if custom_effects:
                job.effects = custom_effects
            else:
                self._update_job_stage(job, ProcessingStage.EFFECT_SELECTION, 25)
                job.effects = self._select_effects(job, video_analysis, strategy)
            
            # Stage 3: Security Validation & Optimization
            self._update_job_stage(job, ProcessingStage.EFFECT_OPTIMIZATION, 40)
            job.effects = self._validate_and_optimize_effects(job, video_analysis)
            
            # Stage 4: Timing Analysis
            self._update_job_stage(job, ProcessingStage.TIMING_ANALYSIS, 55)
            self._analyze_effect_timing(job, video_analysis)
            
            # Stage 5: Effect Application
            self._update_job_stage(job, ProcessingStage.EFFECT_APPLICATION, 70)
            self._apply_effects_to_video(job, video_analysis)
            
            # Stage 6: Final Rendering
            self._update_job_stage(job, ProcessingStage.RENDERING, 85)
            self._render_final_output(job)
            
            # Stage 7: Output Validation
            self._update_job_stage(job, ProcessingStage.OUTPUT_VALIDATION, 95)
            self._validate_output(job)
            
            # Complete
            job.progress = 100.0
            job.estimated_completion = time.time()
            
            logger.info(f"Effects processing completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Error processing effects job {job.job_id}: {e}")
            job.error = str(e)
            job.stage = ProcessingStage.OUTPUT_VALIDATION  # Mark as failed
    
    def _update_job_stage(self, job: EffectJob, stage: ProcessingStage, progress: float):
        """Update job stage and progress"""
        job.stage = stage
        job.progress = progress
        
        # Estimate completion time
        if progress > 0:
            elapsed = time.time() - job.start_time
            total_estimated = elapsed / (progress / 100.0)
            job.estimated_completion = job.start_time + total_estimated
    
    def _analyze_video_input(self, input_path: str) -> Dict[str, Any]:
        """Analyze video input for effect processing"""
        try:
            cap = cv2.VideoCapture(input_path)
            
            if not cap.isOpened():
                raise ValueError(f"Could not open video file: {input_path}")
            
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = frame_count / fps if fps > 0 else 0
            
            # Sample frames for analysis
            sample_frames = []
            sample_interval = max(1, frame_count // 10)  # Sample 10 frames
            
            for i in range(0, frame_count, sample_interval):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if ret:
                    sample_frames.append(frame)
            
            cap.release()
            
            # Analyze visual properties
            analysis = {
                'fps': fps,
                'frame_count': frame_count,
                'width': width,
                'height': height,
                'duration': duration,
                'aspect_ratio': width / height if height > 0 else 1.0,
                'resolution_category': self._categorize_resolution(width, height),
                'visual_complexity': self._estimate_visual_complexity(sample_frames),
                'brightness_level': self._estimate_brightness(sample_frames),
                'color_diversity': self._estimate_color_diversity(sample_frames),
                'motion_level': self._estimate_motion_level(sample_frames)
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing video input: {e}")
            return {'error': str(e)}
    
    def _categorize_resolution(self, width: int, height: int) -> str:
        """Categorize video resolution"""
        total_pixels = width * height
        
        if total_pixels >= 3840 * 2160:  # 4K
            return '4k'
        elif total_pixels >= 1920 * 1080:  # 1080p
            return '1080p'
        elif total_pixels >= 1280 * 720:  # 720p
            return '720p'
        elif total_pixels >= 854 * 480:  # 480p
            return '480p'
        else:
            return 'low'
    
    def _estimate_visual_complexity(self, frames: List[np.ndarray]) -> float:
        """Estimate visual complexity of video"""
        if not frames:
            return 0.5
        
        complexities = []
        for frame in frames:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate edge density using Canny
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            complexities.append(edge_density)
        
        return min(1.0, np.mean(complexities) * 10)  # Scale and clamp
    
    def _estimate_brightness(self, frames: List[np.ndarray]) -> float:
        """Estimate average brightness level"""
        if not frames:
            return 0.5
        
        brightness_values = []
        for frame in frames:
            # Convert to grayscale and calculate mean
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray) / 255.0
            brightness_values.append(brightness)
        
        return np.mean(brightness_values)
    
    def _estimate_color_diversity(self, frames: List[np.ndarray]) -> float:
        """Estimate color diversity in video"""
        if not frames:
            return 0.5
        
        diversities = []
        for frame in frames:
            # Calculate color histogram
            hist_b = cv2.calcHist([frame], [0], None, [256], [0, 256])
            hist_g = cv2.calcHist([frame], [1], None, [256], [0, 256])
            hist_r = cv2.calcHist([frame], [2], None, [256], [0, 256])
            
            # Calculate diversity as spread of histogram
            diversity = (np.std(hist_b) + np.std(hist_g) + np.std(hist_r)) / (3 * 10000)
            diversities.append(min(1.0, diversity))
        
        return np.mean(diversities)
    
    def _estimate_motion_level(self, frames: List[np.ndarray]) -> float:
        """Estimate motion level between frames"""
        if len(frames) < 2:
            return 0.5
        
        motion_values = []
        for i in range(1, len(frames)):
            # Convert frames to grayscale
            gray1 = cv2.cvtColor(frames[i-1], cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            
            # Calculate frame difference
            diff = cv2.absdiff(gray1, gray2)
            motion = np.mean(diff) / 255.0
            motion_values.append(motion)
        
        return min(1.0, np.mean(motion_values) * 5)  # Scale and clamp
    
    def _select_effects(self, job: EffectJob, video_analysis: Dict[str, Any],
                       strategy: SelectionStrategy) -> List[EffectApplication]:
        """Select appropriate effects using AI"""
        criteria = SelectionCriteria(
            content_type=job.metadata['content_type'],
            platform=job.metadata['platform'],
            duration=video_analysis.get('duration', 30.0),
            strategy=strategy
        )
        
        # Get recommendations
        recommendations = self.effect_selector.select_effects(criteria, num_recommendations=3)
        
        # Convert to effect applications
        effects = []
        for rec in recommendations:
            effect = EffectApplication(
                effect_type=rec.effect_type,
                intensity=rec.optimal_parameters.get('intensity', 0.7),
                start_time=0.0,  # Will be optimized in timing analysis
                duration=video_analysis.get('duration', 30.0),
                parameters=rec.optimal_parameters,
                platform=job.metadata['platform'],
                content_type=job.metadata['content_type']
            )
            effects.append(effect)
        
        return effects
    
    def _validate_and_optimize_effects(self, job: EffectJob,
                                     video_analysis: Dict[str, Any]) -> List[EffectApplication]:
        """Validate effects with security and optimize parameters"""
        validated_effects = []
        
        for effect in job.effects:
            # Security validation
            success, message, sanitized_effect = self.security_manager.secure_effect_request(
                effect, job.metadata['user_id'], job.metadata['source_ip']
            )
            
            if not success:
                logger.warning(f"Effect {effect.effect_type} failed security validation: {message}")
                continue
            
            # Intensity optimization
            context = {
                'platform': job.metadata['platform'],
                'content_type': job.metadata['content_type'],
                'duration': video_analysis.get('duration', 30.0),
                'visual_complexity': video_analysis.get('visual_complexity', 0.5),
                'brightness_level': video_analysis.get('brightness_level', 0.5),
                'color_diversity': video_analysis.get('color_diversity', 0.5),
                'motion_level': video_analysis.get('motion_level', 0.5)
            }
            
            try:
                optimization_result = self.intensity_optimizer.optimize_intensity(
                    sanitized_effect, context, OptimizationObjective.BALANCED
                )
                
                # Update effect with optimized intensity
                optimized_effect = EffectApplication(
                    effect_type=sanitized_effect.effect_type,
                    intensity=optimization_result.optimal_intensity,
                    start_time=sanitized_effect.start_time,
                    duration=sanitized_effect.duration,
                    parameters=sanitized_effect.parameters,
                    platform=sanitized_effect.platform,
                    content_type=sanitized_effect.content_type
                )
                
                validated_effects.append(optimized_effect)
                
            except Exception as e:
                logger.error(f"Error optimizing effect {effect.effect_type}: {e}")
                validated_effects.append(sanitized_effect)  # Use sanitized version
        
        return validated_effects
    
    def _analyze_effect_timing(self, job: EffectJob, video_analysis: Dict[str, Any]):
        """Analyze and optimize effect timing"""
        if not job.effects:
            return
        
        # Create mock video data for timing analysis
        duration = video_analysis.get('duration', 30.0)
        video_data = {
            'duration': duration,
            'engagement_timeline': [
                {'time': i * 0.5, 'score': 0.6 + 0.2 * np.sin(i * 0.1)}
                for i in range(int(duration * 2))
            ],
            'visual_features': {
                'scene_changes': [
                    {'time': duration * 0.3, 'strength': 0.8},
                    {'time': duration * 0.7, 'strength': 0.6}
                ]
            }
        }
        
        context = {
            'platform': job.metadata['platform'],
            'content_type': job.metadata['content_type'],
            'duration': duration
        }
        
        # Analyze timing for each effect
        for i, effect in enumerate(job.effects):
            try:
                timing_analysis = self.timing_analyzer.analyze_timing(
                    video_data, effect.effect_type, context
                )
                
                if timing_analysis.recommended_points:
                    # Use first timing recommendation
                    timing_point = timing_analysis.recommended_points[0]
                    
                    # Update effect timing
                    updated_effect = EffectApplication(
                        effect_type=effect.effect_type,
                        intensity=effect.intensity * timing_point.intensity_modifier,
                        start_time=timing_point.start_time,
                        duration=timing_point.duration,
                        parameters=effect.parameters,
                        platform=effect.platform,
                        content_type=effect.content_type
                    )
                    
                    job.effects[i] = updated_effect
                    
            except Exception as e:
                logger.error(f"Error analyzing timing for effect {effect.effect_type}: {e}")
                # Keep original timing
    
    def _apply_effects_to_video(self, job: EffectJob, video_analysis: Dict[str, Any]):
        """Apply effects to video frames"""
        if not job.effects:
            # Just copy input to output if no effects
            import shutil
            shutil.copy2(job.input_path, job.output_path)
            return
        
        cap = cv2.VideoCapture(job.input_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open input video: {job.input_path}")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Setup video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        temp_output = str(self.temp_dir / f"{job.job_id}_temp.mp4")
        out = cv2.VideoWriter(temp_output, fourcc, fps, (width, height))
        
        try:
            frame_number = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                current_time = frame_number / fps
                processed_frame = frame.copy()
                
                # Apply effects that are active at current time
                for effect in job.effects:
                    if (effect.start_time <= current_time <= 
                        effect.start_time + effect.duration):
                        
                        # Calculate effect progress (0-1)
                        effect_progress = ((current_time - effect.start_time) / 
                                         effect.duration)
                        
                        # Apply fade in/out
                        fade_duration = 0.3  # 0.3 second fade
                        if effect_progress < fade_duration / effect.duration:
                            # Fade in
                            fade_factor = effect_progress / (fade_duration / effect.duration)
                            adjusted_intensity = effect.intensity * fade_factor
                        elif effect_progress > 1 - (fade_duration / effect.duration):
                            # Fade out
                            fade_factor = (1 - effect_progress) / (fade_duration / effect.duration)
                            adjusted_intensity = effect.intensity * fade_factor
                        else:
                            adjusted_intensity = effect.intensity
                        
                        # Create temporary effect with adjusted intensity
                        temp_effect = EffectApplication(
                            effect_type=effect.effect_type,
                            intensity=adjusted_intensity,
                            start_time=effect.start_time,
                            duration=effect.duration,
                            parameters=effect.parameters,
                            platform=effect.platform,
                            content_type=effect.content_type
                        )
                        
                        processed_frame = self.renderer.apply_effect(processed_frame, temp_effect)
                
                out.write(processed_frame)
                frame_number += 1
                
                # Update progress
                if frame_number % 30 == 0:  # Every 30 frames
                    progress = 70 + (frame_number / total_frames) * 15  # 70-85% range
                    job.progress = min(85, progress)
        
        finally:
            cap.release()
            out.release()
        
        # Move temp file to final output
        import shutil
        shutil.move(temp_output, job.output_path)
    
    def _render_final_output(self, job: EffectJob):
        """Final rendering and encoding optimization"""
        # For now, just ensure the file exists and is valid
        if not os.path.exists(job.output_path):
            raise ValueError(f"Output file not created: {job.output_path}")
        
        # Could add FFmpeg post-processing here for better compression
        pass
    
    def _validate_output(self, job: EffectJob):
        """Validate final output"""
        try:
            # Check if output file exists and is readable
            cap = cv2.VideoCapture(job.output_path)
            if not cap.isOpened():
                raise ValueError("Output video cannot be opened")
            
            # Check basic properties
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if frame_count <= 0:
                raise ValueError("Output video has no frames")
            
            cap.release()
            
        except Exception as e:
            raise ValueError(f"Output validation failed: {e}")
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of processing job"""
        with self.job_lock:
            job = self.active_jobs.get(job_id)
            
            if not job:
                return None
            
            status = {
                'job_id': job.job_id,
                'stage': job.stage.value,
                'progress': job.progress,
                'start_time': job.start_time,
                'estimated_completion': job.estimated_completion,
                'error': job.error,
                'effects_count': len(job.effects),
                'metadata': job.metadata
            }
            
            return status
    
    def cleanup_job(self, job_id: str):
        """Clean up completed job"""
        with self.job_lock:
            if job_id in self.active_jobs:
                del self.active_jobs[job_id]
    
    def get_active_jobs(self) -> List[str]:
        """Get list of active job IDs"""
        with self.job_lock:
            return list(self.active_jobs.keys())


# Integration function for existing pipeline
def integrate_effects_with_pipeline():
    """Integration helper for existing video processing pipeline"""
    
    def process_video_with_intelligent_effects(input_path: str, output_path: str,
                                             metadata: Dict[str, Any]) -> str:
        """
        Process video with intelligent effects - integration point.
        
        This function can be called from the existing video processing pipeline.
        """
        processor = EffectsProcessor()
        
        content_type = metadata.get('content_type', 'other')
        platform = metadata.get('platform', 'youtube')
        user_id = metadata.get('user_id', 'system')
        source_ip = metadata.get('source_ip', '127.0.0.1')
        
        return processor.process_video_with_effects(
            input_path=input_path,
            output_path=output_path,
            content_type=content_type,
            platform=platform,
            user_id=user_id,
            source_ip=source_ip
        )
    
    return process_video_with_intelligent_effects


if __name__ == '__main__':
    # Test the effects processor
    logging.basicConfig(level=logging.INFO)
    
    processor = EffectsProcessor()
    
    # Example usage
    print("Effects processor initialized successfully!")
    print(f"Active jobs: {processor.get_active_jobs()}")