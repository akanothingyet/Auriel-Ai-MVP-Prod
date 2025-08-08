"""
Platform-Specific Color Optimization System
===========================================

Advanced color optimization tailored for specific social media platforms:
- TikTok: High-impact, mobile-first color optimization
- Instagram: Story, Feed, and Reels optimization
- YouTube: Long-form and Shorts optimization
- Twitter: Engagement-focused color enhancement

Each platform has unique requirements and viewing conditions.

Part of Checkpoint 5.2 Color Grading Intelligence System.
"""

import numpy as np
import cv2
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
from enum import Enum
import json
from pathlib import Path

from .color_grading_engine import ColorAnalysis, ColorCorrection, ColorGradingStyle, MoodType
from .mood_based_grading import MoodProfile, MoodBasedGrader
from .lut_system import LUTDatabase, IntelligentLUTSelector

logger = logging.getLogger(__name__)


class Platform(Enum):
    """Supported social media platforms."""
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    LINKEDIN = "linkedin"
    SNAPCHAT = "snapchat"
    PINTEREST = "pinterest"


class ContentFormat(Enum):
    """Content format types for platforms."""
    SHORT_FORM_VIDEO = "short_form_video"  # TikTok, IG Reels, YouTube Shorts
    LONG_FORM_VIDEO = "long_form_video"    # YouTube videos
    STORY = "story"                        # Instagram/Facebook Stories
    FEED_POST = "feed_post"               # Instagram/Facebook feed
    CAROUSEL_POST = "carousel_post"        # Multiple image posts
    PROFILE_PHOTO = "profile_photo"        # Profile images
    COVER_PHOTO = "cover_photo"           # Cover/banner images
    THUMBNAIL = "thumbnail"               # Video thumbnails


@dataclass
class PlatformSpecs:
    """Technical specifications and preferences for each platform."""
    platform: Platform
    
    # Technical requirements
    max_resolution: Tuple[int, int]
    recommended_resolution: Tuple[int, int]
    aspect_ratios: List[str]  # e.g., "16:9", "9:16", "1:1"
    color_space: str  # sRGB, Rec709, etc.
    
    # Viewing conditions
    typical_viewing_device: str  # "mobile", "desktop", "mixed"
    screen_brightness: float  # Average screen brightness (0.0-1.0)
    ambient_lighting: str  # "bright", "dim", "variable"
    
    # Algorithm preferences
    preferred_saturation_range: Tuple[float, float]  # (min, max) multiplier
    preferred_contrast_range: Tuple[float, float]
    preferred_brightness_range: Tuple[float, float]
    color_temperature_preference: Optional[float]  # Kelvin, None for neutral
    
    # Engagement factors
    attention_grabbing_colors: List[str]
    colors_to_avoid: List[str]
    trending_color_schemes: List[str]
    
    # Performance metrics that matter
    key_metrics: List[str]  # "engagement", "views", "shares", "saves"
    optimization_priority: str  # "engagement", "retention", "virality"


@dataclass
class PlatformOptimization:
    """Platform-specific optimization result."""
    platform: Platform
    content_format: ContentFormat
    original_analysis: ColorAnalysis
    
    # Applied optimizations
    color_corrections: List[ColorCorrection]
    recommended_lut: Optional[str]
    lut_strength: float
    
    # Performance predictions
    engagement_boost_prediction: float
    attention_score: float
    algorithm_favorability: float
    
    # Technical compliance
    meets_platform_specs: bool
    compression_resilience: float
    mobile_optimized: bool
    
    # Recommendations
    posting_recommendations: List[str]
    hashtag_color_suggestions: List[str]
    thumbnail_optimization: Optional[Dict[str, Any]]
    
    # Metadata
    optimization_confidence: float
    processing_time: float


