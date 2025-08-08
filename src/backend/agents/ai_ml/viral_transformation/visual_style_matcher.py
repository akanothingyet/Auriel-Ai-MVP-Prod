"""
VISUAL_STYLE_MATCHER - Apply viral visual styles using OpenCV filters
================================================================

This system applies trending visual styles to MP4 videos to enhance viral potential.
Uses OpenCV and FFmpeg for real video transformations.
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

logger = logging.getLogger(__name__)

class ViralStyle(Enum):
    """Popular viral video styles"""
    CINEMATIC_TEAL_ORANGE = "cinematic_teal_orange"
    HIGH_CONTRAST_DRAMATIC = "high_contrast_dramatic"
    VINTAGE_FILM = "vintage_film"
    NEON_CYBERPUNK = "neon_cyberpunk"
    WARM_GOLDEN_HOUR = "warm_golden_hour"
    COOL_BLUE_MOODY = "cool_blue_moody"
    RETRO_EIGHTIES = "retro_eighties"
    INSTAGRAM_VSCO = "instagram_vsco"
    TIKTOK_TRENDY = "tiktok_trendy"
    YOUTUBE_GAMING = "youtube_gaming"

@dataclass
class StyleConfig:
    """Configuration for visual style transformations"""
    name: str
    color_matrix: np.ndarray
    saturation_boost: float
    contrast_level: float
    brightness_offset: int
    vignette_strength: float
    grain_intensity: float
    blur_background: bool = False
    edge_enhancement: float = 0.0

class VisualStyleMatcher:
    """Apply viral visual styles to videos using OpenCV filters"""
    
    def __init__(self):
        self.styles = self._initialize_styles()
        self.temp_dir = Path(tempfile.gettempdir()) / "viral_styles"
        self.temp_dir.mkdir(exist_ok=True)
        
    def _initialize_styles(self) -> Dict[ViralStyle, StyleConfig]:
        """Initialize all viral style configurations"""
        styles = {}
        
        # Cinematic Teal & Orange (Hollywood look)
        teal_orange_matrix = np.array([
            [1.0, 0.0, 0.2],  # Red channel boost orange
            [0.0, 1.1, 0.0],  # Green slight boost
            [0.3, 0.0, 1.0]   # Blue channel boost teal
        ], dtype=np.float32)
        
        styles[ViralStyle.CINEMATIC_TEAL_ORANGE] = StyleConfig(
            name="Cinematic Teal Orange",
            color_matrix=teal_orange_matrix,
            saturation_boost=1.3,
            contrast_level=1.2,
            brightness_offset=5,
            vignette_strength=0.3,
            grain_intensity=0.1
        )
        
        # High Contrast Dramatic
        dramatic_matrix = np.array([
            [1.2, 0.0, 0.0],
            [0.0, 1.2, 0.0],
            [0.0, 0.0, 1.2]
        ], dtype=np.float32)
        
        styles[ViralStyle.HIGH_CONTRAST_DRAMATIC] = StyleConfig(
            name="High Contrast Dramatic",
            color_matrix=dramatic_matrix,
            saturation_boost=1.5,
            contrast_level=1.4,
            brightness_offset=10,
            vignette_strength=0.4,
            grain_intensity=0.05,
            edge_enhancement=1.2
        )
        
        # Vintage Film Look
        vintage_matrix = np.array([
            [1.1, 0.1, 0.0],
            [0.1, 1.0, 0.1],
            [0.0, 0.1, 0.9]
        ], dtype=np.float32)
        
        styles[ViralStyle.VINTAGE_FILM] = StyleConfig(
            name="Vintage Film",
            color_matrix=vintage_matrix,
            saturation_boost=0.8,
            contrast_level=1.1,
            brightness_offset=-5,
            vignette_strength=0.5,
            grain_intensity=0.3
        )
        
        # Neon Cyberpunk
        cyberpunk_matrix = np.array([
            [1.3, 0.0, 0.2],
            [0.0, 1.4, 0.0],
            [0.3, 0.0, 1.5]
        ], dtype=np.float32)
        
        styles[ViralStyle.NEON_CYBERPUNK] = StyleConfig(
            name="Neon Cyberpunk",
            color_matrix=cyberpunk_matrix,
            saturation_boost=1.8,
            contrast_level=1.3,
            brightness_offset=15,
            vignette_strength=0.2,
            grain_intensity=0.1,
            edge_enhancement=1.5
        )
        
        # TikTok Trendy (High saturation, sharp)
        tiktok_matrix = np.array([
            [1.1, 0.0, 0.0],
            [0.0, 1.2, 0.0],
            [0.0, 0.0, 1.1]
        ], dtype=np.float32)
        
        styles[ViralStyle.TIKTOK_TRENDY] = StyleConfig(
            name="TikTok Trendy",
            color_matrix=tiktok_matrix,
            saturation_boost=1.6,
            contrast_level=1.3,
            brightness_offset=8,
            vignette_strength=0.1,
            grain_intensity=0.0,
            edge_enhancement=1.1
        )
        
        return styles
    
    def apply_style_to_video(
        self, 
        input_path: str, 
        output_path: str, 
        style: ViralStyle,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply viral style transformation to entire video"""
        try:
            style_config = self.styles[style]
            
            # Create temporary processed video path
            temp_video = self.temp_dir / f"styled_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            
            # Get video info
            video_info = self._get_video_info(input_path)
            total_frames = int(video_info.get('frames', 0))
            
            # Open video capture
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {input_path}")
            
            # Get video properties
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Define codec and create VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(temp_video), fourcc, fps, (width, height))
            
            frame_count = 0
            processed_frames = 0
            
            logger.info(f"Applying {style_config.name} style to video...")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Apply style transformation
                styled_frame = self._apply_style_to_frame(frame, style_config)
                
                # Write the frame
                out.write(styled_frame)
                
                processed_frames += 1
                
                # Progress callback
                if progress_callback and total_frames > 0:
                    progress = (processed_frames / total_frames) * 100
                    progress_callback(progress, f"Processing frame {processed_frames}/{total_frames}")
                
                frame_count += 1
            
            # Release everything
            cap.release()
            out.release()
            cv2.destroyAllWindows()
            
            # Copy audio from original using FFmpeg
            self._copy_audio_with_ffmpeg(input_path, str(temp_video), output_path)
            
            # Clean up temp file
            temp_video.unlink(missing_ok=True)
            
            result = {
                "success": True,
                "style_applied": style_config.name,
                "frames_processed": processed_frames,
                "output_path": output_path,
                "transformations": {
                    "saturation_boost": style_config.saturation_boost,
                    "contrast_level": style_config.contrast_level,
                    "vignette_applied": style_config.vignette_strength > 0,
                    "grain_added": style_config.grain_intensity > 0
                }
            }
            
            logger.info(f"Successfully applied {style_config.name} style to {processed_frames} frames")
            return result
            
        except Exception as e:
            logger.error(f"Error applying visual style: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "style_attempted": style.value if style else "unknown"
            }
    
    def _apply_style_to_frame(self, frame: np.ndarray, config: StyleConfig) -> np.ndarray:
        """Apply style transformation to a single frame"""
        styled_frame = frame.copy().astype(np.float32)
        
        # 1. Color matrix transformation
        if config.color_matrix is not None:
            # Reshape frame for matrix multiplication
            h, w, c = styled_frame.shape
            reshaped = styled_frame.reshape(-1, c) / 255.0
            
            # Apply color matrix
            transformed = np.dot(reshaped, config.color_matrix.T)
            transformed = np.clip(transformed, 0, 1)
            
            styled_frame = (transformed.reshape(h, w, c) * 255).astype(np.float32)
        
        # 2. Saturation boost
        if config.saturation_boost != 1.0:
            hsv = cv2.cvtColor(styled_frame.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 1] *= config.saturation_boost
            hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
            styled_frame = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        
        # 3. Contrast and brightness
        styled_frame = styled_frame * config.contrast_level + config.brightness_offset
        styled_frame = np.clip(styled_frame, 0, 255)
        
        # 4. Add vignette effect
        if config.vignette_strength > 0:
            styled_frame = self._apply_vignette(styled_frame, config.vignette_strength)
        
        # 5. Add film grain
        if config.grain_intensity > 0:
            styled_frame = self._add_film_grain(styled_frame, config.grain_intensity)
        
        # 6. Edge enhancement
        if config.edge_enhancement > 0:
            styled_frame = self._enhance_edges(styled_frame, config.edge_enhancement)
        
        return styled_frame.astype(np.uint8)
    
    def _apply_vignette(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Apply vignette effect to frame"""
        h, w = frame.shape[:2]
        
        # Create vignette mask
        center_x, center_y = w // 2, h // 2
        max_distance = np.sqrt(center_x**2 + center_y**2)
        
        y, x = np.ogrid[:h, :w]
        distances = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        
        # Normalize distances and create vignette
        vignette = 1 - (distances / max_distance) * strength
        vignette = np.clip(vignette, 0, 1)
        
        # Apply vignette to all channels
        vignetted = frame.copy()
        for c in range(frame.shape[2]):
            vignetted[:, :, c] = vignetted[:, :, c] * vignette
        
        return vignetted
    
    def _add_film_grain(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """Add film grain noise to frame"""
        noise = np.random.normal(0, intensity * 25, frame.shape).astype(np.float32)
        grainy = frame + noise
        return np.clip(grainy, 0, 255)
    
    def _enhance_edges(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Enhance edges in the frame"""
        gray = cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_BGR2GRAY)
        
        # Apply unsharp mask
        blurred = cv2.GaussianBlur(gray, (5, 5), 1.0)
        sharpened = cv2.addWeighted(gray, 1 + strength, blurred, -strength, 0)
        
        # Convert back to color
        enhanced = frame.copy()
        gray_3channel = cv2.cvtColor(sharpened, cv2.COLOR_GRAY2BGR)
        
        # Blend with original
        enhanced = cv2.addWeighted(enhanced.astype(np.uint8), 0.7, gray_3channel, 0.3, 0)
        
        return enhanced.astype(np.float32)
    
    def _get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video information using FFprobe"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', 
                '-show_streams', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            # Extract relevant info
            video_stream = next((s for s in info['streams'] if s['codec_type'] == 'video'), {})
            duration = float(video_stream.get('duration', 0))
            fps = eval(video_stream.get('r_frame_rate', '30/1'))
            frames = int(duration * fps) if duration and fps else 0
            
            return {
                'duration': duration,
                'fps': fps,
                'frames': frames,
                'width': video_stream.get('width', 0),
                'height': video_stream.get('height', 0)
            }
        except Exception as e:
            logger.warning(f"Could not get video info: {e}")
            return {}
    
    def _copy_audio_with_ffmpeg(self, input_path: str, video_path: str, output_path: str):
        """Copy audio from original video to styled video using FFmpeg"""
        try:
            cmd = [
                'ffmpeg', '-i', video_path, '-i', input_path, 
                '-c:v', 'copy', '-c:a', 'aac', '-map', '0:v:0', '-map', '1:a:0',
                '-shortest', '-y', output_path
            ]
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info("Audio successfully copied to styled video")
        except subprocess.CalledProcessError as e:
            logger.warning(f"Could not copy audio: {e}")
            # Fallback: just copy the video without audio
            os.rename(video_path, output_path)
    
    def get_available_styles(self) -> List[Dict[str, Any]]:
        """Get list of available viral styles"""
        return [
            {
                "style": style.value,
                "name": config.name,
                "description": f"Viral style with {config.saturation_boost}x saturation boost",
                "features": {
                    "saturation_boost": config.saturation_boost,
                    "contrast_level": config.contrast_level,
                    "has_vignette": config.vignette_strength > 0,
                    "has_grain": config.grain_intensity > 0,
                    "edge_enhanced": config.edge_enhancement > 0
                }
            }
            for style, config in self.styles.items()
        ]
    
    def analyze_video_for_best_style(self, video_path: str) -> ViralStyle:
        """Analyze video content to recommend best viral style"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return ViralStyle.TIKTOK_TRENDY  # Default fallback
            
            # Sample frames for analysis
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            sample_frames = []
            
            for i in range(0, frame_count, max(frame_count // 10, 1)):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if ret:
                    sample_frames.append(frame)
                if len(sample_frames) >= 10:
                    break
            
            cap.release()
            
            if not sample_frames:
                return ViralStyle.TIKTOK_TRENDY
            
            # Analyze characteristics
            avg_brightness = np.mean([np.mean(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)) for f in sample_frames])
            avg_saturation = np.mean([np.mean(cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[:,:,1]) for f in sample_frames])
            
            # Recommend style based on analysis
            if avg_brightness < 80:  # Dark video
                if avg_saturation < 100:
                    return ViralStyle.NEON_CYBERPUNK  # Dark + low sat = cyberpunk
                else:
                    return ViralStyle.CINEMATIC_TEAL_ORANGE  # Dark + high sat = cinematic
            elif avg_brightness > 180:  # Bright video
                return ViralStyle.VINTAGE_FILM  # Bright = vintage
            else:  # Medium brightness
                return ViralStyle.HIGH_CONTRAST_DRAMATIC  # Medium = dramatic
                
        except Exception as e:
            logger.error(f"Error analyzing video for style: {e}")
            return ViralStyle.TIKTOK_TRENDY  # Safe default


# Integration with AI Orchestration Engine
class VisualStyleMatcherService:
    """Service wrapper for integration with AI orchestration"""
    
    def __init__(self):
        self.matcher = VisualStyleMatcher()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with viral style transformation"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            style_preference = video_data.get('style', 'auto')
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Auto-select style if needed
            if style_preference == 'auto':
                recommended_style = self.matcher.analyze_video_for_best_style(input_path)
            else:
                try:
                    recommended_style = ViralStyle(style_preference)
                except ValueError:
                    recommended_style = ViralStyle.TIKTOK_TRENDY
            
            # Apply transformation
            result = self.matcher.apply_style_to_video(
                input_path=input_path,
                output_path=output_path,
                style=recommended_style
            )
            
            return result
            
        except Exception as e:
            logger.error(f"VisualStyleMatcher service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "VisualStyleMatcher",
            "active": self.active,
            "available_styles": len(self.matcher.styles),
            "temp_directory": str(self.matcher.temp_dir)
        }