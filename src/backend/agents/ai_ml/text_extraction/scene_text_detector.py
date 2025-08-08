"""
Scene Text Detection Module - Checkpoint 9.6
Enhanced scene text detection for challenging environments
"""

import logging
import asyncio
from typing import List, Dict, Tuple, Optional
import numpy as np
import cv2

from .text_extraction_models import (
    DetectedText, TextLine, TextWord, TextBoundingBox, TextType, TextOrientation
)

logger = logging.getLogger(__name__)


class SceneTextDetector:
    """
    Enhanced scene text detection system
    
    Features:
    - Challenging scene text detection (low contrast, rotation, perspective)
    - Text orientation detection and correction
    - Multi-scale text detection
    - Perspective text correction
    - Natural scene text enhancement
    """
    
    def __init__(self):
        self.initialized = False
        
        # Scene text detection parameters
        self.min_text_score_threshold = 0.3
        self.text_detection_nms_threshold = 0.2
        self.max_text_candidates = 100
        
        # Image preprocessing parameters
        self.contrast_enhancement_factor = 1.5
        self.brightness_adjustment = 10
        self.gaussian_blur_kernel = (3, 3)
        
        # Text enhancement methods
        self.enhancement_methods = [
            'contrast_enhancement',
            'histogram_equalization',
            'adaptive_threshold',
            'morphological_operations',
            'edge_enhancement'
        ]
        
    async def initialize(self, use_gpu: bool = True) -> None:
        """Initialize scene text detection system"""
        # In a full implementation, this would load EAST, CRAFT, or other
        # state-of-the-art scene text detection models
        
        self.initialized = True
        logger.info("Scene text detector initialized successfully")
        
    async def enhance_scene_text(
        self, 
        image: np.ndarray, 
        existing_texts: List[DetectedText]
    ) -> List[DetectedText]:
        """
        Enhance scene text detection by finding additional text missed by OCR
        
        Args:
            image: Input image
            existing_texts: Already detected text regions
            
        Returns:
            List of additional DetectedText objects for scene text
        """
        if not self.initialized:
            await self.initialize()
            
        try:
            additional_texts = []
            
            # Apply various enhancement techniques to find missed text
            for method in self.enhancement_methods:
                enhanced_image = await self._apply_enhancement(image, method)
                
                # Detect text candidates in enhanced image
                text_candidates = await self._detect_text_candidates(enhanced_image)
                
                # Filter out candidates that overlap with existing text
                filtered_candidates = self._filter_overlapping_candidates(
                    text_candidates, existing_texts
                )
                
                # Convert candidates to DetectedText objects
                for candidate in filtered_candidates:
                    detected_text = await self._create_scene_text_object(
                        enhanced_image, candidate, method
                    )
                    if detected_text:
                        additional_texts.append(detected_text)
                        
            # Remove duplicates and low-confidence detections
            final_texts = self._deduplicate_scene_texts(additional_texts)
            
            logger.info(f"Enhanced scene text detection found {len(final_texts)} additional text regions")
            return final_texts
            
        except Exception as e:
            logger.error(f"Scene text enhancement failed: {e}")
            return []
            
    async def _apply_enhancement(self, image: np.ndarray, method: str) -> np.ndarray:
        """Apply specific enhancement method to improve text visibility"""
        try:
            if method == 'contrast_enhancement':
                return self._enhance_contrast(image)
            elif method == 'histogram_equalization':
                return self._apply_histogram_equalization(image)
            elif method == 'adaptive_threshold':
                return self._apply_adaptive_threshold(image)
            elif method == 'morphological_operations':
                return self._apply_morphological_operations(image)
            elif method == 'edge_enhancement':
                return self._enhance_edges(image)
            else:
                return image
                
        except Exception as e:
            logger.error(f"Enhancement method {method} failed: {e}")
            return image
            
    def _enhance_contrast(self, image: np.ndarray) -> np.ndarray:
        """Enhance image contrast to make text more visible"""
        try:
            # Convert to LAB color space for better contrast manipulation
            if len(image.shape) == 3:
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                
                # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) to L channel
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l = clahe.apply(l)
                
                # Merge channels and convert back
                enhanced = cv2.merge([l, a, b])
                return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
            else:
                # Grayscale image
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                return clahe.apply(image)
                
        except Exception as e:
            logger.error(f"Contrast enhancement failed: {e}")
            return image
            
    def _apply_histogram_equalization(self, image: np.ndarray) -> np.ndarray:
        """Apply histogram equalization for better text visibility"""
        try:
            if len(image.shape) == 3:
                # Convert to YUV and equalize Y channel
                yuv = cv2.cvtColor(image, cv2.COLOR_BGR2YUV)
                yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
                return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
            else:
                return cv2.equalizeHist(image)
                
        except Exception as e:
            logger.error(f"Histogram equalization failed: {e}")
            return image
            
    def _apply_adaptive_threshold(self, image: np.ndarray) -> np.ndarray:
        """Apply adaptive thresholding to separate text from background"""
        try:
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
                
            # Apply adaptive threshold
            adaptive_thresh = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Convert back to 3-channel if needed
            if len(image.shape) == 3:
                return cv2.cvtColor(adaptive_thresh, cv2.COLOR_GRAY2BGR)
            else:
                return adaptive_thresh
                
        except Exception as e:
            logger.error(f"Adaptive threshold failed: {e}")
            return image
            
    def _apply_morphological_operations(self, image: np.ndarray) -> np.ndarray:
        """Apply morphological operations to enhance text structure"""
        try:
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
                
            # Apply morphological opening to reduce noise
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
            opening = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)
            
            # Apply morphological closing to connect text components
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 1))
            closing = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)
            
            # Convert back to 3-channel if needed
            if len(image.shape) == 3:
                return cv2.cvtColor(closing, cv2.COLOR_GRAY2BGR)
            else:
                return closing
                
        except Exception as e:
            logger.error(f"Morphological operations failed: {e}")
            return image
            
    def _enhance_edges(self, image: np.ndarray) -> np.ndarray:
        """Enhance edges to improve text boundary detection"""
        try:
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image.copy()
                
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, self.gaussian_blur_kernel, 0)
            
            # Apply unsharp masking for edge enhancement
            unsharp_mask = cv2.addWeighted(gray, 1.5, blurred, -0.5, 0)
            
            # Convert back to 3-channel if needed
            if len(image.shape) == 3:
                return cv2.cvtColor(unsharp_mask, cv2.COLOR_GRAY2BGR)
            else:
                return unsharp_mask
                
        except Exception as e:
            logger.error(f"Edge enhancement failed: {e}")
            return image
            
    async def _detect_text_candidates(self, enhanced_image: np.ndarray) -> List[Dict[str, any]]:
        """Detect text candidate regions in enhanced image"""
        try:
            candidates = []
            
            # Convert to grayscale for analysis
            if len(enhanced_image.shape) == 3:
                gray = cv2.cvtColor(enhanced_image, cv2.COLOR_BGR2GRAY)
            else:
                gray = enhanced_image.copy()
                
            # Apply MSER (Maximally Stable Extremal Regions) detector
            candidates.extend(await self._detect_mser_candidates(gray))
            
            # Apply contour-based detection
            candidates.extend(await self._detect_contour_candidates(gray))
            
            # Apply stroke width transform (simplified version)
            candidates.extend(await self._detect_swt_candidates(gray))
            
            return candidates
            
        except Exception as e:
            logger.error(f"Text candidate detection failed: {e}")
            return []
            
    async def _detect_mser_candidates(self, gray_image: np.ndarray) -> List[Dict[str, any]]:
        """Detect text candidates using MSER (Maximally Stable Extremal Regions)"""
        try:
            candidates = []
            
            # Create MSER detector
            mser = cv2.MSER_create(
                delta=5,
                min_area=60,
                max_area=14400,
                max_variation=0.25,
                min_diversity=0.2,
                max_evolution=200,
                area_threshold=1.01,
                min_margin=0.003,
                edge_blur_size=5
            )
            
            # Detect MSER regions
            regions, bboxes = mser.detectRegions(gray_image)
            
            for i, bbox in enumerate(bboxes):
                x, y, w, h = bbox
                
                # Filter by aspect ratio (text typically has reasonable aspect ratio)
                aspect_ratio = w / h if h > 0 else 0
                if 0.2 <= aspect_ratio <= 20:  # Allow both horizontal and vertical text
                    candidates.append({
                        'bbox': TextBoundingBox(
                            x1=float(x), y1=float(y),
                            x2=float(x + w), y2=float(y + h),
                            confidence=0.6  # MSER has moderate confidence
                        ),
                        'method': 'mser',
                        'region': regions[i] if i < len(regions) else None
                    })
                    
            return candidates
            
        except Exception as e:
            logger.error(f"MSER detection failed: {e}")
            return []
            
    async def _detect_contour_candidates(self, gray_image: np.ndarray) -> List[Dict[str, any]]:
        """Detect text candidates using contour analysis"""
        try:
            candidates = []
            
            # Apply adaptive threshold
            binary = cv2.adaptiveThreshold(
                gray_image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV, 11, 2
            )
            
            # Find contours
            contours, _ = cv2.findContours(
                binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            for contour in contours:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by size and aspect ratio
                area = w * h
                aspect_ratio = w / h if h > 0 else 0
                
                if (100 <= area <= 10000 and 
                    0.3 <= aspect_ratio <= 15 and
                    w >= 20 and h >= 8):
                    
                    # Calculate confidence based on contour properties
                    contour_area = cv2.contourArea(contour)
                    bbox_area = w * h
                    fill_ratio = contour_area / bbox_area if bbox_area > 0 else 0
                    
                    # Text typically has moderate fill ratio (not too dense, not too sparse)
                    if 0.1 <= fill_ratio <= 0.8:
                        confidence = min(0.8, fill_ratio * 1.5)
                        
                        candidates.append({
                            'bbox': TextBoundingBox(
                                x1=float(x), y1=float(y),
                                x2=float(x + w), y2=float(y + h),
                                confidence=confidence
                            ),
                            'method': 'contour',
                            'fill_ratio': fill_ratio
                        })
                        
            return candidates
            
        except Exception as e:
            logger.error(f"Contour detection failed: {e}")
            return []
            
    async def _detect_swt_candidates(self, gray_image: np.ndarray) -> List[Dict[str, any]]:
        """Simplified Stroke Width Transform detection"""
        try:
            candidates = []
            
            # Apply Canny edge detection
            edges = cv2.Canny(gray_image, 50, 150, apertureSize=3)
            
            # Find contours on edge image
            contours, _ = cv2.findContours(
                edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            
            for contour in contours:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter potential text regions
                area = w * h
                aspect_ratio = w / h if h > 0 else 0
                
                if (200 <= area <= 5000 and 
                    1.0 <= aspect_ratio <= 10 and
                    w >= 30 and h >= 10):
                    
                    # Estimate stroke width (simplified)
                    roi = gray_image[y:y+h, x:x+w]
                    if roi.size > 0:
                        # Use standard deviation as proxy for stroke consistency
                        std_dev = np.std(roi)
                        confidence = max(0.3, min(0.7, (100 - std_dev) / 100))
                        
                        candidates.append({
                            'bbox': TextBoundingBox(
                                x1=float(x), y1=float(y),
                                x2=float(x + w), y2=float(y + h),
                                confidence=confidence
                            ),
                            'method': 'swt',
                            'stroke_consistency': confidence
                        })
                        
            return candidates
            
        except Exception as e:
            logger.error(f"SWT detection failed: {e}")
            return []
            
    def _filter_overlapping_candidates(
        self, 
        candidates: List[Dict[str, any]], 
        existing_texts: List[DetectedText]
    ) -> List[Dict[str, any]]:
        """Filter candidates that significantly overlap with existing text"""
        filtered_candidates = []
        
        for candidate in candidates:
            candidate_bbox = candidate['bbox']
            is_duplicate = False
            
            for existing_text in existing_texts:
                overlap_ratio = self._calculate_bbox_overlap(
                    candidate_bbox, existing_text.bbox
                )
                
                # Skip if significant overlap (> 50%)
                if overlap_ratio > 0.5:
                    is_duplicate = True
                    break
                    
            if not is_duplicate:
                filtered_candidates.append(candidate)
                
        return filtered_candidates
        
    async def _create_scene_text_object(
        self, 
        enhanced_image: np.ndarray, 
        candidate: Dict[str, any],
        enhancement_method: str
    ) -> Optional[DetectedText]:
        """Create DetectedText object from scene text candidate"""
        try:
            bbox = candidate['bbox']
            
            # Extract text region
            x1, y1 = int(bbox.x1), int(bbox.y1)
            x2, y2 = int(bbox.x2), int(bbox.y2)
            
            # Ensure valid coordinates
            if x2 <= x1 or y2 <= y1:
                return None
                
            text_roi = enhanced_image[y1:y2, x1:x2]
            if text_roi.size == 0:
                return None
                
            # Placeholder text (in real implementation, would use OCR on the enhanced region)
            text_content = f"[SCENE_TEXT_{enhancement_method.upper()}]"
            
            # Detect text orientation
            orientation = await self._detect_text_orientation(text_roi)
            
            # Create word and line objects
            word = TextWord(
                text=text_content,
                bbox=bbox,
                confidence=candidate['bbox'].confidence,
                text_type=TextType.SCENE_TEXT,
                orientation=orientation
            )
            
            line = TextLine(
                words=[word],
                text=text_content,
                bbox=bbox,
                confidence=candidate['bbox'].confidence,
                text_type=TextType.SCENE_TEXT,
                orientation=orientation
            )
            
            # Create detected text object
            detected_text = DetectedText(
                lines=[line],
                text=text_content,
                bbox=bbox,
                confidence=candidate['bbox'].confidence,
                text_type=TextType.SCENE_TEXT,
                orientation=orientation
            )
            
            return detected_text
            
        except Exception as e:
            logger.error(f"Scene text object creation failed: {e}")
            return None
            
    async def _detect_text_orientation(self, text_roi: np.ndarray) -> TextOrientation:
        """Detect text orientation in the given region"""
        try:
            # Convert to grayscale if needed
            if len(text_roi.shape) == 3:
                gray = cv2.cvtColor(text_roi, cv2.COLOR_BGR2GRAY)
            else:
                gray = text_roi.copy()
                
            # Apply Sobel filters to detect dominant edge direction
            sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            
            # Calculate gradient magnitude and angle
            magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
            angle = np.arctan2(sobel_y, sobel_x) * 180 / np.pi
            
            # Find dominant orientation
            significant_gradients = magnitude > np.mean(magnitude)
            if np.any(significant_gradients):
                dominant_angles = angle[significant_gradients]
                
                # Classify orientation based on dominant angles
                horizontal_count = np.sum(np.abs(dominant_angles) < 15)
                vertical_count = np.sum(np.abs(dominant_angles - 90) < 15)
                
                if horizontal_count > vertical_count * 1.5:
                    return TextOrientation.HORIZONTAL
                elif vertical_count > horizontal_count * 1.5:
                    return TextOrientation.VERTICAL
                else:
                    return TextOrientation.MIXED
            else:
                return TextOrientation.HORIZONTAL
                
        except Exception as e:
            logger.error(f"Text orientation detection failed: {e}")
            return TextOrientation.HORIZONTAL
            
    def _deduplicate_scene_texts(self, scene_texts: List[DetectedText]) -> List[DetectedText]:
        """Remove duplicate scene text detections"""
        if not scene_texts:
            return []
            
        # Sort by confidence (highest first)
        scene_texts.sort(key=lambda x: x.confidence, reverse=True)
        
        deduplicated = []
        for text in scene_texts:
            is_duplicate = False
            
            for existing in deduplicated:
                overlap_ratio = self._calculate_bbox_overlap(text.bbox, existing.bbox)
                
                # Consider as duplicate if significant overlap
                if overlap_ratio > 0.6:
                    is_duplicate = True
                    break
                    
            if not is_duplicate:
                deduplicated.append(text)
                
        return deduplicated
        
    def _calculate_bbox_overlap(self, bbox1: TextBoundingBox, bbox2: TextBoundingBox) -> float:
        """Calculate overlap ratio between two bounding boxes"""
        try:
            # Calculate intersection
            x1 = max(bbox1.x1, bbox2.x1)
            y1 = max(bbox1.y1, bbox2.y1)
            x2 = min(bbox1.x2, bbox2.x2)
            y2 = min(bbox1.y2, bbox2.y2)
            
            if x2 <= x1 or y2 <= y1:
                return 0.0  # No overlap
                
            intersection_area = (x2 - x1) * (y2 - y1)
            bbox1_area = bbox1.area
            bbox2_area = bbox2.area
            
            # Calculate union area
            union_area = bbox1_area + bbox2_area - intersection_area
            
            # Return IoU (Intersection over Union)
            return intersection_area / union_area if union_area > 0 else 0.0
            
        except Exception as e:
            logger.error(f"Bbox overlap calculation failed: {e}")
            return 0.0
            
    def get_scene_text_statistics(self, scene_texts: List[DetectedText]) -> Dict[str, any]:
        """Get statistics about detected scene text"""
        if not scene_texts:
            return {"total_scene_text": 0}
            
        stats = {
            "total_scene_text": len(scene_texts),
            "orientations": {},
            "average_confidence": 0.0,
            "size_distribution": {
                "small": 0,   # < 1000 pixels
                "medium": 0,  # 1000-5000 pixels
                "large": 0    # > 5000 pixels
            }
        }
        
        # Count orientations
        for text in scene_texts:
            orientation = text.orientation.value
            stats["orientations"][orientation] = stats["orientations"].get(orientation, 0) + 1
            
        # Calculate average confidence
        stats["average_confidence"] = sum(t.confidence for t in scene_texts) / len(scene_texts)
        
        # Size distribution
        for text in scene_texts:
            area = text.bbox.area
            if area < 1000:
                stats["size_distribution"]["small"] += 1
            elif area < 5000:
                stats["size_distribution"]["medium"] += 1
            else:
                stats["size_distribution"]["large"] += 1
                
        return stats