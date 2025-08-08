"""
Script Generation - Auto Text Overlay System
===========================================

Auto-generates engaging text overlays, captions, and call-to-action elements
that are dynamically added to videos to increase engagement and virality.

Features:
- Auto-generated engaging captions and titles
- Call-to-action overlay generation
- Dynamic text animations and effects
- Platform-specific text optimization
- Sentiment-based text styling
- Trending phrase integration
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
import re
import random
from PIL import Image, ImageDraw, ImageFont
import textwrap

logger = logging.getLogger(__name__)


class TextStyle(Enum):
    """Text overlay styles."""
    BOLD_IMPACT = "bold_impact"
    MINIMALIST = "minimalist"
    NEON_GLOW = "neon_glow"
    VINTAGE_TYPEWRITER = "vintage_typewriter"
    MODERN_SANS = "modern_sans"
    HANDWRITTEN = "handwritten"
    FUTURISTIC = "futuristic"
    COMIC_BOOK = "comic_book"


class AnimationType(Enum):
    """Text animation types."""
    FADE_IN = "fade_in"
    SLIDE_UP = "slide_up"
    TYPEWRITER = "typewriter"
    BOUNCE = "bounce"
    ZOOM_IN = "zoom_in"
    GLOW_PULSE = "glow_pulse"
    SHAKE = "shake"
    ROTATE_IN = "rotate_in"


class TextPosition(Enum):
    """Text positioning on video."""
    TOP = "top"
    CENTER = "center"
    BOTTOM = "bottom"
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"


@dataclass
class TextOverlay:
    """Configuration for text overlay."""
    text: str
    style: TextStyle = TextStyle.BOLD_IMPACT
    position: TextPosition = TextPosition.CENTER
    animation: AnimationType = AnimationType.FADE_IN
    duration: float = 3.0  # seconds
    start_time: float = 0.0  # seconds from start
    font_size: int = 48
    color: Tuple[int, int, int] = (255, 255, 255)
    outline_color: Optional[Tuple[int, int, int]] = (0, 0, 0)
    background_color: Optional[Tuple[int, int, int, int]] = None  # RGBA
    opacity: float = 1.0


@dataclass
class ScriptConfig:
    """Configuration for script generation."""
    platform: str = "general"
    content_type: str = "general"  # tutorial, entertainment, educational, etc.
    target_emotion: str = "excitement"  # excitement, curiosity, humor, etc.
    include_call_to_action: bool = True
    include_hook: bool = True
    max_text_length: int = 100
    generate_captions: bool = True
    generate_titles: bool = True
    animation_intensity: float = 0.7  # 0.0 to 1.0


@dataclass
class ScriptResult:
    """Result of script generation and overlay."""
    input_path: str
    output_path: str
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    
    # Generated content
    generated_overlays: List[TextOverlay] = field(default_factory=list)
    hook_text: Optional[str] = None
    call_to_action: Optional[str] = None
    engagement_score: float = 0.0


class ScriptGenerator:
    """AI system for auto-generating engaging text overlays."""
    
    def __init__(self, models_dir: Optional[str] = None):
        """Initialize script generator."""
        self.models_dir = Path(models_dir) if models_dir else Path("models/script_generation")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        # Load text generation templates and phrases
        self.hook_templates = self._load_hook_templates()
        self.cta_templates = self._load_cta_templates()
        self.trending_phrases = self._load_trending_phrases()
        self.platform_styles = self._init_platform_styles()
        
        # Font paths (would be loaded from system or bundled fonts)
        self.fonts = self._init_fonts()
        
        logger.info("ScriptGenerator initialized")
        
    def _load_hook_templates(self) -> Dict[str, List[str]]:
        """Load hook templates for different content types."""
        return {
            "tutorial": [
                "You've been doing this WRONG! 🤯",
                "This will change everything you know about {}!",
                "The {} trick that experts don't want you to know",
                "Stop! Before you {}, watch this",
                "This {} hack will blow your mind!",
                "Everyone is doing {} wrong - here's why",
                "The secret to {} that nobody talks about"
            ],
            "entertainment": [
                "Wait for it... 😱",
                "This is why {} is incredible!",
                "You won't believe what happens next!",
                "This {} moment is UNREAL!",
                "POV: You discover {}",
                "When {} hits different 🔥",
                "The {} that broke the internet"
            ],
            "educational": [
                "Here's what most people don't know about {}",
                "The science behind {} will amaze you",
                "Why {} actually works",
                "The truth about {} revealed",
                "Everything you thought you knew about {} is wrong",
                "The fascinating reason why {}",
                "What happens when {} meets science"
            ],
            "lifestyle": [
                "This {} changed my life!",
                "The {} routine that actually works",
                "Why I stopped {} and started this instead",
                "The {} secret that pros use",
                "This {} tip is a game changer!",
                "Before you try {}, know this",
                "The {} method everyone is talking about"
            ]
        }
    
    def _load_cta_templates(self) -> Dict[str, List[str]]:
        """Load call-to-action templates by platform."""
        return {
            "tiktok": [
                "Follow for more {} tips! 💫",
                "Double tap if you learned something! ❤️",
                "Share this with someone who needs to see it!",
                "Comment your {} experience below! 👇",
                "Save this for later! 📌",
                "Tag a friend who does {}! 😂",
                "Which {} method do you prefer? Comment!"
            ],
            "instagram": [
                "Save this post for your {} journey! 💾",
                "Share to your stories if this helped! 📸",
                "Follow @{} for daily {} content",
                "Double tap and comment your thoughts! 💭",
                "Tag someone who needs to see this! 👥",
                "Swipe for more {} tips! ➡️",
                "Turn on notifications for more {}!"
            ],
            "youtube": [
                "Subscribe for more {} content! 🔔",
                "Like if this video helped you!",
                "Comment your {} questions below!",
                "Don't forget to hit that bell! 🔔",
                "Check out our {} playlist!",
                "Watch the full {} tutorial here!",
                "Subscribe and join the {} community!"
            ],
            "twitter": [
                "Retweet if you agree! 🔄",
                "Reply with your {} story!",
                "Thread: More {} tips below 🧵",
                "Follow for daily {} insights!",
                "Quote tweet your thoughts!",
                "Join the {} conversation!",
                "Share your {} results!"
            ]
        }
    
    def _load_trending_phrases(self) -> Dict[str, List[str]]:
        """Load trending phrases and expressions."""
        return {
            "excitement": [
                "This is INSANE! 🤯", "No way! 😱", "MIND BLOWN! 🤯",
                "This is FIRE! 🔥", "UNREAL! 😳", "CRAZY! 🤪",
                "WAIT WHAT?! 😲", "OMG! 😍", "INCREDIBLE! ✨"
            ],
            "curiosity": [
                "But wait... 🤔", "Here's the twist... 😏", "Plot twist! 🔄",
                "You won't believe... 👀", "The secret is... 🤫", "But here's why... 💡",
                "The catch? 🎣", "However... 🤔", "But wait, there's more! ✨"
            ],
            "humor": [
                "Not me thinking... 😅", "POV: You realize... 😂", "Me: *exists* 😂",
                "Nobody: ... Me: 🤡", "When you... 💀", "That moment when... 😭",
                "*Internal screaming* 😅", "This is fine... 🔥", "Big mood 😌"
            ],
            "relatability": [
                "We've all been there... 😬", "If you know, you know 👀",
                "This hits different 💯", "Too real 😭", "Called out! 😅",
                "Why is this so accurate? 🎯", "Personal attack 😂", "Facts! 💯"
            ]
        }
    
    def _init_platform_styles(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific styling preferences."""
        return {
            "tiktok": {
                "preferred_styles": [TextStyle.BOLD_IMPACT, TextStyle.NEON_GLOW, TextStyle.COMIC_BOOK],
                "preferred_animations": [AnimationType.BOUNCE, AnimationType.ZOOM_IN, AnimationType.SHAKE],
                "preferred_positions": [TextPosition.CENTER, TextPosition.TOP, TextPosition.BOTTOM],
                "max_text_length": 80,
                "high_energy": True
            },
            "instagram": {
                "preferred_styles": [TextStyle.MINIMALIST, TextStyle.MODERN_SANS, TextStyle.HANDWRITTEN],
                "preferred_animations": [AnimationType.FADE_IN, AnimationType.SLIDE_UP, AnimationType.GLOW_PULSE],
                "preferred_positions": [TextPosition.CENTER, TextPosition.BOTTOM, TextPosition.TOP],
                "max_text_length": 125,
                "aesthetic_focus": True
            },
            "youtube": {
                "preferred_styles": [TextStyle.BOLD_IMPACT, TextStyle.MODERN_SANS, TextStyle.FUTURISTIC],
                "preferred_animations": [AnimationType.FADE_IN, AnimationType.TYPEWRITER, AnimationType.SLIDE_UP],
                "preferred_positions": [TextPosition.BOTTOM, TextPosition.TOP, TextPosition.CENTER],
                "max_text_length": 150,
                "professional": True
            },
            "twitter": {
                "preferred_styles": [TextStyle.MODERN_SANS, TextStyle.MINIMALIST],
                "preferred_animations": [AnimationType.FADE_IN, AnimationType.SLIDE_UP],
                "preferred_positions": [TextPosition.CENTER, TextPosition.BOTTOM],
                "max_text_length": 100,
                "concise": True
            }
        }
    
    def _init_fonts(self) -> Dict[TextStyle, str]:
        """Initialize font paths for different text styles."""
        # In production, these would be actual font file paths
        return {
            TextStyle.BOLD_IMPACT: "Arial-Bold",
            TextStyle.MINIMALIST: "Helvetica-Light",
            TextStyle.NEON_GLOW: "Arial-Bold",
            TextStyle.VINTAGE_TYPEWRITER: "Courier-New",
            TextStyle.MODERN_SANS: "Arial",
            TextStyle.HANDWRITTEN: "Comic-Sans-MS",
            TextStyle.FUTURISTIC: "Arial-Black",
            TextStyle.COMIC_BOOK: "Arial-Bold"
        }
    
    async def generate_and_apply_script(self, input_path: str, output_path: str,
                                      config: ScriptConfig) -> ScriptResult:
        """Generate script content and apply text overlays to video."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            input_path = Path(input_path)
            output_path = Path(output_path)
            
            if not input_path.exists():
                return ScriptResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    processing_time=0,
                    success=False,
                    error_message="Input video file not found"
                )
            
            # Analyze video content for context
            video_analysis = await self._analyze_video_content(input_path)
            
            # Generate text content
            generated_content = await self._generate_text_content(config, video_analysis)
            
            # Create text overlays
            text_overlays = self._create_text_overlays(generated_content, config)
            
            # Apply overlays to video
            success = await self._apply_text_overlays(input_path, output_path, text_overlays)
            
            if not success:
                return ScriptResult(
                    input_path=str(input_path),
                    output_path=str(output_path),
                    processing_time=0,
                    success=False,
                    error_message="Failed to apply text overlays"
                )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            # Calculate engagement score
            engagement_score = self._calculate_engagement_score(text_overlays, config)
            
            return ScriptResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=processing_time,
                success=True,
                generated_overlays=text_overlays,
                hook_text=generated_content.get("hook"),
                call_to_action=generated_content.get("cta"),
                engagement_score=engagement_score
            )
            
        except Exception as e:
            logger.error(f"Error in script generation: {e}")
            return ScriptResult(
                input_path=str(input_path),
                output_path=str(output_path),
                processing_time=asyncio.get_event_loop().time() - start_time,
                success=False,
                error_message=str(e)
            )
    
    async def _analyze_video_content(self, video_path: Path) -> Dict[str, Any]:
        """Analyze video content to understand context for text generation."""
        try:
            # Get video metadata
            probe_cmd = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(video_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *probe_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                video_info = json.loads(stdout.decode())
                video_stream = next(s for s in video_info["streams"] if s["codec_type"] == "video")
                
                duration = float(video_stream.get("duration", 10))
                width = int(video_stream["width"])
                height = int(video_stream["height"])
                
                # Sample frames for visual analysis
                visual_context = await self._analyze_visual_context(video_path)
                
                return {
                    "duration": duration,
                    "resolution": (width, height),
                    "aspect_ratio": width / height,
                    "visual_context": visual_context
                }
            
            # Fallback values
            return {
                "duration": 10.0,
                "resolution": (1920, 1080),
                "aspect_ratio": 16/9,
                "visual_context": {"dominant_colors": ["blue", "white"], "energy_level": "medium"}
            }
            
        except Exception as e:
            logger.error(f"Error analyzing video content: {e}")
            return {
                "duration": 10.0,
                "resolution": (1920, 1080),
                "aspect_ratio": 16/9,
                "visual_context": {"dominant_colors": ["blue", "white"], "energy_level": "medium"}
            }
    
    async def _analyze_visual_context(self, video_path: Path) -> Dict[str, Any]:
        """Analyze visual context of video for text styling."""
        try:
            # Extract a sample frame
            with tempfile.TemporaryDirectory() as temp_dir:
                sample_frame = Path(temp_dir) / "sample.jpg"
                
                cmd = [
                    "ffmpeg",
                    "-i", str(video_path),
                    "-vf", "select=eq(n\\,30)",  # Get 30th frame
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
                    # Analyze frame
                    frame = cv2.imread(str(sample_frame))
                    if frame is not None:
                        return self._analyze_frame_context(frame)
            
            return {"dominant_colors": ["blue", "white"], "energy_level": "medium"}
            
        except Exception as e:
            logger.error(f"Error analyzing visual context: {e}")
            return {"dominant_colors": ["blue", "white"], "energy_level": "medium"}
    
    def _analyze_frame_context(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze frame for visual context."""
        try:
            # Dominant colors analysis
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pixels = frame_rgb.reshape(-1, 3)
            
            # Simple dominant color detection
            avg_color = np.mean(pixels, axis=0)
            
            # Determine color scheme
            if avg_color[0] > avg_color[1] and avg_color[0] > avg_color[2]:
                dominant_scheme = "warm"
            elif avg_color[2] > avg_color[0] and avg_color[2] > avg_color[1]:
                dominant_scheme = "cool"
            else:
                dominant_scheme = "neutral"
            
            # Energy level based on variance
            variance = np.var(pixels)
            if variance > 5000:
                energy_level = "high"
            elif variance > 2000:
                energy_level = "medium"
            else:
                energy_level = "low"
            
            return {
                "dominant_colors": [dominant_scheme],
                "energy_level": energy_level,
                "brightness": float(np.mean(avg_color)) / 255.0
            }
            
        except Exception as e:
            logger.error(f"Error analyzing frame context: {e}")
            return {"dominant_colors": ["neutral"], "energy_level": "medium"}
    
    async def _generate_text_content(self, config: ScriptConfig, 
                                   video_analysis: Dict[str, Any]) -> Dict[str, str]:
        """Generate text content based on configuration and video analysis."""
        try:
            content = {}
            
            # Generate hook text
            if config.include_hook:
                hook = self._generate_hook_text(config)
                content["hook"] = hook
            
            # Generate call-to-action
            if config.include_call_to_action:
                cta = self._generate_cta_text(config)
                content["cta"] = cta
            
            # Generate additional captions based on video duration
            if config.generate_captions:
                captions = self._generate_captions(config, video_analysis)
                content["captions"] = captions
            
            return content
            
        except Exception as e:
            logger.error(f"Error generating text content: {e}")
            return {"hook": "Amazing content!", "cta": "Follow for more!", "captions": []}
    
    def _generate_hook_text(self, config: ScriptConfig) -> str:
        """Generate hook text based on content type and emotion."""
        try:
            # Get templates for content type
            templates = self.hook_templates.get(config.content_type, self.hook_templates["tutorial"])
            
            # Select random template
            template = random.choice(templates)
            
            # Add trending phrases based on target emotion
            emotion_phrases = self.trending_phrases.get(config.target_emotion, [])
            if emotion_phrases and random.random() > 0.5:
                phrase = random.choice(emotion_phrases)
                # Combine template with trending phrase
                if "{}" in template:
                    hook = template.format("this") + " " + phrase
                else:
                    hook = template + " " + phrase
            else:
                hook = template.format("this") if "{}" in template else template
            
            # Ensure length limit
            if len(hook) > config.max_text_length:
                hook = hook[:config.max_text_length-3] + "..."
            
            return hook
            
        except Exception as e:
            logger.error(f"Error generating hook text: {e}")
            return "You won't believe this! 🤯"
    
    def _generate_cta_text(self, config: ScriptConfig) -> str:
        """Generate call-to-action text based on platform."""
        try:
            # Get CTAs for platform
            platform_ctas = self.cta_templates.get(config.platform, self.cta_templates["tiktok"])
            
            # Select random CTA
            cta = random.choice(platform_ctas)
            
            # Format with content type
            if "{}" in cta:
                cta = cta.format(config.content_type)
            
            return cta
            
        except Exception as e:
            logger.error(f"Error generating CTA text: {e}")
            return "Follow for more! 💫"
    
    def _generate_captions(self, config: ScriptConfig, video_analysis: Dict[str, Any]) -> List[str]:
        """Generate additional captions for video."""
        try:
            captions = []
            duration = video_analysis.get("duration", 10)
            
            # Generate captions based on video length
            if duration < 15:  # Short video
                if config.target_emotion == "excitement":
                    captions.extend(["WAIT FOR IT! 👀", "HERE WE GO! 🚀"])
                elif config.target_emotion == "curiosity":
                    captions.extend(["But here's the secret... 🤫", "The plot thickens... 🔍"])
            elif duration < 60:  # Medium video
                captions.extend([
                    "Let me show you how... 👉",
                    "This is the game changer! 🎯",
                    "You're about to see why... 💡"
                ])
            else:  # Long video
                captions.extend([
                    "First, you need to know... 📚",
                    "Here's what happened... 📖",
                    "The results speak for themselves... 📊",
                    "Don't forget this part! ⚠️"
                ])
            
            return captions[:3]  # Limit to 3 captions
            
        except Exception as e:
            logger.error(f"Error generating captions: {e}")
            return ["Amazing content! ✨"]
    
    def _create_text_overlays(self, content: Dict[str, str], config: ScriptConfig) -> List[TextOverlay]:
        """Create text overlay configurations from generated content."""
        try:
            overlays = []
            platform_style = self.platform_styles.get(config.platform, self.platform_styles["tiktok"])
            
            # Hook overlay (appears early)
            if "hook" in content:
                hook_overlay = TextOverlay(
                    text=content["hook"],
                    style=random.choice(platform_style["preferred_styles"]),
                    position=TextPosition.TOP,
                    animation=random.choice(platform_style["preferred_animations"]),
                    duration=3.0,
                    start_time=0.5,
                    font_size=self._calculate_font_size(content["hook"], config),
                    color=self._select_text_color(config),
                    outline_color=(0, 0, 0) if config.platform == "tiktok" else None
                )
                overlays.append(hook_overlay)
            
            # Caption overlays (appear throughout video)
            if "captions" in content:
                caption_start_time = 4.0
                for i, caption in enumerate(content["captions"]):
                    caption_overlay = TextOverlay(
                        text=caption,
                        style=random.choice(platform_style["preferred_styles"]),
                        position=TextPosition.CENTER,
                        animation=AnimationType.FADE_IN,
                        duration=2.5,
                        start_time=caption_start_time + i * 3.0,
                        font_size=self._calculate_font_size(caption, config, base_size=40),
                        color=self._select_text_color(config),
                        outline_color=(0, 0, 0) if config.platform in ["tiktok", "youtube"] else None
                    )
                    overlays.append(caption_overlay)
            
            # CTA overlay (appears at end)
            if "cta" in content:
                cta_overlay = TextOverlay(
                    text=content["cta"],
                    style=TextStyle.BOLD_IMPACT,
                    position=TextPosition.BOTTOM,
                    animation=AnimationType.BOUNCE,
                    duration=4.0,
                    start_time=max(10.0, sum([o.duration for o in overlays]) - 2.0),
                    font_size=self._calculate_font_size(content["cta"], config, base_size=36),
                    color=(255, 215, 0),  # Gold color for CTA
                    outline_color=(0, 0, 0),
                    background_color=(0, 0, 0, 180)  # Semi-transparent background
                )
                overlays.append(cta_overlay)
            
            return overlays
            
        except Exception as e:
            logger.error(f"Error creating text overlays: {e}")
            return []
    
    def _calculate_font_size(self, text: str, config: ScriptConfig, base_size: int = 48) -> int:
        """Calculate appropriate font size based on text length and platform."""
        try:
            platform_style = self.platform_styles.get(config.platform, {})
            
            # Adjust based on text length
            if len(text) > 80:
                size_modifier = 0.7
            elif len(text) > 50:
                size_modifier = 0.85
            else:
                size_modifier = 1.0
            
            # Platform-specific adjustments
            if config.platform == "tiktok":
                platform_modifier = 1.2  # Larger for mobile
            elif config.platform == "instagram":
                platform_modifier = 1.0
            else:
                platform_modifier = 0.9
            
            final_size = int(base_size * size_modifier * platform_modifier)
            return max(24, min(72, final_size))  # Clamp between 24 and 72
            
        except Exception as e:
            logger.error(f"Error calculating font size: {e}")
            return base_size
    
    def _select_text_color(self, config: ScriptConfig) -> Tuple[int, int, int]:
        """Select appropriate text color based on platform and emotion."""
        try:
            color_schemes = {
                "excitement": [(255, 69, 0), (255, 215, 0), (255, 20, 147)],  # Red, Gold, Pink
                "curiosity": [(138, 43, 226), (0, 191, 255), (50, 205, 50)],  # Purple, Blue, Green
                "humor": [(255, 215, 0), (255, 105, 180), (0, 255, 127)],     # Gold, Pink, Green
                "relatability": [(255, 255, 255), (169, 169, 169), (255, 215, 0)]  # White, Gray, Gold
            }
            
            emotion_colors = color_schemes.get(config.target_emotion, color_schemes["excitement"])
            return random.choice(emotion_colors)
            
        except Exception as e:
            logger.error(f"Error selecting text color: {e}")
            return (255, 255, 255)  # White fallback
    
    def _calculate_engagement_score(self, overlays: List[TextOverlay], config: ScriptConfig) -> float:
        """Calculate predicted engagement score for generated text."""
        try:
            score = 0.5  # Base score
            
            # Score based on number of overlays
            score += min(0.3, len(overlays) * 0.1)
            
            # Score based on text content
            for overlay in overlays:
                text = overlay.text.lower()
                
                # Emotional words boost
                emotional_words = ["amazing", "incredible", "wow", "unreal", "insane", "mind-blown"]
                for word in emotional_words:
                    if word in text:
                        score += 0.05
                
                # Question marks and exclamation points
                score += text.count('!') * 0.02
                score += text.count('?') * 0.03
                
                # Emojis (simple detection)
                emoji_count = len(re.findall(r'[^\w\s,]', text))
                score += min(0.1, emoji_count * 0.02)
            
            # Platform-specific bonuses
            if config.platform == "tiktok" and any("🔥" in o.text or "💯" in o.text for o in overlays):
                score += 0.1
            
            return min(1.0, score)
            
        except Exception as e:
            logger.error(f"Error calculating engagement score: {e}")
            return 0.5
    
    async def _apply_text_overlays(self, input_path: Path, output_path: Path,
                                 overlays: List[TextOverlay]) -> bool:
        """Apply text overlays to video using FFmpeg."""
        try:
            if not overlays:
                # No overlays to apply, just copy the file
                import shutil
                shutil.copy2(input_path, output_path)
                return True
            
            # Build FFmpeg filter chain for text overlays
            filter_parts = []
            
            for i, overlay in enumerate(overlays):
                # Calculate position
                position_map = {
                    TextPosition.TOP: "(w-text_w)/2:50",
                    TextPosition.CENTER: "(w-text_w)/2:(h-text_h)/2",
                    TextPosition.BOTTOM: "(w-text_w)/2:h-text_h-50",
                    TextPosition.TOP_LEFT: "50:50",
                    TextPosition.TOP_RIGHT: "w-text_w-50:50",
                    TextPosition.BOTTOM_LEFT: "50:h-text_h-50",
                    TextPosition.BOTTOM_RIGHT: "w-text_w-50:h-text_h-50"
                }
                
                position = position_map.get(overlay.position, "(w-text_w)/2:(h-text_h)/2")
                
                # Format color
                color_hex = f"0x{overlay.color[0]:02x}{overlay.color[1]:02x}{overlay.color[2]:02x}"
                
                # Create drawtext filter
                drawtext_filter = (
                    f"drawtext=text='{overlay.text}'"
                    f":fontsize={overlay.font_size}"
                    f":fontcolor={color_hex}"
                    f":x={position.split(':')[0]}"
                    f":y={position.split(':')[1]}"
                    f":enable='between(t,{overlay.start_time},{overlay.start_time + overlay.duration})'"
                )
                
                # Add outline if specified
                if overlay.outline_color:
                    outline_hex = f"0x{overlay.outline_color[0]:02x}{overlay.outline_color[1]:02x}{overlay.outline_color[2]:02x}"
                    drawtext_filter += f":borderw=2:bordercolor={outline_hex}"
                
                filter_parts.append(drawtext_filter)
            
            # Combine all filters
            video_filter = ",".join(filter_parts)
            
            # Build FFmpeg command
            cmd = [
                "ffmpeg",
                "-i", str(input_path),
                "-vf", video_filter,
                "-c:a", "copy",  # Copy audio unchanged
                "-c:v", "libx264",
                "-preset", "medium",
                "-y",
                str(output_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"FFmpeg text overlay failed: {stderr.decode()}")
                return False
            
            logger.info(f"Successfully applied {len(overlays)} text overlays")
            return True
            
        except Exception as e:
            logger.error(f"Error applying text overlays: {e}")
            return False


# Integration with AI Orchestration Engine
class ScriptGenerationIntegration:
    """Integration layer for AI orchestration."""
    
    def __init__(self):
        self.generator = ScriptGenerator()
    
    async def process_video(self, video_path: str, output_path: str,
                          platform: str = "general", **kwargs) -> Dict[str, Any]:
        """Process video with script generation."""
        try:
            # Create configuration
            config = ScriptConfig(
                platform=platform.lower(),
                content_type=kwargs.get("content_type", "general"),
                target_emotion=kwargs.get("target_emotion", "excitement"),
                include_call_to_action=kwargs.get("include_call_to_action", True),
                include_hook=kwargs.get("include_hook", True),
                generate_captions=kwargs.get("generate_captions", True),
                max_text_length=kwargs.get("max_text_length", 100)
            )
            
            # Generate and apply script
            result = await self.generator.generate_and_apply_script(video_path, output_path, config)
            
            return {
                "success": result.success,
                "processing_time": result.processing_time,
                "output_path": result.output_path,
                "overlays_applied": len(result.generated_overlays),
                "hook_text": result.hook_text,
                "call_to_action": result.call_to_action,
                "engagement_score": result.engagement_score,
                "error_message": result.error_message
            }
            
        except Exception as e:
            logger.error(f"Error in script generation processing: {e}")
            return {
                "success": False,
                "error_message": str(e)
            }


if __name__ == "__main__":
    # Test the script generator
    async def test_script_generator():
        generator = ScriptGenerator()
        
        config = ScriptConfig(
            platform="tiktok",
            content_type="tutorial",
            target_emotion="excitement",
            include_hook=True,
            include_call_to_action=True
        )
        
        print("Script Generator initialized successfully")
        print(f"Available text styles: {[s.value for s in TextStyle]}")
        print(f"Available animations: {[a.value for a in AnimationType]}")
    
    asyncio.run(test_script_generator())