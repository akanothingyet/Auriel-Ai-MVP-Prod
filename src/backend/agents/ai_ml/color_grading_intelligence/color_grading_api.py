"""
Color Grading Intelligence API System
====================================

Comprehensive API system for Phase 6 infrastructure integration:
- Professional color correction and analysis APIs
- Mood-based color grading APIs
- LUT management and application APIs
- Platform-specific optimization APIs
- Real-time processing endpoints
- Comprehensive error handling and monitoring

Part of Checkpoint 5.2 Color Grading Intelligence System.
"""

import asyncio
import numpy as np
import cv2
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import json
import base64
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time
import traceback

# Import all color grading components
from .color_grading_engine import (
    ColorAnalysis, ColorCorrection, ColorGradingStyle, MoodType,
    ProfessionalColorCorrector, global_color_corrector
)
from .mood_based_grading import (
    MoodProfile, MoodBasedGrader, MoodGradingResult, EmotionalIntent,
    global_mood_analyzer, global_mood_grader
)
from .lut_system import (
    LUTDatabase, IntelligentLUTSelector, LUTRecommendation, LUTCategory,
    global_lut_database, global_lut_selector
)
from .platform_optimizer import (
    Platform, ContentFormat, PlatformOptimization, PlatformColorOptimizer,
    global_platform_optimizer
)
from .consistency_matcher import (
    ConsistencyReport, ConsistencyLevel, global_consistency_matcher
)

logger = logging.getLogger(__name__)


@dataclass
class APIResponse:
    """Standard API response format."""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    processing_time: Optional[float] = None
    timestamp: str = None
    request_id: Optional[str] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


