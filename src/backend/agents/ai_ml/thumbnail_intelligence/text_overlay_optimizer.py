"""
Text Overlay Optimization System
Advanced text overlay optimization with readability scoring for thumbnails
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math
import colorsys

logger = logging.getLogger(__name__)

@dataclass
class TextElement:
    """Text element configuration"""
    text: str
    font_family: str
    font_size: int
    color: Tuple[int, int, int]
    position: Tuple[int, int]
    outline_color: Tuple[int, int, int]
    outline_width: int
    shadow_offset: Tuple[int, int]
    shadow_color: Tuple[int, int, int]
    rotation: float = 0.0
    
@dataclass
class ReadabilityScore:
    """Text readability analysis result"""
    overall_score: float
    contrast_score: float
    size_score: float
    position_score: float
    font_score: float
    outline_score: float
    background_complexity: float
    platform_score: float
    metadata: Dict[str, Any]

@dataclass
class OptimizationResult:
    """Text overlay optimization result"""
    optimized_image: np.ndarray
    text_elements: List[TextElement]
    readability_scores: List[ReadabilityScore]
    overall_improvement: float
    applied_optimizations: List[str]
    metadata: Dict[str, Any]

class TextOverlayOptimizer:
    """Advanced text overlay optimization system"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.setup_font_library()
        self.setup_optimization_rules()
        
    def setup_font_library(self):
        """Setup font library with different styles"""
        self.fonts = {
            'impact': {'style': 'bold', 'readability': 0.9, 'viral_score': 1.0},
            'arial_bold': {'style': 'bold', 'readability': 0.85, 'viral_score': 0.8},
            'roboto_bold': {'style': 'bold', 'readability': 0.8, 'viral_score': 0.7},
            'open_sans_bold': {'style': 'bold', 'readability': 0.75, 'viral_score': 0.6},
            'montserrat_bold': {'style': 'bold', 'readability': 0.8, 'viral_score': 0.75},
            'oswald': {'style': 'condensed', 'readability': 0.8, 'viral_score': 0.85},
            'bebas_neue': {'style': 'display', 'readability': 0.75, 'viral_score': 0.9},
            'anton': {'style': 'display', 'readability': 0.7, 'viral_score': 0.85}
        }
        
        # Platform-specific font preferences
        self.platform_fonts = {
            'youtube': ['impact', 'oswald', 'bebas_neue', 'arial_bold'],
            'tiktok': ['impact', 'anton', 'bebas_neue', 'montserrat_bold'],
            'instagram': ['montserrat_bold', 'open_sans_bold', 'roboto_bold'],
            'twitter': ['arial_bold', 'roboto_bold', 'montserrat_bold']
        }
    
    def setup_optimization_rules(self):
        """Setup text optimization rules"""
        self.optimization_rules = {
            'min_contrast_ratio': 4.5,  # WCAG AA standard
            'preferred_contrast_ratio': 7.0,  # WCAG AAA standard
            'min_font_size': {
                'youtube': 36,
                'tiktok': 24,  # Smaller screen
                'instagram': 30,
                'twitter': 28
            },
            'max_font_size': {
                'youtube': 120,
                'tiktok': 80,
                'instagram': 100,
                'twitter': 90
            },
            'safe_zones': {
                'top': 0.1,      # Top 10% for platform UI
                'bottom': 0.15,  # Bottom 15% for controls
                'sides': 0.05    # Sides 5% for safety
            },
            'outline_ratios': {
                'thin': 0.08,    # 8% of font size
                'medium': 0.12,  # 12% of font size  
                'thick': 0.16    # 16% of font size
            },
            'max_text_width': 0.8,  # 80% of image width
            'line_height_ratio': 1.2,  # 120% for multi-line text
        }
    
    def optimize_text_overlay(self, image: np.ndarray, text_content: str,
                            platform: str = "youtube", 
                            style_preference: str = "viral") -> OptimizationResult:
        """Optimize text overlay for maximum readability and impact"""
        try:
            # Analyze image background
            background_analysis = self.analyze_background(image)
            
            # Generate text placement candidates
            placement_candidates = self.generate_placement_candidates(
                image, text_content, platform
            )
            
            # Optimize each candidate
            optimized_candidates = []
            for candidate in placement_candidates:
                optimized = self.optimize_single_text_element(
                    image, candidate, background_analysis, platform, style_preference
                )
                optimized_candidates.append(optimized)
            
            # Select best candidate
            best_candidate = max(optimized_candidates, 
                               key=lambda x: x['readability_score'].overall_score)
            
            # Apply final optimizations
            final_image = self.apply_text_overlay(image, best_candidate['text_element'])
            
            # Calculate improvement
            baseline_score = self.calculate_baseline_readability(image, text_content)
            improvement = (best_candidate['readability_score'].overall_score - baseline_score) / max(baseline_score, 0.01)
            
            return OptimizationResult(
                optimized_image=final_image,
                text_elements=[best_candidate['text_element']],
                readability_scores=[best_candidate['readability_score']],
                overall_improvement=improvement,
                applied_optimizations=best_candidate['optimizations'],
                metadata={
                    'background_analysis': background_analysis,
                    'candidates_tested': len(placement_candidates),
                    'platform': platform,
                    'style_preference': style_preference
                }
            )
            
        except Exception as e:
            logger.error(f"Text overlay optimization failed: {e}")
            return self._default_optimization_result(image, text_content)
    
    def analyze_background(self, image: np.ndarray) -> Dict[str, Any]:
        """Analyze background for optimal text placement"""
        try:
            # Convert to different color spaces for analysis
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            
            # Overall brightness analysis
            brightness_mean = np.mean(gray)
            brightness_std = np.std(gray)
            
            # Color analysis
            dominant_colors = self.extract_dominant_colors(image)
            
            # Complexity analysis (edge density)
            edges = cv2.Canny(gray, 50, 150)
            complexity = np.sum(edges > 0) / edges.size
            
            # Region analysis - divide image into grid
            h, w = gray.shape
            grid_size = 4
            regions = []
            
            for i in range(grid_size):
                for j in range(grid_size):
                    y1 = (h * i) // grid_size
                    y2 = (h * (i + 1)) // grid_size
                    x1 = (w * j) // grid_size  
                    x2 = (w * (j + 1)) // grid_size
                    
                    region = gray[y1:y2, x1:x2]
                    region_info = {
                        'position': (i, j),
                        'brightness': np.mean(region),
                        'contrast': np.std(region),
                        'edges': np.sum(cv2.Canny(region, 50, 150) > 0) / region.size
                    }
                    regions.append(region_info)
            
            return {
                'brightness_mean': float(brightness_mean),
                'brightness_std': float(brightness_std),
                'complexity': float(complexity),
                'dominant_colors': dominant_colors,
                'regions': regions,
                'is_dark_background': brightness_mean < 128,
                'is_high_contrast': brightness_std > 50,
                'best_text_regions': self.identify_best_text_regions(regions)
            }
            
        except Exception as e:
            logger.error(f"Background analysis failed: {e}")
            return {'error': str(e)}
    
    def extract_dominant_colors(self, image: np.ndarray, k: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors using k-means clustering"""
        try:
            # Reshape image for k-means
            data = image.reshape((-1, 3))
            data = np.float32(data)
            
            # Apply k-means
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            _, labels, centers = cv2.kmeans(data, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Convert centers to int and return
            centers = np.uint8(centers)
            dominant_colors = [tuple(map(int, color)) for color in centers]
            
            return dominant_colors
            
        except Exception as e:
            logger.error(f"Color extraction failed: {e}")
            return [(128, 128, 128)]  # Default gray
    
    def identify_best_text_regions(self, regions: List[Dict]) -> List[Dict]:
        """Identify best regions for text placement"""
        try:
            # Score each region for text placement
            scored_regions = []
            
            for region in regions:
                # Prefer regions with uniform brightness (low contrast)
                contrast_score = 1.0 - min(region['contrast'] / 100.0, 1.0)
                
                # Prefer regions with low edge density (less visual clutter)
                edge_score = 1.0 - min(region['edges'] * 10, 1.0)
                
                # Position preference (avoid extreme edges, prefer rule of thirds)
                i, j = region['position']
                if (i == 1 or i == 2) and (j == 1 or j == 2):  # Middle regions
                    position_score = 1.0
                elif i == 0 or i == 3 or j == 0 or j == 3:  # Edge regions
                    position_score = 0.6
                else:
                    position_score = 0.8
                
                total_score = (contrast_score * 0.4 + edge_score * 0.4 + position_score * 0.2)
                
                scored_regions.append({
                    **region,
                    'text_suitability_score': total_score
                })
            
            # Sort by score and return top regions
            scored_regions.sort(key=lambda x: x['text_suitability_score'], reverse=True)
            return scored_regions[:6]  # Return top 6 regions
            
        except Exception as e:
            logger.error(f"Best regions identification failed: {e}")
            return regions[:4]  # Fallback to first 4 regions
    
    def generate_placement_candidates(self, image: np.ndarray, text: str, 
                                    platform: str) -> List[TextElement]:
        """Generate multiple text placement candidates"""
        candidates = []
        h, w = image.shape[:2]
        
        try:
            # Get platform-specific font preferences
            preferred_fonts = self.platform_fonts.get(platform, ['arial_bold'])
            min_font_size = self.optimization_rules['min_font_size'][platform]
            max_font_size = self.optimization_rules['max_font_size'][platform]
            
            # Generate candidates with different positions and sizes
            positions = [
                ('bottom_center', w // 2, int(h * 0.85)),
                ('bottom_left', int(w * 0.15), int(h * 0.85)),
                ('bottom_right', int(w * 0.85), int(h * 0.85)),
                ('top_center', w // 2, int(h * 0.15)),
                ('center', w // 2, h // 2),
                ('left_center', int(w * 0.2), h // 2),
                ('right_center', int(w * 0.8), h // 2)
            ]
            
            # Font sizes to test
            font_sizes = [
                min_font_size,
                int((min_font_size + max_font_size) * 0.4),
                int((min_font_size + max_font_size) * 0.6),
                int((min_font_size + max_font_size) * 0.8),
                max_font_size
            ]
            
            for font_family in preferred_fonts[:3]:  # Test top 3 fonts
                for position_name, x, y in positions:
                    for font_size in font_sizes:
                        # Basic text element
                        candidate = TextElement(
                            text=text,
                            font_family=font_family,
                            font_size=font_size,
                            color=(255, 255, 255),  # Default white
                            position=(x, y),
                            outline_color=(0, 0, 0),  # Default black outline
                            outline_width=max(2, int(font_size * 0.1)),
                            shadow_offset=(2, 2),
                            shadow_color=(0, 0, 0)
                        )
                        
                        candidates.append(candidate)
            
            return candidates[:15]  # Limit to top 15 candidates for performance
            
        except Exception as e:
            logger.error(f"Candidate generation failed: {e}")
            return [self._default_text_element(text, platform)]
    
    def optimize_single_text_element(self, image: np.ndarray, text_element: TextElement,
                                   background_analysis: Dict, platform: str,
                                   style_preference: str) -> Dict:
        """Optimize a single text element for maximum readability"""
        try:
            optimizations = []
            optimized_element = text_element
            
            # 1. Optimize colors based on background
            optimized_element, color_opts = self.optimize_colors(
                image, optimized_element, background_analysis
            )
            optimizations.extend(color_opts)
            
            # 2. Optimize size based on text length and image size
            optimized_element, size_opts = self.optimize_size(
                image, optimized_element, platform
            )
            optimizations.extend(size_opts)
            
            # 3. Optimize position based on background analysis
            optimized_element, pos_opts = self.optimize_position(
                image, optimized_element, background_analysis
            )
            optimizations.extend(pos_opts)
            
            # 4. Optimize outline and shadow based on style preference
            optimized_element, outline_opts = self.optimize_outline_and_shadow(
                optimized_element, style_preference, platform
            )
            optimizations.extend(outline_opts)
            
            # Calculate readability score
            readability_score = self.calculate_readability_score(
                image, optimized_element, background_analysis, platform
            )
            
            return {
                'text_element': optimized_element,
                'readability_score': readability_score,
                'optimizations': optimizations
            }
            
        except Exception as e:
            logger.error(f"Text element optimization failed: {e}")
            return {
                'text_element': text_element,
                'readability_score': self._default_readability_score(),
                'optimizations': ['error_fallback']
            }
    
    def optimize_colors(self, image: np.ndarray, text_element: TextElement,
                       background_analysis: Dict) -> Tuple[TextElement, List[str]]:
        """Optimize text and outline colors for maximum contrast"""
        optimizations = []
        
        try:
            # Determine if background is primarily dark or light
            is_dark_bg = background_analysis.get('is_dark_background', False)
            dominant_colors = background_analysis.get('dominant_colors', [(128, 128, 128)])
            
            # Sample background at text position
            x, y = text_element.position
            h, w = image.shape[:2]
            
            # Sample area around text position
            sample_size = 50
            x1 = max(0, x - sample_size)
            x2 = min(w, x + sample_size)
            y1 = max(0, y - sample_size)
            y2 = min(h, y + sample_size)
            
            bg_sample = image[y1:y2, x1:x2]
            avg_bg_color = np.mean(bg_sample, axis=(0, 1))
            
            # Calculate luminance of background
            bg_luminance = self.calculate_luminance(avg_bg_color)
            
            # Choose text color with maximum contrast
            if bg_luminance > 128:  # Light background
                text_color = (0, 0, 0)  # Black text
                outline_color = (255, 255, 255)  # White outline
                optimizations.append('dark_text_on_light_bg')
            else:  # Dark background
                text_color = (255, 255, 255)  # White text
                outline_color = (0, 0, 0)  # Black outline
                optimizations.append('light_text_on_dark_bg')
            
            # Fine-tune colors for specific dominant colors
            dominant_color = dominant_colors[0] if dominant_colors else avg_bg_color
            contrast_ratio = self.calculate_contrast_ratio(text_color, dominant_color)
            
            # If contrast is insufficient, adjust colors
            if contrast_ratio < self.optimization_rules['min_contrast_ratio']:
                if bg_luminance > 128:
                    text_color = (0, 0, 0)
                    outline_color = (255, 255, 255)
                else:
                    text_color = (255, 255, 255)
                    outline_color = (0, 0, 0)
                optimizations.append('contrast_enhancement')
            
            # Update text element
            optimized_element = TextElement(
                text=text_element.text,
                font_family=text_element.font_family,
                font_size=text_element.font_size,
                color=text_color,
                position=text_element.position,
                outline_color=outline_color,
                outline_width=text_element.outline_width,
                shadow_offset=text_element.shadow_offset,
                shadow_color=text_element.shadow_color,
                rotation=text_element.rotation
            )
            
            return optimized_element, optimizations
            
        except Exception as e:
            logger.error(f"Color optimization failed: {e}")
            return text_element, ['color_opt_error']
    
    def optimize_size(self, image: np.ndarray, text_element: TextElement,
                     platform: str) -> Tuple[TextElement, List[str]]:
        """Optimize font size based on text length and image dimensions"""
        optimizations = []
        
        try:
            h, w = image.shape[:2]
            text_length = len(text_element.text)
            
            # Platform-specific size rules
            min_size = self.optimization_rules['min_font_size'][platform]
            max_size = self.optimization_rules['max_font_size'][platform]
            
            # Calculate optimal size based on text length
            if text_length <= 10:  # Short text
                optimal_size = max_size
            elif text_length <= 20:  # Medium text
                optimal_size = int(max_size * 0.8)
            elif text_length <= 30:  # Long text
                optimal_size = int(max_size * 0.6)
            else:  # Very long text
                optimal_size = min_size
            
            # Adjust for image dimensions
            image_area = h * w
            if image_area < 640 * 480:  # Small image
                optimal_size = int(optimal_size * 0.8)
                optimizations.append('small_image_adjustment')
            elif image_area > 1920 * 1080:  # Large image
                optimal_size = int(optimal_size * 1.2)
                optimizations.append('large_image_adjustment')
            
            # Ensure size is within bounds
            optimal_size = max(min_size, min(max_size, optimal_size))
            
            if optimal_size != text_element.font_size:
                optimizations.append('font_size_optimization')
            
            # Update outline width proportionally
            outline_width = max(1, int(optimal_size * 0.08))
            
            optimized_element = TextElement(
                text=text_element.text,
                font_family=text_element.font_family,
                font_size=optimal_size,
                color=text_element.color,
                position=text_element.position,
                outline_color=text_element.outline_color,
                outline_width=outline_width,
                shadow_offset=text_element.shadow_offset,
                shadow_color=text_element.shadow_color,
                rotation=text_element.rotation
            )
            
            return optimized_element, optimizations
            
        except Exception as e:
            logger.error(f"Size optimization failed: {e}")
            return text_element, ['size_opt_error']
    
    def optimize_position(self, image: np.ndarray, text_element: TextElement,
                         background_analysis: Dict) -> Tuple[TextElement, List[str]]:
        """Optimize text position based on background complexity"""
        optimizations = []
        
        try:
            h, w = image.shape[:2]
            best_regions = background_analysis.get('best_text_regions', [])
            
            if not best_regions:
                return text_element, optimizations
            
            # Find best region for text placement
            best_region = best_regions[0]
            region_i, region_j = best_region['position']
            
            # Convert region position to pixel coordinates
            region_x = int(w * (region_j + 0.5) / 4)  # Center of region
            region_y = int(h * (region_i + 0.5) / 4)
            
            # Apply safe zones
            safe_zones = self.optimization_rules['safe_zones']
            min_x = int(w * safe_zones['sides'])
            max_x = int(w * (1 - safe_zones['sides']))
            min_y = int(h * safe_zones['top'])
            max_y = int(h * (1 - safe_zones['bottom']))
            
            # Clamp position to safe zones
            optimal_x = max(min_x, min(max_x, region_x))
            optimal_y = max(min_y, min(max_y, region_y))
            
            # Check if position changed significantly
            current_x, current_y = text_element.position
            if abs(optimal_x - current_x) > w * 0.1 or abs(optimal_y - current_y) > h * 0.1:
                optimizations.append('position_optimization')
            
            optimized_element = TextElement(
                text=text_element.text,
                font_family=text_element.font_family,
                font_size=text_element.font_size,
                color=text_element.color,
                position=(optimal_x, optimal_y),
                outline_color=text_element.outline_color,
                outline_width=text_element.outline_width,
                shadow_offset=text_element.shadow_offset,
                shadow_color=text_element.shadow_color,
                rotation=text_element.rotation
            )
            
            return optimized_element, optimizations
            
        except Exception as e:
            logger.error(f"Position optimization failed: {e}")
            return text_element, ['position_opt_error']
    
    def optimize_outline_and_shadow(self, text_element: TextElement, style_preference: str,
                                  platform: str) -> Tuple[TextElement, List[str]]:
        """Optimize outline and shadow based on style preference"""
        optimizations = []
        
        try:
            font_size = text_element.font_size
            
            # Style-specific outline settings
            if style_preference == "viral":
                outline_width = int(font_size * 0.12)  # Thicker outline for viral
                shadow_offset = (3, 3)
                optimizations.append('viral_style_outline')
            elif style_preference == "professional":
                outline_width = int(font_size * 0.08)  # Thinner outline
                shadow_offset = (1, 1)
                optimizations.append('professional_style_outline')
            elif style_preference == "creative":
                outline_width = int(font_size * 0.10)
                shadow_offset = (2, 2)
                optimizations.append('creative_style_outline')
            else:
                outline_width = int(font_size * 0.10)  # Default
                shadow_offset = (2, 2)
            
            # Platform-specific adjustments
            if platform == "tiktok":
                outline_width = int(outline_width * 1.2)  # Thicker for mobile
                optimizations.append('mobile_outline_boost')
            
            # Ensure minimum outline width
            outline_width = max(1, outline_width)
            
            optimized_element = TextElement(
                text=text_element.text,
                font_family=text_element.font_family,
                font_size=text_element.font_size,
                color=text_element.color,
                position=text_element.position,
                outline_color=text_element.outline_color,
                outline_width=outline_width,
                shadow_offset=shadow_offset,
                shadow_color=text_element.shadow_color,
                rotation=text_element.rotation
            )
            
            return optimized_element, optimizations
            
        except Exception as e:
            logger.error(f"Outline optimization failed: {e}")
            return text_element, ['outline_opt_error']
    
    def calculate_readability_score(self, image: np.ndarray, text_element: TextElement,
                                  background_analysis: Dict, platform: str) -> ReadabilityScore:
        """Calculate comprehensive readability score"""
        try:
            # Sample background at text position
            x, y = text_element.position
            h, w = image.shape[:2]
            
            sample_size = max(50, text_element.font_size)
            x1 = max(0, x - sample_size)
            x2 = min(w, x + sample_size)  
            y1 = max(0, y - sample_size)
            y2 = min(h, y + sample_size)
            
            bg_sample = image[y1:y2, x1:x2]
            avg_bg_color = np.mean(bg_sample, axis=(0, 1))
            
            # 1. Contrast score
            contrast_ratio = self.calculate_contrast_ratio(text_element.color, avg_bg_color)
            contrast_score = min(contrast_ratio / self.optimization_rules['preferred_contrast_ratio'], 1.0)
            
            # 2. Size score
            min_size = self.optimization_rules['min_font_size'][platform]
            max_size = self.optimization_rules['max_font_size'][platform]
            optimal_size = (min_size + max_size) / 2
            size_deviation = abs(text_element.font_size - optimal_size) / optimal_size
            size_score = max(0.1, 1.0 - size_deviation)
            
            # 3. Position score (based on safe zones and background complexity)
            position_score = self.calculate_position_score(text_element.position, image.shape[:2], background_analysis)
            
            # 4. Font score (based on font readability rating)
            font_info = self.fonts.get(text_element.font_family, {'readability': 0.5})
            font_score = font_info['readability']
            
            # 5. Outline score
            outline_ratio = text_element.outline_width / text_element.font_size
            ideal_outline_ratio = 0.10
            outline_deviation = abs(outline_ratio - ideal_outline_ratio) / ideal_outline_ratio
            outline_score = max(0.1, 1.0 - outline_deviation)
            
            # 6. Background complexity score
            complexity = background_analysis.get('complexity', 0.5)
            bg_complexity_score = 1.0 - min(complexity, 1.0)
            
            # 7. Platform-specific score
            platform_score = self.calculate_platform_score(text_element, platform)
            
            # Calculate overall score
            weights = {
                'contrast': 0.25,
                'size': 0.15,
                'position': 0.20,
                'font': 0.10,
                'outline': 0.10,
                'background': 0.15,
                'platform': 0.05
            }
            
            overall_score = (
                contrast_score * weights['contrast'] +
                size_score * weights['size'] +
                position_score * weights['position'] +
                font_score * weights['font'] +
                outline_score * weights['outline'] +
                bg_complexity_score * weights['background'] +
                platform_score * weights['platform']
            )
            
            return ReadabilityScore(
                overall_score=overall_score,
                contrast_score=contrast_score,
                size_score=size_score,
                position_score=position_score,
                font_score=font_score,
                outline_score=outline_score,
                background_complexity=bg_complexity_score,
                platform_score=platform_score,
                metadata={
                    'contrast_ratio': contrast_ratio,
                    'font_size': text_element.font_size,
                    'outline_width': text_element.outline_width,
                    'background_color': avg_bg_color.tolist(),
                    'text_color': text_element.color
                }
            )
            
        except Exception as e:
            logger.error(f"Readability score calculation failed: {e}")
            return self._default_readability_score()
    
    def calculate_luminance(self, color: Union[np.ndarray, Tuple[int, int, int]]) -> float:
        """Calculate relative luminance of a color"""
        try:
            if isinstance(color, np.ndarray):
                r, g, b = color[:3]
            else:
                r, g, b = color[:3]
            
            # Convert to 0-1 range
            r, g, b = r/255.0, g/255.0, b/255.0
            
            # Apply gamma correction
            def gamma_correct(c):
                return c/12.92 if c <= 0.03928 else ((c + 0.055)/1.055) ** 2.4
            
            r = gamma_correct(r)
            g = gamma_correct(g)
            b = gamma_correct(b)
            
            # Calculate luminance
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
            
        except Exception as e:
            logger.error(f"Luminance calculation failed: {e}")
            return 0.5
    
    def calculate_contrast_ratio(self, color1: Tuple[int, int, int], 
                               color2: Union[np.ndarray, Tuple[int, int, int]]) -> float:
        """Calculate contrast ratio between two colors"""
        try:
            lum1 = self.calculate_luminance(color1)
            lum2 = self.calculate_luminance(color2)
            
            # Ensure lighter color is in numerator
            if lum1 > lum2:
                return (lum1 + 0.05) / (lum2 + 0.05)
            else:
                return (lum2 + 0.05) / (lum1 + 0.05)
                
        except Exception as e:
            logger.error(f"Contrast ratio calculation failed: {e}")
            return 1.0
    
    def calculate_position_score(self, position: Tuple[int, int], image_shape: Tuple[int, int],
                               background_analysis: Dict) -> float:
        """Calculate position quality score"""
        try:
            h, w = image_shape
            x, y = position
            
            # Safe zone score
            safe_zones = self.optimization_rules['safe_zones']
            min_x = w * safe_zones['sides']
            max_x = w * (1 - safe_zones['sides'])
            min_y = h * safe_zones['top']
            max_y = h * (1 - safe_zones['bottom'])
            
            if min_x <= x <= max_x and min_y <= y <= max_y:
                safe_zone_score = 1.0
            else:
                safe_zone_score = 0.5
            
            # Rule of thirds score
            thirds_x = [w/3, 2*w/3]
            thirds_y = [h/3, 2*h/3]
            
            min_distance = float('inf')
            for tx in thirds_x:
                for ty in thirds_y:
                    distance = math.sqrt((x - tx)**2 + (y - ty)**2)
                    min_distance = min(min_distance, distance)
            
            max_distance = math.sqrt(w**2 + h**2)
            thirds_score = 1.0 - (min_distance / max_distance)
            
            # Background complexity at position
            best_regions = background_analysis.get('best_text_regions', [])
            region_score = 0.5  # Default
            
            if best_regions:
                # Find which region this position is in
                region_i = min(3, int(4 * y / h))
                region_j = min(3, int(4 * x / w))
                
                for region in best_regions:
                    if region['position'] == (region_i, region_j):
                        region_score = region.get('text_suitability_score', 0.5)
                        break
            
            # Combine scores
            position_score = (safe_zone_score * 0.4 + thirds_score * 0.3 + region_score * 0.3)
            return np.clip(position_score, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Position score calculation failed: {e}")
            return 0.5
    
    def calculate_platform_score(self, text_element: TextElement, platform: str) -> float:
        """Calculate platform-specific optimization score"""
        try:
            score = 0.5  # Base score
            
            # Font preference score
            preferred_fonts = self.platform_fonts.get(platform, [])
            if text_element.font_family in preferred_fonts:
                font_index = preferred_fonts.index(text_element.font_family)
                score += 0.3 * (1.0 - font_index / len(preferred_fonts))
            
            # Size appropriateness
            min_size = self.optimization_rules['min_font_size'][platform]
            max_size = self.optimization_rules['max_font_size'][platform]
            
            if min_size <= text_element.font_size <= max_size:
                score += 0.2
            
            return np.clip(score, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Platform score calculation failed: {e}")
            return 0.5
    
    def calculate_baseline_readability(self, image: np.ndarray, text: str) -> float:
        """Calculate baseline readability score for comparison"""
        try:
            # Simple baseline: white text, black outline, bottom center
            h, w = image.shape[:2]
            baseline_element = TextElement(
                text=text,
                font_family='arial_bold',
                font_size=48,
                color=(255, 255, 255),
                position=(w//2, int(h*0.9)),
                outline_color=(0, 0, 0),
                outline_width=4,
                shadow_offset=(2, 2),
                shadow_color=(0, 0, 0)
            )
            
            # Simple background analysis
            background_analysis = {'complexity': 0.5, 'best_text_regions': []}
            
            baseline_score = self.calculate_readability_score(
                image, baseline_element, background_analysis, 'youtube'
            )
            
            return baseline_score.overall_score
            
        except Exception as e:
            logger.error(f"Baseline calculation failed: {e}")
            return 0.5
    
    def apply_text_overlay(self, image: np.ndarray, text_element: TextElement) -> np.ndarray:
        """Apply text overlay to image"""
        try:
            # Convert to PIL for better text rendering
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_image)
            
            # Load font (fallback to default if not found)
            try:
                font = ImageFont.truetype("arial.ttf", text_element.font_size)
            except:
                font = ImageFont.load_default()
            
            x, y = text_element.position
            text = text_element.text
            
            # Draw shadow
            shadow_x = x + text_element.shadow_offset[0]
            shadow_y = y + text_element.shadow_offset[1]
            draw.text((shadow_x, shadow_y), text, font=font, fill=text_element.shadow_color)
            
            # Draw outline
            outline_width = text_element.outline_width
            for dx in range(-outline_width, outline_width + 1):
                for dy in range(-outline_width, outline_width + 1):
                    if dx != 0 or dy != 0:
                        draw.text((x + dx, y + dy), text, font=font, fill=text_element.outline_color)
            
            # Draw main text
            draw.text((x, y), text, font=font, fill=text_element.color)
            
            # Convert back to OpenCV format
            result = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            return result
            
        except Exception as e:
            logger.error(f"Text overlay application failed: {e}")
            return image
    
    def _default_text_element(self, text: str, platform: str) -> TextElement:
        """Create default text element"""
        return TextElement(
            text=text,
            font_family='arial_bold',
            font_size=self.optimization_rules['min_font_size'][platform],
            color=(255, 255, 255),
            position=(100, 100),
            outline_color=(0, 0, 0),
            outline_width=3,
            shadow_offset=(2, 2),
            shadow_color=(0, 0, 0)
        )
    
    def _default_readability_score(self) -> ReadabilityScore:
        """Create default readability score"""
        return ReadabilityScore(
            overall_score=0.5,
            contrast_score=0.5,
            size_score=0.5,
            position_score=0.5,
            font_score=0.5,
            outline_score=0.5,
            background_complexity=0.5,
            platform_score=0.5,
            metadata={'error': 'Default score used'}
        )
    
    def _default_optimization_result(self, image: np.ndarray, text: str) -> OptimizationResult:
        """Create default optimization result"""
        return OptimizationResult(
            optimized_image=image,
            text_elements=[self._default_text_element(text, 'youtube')],
            readability_scores=[self._default_readability_score()],
            overall_improvement=0.0,
            applied_optimizations=['error_fallback'],
            metadata={'error': 'Optimization failed, using defaults'}
        )