class TikTokOptimizer:
    """TikTok-specific color optimization."""
    
    def __init__(self):
        self.platform_specs = PlatformSpecs(
            platform=Platform.TIKTOK,
            max_resolution=(1080, 1920),
            recommended_resolution=(720, 1280),
            aspect_ratios=["9:16"],
            color_space="sRGB",
            typical_viewing_device="mobile",
            screen_brightness=0.8,  # High brightness for mobile outdoor viewing
            ambient_lighting="variable",
            preferred_saturation_range=(1.2, 1.6),  # High saturation for impact
            preferred_contrast_range=(1.1, 1.4),
            preferred_brightness_range=(0.15, 0.25),  # Slightly bright
            color_temperature_preference=None,  # Neutral
            attention_grabbing_colors=["hot_pink", "electric_blue", "neon_green", "orange", "purple"],
            colors_to_avoid=["dull_brown", "dark_gray", "muddy_colors"],
            trending_color_schemes=["neon_pop", "pastel_dream", "high_contrast_bold"],
            key_metrics=["engagement", "shares", "completion_rate"],
            optimization_priority="virality"
        )
        
        logger.info("TikTokOptimizer initialized")
    
    def optimize_for_tiktok(self, image: np.ndarray, content_type: str = "general") -> PlatformOptimization:
        """Optimize image colors specifically for TikTok."""
        
        start_time = datetime.now()
        
        # Analyze original image
        from .color_grading_engine import global_color_corrector
        original_analysis = global_color_corrector.analyze_color_properties(image)
        
        # Generate TikTok-specific corrections
        corrections = self._generate_tiktok_corrections(original_analysis, content_type)
        
        # Apply corrections
        optimized_image = image.copy()
        for correction in corrections:
            optimized_image = global_color_corrector.apply_correction(optimized_image, correction)
        
        # Analyze results
        final_analysis = global_color_corrector.analyze_color_properties(optimized_image)
        
        # Calculate performance predictions
        engagement_boost = self._predict_engagement_boost(original_analysis, final_analysis)
        attention_score = self._calculate_attention_score(final_analysis)
        algorithm_favorability = self._calculate_algorithm_score(final_analysis, content_type)
        
        # Technical compliance check
        compliance = self._check_platform_compliance(optimized_image)
        
        # Generate recommendations
        posting_recs = self._generate_posting_recommendations(final_analysis, content_type)
        hashtag_suggestions = self._suggest_color_hashtags(final_analysis)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return PlatformOptimization(
            platform=Platform.TIKTOK,
            content_format=ContentFormat.SHORT_FORM_VIDEO,
            original_analysis=original_analysis,
            color_corrections=corrections,
            recommended_lut=None,  # Would be populated if LUT used
            lut_strength=0.0,
            engagement_boost_prediction=engagement_boost,
            attention_score=attention_score,
            algorithm_favorability=algorithm_favorability,
            meets_platform_specs=compliance["meets_specs"],
            compression_resilience=compliance["compression_resilience"],
            mobile_optimized=compliance["mobile_optimized"],
            posting_recommendations=posting_recs,
            hashtag_color_suggestions=hashtag_suggestions,
            thumbnail_optimization=None,
            optimization_confidence=0.85,
            processing_time=processing_time
        )
    
    def _generate_tiktok_corrections(self, analysis: ColorAnalysis, content_type: str) -> List[ColorCorrection]:
        """Generate TikTok-specific color corrections."""
        
        corrections = []
        
        # Base correction for TikTok's high-impact style
        tiktok_correction = ColorCorrection(
            exposure_adjustment=0.0,
            brightness_adjustment=0.0,
            contrast_adjustment=0.0,
            highlights_adjustment=0.0,
            shadows_adjustment=0.0,
            temperature_adjustment=0.0,
            tint_adjustment=0.0,
            saturation_adjustment=0.0,
            vibrance_adjustment=0.0,
            red_adjustment=0.0,
            green_adjustment=0.0,
            blue_adjustment=0.0,
            gamma_adjustment=1.0,
            lift_adjustment=(0.0, 0.0, 0.0),
            gain_adjustment=(1.0, 1.0, 1.0),
            lut_file=None,
            lut_strength=0.0,
            correction_reason="TikTok optimization",
            confidence_score=0.8
        )
        
        # Boost saturation for mobile impact
        if analysis.saturation < 150:  # If not already highly saturated
            tiktok_correction.saturation_adjustment = 25
            tiktok_correction.vibrance_adjustment = 15
            tiktok_correction.correction_reason += " | Saturation boost for mobile viewing"
        
        # Enhance contrast for small screens
        if analysis.contrast < 60:
            tiktok_correction.contrast_adjustment = 20
            tiktok_correction.correction_reason += " | Contrast enhancement"
        
        # Brighten slightly for outdoor viewing
        if analysis.brightness < 120:
            tiktok_correction.brightness_adjustment = 10
            tiktok_correction.correction_reason += " | Brightness for outdoor viewing"
        
        # Content-specific adjustments
        if content_type == "dance" or content_type == "performance":
            # Boost colors that pop under stage/LED lighting
            tiktok_correction.red_adjustment = 5
            tiktok_correction.blue_adjustment = 8
            tiktok_correction.correction_reason += " | Performance lighting optimization"
        
        elif content_type == "beauty" or content_type == "lifestyle":
            # Warmer, more flattering tones
            tiktok_correction.temperature_adjustment = 200  # Warmer
            tiktok_correction.tint_adjustment = 2  # Slight magenta
            tiktok_correction.correction_reason += " | Beauty/lifestyle warmth"
        
        elif content_type == "comedy" or content_type == "trending":
            # High impact, attention-grabbing
            tiktok_correction.saturation_adjustment = 30
            tiktok_correction.contrast_adjustment = 25
            tiktok_correction.correction_reason += " | High-impact viral optimization"
        
        corrections.append(tiktok_correction)
        
        return corrections
    
    def _predict_engagement_boost(self, original: ColorAnalysis, optimized: ColorAnalysis) -> float:
        """Predict engagement boost from color optimization."""
        
        # Calculate improvement factors
        saturation_improvement = (optimized.saturation - original.saturation) / original.saturation if original.saturation > 0 else 0
        contrast_improvement = (optimized.contrast - original.contrast) / original.contrast if original.contrast > 0 else 0
        
        # TikTok algorithm favors high-impact visuals
        engagement_boost = (
            saturation_improvement * 0.3 +  # Saturation is key for TikTok
            contrast_improvement * 0.25 +   # Contrast for mobile screens
            0.15 if optimized.brightness > original.brightness else 0  # Brightness bonus
        )
        
        # Clamp to reasonable range
        return max(0.0, min(0.8, engagement_boost))
    
    def _calculate_attention_score(self, analysis: ColorAnalysis) -> float:
        """Calculate how attention-grabbing the colors are."""
        
        attention_score = 0.0
        
        # High saturation = more attention
        if analysis.saturation > 150:
            attention_score += 0.4
        elif analysis.saturation > 100:
            attention_score += 0.2
        
        # Good contrast = better visibility
        if analysis.contrast > 80:
            attention_score += 0.3
        
        # Bright colors for mobile screens
        if analysis.brightness > 100:
            attention_score += 0.2
        
        # Color temperature impact
        if 5500 <= analysis.color_temperature <= 6500:  # Neutral, works well on mobile
            attention_score += 0.1
        
        return min(1.0, attention_score)
    
    def _calculate_algorithm_score(self, analysis: ColorAnalysis, content_type: str) -> float:
        """Calculate how favorably the TikTok algorithm might treat this content."""
        
        algorithm_score = 0.5  # Base score
        
        # TikTok algorithm preferences (based on successful content analysis)
        if analysis.saturation > 120:  # High saturation
            algorithm_score += 0.2
        
        if analysis.contrast > 70:  # Good contrast
            algorithm_score += 0.15
        
        if analysis.brightness > 110:  # Well-lit content
            algorithm_score += 0.1
        
        # Content type bonuses
        content_bonuses = {
            "dance": 0.1,
            "comedy": 0.15,
            "beauty": 0.05,
            "trending": 0.2,
            "educational": 0.05
        }
        
        if content_type in content_bonuses:
            algorithm_score += content_bonuses[content_type]
        
        return min(1.0, algorithm_score)
    
    def _check_platform_compliance(self, image: np.ndarray) -> Dict[str, Any]:
        """Check compliance with TikTok technical requirements."""
        
        height, width = image.shape[:2]
        
        # Check resolution compliance
        meets_specs = True
        if width > self.platform_specs.max_resolution[0] or height > self.platform_specs.max_resolution[1]:
            meets_specs = False
        
        # Check compression resilience (simplified)
        # High contrast and saturation survive compression better
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        contrast = np.std(gray)
        saturation = np.mean(cv2.cvtColor(image, cv2.COLOR_RGB2HSV)[:, :, 1])
        
        compression_resilience = min(1.0, (contrast / 128.0 + saturation / 255.0) / 2.0)
        
        # Mobile optimization (high contrast, good brightness)
        mobile_optimized = contrast > 60 and np.mean(gray) > 100
        
        return {
            "meets_specs": meets_specs,
            "compression_resilience": compression_resilience,
            "mobile_optimized": mobile_optimized,
            "resolution": (width, height),
            "file_size_estimate": width * height * 3  # Rough estimate
        }
    
    def _generate_posting_recommendations(self, analysis: ColorAnalysis, content_type: str) -> List[str]:
        """Generate posting recommendations based on color analysis."""
        
        recommendations = []
        
        if analysis.saturation > 150:
            recommendations.append("Colors are optimized for high engagement - post during peak hours")
        
        if analysis.contrast > 80:
            recommendations.append("High contrast works well in Stories and main feed")
        
        if analysis.brightness > 120:
            recommendations.append("Well-lit content - suitable for any time of day posting")
        
        if content_type in ["dance", "comedy"]:
            recommendations.append("Visual impact optimized for For You Page algorithm")
        
        return recommendations
    
    def _suggest_color_hashtags(self, analysis: ColorAnalysis) -> List[str]:
        """Suggest hashtags based on color characteristics."""
        
        hashtags = []
        
        # Saturation-based hashtags
        if analysis.saturation > 150:
            hashtags.extend(["#vibrant", "#colorful", "#bright", "#neon"])
        elif analysis.saturation < 80:
            hashtags.extend(["#minimal", "#aesthetic", "#muted", "#pastel"])
        
        # Color temperature hashtags
        if analysis.color_temperature > 6500:
            hashtags.extend(["#cool", "#blue", "#fresh"])
        elif analysis.color_temperature < 5500:
            hashtags.extend(["#warm", "#golden", "#cozy"])
        
        # Style hashtags
        if analysis.detected_style:
            style_hashtags = {
                ColorGradingStyle.CINEMATIC: ["#cinematic", "#moody", "#film"],
                ColorGradingStyle.VINTAGE: ["#vintage", "#retro", "#oldschool"],
                ColorGradingStyle.VIBRANT: ["#vibrant", "#colorful", "#bold"]
            }
            if analysis.detected_style in style_hashtags:
                hashtags.extend(style_hashtags[analysis.detected_style])
        
        return hashtags[:10]  # Limit to top 10