@dataclass
class ProcessingStats:
    """Processing statistics for monitoring."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    average_processing_time: float = 0.0
    last_request_time: Optional[datetime] = None
    error_rates_by_type: Dict[str, int] = None
    
    def __post_init__(self):
        if self.error_rates_by_type is None:
            self.error_rates_by_type = {}


class ColorGradingAPISystem:
    """Main API system for color grading intelligence."""
    
    def __init__(self):
        # Initialize all subsystems
        self.color_corrector = global_color_corrector
        self.mood_analyzer = global_mood_analyzer
        self.mood_grader = global_mood_grader
        self.lut_database = global_lut_database
        self.lut_selector = global_lut_selector
        self.platform_optimizer = global_platform_optimizer
        self.consistency_matcher = global_consistency_matcher
        
        # Performance monitoring
        self.processing_stats = ProcessingStats()
        self.active_requests = {}
        
        # Configuration
        self.max_concurrent_requests = 10
        self.max_image_size = (4096, 4096)
        self.supported_formats = ['jpg', 'jpeg', 'png', 'tiff', 'bmp']
        
        logger.info("ColorGradingAPISystem initialized with all subsystems")
    
    # Core Color Analysis APIs
    
    async def analyze_color_properties_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for comprehensive color analysis."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Validate and decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Perform color analysis
            analysis = self.color_corrector.analyze_color_properties(image)
            
            # Convert to serializable format
            analysis_dict = {
                'dominant_colors': [list(color) for color in analysis.dominant_colors],
                'color_histogram': analysis.color_histogram,
                'color_temperature': analysis.color_temperature,
                'color_balance': analysis.color_balance,
                'brightness': analysis.brightness,
                'contrast': analysis.contrast,
                'saturation': analysis.saturation,
                'exposure': analysis.exposure,
                'shadows': analysis.shadows,
                'highlights': analysis.highlights,
                'color_space': analysis.color_space.value,
                'gamut_coverage': analysis.gamut_coverage,
                'out_of_gamut_pixels': analysis.out_of_gamut_pixels,
                'detected_style': analysis.detected_style.value if analysis.detected_style else None,
                'mood_scores': {mood.value: score for mood, score in analysis.mood_scores.items()},
                'noise_level': analysis.noise_level,
                'sharpness': analysis.sharpness,
                'color_cast': analysis.color_cast,
                'white_balance_accuracy': analysis.white_balance_accuracy,
                'confidence_score': analysis.confidence_score
            }
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'color_analysis': analysis_dict,
                    'image_metadata': {
                        'width': image.shape[1],
                        'height': image.shape[0],
                        'channels': image.shape[2] if len(image.shape) > 2 else 1
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Color analysis failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="ANALYSIS_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="ANALYSIS_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def apply_color_correction_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for applying color corrections."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Parse correction parameters
            corrections = self._parse_correction_parameters(request_data.get('corrections', {}))
            
            # Apply corrections
            corrected_image = image.copy()
            for correction in corrections:
                corrected_image = self.color_corrector.apply_correction(corrected_image, correction)
            
            # Encode result
            encoded_image = self._encode_image_to_base64(corrected_image)
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'corrected_image': encoded_image,
                    'corrections_applied': [
                        {
                            'type': correction.correction_reason,
                            'confidence': correction.confidence_score
                        } for correction in corrections
                    ]
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Color correction failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="CORRECTION_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="CORRECTION_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def auto_color_correction_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for automatic color correction."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Analyze image
            analysis = self.color_corrector.analyze_color_properties(image)
            
            # Generate auto correction
            correction = self.color_corrector.generate_auto_correction(analysis)
            
            # Apply correction
            corrected_image = self.color_corrector.apply_correction(image, correction)
            
            # Encode result
            encoded_image = self._encode_image_to_base64(corrected_image)
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'corrected_image': encoded_image,
                    'auto_correction': {
                        'reason': correction.correction_reason,
                        'confidence': correction.confidence_score,
                        'adjustments': {
                            'exposure': correction.exposure_adjustment,
                            'brightness': correction.brightness_adjustment,
                            'contrast': correction.contrast_adjustment,
                            'saturation': correction.saturation_adjustment,
                            'temperature': correction.temperature_adjustment
                        }
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Auto correction failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="AUTO_CORRECTION_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="AUTO_CORRECTION_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # Mood-Based Grading APIs
    
    async def analyze_mood_from_image_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for mood analysis."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Get context if provided
            context = request_data.get('context', None)
            
            # Analyze mood
            mood_scores = self.mood_analyzer.analyze_mood_from_image(image, context)
            
            # Convert to serializable format
            mood_analysis = {
                mood.value: score for mood, score in mood_scores.items()
            }
            
            # Find dominant mood
            dominant_mood = max(mood_scores.items(), key=lambda x: x[1])
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'mood_scores': mood_analysis,
                    'dominant_mood': {
                        'mood': dominant_mood[0].value,
                        'confidence': dominant_mood[1]
                    },
                    'context_applied': context is not None
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Mood analysis failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="MOOD_ANALYSIS_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="MOOD_ANALYSIS_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def create_mood_grading_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for mood-based color grading."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Parse parameters
            target_mood_str = request_data.get('target_mood', 'happy')
            try:
                target_mood = MoodType(target_mood_str.lower())
            except ValueError:
                return APIResponse(
                    success=False,
                    error=f"Invalid mood: {target_mood_str}",
                    error_code="INVALID_MOOD",
                    request_id=request_id
                )
            
            context = request_data.get('context', None)
            intensity = float(request_data.get('intensity', 1.0))
            
            # Create mood grading
            result = self.mood_grader.create_mood_grading(image, target_mood, context, intensity)
            
            # Apply grading to get final image
            graded_image = image.copy()
            for correction in result.applied_adjustments:
                graded_image = self.color_corrector.apply_correction(graded_image, correction)
            
            # Encode result
            encoded_image = self._encode_image_to_base64(graded_image)
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'graded_image': encoded_image,
                    'mood_grading_result': {
                        'target_mood': target_mood.value,
                        'transformation_success': result.mood_transformation_success,
                        'emotional_impact_increase': result.emotional_impact_increase,
                        'color_harmony_score': result.color_harmony_score,
                        'naturalness_preservation': result.naturalness_preservation,
                        'confidence_score': result.confidence_score
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Mood grading failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="MOOD_GRADING_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="MOOD_GRADING_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # LUT Management APIs
    
    async def get_available_luts_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint to get available LUTs."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Get filter parameters
            category = request_data.get('category')
            style = request_data.get('style')
            mood = request_data.get('mood')
            platform = request_data.get('platform')
            content_type = request_data.get('content_type')
            
            # Parse enum values
            category_enum = None
            style_enum = None
            mood_enum = None
            
            if category:
                try:
                    category_enum = LUTCategory(category.lower())
                except ValueError:
                    pass
            
            if style:
                try:
                    style_enum = ColorGradingStyle(style.lower())
                except ValueError:
                    pass
            
            if mood:
                try:
                    mood_enum = MoodType(mood.lower())
                except ValueError:
                    pass
            
            # Search LUTs
            matching_luts = self.lut_database.search_luts(
                category=category_enum,
                style=style_enum,
                mood=mood_enum,
                platform=platform,
                content_type=content_type
            )
            
            # Get detailed information
            lut_info = []
            for lut_name in matching_luts:
                if lut_name in self.lut_database.metadata:
                    metadata = self.lut_database.metadata[lut_name]
                    lut_info.append({
                        'name': lut_name,
                        'description': metadata.description,
                        'category': metadata.category.value,
                        'style': metadata.style.value if metadata.style else None,
                        'target_mood': metadata.target_mood.value if metadata.target_mood else None,
                        'rating': metadata.rating,
                        'usage_count': metadata.usage_count,
                        'trending_score': metadata.trending_score,
                        'quality_score': metadata.quality_score
                    })
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'available_luts': lut_info,
                    'total_count': len(lut_info),
                    'filters_applied': {
                        'category': category,
                        'style': style,
                        'mood': mood,
                        'platform': platform,
                        'content_type': content_type
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Get LUTs failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="LUT_LIST_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="LUT_LIST_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def apply_lut_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for applying LUTs."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Get LUT parameters
            lut_name = request_data.get('lut_name')
            if not lut_name:
                return APIResponse(
                    success=False,
                    error="LUT name is required",
                    error_code="MISSING_LUT_NAME",
                    request_id=request_id
                )
            
            strength = float(request_data.get('strength', 1.0))
            
            # Apply LUT
            result_image = self.lut_database.apply_lut(image, lut_name, strength)
            
            # Encode result
            encoded_image = self._encode_image_to_base64(result_image)
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'processed_image': encoded_image,
                    'lut_applied': {
                        'name': lut_name,
                        'strength': strength
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"LUT application failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="LUT_APPLICATION_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="LUT_APPLICATION_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def recommend_luts_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for intelligent LUT recommendations."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Analyze image
            color_analysis = self.color_corrector.analyze_color_properties(image)
            
            # Parse recommendation parameters
            target_style = request_data.get('target_style')
            target_mood = request_data.get('target_mood')
            platform = request_data.get('platform')
            content_type = request_data.get('content_type')
            max_recommendations = int(request_data.get('max_recommendations', 5))
            
            # Parse enums
            target_style_enum = None
            target_mood_enum = None
            
            if target_style:
                try:
                    target_style_enum = ColorGradingStyle(target_style.lower())
                except ValueError:
                    pass
            
            if target_mood:
                try:
                    target_mood_enum = MoodType(target_mood.lower())
                except ValueError:
                    pass
            
            # Get recommendations
            recommendations = self.lut_selector.recommend_luts(
                color_analysis=color_analysis,
                target_style=target_style_enum,
                target_mood=target_mood_enum,
                platform=platform,
                content_type=content_type,
                max_recommendations=max_recommendations
            )
            
            # Convert to serializable format
            recommendation_data = []
            for rec in recommendations:
                recommendation_data.append({
                    'lut_name': rec.lut_name,
                    'confidence_score': rec.confidence_score,
                    'recommended_strength': rec.recommended_strength,
                    'selection_reasons': rec.selection_reasons,
                    'expected_improvements': rec.expected_improvements,
                    'potential_issues': rec.potential_issues,
                    'metadata': {
                        'description': rec.metadata.description,
                        'category': rec.metadata.category.value,
                        'quality_score': rec.metadata.quality_score
                    }
                })
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'recommendations': recommendation_data,
                    'recommendation_count': len(recommendation_data),
                    'analysis_parameters': {
                        'target_style': target_style,
                        'target_mood': target_mood,
                        'platform': platform,
                        'content_type': content_type
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"LUT recommendation failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="LUT_RECOMMENDATION_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="LUT_RECOMMENDATION_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # Platform Optimization APIs
    
    async def optimize_for_platform_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for platform-specific optimization."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Parse platform
            platform_str = request_data.get('platform', 'instagram')
            try:
                platform = Platform(platform_str.lower())
            except ValueError:
                return APIResponse(
                    success=False,
                    error=f"Invalid platform: {platform_str}",
                    error_code="INVALID_PLATFORM",
                    request_id=request_id
                )
            
            # Parse content format
            content_format_str = request_data.get('content_format', 'feed_post')
            try:
                content_format = ContentFormat(content_format_str.lower())
            except ValueError:
                content_format = ContentFormat.FEED_POST  # Default
            
            content_type = request_data.get('content_type', 'general')
            
            # Optimize for platform
            optimization = self.platform_optimizer.optimize_for_platform(
                image, platform, content_format, content_type
            )
            
            # Apply optimizations
            optimized_image = image.copy()
            for correction in optimization.color_corrections:
                optimized_image = self.color_corrector.apply_correction(optimized_image, correction)
            
            # Encode result
            encoded_image = self._encode_image_to_base64(optimized_image)
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'optimized_image': encoded_image,
                    'platform_optimization': {
                        'platform': platform.value,
                        'content_format': content_format.value,
                        'engagement_boost_prediction': optimization.engagement_boost_prediction,
                        'attention_score': optimization.attention_score,
                        'algorithm_favorability': optimization.algorithm_favorability,
                        'meets_platform_specs': optimization.meets_platform_specs,
                        'mobile_optimized': optimization.mobile_optimized,
                        'posting_recommendations': optimization.posting_recommendations,
                        'hashtag_suggestions': optimization.hashtag_color_suggestions,
                        'optimization_confidence': optimization.optimization_confidence
                    }
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Platform optimization failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="PLATFORM_OPTIMIZATION_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="PLATFORM_OPTIMIZATION_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    async def optimize_for_multiple_platforms_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for multi-platform optimization."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Decode image
            image = self._decode_image_from_request(request_data)
            if image is None:
                return APIResponse(
                    success=False,
                    error="Invalid or missing image data",
                    error_code="INVALID_IMAGE",
                    request_id=request_id
                )
            
            # Parse platforms
            platform_strings = request_data.get('platforms', ['instagram', 'tiktok'])
            platforms = []
            
            for platform_str in platform_strings:
                try:
                    platforms.append(Platform(platform_str.lower()))
                except ValueError:
                    continue  # Skip invalid platforms
            
            if not platforms:
                return APIResponse(
                    success=False,
                    error="No valid platforms specified",
                    error_code="NO_VALID_PLATFORMS",
                    request_id=request_id
                )
            
            content_type = request_data.get('content_type', 'general')
            
            # Optimize for multiple platforms
            optimizations = self.platform_optimizer.optimize_for_multiple_platforms(
                image, platforms, content_type
            )
            
            # Process results
            platform_results = {}
            for platform, optimization in optimizations.items():
                # Apply optimizations
                optimized_image = image.copy()
                for correction in optimization.color_corrections:
                    optimized_image = self.color_corrector.apply_correction(optimized_image, correction)
                
                # Encode result
                encoded_image = self._encode_image_to_base64(optimized_image)
                
                platform_results[platform.value] = {
                    'optimized_image': encoded_image,
                    'engagement_boost_prediction': optimization.engagement_boost_prediction,
                    'attention_score': optimization.attention_score,
                    'algorithm_favorability': optimization.algorithm_favorability,
                    'posting_recommendations': optimization.posting_recommendations,
                    'hashtag_suggestions': optimization.hashtag_color_suggestions,
                    'optimization_confidence': optimization.optimization_confidence
                }
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'platform_optimizations': platform_results,
                    'processed_platforms': len(platform_results),
                    'content_type': content_type
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Multi-platform optimization failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="MULTI_PLATFORM_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="MULTI_PLATFORM_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # Video Consistency APIs
    
    async def analyze_video_consistency_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for video consistency analysis."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            # Parse video frames (simplified - expects list of base64 encoded frames)
            frame_data = request_data.get('frames', [])
            if not frame_data:
                return APIResponse(
                    success=False,
                    error="No video frames provided",
                    error_code="NO_FRAMES",
                    request_id=request_id
                )
            
            # Decode frames
            frames = []
            for frame_b64 in frame_data:
                frame = self._decode_image_from_base64(frame_b64)
                if frame is not None:
                    frames.append(frame)
            
            if not frames:
                return APIResponse(
                    success=False,
                    error="No valid frames could be decoded",
                    error_code="INVALID_FRAMES",
                    request_id=request_id
                )
            
            fps = float(request_data.get('fps', 30.0))
            video_id = request_data.get('video_id', f"video_{request_id}")
            
            # Analyze consistency
            consistency_report = self.consistency_matcher.analyze_video_consistency(
                frames, fps, video_id
            )
            
            # Convert to serializable format
            report_data = {
                'video_id': consistency_report.video_id,
                'total_frames': consistency_report.total_frames,
                'total_duration': consistency_report.total_duration,
                'scene_count': consistency_report.scene_count,
                'overall_consistency_score': consistency_report.overall_consistency_score,
                'temporal_stability': consistency_report.temporal_stability,
                'color_coherence_score': consistency_report.color_coherence_score,
                'inconsistent_segments': consistency_report.inconsistent_segments,
                'correction_priority_areas': consistency_report.correction_priority_areas,
                'analysis_time': consistency_report.analysis_time,
                'confidence_score': consistency_report.confidence_score
            }
            
            processing_time = time.time() - start_time
            self._update_stats(success=True, processing_time=processing_time)
            
            return APIResponse(
                success=True,
                data={
                    'consistency_report': report_data,
                    'frames_analyzed': len(frames)
                },
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"Video consistency analysis failed for request {request_id}: {e}")
            self._update_stats(success=False, error_type="VIDEO_CONSISTENCY_ERROR")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="VIDEO_CONSISTENCY_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # System Status and Monitoring APIs
    
    async def get_system_status_api(self, request_data: Dict[str, Any]) -> APIResponse:
        """API endpoint for system status."""
        
        start_time = time.time()
        request_id = request_data.get('request_id', f"req_{int(time.time())}")
        
        try:
            status_data = {
                'system_status': 'operational',
                'subsystems': {
                    'color_corrector': 'operational',
                    'mood_analyzer': 'operational',
                    'mood_grader': 'operational',
                    'lut_database': 'operational',
                    'platform_optimizer': 'operational',
                    'consistency_matcher': 'operational'
                },
                'processing_stats': {
                    'total_requests': self.processing_stats.total_requests,
                    'successful_requests': self.processing_stats.successful_requests,
                    'failed_requests': self.processing_stats.failed_requests,
                    'success_rate': (
                        self.processing_stats.successful_requests / max(1, self.processing_stats.total_requests)
                    ),
                    'average_processing_time': self.processing_stats.average_processing_time,
                    'active_requests': len(self.active_requests)
                },
                'lut_database_stats': {
                    'total_luts': len(self.lut_database.luts),
                    'trending_luts': len(self.lut_database.get_trending_luts(10))
                },
                'capabilities': {
                    'color_analysis': True,
                    'color_correction': True,
                    'mood_analysis': True,
                    'mood_grading': True,
                    'lut_application': True,
                    'lut_recommendations': True,
                    'platform_optimization': True,
                    'video_consistency': True,
                    'multi_platform': True
                }
            }
            
            processing_time = time.time() - start_time
            
            return APIResponse(
                success=True,
                data=status_data,
                processing_time=processing_time,
                request_id=request_id
            )
            
        except Exception as e:
            logger.error(f"System status failed for request {request_id}: {e}")
            
            return APIResponse(
                success=False,
                error=str(e),
                error_code="SYSTEM_STATUS_ERROR",
                request_id=request_id,
                processing_time=time.time() - start_time
            )
    
    # Utility Methods
    
    def _decode_image_from_request(self, request_data: Dict[str, Any]) -> Optional[np.ndarray]:
        """Decode image from request data."""
        
        image_data = request_data.get('image')
        if not image_data:
            return None
        
        # Handle base64 encoded image
        if isinstance(image_data, str):
            return self._decode_image_from_base64(image_data)
        
        # Handle direct numpy array (for testing)
        if isinstance(image_data, np.ndarray):
            return image_data
        
        return None
    
    def _decode_image_from_base64(self, image_b64: str) -> Optional[np.ndarray]:
        """Decode base64 image string."""
        
        try:
            # Remove data URL prefix if present
            if image_b64.startswith('data:image'):
                image_b64 = image_b64.split(',')[1]
            
            # Decode base64
            image_bytes = base64.b64decode(image_b64)
            
            # Convert to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            
            # Decode image
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is not None:
                # Convert BGR to RGB
                image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Validate size
                if image.shape[0] > self.max_image_size[0] or image.shape[1] > self.max_image_size[1]:
                    # Resize if too large
                    h, w = image.shape[:2]
                    scale = min(self.max_image_size[0] / h, self.max_image_size[1] / w)
                    new_h, new_w = int(h * scale), int(w * scale)
                    image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
                
                return image
            
        except Exception as e:
            logger.error(f"Failed to decode image: {e}")
            
        return None
    
    def _encode_image_to_base64(self, image: np.ndarray, format: str = 'JPEG') -> str:
        """Encode image to base64 string."""
        
        try:
            # Convert RGB to BGR for OpenCV
            image_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            
            # Encode image
            if format.upper() == 'PNG':
                _, buffer = cv2.imencode('.png', image_bgr)
            else:
                _, buffer = cv2.imencode('.jpg', image_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            # Convert to base64
            image_b64 = base64.b64encode(buffer).decode('utf-8')
            
            return f"data:image/{format.lower()};base64,{image_b64}"
            
        except Exception as e:
            logger.error(f"Failed to encode image: {e}")
            return ""
    
    def _parse_correction_parameters(self, correction_params: Dict[str, Any]) -> List[ColorCorrection]:
        """Parse correction parameters from request."""
        
        corrections = []
        
        # Create correction from parameters
        correction = ColorCorrection(
            exposure_adjustment=float(correction_params.get('exposure_adjustment', 0.0)),
            brightness_adjustment=float(correction_params.get('brightness_adjustment', 0.0)),
            contrast_adjustment=float(correction_params.get('contrast_adjustment', 0.0)),
            highlights_adjustment=float(correction_params.get('highlights_adjustment', 0.0)),
            shadows_adjustment=float(correction_params.get('shadows_adjustment', 0.0)),
            temperature_adjustment=float(correction_params.get('temperature_adjustment', 0.0)),
            tint_adjustment=float(correction_params.get('tint_adjustment', 0.0)),
            saturation_adjustment=float(correction_params.get('saturation_adjustment', 0.0)),
            vibrance_adjustment=float(correction_params.get('vibrance_adjustment', 0.0)),
            red_adjustment=float(correction_params.get('red_adjustment', 0.0)),
            green_adjustment=float(correction_params.get('green_adjustment', 0.0)),
            blue_adjustment=float(correction_params.get('blue_adjustment', 0.0)),
            gamma_adjustment=float(correction_params.get('gamma_adjustment', 1.0)),
            lift_adjustment=tuple(correction_params.get('lift_adjustment', [0.0, 0.0, 0.0])),
            gain_adjustment=tuple(correction_params.get('gain_adjustment', [1.0, 1.0, 1.0])),
            lut_file=correction_params.get('lut_file'),
            lut_strength=float(correction_params.get('lut_strength', 0.0)),
            correction_reason="API request correction",
            confidence_score=1.0
        )
        
        corrections.append(correction)
        
        return corrections
    
    def _update_stats(self, success: bool, processing_time: float = 0.0, error_type: str = None):
        """Update processing statistics."""
        
        self.processing_stats.total_requests += 1
        self.processing_stats.last_request_time = datetime.now()
        
        if success:
            self.processing_stats.successful_requests += 1
            
            # Update average processing time
            if self.processing_stats.average_processing_time == 0.0:
                self.processing_stats.average_processing_time = processing_time
            else:
                # Exponential moving average
                alpha = 0.1
                self.processing_stats.average_processing_time = (
                    (1 - alpha) * self.processing_stats.average_processing_time +
                    alpha * processing_time
                )
        else:
            self.processing_stats.failed_requests += 1
            
            if error_type:
                if error_type not in self.processing_stats.error_rates_by_type:
                    self.processing_stats.error_rates_by_type[error_type] = 0
                self.processing_stats.error_rates_by_type[error_type] += 1


# Global API instance
global_color_grading_api = ColorGradingAPISystem()


# Convenience API functions for direct use
async def analyze_color_properties(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for color analysis."""
    return await global_color_grading_api.analyze_color_properties_api(request_data)


