"""
Handwriting Recognition Module - Checkpoint 9.6
Specialized handwriting detection and analysis for text extraction
"""

import logging
import asyncio
from typing import List, Dict, Tuple, Optional
import numpy as np
import cv2
from math import atan2, degrees

from .text_extraction_models import (
    HandwritingResult, DetectedText, TextBoundingBox, TextType
)

logger = logging.getLogger(__name__)


class HandwritingRecognizer:
    """
    Advanced handwriting recognition system
    
    Features:
    - Handwriting vs print text classification
    - Writing style analysis (cursive, print, mixed)
    - Legibility scoring
    - Character spacing and line spacing analysis
    - Slant angle detection
    - Pressure variation estimation
    """
    
    def __init__(self):
        self.initialized = False
        
        # Handwriting detection parameters
        self.min_handwriting_confidence = 0.6
        self.stroke_width_variance_threshold = 0.3
        self.character_spacing_threshold = 0.8
        self.slant_detection_sensitivity = 5.0  # degrees
        
        # Feature extractors
        self.contour_analyzers = {}
        
    async def initialize(self, use_gpu: bool = True) -> None:
        """Initialize handwriting recognition system"""
        # Initialize feature extractors and classifiers
        # In a full implementation, this would load trained models
        
        self.initialized = True
        logger.info("Handwriting recognizer initialized successfully")
        
    async def extract_handwriting(
        self, 
        image: np.ndarray, 
        detected_texts: List[DetectedText]
    ) -> List[HandwritingResult]:
        """
        Extract and analyze handwriting from detected text regions
        
        Args:
            image: Input image
            detected_texts: Previously detected text regions
            
        Returns:
            List of HandwritingResult objects for handwritten text
        """
        if not self.initialized:
            await self.initialize()
            
        try:
            handwriting_results = []
            
            for text_region in detected_texts:
                # Extract text region from image
                text_crop = await self._extract_text_crop(image, text_region.bbox)
                if text_crop is None:
                    continue
                    
                # Classify as handwriting vs print
                is_handwriting, confidence = await self._classify_handwriting(text_crop, text_region)
                
                if is_handwriting and confidence >= self.min_handwriting_confidence:
                    # Perform detailed handwriting analysis
                    handwriting_result = await self._analyze_handwriting_details(
                        text_crop, text_region
                    )
                    
                    if handwriting_result:
                        handwriting_results.append(handwriting_result)
                        
                        # Update original text type
                        text_region.text_type = TextType.HANDWRITTEN
                        
            logger.info(f"Detected {len(handwriting_results)} handwriting regions")
            return handwriting_results
            
        except Exception as e:
            logger.error(f"Handwriting extraction failed: {e}")
            return []
            
    async def _extract_text_crop(
        self, 
        image: np.ndarray, 
        bbox: TextBoundingBox
    ) -> Optional[np.ndarray]:
        """Extract cropped text region from image"""
        try:
            # Add padding around text region
            padding = 10
            x1 = max(0, int(bbox.x1 - padding))
            y1 = max(0, int(bbox.y1 - padding))
            x2 = min(image.shape[1], int(bbox.x2 + padding))
            y2 = min(image.shape[0], int(bbox.y2 + padding))
            
            if x2 <= x1 or y2 <= y1:
                return None
                
            crop = image[y1:y2, x1:x2]
            
            # Ensure minimum size
            if crop.shape[0] < 20 or crop.shape[1] < 40:
                return None
                
            return crop
            
        except Exception as e:
            logger.error(f"Text crop extraction failed: {e}")
            return None
            
    async def _classify_handwriting(
        self, 
        text_crop: np.ndarray, 
        text_region: DetectedText
    ) -> Tuple[bool, float]:
        """
        Classify text as handwriting vs print
        
        Returns:
            Tuple of (is_handwriting: bool, confidence: float)
        """
        try:
            # Convert to grayscale
            if len(text_crop.shape) == 3:
                gray = cv2.cvtColor(text_crop, cv2.COLOR_BGR2GRAY)
            else:
                gray = text_crop.copy()
                
            # Apply threshold
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Extract features for handwriting detection
            features = await self._extract_handwriting_features(binary)
            
            # Classify based on features
            handwriting_score = await self._calculate_handwriting_score(features)
            
            is_handwriting = handwriting_score > 0.5
            confidence = abs(handwriting_score - 0.5) * 2  # Convert to 0-1 range
            
            return is_handwriting, confidence
            
        except Exception as e:
            logger.error(f"Handwriting classification failed: {e}")
            return False, 0.0
            
    async def _extract_handwriting_features(self, binary_image: np.ndarray) -> Dict[str, float]:
        """Extract features that distinguish handwriting from print"""
        features = {}
        
        try:
            # Find contours
            contours, _ = cv2.findContours(
                binary_image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            if not contours:
                return features
                
            # 1. Stroke width variation
            stroke_widths = []
            for contour in contours:
                # Approximate stroke width using contour area vs perimeter
                area = cv2.contourArea(contour)
                perimeter = cv2.arcLength(contour, True)
                if perimeter > 0:
                    stroke_width = area / perimeter
                    stroke_widths.append(stroke_width)
                    
            if stroke_widths:
                features['stroke_width_mean'] = np.mean(stroke_widths)
                features['stroke_width_std'] = np.std(stroke_widths)
                features['stroke_width_variance'] = features['stroke_width_std'] / features['stroke_width_mean'] if features['stroke_width_mean'] > 0 else 0
                
            # 2. Character spacing irregularity
            # Analyze horizontal distances between character regions
            char_centers = []
            for contour in contours:
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    char_centers.append(cx)
                    
            if len(char_centers) > 1:
                char_centers.sort()
                spacing = [char_centers[i+1] - char_centers[i] for i in range(len(char_centers)-1)]
                features['spacing_mean'] = np.mean(spacing)
                features['spacing_std'] = np.std(spacing)
                features['spacing_irregularity'] = features['spacing_std'] / features['spacing_mean'] if features['spacing_mean'] > 0 else 0
                
            # 3. Edge roughness (handwriting typically has rougher edges)
            edge_roughness = 0
            for contour in contours:
                # Calculate contour roughness using Douglas-Peucker approximation
                epsilon = 0.02 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)
                original_points = len(contour)
                simplified_points = len(approx)
                if original_points > 0:
                    roughness = (original_points - simplified_points) / original_points
                    edge_roughness += roughness
                    
            features['edge_roughness'] = edge_roughness / len(contours) if contours else 0
            
            # 4. Slant angle variation
            slant_angles = []
            for contour in contours:
                if len(contour) >= 5:  # Need at least 5 points for ellipse fitting
                    ellipse = cv2.fitEllipse(contour)
                    angle = ellipse[2]  # Angle of ellipse
                    slant_angles.append(angle)
                    
            if slant_angles:
                features['slant_angle_mean'] = np.mean(slant_angles)
                features['slant_angle_std'] = np.std(slant_angles)
                
            # 5. Curvature analysis
            total_curvature = 0
            for contour in contours:
                if len(contour) > 10:
                    # Calculate curvature at sample points
                    curve_samples = np.linspace(0, len(contour)-1, min(20, len(contour)), dtype=int)
                    for i in curve_samples:
                        if i > 0 and i < len(contour)-1:
                            p1 = contour[i-1][0]
                            p2 = contour[i][0]
                            p3 = contour[i+1][0]
                            
                            # Calculate curvature using three points
                            curvature = self._calculate_curvature(p1, p2, p3)
                            total_curvature += abs(curvature)
                            
            features['average_curvature'] = total_curvature / max(1, sum(len(c) for c in contours))
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            
        return features
        
    async def _calculate_handwriting_score(self, features: Dict[str, float]) -> float:
        """Calculate handwriting probability score from features"""
        score = 0.0
        
        try:
            # Stroke width variance (handwriting typically more variable)
            stroke_variance = features.get('stroke_width_variance', 0)
            if stroke_variance > self.stroke_width_variance_threshold:
                score += 0.25
                
            # Spacing irregularity (handwriting typically less uniform)
            spacing_irregularity = features.get('spacing_irregularity', 0)
            if spacing_irregularity > self.character_spacing_threshold:
                score += 0.20
                
            # Edge roughness (handwriting typically rougher)
            edge_roughness = features.get('edge_roughness', 0)
            if edge_roughness > 0.3:
                score += 0.20
                
            # Slant angle variation (handwriting typically more variable)
            slant_std = features.get('slant_angle_std', 0)
            if slant_std > self.slant_detection_sensitivity:
                score += 0.15
                
            # Curvature (handwriting typically more curved)
            curvature = features.get('average_curvature', 0)
            if curvature > 0.1:
                score += 0.20
                
        except Exception as e:
            logger.error(f"Handwriting score calculation failed: {e}")
            
        return min(1.0, score)  # Ensure score is between 0 and 1
        
    async def _analyze_handwriting_details(
        self, 
        text_crop: np.ndarray, 
        text_region: DetectedText
    ) -> Optional[HandwritingResult]:
        """Perform detailed analysis of confirmed handwriting"""
        try:
            # Convert to grayscale
            if len(text_crop.shape) == 3:
                gray = cv2.cvtColor(text_crop, cv2.COLOR_BGR2GRAY)
            else:
                gray = text_crop.copy()
                
            # Apply threshold
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Extract detailed features
            features = await self._extract_handwriting_features(binary)
            
            # Determine writing style
            writing_style = self._classify_writing_style(features)
            
            # Calculate legibility score
            legibility_score = self._calculate_legibility_score(features, binary)
            
            # Analyze spacing
            char_spacing = features.get('spacing_mean', 0.0)
            line_spacing = self._calculate_line_spacing(binary)
            
            # Calculate slant angle
            slant_angle = features.get('slant_angle_mean', 0.0)
            
            # Estimate pressure variation (simplified)
            pressure_variation = features.get('stroke_width_variance', 0.0)
            
            return HandwritingResult(
                text=text_region.text,
                bbox=text_region.bbox,
                confidence=text_region.confidence,
                writing_style=writing_style,
                legibility_score=legibility_score,
                character_spacing=char_spacing,
                line_spacing=line_spacing,
                slant_angle=slant_angle,
                pressure_variation=pressure_variation
            )
            
        except Exception as e:
            logger.error(f"Handwriting detail analysis failed: {e}")
            return None
            
    def _classify_writing_style(self, features: Dict[str, float]) -> str:
        """Classify handwriting style as cursive, print, or mixed"""
        try:
            curvature = features.get('average_curvature', 0)
            spacing_std = features.get('spacing_std', 0)
            
            if curvature > 0.15 and spacing_std < 5:
                return "cursive"
            elif curvature < 0.05 and spacing_std > 10:
                return "print"  
            else:
                return "mixed"
                
        except Exception as e:
            logger.error(f"Writing style classification failed: {e}")
            return "mixed"
            
    def _calculate_legibility_score(
        self, 
        features: Dict[str, float], 
        binary_image: np.ndarray
    ) -> float:
        """Calculate legibility score based on various factors"""
        try:
            score = 1.0
            
            # Penalize high stroke width variation (inconsistent thickness)
            stroke_variance = features.get('stroke_width_variance', 0)
            if stroke_variance > 0.5:
                score -= 0.2
                
            # Penalize excessive spacing irregularity
            spacing_irregularity = features.get('spacing_irregularity', 0)
            if spacing_irregularity > 1.0:
                score -= 0.2
                
            # Penalize extreme slant variation
            slant_std = features.get('slant_angle_std', 0)
            if slant_std > 15:
                score -= 0.15
                
            # Check for broken characters (low connectivity)
            connectivity_score = self._analyze_character_connectivity(binary_image)
            score *= connectivity_score
            
            # Ensure score is between 0 and 1
            return max(0.0, min(1.0, score))
            
        except Exception as e:
            logger.error(f"Legibility score calculation failed: {e}")
            return 0.5
            
    def _calculate_line_spacing(self, binary_image: np.ndarray) -> float:
        """Calculate average line spacing in handwriting"""
        try:
            # Find horizontal projection (sum of pixels in each row)
            horizontal_projection = np.sum(binary_image, axis=1)
            
            # Find text lines (peaks in projection)
            line_positions = []
            in_line = False
            line_start = 0
            
            for i, projection in enumerate(horizontal_projection):
                if projection > 0 and not in_line:
                    line_start = i
                    in_line = True
                elif projection == 0 and in_line:
                    line_center = (line_start + i) / 2
                    line_positions.append(line_center)
                    in_line = False
                    
            # Calculate spacing between consecutive lines
            if len(line_positions) > 1:
                spacings = [line_positions[i+1] - line_positions[i] for i in range(len(line_positions)-1)]
                return np.mean(spacings)
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Line spacing calculation failed: {e}")
            return 0.0
            
    def _analyze_character_connectivity(self, binary_image: np.ndarray) -> float:
        """Analyze how well characters are connected (for legibility)"""
        try:
            # Find connected components
            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
                binary_image, connectivity=8
            )
            
            # Exclude background (label 0)
            component_areas = [stats[i, cv2.CC_STAT_AREA] for i in range(1, num_labels)]
            
            if not component_areas:
                return 0.0
                
            # Calculate connectivity score based on component size distribution
            total_area = sum(component_areas)
            large_components = sum(1 for area in component_areas if area > total_area * 0.1)
            
            # Higher score for fewer, larger components (better connectivity)
            connectivity_score = large_components / len(component_areas) if component_areas else 0
            
            return min(1.0, connectivity_score * 2)  # Scale to 0-1 range
            
        except Exception as e:
            logger.error(f"Character connectivity analysis failed: {e}")
            return 0.5
            
    def _calculate_curvature(self, p1: Tuple[int, int], p2: Tuple[int, int], p3: Tuple[int, int]) -> float:
        """Calculate curvature at point p2 using three consecutive points"""
        try:
            # Convert to numpy arrays for easier calculation
            p1, p2, p3 = np.array(p1), np.array(p2), np.array(p3)
            
            # Calculate vectors
            v1 = p2 - p1
            v2 = p3 - p2
            
            # Calculate lengths
            len1 = np.linalg.norm(v1)
            len2 = np.linalg.norm(v2)
            
            if len1 == 0 or len2 == 0:
                return 0.0
                
            # Calculate angle between vectors
            cos_angle = np.dot(v1, v2) / (len1 * len2)
            cos_angle = max(-1, min(1, cos_angle))  # Clamp to valid range
            
            angle = np.arccos(cos_angle)
            
            # Curvature is related to the change in direction
            return angle / ((len1 + len2) / 2)
            
        except Exception as e:
            logger.error(f"Curvature calculation failed: {e}")
            return 0.0
            
    def get_handwriting_statistics(self, handwriting_results: List[HandwritingResult]) -> Dict[str, any]:
        """Get statistics about detected handwriting"""
        if not handwriting_results:
            return {"total_handwriting": 0}
            
        stats = {
            "total_handwriting": len(handwriting_results),
            "writing_styles": {},
            "average_legibility": 0.0,
            "average_character_spacing": 0.0,
            "average_line_spacing": 0.0,
            "average_slant_angle": 0.0,
            "average_pressure_variation": 0.0
        }
        
        # Count writing styles
        for result in handwriting_results:
            style = result.writing_style
            stats["writing_styles"][style] = stats["writing_styles"].get(style, 0) + 1
            
        # Calculate averages
        stats["average_legibility"] = sum(r.legibility_score for r in handwriting_results) / len(handwriting_results)
        stats["average_character_spacing"] = sum(r.character_spacing for r in handwriting_results) / len(handwriting_results)
        stats["average_line_spacing"] = sum(r.line_spacing for r in handwriting_results) / len(handwriting_results)
        stats["average_slant_angle"] = sum(r.slant_angle for r in handwriting_results) / len(handwriting_results)
        stats["average_pressure_variation"] = sum(r.pressure_variation for r in handwriting_results) / len(handwriting_results)
        
        return stats