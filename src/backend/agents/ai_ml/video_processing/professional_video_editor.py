"""
Professional Video Editor - Advanced editing capabilities
========================================================

Professional-grade video editing toolkit with:
- Timeline-based editing operations
- Advanced transitions and effects
- Multi-track audio/video handling
- Color correction and grading
- Motion graphics integration
- Professional export options

Features:
- Non-linear video editing
- Multi-track composition
- Advanced transitions (cross-dissolve, wipe, slide, etc.)
- Color correction and grading
- Audio synchronization and mixing  
- Motion graphics and text overlays
- Keyframe animation support
- Professional export presets
"""

import asyncio
import logging
import tempfile
import time
import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
import math

import ffmpeg
import numpy as np
from concurrent.futures import ThreadPoolExecutor

from .advanced_video_processor import VideoProcessingOptions, ProcessingResult

logger = logging.getLogger(__name__)


class TransitionType(Enum):
    """Video transition types."""
    CUT = "cut"
    CROSS_DISSOLVE = "crossfade"
    FADE_IN = "fadein"
    FADE_OUT = "fadeout"
    FADE_THROUGH_BLACK = "fadethroughblack"
    SLIDE_LEFT = "slideleft"
    SLIDE_RIGHT = "slideright"
    SLIDE_UP = "slideup"
    SLIDE_DOWN = "slidedown"
    WIPE_LEFT = "wipeleft" 
    WIPE_RIGHT = "wiperight"
    WIPE_UP = "wipeup"
    WIPE_DOWN = "wipedown"
    ZOOM_IN = "zoomin"
    ZOOM_OUT = "zoomout"
    

class EffectType(Enum):
    """Video effect types."""
    BLUR = "blur"
    SHARPEN = "sharpen"
    BRIGHTNESS = "brightness"
    CONTRAST = "contrast"
    SATURATION = "saturation"
    HUE = "hue"
    GAMMA = "gamma"
    VIGNETTE = "vignette"
    NOISE = "noise"
    VINTAGE = "vintage"
    SEPIA = "sepia"
    GRAYSCALE = "grayscale"
    INVERT = "invert"
    MIRROR = "mirror"
    ROTATE = "rotate"
    SCALE = "scale"
    CROP = "crop"
    

class TextPosition(Enum):
    """Text overlay positions."""
    TOP_LEFT = "topleft"
    TOP_CENTER = "topcenter"
    TOP_RIGHT = "topright"
    MIDDLE_LEFT = "middleleft"
    MIDDLE_CENTER = "middlecenter"
    MIDDLE_RIGHT = "middleright"
    BOTTOM_LEFT = "bottomleft"
    BOTTOM_CENTER = "bottomcenter"
    BOTTOM_RIGHT = "bottomright"
    

@dataclass
class TimelineClip:
    """Timeline clip definition."""
    id: str
    source_path: str
    start_time: float  # Timeline position
    duration: float
    source_start: float = 0.0  # Trim start in source
    source_end: Optional[float] = None  # Trim end in source
    track: int = 0  # Track number (0=main video, 1=overlay, etc.)
    effects: List[Dict[str, Any]] = field(default_factory=list)
    transitions: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # in/out transitions
    volume: float = 1.0  # Audio volume multiplier
    opacity: float = 1.0  # Video opacity
    metadata: Dict[str, Any] = field(default_factory=dict)
    

@dataclass 
class TextOverlay:
    """Text overlay configuration."""
    text: str
    start_time: float
    duration: float
    position: TextPosition
    font_family: str = "Arial"
    font_size: int = 48
    color: str = "white"
    background_color: Optional[str] = None
    outline_color: Optional[str] = None
    outline_width: int = 0
    shadow: bool = False
    animation: Optional[Dict[str, Any]] = None
    

@dataclass
class AudioTrack:
    """Audio track definition."""
    id: str
    source_path: str
    start_time: float
    duration: float
    volume: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    effects: List[Dict[str, Any]] = field(default_factory=list)
    

