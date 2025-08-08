"""
FILTER_EFFECTIVENESS - Test and apply engaging filters
====================================================

This system tests different filters and applies the most engaging ones based on
real-time performance data and viral trends.
"""

import cv2
import numpy as np
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
import json
from datetime import datetime
import random

logger = logging.getLogger(__name__)

class FilterCategory(Enum):
    """Categories of video filters"""
    BEAUTY = "beauty"
    DRAMATIC = "dramatic"
    VINTAGE = "vintage"
    MODERN = "modern"
    ARTISTIC = "artistic"
    TRENDY = "trendy"
    PLATFORM_SPECIFIC = "platform_specific"

class FilterType(Enum):
    """Specific filter types"""
    # Beauty filters
    SKIN_SMOOTH = "skin_smooth"
    FACE_BRIGHTEN = "face_brighten"
    EYE_ENHANCE = "eye_enhance"
    
    # Dramatic filters  
    HIGH_CONTRAST = "high_contrast"
    SHADOW_HIGHLIGHT = "shadow_highlight"
    DRAMATIC_LIGHTING = "dramatic_lighting"
    
    # Vintage filters
    SEPIA_TONE = "sepia_tone"
    FILM_GRAIN = "film_grain"
    VINTAGE_COLOR = "vintage_color"
    
    # Modern filters
    CLEAN_BRIGHT = "clean_bright"
    MINIMAL_CONTRAST = "minimal_contrast"
    CRISP_SHARP = "crisp_sharp"
    
    # Artistic filters
    OIL_PAINTING = "oil_painting"
    WATERCOLOR = "watercolor"
    SKETCH_EFFECT = "sketch_effect"
    
    # Trendy filters
    NEON_GLOW = "neon_glow"
    HOLOGRAPHIC = "holographic"
    GLITCH_EFFECT = "glitch_effect"
    
    # Platform specific
    TIKTOK_VIBRANT = "tiktok_vibrant"
    INSTAGRAM_WARM = "instagram_warm"
    YOUTUBE_CRISP = "youtube_crisp"

@dataclass
class FilterConfig:
    """Configuration for a specific filter"""
    name: str
    category: FilterCategory
    filter_type: FilterType
    effectiveness_score: float  # 0-100
    platform_performance: Dict[str, float]  # Platform-specific scores
    processing_complexity: int  # 1-5 (processing time)
    parameters: Dict[str, Any]
    description: str

@dataclass
class FilterTestResult:
    """Results from filter effectiveness testing"""
    filter_type: FilterType
    effectiveness_score: float
    visual_appeal_score: float
    processing_time: float
    recommended_platforms: List[str]
    sample_frames: List[np.ndarray]