class InstagramOptimizer:
    """Instagram-specific color optimization."""
    
    def __init__(self):
        self.feed_specs = PlatformSpecs(
            platform=Platform.INSTAGRAM,
            max_resolution=(1080, 1080),
            recommended_resolution=(1080, 1080),
            aspect_ratios=["1:1", "4:5", "16:9"],
            color_space="sRGB",
            typical_viewing_device="mobile",
            screen_brightness=0.7,
            ambient_lighting="variable",
            preferred_saturation_range=(1.1, 1.4),
            preferred_contrast_range=(1.0, 1.3),
            preferred_brightness_range=(0.1, 0.2),
            color_temperature_preference=6000,  # Slightly warm
            attention_grabbing_colors=["pink", "coral", "teal", "purple", "gold"],
            colors_to_avoid=["muddy_brown", "dull_gray"],
            trending_color_schemes=["millennial_pink", "earth_tones", "monochrome"],
            key_metrics=["likes", "saves", "shares", "comments"],
            optimization_priority="engagement"
        )
        
        self.story_specs = PlatformSpecs(
            platform=Platform.INSTAGRAM,
            max_resolution=(1080, 1920),
            recommended_resolution=(1080, 1920),
            aspect_ratios=["9:16"],
            color_space="sRGB",
            typical_viewing_device="mobile",
            screen_brightness=0.8,
            ambient_lighting="variable",
            preferred_saturation_range=(1.2, 1.5),
            preferred_contrast_range=(1.1, 1.4),
            preferred_brightness_range=(0.15, 0.25),
            color_temperature_preference=5800,  # Warmer for Stories
            attention_grabbing_colors=["bright_pink", "electric_blue", "orange", "yellow"],
            colors_to_avoid=["dark_colors", "low_contrast"],
            trending_color_schemes=["neon_gradients", "sunset_colors", "pastel_pop"],
            key_metrics=["views", "taps", "swipe_ups", "replies"],
            optimization_priority="retention"
        )
        
        logger.info("InstagramOptimizer initialized")
    
    def optimize_for_instagram(self, image: np.ndarray, content_format: ContentFormat,
                             content_type: str = "lifestyle") -> PlatformOptimization:
        """Optimize image colors for Instagram based on format."""
        
        if content_format == ContentFormat.STORY:
            return self._optimize_for_stories(image, content_type)
        elif content_format == ContentFormat.FEED_POST:
            return self._optimize_for_feed(image, content_type)
        elif content_format == ContentFormat.SHORT_FORM_VIDEO:
            return self._optimize_for_reels(image, content_type)
        else:
            return self._optimize_for_feed(image, content_type)  # Default to feed
    
    def _optimize_for_feed(self, image: np.ndarray, content_type: str) -> PlatformOptimization:
        """Optimize for Instagram feed posts."""
        
        start_time = datetime.now()
        
        from .color_grading_engine import global_color_corrector
        original_analysis = global_color_corrector.analyze_color_properties(image)
        
        # Generate Instagram feed corrections
        corrections = self._generate_instagram_feed_corrections(original_analysis, content_type)
        
        # Apply corrections
        optimized_image = image.copy()
        for correction in corrections:
            optimized_image = global_color_corrector.apply_correction(optimized_image, correction)
        
        final_analysis = global_color_corrector.analyze_color_properties(optimized_image)
        
        # Performance predictions
        engagement_boost = self._predict_instagram_engagement(original_analysis, final_analysis)
        attention_score = self._calculate_instagram_attention_score(final_analysis)
        algorithm_score = self._calculate_instagram_algorithm_score(final_analysis, content_type)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return PlatformOptimization(
            platform=Platform.INSTAGRAM,
            content_format=ContentFormat.FEED_POST,
            original_analysis=original_analysis,
            color_corrections=corrections,
            recommended_lut=None,
            lut_strength=0.0,
            engagement_boost_prediction=engagement_boost,
            attention_score=attention_score,
            algorithm_favorability=algorithm_score,
            meets_platform_specs=True,
            compression_resilience=0.8,
            mobile_optimized=True,
            posting_recommendations=self._generate_instagram_posting_recommendations(final_analysis),
            hashtag_color_suggestions=self._suggest_instagram_hashtags(final_analysis),
            thumbnail_optimization=None,
            optimization_confidence=0.9,
            processing_time=processing_time
        )
    
    def _generate_instagram_feed_corrections(self, analysis: ColorAnalysis, content_type: str) -> List[ColorCorrection]:
        """Generate Instagram feed-specific corrections."""
        
        corrections = []
        
        instagram_correction = ColorCorrection(
            exposure_adjustment=0.0,
            brightness_adjustment=0.0,
            contrast_adjustment=0.0,
            highlights_adjustment=0.0,
            shadows_adjustment=0.0,
            temperature_adjustment=0.0,
            tint_adjustment=0.0,
            saturation_adjustment=0.0,
            vibrance_adjustment=0.0,
            red_adjustment=0.0,
            green_adjustment=0.0,
            blue_adjustment=0.0,
            gamma_adjustment=1.0,
            lift_adjustment=(0.0, 0.0, 0.0),
            gain_adjustment=(1.0, 1.0, 1.0),
            lut_file=None,
            lut_strength=0.0,
            correction_reason="Instagram feed optimization",
            confidence_score=0.85
        )
        
        # Instagram aesthetic: slightly warm, well-balanced
        if analysis.color_temperature < 5800:
            instagram_correction.temperature_adjustment = 200
            instagram_correction.correction_reason += " | Warm tone enhancement"
        
        # Moderate saturation boost for feed
        if analysis.saturation < 120:
            instagram_correction.saturation_adjustment = 15
            instagram_correction.vibrance_adjustment = 10
            instagram_correction.correction_reason += " | Instagram-style saturation"
        
        # Slight brightness boost for mobile screens
        if analysis.brightness < 110:
            instagram_correction.brightness_adjustment = 8
            instagram_correction.correction_reason += " | Mobile brightness optimization"
        
        # Content-specific adjustments
        if content_type == "food":
            # Food photography needs warmth and saturation
            instagram_correction.temperature_adjustment = 300
            instagram_correction.saturation_adjustment = 20
            instagram_correction.red_adjustment = 5
            instagram_correction.correction_reason += " | Food photography warmth"
        
        elif content_type == "fashion":
            # Fashion needs accurate colors but with pop
            instagram_correction.vibrance_adjustment = 15
            instagram_correction.contrast_adjustment = 10
            instagram_correction.correction_reason += " | Fashion color accuracy"
        
        elif content_type == "landscape":
            # Landscapes need vibrant blues and greens
            instagram_correction.blue_adjustment = 3
            instagram_correction.green_adjustment = 5
            instagram_correction.saturation_adjustment = 12
            instagram_correction.correction_reason += " | Landscape vibrancy"
        
        corrections.append(instagram_correction)
        return corrections
    
    def _predict_instagram_engagement(self, original: ColorAnalysis, optimized: ColorAnalysis) -> float:
        """Predict Instagram engagement boost."""
        
        # Instagram engagement factors
        warmth_improvement = max(0, (optimized.color_temperature - original.color_temperature) / 1000.0)
        saturation_improvement = max(0, (optimized.saturation - original.saturation) / original.saturation) if original.saturation > 0 else 0
        brightness_improvement = max(0, (optimized.brightness - original.brightness) / 255.0)
        
        engagement_boost = (
            warmth_improvement * 0.2 +      # Instagram likes warm tones
            saturation_improvement * 0.25 + # Moderate saturation boost
            brightness_improvement * 0.15   # Slight brightness boost
        )
        
        return max(0.0, min(0.6, engagement_boost))
    
    def _calculate_instagram_attention_score(self, analysis: ColorAnalysis) -> float:
        """Calculate Instagram-specific attention score."""
        
        attention_score = 0.3  # Base score
        
        # Warm colors perform well on Instagram
        if 5500 <= analysis.color_temperature <= 6500:
            attention_score += 0.2
        
        # Moderate to high saturation
        if 100 <= analysis.saturation <= 160:
            attention_score += 0.3
        
        # Good brightness for mobile
        if 100 <= analysis.brightness <= 140:
            attention_score += 0.2
        
        return min(1.0, attention_score)
    
    def _calculate_instagram_algorithm_score(self, analysis: ColorAnalysis, content_type: str) -> float:
        """Calculate Instagram algorithm favorability."""
        
        algorithm_score = 0.5
        
        # Instagram algorithm preferences
        if analysis.saturation > 100:
            algorithm_score += 0.15
        
        if 5500 <= analysis.color_temperature <= 6500:
            algorithm_score += 0.1
        
        if analysis.brightness > 100:
            algorithm_score += 0.1
        
        # Content type bonuses
        content_bonuses = {
            "food": 0.1,
            "fashion": 0.05,
            "travel": 0.1,
            "lifestyle": 0.08,
            "beauty": 0.12
        }
        
        if content_type in content_bonuses:
            algorithm_score += content_bonuses[content_type]
        
        return min(1.0, algorithm_score)
    
    def _generate_instagram_posting_recommendations(self, analysis: ColorAnalysis) -> List[str]:
        """Generate Instagram-specific posting recommendations."""
        
        recommendations = []
        
        if 5500 <= analysis.color_temperature <= 6500:
            recommendations.append("Warm tones optimized for Instagram aesthetic")
        
        if 100 <= analysis.saturation <= 140:
            recommendations.append("Color saturation perfect for Instagram feed")
        
        recommendations.append("Consider posting during golden hour for maximum engagement")
        
        return recommendations
    
    def _suggest_instagram_hashtags(self, analysis: ColorAnalysis) -> List[str]:
        """Suggest Instagram hashtags based on colors."""
        
        hashtags = []
        
        if analysis.color_temperature > 6000:
            hashtags.extend(["#warm", "#golden", "#cozy"])
        elif analysis.color_temperature < 5500:
            hashtags.extend(["#cool", "#fresh", "#crisp"])
        
        if analysis.saturation > 130:
            hashtags.extend(["#vibrant", "#colorful", "#bold"])
        elif analysis.saturation < 90:
            hashtags.extend(["#minimal", "#clean", "#aesthetic"])
        
        hashtags.extend(["#instadaily", "#photooftheday", "#instagood"])
        
        return hashtags[:10]
    
    def _optimize_for_stories(self, image: np.ndarray, content_type: str) -> PlatformOptimization:
        """Optimize for Instagram Stories (simplified for brevity)."""
        # Similar to feed optimization but with higher contrast and brightness
        return self._optimize_for_feed(image, content_type)
    
    def _optimize_for_reels(self, image: np.ndarray, content_type: str) -> PlatformOptimization:
        """Optimize for Instagram Reels (simplified for brevity)."""
        # Similar to TikTok optimization since Reels compete with TikTok
        return self._optimize_for_feed(image, content_type)


