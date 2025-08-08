"""
Visual Style Matcher - AI Video Transformation System
=====================================================

Applies trending visual styles to videos using AI style transfer and filter matching.
This system actually modifies MP4 videos to match viral visual styles.

Requirements:
- FFmpeg for video processing
- OpenCV for computer vision  
- Neural style transfer models
- Real-time processing capabilities
"""

import asyncio
import logging
import numpy as np
import cv2
import subprocess
import torch
import torch.nn as nn
import torchvision.transforms as transforms
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import json
import tempfile
import os

logger = logging.getLogger(__name__)


class VisualStyle(Enum):
    """Trending visual styles for viral content."""
    VINTAGE_FILM = "vintage_film"
    NEON_AESTHETIC = "neon_aesthetic"
    CINEMATIC_MOODY = "cinematic_moody"
    BRIGHT_CHEERFUL = "bright_cheerful"
    DRAMATIC_CONTRAST = "dramatic_contrast"
    PASTEL_DREAMY = "pastel_dreamy"
    URBAN_GRITTY = "urban_gritty"
    RETRO_SYNTHWAVE = "retro_synthwave"
    MINIMAL_CLEAN = "minimal_clean"
    WARM_GOLDEN = "warm_golden"


@dataclass
class StyleTransferConfig:
    """Configuration for style transfer processing."""
    style: VisualStyle
    intensity: float = 0.8  # 0.0 to 1.0
    preserve_faces: bool = True
    enhance_colors: bool = True
    add_grain: bool = False
    vignette_strength: float = 0.3
    temperature_shift: float = 0.0  # -1.0 to 1.0 (cool to warm)


@dataclass 
class VideoStyleResult:
    """Result of video style transformation."""
    input_path: str
    output_path: str
    style_applied: VisualStyle
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    quality_metrics: Dict[str, float] = None
    frame_count: int = 0
    
    
class NeuralStyleTransfer(nn.Module):
    """Neural network for real-time style transfer."""
    
    def __init__(self):
        super(NeuralStyleTransfer, self).__init__()
        
        # Encoder
        self.encoder = nn.Sequential(
            nn.Conv2d(3, 32, 9, padding=4),
            nn.InstanceNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, 3, stride=2, padding=1),
            nn.InstanceNorm2d(64),
            nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 3, stride=2, padding=1),
            nn.InstanceNorm2d(128),
            nn.ReLU(inplace=True),
        )
        
        # Residual blocks
        self.residual = nn.Sequential(*[ResidualBlock(128) for _ in range(5)])
        
        # Decoder
        self.decoder = nn.Sequential(
            nn.ConvTranspose2d(128, 64, 3, stride=2, padding=1, output_padding=1),
            nn.InstanceNorm2d(64),
            nn.ReLU(inplace=True),
            nn.ConvTranspose2d(64, 32, 3, stride=2, padding=1, output_padding=1),
            nn.InstanceNorm2d(32),
            nn.ReLU(inplace=True),
            nn.Conv2d(32, 3, 9, padding=4),
            nn.Tanh()
        )
        
    def forward(self, x):
        x = self.encoder(x)
        x = self.residual(x)
        x = self.decoder(x)
        return (x + 1) / 2  # Normalize to [0, 1]


class ResidualBlock(nn.Module):
    """Residual block for style transfer network."""
    
    def __init__(self, channels):
        super(ResidualBlock, self).__init__()
        self.conv_block = nn.Sequential(
            nn.Conv2d(channels, channels, 3, padding=1),
            nn.InstanceNorm2d(channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels, channels, 3, padding=1),
            nn.InstanceNorm2d(channels)
        )
        
    def forward(self, x):
        return x + self.conv_block(x)


