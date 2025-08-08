"""
SCRIPT_GENERATION - Add text overlays and captions
=================================================

This system generates and adds engaging text overlays, captions, and visual text elements
to enhance viral potential using FFmpeg and computer vision.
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
import re

logger = logging.getLogger(__name__)

class TextStyle(Enum):
    """Text overlay styles"""
    BOLD_IMPACT = "bold_impact"
    CLEAN_MODERN = "clean_modern"
    TRENDY_CASUAL = "trendy_casual"
    DRAMATIC_SHADOW = "dramatic_shadow"
    NEON_GLOW = "neon_glow"
    VINTAGE_CLASSIC = "vintage_classic"
    SOCIAL_MEDIA = "social_media"

class TextPosition(Enum):
    """Text positioning options"""
    TOP_CENTER = "top_center"
    BOTTOM_CENTER = "bottom_center"
    CENTER = "center"
    TOP_LEFT = "top_left"
    TOP_RIGHT = "top_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_RIGHT = "bottom_right"
    DYNAMIC = "dynamic"  # Position based on content

class CaptionType(Enum):
    """Types of captions to generate"""
    HOOK = "hook"  # Attention-grabbing opening
    CONTEXT = "context"  # Explanatory text
    CTA = "cta"  # Call to action
    QUESTION = "question"  # Engagement question
    TRENDING = "trending"  # Trending phrase/hashtag
    EMOJI = "emoji"  # Emoji reactions

@dataclass
class TextOverlay:
    """Configuration for text overlay"""
    text: str
    position: TextPosition
    style: TextStyle
    start_time: float  # seconds
    duration: float  # seconds
    font_size: int
    color: Tuple[int, int, int]  # RGB
    background_color: Optional[Tuple[int, int, int, int]] = None  # RGBA
    animation: Optional[str] = None

@dataclass
class GeneratedScript:
    """Generated script with multiple text elements"""
    title: str
    hook_text: str
    key_moments: List[Tuple[float, str]]  # (timestamp, text)
    captions: List[TextOverlay]
    cta_text: str
    hashtags: List[str]

class ScriptGenerator:
    """Generate and add text overlays and captions to videos"""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "script_generation"
        self.temp_dir.mkdir(exist_ok=True)
        
        # Initialize text generation data
        self.viral_phrases = self._load_viral_phrases()
        self.hook_templates = self._load_hook_templates()
        self.cta_templates = self._load_cta_templates()
        
    def _load_viral_phrases(self) -> Dict[str, List[str]]:
        """Load viral phrases and trending text patterns"""
        return {
            "attention_grabbers": [
                "Wait for it...", "You won't believe this", "This changed everything",
                "Plot twist:", "Here's what happened", "The moment when",
                "POV:", "Nobody talks about this", "This is insane"
            ],
            "engagement_hooks": [
                "Comment if you agree", "Which one are you?", "Tell me I'm wrong",
                "This or that?", "Rate this 1-10", "Who else does this?",
                "Am I the only one?", "Unpopular opinion:", "Hot take:"
            ],
            "viral_starters": [
                "When you realize", "The audacity", "Not me thinking", 
                "Tell me why", "The way I", "Nobody warned me",
                "How it started vs how it's going", "This hits different"
            ],
            "trending_phrases": [
                "It's giving", "No cap", "Periodt", "That's the tea",
                "Say less", "Vibes", "It's the _ for me", "Main character energy"
            ]
        }
    
    def _load_hook_templates(self) -> List[str]:
        """Load hook text templates"""
        return [
            "This {} will blow your mind",
            "POV: You just discovered {}",
            "Nobody talks about {} but...",
            "The {} everyone needs to see",
            "Wait until you see what happens with {}",
            "This {} changed my perspective",
            "The truth about {} that no one tells you",
            "You've been doing {} wrong this whole time"
        ]
    
    def _load_cta_templates(self) -> List[str]:
        """Load call-to-action templates"""
        return [
            "Double tap if you agree!",
            "Follow for more {}!",
            "Comment your thoughts below",
            "Share this with someone who needs to see it",
            "Save this for later!",
            "Tag someone who does this",
            "Which one are you? Comment below!",
            "Turn on notifications for more!"
        ]
    
    def generate_and_apply_script(
        self, 
        input_path: str, 
        output_path: str,
        content_theme: str = "general",
        platform: str = "tiktok",
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Generate script and apply text overlays to video"""
        try:
            # Step 1: Analyze video content
            video_analysis = self._analyze_video_content(input_path)
            
            # Step 2: Generate script elements
            script = self._generate_script(video_analysis, content_theme, platform)
            
            # Step 3: Apply text overlays to video
            result = self._apply_text_overlays(
                input_path, output_path, script, progress_callback
            )
            
            # Add script details to result
            result.update({
                "generated_script": {
                    "title": script.title,
                    "hook": script.hook_text,
                    "cta": script.cta_text,
                    "hashtags": script.hashtags,
                    "overlay_count": len(script.captions)
                }
            })
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating and applying script: {e}")
            return {"success": False, "error": str(e)}
    
    def _analyze_video_content(self, video_path: str) -> Dict[str, Any]:
        """Analyze video content to inform script generation"""
        try:
            # Get video metadata
            video_info = self._get_video_info(video_path)
            duration = video_info.get('duration', 30)
            
            # Extract sample frames for content analysis
            sample_frames = self._extract_sample_frames(video_path, 5)
            
            # Analyze visual content
            has_faces = False
            has_text = False
            dominant_colors = []
            scene_changes = []
            
            if sample_frames:
                # Face detection
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                for frame in sample_frames:
                    faces = face_cascade.detectMultiScale(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
                    if len(faces) > 0:
                        has_faces = True
                        break
                
                # Simple dominant color analysis
                first_frame = sample_frames[0]
                dominant_colors = self._get_dominant_colors(first_frame)
            
            # Estimate key moments (simplified)
            key_moments = []
            if duration > 0:
                num_moments = min(3, int(duration / 10))  # One moment per 10 seconds
                for i in range(num_moments):
                    timestamp = (i + 1) * (duration / (num_moments + 1))
                    key_moments.append(timestamp)
            
            return {
                "duration": duration,
                "has_faces": has_faces,
                "has_text": has_text,
                "dominant_colors": dominant_colors,
                "key_moments": key_moments,
                "scene_count": len(sample_frames)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing video content: {e}")
            return {"duration": 30, "has_faces": False, "key_moments": [10, 20]}
    
    def _generate_script(self, analysis: Dict[str, Any], theme: str, platform: str) -> GeneratedScript:
        """Generate complete script based on analysis"""
        try:
            duration = analysis.get('duration', 30)
            has_faces = analysis.get('has_faces', False)
            key_moments = analysis.get('key_moments', [10, 20])
            
            # Generate title/hook
            hook_text = self._generate_hook(theme, platform)
            title = self._generate_title(theme, hook_text)
            
            # Generate key moment texts
            moment_texts = []
            for i, timestamp in enumerate(key_moments):
                moment_text = self._generate_moment_text(i, theme, platform)
                moment_texts.append((timestamp, moment_text))
            
            # Generate CTA
            cta_text = self._generate_cta(theme, platform)
            
            # Generate hashtags
            hashtags = self._generate_hashtags(theme, platform)
            
            # Create text overlays
            captions = self._create_text_overlays(
                hook_text, moment_texts, cta_text, duration, platform, analysis
            )
            
            return GeneratedScript(
                title=title,
                hook_text=hook_text,
                key_moments=moment_texts,
                captions=captions,
                cta_text=cta_text,
                hashtags=hashtags
            )
            
        except Exception as e:
            logger.error(f"Error generating script: {e}")
            # Return basic fallback script
            return GeneratedScript(
                title="Amazing Video",
                hook_text="Wait for it...",
                key_moments=[(10, "Here it comes")],
                captions=[],
                cta_text="Follow for more!",
                hashtags=["#viral", "#amazing"]
            )
    
    def _generate_hook(self, theme: str, platform: str) -> str:
        """Generate attention-grabbing hook text"""
        if platform == "tiktok":
            hooks = self.viral_phrases["attention_grabbers"] + self.viral_phrases["viral_starters"]
        elif platform == "instagram":
            hooks = self.viral_phrases["engagement_hooks"] + ["This is incredible", "Swipe to see more"]
        else:
            hooks = self.viral_phrases["attention_grabbers"]
        
        # Select hook based on theme
        import random
        selected_hook = random.choice(hooks)
        
        # Customize for theme if possible
        if "{}" in selected_hook:
            theme_words = {
                "lifestyle": "life hack",
                "food": "recipe",
                "fitness": "workout",
                "tech": "gadget",
                "fashion": "outfit",
                "travel": "destination"
            }
            selected_hook = selected_hook.format(theme_words.get(theme, "thing"))
        
        return selected_hook
    
    def _generate_title(self, theme: str, hook: str) -> str:
        """Generate video title"""
        # Create title based on hook and theme
        if "POV:" in hook:
            return hook
        elif "Wait" in hook:
            return f"🔥 {hook} 🔥"
        else:
            return f"{hook} | {theme.title()} Edition"
    
    def _generate_moment_text(self, moment_index: int, theme: str, platform: str) -> str:
        """Generate text for key moments"""
        moment_texts = [
            "Here's what happened", "The plot thickens", "But wait, there's more",
            "This part hits different", "The moment you've been waiting for",
            "And then this happened", "You won't believe this", "This changed everything"
        ]
        
        if platform == "tiktok":
            moment_texts.extend(["It's giving main character", "This is sending me", "The way I gasped"])
        
        import random
        return random.choice(moment_texts)
    
    def _generate_cta(self, theme: str, platform: str) -> str:
        """Generate call-to-action text"""
        ctas = self._load_cta_templates()
        
        # Customize for platform
        if platform == "tiktok":
            ctas.extend(["Duet this!", "Use this sound!", "Try this trend!"])
        elif platform == "instagram":
            ctas.extend(["Add to story!", "Send to your friends!", "Save for later!"])
        
        import random
        selected_cta = random.choice(ctas)
        
        if "{}" in selected_cta:
            selected_cta = selected_cta.format(f"{theme} content")
        
        return selected_cta
    
    def _generate_hashtags(self, theme: str, platform: str) -> List[str]:
        """Generate relevant hashtags"""
        base_hashtags = ["#viral", "#fyp", "#trending"]
        
        theme_hashtags = {
            "lifestyle": ["#lifestyle", "#dailyvlog", "#aesthetic"],
            "food": ["#foodie", "#recipe", "#cooking"],
            "fitness": ["#fitness", "#workout", "#health"],
            "tech": ["#tech", "#gadgets", "#innovation"],
            "fashion": ["#fashion", "#style", "#ootd"],
            "travel": ["#travel", "#wanderlust", "#adventure"]
        }
        
        platform_hashtags = {
            "tiktok": ["#tiktok", "#foryou", "#viral"],
            "instagram": ["#instagram", "#instagood", "#photooftheday"],
            "youtube": ["#youtube", "#shorts", "#subscribe"]
        }
        
        hashtags = base_hashtags + theme_hashtags.get(theme, []) + platform_hashtags.get(platform, [])
        return hashtags[:8]  # Limit to 8 hashtags
    
    def _create_text_overlays(
        self, 
        hook: str, 
        moments: List[Tuple[float, str]], 
        cta: str, 
        duration: float,
        platform: str,
        analysis: Dict[str, Any]
    ) -> List[TextOverlay]:
        """Create text overlay configurations"""
        overlays = []
        
        # Hook overlay (first 3 seconds)
        hook_style = TextStyle.BOLD_IMPACT if platform == "tiktok" else TextStyle.CLEAN_MODERN
        overlays.append(TextOverlay(
            text=hook,
            position=TextPosition.TOP_CENTER,
            style=hook_style,
            start_time=0.5,
            duration=2.5,
            font_size=48,
            color=(255, 255, 255),
            background_color=(0, 0, 0, 180),
            animation="fade_in"
        ))
        
        # Moment overlays
        for timestamp, text in moments:
            overlays.append(TextOverlay(
                text=text,
                position=TextPosition.BOTTOM_CENTER,
                style=TextStyle.SOCIAL_MEDIA,
                start_time=timestamp - 1,
                duration=2,
                font_size=36,
                color=(255, 255, 255),
                background_color=(0, 0, 0, 160),
                animation="slide_up"
            ))
        
        # CTA overlay (last 3 seconds)
        cta_start = max(0, duration - 3)
        overlays.append(TextOverlay(
            text=cta,
            position=TextPosition.CENTER,
            style=TextStyle.NEON_GLOW,
            start_time=cta_start,
            duration=3,
            font_size=42,
            color=(255, 255, 0),
            background_color=None,
            animation="pulse"
        ))
        
        return overlays
    
    def _apply_text_overlays(
        self, 
        input_path: str, 
        output_path: str, 
        script: GeneratedScript,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply text overlays to video using FFmpeg"""
        try:
            if not script.captions:
                # No overlays to apply
                import shutil
                shutil.copy2(input_path, output_path)
                return {"success": True, "overlays_applied": 0}
            
            # Build FFmpeg filter chain for text overlays
            filter_complex = self._build_text_filter_chain(script.captions)
            
            # Apply text overlays using FFmpeg
            cmd = [
                'ffmpeg', '-i', input_path,
                '-filter_complex', filter_complex,
                '-c:a', 'copy',
                '-y', output_path
            ]
            
            if progress_callback:
                progress_callback(50, "Applying text overlays...")
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            if progress_callback:
                progress_callback(100, "Text overlays applied successfully")
            
            return {
                "success": True,
                "overlays_applied": len(script.captions),
                "output_path": output_path
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg text overlay failed: {e}")
            # Fallback: copy original file
            import shutil
            shutil.copy2(input_path, output_path)
            return {
                "success": False,
                "error": f"Text overlay failed: {e}",
                "fallback_applied": True
            }
        except Exception as e:
            logger.error(f"Error applying text overlays: {e}")
            return {"success": False, "error": str(e)}
    
    def _build_text_filter_chain(self, overlays: List[TextOverlay]) -> str:
        """Build FFmpeg filter chain for text overlays"""
        try:
            filters = []
            input_label = "[0:v]"
            
            for i, overlay in enumerate(overlays):
                output_label = f"[text{i}]" if i < len(overlays) - 1 else ""
                
                # Build text filter
                text_filter = self._build_single_text_filter(overlay, input_label, output_label)
                filters.append(text_filter)
                
                # Update input for next filter
                input_label = f"[text{i}]"
            
            return ";".join(filters)
            
        except Exception as e:
            logger.error(f"Error building filter chain: {e}")
            return "[0:v]null"  # Fallback to no filtering
    
    def _build_single_text_filter(self, overlay: TextOverlay, input_label: str, output_label: str) -> str:
        """Build FFmpeg filter for single text overlay"""
        try:
            # Escape text for FFmpeg
            escaped_text = overlay.text.replace("'", r"\'").replace(":", r"\:")
            
            # Determine position
            position = self._get_ffmpeg_position(overlay.position)
            
            # Build font settings
            font_settings = self._get_font_settings(overlay.style, overlay.font_size)
            
            # Color settings
            text_color = f"0x{overlay.color[2]:02x}{overlay.color[1]:02x}{overlay.color[0]:02x}"  # BGR format
            
            # Background box settings
            box_settings = ""
            if overlay.background_color:
                bg_color = f"0x{overlay.background_color[3]:02x}{overlay.background_color[2]:02x}{overlay.background_color[1]:02x}{overlay.background_color[0]:02x}"
                box_settings = f":box=1:boxcolor={bg_color}:boxborderw=5"
            
            # Time settings
            enable_time = f"enable='between(t,{overlay.start_time},{overlay.start_time + overlay.duration})'"
            
            # Build complete filter
            text_filter = (
                f"{input_label}drawtext="
                f"text='{escaped_text}'"
                f":{position}"
                f"{font_settings}"
                f":fontcolor={text_color}"
                f"{box_settings}"
                f":{enable_time}"
                f"{output_label}"
            )
            
            return text_filter
            
        except Exception as e:
            logger.error(f"Error building text filter: {e}")
            return f"{input_label}null{output_label}"
    
    def _get_ffmpeg_position(self, position: TextPosition) -> str:
        """Convert position enum to FFmpeg position string"""
        positions = {
            TextPosition.TOP_CENTER: "x=(w-text_w)/2:y=50",
            TextPosition.BOTTOM_CENTER: "x=(w-text_w)/2:y=h-text_h-50",
            TextPosition.CENTER: "x=(w-text_w)/2:y=(h-text_h)/2",
            TextPosition.TOP_LEFT: "x=50:y=50",
            TextPosition.TOP_RIGHT: "x=w-text_w-50:y=50",
            TextPosition.BOTTOM_LEFT: "x=50:y=h-text_h-50",
            TextPosition.BOTTOM_RIGHT: "x=w-text_w-50:y=h-text_h-50"
        }
        return positions.get(position, "x=(w-text_w)/2:y=(h-text_h)/2")
    
    def _get_font_settings(self, style: TextStyle, font_size: int) -> str:
        """Get font settings for text style"""
        style_settings = {
            TextStyle.BOLD_IMPACT: f":fontsize={font_size}:fontfile=arial.ttf:bold=1",
            TextStyle.CLEAN_MODERN: f":fontsize={font_size}:fontfile=arial.ttf",
            TextStyle.TRENDY_CASUAL: f":fontsize={font_size}:fontfile=arial.ttf",
            TextStyle.DRAMATIC_SHADOW: f":fontsize={font_size}:fontfile=arial.ttf:shadowcolor=black:shadowx=2:shadowy=2",
            TextStyle.NEON_GLOW: f":fontsize={font_size}:fontfile=arial.ttf:bordercolor=white:borderw=2",
            TextStyle.VINTAGE_CLASSIC: f":fontsize={font_size}:fontfile=times.ttf",
            TextStyle.SOCIAL_MEDIA: f":fontsize={font_size}:fontfile=arial.ttf:bold=1"
        }
        return style_settings.get(style, f":fontsize={font_size}:fontfile=arial.ttf")
    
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
                'height': video_stream.get('height', 1080),
                'fps': eval(video_stream.get('r_frame_rate', '30/1'))
            }
        except Exception as e:
            logger.warning(f"Could not get video info: {e}")
            return {'duration': 30, 'width': 1920, 'height': 1080}
    
    def _extract_sample_frames(self, video_path: str, num_frames: int) -> List[np.ndarray]:
        """Extract sample frames from video"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return []
            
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
    
    def _get_dominant_colors(self, frame: np.ndarray) -> List[Tuple[int, int, int]]:
        """Get dominant colors from frame"""
        try:
            # Reshape and apply K-means
            pixels = frame.reshape(-1, 3)
            pixels = np.float32(pixels)
            
            k = 3
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            centers = np.uint8(centers)
            return [tuple(color) for color in centers]
            
        except Exception as e:
            logger.error(f"Error getting dominant colors: {e}")
            return [(128, 128, 128)]
    
    def create_custom_script(
        self, 
        input_path: str, 
        output_path: str,
        custom_overlays: List[Dict[str, Any]],
        progress_callback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """Apply custom text overlays specified by user"""
        try:
            # Convert custom overlay dicts to TextOverlay objects
            overlays = []
            for overlay_data in custom_overlays:
                overlay = TextOverlay(
                    text=overlay_data.get('text', ''),
                    position=TextPosition(overlay_data.get('position', 'center')),
                    style=TextStyle(overlay_data.get('style', 'clean_modern')),
                    start_time=overlay_data.get('start_time', 0),
                    duration=overlay_data.get('duration', 3),
                    font_size=overlay_data.get('font_size', 36),
                    color=tuple(overlay_data.get('color', [255, 255, 255])),
                    background_color=tuple(overlay_data.get('background_color', [])) if overlay_data.get('background_color') else None,
                    animation=overlay_data.get('animation')
                )
                overlays.append(overlay)
            
            # Create script with custom overlays
            script = GeneratedScript(
                title="Custom Script",
                hook_text="",
                key_moments=[],
                captions=overlays,
                cta_text="",
                hashtags=[]
            )
            
            # Apply overlays
            result = self._apply_text_overlays(input_path, output_path, script, progress_callback)
            
            return result
            
        except Exception as e:
            logger.error(f"Error creating custom script: {e}")
            return {"success": False, "error": str(e)}
    
    def get_script_templates(self, platform: str) -> Dict[str, Any]:
        """Get available script templates for platform"""
        return {
            "hooks": self.viral_phrases["attention_grabbers"][:5],
            "engagement": self.viral_phrases["engagement_hooks"][:5],
            "ctas": self._load_cta_templates()[:5],
            "styles": [style.value for style in TextStyle],
            "positions": [pos.value for pos in TextPosition],
            "platform_specific": {
                "tiktok": {
                    "trending_phrases": self.viral_phrases["trending_phrases"],
                    "recommended_style": TextStyle.BOLD_IMPACT.value,
                    "optimal_duration": 15
                },
                "instagram": {
                    "recommended_style": TextStyle.CLEAN_MODERN.value,
                    "optimal_duration": 30
                },
                "youtube": {
                    "recommended_style": TextStyle.DRAMATIC_SHADOW.value,
                    "optimal_duration": 60
                }
            }
        }


# Integration with AI Orchestration Engine
class ScriptGeneratorService:
    """Service wrapper for integration with AI orchestration"""
    
    def __init__(self):
        self.generator = ScriptGenerator()
        self.active = True
    
    async def process_video(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process video with script generation"""
        try:
            input_path = video_data.get('input_path')
            output_path = video_data.get('output_path')
            content_theme = video_data.get('theme', 'general')
            platform = video_data.get('platform', 'tiktok')
            custom_overlays = video_data.get('custom_overlays', [])
            
            if not input_path or not output_path:
                return {"success": False, "error": "Missing input or output path"}
            
            # Apply script generation
            if custom_overlays:
                result = self.generator.create_custom_script(
                    input_path=input_path,
                    output_path=output_path,
                    custom_overlays=custom_overlays
                )
            else:
                result = self.generator.generate_and_apply_script(
                    input_path=input_path,
                    output_path=output_path,
                    content_theme=content_theme,
                    platform=platform
                )
            
            return result
            
        except Exception as e:
            logger.error(f"ScriptGenerator service error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        return {
            "service": "ScriptGenerator",
            "active": self.active,
            "viral_phrases_loaded": len(self.generator.viral_phrases),
            "temp_directory": str(self.generator.temp_dir)
        }