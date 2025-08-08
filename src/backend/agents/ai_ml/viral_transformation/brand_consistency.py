"""
BRAND_CONSISTENCY - Add logos and branding
=========================================

This system adds consistent branding elements like logos, watermarks, and brand colors
to videos while maintaining viral appeal and platform requirements.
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
from PIL import Image, ImageDraw, ImageFont
import base64
import io

logger = logging.getLogger(__name__)

class BrandElement(Enum):
    """Types of brand elements"""
    LOGO = "logo"
    WATERMARK = "watermark"
    TEXT_OVERLAY = "text_overlay"
    COLOR_ACCENT = "color_accent"
    FRAME_BORDER = "frame_border"
    ANIMATED_LOGO = "animated_logo"
    HASHTAG_OVERLAY = "hashtag_overlay"

class BrandPosition(Enum):
    """Brand element positioning"""
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"
    CENTER = "center"
    TOP_CENTER = "top_center"
    BOTTOM_CENTER = "bottom_center"

class BrandStyle(Enum):
    """Brand styling options"""
    MINIMAL = "minimal"
    PROMINENT = "prominent"
    SUBTLE = "subtle"
    ANIMATED = "animated"
    TRANSPARENT = "transparent"

@dataclass
class BrandConfig:
    """Brand configuration settings"""
    brand_name: str
    primary_color: Tuple[int, int, int]  # RGB
    secondary_color: Tuple[int, int, int]  # RGB
    logo_path: Optional[str] = None
    font_family: str = "arial"
    brand_hashtag: Optional[str] = None
    website_url: Optional[str] = None
    
@dataclass
class BrandElement_Config:
    """Configuration for a brand element"""
    element_type: BrandElement
    position: BrandPosition
    style: BrandStyle
    opacity: float  # 0.0 to 1.0
    scale: float  # Relative size
    duration: Optional[float] = None  # None = entire video
    start_time: float = 0.0
    content: str = ""  # Text content or path to asset
    animation: Optional[str] = None
    
class BrandConsistency:
    """Add consistent branding elements to videos"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "brand_consistency"
        self.temp_dir.mkdir(exist_ok=True)
        
        # Default brand configurations for different use cases
        self.default_configs = self._load_default_brand_configs()
        
    def _load_default_brand_configs(self) -> Dict[str, BrandConfig]:
        """Load default brand configurations"""
        return {
            "tech_startup": BrandConfig(
                brand_name="TechCorp",
                primary_color=(0, 123, 255),  # Blue
                secondary_color=(255, 255, 255),  # White
                font_family="arial",
                brand_hashtag="#TechCorp",
                website_url="techcorp.com"
            ),
            "lifestyle_brand": BrandConfig(
                brand_name="LifeStyle",
                primary_color=(255, 182, 193),  # Light Pink
                secondary_color=(255, 215, 0),  # Gold
                font_family="arial",
                brand_hashtag="#LifeStyleBrand",
                website_url="lifestyle.com"
            ),
            "fitness_brand": BrandConfig(
                brand_name="FitLife",
                primary_color=(255, 69, 0),  # Red Orange
                secondary_color=(50, 205, 50),  # Lime Green
                font_family="arial",
                brand_hashtag="#FitLife",
                website_url="fitlife.com"
            ),
            "creative_agency": BrandConfig(
                brand_name="Creative Co",
                primary_color=(138, 43, 226),  # Blue Violet
                secondary_color=(255, 20, 147),  # Deep Pink
                font_family="arial",
                brand_hashtag="#CreativeCo",
                website_url="creative.co"
            )
        }
    
    def apply_brand_consistency(
        self, 
        input_path: str, 
        output_path: str,
        brand_config: Optional[BrandConfig] = None,
        brand_elements: Optional[List[BrandElement_Config]] = None,
        platform: str = "tiktok",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply brand consistency to video"""
        try:
            # Use default config if none provided
            if brand_config is None:
                brand_config = self.default_configs["tech_startup"]
            
            # Generate default brand elements if none provided
            if brand_elements is None:
                brand_elements = self._generate_default_brand_elements(brand_config, platform)
            
            # Validate and prepare brand assets
            prepared_assets = self._prepare_brand_assets(brand_elements, brand_config)
            
            # Apply brand elements to video
            result = self._apply_brand_elements(
                input_path, output_path, prepared_assets, brand_config, progress_callback
            )
            
            # Add branding summary to result
            result.update({
                "brand_applied": brand_config.brand_name,
                "elements_count": len(brand_elements),
                "platform_optimized": platform,
                "brand_elements": [elem.element_type.value for elem in brand_elements]
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Error applying brand consistency: {e}")
            return {"success": False, "error": str(e)}
    
    def _generate_default_brand_elements(
        self, 
        brand_config: BrandConfig, 
        platform: str
    ) -> List[BrandElement_Config]:
        """Generate default brand elements based on platform"""
        elements = []
        
        # Platform-specific branding strategies
        if platform == "tiktok":
            # TikTok: Subtle branding, focus on content
            elements = [
                BrandElement_Config(
                    element_type=BrandElement.WATERMARK,
                    position=BrandPosition.BOTTOM_RIGHT,
                    style=BrandStyle.SUBTLE,
                    opacity=0.6,
                    scale=0.8,
                    content=brand_config.brand_name
                ),
                BrandElement_Config(
                    element_type=BrandElement.COLOR_ACCENT,
                    position=BrandPosition.TOP_LEFT,
                    style=BrandStyle.MINIMAL,
                    opacity=0.4,
                    scale=1.0,
                    duration=2.0  # First 2 seconds
                ),
                BrandElement_Config(
                    element_type=BrandElement.HASHTAG_OVERLAY,
                    position=BrandPosition.BOTTOM_CENTER,
                    style=BrandStyle.TRANSPARENT,
                    opacity=0.8,
                    scale=0.9,
                    start_time=-3.0,  # Last 3 seconds
                    content=brand_config.brand_hashtag or f"#{brand_config.brand_name}"
                )
            ]
            
        elif platform == "instagram":
            # Instagram: More prominent branding
            elements = [
                BrandElement_Config(
                    element_type=BrandElement.LOGO,
                    position=BrandPosition.TOP_RIGHT,
                    style=BrandStyle.PROMINENT,
                    opacity=0.8,
                    scale=1.0,
                    content=brand_config.logo_path or ""
                ),
                BrandElement_Config(
                    element_type=BrandElement.TEXT_OVERLAY,
                    position=BrandPosition.BOTTOM_LEFT,
                    style=BrandStyle.MINIMAL,
                    opacity=0.9,
                    scale=0.8,
                    content=brand_config.website_url or brand_config.brand_name
                ),
                BrandElement_Config(
                    element_type=BrandElement.FRAME_BORDER,
                    position=BrandPosition.CENTER,
                    style=BrandStyle.SUBTLE,
                    opacity=0.3,
                    scale=1.0
                )
            ]
            
        elif platform == "youtube":
            # YouTube: Professional branding
            elements = [
                BrandElement_Config(
                    element_type=BrandElement.ANIMATED_LOGO,
                    position=BrandPosition.BOTTOM_RIGHT,
                    style=BrandStyle.ANIMATED,
                    opacity=0.9,
                    scale=1.2,
                    duration=5.0,  # First 5 seconds
                    content=brand_config.logo_path or ""
                ),
                BrandElement_Config(
                    element_type=BrandElement.TEXT_OVERLAY,
                    position=BrandPosition.TOP_CENTER,
                    style=BrandStyle.PROMINENT,
                    opacity=0.9,
                    scale=1.0,
                    start_time=2.0,
                    duration=3.0,
                    content=f"Subscribe to {brand_config.brand_name}"
                ),
                BrandElement_Config(
                    element_type=BrandElement.WATERMARK,
                    position=BrandPosition.BOTTOM_LEFT,
                    style=BrandStyle.MINIMAL,
                    opacity=0.5,
                    scale=0.7,
                    content=brand_config.website_url or brand_config.brand_name
                )
            ]
            
        else:
            # Default: Conservative branding
            elements = [
                BrandElement_Config(
                    element_type=BrandElement.WATERMARK,
                    position=BrandPosition.BOTTOM_RIGHT,
                    style=BrandStyle.SUBTLE,
                    opacity=0.7,
                    scale=0.8,
                    content=brand_config.brand_name
                )
            ]
        
        return elements
    
    def _prepare_brand_assets(
        self, 
        brand_elements: List[BrandElement_Config], 
        brand_config: BrandConfig
    ) -> List[Dict[str, Any]]:
        """Prepare brand assets for application"""
        prepared_assets = []
        
        for element in brand_elements:
            asset_data = {
                "element": element,
                "config": brand_config,
                "asset_path": None,
                "ffmpeg_filter": None
            }
            
            try:
                if element.element_type == BrandElement.LOGO:
                    if element.content and os.path.exists(element.content):
                        asset_data["asset_path"] = element.content
                    else:
                        # Create default logo
                        logo_path = self._create_default_logo(brand_config)
                        asset_data["asset_path"] = logo_path
                
                elif element.element_type == BrandElement.WATERMARK:
                    # Create watermark image
                    watermark_path = self._create_watermark(element.content or brand_config.brand_name, brand_config)
                    asset_data["asset_path"] = watermark_path
                
                elif element.element_type == BrandElement.TEXT_OVERLAY:
                    # Prepare text overlay filter
                    asset_data["ffmpeg_filter"] = self._create_text_filter(element, brand_config)
                
                elif element.element_type == BrandElement.COLOR_ACCENT:
                    # Prepare color accent filter
                    asset_data["ffmpeg_filter"] = self._create_color_accent_filter(element, brand_config)
                
                elif element.element_type == BrandElement.FRAME_BORDER:
                    # Prepare frame border filter
                    asset_data["ffmpeg_filter"] = self._create_frame_border_filter(element, brand_config)
                
                elif element.element_type == BrandElement.HASHTAG_OVERLAY:
                    # Prepare hashtag overlay filter
                    asset_data["ffmpeg_filter"] = self._create_hashtag_filter(element, brand_config)
                
                prepared_assets.append(asset_data)
                
            except Exception as e:
                logger.warning(f"Failed to prepare brand asset {element.element_type.value}: {e}")
                continue
        
        return prepared_assets
    
    def _create_default_logo(self, brand_config: BrandConfig) -> str:
        """Create a default logo if none provided"""
        try:
            # Create simple text-based logo
            logo_size = (200, 80)
            logo_image = Image.new('RGBA', logo_size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(logo_image)
            
            # Try to use a better font, fallback to default
            try:
                font = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Get text size and center it
            text = brand_config.brand_name
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (logo_size[0] - text_width) // 2
            y = (logo_size[1] - text_height) // 2
            
            # Draw text with brand colors
            draw.text((x, y), text, font=font, fill=(*brand_config.primary_color, 255))
            
            # Add subtle background
            bg_color = (*brand_config.secondary_color, 80)
            bg_image = Image.new('RGBA', logo_size, bg_color)
            logo_image = Image.alpha_composite(bg_image, logo_image)
            
            # Save logo
            logo_path = self.temp_dir / f"logo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            logo_image.save(logo_path, "PNG")
            
            return str(logo_path)
            
        except Exception as e:
            logger.error(f"Error creating default logo: {e}")
            return ""
    
    def _create_watermark(self, text: str, brand_config: BrandConfig) -> str:
        """Create watermark image"""
        try:
            # Create watermark image
            watermark_size = (300, 50)
            watermark_image = Image.new('RGBA', watermark_size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(watermark_image)
            
            # Font setup
            try:
                font = ImageFont.truetype("arial.ttf", 18)
            except:
                font = ImageFont.load_default()
            
            # Center text
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (watermark_size[0] - text_width) // 2
            y = (watermark_size[1] - text_height) // 2
            
            # Draw watermark with transparency
            draw.text((x, y), text, font=font, fill=(*brand_config.primary_color, 180))
            
            # Save watermark
            watermark_path = self.temp_dir / f"watermark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            watermark_image.save(watermark_path, "PNG")
            
            return str(watermark_path)
            
        except Exception as e:
            logger.error(f"Error creating watermark: {e}")
            return ""
    
    def _create_text_filter(self, element: BrandElement_Config, brand_config: BrandConfig) -> str:
        """Create FFmpeg text filter"""
        try:
            # Escape text for FFmpeg
            text = element.content.replace("'", r"\'").replace(":", r"\:")
            
            # Position
            position = self._get_ffmpeg_position(element.position)
            
            # Color
            color = f"0x{brand_config.primary_color[2]:02x}{brand_config.primary_color[1]:02x}{brand_config.primary_color[0]:02x}"
            
            # Font size based on scale
            font_size = int(32 * element.scale)
            
            # Time constraints
            time_filter = ""
            if element.duration:
                if element.start_time >= 0:
                    time_filter = f":enable='between(t,{element.start_time},{element.start_time + element.duration})'"
                else:
                    # Negative start_time means from end
                    time_filter = f":enable='between(t,main_duration{element.start_time},main_duration)'"
            elif element.start_time > 0:
                time_filter = f":enable='gte(t,{element.start_time})'"
            
            # Opacity
            alpha = int(element.opacity * 255)
            
            filter_str = f"drawtext=text='{text}':{position}:fontsize={font_size}:fontcolor={color}@{alpha/255:.2f}:fontfile=arial.ttf{time_filter}"
            
            return filter_str
            
        except Exception as e:
            logger.error(f"Error creating text filter: {e}")
            return "null"
    
    def _create_color_accent_filter(self, element: BrandElement_Config, brand_config: BrandConfig) -> str:
        """Create color accent filter"""
        try:
            # Create colored overlay
            r, g, b = brand_config.primary_color
            opacity = element.opacity
            
            # Time constraints
            time_filter = ""
            if element.duration:
                time_filter = f":enable='between(t,{element.start_time},{element.start_time + element.duration})'"
            
            # Create overlay filter
            filter_str = f"overlay=color=color=0x{r:02x}{g:02x}{b:02x}@{opacity}:size=100x100:x=10:y=10{time_filter}"
            
            return filter_str
            
        except Exception as e:
            logger.error(f"Error creating color accent filter: {e}")
            return "null"
    
    def _create_frame_border_filter(self, element: BrandElement_Config, brand_config: BrandConfig) -> str:
        """Create frame border filter"""
        try:
            r, g, b = brand_config.primary_color
            opacity = int(element.opacity * 255)
            thickness = max(1, int(10 * element.scale))
            
            filter_str = f"drawbox=x=0:y=0:w=iw:h=ih:color=0x{r:02x}{g:02x}{b:02x}@{opacity/255:.2f}:thickness={thickness}"
            
            return filter_str
            
        except Exception as e:
            logger.error(f"Error creating frame border filter: {e}")
            return "null"
    
    def _create_hashtag_filter(self, element: BrandElement_Config, brand_config: BrandConfig) -> str:
        """Create hashtag overlay filter"""
        try:
            # Similar to text filter but with hashtag styling
            text = element.content.replace("'", r"\'").replace(":", r"\:")
            position = self._get_ffmpeg_position(element.position)
            
            # Hashtag color (usually secondary color)
            color = f"0x{brand_config.secondary_color[2]:02x}{brand_config.secondary_color[1]:02x}{brand_config.secondary_color[0]:02x}"
            
            font_size = int(28 * element.scale)
            alpha = element.opacity
            
            # Time for last few seconds if start_time is negative
            time_filter = ""
            if element.start_time < 0:
                time_filter = f":enable='gte(t,main_duration{element.start_time})'"
            
            filter_str = f"drawtext=text='{text}':{position}:fontsize={font_size}:fontcolor={color}@{alpha:.2f}:fontfile=arial.ttf:bold=1{time_filter}"
            
            return filter_str
            
        except Exception as e:
            logger.error(f"Error creating hashtag filter: {e}")
            return "null"
    
    def _get_ffmpeg_position(self, position: BrandPosition) -> str:
        """Convert position enum to FFmpeg position string"""
        positions = {
            BrandPosition.TOP_LEFT: "x=20:y=20",
            BrandPosition.TOP_RIGHT: "x=w-text_w-20:y=20",
            BrandPosition.BOTTOM_LEFT: "x=20:y=h-text_h-20",
            BrandPosition.BOTTOM_RIGHT: "x=w-text_w-20:y=h-text_h-20",
            BrandPosition.CENTER: "x=(w-text_w)/2:y=(h-text_h)/2",
            BrandPosition.TOP_CENTER: "x=(w-text_w)/2:y=20",
            BrandPosition.BOTTOM_CENTER: "x=(w-text_w)/2:y=h-text_h-20"
        }
        return positions.get(position, "x=20:y=20")
    
    def _apply_brand_elements(
        self, 
        input_path: str, 
        output_path: str, 
        prepared_assets: List[Dict[str, Any]],
        brand_config: BrandConfig,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply brand elements to video"""
        try:
            if not prepared_assets:
                # No branding to apply
                import shutil
                shutil.copy2(input_path, output_path)
                return {"success": True, "elements_applied": 0}
            
            # Get video duration for time-based elements
            video_info = self._get_video_info(input_path)
            duration = video_info.get('duration', 30)
            
            # Build FFmpeg filter complex
            filter_complex = self._build_brand_filter_complex(prepared_assets, duration)
            
            # Apply branding using FFmpeg
            cmd = ['ffmpeg', '-i', input_path]
            
            # Add overlay images
            overlay_inputs = []
            for asset in prepared_assets:
                if asset["asset_path"]:
                    cmd.extend(['-i', asset["asset_path"]])
                    overlay_inputs.append(asset)
            
            if filter_complex:
                cmd.extend(['-filter_complex', filter_complex])
            
            cmd.extend(['-c:a', 'copy', '-y', output_path])
            
            if progress_callback:
                progress_callback(50, "Applying brand elements...")
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            if progress_callback:
                progress_callback(100, "Brand elements applied successfully")
            
            return {
                "success": True,
                "elements_applied": len(prepared_assets),
                "output_path": output_path
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg branding failed: {e}")
            logger.error(f"FFmpeg stderr: {e.stderr}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(input_path, output_path)
            return {
                "success": False,
                "error": f"Branding failed: {e}",
                "fallback_applied": True
            }
        except Exception as e:
            logger.error(f"Error applying brand elements: {e}")
            return {"success": False, "error": str(e)}
    
    def _build_brand_filter_complex(self, prepared_assets: List[Dict[str, Any]], duration: float) -> str:
        """Build FFmpeg filter complex for brand elements"""
        try:
            filters = []
            input_label = "[0:v]"
            overlay_index = 1  # Start from 1 since 0 is the main video
            
            for i, asset in enumerate(prepared_assets):
                element = asset["element"]
                output_label = f"[brand{i}]" if i < len(prepared_assets) - 1 else ""
                
                if asset["ffmpeg_filter"]:
                    # Text or generated overlay
                    # Replace main_duration placeholder with actual duration
                    filter_str = asset["ffmpeg_filter"].replace("main_duration", str(duration))
                    filters.append(f"{input_label}{filter_str}{output_label}")
                
                elif asset["asset_path"]:
                    # Image overlay
                    position = self._get_overlay_position(element.position, element.scale)
                    
                    # Time constraints
                    enable_condition = "1"  # Always enabled by default
                    if element.duration:
                        if element.start_time >= 0:
                            enable_condition = f"between(t,{element.start_time},{element.start_time + element.duration})"
                        else:
                            enable_condition = f"between(t,{duration + element.start_time},{duration})"
                    elif element.start_time > 0:
                        enable_condition = f"gte(t,{element.start_time})"
                    
                    overlay_filter = f"{input_label}[{overlay_index}:v]overlay={position}:enable='{enable_condition}':format=auto{output_label}"
                    filters.append(overlay_filter)
                    overlay_index += 1
                
                # Update input for next filter
                input_label = f"[brand{i}]"
            
            return ";".join(filters) if filters else ""
            
        except Exception as e:
            logger.error(f"Error building brand filter complex: {e}")
            return ""
    
    def _get_overlay_position(self, position: BrandPosition, scale: float) -> str:
        """Get overlay position for image overlays"""
        positions = {
            BrandPosition.TOP_LEFT: "20:20",
            BrandPosition.TOP_RIGHT: "W-w-20:20",
            BrandPosition.BOTTOM_LEFT: "20:H-h-20",
            BrandPosition.BOTTOM_RIGHT: "W-w-20:H-h-20",
            BrandPosition.CENTER: "(W-w)/2:(H-h)/2",
            BrandPosition.TOP_CENTER: "(W-w)/2:20",
            BrandPosition.BOTTOM_CENTER: "(W-w)/2:H-h-20"
        }
        return positions.get(position, "20:20")
    
    def _get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video information using FFprobe"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', 
                '-show_streams', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            info = json.loads(result.stdout)
            
            video_stream = next((s for s in info['streams'] if s['codec_type'] == 'video'), {})
            
            return {
                'duration': float(video_stream.get('duration', 30)),
                'width': video_stream.get('width', 1920),
                'height': video_stream.get('height', 1080)
            }
        except Exception as e:
            logger.warning(f"Could not get video info: {e}")
            return {'duration': 30, 'width': 1920, 'height': 1080}
    
    def create_custom_brand_config(
        self, 
        brand_name: str,
        primary_color: Tuple[int, int, int],
        secondary_color: Tuple[int, int, int],
        logo_path: Optional[str] = None,
        website_url: Optional[str] = None,
        hashtag: Optional[str] = None
    ) -> BrandConfig:
        """Create custom brand configuration"""
        return BrandConfig(
            brand_name=brand_name,
            primary_color=primary_color,
            secondary_color=secondary_color,
            logo_path=logo_path,
            website_url=website_url,
            brand_hashtag=hashtag or f"#{brand_name.replace(' ', '')}"
        )
    
    def get_brand_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get available brand templates"""
        templates = {}
        
        for template_name, config in self.default_configs.items():
            templates[template_name] = {
                "name": config.brand_name,
                "primary_color": config.primary_color,
                "secondary_color": config.secondary_color,
                "hashtag": config.brand_hashtag,
                "website": config.website_url,
                "description": f"Brand template for {template_name.replace('_', ' ').title()}"
            }
        
        return templates
    
    def analyze_brand_compliance(self, video_path: str, brand_config: BrandConfig) -> Dict[str, Any]:
        """Analyze if video meets brand compliance standards"""
        try:
            # This is a basic analysis - in production you'd use computer vision
            # to detect existing brand elements
            
            video_info = self._get_video_info(video_path)
            duration = video_info.get('duration', 0)
            
            # Basic compliance checks
            compliance_score = 0
            issues = []
            recommendations = []
            
            # Check video duration (brand elements need minimum time)
            if duration < 5:
                issues.append("Video too short for effective branding")
            else:
                compliance_score += 25
            
            # Check resolution (higher resolution better for logo visibility)
            width = video_info.get('width', 0)
            height = video_info.get('height', 0)
            
            if width >= 1080 and height >= 1080:
                compliance_score += 25
            elif width >= 720 and height >= 720:
                compliance_score += 15
                recommendations.append("Consider higher resolution for better logo visibility")
            else:
                issues.append("Low resolution may affect brand element visibility")
            
            # Simulate brand element detection
            has_existing_branding = False  # Would use CV to detect
            if has_existing_branding:
                compliance_score += 30
            else:
                recommendations.append("Add brand logo or watermark")
            
            # Simulate color analysis
            brand_colors_present = False  # Would analyze dominant colors
            if brand_colors_present:
                compliance_score += 20
            else:
                recommendations.append("Incorporate brand colors in video styling")
            
            return {
                "compliance_score": compliance_score,
                "issues": issues,
                "recommendations": recommendations,
                "video_info": {
                    "duration": duration,
                    "resolution": f"{width}x{height}",
                    "suitable_for_branding": duration >= 5 and width >= 720
                }
            }
            
        except Exception as e:
            logger.error(f"Error analyzing brand compliance: {e}")
            return {
                "compliance_score": 50,
                "issues": ["Could not analyze video"],
                "recommendations": ["Apply standard branding package"]
            }


# Integration with AI Orchestration Engine
class BrandConsistencyService:
    """Service wrapper for integration with AI orchestration"""
    
    def __init__(self):
        self.brand_system = BrandConsistency()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with brand consistency"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            platform = video_data.get('platform', 'tiktok')
            brand_config_data = video_data.get('brand_config')
            custom_elements = video_data.get('brand_elements', [])
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Create brand config if provided
            brand_config = None
            if brand_config_data:
                brand_config = BrandConfig(**brand_config_data)
            
            # Convert custom elements if provided
            brand_elements = None
            if custom_elements:
                brand_elements = []
                for elem_data in custom_elements:
                    element = BrandElement_Config(
                        element_type=BrandElement(elem_data.get('type', 'watermark')),
                        position=BrandPosition(elem_data.get('position', 'bottom_right')),
                        style=BrandStyle(elem_data.get('style', 'subtle')),
                        opacity=elem_data.get('opacity', 0.7),
                        scale=elem_data.get('scale', 0.8),
                        duration=elem_data.get('duration'),
                        start_time=elem_data.get('start_time', 0),
                        content=elem_data.get('content', ''),
                        animation=elem_data.get('animation')
                    )
                    brand_elements.append(element)
            
            # Apply brand consistency
            result = self.brand_system.apply_brand_consistency(
                input_path=input_path,
                output_path=output_path,
                brand_config=brand_config,
                brand_elements=brand_elements,
                platform=platform
            )
            
            return result
            
        except Exception as e:
            logger.error(f"BrandConsistency service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "BrandConsistency",
            "active": self.active,
            "brand_templates": len(self.brand_system.default_configs),
            "temp_directory": str(self.brand_system.temp_dir)
        }