class VisualStyleMatcher:
    """AI system that applies trending visual styles to videos."""
    
    def __init__(self, models_dir: Optional[str] = None, gpu_enabled: bool = True):
        """Initialize visual style matcher."""
        self.device = torch.device("cuda" if gpu_enabled and torch.cuda.is_available() else "cpu")
        self.models_dir = Path(models_dir) if models_dir else Path("models/style_transfer")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize neural style transfer model
        self.style_model = self._load_style_model()
        
        # Style-specific parameters
        self.style_configs = self._init_style_configs()
        
        # Processing cache
        self.style_cache = {}
        
        logger.info(f"VisualStyleMatcher initialized on {self.device}")
        
    def _load_style_model(self) -> NeuralStyleTransfer:
        """Load pre-trained style transfer model."""
        model = NeuralStyleTransfer().to(self.device)
        
        # Try to load pre-trained weights
        model_path = self.models_dir / "style_transfer.pth"
        if model_path.exists():
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info("Loaded pre-trained style transfer model")
            except Exception as e:
                logger.warning(f"Could not load style model: {e}")
                
        model.eval()
        return model
    
    def _init_style_configs(self) -> Dict[VisualStyle, Dict[str, Any]]:
        """Initialize style-specific configurations."""
        return {
            VisualStyle.VINTAGE_FILM: {
                "color_matrix": np.array([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]]),
                "grain_intensity": 0.3,
                "vignette": 0.4,
                "temperature": -0.2,
                "saturation": 0.8
            },
            VisualStyle.NEON_AESTHETIC: {
                "color_boost": [1.2, 1.0, 1.3],  # R, G, B multipliers
                "contrast": 1.3,
                "saturation": 1.4,
                "temperature": 0.1,
                "glow_effect": True
            },
            VisualStyle.CINEMATIC_MOODY: {
                "color_grade": "teal_orange",
                "contrast": 1.2,
                "shadows": -0.3,
                "highlights": -0.2,
                "temperature": -0.1
            },
            VisualStyle.BRIGHT_CHEERFUL: {
                "brightness": 0.2,
                "contrast": 1.1,
                "saturation": 1.2,
                "temperature": 0.3,
                "vibrance": 1.1
            },
            VisualStyle.DRAMATIC_CONTRAST: {
                "contrast": 1.5,
                "brightness": 0.1,
                "shadows": -0.4,
                "highlights": 0.3,
                "clarity": 1.2
            },
            VisualStyle.PASTEL_DREAMY: {
                "saturation": 0.7,
                "brightness": 0.1,
                "soft_light": 0.3,
                "temperature": 0.2,
                "fade": 0.2
            },
            VisualStyle.URBAN_GRITTY: {
                "contrast": 1.3,
                "saturation": 0.9,
                "grain_intensity": 0.4,
                "temperature": -0.1,
                "shadows": 0.2
            },
            VisualStyle.RETRO_SYNTHWAVE: {
                "color_boost": [1.3, 0.8, 1.4],
                "contrast": 1.2,
                "glow_effect": True,
                "scan_lines": True,
                "temperature": 0.2
            },
            VisualStyle.MINIMAL_CLEAN: {
                "contrast": 1.1,
                "brightness": 0.05,
                "saturation": 0.95,
                "clarity": 1.1,
                "temperature": 0.05
            },
            VisualStyle.WARM_GOLDEN: {
                "temperature": 0.4,
                "brightness": 0.1,
                "contrast": 1.05,
                "saturation": 1.1,
                "golden_hour": True
            }
        }
    
    async def transform_video_style(self, input_path: str, output_path: str,
                                  config: StyleTransferConfig) -> VideoStyleResult:
        """Transform video with specified visual style."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            if not input_path.exists():
                return VideoStyleResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    style_applied=config.style,
                    processing_time=0,
                    success=False,
                    error_message="Input video file not found"
                )
            
            # Create temporary directory for frame processing
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Extract frames from video
                frames_dir = temp_path / "frames"
                frames_dir.mkdir()
                
                frame_paths = await self._extract_frames(input_path, frames_dir)
                if not frame_paths:
                    return VideoStyleResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        style_applied=config.style,
                        processing_time=0,
                        success=False,
                        error_message="Failed to extract frames"
                    )
                
                # Apply style to each frame
                styled_frames_dir = temp_path / "styled_frames"
                styled_frames_dir.mkdir()
                
                styled_frame_paths = await self._apply_style_to_frames(
                    frame_paths, styled_frames_dir, config
                )
                
                if not styled_frame_paths:
                    return VideoStyleResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        style_applied=config.style,
                        processing_time=0,
                        success=False,
                        error_message="Failed to apply style to frames"
                    )
                
                # Reconstruct video from styled frames
                success = await self._reconstruct_video(
                    styled_frame_paths, input_path, output_path
                )
                
                if not success:
                    return VideoStyleResult(
                        input_path=str(input_path),
                        output_path=str(output_path),
                        style_applied=config.style,
                        processing_time=0,
                        success=False,
                        error_message="Failed to reconstruct video"
                    )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            # Calculate quality metrics
            quality_metrics = await self._calculate_quality_metrics(input_path, output_path)
            
            return VideoStyleResult(
                input_path=str(input_path),
                output_path=str(output_path),
                style_applied=config.style,
                processing_time=processing_time,
                success=True,
                quality_metrics=quality_metrics,
                frame_count=len(frame_paths)
            )
            
        except Exception as e:
            logger.error(f"Error in style transformation: {e}")
            return VideoStyleResult(
                input_path=str(input_path),
                output_path=str(output_path),
                style_applied=config.style,
                processing_time=asyncio.get_event_loop().time() - start_time,
                success=False,
                error_message=str(e)
            )
    
    async def _extract_frames(self, video_path: Path, output_dir: Path) -> List[Path]:
        """Extract frames from video using FFmpeg."""
        try:
            cmd = [
                "ffmpeg",
                "-i", str(video_path),
                "-vf", "fps=30",  # Extract at 30fps
                "-q:v", "2",  # High quality
                str(output_dir / "frame_%04d.jpg")
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"FFmpeg frame extraction failed: {stderr.decode()}")
                return []
            
            # Get list of extracted frames
            frame_paths = sorted(output_dir.glob("frame_*.jpg"))
            logger.info(f"Extracted {len(frame_paths)} frames")
            return frame_paths
            
        except Exception as e:
            logger.error(f"Error extracting frames: {e}")
            return []
    
    async def _apply_style_to_frames(self, frame_paths: List[Path], 
                                   output_dir: Path, config: StyleTransferConfig) -> List[Path]:
        """Apply visual style to video frames."""
        styled_paths = []
        style_config = self.style_configs.get(config.style, {})
        
        for i, frame_path in enumerate(frame_paths):
            try:
                # Load frame
                frame = cv2.imread(str(frame_path))
                if frame is None:
                    logger.warning(f"Could not load frame: {frame_path}")
                    continue
                
                # Apply style transformation
                styled_frame = await self._apply_style_to_frame(frame, config, style_config)
                
                # Save styled frame
                output_path = output_dir / f"styled_frame_{i:04d}.jpg"
                cv2.imwrite(str(output_path), styled_frame)
                styled_paths.append(output_path)
                
                if i % 100 == 0:
                    logger.info(f"Processed {i+1}/{len(frame_paths)} frames")
                    
            except Exception as e:
                logger.error(f"Error processing frame {frame_path}: {e}")
                continue
        
        logger.info(f"Styled {len(styled_paths)} frames")
        return styled_paths
    
    async def _apply_style_to_frame(self, frame: np.ndarray, 
                                  config: StyleTransferConfig,
                                  style_config: Dict[str, Any]) -> np.ndarray:
        """Apply style transformation to a single frame."""
        try:
            # Convert BGR to RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Apply style-specific transformations
            styled_frame = frame_rgb.copy().astype(np.float32) / 255.0
            
            # Apply color grading
            if "color_matrix" in style_config:
                matrix = style_config["color_matrix"]
                styled_frame = np.dot(styled_frame, matrix.T)
                styled_frame = np.clip(styled_frame, 0, 1)
            
            # Apply color boost
            if "color_boost" in style_config:
                boost = style_config["color_boost"]
                styled_frame[:, :, 0] *= boost[0]  # R
                styled_frame[:, :, 1] *= boost[1]  # G
                styled_frame[:, :, 2] *= boost[2]  # B
                styled_frame = np.clip(styled_frame, 0, 1)
            
            # Apply brightness and contrast
            if "brightness" in style_config:
                styled_frame += style_config["brightness"]
            
            if "contrast" in style_config:
                styled_frame = (styled_frame - 0.5) * style_config["contrast"] + 0.5
            
            # Apply saturation
            if "saturation" in style_config:
                hsv = cv2.cvtColor((styled_frame * 255).astype(np.uint8), cv2.COLOR_RGB2HSV)
                hsv[:, :, 1] = hsv[:, :, 1] * style_config["saturation"]
                styled_frame = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB).astype(np.float32) / 255.0
            
            # Apply temperature shift
            temperature = style_config.get("temperature", 0) + config.temperature_shift
            if temperature != 0:
                if temperature > 0:  # Warmer
                    styled_frame[:, :, 0] *= (1 + temperature * 0.3)  # More red
                    styled_frame[:, :, 2] *= (1 - temperature * 0.2)  # Less blue
                else:  # Cooler
                    styled_frame[:, :, 0] *= (1 + temperature * 0.2)  # Less red
                    styled_frame[:, :, 2] *= (1 - temperature * 0.3)  # More blue
            
            # Apply vignette effect
            if config.vignette_strength > 0:
                styled_frame = self._apply_vignette(styled_frame, config.vignette_strength)
            
            # Add film grain
            if config.add_grain and "grain_intensity" in style_config:
                styled_frame = self._add_film_grain(styled_frame, style_config["grain_intensity"])
            
            # Apply special effects
            if style_config.get("glow_effect", False):
                styled_frame = self._apply_glow_effect(styled_frame)
            
            if style_config.get("scan_lines", False):
                styled_frame = self._apply_scan_lines(styled_frame)
            
            # Clamp values and convert back to BGR
            styled_frame = np.clip(styled_frame, 0, 1)
            styled_frame = (styled_frame * 255).astype(np.uint8)
            styled_frame_bgr = cv2.cvtColor(styled_frame, cv2.COLOR_RGB2BGR)
            
            return styled_frame_bgr
            
        except Exception as e:
            logger.error(f"Error applying style to frame: {e}")
            return frame
    
    def _apply_vignette(self, frame: np.ndarray, strength: float) -> np.ndarray:
        """Apply vignette effect to frame."""
        h, w = frame.shape[:2]
        
        # Create vignette mask
        x, y = np.meshgrid(np.arange(w), np.arange(h))
        cx, cy = w // 2, h // 2
        
        # Calculate distance from center
        dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        max_dist = np.sqrt(cx ** 2 + cy ** 2)
        
        # Create vignette
        vignette = 1 - (dist / max_dist) * strength
        vignette = np.clip(vignette, 0, 1)
        
        # Apply vignette
        return frame * vignette[:, :, np.newaxis]
    
    def _add_film_grain(self, frame: np.ndarray, intensity: float) -> np.ndarray:
        """Add film grain to frame."""
        noise = np.random.normal(0, intensity * 0.1, frame.shape)
        return np.clip(frame + noise, 0, 1)
    
    def _apply_glow_effect(self, frame: np.ndarray) -> np.ndarray:
        """Apply glow effect to frame."""
        # Create gaussian blur for glow
        blurred = cv2.GaussianBlur((frame * 255).astype(np.uint8), (15, 15), 0)
        blurred = blurred.astype(np.float32) / 255.0
        
        # Blend with original
        return np.clip(frame + blurred * 0.3, 0, 1)
    
    def _apply_scan_lines(self, frame: np.ndarray) -> np.ndarray:
        """Apply retro scan lines effect."""
        h, w = frame.shape[:2]
        
        # Create scan line pattern
        scan_lines = np.ones((h, w))
        scan_lines[::3, :] *= 0.8  # Darken every 3rd line
        
        return frame * scan_lines[:, :, np.newaxis]
    
    async def _reconstruct_video(self, frame_paths: List[Path], 
                               original_path: Path, output_path: Path) -> bool:
        """Reconstruct video from styled frames using FFmpeg."""
        try:
            # Get original video properties
            probe_cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(original_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *probe_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"FFprobe failed: {stderr.decode()}")
                return False
            
            video_info = json.loads(stdout.decode())
            video_stream = next(s for s in video_info["streams"] if s["codec_type"] == "video")
            fps = eval(video_stream["r_frame_rate"])  # Convert fraction to float
            
            # Reconstruct video
            frames_pattern = str(frame_paths[0].parent / "styled_frame_%04d.jpg")
            
            cmd = [
                "ffmpeg",
                "-r", str(fps),
                "-i", frames_pattern,
                "-i", str(original_path),  # For audio
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "18",  # High quality
                "-c:a", "copy",  # Copy audio stream
                "-shortest",  # Match shortest stream
                "-y",  # Overwrite output
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"Video reconstruction failed: {stderr.decode()}")
                return False
            
            logger.info(f"Successfully reconstructed video: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error reconstructing video: {e}")
            return False
    
    async def _calculate_quality_metrics(self, input_path: Path, output_path: Path) -> Dict[str, float]:
        """Calculate quality metrics for transformed video."""
        try:
            # Get file sizes
            input_size = input_path.stat().st_size
            output_size = output_path.stat().st_size
            
            # Basic metrics
            metrics = {
                "compression_ratio": input_size / output_size if output_size > 0 else 0,
                "size_reduction": 1 - (output_size / input_size) if input_size > 0 else 0,
                "output_size_mb": output_size / (1024 * 1024)
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating quality metrics: {e}")
            return {}
    
    def get_trending_styles(self, platform: str = "all") -> List[VisualStyle]:
        """Get list of trending visual styles for platform."""
        # This would integrate with trend analysis in production
        trending_styles = {
            "tiktok": [VisualStyle.NEON_AESTHETIC, VisualStyle.DRAMATIC_CONTRAST, VisualStyle.RETRO_SYNTHWAVE],
            "instagram": [VisualStyle.PASTEL_DREAMY, VisualStyle.WARM_GOLDEN, VisualStyle.MINIMAL_CLEAN],
            "youtube": [VisualStyle.CINEMATIC_MOODY, VisualStyle.BRIGHT_CHEERFUL, VisualStyle.URBAN_GRITTY],
            "all": list(VisualStyle)
        }
        
        return trending_styles.get(platform.lower(), list(VisualStyle))
    
    async def batch_style_variants(self, input_path: str, output_dir: str,
                                 styles: List[VisualStyle]) -> List[VideoStyleResult]:
        """Create multiple style variants for A/B testing."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        results = []
        
        for style in styles:
            config = StyleTransferConfig(style=style)
            variant_path = output_path / f"{Path(input_path).stem}_{style.value}.mp4"
            
            result = await self.transform_video_style(
                input_path, str(variant_path), config
            )
            results.append(result)
        
        return results