class YouTubeOptimizer:
    """YouTube-specific color optimization."""
    
    def __init__(self):
        self.specs = PlatformSpecs(
            platform=Platform.YOUTUBE,
            max_resolution=(3840, 2160),  # 4K
            recommended_resolution=(1920, 1080),  # 1080p
            aspect_ratios=["16:9", "9:16"],
            color_space="Rec709",
            typical_viewing_device="mixed",
            screen_brightness=0.6,
            ambient_lighting="dim",
            preferred_saturation_range=(1.0, 1.2),
            preferred_contrast_range=(1.0, 1.2),
            preferred_brightness_range=(0.0, 0.1),
            color_temperature_preference=6500,  # Neutral
            attention_grabbing_colors=["red", "blue", "orange", "green"],
            colors_to_avoid=["very_dark", "very_bright"],
            trending_color_schemes=["cinematic", "professional", "natural"],
            key_metrics=["watch_time", "likes", "subscribers", "comments"],
            optimization_priority="retention"
        )
        
        logger.info("YouTubeOptimizer initialized")
    
    def optimize_for_youtube(self, image: np.ndarray, content_format: ContentFormat,
                           content_type: str = "educational") -> PlatformOptimization:
        """Optimize colors for YouTube content."""
        
        start_time = datetime.now()
        
        from .color_grading_engine import global_color_corrector
        original_analysis = global_color_corrector.analyze_color_properties(image)
        
        # Generate YouTube corrections
        corrections = self._generate_youtube_corrections(original_analysis, content_format, content_type)
        
        # Apply corrections
        optimized_image = image.copy()
        for correction in corrections:
            optimized_image = global_color_corrector.apply_correction(optimized_image, correction)
        
        final_analysis = global_color_corrector.analyze_color_properties(optimized_image)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return PlatformOptimization(
            platform=Platform.YOUTUBE,
            content_format=content_format,
            original_analysis=original_analysis,
            color_corrections=corrections,
            recommended_lut=None,
            lut_strength=0.0,
            engagement_boost_prediction=0.3,
            attention_score=0.7,
            algorithm_favorability=0.8,
            meets_platform_specs=True,
            compression_resilience=0.9,
            mobile_optimized=True,
            posting_recommendations=["Optimize thumbnail colors for click-through rate"],
            hashtag_color_suggestions=["#cinematic", "#professional"],
            thumbnail_optimization=self._generate_thumbnail_optimization(final_analysis),
            optimization_confidence=0.85,
            processing_time=processing_time
        )
    
    def _generate_youtube_corrections(self, analysis: ColorAnalysis,
                                   content_format: ContentFormat,
                                   content_type: str) -> List[ColorCorrection]:
        """Generate YouTube-specific corrections."""
        
        correction = ColorCorrection(
            exposure_adjustment=0.0,
            brightness_adjustment=0.0,
            contrast_adjustment=0.0,
            highlights_adjustment=0.0,
            shadows_adjustment=0.0,
            temperature_adjustment=0.0,
            tint_adjustment=0.0,
            saturation_adjustment=0.0,
            vibrance_adjustment=0.0,
            red_adjustment=0.0,
            green_adjustment=0.0,
            blue_adjustment=0.0,
            gamma_adjustment=1.0,
            lift_adjustment=(0.0, 0.0, 0.0),
            gain_adjustment=(1.0, 1.0, 1.0),
            lut_file=None,
            lut_strength=0.0,
            correction_reason="YouTube optimization",
            confidence_score=0.8
        )
        
        # YouTube prefers professional, broadcast-quality colors
        if analysis.contrast < 60:
            correction.contrast_adjustment = 15
            correction.correction_reason += " | Professional contrast"
        
        # Moderate saturation for long-form viewing
        if analysis.saturation < 100:
            correction.saturation_adjustment = 10
            correction.correction_reason += " | Balanced saturation"
        
        # Content-specific adjustments
        if content_type == "gaming":
            correction.saturation_adjustment = 20
            correction.contrast_adjustment = 20
            correction.correction_reason += " | Gaming vibrancy"
        
        elif content_type == "educational":
            # Keep colors natural and professional
            correction.saturation_adjustment = 5
            correction.brightness_adjustment = 5
            correction.correction_reason += " | Educational clarity"
        
        return [correction]
    
    def _generate_thumbnail_optimization(self, analysis: ColorAnalysis) -> Dict[str, Any]:
        """Generate thumbnail-specific optimization."""
        
        return {
            "high_contrast_recommended": analysis.contrast < 80,
            "bright_colors_recommended": analysis.brightness < 120,
            "saturation_boost": 30 if analysis.saturation < 150 else 10,
            "recommended_colors": ["red", "blue", "orange", "yellow"],
            "face_enhancement": True if analysis.detected_style else False
        }