async def apply_color_correction(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for color correction."""
    return await global_color_grading_api.apply_color_correction_api(request_data)


async def auto_color_correction(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for auto correction."""
    return await global_color_grading_api.auto_color_correction_api(request_data)


async def analyze_mood_from_image(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for mood analysis."""
    return await global_color_grading_api.analyze_mood_from_image_api(request_data)


async def create_mood_grading(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for mood grading."""
    return await global_color_grading_api.create_mood_grading_api(request_data)


async def get_available_luts(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for LUT listing."""
    return await global_color_grading_api.get_available_luts_api(request_data)


async def apply_lut(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for LUT application."""
    return await global_color_grading_api.apply_lut_api(request_data)


async def recommend_luts(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for LUT recommendations."""
    return await global_color_grading_api.recommend_luts_api(request_data)


async def optimize_for_platform(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for platform optimization."""
    return await global_color_grading_api.optimize_for_platform_api(request_data)


async def optimize_for_multiple_platforms(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for multi-platform optimization."""
    return await global_color_grading_api.optimize_for_multiple_platforms_api(request_data)


async def analyze_video_consistency(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for video consistency analysis."""
    return await global_color_grading_api.analyze_video_consistency_api(request_data)


async def get_system_status(request_data: Dict[str, Any]) -> APIResponse:
    """Convenience function for system status."""
    return await global_color_grading_api.get_system_status_api(request_data)