@dataclass
class Timeline:
    """Video editing timeline."""
    duration: float
    resolution: Tuple[int, int] = (1920, 1080)
    fps: float = 30.0
    video_clips: List[TimelineClip] = field(default_factory=list)
    audio_tracks: List[AudioTrack] = field(default_factory=list)
    text_overlays: List[TextOverlay] = field(default_factory=list)
    background_color: str = "black"
    metadata: Dict[str, Any] = field(default_factory=dict)
    

@dataclass
class EditingResult:
    """Video editing operation result."""
    success: bool
    output_path: Optional[str] = None
    timeline_duration: float = 0.0
    clips_processed: int = 0
    effects_applied: int = 0
    transitions_created: int = 0
    processing_time: float = 0.0
    file_size: int = 0
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class ProfessionalVideoEditor:
    """Professional-grade video editor with timeline-based editing."""
    
    def __init__(self, working_directory: Optional[str] = None):
        """Initialize professional video editor."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "video_editing"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for different types of assets
        (self.working_dir / "temp").mkdir(exist_ok=True)
        (self.working_dir / "assets").mkdir(exist_ok=True)
        (self.working_dir / "renders").mkdir(exist_ok=True)
        
        # Initialize effect templates
        self.effect_templates = self._initialize_effect_templates()
        self.transition_templates = self._initialize_transition_templates()
        
        logger.info(f"Professional Video Editor initialized")
        logger.info(f"Working directory: {self.working_dir}")
        
    def _initialize_effect_templates(self) -> Dict[EffectType, Dict[str, Any]]:
        """Initialize video effect templates."""
        return {
            EffectType.BLUR: {
                'filter': 'gblur',
                'params': {'sigma': 5}
            },
            EffectType.SHARPEN: {
                'filter': 'unsharp',
                'params': {'luma_msize_x': 5, 'luma_msize_y': 5, 'luma_amount': 1.0}
            },
            EffectType.BRIGHTNESS: {
                'filter': 'eq',
                'params': {'brightness': 0.1}
            },
            EffectType.CONTRAST: {
                'filter': 'eq', 
                'params': {'contrast': 1.2}
            },
            EffectType.SATURATION: {
                'filter': 'eq',
                'params': {'saturation': 1.3}
            },
            EffectType.HUE: {
                'filter': 'hue',
                'params': {'h': 30}
            },
            EffectType.GAMMA: {
                'filter': 'eq',
                'params': {'gamma': 1.2}
            },
            EffectType.VIGNETTE: {
                'filter': 'vignette',
                'params': {'PI/4': None, 'eval': 'frame'}
            },
            EffectType.VINTAGE: {
                'filter': 'curves',
                'params': {'vintage': None}
            },
            EffectType.SEPIA: {
                'filter': 'colorchannelmixer',
                'params': {'rr': 0.393, 'rg': 0.769, 'rb': 0.189, 'gr': 0.349, 'gg': 0.686, 'gb': 0.168, 'br': 0.272, 'bg': 0.534, 'bb': 0.131}
            },
            EffectType.GRAYSCALE: {
                'filter': 'colorchannelmixer',
                'params': {'rr': 0.299, 'rg': 0.587, 'rb': 0.114, 'gr': 0.299, 'gg': 0.587, 'gb': 0.114, 'br': 0.299, 'bg': 0.587, 'bb': 0.114}
            }
        }
        
    def _initialize_transition_templates(self) -> Dict[TransitionType, Dict[str, Any]]:
        """Initialize transition effect templates."""
        return {
            TransitionType.CROSS_DISSOLVE: {
                'filter': 'crossfade',
                'duration': 1.0
            },
            TransitionType.FADE_IN: {
                'filter': 'fade',
                'params': {'type': 'in', 'duration': 1.0}
            },
            TransitionType.FADE_OUT: {
                'filter': 'fade',
                'params': {'type': 'out', 'duration': 1.0}
            },
            TransitionType.SLIDE_LEFT: {
                'filter': 'xfade',
                'params': {'transition': 'slideleft', 'duration': 1.0}
            },
            TransitionType.SLIDE_RIGHT: {
                'filter': 'xfade',
                'params': {'transition': 'slideright', 'duration': 1.0}
            },
            TransitionType.WIPE_LEFT: {
                'filter': 'xfade',
                'params': {'transition': 'wipeleft', 'duration': 1.0}
            }
        }
        
    async def render_timeline(self, timeline: Timeline, output_path: str,
                            options: Optional[VideoProcessingOptions] = None) -> EditingResult:
        """
        Render complete timeline to video file.
        
        Args:
            timeline: Timeline to render
            output_path: Output video path
            options: Processing options
            
        Returns:
            EditingResult with render details
        """
        start_time = time.time()
        
        try:
            logger.info(f"Starting timeline render: {len(timeline.video_clips)} clips")
            
            # Validate timeline
            if not timeline.video_clips:
                return EditingResult(
                    success=False,
                    error_message="Timeline contains no video clips"
                )
                
            # Sort clips by start time
            timeline.video_clips.sort(key=lambda x: x.start_time)
            
            # Create complex filter graph
            filter_complex = await self._build_timeline_filter(timeline)
            
            # Collect all input sources
            input_sources = []
            for clip in timeline.video_clips:
                input_sources.append(ffmpeg.input(clip.source_path))
                
            for track in timeline.audio_tracks:
                input_sources.append(ffmpeg.input(track.source_path))
                
            # Build output
            if options:
                from .advanced_video_processor import AdvancedVideoProcessor
                processor = AdvancedVideoProcessor()
                output_args = processor._build_output_args(options)
            else:
                output_args = {
                    'vcodec': 'libx264',
                    'acodec': 'aac',
                    'crf': 23,
                    'preset': 'medium'
                }
                
            # Add filter complex
            output_args['filter_complex'] = filter_complex
            
            # Create output
            out = ffmpeg.output(
                *input_sources,
                output_path,
                **output_args
            )
            
            # Render timeline
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: ffmpeg.run(out, capture_stdout=True, capture_stderr=True, overwrite_output=True)
            )
            
            # Calculate results
            processing_time = time.time() - start_time
            file_size = Path(output_path).stat().st_size if Path(output_path).exists() else 0
            
            return EditingResult(
                success=True,
                output_path=output_path,
                timeline_duration=timeline.duration,
                clips_processed=len(timeline.video_clips),
                effects_applied=sum(len(clip.effects) for clip in timeline.video_clips),
                transitions_created=sum(len(clip.transitions) for clip in timeline.video_clips),
                processing_time=processing_time,
                file_size=file_size,
                metadata={
                    'timeline_resolution': timeline.resolution,
                    'timeline_fps': timeline.fps,
                    'audio_tracks': len(timeline.audio_tracks),
                    'text_overlays': len(timeline.text_overlays)
                }
            )
            
        except Exception as e:
            logger.error(f"Timeline render failed: {e}")
            return EditingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    async def _build_timeline_filter(self, timeline: Timeline) -> str:
        """Build complex filter graph for timeline."""
        filter_parts = []
        video_inputs = []
        audio_inputs = []
        
        # Process each video clip
        for i, clip in enumerate(timeline.video_clips):
            input_label = f"[{i}:v]"
            output_label = f"[v{i}]"
            
            # Build filter chain for this clip
            filter_chain = []
            
            # Trim clip if needed
            if clip.source_start > 0 or clip.source_end:
                end_time = clip.source_end or (clip.source_start + clip.duration)
                filter_chain.append(f"trim=start={clip.source_start}:end={end_time}")
                filter_chain.append("setpts=PTS-STARTPTS")
                
            # Apply effects
            for effect in clip.effects:
                effect_filter = self._build_effect_filter(effect)
                if effect_filter:
                    filter_chain.append(effect_filter)
                    
            # Scale and position if needed
            if clip.track > 0:  # Overlay track
                filter_chain.append(f"scale={timeline.resolution[0]}:{timeline.resolution[1]}")
                
            # Combine filter chain
            if filter_chain:
                filter_str = f"{input_label}{','.join(filter_chain)}{output_label}"
                filter_parts.append(filter_str)
                video_inputs.append(output_label)
            else:
                video_inputs.append(input_label)
                
        # Overlay video tracks if multiple tracks exist
        if len(video_inputs) > 1:
            main_track = video_inputs[0]
            for i, overlay_track in enumerate(video_inputs[1:], 1):
                overlay_output = f"[overlay{i}]" if i < len(video_inputs) - 1 else "[v]"
                overlay_filter = f"{main_track}{overlay_track}overlay{overlay_output}"
                filter_parts.append(overlay_filter)
                main_track = overlay_output
        elif video_inputs:
            # Single track, just copy
            filter_parts.append(f"{video_inputs[0]}copy[v]")
            
        # Process audio tracks
        audio_track_inputs = []
        for i, track in enumerate(timeline.audio_tracks):
            audio_input = f"[{len(timeline.video_clips) + i}:a]"
            
            # Apply audio effects and mixing
            audio_filter_chain = []
            
            if track.volume != 1.0:
                audio_filter_chain.append(f"volume={track.volume}")
                
            if track.fade_in > 0:
                audio_filter_chain.append(f"afade=t=in:ss=0:d={track.fade_in}")
                
            if track.fade_out > 0:
                fade_start = track.duration - track.fade_out
                audio_filter_chain.append(f"afade=t=out:ss={fade_start}:d={track.fade_out}")
                
            if audio_filter_chain:
                audio_output = f"[a{i}]"
                filter_str = f"{audio_input}{','.join(audio_filter_chain)}{audio_output}"
                filter_parts.append(filter_str)
                audio_track_inputs.append(audio_output)
            else:
                audio_track_inputs.append(audio_input)
                
        # Mix audio tracks
        if len(audio_track_inputs) > 1:
            mix_filter = f"{''.join(audio_track_inputs)}amix=inputs={len(audio_track_inputs)}[a]"
            filter_parts.append(mix_filter)
        elif audio_track_inputs:
            filter_parts.append(f"{audio_track_inputs[0]}copy[a]")
            
        # Add text overlays
        video_output = "[v]"
        for i, text in enumerate(timeline.text_overlays):
            text_filter = self._build_text_overlay_filter(text, timeline.resolution)
            text_output = f"[vtext{i}]" if i < len(timeline.text_overlays) - 1 else "[vout]"
            
            overlay_filter = f"{video_output}[text{i}]overlay{text_output}"
            filter_parts.extend([text_filter, overlay_filter])
            video_output = text_output
            
        return ';'.join(filter_parts)
        
    def _build_effect_filter(self, effect: Dict[str, Any]) -> Optional[str]:
        """Build filter string for video effect."""
        effect_type = EffectType(effect.get('type'))
        if effect_type not in self.effect_templates:
            return None
            
        template = self.effect_templates[effect_type]
        filter_name = template['filter']
        
        # Merge template params with effect params
        params = template.get('params', {}).copy()
        params.update(effect.get('params', {}))
        
        # Build parameter string
        if params:
            param_str = ':'.join(f"{k}={v}" for k, v in params.items() if v is not None)
            return f"{filter_name}={param_str}" if param_str else filter_name
        else:
            return filter_name
            
    def _build_text_overlay_filter(self, text_overlay: TextOverlay,
                                 resolution: Tuple[int, int]) -> str:
        """Build filter for text overlay."""
        # Calculate position
        x, y = self._calculate_text_position(text_overlay.position, resolution)
        
        # Build drawtext filter
        params = [
            f"text='{text_overlay.text}'",
            f"fontfile='{text_overlay.font_family}'",
            f"fontsize={text_overlay.font_size}",
            f"fontcolor={text_overlay.color}",
            f"x={x}",
            f"y={y}",
            f"enable='between(t,{text_overlay.start_time},{text_overlay.start_time + text_overlay.duration})'"
        ]
        
        if text_overlay.background_color:
            params.extend([
                f"box=1",
                f"boxcolor={text_overlay.background_color}"
            ])
            
        if text_overlay.outline_color and text_overlay.outline_width > 0:
            params.extend([
                f"borderw={text_overlay.outline_width}",
                f"bordercolor={text_overlay.outline_color}"
            ])
            
        if text_overlay.shadow:
            params.extend([
                "shadowx=2",
                "shadowy=2", 
                "shadowcolor=black"
            ])
            
        param_str = ':'.join(params)
        return f"[v]drawtext={param_str}[text{id(text_overlay)}]"
        
    def _calculate_text_position(self, position: TextPosition, 
                               resolution: Tuple[int, int]) -> Tuple[str, str]:
        """Calculate x,y position for text overlay."""
        width, height = resolution
        
        position_map = {
            TextPosition.TOP_LEFT: ("10", "10"),
            TextPosition.TOP_CENTER: ("(w-text_w)/2", "10"),
            TextPosition.TOP_RIGHT: ("w-text_w-10", "10"),
            TextPosition.MIDDLE_LEFT: ("10", "(h-text_h)/2"),
            TextPosition.MIDDLE_CENTER: ("(w-text_w)/2", "(h-text_h)/2"),
            TextPosition.MIDDLE_RIGHT: ("w-text_w-10", "(h-text_h)/2"),
            TextPosition.BOTTOM_LEFT: ("10", "h-text_h-10"),
            TextPosition.BOTTOM_CENTER: ("(w-text_w)/2", "h-text_h-10"),
            TextPosition.BOTTOM_RIGHT: ("w-text_w-10", "h-text_h-10")
        }
        
        return position_map.get(position, ("10", "10"))
        
    async def create_transition(self, clip1_path: str, clip2_path: str, 
                              output_path: str, transition_type: TransitionType,
                              duration: float = 1.0) -> ProcessingResult:
        """
        Create transition between two video clips.
        
        Args:
            clip1_path: First video clip
            clip2_path: Second video clip  
            output_path: Output path for transitioned video
            transition_type: Type of transition
            duration: Transition duration in seconds
            
        Returns:
            ProcessingResult with transition details
        """
        start_time = time.time()
        
        try:
            # Load clips
            clip1 = ffmpeg.input(clip1_path)
            clip2 = ffmpeg.input(clip2_path)
            
            # Apply transition
            if transition_type == TransitionType.CROSS_DISSOLVE:
                # Crossfade transition
                transition = ffmpeg.filter(
                    clip1, clip2, 'crossfade',
                    duration=duration,
                    offset=0
                )
            elif transition_type in [TransitionType.SLIDE_LEFT, TransitionType.SLIDE_RIGHT,
                                   TransitionType.WIPE_LEFT, TransitionType.WIPE_RIGHT]:
                # XFade transition
                template = self.transition_templates[transition_type]
                transition = ffmpeg.filter(
                    clip1, clip2, 'xfade',
                    transition=template['params']['transition'],
                    duration=duration
                )
            else:
                # Simple concatenation with fade effects
                clip1_fade = ffmpeg.filter(clip1, 'fade', t='out', d=duration/2)
                clip2_fade = ffmpeg.filter(clip2, 'fade', t='in', d=duration/2) 
                transition = ffmpeg.concat(clip1_fade, clip2_fade)
                
            # Output
            out = ffmpeg.output(
                transition,
                output_path,
                vcodec='libx264',
                acodec='aac',
                crf=23
            )
            
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: ffmpeg.run(out, capture_stdout=True, capture_stderr=True, overwrite_output=True)
            )
            
            return ProcessingResult(
                success=True,
                output_path=output_path,
                processing_time=time.time() - start_time,
                metadata={
                    'transition_type': transition_type.value,
                    'transition_duration': duration
                }
            )
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    async def apply_color_correction(self, input_path: str, output_path: str,
                                   corrections: Dict[str, float]) -> ProcessingResult:
        """
        Apply color correction to video.
        
        Args:
            input_path: Input video path
            output_path: Output video path
            corrections: Color correction values
            
        Returns:
            ProcessingResult with correction details
        """
        start_time = time.time()
        
        try:
            input_stream = ffmpeg.input(input_path)
            
            # Apply color corrections
            video_stream = input_stream.video
            
            # EQ filter for basic corrections
            eq_params = {}
            if 'brightness' in corrections:
                eq_params['brightness'] = corrections['brightness']
            if 'contrast' in corrections:
                eq_params['contrast'] = corrections['contrast']
            if 'saturation' in corrections:
                eq_params['saturation'] = corrections['saturation']
            if 'gamma' in corrections:
                eq_params['gamma'] = corrections['gamma']
                
            if eq_params:
                video_stream = ffmpeg.filter(video_stream, 'eq', **eq_params)
                
            # Hue adjustment
            if 'hue' in corrections:
                video_stream = ffmpeg.filter(video_stream, 'hue', h=corrections['hue'])
                
            # Curves for advanced color grading
            if 'curves' in corrections:
                curves_params = corrections['curves']
                if isinstance(curves_params, dict):
                    video_stream = ffmpeg.filter(video_stream, 'curves', **curves_params)
                    
            # Output
            out = ffmpeg.output(
                video_stream,
                input_stream.audio,
                output_path,
                vcodec='libx264',
                acodec='copy',  # Copy audio unchanged
                crf=18,  # High quality for color work
                preset='slow'
            )
            
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: ffmpeg.run(out, capture_stdout=True, capture_stderr=True, overwrite_output=True)
            )
            
            return ProcessingResult(
                success=True,
                output_path=output_path,
                processing_time=time.time() - start_time,
                metadata={
                    'corrections_applied': list(corrections.keys()),
                    'correction_values': corrections
                }
            )
            
        except Exception as e:
            return ProcessingResult(
                success=False,
                error_message=str(e),
                processing_time=time.time() - start_time
            )
            
    def create_timeline_from_clips(self, clip_paths: List[str], 
                                 clip_durations: Optional[List[float]] = None,
                                 transitions: Optional[List[TransitionType]] = None) -> Timeline:
        """
        Create timeline from list of video clips.
        
        Args:
            clip_paths: List of video clip paths
            clip_durations: Optional list of clip durations (auto-detected if None)
            transitions: Optional list of transitions between clips
            
        Returns:
            Timeline object
        """
        timeline = Timeline(duration=0.0)
        current_time = 0.0
        
        for i, clip_path in enumerate(clip_paths):
            # Get clip duration
            if clip_durations and i < len(clip_durations):
                duration = clip_durations[i]
            else:
                # Auto-detect duration
                try:
                    probe = ffmpeg.probe(clip_path)
                    duration = float(probe['format']['duration'])
                except:
                    duration = 10.0  # Default fallback
                    
            # Create timeline clip
            clip = TimelineClip(
                id=f"clip_{i}",
                source_path=clip_path,
                start_time=current_time,
                duration=duration,
                track=0
            )
            
            # Add transition if specified
            if transitions and i > 0 and i - 1 < len(transitions):
                transition_type = transitions[i - 1]
                clip.transitions['in'] = {
                    'type': transition_type.value,
                    'duration': 1.0
                }
                
            timeline.video_clips.append(clip)
            current_time += duration
            
        timeline.duration = current_time
        return timeline