class FilterEffectiveness:
    """Test and apply engaging filters based on effectiveness data"""
    
    def __init__(self):
        self.filters = self._initialize_filters()
        self.effectiveness_data = self._load_effectiveness_data()
        self.temp_dir = Path(tempfile.gettempdir()) / "filter_effectiveness"
        self.temp_dir.mkdir(exist_ok=True)
        
    def _initialize_filters(self) -> Dict[FilterType, FilterConfig]:
        """Initialize all filter configurations"""
        filters = {}
        
        # Beauty Filters
        filters[FilterType.SKIN_SMOOTH] = FilterConfig(
            name="Skin Smoothing",
            category=FilterCategory.BEAUTY,
            filter_type=FilterType.SKIN_SMOOTH,
            effectiveness_score=85.0,
            platform_performance={"tiktok": 90, "instagram": 88, "youtube": 75},
            processing_complexity=3,
            parameters={"blur_radius": 2, "preserve_edges": True},
            description="Smooths skin while preserving facial features"
        )
        
        filters[FilterType.FACE_BRIGHTEN] = FilterConfig(
            name="Face Brightening",
            category=FilterCategory.BEAUTY,
            filter_type=FilterType.FACE_BRIGHTEN,
            effectiveness_score=82.0,
            platform_performance={"tiktok": 85, "instagram": 90, "youtube": 78},
            processing_complexity=2,
            parameters={"brightness_boost": 15, "selective_mask": True},
            description="Brightens faces while maintaining natural look"
        )
        
        # Dramatic Filters
        filters[FilterType.HIGH_CONTRAST] = FilterConfig(
            name="High Contrast",
            category=FilterCategory.DRAMATIC,
            filter_type=FilterType.HIGH_CONTRAST,
            effectiveness_score=88.0,
            platform_performance={"tiktok": 92, "instagram": 85, "youtube": 88},
            processing_complexity=1,
            parameters={"contrast_multiplier": 1.4, "preserve_midtones": True},
            description="Increases contrast for dramatic visual impact"
        )
        
        filters[FilterType.DRAMATIC_LIGHTING] = FilterConfig(
            name="Dramatic Lighting",
            category=FilterCategory.DRAMATIC,
            filter_type=FilterType.DRAMATIC_LIGHTING,
            effectiveness_score=86.0,
            platform_performance={"tiktok": 88, "instagram": 87, "youtube": 83},
            processing_complexity=4,
            parameters={"shadow_strength": 0.3, "highlight_boost": 0.4},
            description="Enhances lighting for cinematic effect"
        )
        
        # Trendy Filters
        filters[FilterType.NEON_GLOW] = FilterConfig(
            name="Neon Glow",
            category=FilterCategory.TRENDY,
            filter_type=FilterType.NEON_GLOW,
            effectiveness_score=91.0,
            platform_performance={"tiktok": 95, "instagram": 88, "youtube": 80},
            processing_complexity=3,
            parameters={"glow_intensity": 0.6, "color_shift": [0.2, 0.0, 0.8]},
            description="Adds neon glow effect popular on social media"
        )
        
        filters[FilterType.GLITCH_EFFECT] = FilterConfig(
            name="Glitch Effect",
            category=FilterCategory.TRENDY,
            filter_type=FilterType.GLITCH_EFFECT,
            effectiveness_score=89.0,
            platform_performance={"tiktok": 93, "instagram": 82, "youtube": 85},
            processing_complexity=2,
            parameters={"glitch_intensity": 0.3, "color_separation": True},
            description="Digital glitch effect for modern aesthetic"
        )
        
        # Platform Specific
        filters[FilterType.TIKTOK_VIBRANT] = FilterConfig(
            name="TikTok Vibrant",
            category=FilterCategory.PLATFORM_SPECIFIC,
            filter_type=FilterType.TIKTOK_VIBRANT,
            effectiveness_score=93.0,
            platform_performance={"tiktok": 98, "instagram": 85, "youtube": 82},
            processing_complexity=2,
            parameters={"saturation_boost": 1.6, "vibrance": 1.3, "sharp": True},
            description="Optimized for TikTok's algorithm preferences"
        )
        
        filters[FilterType.INSTAGRAM_WARM] = FilterConfig(
            name="Instagram Warm",
            category=FilterCategory.PLATFORM_SPECIFIC,
            filter_type=FilterType.INSTAGRAM_WARM,
            effectiveness_score=87.0,
            platform_performance={"instagram": 94, "tiktok": 80, "youtube": 85},
            processing_complexity=2,
            parameters={"warmth": 0.4, "soft_glow": 0.2, "highlight_detail": True},
            description="Warm, soft look popular on Instagram"
        )
        
        return filters
    
    def _load_effectiveness_data(self) -> Dict[str, Any]:
        """Load historical effectiveness data (simulated for now)"""
        # In production, this would load from database/analytics
        return {
            "platform_trends": {
                "tiktok": ["high_contrast", "neon_glow", "glitch_effect"],
                "instagram": ["instagram_warm", "face_brighten", "skin_smooth"],
                "youtube": ["dramatic_lighting", "crisp_sharp", "high_contrast"]
            },
            "time_of_day_effectiveness": {
                "morning": ["face_brighten", "clean_bright"],
                "afternoon": ["high_contrast", "dramatic_lighting"],
                "evening": ["neon_glow", "warm_filter"]
            },
            "content_type_effectiveness": {
                "talking_head": ["skin_smooth", "face_brighten"],
                "action": ["high_contrast", "dramatic_lighting"],
                "artistic": ["oil_painting", "vintage_color"]
            }
        }
    
    def test_filter_effectiveness(
        self, 
        video_path: str, 
        target_platform: str = "tiktok",
        num_test_filters: int = 5
    ) -> List[FilterTestResult]:
        """Test multiple filters and return effectiveness rankings"""
        try:
            # Select filters to test based on platform and current trends
            test_filters = self._select_test_filters(target_platform, num_test_filters)
            
            results = []
            
            for filter_type in test_filters:
                logger.info(f"Testing filter: {filter_type.value}")
                
                # Apply filter to sample frames
                test_result = self._test_single_filter(video_path, filter_type, target_platform)
                results.append(test_result)
            
            # Sort by effectiveness score
            results.sort(key=lambda x: x.effectiveness_score, reverse=True)
            
            logger.info(f"Filter testing complete. Best filter: {results[0].filter_type.value}")
            return results
            
        except Exception as e:
            logger.error(f"Error testing filter effectiveness: {e}")
            return []
    
    def apply_best_filter(
        self, 
        input_path: str, 
        output_path: str, 
        target_platform: str = "tiktok",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply the most effective filter for the given platform"""
        try:
            # Test filters to find the best one
            test_results = self.test_filter_effectiveness(input_path, target_platform, 3)
            
            if not test_results:
                return {"success": False, "error": "No effective filters found"}
            
            best_filter = test_results[0]
            
            # Apply the best filter to the entire video
            result = self._apply_filter_to_video(
                input_path, output_path, best_filter.filter_type, progress_callback
            )
            
            result.update({
                "best_filter": best_filter.filter_type.value,
                "effectiveness_score": best_filter.effectiveness_score,
                "recommended_platforms": best_filter.recommended_platforms,
                "processing_time": best_filter.processing_time
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Error applying best filter: {e}")
            return {"success": False, "error": str(e)}
    
    def _select_test_filters(self, platform: str, num_filters: int) -> List[FilterType]:
        """Select filters to test based on platform and trends"""
        platform_trends = self.effectiveness_data.get("platform_trends", {}).get(platform, [])
        
        # Get filters that perform well on this platform
        platform_filters = [
            filter_type for filter_type, config in self.filters.items()
            if config.platform_performance.get(platform, 0) > 80
        ]
        
        # Add some trending filters
        trending_filters = [
            filter_type for filter_type in self.filters.keys()
            if filter_type.value in platform_trends
        ]
        
        # Combine and deduplicate
        selected = list(set(platform_filters + trending_filters))
        
        # Shuffle and take requested number
        random.shuffle(selected)
        return selected[:num_filters]
    
    def _test_single_filter(
        self, 
        video_path: str, 
        filter_type: FilterType, 
        platform: str
    ) -> FilterTestResult:
        """Test a single filter on sample frames"""
        try:
            config = self.filters[filter_type]
            
            # Extract sample frames
            sample_frames = self._extract_sample_frames(video_path, 5)
            
            # Apply filter to samples
            filtered_samples = []
            total_processing_time = 0
            
            for frame in sample_frames:
                start_time = datetime.now()
                filtered_frame = self._apply_filter_to_frame(frame, filter_type)
                processing_time = (datetime.now() - start_time).total_seconds()
                
                filtered_samples.append(filtered_frame)
                total_processing_time += processing_time
            
            # Calculate effectiveness scores
            effectiveness_score = self._calculate_effectiveness_score(
                sample_frames, filtered_samples, config, platform
            )
            
            visual_appeal_score = self._calculate_visual_appeal_score(filtered_samples)
            
            # Determine recommended platforms
            recommended_platforms = [
                plat for plat, score in config.platform_performance.items() 
                if score > 85
            ]
            
            return FilterTestResult(
                filter_type=filter_type,
                effectiveness_score=effectiveness_score,
                visual_appeal_score=visual_appeal_score,
                processing_time=total_processing_time / len(sample_frames),
                recommended_platforms=recommended_platforms,
                sample_frames=filtered_samples
            )
            
        except Exception as e:
            logger.error(f"Error testing filter {filter_type.value}: {e}")
            # Return minimal result for failed test
            return FilterTestResult(
                filter_type=filter_type,
                effectiveness_score=0.0,
                visual_appeal_score=0.0,
                processing_time=999.0,
                recommended_platforms=[],
                sample_frames=[]
            )
    
    def _extract_sample_frames(self, video_path: str, num_frames: int) -> List[np.ndarray]:
        """Extract sample frames from video for testing"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            sample_indices = np.linspace(0, frame_count - 1, num_frames, dtype=int)
            
            frames = []
            for idx in sample_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                ret, frame = cap.read()
                if ret:
                    frames.append(frame)
            
            cap.release()
            return frames
            
        except Exception as e:
            logger.error(f"Error extracting sample frames: {e}")
            return []
    
    def _apply_filter_to_frame(self, frame: np.ndarray, filter_type: FilterType) -> np.ndarray:
        """Apply specific filter to a single frame"""
        config = self.filters[filter_type]
        filtered_frame = frame.copy()
        
        try:
            if filter_type == FilterType.SKIN_SMOOTH:
                filtered_frame = self._apply_skin_smooth(filtered_frame, config.parameters)
            elif filter_type == FilterType.FACE_BRIGHTEN:
                filtered_frame = self._apply_face_brighten(filtered_frame, config.parameters)
            elif filter_type == FilterType.HIGH_CONTRAST:
                filtered_frame = self._apply_high_contrast(filtered_frame, config.parameters)
            elif filter_type == FilterType.DRAMATIC_LIGHTING:
                filtered_frame = self._apply_dramatic_lighting(filtered_frame, config.parameters)
            elif filter_type == FilterType.NEON_GLOW:
                filtered_frame = self._apply_neon_glow(filtered_frame, config.parameters)
            elif filter_type == FilterType.GLITCH_EFFECT:
                filtered_frame = self._apply_glitch_effect(filtered_frame, config.parameters)
            elif filter_type == FilterType.TIKTOK_VIBRANT:
                filtered_frame = self._apply_tiktok_vibrant(filtered_frame, config.parameters)
            elif filter_type == FilterType.INSTAGRAM_WARM:
                filtered_frame = self._apply_instagram_warm(filtered_frame, config.parameters)
            
            return filtered_frame
            
        except Exception as e:
            logger.error(f"Error applying filter {filter_type.value}: {e}")
            return frame  # Return original on error
    
    def _apply_skin_smooth(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply skin smoothing filter"""
        blur_radius = params.get('blur_radius', 2)
        
        # Apply bilateral filter for skin smoothing while preserving edges
        smoothed = cv2.bilateralFilter(frame, 15, 80, 80)
        
        # Blend with original to avoid over-smoothing
        result = cv2.addWeighted(frame, 0.3, smoothed, 0.7, 0)
        return result
    
    def _apply_face_brighten(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply face brightening filter"""
        brightness_boost = params.get('brightness_boost', 15)
        
        # Convert to HSV for better brightness control
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 2] += brightness_boost  # Increase value (brightness)
        hsv[:, :, 2] = np.clip(hsv[:, :, 2], 0, 255)
        
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        return result
    
    def _apply_high_contrast(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply high contrast filter"""
        contrast_multiplier = params.get('contrast_multiplier', 1.4)
        
        # Apply contrast enhancement
        result = cv2.convertScaleAbs(frame, alpha=contrast_multiplier, beta=0)
        return result
    
    def _apply_dramatic_lighting(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply dramatic lighting filter"""
        shadow_strength = params.get('shadow_strength', 0.3)
        highlight_boost = params.get('highlight_boost', 0.4)
        
        # Convert to float for processing
        float_frame = frame.astype(np.float32) / 255.0
        
        # Enhance shadows and highlights
        mask_shadows = float_frame < 0.3
        mask_highlights = float_frame > 0.7
        
        float_frame[mask_shadows] *= (1 - shadow_strength)
        float_frame[mask_highlights] = np.minimum(float_frame[mask_highlights] * (1 + highlight_boost), 1.0)
        
        result = (float_frame * 255).astype(np.uint8)
        return result
    
    def _apply_neon_glow(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply neon glow filter"""
        glow_intensity = params.get('glow_intensity', 0.6)
        color_shift = params.get('color_shift', [0.2, 0.0, 0.8])
        
        # Create glow effect
        blurred = cv2.GaussianBlur(frame, (21, 21), 0)
        
        # Apply color shift for neon effect
        float_frame = frame.astype(np.float32)
        for i, shift in enumerate(color_shift):
            float_frame[:, :, i] *= (1 + shift)
        
        float_frame = np.clip(float_frame, 0, 255)
        
        # Blend with glow
        result = cv2.addWeighted(float_frame.astype(np.uint8), 1-glow_intensity, 
                                blurred, glow_intensity, 0)
        return result
    
    def _apply_glitch_effect(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply glitch effect filter"""
        glitch_intensity = params.get('glitch_intensity', 0.3)
        
        result = frame.copy()
        
        # Random color channel shifts
        if random.random() < glitch_intensity:
            shift = random.randint(1, 10)
            result[:, :-shift, 0] = frame[:, shift:, 0]  # Red channel shift
        
        if random.random() < glitch_intensity:
            shift = random.randint(1, 8)
            result[:, shift:, 2] = frame[:, :-shift, 2]  # Blue channel shift
        
        return result
    
    def _apply_tiktok_vibrant(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply TikTok-optimized vibrant filter"""
        saturation_boost = params.get('saturation_boost', 1.6)
        
        # Convert to HSV for saturation control
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] *= saturation_boost
        hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
        
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        
        # Apply subtle sharpening
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(result, -1, kernel)
        result = cv2.addWeighted(result, 0.7, sharpened, 0.3, 0)
        
        return result
    
    def _apply_instagram_warm(self, frame: np.ndarray, params: Dict[str, Any]) -> np.ndarray:
        """Apply Instagram-optimized warm filter"""
        warmth = params.get('warmth', 0.4)
        
        # Apply warm color grading
        float_frame = frame.astype(np.float32)
        
        # Increase red/yellow tones
        float_frame[:, :, 2] *= (1 + warmth)  # Red
        float_frame[:, :, 1] *= (1 + warmth * 0.5)  # Green
        
        float_frame = np.clip(float_frame, 0, 255)
        
        # Add soft glow
        blurred = cv2.GaussianBlur(float_frame.astype(np.uint8), (15, 15), 0)
        result = cv2.addWeighted(float_frame.astype(np.uint8), 0.85, blurred, 0.15, 0)
        
        return result
    
    def _calculate_effectiveness_score(
        self, 
        original_frames: List[np.ndarray], 
        filtered_frames: List[np.ndarray],
        config: FilterConfig,
        platform: str
    ) -> float:
        """Calculate effectiveness score for filtered frames"""
        try:
            # Base score from config
            base_score = config.platform_performance.get(platform, 70)
            
            # Calculate visual improvement metrics
            improvement_score = 0
            for orig, filtered in zip(original_frames, filtered_frames):
                # Calculate contrast improvement
                orig_contrast = np.std(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY))
                filtered_contrast = np.std(cv2.cvtColor(filtered, cv2.COLOR_BGR2GRAY))
                contrast_improvement = min((filtered_contrast / orig_contrast) * 10, 20)
                
                # Calculate saturation improvement
                orig_sat = np.mean(cv2.cvtColor(orig, cv2.COLOR_BGR2HSV)[:,:,1])
                filtered_sat = np.mean(cv2.cvtColor(filtered, cv2.COLOR_BGR2HSV)[:,:,1])
                sat_improvement = min(abs(filtered_sat - orig_sat) / 10, 15)
                
                improvement_score += (contrast_improvement + sat_improvement) / 2
            
            improvement_score /= len(original_frames)
            
            # Combine scores
            final_score = min(base_score + improvement_score, 100)
            return final_score
            
        except Exception as e:
            logger.error(f"Error calculating effectiveness score: {e}")
            return config.platform_performance.get(platform, 70)
    
    def _calculate_visual_appeal_score(self, frames: List[np.ndarray]) -> float:
        """Calculate visual appeal score based on image quality metrics"""
        try:
            total_score = 0
            
            for frame in frames:
                # Calculate sharpness (higher is better)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
                
                # Calculate color distribution (more varied is often better)
                hist_b = cv2.calcHist([frame], [0], None, [256], [0, 256])
                hist_g = cv2.calcHist([frame], [1], None, [256], [0, 256])
                hist_r = cv2.calcHist([frame], [2], None, [256], [0, 256])
                
                color_variety = (np.std(hist_b) + np.std(hist_g) + np.std(hist_r)) / 3
                
                # Combine metrics
                frame_score = min((sharpness / 100) + (color_variety / 1000), 100)
                total_score += frame_score
            
            return total_score / len(frames)
            
        except Exception as e:
            logger.error(f"Error calculating visual appeal score: {e}")
            return 50.0  # Default middle score
    
    def _apply_filter_to_video(
        self, 
        input_path: str, 
        output_path: str, 
        filter_type: FilterType,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply filter to entire video"""
        try:
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {input_path}")
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Create temporary video file
            temp_video = self.temp_dir / f"filtered_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            
            # Setup video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(temp_video), fourcc, fps, (width, height))
            
            processed_frames = 0
            start_time = datetime.now()
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Apply filter
                filtered_frame = self._apply_filter_to_frame(frame, filter_type)
                out.write(filtered_frame)
                
                processed_frames += 1
                
                if progress_callback:
                    progress = (processed_frames / frame_count) * 100
                    progress_callback(progress, f"Filtering frame {processed_frames}/{frame_count}")
            
            cap.release()
            out.release()
            cv2.destroyAllWindows()
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Copy audio and finalize
            self._copy_audio_with_ffmpeg(input_path, str(temp_video), output_path)
            
            # Clean up
            temp_video.unlink(missing_ok=True)
            
            return {
                "success": True,
                "filter_applied": filter_type.value,
                "frames_processed": processed_frames,
                "processing_time": processing_time,
                "output_path": output_path
            }
            
        except Exception as e:
            logger.error(f"Error applying filter to video: {e}")
            return {"success": False, "error": str(e)}
    
    def _copy_audio_with_ffmpeg(self, input_path: str, video_path: str, output_path: str):
        """Copy audio from original video using FFmpeg"""
        try:
            cmd = [
                'ffmpeg', '-i', video_path, '-i', input_path,
                '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
                '-shortest', '-y', output_path
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            logger.warning(f"Could not copy audio: {e}")
            os.rename(video_path, output_path)
    
    def get_filter_recommendations(self, platform: str, content_type: str = "general") -> List[Dict[str, Any]]:
        """Get filter recommendations for specific platform and content type"""
        recommendations = []
        
        for filter_type, config in self.filters.items():
            platform_score = config.platform_performance.get(platform, 0)
            
            if platform_score > 75:  # Only recommend high-performing filters
                recommendations.append({
                    "filter_type": filter_type.value,
                    "name": config.name,
                    "category": config.category.value,
                    "platform_score": platform_score,
                    "processing_complexity": config.processing_complexity,
                    "description": config.description
                })
        
        # Sort by platform score
        recommendations.sort(key=lambda x: x["platform_score"], reverse=True)
        return recommendations


# Integration with AI Orchestration Engine
class FilterEffectivenessService:
    """Service wrapper for integration with AI orchestration"""
    
    def __init__(self):
        self.filter_system = FilterEffectiveness()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with most effective filter"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            target_platform = video_data.get('platform', 'tiktok')
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Apply best filter
            result = self.filter_system.apply_best_filter(
                input_path=input_path,
                output_path=output_path,
                target_platform=target_platform
            )
            
            return result
            
        except Exception as e:
            logger.error(f"FilterEffectiveness service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "FilterEffectiveness",
            "active": self.active,
            "available_filters": len(self.filter_system.filters),
            "temp_directory": str(self.filter_system.temp_dir)
        }