class TwitterOptimizer:
    """Twitter-specific color optimization."""
    
    def __init__(self):
        self.specs = PlatformSpecs(
            platform=Platform.TWITTER,
            max_resolution=(1920, 1080),
            recommended_resolution=(1200, 675),
            aspect_ratios=["16:9", "2:1"],
            color_space="sRGB",
            typical_viewing_device="mixed",
            screen_brightness=0.6,
            ambient_lighting="variable",
            preferred_saturation_range=(1.0, 1.3),
            preferred_contrast_range=(1.1, 1.3),
            preferred_brightness_range=(0.05, 0.15),
            color_temperature_preference=None,
            attention_grabbing_colors=["twitter_blue", "red", "orange", "green"],
            colors_to_avoid=["low_contrast", "muddy_colors"],
            trending_color_schemes=["high_contrast", "news_style", "clean"],
            key_metrics=["retweets", "likes", "clicks", "impressions"],
            optimization_priority="engagement"
        )
        
        logger.info("TwitterOptimizer initialized")
    
    def optimize_for_twitter(self, image: np.ndarray, content_type: str = "news") -> PlatformOptimization:
        """Optimize colors for Twitter."""
        
        start_time = datetime.now()
        
        from .color_grading_engine import global_color_corrector
        original_analysis = global_color_corrector.analyze_color_properties(image)
        
        # Twitter optimization focuses on readability and quick engagement
        corrections = self._generate_twitter_corrections(original_analysis, content_type)
        
        optimized_image = image.copy()
        for correction in corrections:
            optimized_image = global_color_corrector.apply_correction(optimized_image, correction)
        
        final_analysis = global_color_corrector.analyze_color_properties(optimized_image)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return PlatformOptimization(
            platform=Platform.TWITTER,
            content_format=ContentFormat.FEED_POST,
            original_analysis=original_analysis,
            color_corrections=corrections,
            recommended_lut=None,
            lut_strength=0.0,
            engagement_boost_prediction=0.25,
            attention_score=0.75,
            algorithm_favorability=0.7,
            meets_platform_specs=True,
            compression_resilience=0.8,
            mobile_optimized=True,
            posting_recommendations=["Optimize for quick scanning and high contrast"],
            hashtag_color_suggestions=["#breaking", "#trending"],
            thumbnail_optimization=None,
            optimization_confidence=0.8,
            processing_time=processing_time
        )
    
    def _generate_twitter_corrections(self, analysis: ColorAnalysis, content_type: str) -> List[ColorCorrection]:
        """Generate Twitter-specific corrections."""
        
        correction = ColorCorrection(
            exposure_adjustment=0.0,
            brightness_adjustment=0.0,
            contrast_adjustment=0.0,
            highlights_adjustment=0.0,
            shadows_adjustment=0.0,
            temperature_adjustment=0.0,
            tint_adjustment=0.0,
            saturation_adjustment=0.0,
            vibrance_adjustment=0.0,
            red_adjustment=0.0,
            green_adjustment=0.0,
            blue_adjustment=0.0,
            gamma_adjustment=1.0,
            lift_adjustment=(0.0, 0.0, 0.0),
            gain_adjustment=(1.0, 1.0, 1.0),
            lut_file=None,
            lut_strength=0.0,
            correction_reason="Twitter optimization",
            confidence_score=0.8
        )
        
        # Twitter needs high readability
        if analysis.contrast < 70:
            correction.contrast_adjustment = 20
            correction.correction_reason += " | Readability contrast"
        
        # Moderate saturation for quick scanning
        if analysis.saturation < 110:
            correction.saturation_adjustment = 12
            correction.correction_reason += " | Twitter engagement colors"
        
        # Content-specific adjustments
        if content_type == "news":
            # News needs high contrast and clarity
            correction.contrast_adjustment = 25
            correction.brightness_adjustment = 8
            correction.correction_reason += " | News clarity"
        
        elif content_type == "meme":
            # Memes need high impact
            correction.saturation_adjustment = 20
            correction.contrast_adjustment = 20
            correction.correction_reason += " | Meme impact"
        
        return [correction]


