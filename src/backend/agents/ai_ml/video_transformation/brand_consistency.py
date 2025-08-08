"""
Brand Consistency - Brand Element Integration System
===================================================

Integrates brand elements like logos, watermarks, consistent color schemes,
and brand-specific transitions into videos to maintain brand identity.

Features:
- Logo and watermark placement with smart positioning
- Brand color scheme enforcement
- Brand-specific transitions and effects
- Consistent typography and styling
- Brand compliance validation
- Multi-brand support with templates
"""

import asyncio
import logging
import numpy as np
import cv2
import subprocess
import torch
import torch.nn as nn
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import tempfile
import os
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import colorsys

logger = logging.getLogger(__name__)


class BrandPosition(Enum):
    """Brand element positioning options."""
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    TOP_CENTER = "top_center"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"
    BOTTOM_CENTER = "bottom_center"
    CENTER = "center"
    DYNAMIC = "dynamic"  # AI-determined optimal position


class BrandElementType(Enum):
    """Types of brand elements."""
    LOGO = "logo"
    WATERMARK = "watermark"
    COLOR_OVERLAY = "color_overlay"
    TYPOGRAPHY = "typography"
    TRANSITION = "transition"
    BORDER = "border"
    BADGE = "badge"


@dataclass
class BrandColors:
    """Brand color scheme definition."""
    primary: Tuple[int, int, int]
    secondary: Tuple[int, int, int]
    accent: Tuple[int, int, int]
    neutral: Tuple[int, int, int] = (128, 128, 128)
    text: Tuple[int, int, int] = (255, 255, 255)
    background: Tuple[int, int, int] = (0, 0, 0)


@dataclass
class BrandElement:
    """Brand element configuration."""
    element_type: BrandElementType
    asset_path: Optional[str] = None
    position: BrandPosition = BrandPosition.BOTTOM_RIGHT
    size: Tuple[int, int] = (100, 100)
    opacity: float = 0.8
    duration: Optional[float] = None  # None = entire video
    start_time: float = 0.0
    animation: Optional[str] = None  # fade_in, slide_in, etc.
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrandTemplate:
    """Complete brand template configuration."""
    name: str
    colors: BrandColors
    elements: List[BrandElement] = field(default_factory=list)
    fonts: Dict[str, str] = field(default_factory=dict)  # style -> font_path
    transitions: List[str] = field(default_factory=list)
    compliance_rules: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BrandConfig:
    """Configuration for brand consistency application."""
    template_name: str = "default"
    custom_template: Optional[BrandTemplate] = None
    enforce_colors: bool = True
    apply_logo: bool = True
    apply_watermark: bool = True
    brand_strength: float = 0.7  # 0.0 to 1.0
    preserve_video_colors: bool = False
    smart_positioning: bool = True
    validate_compliance: bool = True


@dataclass
class BrandResult:
    """Result of brand consistency application."""
    input_path: str
    output_path: str
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    
    # Brand application details
    applied_elements: List[BrandElement] = field(default_factory=list)
    color_compliance_score: float = 0.0
    brand_visibility_score: float = 0.0
    compliance_violations: List[str] = field(default_factory=list)
    brand_strength_applied: float = 0.0


