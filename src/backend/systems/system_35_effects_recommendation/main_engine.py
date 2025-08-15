"""
System 35: Effects Recommendation Engine
Scene-based effect suggestions, trend-aware recommendations, and performance impact analysis
"""

import os
import sys
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import json
import traceback
from pathlib import Path
import time
from dataclasses import dataclass
from enum import Enum
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

# Import or define BaseEngine
try:
    from src.backend.core.base_engine import BaseEngine
except ImportError:
    # Fallback to direct BaseEngine definition
    import logging
    class BaseEngine:
        """Base engine class for AI systems."""
        def __init__(self, name: str, system_id: int, version: str, capabilities: list):
            self.name = name
            self.system_id = system_id
            self.version = version
            self.capabilities = capabilities
            self.logger = logging.getLogger(self.__class__.__name__)

class EffectCategory(Enum):
    """Categories of video effects"""
    TRANSITION = "transition"
    COLOR_GRADE = "color_grade"
    MOTION = "motion"
    OVERLAY = "overlay"
    AUDIO_VISUAL = "audio_visual"
    TEXT_ANIMATION = "text_animation"
    FILTER = "filter"
    TIME_MANIPULATION = "time_manipulation"

class ContentMood(Enum):
    """Content mood categories"""
    ENERGETIC = "energetic"
    DRAMATIC = "dramatic"
    PEACEFUL = "peaceful"
    MYSTERIOUS = "mysterious"
    JOYFUL = "joyful"
    INTENSE = "intense"
    NOSTALGIC = "nostalgic"
    PROFESSIONAL = "professional"

@dataclass
class SceneAnalysis:
    """Scene analysis data"""
    start_time: float
    end_time: float
    dominant_colors: List[Tuple[int, int, int]]
    motion_intensity: float
    brightness: float
    contrast: float
    mood: ContentMood
    content_type: str
    face_detected: bool
    text_detected: bool

@dataclass
class EffectRecommendation:
    """Effect recommendation with metadata"""
    effect_name: str
    category: EffectCategory
    confidence: float
    parameters: Dict[str, Any]
    performance_impact: str  # low, medium, high
    trending_score: float
    compatibility_score: float
    scene_indices: List[int]
    rationale: str