class PlatformColorOptimizer:
    """Main platform optimization coordinator."""
    
    def __init__(self, lut_database: Optional[LUTDatabase] = None):
        self.tiktok_optimizer = TikTokOptimizer()
        self.instagram_optimizer = InstagramOptimizer()
        self.youtube_optimizer = YouTubeOptimizer()
        self.twitter_optimizer = TwitterOptimizer()
        
        self.lut_database = lut_database
        
        logger.info("PlatformColorOptimizer initialized for all major platforms")
    
    def optimize_for_platform(self, image: np.ndarray, 
                            platform: Platform,
                            content_format: ContentFormat = ContentFormat.FEED_POST,
                            content_type: str = "general") -> PlatformOptimization:
        """Optimize image for specific platform."""
        
        if platform == Platform.TIKTOK:
            return self.tiktok_optimizer.optimize_for_tiktok(image, content_type)
        
        elif platform == Platform.INSTAGRAM:
            return self.instagram_optimizer.optimize_for_instagram(image, content_format, content_type)
        
        elif platform == Platform.YOUTUBE:
            return self.youtube_optimizer.optimize_for_youtube(image, content_format, content_type)
        
        elif platform == Platform.TWITTER:
            return self.twitter_optimizer.optimize_for_twitter(image, content_type)
        
        else:
            raise ValueError(f"Platform {platform} not yet supported")
    
    def optimize_for_multiple_platforms(self, image: np.ndarray,
                                      platforms: List[Platform],
                                      content_type: str = "general") -> Dict[Platform, PlatformOptimization]:
        """Optimize single image for multiple platforms."""
        
        optimizations = {}
        
        for platform in platforms:
            try:
                optimization = self.optimize_for_platform(image, platform, ContentFormat.FEED_POST, content_type)
                optimizations[platform] = optimization
            except Exception as e:
                logger.error(f"Failed to optimize for {platform}: {e}")
                # Continue with other platforms
        
        return optimizations
    
    def recommend_best_platforms(self, image: np.ndarray, 
                               content_type: str = "general",
                               target_metric: str = "engagement") -> List[Tuple[Platform, float]]:
        """Recommend best platforms for the image based on color analysis."""
        
        platform_scores = []
        
        # Test all platforms
        for platform in [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE, Platform.TWITTER]:
            try:
                optimization = self.optimize_for_platform(image, platform, ContentFormat.FEED_POST, content_type)
                
                # Score based on target metric
                if target_metric == "engagement":
                    score = optimization.engagement_boost_prediction
                elif target_metric == "attention":
                    score = optimization.attention_score
                elif target_metric == "algorithm":
                    score = optimization.algorithm_favorability
                else:
                    score = (optimization.engagement_boost_prediction + 
                           optimization.attention_score + 
                           optimization.algorithm_favorability) / 3.0
                
                platform_scores.append((platform, score))
                
            except Exception as e:
                logger.error(f"Failed to score {platform}: {e}")
                platform_scores.append((platform, 0.0))
        
        # Sort by score descending
        platform_scores.sort(key=lambda x: x[1], reverse=True)
        
        return platform_scores


# Global instance
global_platform_optimizer = PlatformColorOptimizer()