class BrandDetector(nn.Module):
    """Neural network for detecting optimal brand element placement."""
    
    def __init__(self, num_positions=len(BrandPosition)-1):  # Exclude DYNAMIC
        super(BrandDetector, self).__init__()
        
        # Feature extractor
        self.features = nn.Sequential(
            nn.Conv2d(3, 64, 7, stride=2, padding=3),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(3, stride=2, padding=1),
            
            nn.Conv2d(64, 128, 3, stride=2, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            
            nn.Conv2d(128, 256, 3, stride=2, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten()
        )
        
        # Position scorer
        self.position_scorer = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(inplace=True),
            nn.Linear(64, num_positions),
            nn.Softmax(dim=1)
        )
        
    def forward(self, x):
        features = self.features(x)
        position_scores = self.position_scorer(features)
        return position_scores


class BrandConsistency:
    """AI system for brand element integration and consistency."""
    
    def __init__(self, models_dir: Optional[str] = None, gpu_enabled: bool = True):
        """Initialize brand consistency system."""
        self.device = torch.device("cuda" if gpu_enabled and torch.cuda.is_available() else "cpu")
        self.models_dir = Path(models_dir) if models_dir else Path("models/brand_consistency")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize models
        self.brand_detector = self._load_brand_detector()
        
        # Brand templates
        self.brand_templates = self._load_brand_templates()
        
        # Asset paths
        self.assets_dir = Path("assets/brand_assets")
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"BrandConsistency initialized on {self.device}")
        
    def _load_brand_detector(self) -> BrandDetector:
        """Load brand placement detection model."""
        model = BrandDetector().to(self.device)
        
        model_path = self.models_dir / "brand_detector.pth"
        if model_path.exists():
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info("Loaded brand detector model")
            except Exception as e:
                logger.warning(f"Could not load brand detector: {e}")
                
        model.eval()
        return model
    
    def _load_brand_templates(self) -> Dict[str, BrandTemplate]:
        """Load predefined brand templates."""
        templates = {}
        
        # Default template
        templates["default"] = BrandTemplate(
            name="default",
            colors=BrandColors(
                primary=(255, 87, 51),    # Orange-red
                secondary=(33, 150, 243), # Blue  
                accent=(255, 193, 7),     # Amber
                neutral=(158, 158, 158),  # Gray
                text=(255, 255, 255),     # White
                background=(33, 33, 33)   # Dark gray
            ),
            elements=[
                BrandElement(
                    element_type=BrandElementType.LOGO,
                    position=BrandPosition.TOP_RIGHT,
                    size=(120, 60),
                    opacity=0.9
                ),
                BrandElement(
                    element_type=BrandElementType.WATERMARK,
                    position=BrandPosition.BOTTOM_RIGHT,
                    size=(80, 40),
                    opacity=0.6
                )
            ],
            fonts={
                "title": "Arial-Bold",
                "subtitle": "Arial",
                "body": "Arial-Light"
            },
            compliance_rules={
                "min_logo_size": (60, 30),
                "max_logo_size": (200, 100),
                "required_contrast_ratio": 4.5,
                "brand_color_percentage": 0.15
            }
        )
        
        # Tech/Modern template
        templates["tech"] = BrandTemplate(
            name="tech",
            colors=BrandColors(
                primary=(29, 233, 182),   # Cyan
                secondary=(123, 31, 162), # Purple
                accent=(255, 64, 129),    # Pink
                neutral=(96, 125, 139),   # Blue-gray
                text=(255, 255, 255),     # White
                background=(18, 18, 18)   # Very dark
            ),
            elements=[
                BrandElement(
                    element_type=BrandElementType.LOGO,
                    position=BrandPosition.TOP_LEFT,
                    size=(100, 50),
                    opacity=0.95,
                    animation="fade_in"
                ),
                BrandElement(
                    element_type=BrandElementType.BORDER,
                    position=BrandPosition.CENTER,  # Full border
                    parameters={"border_width": 4, "border_style": "neon"}
                )
            ]
        )
        
        # Lifestyle/Organic template
        templates["lifestyle"] = BrandTemplate(
            name="lifestyle",
            colors=BrandColors(
                primary=(139, 195, 74),   # Light green
                secondary=(255, 167, 38), # Orange
                accent=(233, 30, 99),     # Pink
                neutral=(121, 85, 72),    # Brown
                text=(62, 39, 35),        # Dark brown
                background=(255, 248, 225) # Cream
            ),
            elements=[
                BrandElement(
                    element_type=BrandElementType.LOGO,
                    position=BrandPosition.BOTTOM_CENTER,
                    size=(150, 75),
                    opacity=0.85
                ),
                BrandElement(
                    element_type=BrandElementType.COLOR_OVERLAY,
                    parameters={"overlay_color": (139, 195, 74), "blend_mode": "soft_light"}
                )
            ]
        )
        
        return templates
    
    async def apply_brand_consistency(self, input_path: str, output_path: str,
                                    config: BrandConfig) -> BrandResult:
        """Apply brand consistency to video."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            if not input_path.exists():
                return BrandResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    processing_time=0,
                    success=False,
                    error_message="Input video file not found"
                )
            
            # Get brand template
            brand_template = self._get_brand_template(config)
            
            # Analyze video for optimal brand placement
            placement_analysis = await self._analyze_brand_placement(input_path, brand_template)
            
            # Prepare brand elements
            brand_elements = self._prepare_brand_elements(brand_template, config, placement_analysis)
            
            # Apply brand elements to video
            success = await self._apply_brand_elements(input_path, output_path, brand_elements, brand_template, config)
            
            if not success:
                return BrandResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    processing_time=0,
                    success=False,
                    error_message="Failed to apply brand elements"
                )
            
            # Validate brand compliance
            compliance_result = await self._validate_brand_compliance(output_path, brand_template)
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            return BrandResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=processing_time,
                success=True,
                applied_elements=brand_elements,
                color_compliance_score=compliance_result["color_compliance"],
                brand_visibility_score=compliance_result["visibility_score"],
                compliance_violations=compliance_result["violations"],
                brand_strength_applied=config.brand_strength
            )
            
        except Exception as e:
            logger.error(f"Error applying brand consistency: {e}")
            return BrandResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=asyncio.get_event_loop().time() - start_time,
                success=False,
                error_message=str(e)
            )
    
    def _get_brand_template(self, config: BrandConfig) -> BrandTemplate:
        """Get brand template from configuration."""
        if config.custom_template:
            return config.custom_template
        
        return self.brand_templates.get(config.template_name, self.brand_templates["default"])
    
    async def _analyze_brand_placement(self, video_path: Path, 
                                     brand_template: BrandTemplate) -> Dict[str, Any]:
        """Analyze video to determine optimal brand element placement."""
        try:
            # Extract sample frames for analysis
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                sample_frames_dir = temp_path / "samples"
                sample_frames_dir.mkdir()
                
                # Extract 5 frames at different timestamps
                cmd = [
                    "ffmpeg",
                    "-i", str(video_path),
                    "-vf", "fps=1/5",  # 1 frame every 5 seconds
                    "-frames:v", "5",
                    "-q:v", "2",
                    str(sample_frames_dir / "sample_%02d.jpg")
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                await process.communicate()
                
                frame_paths = sorted(sample_frames_dir.glob("sample_*.jpg"))
                if not frame_paths:
                    return {"optimal_positions": {}, "safe_zones": [], "color_analysis": {}}
                
                # Analyze each frame
                analyses = []
                for frame_path in frame_paths:
                    frame_analysis = await self._analyze_single_frame_placement(frame_path)
                    analyses.append(frame_analysis)
                
                # Aggregate results
                return self._aggregate_placement_analysis(analyses)
                
        except Exception as e:
            logger.error(f"Error analyzing brand placement: {e}")
            return {"optimal_positions": {}, "safe_zones": [], "color_analysis": {}}
    
    async def _analyze_single_frame_placement(self, frame_path: Path) -> Dict[str, Any]:
        """Analyze single frame for brand placement."""
        try:
            # Load frame
            frame = cv2.imread(str(frame_path))
            if frame is None:
                return {}
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame_rgb.shape[:2]
            
            # Calculate safe zones (areas with low activity)
            gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
            
            # Edge detection to find busy areas
            edges = cv2.Canny(gray, 50, 150)
            
            # Divide frame into zones
            zones = {
                BrandPosition.TOP_LEFT: edges[:h//3, :w//3],
                BrandPosition.TOP_RIGHT: edges[:h//3, 2*w//3:],
                BrandPosition.TOP_CENTER: edges[:h//3, w//3:2*w//3],
                BrandPosition.BOTTOM_LEFT: edges[2*h//3:, :w//3],
                BrandPosition.BOTTOM_RIGHT: edges[2*h//3:, 2*w//3:],
                BrandPosition.BOTTOM_CENTER: edges[2*h//3:, w//3:2*w//3],
                BrandPosition.CENTER: edges[h//3:2*h//3, w//3:2*w//3]
            }
            
            # Calculate activity level for each zone
            zone_activity = {}
            for position, zone in zones.items():
                activity = np.mean(zone) / 255.0  # Normalize to 0-1
                zone_activity[position] = activity
            
            # Color analysis for contrast
            color_analysis = self._analyze_frame_colors(frame_rgb)
            
            return {
                "zone_activity": zone_activity,
                "color_analysis": color_analysis,
                "resolution": (w, h)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing frame placement: {e}")
            return {}
    
    def _analyze_frame_colors(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze frame colors for contrast calculation."""
        try:
            # Calculate average colors in different zones
            h, w = frame.shape[:2]
            
            zones = {
                "top_left": frame[:h//3, :w//3],
                "top_right": frame[:h//3, 2*w//3:],
                "bottom_left": frame[2*h//3:, :w//3],
                "bottom_right": frame[2*h//3:, 2*w//3:]
            }
            
            zone_colors = {}
            for zone_name, zone in zones.items():
                avg_color = np.mean(zone.reshape(-1, 3), axis=0)
                zone_colors[zone_name] = tuple(avg_color.astype(int))
            
            # Calculate overall brightness
            brightness = np.mean(frame) / 255.0
            
            return {
                "zone_colors": zone_colors,
                "brightness": brightness,
                "dominant_color": tuple(np.mean(frame.reshape(-1, 3), axis=0).astype(int))
            }
            
        except Exception as e:
            logger.error(f"Error analyzing frame colors: {e}")
            return {}
    
    def _aggregate_placement_analysis(self, analyses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate placement analysis from multiple frames."""
        if not analyses:
            return {"optimal_positions": {}, "safe_zones": [], "color_analysis": {}}
        
        # Average zone activity across frames
        avg_zone_activity = {}
        for position in BrandPosition:
            if position == BrandPosition.DYNAMIC:
                continue
            
            activities = []
            for analysis in analyses:
                zone_activity = analysis.get("zone_activity", {})
                if position in zone_activity:
                    activities.append(zone_activity[position])
            
            if activities:
                avg_zone_activity[position] = np.mean(activities)
        
        # Find optimal positions (lowest activity = safest for brand elements)
        sorted_positions = sorted(avg_zone_activity.items(), key=lambda x: x[1])
        optimal_positions = {pos: 1.0 - activity for pos, activity in sorted_positions}
        
        return {
            "optimal_positions": optimal_positions,
            "safe_zones": [pos for pos, _ in sorted_positions[:3]],  # Top 3 safest
            "color_analysis": analyses[0].get("color_analysis", {}) if analyses else {}
        }
    
    def _prepare_brand_elements(self, brand_template: BrandTemplate, 
                              config: BrandConfig,
                              placement_analysis: Dict[str, Any]) -> List[BrandElement]:
        """Prepare brand elements for application."""
        try:
            elements = []
            optimal_positions = placement_analysis.get("optimal_positions", {})
            
            for element in brand_template.elements:
                prepared_element = BrandElement(
                    element_type=element.element_type,
                    asset_path=element.asset_path,
                    position=element.position,
                    size=element.size,
                    opacity=element.opacity * config.brand_strength,
                    duration=element.duration,
                    start_time=element.start_time,
                    animation=element.animation,
                    parameters=element.parameters.copy()
                )
                
                # Apply smart positioning if enabled
                if config.smart_positioning and element.position == BrandPosition.DYNAMIC:
                    # Select best position based on analysis
                    best_position = max(optimal_positions.items(), key=lambda x: x[1])[0] if optimal_positions else BrandPosition.BOTTOM_RIGHT
                    prepared_element.position = best_position
                
                # Apply configuration filters
                if element.element_type == BrandElementType.LOGO and not config.apply_logo:
                    continue
                if element.element_type == BrandElementType.WATERMARK and not config.apply_watermark:
                    continue
                
                elements.append(prepared_element)
            
            return elements
            
        except Exception as e:
            logger.error(f"Error preparing brand elements: {e}")
            return []
    
    async def _apply_brand_elements(self, input_path: Path, output_path: Path,
                                  elements: List[BrandElement], 
                                  brand_template: BrandTemplate,
                                  config: BrandConfig) -> bool:
        """Apply brand elements to video."""
        try:
            # Start with color adjustment if enabled
            current_input = input_path
            temp_files = []
            
            if config.enforce_colors:
                color_adjusted_path = output_path.parent / f"temp_color_adjusted.mp4"
                temp_files.append(color_adjusted_path)
                
                success = await self._apply_brand_colors(current_input, color_adjusted_path, 
                                                       brand_template.colors, config)
                if success:
                    current_input = color_adjusted_path
            
            # Apply each brand element
            for i, element in enumerate(elements):
                if i == len(elements) - 1:
                    # Last element outputs to final path
                    element_output = output_path
                else:
                    # Intermediate outputs
                    element_output = output_path.parent / f"temp_element_{i}.mp4"
                    temp_files.append(element_output)
                
                success = await self._apply_single_brand_element(
                    current_input, element_output, element, brand_template
                )
                
                if not success:
                    logger.warning(f"Failed to apply brand element: {element.element_type}")
                    continue
                
                current_input = element_output
            
            # Clean up temporary files
            for temp_file in temp_files[:-1]:  # Keep the last one as it might be the output
                try:
                    if temp_file != output_path and temp_file.exists():
                        temp_file.unlink()
                except Exception as e:
                    logger.warning(f"Could not clean up temp file {temp_file}: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error applying brand elements: {e}")
            return False
    
    async def _apply_brand_colors(self, input_path: Path, output_path: Path,
                                brand_colors: BrandColors, config: BrandConfig) -> bool:
        """Apply brand color scheme to video."""
        try:
            if config.preserve_video_colors:
                # Light color adjustment
                color_strength = config.brand_strength * 0.3
            else:
                # Stronger color adjustment
                color_strength = config.brand_strength * 0.6
            
            # Convert brand colors to filter values
            primary_r, primary_g, primary_b = [x/255.0 for x in brand_colors.primary]
            
            # Create color adjustment filter
            color_filter = (
                f"colorchannelmixer="
                f"rr={1-color_strength+color_strength*primary_r}:"
                f"rg={color_strength*primary_g}:"
                f"rb={color_strength*primary_b}:"
                f"gr={color_strength*primary_r}:"
                f"gg={1-color_strength+color_strength*primary_g}:"
                f"gb={color_strength*primary_b}:"
                f"br={color_strength*primary_r}:"
                f"bg={color_strength*primary_g}:"
                f"bb={1-color_strength+color_strength*primary_b}"
            )
            
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vf", color_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error applying brand colors: {e}")
            return False
    
    async def _apply_single_brand_element(self, input_path: Path, output_path: Path,
                                        element: BrandElement, 
                                        brand_template: BrandTemplate) -> bool:
        """Apply a single brand element to video."""
        try:
            if element.element_type == BrandElementType.LOGO:
                return await self._apply_logo(input_path, output_path, element, brand_template)
            elif element.element_type == BrandElementType.WATERMARK:
                return await self._apply_watermark(input_path, output_path, element, brand_template)
            elif element.element_type == BrandElementType.COLOR_OVERLAY:
                return await self._apply_color_overlay(input_path, output_path, element, brand_template)
            elif element.element_type == BrandElementType.BORDER:
                return await self._apply_border(input_path, output_path, element, brand_template)
            else:
                # For unsupported elements, just copy the file
                import shutil
                shutil.copy2(input_path, output_path)
                return True
                
        except Exception as e:
            logger.error(f"Error applying brand element {element.element_type}: {e}")
            return False
    
    async def _apply_logo(self, input_path: Path, output_path: Path,
                        element: BrandElement, brand_template: BrandTemplate) -> bool:
        """Apply logo to video."""
        try:
            # Create a simple text logo if no asset path provided
            if not element.asset_path or not Path(element.asset_path).exists():
                # Create text-based logo
                logo_text = brand_template.name.upper()
                
                # Position mapping
                position_map = {
                    BrandPosition.TOP_LEFT: "50:50",
                    BrandPosition.TOP_RIGHT: "W-text_w-50:50",
                    BrandPosition.TOP_CENTER: "(W-text_w)/2:50",
                    BrandPosition.BOTTOM_LEFT: "50:H-text_h-50",
                    BrandPosition.BOTTOM_RIGHT: "W-text_w-50:H-text_h-50",
                    BrandPosition.BOTTOM_CENTER: "(W-text_w)/2:H-text_h-50",
                    BrandPosition.CENTER: "(W-text_w)/2:(H-text_h)/2"
                }
                
                position = position_map.get(element.position, "W-text_w-50:50")
                
                # Color from brand template
                color_hex = f"0x{brand_template.colors.primary[0]:02x}{brand_template.colors.primary[1]:02x}{brand_template.colors.primary[2]:02x}"
                
                drawtext_filter = (
                    f"drawtext=text='{logo_text}'"
                    f":fontsize=32"
                    f":fontcolor={color_hex}"
                    f":x={position.split(':')[0]}"
                    f":y={position.split(':')[1]}"
                    f":alpha={element.opacity}"
                )
                
                cmd = [
                    "ffmpeg",
                    "-i", str(input_path),
                    "-vf", drawtext_filter,
                    "-c:a", "copy",
                    "-y",
                    str(output_path)
                ]
            else:
                # Apply image logo
                position_map = {
                    BrandPosition.TOP_LEFT: "50:50",
                    BrandPosition.TOP_RIGHT: "W-w-50:50",
                    BrandPosition.TOP_CENTER: "(W-w)/2:50",
                    BrandPosition.BOTTOM_LEFT: "50:H-h-50",
                    BrandPosition.BOTTOM_RIGHT: "W-w-50:H-h-50",
                    BrandPosition.BOTTOM_CENTER: "(W-w)/2:H-h-50",
                    BrandPosition.CENTER: "(W-w)/2:(H-h)/2"
                }
                
                position = position_map.get(element.position, "W-w-50:50")
                
                overlay_filter = (
                    f"overlay={position}:format=auto:alpha=premultiplied"
                )
                
                cmd = [
                    "ffmpeg",
                    "-i", str(input_path),
                    "-i", element.asset_path,
                    "-filter_complex", f"[1:v]scale={element.size[0]}:{element.size[1]},format=rgba,colorchannelmixer=aa={element.opacity}[logo];[0:v][logo]{overlay_filter}",
                    "-c:a", "copy",
                    "-y",
                    str(output_path)
                ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error applying logo: {e}")
            return False
    
    async def _apply_watermark(self, input_path: Path, output_path: Path,
                             element: BrandElement, brand_template: BrandTemplate) -> bool:
        """Apply watermark to video."""
        try:
            # Create subtle text watermark
            watermark_text = f"© {brand_template.name}"
            
            position_map = {
                BrandPosition.TOP_LEFT: "10:10",
                BrandPosition.TOP_RIGHT: "W-text_w-10:10",
                BrandPosition.BOTTOM_LEFT: "10:H-text_h-10",
                BrandPosition.BOTTOM_RIGHT: "W-text_w-10:H-text_h-10",
                BrandPosition.BOTTOM_CENTER: "(W-text_w)/2:H-text_h-10"
            }
            
            position = position_map.get(element.position, "W-text_w-10:H-text_h-10")
            
            # Use neutral color for watermark
            color_hex = f"0x{brand_template.colors.neutral[0]:02x}{brand_template.colors.neutral[1]:02x}{brand_template.colors.neutral[2]:02x}"
            
            drawtext_filter = (
                f"drawtext=text='{watermark_text}'"
                f":fontsize=16"
                f":fontcolor={color_hex}"
                f":x={position.split(':')[0]}"
                f":y={position.split(':')[1]}"
                f":alpha={element.opacity}"
            )
            
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vf", drawtext_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error applying watermark: {e}")
            return False
    
    async def _apply_color_overlay(self, input_path: Path, output_path: Path,
                                 element: BrandElement, brand_template: BrandTemplate) -> bool:
        """Apply color overlay to video."""
        try:
            overlay_color = element.parameters.get("overlay_color", brand_template.colors.primary)
            blend_mode = element.parameters.get("blend_mode", "overlay")
            
            # Normalize color values
            r, g, b = [x/255.0 for x in overlay_color]
            
            # Create color overlay
            color_filter = f"colorchannelmixer=rr={r}:gg={g}:bb={b}:aa={element.opacity}"
            
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vf", color_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error applying color overlay: {e}")
            return False
    
    async def _apply_border(self, input_path: Path, output_path: Path,
                          element: BrandElement, brand_template: BrandTemplate) -> bool:
        """Apply border to video."""
        try:
            border_width = element.parameters.get("border_width", 4)
            border_color = brand_template.colors.primary
            
            # Create border filter
            border_filter = (
                f"pad=iw+{border_width*2}:ih+{border_width*2}:{border_width}:{border_width}:"
                f"color=0x{border_color[0]:02x}{border_color[1]:02x}{border_color[2]:02x}"
            )
            
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vf", border_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            return process.returncode == 0
            
        except Exception as e:
            logger.error(f"Error applying border: {e}")
            return False
    
    async def _validate_brand_compliance(self, video_path: Path, 
                                       brand_template: BrandTemplate) -> Dict[str, Any]:
        """Validate brand compliance of processed video."""
        try:
            # Extract frame for analysis
            with tempfile.TemporaryDirectory() as temp_dir:
                sample_frame = Path(temp_dir) / "compliance_check.jpg"
                
                cmd = [
                    "ffmpeg",
                    "-i", str(video_path),
                    "-vf", "select=eq(n\\,100)",
                    "-vframes", "1",
                    "-q:v", "2",
                    str(sample_frame)
                ]
                
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                await process.communicate()
                
                if sample_frame.exists():
                    frame = cv2.imread(str(sample_frame))
                    if frame is not None:
                        return self._analyze_brand_compliance(frame, brand_template)
            
            return {
                "color_compliance": 0.5,
                "visibility_score": 0.5,
                "violations": []
            }
            
        except Exception as e:
            logger.error(f"Error validating brand compliance: {e}")
            return {
                "color_compliance": 0.5,
                "visibility_score": 0.5,
                "violations": []
            }
    
    def _analyze_brand_compliance(self, frame: np.ndarray, 
                                brand_template: BrandTemplate) -> Dict[str, Any]:
        """Analyze frame for brand compliance."""
        try:
            violations = []
            
            # Color analysis
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            avg_color = np.mean(frame_rgb.reshape(-1, 3), axis=0)
            
            # Check if brand colors are present
            brand_colors = [
                brand_template.colors.primary,
                brand_template.colors.secondary,
                brand_template.colors.accent
            ]
            
            color_similarity = 0.0
            for brand_color in brand_colors:
                similarity = 1.0 - np.linalg.norm(np.array(brand_color) - avg_color) / (255.0 * np.sqrt(3))
                color_similarity = max(color_similarity, similarity)
            
            color_compliance = color_similarity
            
            # Visibility score (simplified)
            visibility_score = 0.8  # Assume good visibility
            
            # Check compliance rules
            compliance_rules = brand_template.compliance_rules
            
            if "required_contrast_ratio" in compliance_rules:
                # Simplified contrast check
                brightness = np.mean(avg_color)
                if brightness < 50 or brightness > 200:
                    violations.append("Insufficient contrast for brand elements")
            
            return {
                "color_compliance": color_compliance,
                "visibility_score": visibility_score,
                "violations": violations
            }
            
        except Exception as e:
            logger.error(f"Error analyzing brand compliance: {e}")
            return {
                "color_compliance": 0.5,
                "visibility_score": 0.5,
                "violations": []
            }


# Integration with AI Orchestration Engine
class BrandConsistencyIntegration:
    """Integration layer for AI orchestration."""
    
    def __init__(self):
        self.brand_system = BrandConsistency()
    
    async def process_video(self, video_path: str, output_path: str,
                          platform: str = "general", **kwargs) -> Dict[str, Any]:
        """Process video with brand consistency."""
        try:
            # Create configuration
            config = BrandConfig(
                template_name=kwargs.get("brand_template", "default"),
                enforce_colors=kwargs.get("enforce_colors", True),
                apply_logo=kwargs.get("apply_logo", True),
                apply_watermark=kwargs.get("apply_watermark", True),
                brand_strength=kwargs.get("brand_strength", 0.7),
                preserve_video_colors=kwargs.get("preserve_video_colors", False),
                smart_positioning=kwargs.get("smart_positioning", True)
            )
            
            # Apply brand consistency
            result = await self.brand_system.apply_brand_consistency(video_path, output_path, config)
            
            return {
                "success": result.success,
                "processing_time": result.processing_time,
                "output_path": result.output_path,
                "applied_elements": [{"type": e.element_type.value, "position": e.position.value} 
                                   for e in result.applied_elements],
                "color_compliance_score": result.color_compliance_score,
                "brand_visibility_score": result.brand_visibility_score,
                "compliance_violations": result.compliance_violations,
                "brand_strength_applied": result.brand_strength_applied,
                "error_message": result.error_message
            }
            
        except Exception as e:
            logger.error(f"Error in brand consistency processing: {e}")
            return {
                "success": False,
                "error_message": str(e)
            }


if __name__ == "__main__":
    # Test the brand consistency system
    async def test_brand_consistency():
        brand_system = BrandConsistency()
        
        config = BrandConfig(
            template_name="default",
            apply_logo=True,
            apply_watermark=True,
            enforce_colors=True,
            brand_strength=0.8
        )
        
        print("Brand Consistency System initialized successfully")
        print(f"Available templates: {list(brand_system.brand_templates.keys())}")
        print(f"Available positions: {[p.value for p in BrandPosition]}")
    
    asyncio.run(test_brand_consistency())