class EffectsRecommendationEngine(BaseEngine):
    """
    Effects Recommendation Engine for Auriel AI
    
    Features:
    - Scene-based effect suggestions
    - Trend-aware recommendations
    - Mood-matching effects
    - Performance impact analysis
    - Platform-specific optimization
    - Effect compatibility checking
    """
    
    def __init__(self):
        super().__init__(
            name="Effects Recommendation Engine",
            system_id=35,
            version="1.0.0",
            capabilities=[
                "scene_analysis",
                "effect_matching",
                "trend_analysis",
                "mood_detection",
                "performance_optimization",
                "compatibility_checking"
            ]
        )
        
        # Initialize effect library
        self.effect_library = self._initialize_effect_library()
        
        # Trending effects (updated periodically in production)
        self.trending_effects = {
            "velocity_ramp": 0.95,
            "smooth_zoom": 0.90,
            "rgb_split": 0.85,
            "motion_blur_transition": 0.80,
            "neon_glow": 0.75,
            "vintage_film": 0.70,
            "parallax_2d": 0.65,
            "glitch_transition": 0.60
        }
        
        # Platform preferences
        self.platform_preferences = {
            "youtube": ["cinematic", "smooth_transitions", "color_grading"],
            "tiktok": ["quick_cuts", "trendy_filters", "motion_effects"],
            "instagram": ["aesthetic_filters", "smooth_zoom", "vintage"],
            "twitter": ["minimal", "text_overlays", "simple_transitions"],
            "linkedin": ["professional", "clean_transitions", "minimal_effects"]
        }
        
        # Performance impact ratings
        self.performance_impact = {
            "blur": "high",
            "color_correction": "low",
            "3d_transform": "high",
            "simple_transition": "low",
            "particle_effects": "high",
            "text_overlay": "low",
            "motion_tracking": "high",
            "filter": "medium"
        }
        
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Process video to recommend effects
        
        Args:
            video_path: Path to input video
            **kwargs: Additional parameters
                - platform: Target platform
                - content_style: Style preference
                - performance_limit: Performance constraint (low, medium, high)
                - include_trending: Include trending effects
        
        Returns:
            Dictionary containing effect recommendations and analysis
        """
        try:
            self.logger.info(f"Starting effects recommendation for: {video_path}")
            
            # Extract parameters
            platform = kwargs.get('platform', 'youtube')
            content_style = kwargs.get('content_style', 'auto')
            performance_limit = kwargs.get('performance_limit', 'medium')
            include_trending = kwargs.get('include_trending', True)
            
            # Validate video exists
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video not found: {video_path}")
            
            # Analyze video scenes
            scenes = self._analyze_video_scenes(video_path)
            
            # Detect overall mood and style
            overall_mood = self._detect_overall_mood(scenes)
            
            # Generate effect recommendations
            recommendations = self._generate_recommendations(
                scenes,
                overall_mood,
                platform,
                content_style,
                performance_limit,
                include_trending
            )
            
            # Create effect timeline
            timeline = self._create_effect_timeline(recommendations, scenes)
            
            # Generate effect presets
            presets = self._generate_effect_presets(recommendations, platform)
            
            # Calculate performance metrics
            performance_metrics = self._calculate_performance_metrics(recommendations)
            
            # Compile results
            result = {
                "status": "success",
                "recommendations": [self._recommendation_to_dict(r) for r in recommendations],
                "timeline": timeline,
                "presets": presets,
                "overall_mood": overall_mood.value,
                "scene_count": len(scenes),
                "platform_optimized": platform,
                "performance_metrics": performance_metrics,
                "trending_effects_included": include_trending,
                "compatibility_report": self._generate_compatibility_report(recommendations),
                "application_guide": self._generate_application_guide(recommendations),
                "processing_time": time.time(),
                "system_id": self.system_id
            }
            
            self.logger.info(f"Effects recommendation complete. Generated {len(recommendations)} recommendations")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in effects recommendation: {str(e)}")
            self.logger.error(traceback.format_exc())
            return self._create_error_response(str(e))
    
    def _initialize_effect_library(self) -> Dict[str, Dict[str, Any]]:
        """Initialize the effect library with metadata"""
        return {
            # Transitions
            "fade": {
                "category": EffectCategory.TRANSITION,
                "parameters": {"duration": 1.0, "curve": "linear"},
                "moods": [ContentMood.PEACEFUL, ContentMood.PROFESSIONAL],
                "performance": "low"
            },
            "cross_dissolve": {
                "category": EffectCategory.TRANSITION,
                "parameters": {"duration": 0.5, "overlap": 0.3},
                "moods": [ContentMood.PEACEFUL, ContentMood.NOSTALGIC],
                "performance": "low"
            },
            "whip_pan": {
                "category": EffectCategory.TRANSITION,
                "parameters": {"speed": 2.0, "direction": "horizontal"},
                "moods": [ContentMood.ENERGETIC, ContentMood.INTENSE],
                "performance": "medium"
            },
            "glitch": {
                "category": EffectCategory.TRANSITION,
                "parameters": {"intensity": 0.7, "duration": 0.3},
                "moods": [ContentMood.INTENSE, ContentMood.MYSTERIOUS],
                "performance": "medium"
            },
            
            # Color Grades
            "cinematic": {
                "category": EffectCategory.COLOR_GRADE,
                "parameters": {"contrast": 1.2, "saturation": 0.9, "tint": "teal_orange"},
                "moods": [ContentMood.DRAMATIC, ContentMood.PROFESSIONAL],
                "performance": "low"
            },
            "vintage": {
                "category": EffectCategory.COLOR_GRADE,
                "parameters": {"warmth": 1.3, "grain": 0.2, "vignette": 0.3},
                "moods": [ContentMood.NOSTALGIC, ContentMood.PEACEFUL],
                "performance": "low"
            },
            "neon": {
                "category": EffectCategory.COLOR_GRADE,
                "parameters": {"saturation": 1.5, "glow": 0.4, "contrast": 1.3},
                "moods": [ContentMood.ENERGETIC, ContentMood.INTENSE],
                "performance": "medium"
            },
            
            # Motion Effects
            "slow_motion": {
                "category": EffectCategory.TIME_MANIPULATION,
                "parameters": {"speed": 0.5, "interpolation": "optical_flow"},
                "moods": [ContentMood.DRAMATIC, ContentMood.INTENSE],
                "performance": "high"
            },
            "speed_ramp": {
                "category": EffectCategory.TIME_MANIPULATION,
                "parameters": {"start_speed": 1.0, "end_speed": 2.0, "curve": "ease_in_out"},
                "moods": [ContentMood.ENERGETIC, ContentMood.INTENSE],
                "performance": "medium"
            },
            "motion_blur": {
                "category": EffectCategory.MOTION,
                "parameters": {"intensity": 0.5, "direction": "radial"},
                "moods": [ContentMood.ENERGETIC, ContentMood.MYSTERIOUS],
                "performance": "high"
            },
            
            # Overlays
            "text_lower_third": {
                "category": EffectCategory.OVERLAY,
                "parameters": {"position": "lower", "animation": "slide_in"},
                "moods": [ContentMood.PROFESSIONAL, ContentMood.PEACEFUL],
                "performance": "low"
            },
            "particle_system": {
                "category": EffectCategory.OVERLAY,
                "parameters": {"type": "sparkles", "density": 0.3},
                "moods": [ContentMood.JOYFUL, ContentMood.ENERGETIC],
                "performance": "high"
            },
            "light_leak": {
                "category": EffectCategory.OVERLAY,
                "parameters": {"intensity": 0.4, "color": "warm"},
                "moods": [ContentMood.NOSTALGIC, ContentMood.JOYFUL],
                "performance": "low"
            }
        }
    
    def _analyze_video_scenes(self, video_path: str) -> List[SceneAnalysis]:
        """Analyze video scenes for effect matching"""
        scenes = []
        cap = cv2.VideoCapture(video_path)
        
        try:
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Sample frames for analysis
            sample_interval = max(1, total_frames // 30)  # Analyze ~30 points
            
            current_scene = None
            prev_frame = None
            
            for frame_idx in range(0, total_frames, sample_interval):
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret, frame = cap.read()
                
                if not ret:
                    continue
                
                # Detect scene change
                if prev_frame is not None:
                    if self._is_scene_change(prev_frame, frame):
                        if current_scene:
                            scenes.append(current_scene)
                        current_scene = None
                
                # Create or update scene analysis
                if current_scene is None:
                    current_scene = self._create_scene_analysis(
                        frame, 
                        frame_idx / fps if fps > 0 else 0
                    )
                else:
                    current_scene.end_time = frame_idx / fps if fps > 0 else 0
                    # Update analysis with additional frame data
                    self._update_scene_analysis(current_scene, frame)
                
                prev_frame = frame
            
            # Add final scene
            if current_scene:
                scenes.append(current_scene)
                
        finally:
            cap.release()
        
        return scenes
    
    def _is_scene_change(self, frame1: np.ndarray, frame2: np.ndarray) -> bool:
        """Detect if there's a scene change between frames"""
        # Calculate histogram difference
        hist1 = cv2.calcHist([frame1], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        hist2 = cv2.calcHist([frame2], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        
        hist1 = cv2.normalize(hist1, hist1).flatten()
        hist2 = cv2.normalize(hist2, hist2).flatten()
        
        correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
        
        return correlation < 0.7  # Scene change threshold
    
    def _create_scene_analysis(self, frame: np.ndarray, timestamp: float) -> SceneAnalysis:
        """Create scene analysis from frame"""
        # Extract dominant colors
        dominant_colors = self._extract_dominant_colors(frame)
        
        # Calculate metrics
        brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        contrast = np.std(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        
        # Detect motion (simplified - would use optical flow in production)
        motion_intensity = self._estimate_motion_intensity(frame)
        
        # Detect faces (simplified)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        
        # Determine mood
        mood = self._determine_mood(brightness, contrast, dominant_colors, motion_intensity)
        
        # Determine content type
        content_type = self._determine_content_type(frame, len(faces) > 0)
        
        return SceneAnalysis(
            start_time=timestamp,
            end_time=timestamp,
            dominant_colors=dominant_colors,
            motion_intensity=motion_intensity,
            brightness=brightness / 255,
            contrast=contrast / 128,
            mood=mood,
            content_type=content_type,
            face_detected=len(faces) > 0,
            text_detected=False  # Simplified - would use OCR in production
        )
    
    def _update_scene_analysis(self, scene: SceneAnalysis, frame: np.ndarray):
        """Update scene analysis with additional frame data"""
        # Update motion intensity (rolling average)
        new_motion = self._estimate_motion_intensity(frame)
        scene.motion_intensity = (scene.motion_intensity + new_motion) / 2
        
        # Update brightness and contrast
        brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)) / 255
        contrast = np.std(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)) / 128
        
        scene.brightness = (scene.brightness + brightness) / 2
        scene.contrast = (scene.contrast + contrast) / 2
    
    def _extract_dominant_colors(self, frame: np.ndarray, n_colors: int = 3) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from frame"""
        # Resize for faster processing
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        # Use KMeans to find dominant colors
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        colors = kmeans.cluster_centers_.astype(int)
        return [tuple(color) for color in colors]
    
    def _estimate_motion_intensity(self, frame: np.ndarray) -> float:
        """Estimate motion intensity in frame"""
        # Simplified motion estimation using edge detection variance
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        motion_intensity = np.sum(edges) / (edges.shape[0] * edges.shape[1] * 255)
        return motion_intensity
    
    def _determine_mood(
        self, 
        brightness: float, 
        contrast: float, 
        colors: List[Tuple[int, int, int]], 
        motion: float
    ) -> ContentMood:
        """Determine mood based on visual characteristics"""
        # Simplified mood detection logic
        if motion > 0.3:
            if brightness > 150:
                return ContentMood.ENERGETIC
            else:
                return ContentMood.INTENSE
        elif contrast > 80:
            return ContentMood.DRAMATIC
        elif brightness < 100:
            return ContentMood.MYSTERIOUS
        elif brightness > 180:
            return ContentMood.JOYFUL
        else:
            # Check color warmth
            avg_color = np.mean(colors, axis=0)
            if avg_color[2] > avg_color[0]:  # More red than blue
                return ContentMood.NOSTALGIC
            else:
                return ContentMood.PEACEFUL
    
    def _determine_content_type(self, frame: np.ndarray, has_faces: bool) -> str:
        """Determine content type from frame"""
        if has_faces:
            return "people"
        
        # Simplified content detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges) / (edges.shape[0] * edges.shape[1] * 255)
        
        if edge_density < 0.1:
            return "landscape"
        elif edge_density > 0.3:
            return "action"
        else:
            return "general"
    
    def _detect_overall_mood(self, scenes: List[SceneAnalysis]) -> ContentMood:
        """Detect overall mood from all scenes"""
        if not scenes:
            return ContentMood.PEACEFUL
        
        # Count mood occurrences
        mood_counts = {}
        for scene in scenes:
            mood_counts[scene.mood] = mood_counts.get(scene.mood, 0) + 1
        
        # Return most common mood
        return max(mood_counts, key=mood_counts.get)
    
    def _generate_recommendations(
        self,
        scenes: List[SceneAnalysis],
        overall_mood: ContentMood,
        platform: str,
        content_style: str,
        performance_limit: str,
        include_trending: bool
    ) -> List[EffectRecommendation]:
        """Generate effect recommendations based on analysis"""
        recommendations = []
        
        # Get platform preferences
        platform_prefs = self.platform_preferences.get(platform, [])
        
        # Generate recommendations for each scene
        for i, scene in enumerate(scenes):
            scene_recommendations = self._recommend_for_scene(
                scene, 
                i, 
                overall_mood,
                platform_prefs,
                performance_limit
            )
            recommendations.extend(scene_recommendations)
        
        # Add trending effects if requested
        if include_trending:
            trending_recommendations = self._add_trending_effects(
                scenes,
                overall_mood,
                performance_limit
            )
            recommendations.extend(trending_recommendations)
        
        # Filter by performance limit
        recommendations = self._filter_by_performance(recommendations, performance_limit)
        
        # Sort by confidence and compatibility
        recommendations.sort(key=lambda x: x.confidence * x.compatibility_score, reverse=True)
        
        return recommendations[:10]  # Return top 10 recommendations
    
    def _recommend_for_scene(
        self,
        scene: SceneAnalysis,
        scene_index: int,
        overall_mood: ContentMood,
        platform_prefs: List[str],
        performance_limit: str
    ) -> List[EffectRecommendation]:
        """Generate recommendations for a specific scene"""
        recommendations = []
        
        # Recommend based on scene characteristics
        for effect_name, effect_data in self.effect_library.items():
            # Check mood compatibility
            if scene.mood in effect_data.get("moods", []) or overall_mood in effect_data.get("moods", []):
                # Check performance compatibility
                if self._is_performance_compatible(effect_data["performance"], performance_limit):
                    # Calculate confidence
                    confidence = self._calculate_confidence(scene, effect_data, platform_prefs)
                    
                    if confidence > 0.5:
                        recommendation = EffectRecommendation(
                            effect_name=effect_name,
                            category=effect_data["category"],
                            confidence=confidence,
                            parameters=effect_data["parameters"].copy(),
                            performance_impact=effect_data["performance"],
                            trending_score=self.trending_effects.get(effect_name, 0.0),
                            compatibility_score=self._calculate_compatibility(scene, effect_data),
                            scene_indices=[scene_index],
                            rationale=self._generate_rationale(scene, effect_name, effect_data)
                        )
                        recommendations.append(recommendation)
        
        return recommendations
    
    def _add_trending_effects(
        self,
        scenes: List[SceneAnalysis],
        overall_mood: ContentMood,
        performance_limit: str
    ) -> List[EffectRecommendation]:
        """Add trending effects to recommendations"""
        recommendations = []
        
        for effect_name, trending_score in self.trending_effects.items():
            if trending_score > 0.7:  # Only highly trending effects
                # Create recommendation if compatible
                if effect_name in self.effect_library:
                    effect_data = self.effect_library[effect_name]
                    
                    if self._is_performance_compatible(effect_data["performance"], performance_limit):
                        # Find compatible scenes
                        compatible_scenes = []
                        for i, scene in enumerate(scenes):
                            if scene.mood in effect_data.get("moods", []) or overall_mood in effect_data.get("moods", []):
                                compatible_scenes.append(i)
                        
                        if compatible_scenes:
                            recommendation = EffectRecommendation(
                                effect_name=effect_name,
                                category=effect_data["category"],
                                confidence=0.7,  # Base confidence for trending
                                parameters=effect_data["parameters"].copy(),
                                performance_impact=effect_data["performance"],
                                trending_score=trending_score,
                                compatibility_score=0.8,
                                scene_indices=compatible_scenes[:3],  # Apply to first 3 compatible scenes
                                rationale=f"Trending effect with {trending_score*100:.0f}% popularity"
                            )
                            recommendations.append(recommendation)
        
        return recommendations
    
    def _is_performance_compatible(self, effect_performance: str, limit: str) -> bool:
        """Check if effect performance is within limit"""
        performance_levels = {"low": 1, "medium": 2, "high": 3}
        effect_level = performance_levels.get(effect_performance, 3)
        limit_level = performance_levels.get(limit, 2)
        return effect_level <= limit_level
    
    def _filter_by_performance(
        self, 
        recommendations: List[EffectRecommendation], 
        performance_limit: str
    ) -> List[EffectRecommendation]:
        """Filter recommendations by performance limit"""
        return [
            r for r in recommendations 
            if self._is_performance_compatible(r.performance_impact, performance_limit)
        ]
    
    def _calculate_confidence(
        self, 
        scene: SceneAnalysis, 
        effect_data: Dict[str, Any], 
        platform_prefs: List[str]
    ) -> float:
        """Calculate confidence score for effect recommendation"""
        confidence = 0.5  # Base confidence
        
        # Mood match
        if scene.mood in effect_data.get("moods", []):
            confidence += 0.2
        
        # Platform preference match
        effect_keywords = effect_data.get("keywords", [effect_data["category"].value])
        for keyword in effect_keywords:
            if any(pref in keyword for pref in platform_prefs):
                confidence += 0.15
                break
        
        # Scene characteristics match
        if effect_data["category"] == EffectCategory.TRANSITION and scene.motion_intensity > 0.3:
            confidence += 0.1
        elif effect_data["category"] == EffectCategory.COLOR_GRADE and scene.contrast > 0.5:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_compatibility(self, scene: SceneAnalysis, effect_data: Dict[str, Any]) -> float:
        """Calculate compatibility score between scene and effect"""
        compatibility = 0.5
        
        # Check content type compatibility
        if scene.face_detected and effect_data["category"] != EffectCategory.OVERLAY:
            compatibility += 0.2
        
        # Check brightness compatibility
        if scene.brightness > 0.7 and "dark" not in effect_data.get("keywords", []):
            compatibility += 0.15
        elif scene.brightness < 0.3 and "bright" not in effect_data.get("keywords", []):
            compatibility += 0.15
        
        # Check motion compatibility
        if scene.motion_intensity > 0.5 and effect_data["category"] in [EffectCategory.MOTION, EffectCategory.TIME_MANIPULATION]:
            compatibility += 0.15
        
        return min(1.0, compatibility)
    
    def _generate_rationale(self, scene: SceneAnalysis, effect_name: str, effect_data: Dict[str, Any]) -> str:
        """Generate rationale for effect recommendation"""
        rationales = []
        
        if scene.mood in effect_data.get("moods", []):
            rationales.append(f"Matches {scene.mood.value} mood")
        
        if scene.face_detected and effect_data["category"] != EffectCategory.OVERLAY:
            rationales.append("Enhances people-focused content")
        
        if scene.motion_intensity > 0.5:
            rationales.append("Complements high motion content")
        
        if not rationales:
            rationales.append(f"Suitable for {scene.content_type} content")
        
        return "; ".join(rationales)
    
    def _create_effect_timeline(
        self, 
        recommendations: List[EffectRecommendation], 
        scenes: List[SceneAnalysis]
    ) -> List[Dict[str, Any]]:
        """Create timeline of when to apply effects"""
        timeline = []
        
        for rec in recommendations:
            for scene_idx in rec.scene_indices:
                if scene_idx < len(scenes):
                    scene = scenes[scene_idx]
                    timeline_entry = {
                        "effect": rec.effect_name,
                        "start_time": scene.start_time,
                        "end_time": scene.end_time,
                        "parameters": rec.parameters,
                        "category": rec.category.value
                    }
                    timeline.append(timeline_entry)
        
        # Sort by start time
        timeline.sort(key=lambda x: x["start_time"])
        
        return timeline
    
    def _generate_effect_presets(
        self, 
        recommendations: List[EffectRecommendation], 
        platform: str
    ) -> List[Dict[str, Any]]:
        """Generate effect presets for easy application"""
        presets = []
        
        # Group effects by category
        categories = {}
        for rec in recommendations:
            if rec.category not in categories:
                categories[rec.category] = []
            categories[rec.category].append(rec)
        
        # Create presets
        for category, recs in categories.items():
            preset = {
                "name": f"{platform}_{category.value}_preset",
                "category": category.value,
                "effects": [
                    {
                        "name": rec.effect_name,
                        "parameters": rec.parameters,
                        "confidence": rec.confidence
                    }
                    for rec in recs[:3]  # Top 3 per category
                ],
                "platform_optimized": platform
            }
            presets.append(preset)
        
        return presets
    
    def _calculate_performance_metrics(
        self, 
        recommendations: List[EffectRecommendation]
    ) -> Dict[str, Any]:
        """Calculate overall performance metrics"""
        if not recommendations:
            return {"total_impact": "low", "estimated_render_time": 1.0}
        
        # Count performance impacts
        impact_counts = {"low": 0, "medium": 0, "high": 0}
        for rec in recommendations:
            impact_counts[rec.performance_impact] += 1
        
        # Calculate total impact
        total_score = (
            impact_counts["low"] * 1 + 
            impact_counts["medium"] * 2 + 
            impact_counts["high"] * 3
        )
        avg_score = total_score / len(recommendations)
        
        if avg_score < 1.5:
            total_impact = "low"
        elif avg_score < 2.5:
            total_impact = "medium"
        else:
            total_impact = "high"
        
        # Estimate render time multiplier
        render_multiplier = 1.0 + (avg_score - 1) * 0.5
        
        return {
            "total_impact": total_impact,
            "estimated_render_time_multiplier": render_multiplier,
            "effect_counts": impact_counts,
            "optimization_suggestions": self._generate_optimization_suggestions(impact_counts)
        }
    
    def _generate_optimization_suggestions(self, impact_counts: Dict[str, int]) -> List[str]:
        """Generate performance optimization suggestions"""
        suggestions = []
        
        if impact_counts["high"] > 2:
            suggestions.append("Consider reducing high-impact effects for faster rendering")
        
        if impact_counts["high"] > impact_counts["low"]:
            suggestions.append("Balance high-impact effects with simpler alternatives")
        
        if sum(impact_counts.values()) > 10:
            suggestions.append("Large number of effects may impact playback performance")
        
        return suggestions
    
    def _generate_compatibility_report(
        self, 
        recommendations: List[EffectRecommendation]
    ) -> Dict[str, Any]:
        """Generate compatibility report for recommendations"""
        # Check for conflicting effects
        conflicts = []
        for i, rec1 in enumerate(recommendations):
            for rec2 in recommendations[i+1:]:
                if self._effects_conflict(rec1, rec2):
                    conflicts.append({
                        "effect1": rec1.effect_name,
                        "effect2": rec2.effect_name,
                        "reason": "May cause visual conflicts when applied together"
                    })
        
        return {
            "compatible": len(conflicts) == 0,
            "conflicts": conflicts,
            "suggestions": self._generate_compatibility_suggestions(conflicts)
        }
    
    def _effects_conflict(self, effect1: EffectRecommendation, effect2: EffectRecommendation) -> bool:
        """Check if two effects conflict"""
        # Simplified conflict detection
        if effect1.category == effect2.category and effect1.category == EffectCategory.COLOR_GRADE:
            return True  # Multiple color grades conflict
        
        if effect1.category == EffectCategory.TIME_MANIPULATION and effect2.category == EffectCategory.TIME_MANIPULATION:
            return True  # Multiple time manipulations conflict
        
        return False
    
    def _generate_compatibility_suggestions(self, conflicts: List[Dict[str, Any]]) -> List[str]:
        """Generate suggestions for resolving conflicts"""
        suggestions = []
        
        if conflicts:
            suggestions.append("Consider applying conflicting effects to different scenes")
            suggestions.append("Use effect layering carefully to avoid visual confusion")
        
        return suggestions
    
    def _generate_application_guide(
        self, 
        recommendations: List[EffectRecommendation]
    ) -> Dict[str, Any]:
        """Generate guide for applying effects"""
        return {
            "order_of_application": self._determine_application_order(recommendations),
            "best_practices": [
                "Apply color grading before other visual effects",
                "Add transitions between scene changes",
                "Use motion effects sparingly for emphasis",
                "Test playback performance after applying effects",
                "Export at appropriate quality for target platform"
            ],
            "keyboard_shortcuts": {
                "apply_effect": "Ctrl+E",
                "preview": "Space",
                "render": "Ctrl+R",
                "undo": "Ctrl+Z"
            }
        }
    
    def _determine_application_order(
        self, 
        recommendations: List[EffectRecommendation]
    ) -> List[str]:
        """Determine optimal order for applying effects"""
        # Group by category with proper ordering
        order_priority = {
            EffectCategory.COLOR_GRADE: 1,
            EffectCategory.TIME_MANIPULATION: 2,
            EffectCategory.MOTION: 3,
            EffectCategory.FILTER: 4,
            EffectCategory.TRANSITION: 5,
            EffectCategory.OVERLAY: 6,
            EffectCategory.TEXT_ANIMATION: 7,
            EffectCategory.AUDIO_VISUAL: 8
        }
        
        sorted_recs = sorted(
            recommendations, 
            key=lambda x: order_priority.get(x.category, 99)
        )
        
        return [rec.effect_name for rec in sorted_recs]
    
    def _recommendation_to_dict(self, rec: EffectRecommendation) -> Dict[str, Any]:
        """Convert recommendation to dictionary"""
        return {
            "effect_name": rec.effect_name,
            "category": rec.category.value,
            "confidence": rec.confidence,
            "parameters": rec.parameters,
            "performance_impact": rec.performance_impact,
            "trending_score": rec.trending_score,
            "compatibility_score": rec.compatibility_score,
            "scene_indices": rec.scene_indices,
            "rationale": rec.rationale
        }
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "status": "error",
            "error": error_message,
            "recommendations": [],
            "system_id": self.system_id,
            "timestamp": time.time()
        }

# Auto-registration with base class
engine = EffectsRecommendationEngine()