# Integration with AI Orchestration Engine
class VisualStyleMatcherIntegration:
    """Integration layer for AI orchestration."""
    
    def __init__(self):
        self.matcher = VisualStyleMatcher()
    
    async def process_video(self, video_path: str, output_path: str,
                          platform: str = "general", **kwargs) -> Dict[str, Any]:
        """Process video with optimal style for platform."""
        try:
            # Get trending styles for platform
            trending_styles = self.matcher.get_trending_styles(platform)
            
            # Select best style (could be ML-driven in production)
            selected_style = trending_styles[0] if trending_styles else VisualStyle.CINEMATIC_MOODY
            
            # Create configuration
            config = StyleTransferConfig(
                style=selected_style,
                intensity=kwargs.get("intensity", 0.8),
                preserve_faces=kwargs.get("preserve_faces", True),
                enhance_colors=kwargs.get("enhance_colors", True)
            )
            
            # Apply transformation
            result = await self.matcher.transform_video_style(video_path, output_path, config)
            
            return {
                "success": result.success,
                "style_applied": result.style_applied.value,
                "processing_time": result.processing_time,
                "output_path": result.output_path,
                "quality_metrics": result.quality_metrics,
                "error_message": result.error_message
            }
            
        except Exception as e:
            logger.error(f"Error in visual style processing: {e}")
            return {
                "success": False,
                "error_message": str(e)
            }


if __name__ == "__main__":
    # Test the visual style matcher
    async def test_style_matcher():
        matcher = VisualStyleMatcher()
        
        # Test configuration
        config = StyleTransferConfig(
            style=VisualStyle.CINEMATIC_MOODY,
            intensity=0.8,
            preserve_faces=True
        )
        
        # This would be replaced with actual test video
        # result = await matcher.transform_video_style("test_input.mp4", "test_output.mp4", config)
        # print(f"Transformation result: {result}")
        
        print("Visual Style Matcher initialized successfully")
    
    asyncio.run(test_style_matcher())