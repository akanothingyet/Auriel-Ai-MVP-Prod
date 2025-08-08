"""
Visual Consistency Analysis System
Claude #5 - Checkpoint 8.4: Logo, colors, fonts consistency analysis

Advanced visual consistency analysis with logo detection, color palette validation,
font recognition, and style coherence measurement across video content.
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Set
import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import silhouette_score
import torch
import torchvision.transforms as transforms
from PIL import Image, ImageFont, ImageDraw
import pytesseract
from datetime import datetime
import hashlib
from scipy import spatial
from collections import Counter, defaultdict
import webcolors

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class VisualElement:
    """Individual visual element detected in frame"""
    element_type: str  # 'logo', 'text', 'color_region', 'shape'
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    properties: Dict[str, Any]
    confidence: float
    frame_number: int

@dataclass
class ConsistencyMetrics:
    """Visual consistency analysis metrics"""
    color_consistency: float
    logo_consistency: float
    font_consistency: float
    layout_consistency: float
    style_consistency: float
    overall_consistency: float
    variations: List[Dict[str, Any]]
    dominant_elements: Dict[str, List[Dict]]
    inconsistency_alerts: List[Dict[str, Any]]

class VisualConsistencyAnalyzer:
    """Advanced visual consistency analysis system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize visual consistency analyzer
        
        Args:
            config: Configuration parameters
        """
        self.config = config or {}
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Analysis parameters
        self.color_tolerance = self.config.get('color_tolerance', 20)
        self.logo_match_threshold = self.config.get('logo_match_threshold', 0.75)
        self.consistency_threshold = self.config.get('consistency_threshold', 0.8)
        
        # Initialize analysis components
        self._setup_color_analysis()
        self._setup_logo_detection()
        self._setup_font_analysis()
        self._setup_layout_analysis()
        
        # Storage for consistency tracking
        self.element_history = []
        self.color_palette_history = []
        self.logo_detections_history = []
        self.font_usage_history = []
        self.layout_patterns_history = []
        
        logger.info("Visual Consistency Analyzer initialized")
    
    def _setup_color_analysis(self):
        """Setup advanced color analysis system"""
        # Color space conversion matrices
        self.color_spaces = ['RGB', 'HSV', 'LAB']
        self.palette_size = self.config.get('palette_size', 8)
        
        # Color naming system for better consistency tracking
        self.css_colors = {
            'violet': (138, 92, 246),
            'purple': (124, 58, 237),
            'indigo': (109, 40, 217),
            'blue': (59, 130, 246),
            'teal': (20, 184, 166),
            'green': (34, 197, 94),
            'yellow': (245, 158, 11),
            'orange': (249, 115, 22),
            'red': (239, 68, 68),
            'pink': (236, 72, 153),
            'gray': (107, 114, 128),
            'black': (0, 0, 0),
            'white': (255, 255, 255)
        }
    
    def _setup_logo_detection(self):
        """Setup logo detection and tracking system"""
        # Template matching parameters
        self.template_methods = [
            cv2.TM_CCOEFF_NORMED,
            cv2.TM_CCORR_NORMED,
            cv2.TM_SQDIFF_NORMED
        ]
        
        # Feature-based detection (SIFT/ORB)
        self.feature_detector = cv2.SIFT_create() if hasattr(cv2, 'SIFT_create') else cv2.ORB_create()
        self.feature_matcher = cv2.BFMatcher()
        
        # Logo templates storage
        self.logo_templates = []
        self.logo_features = []
    
    def _setup_font_analysis(self):
        """Setup font detection and consistency analysis"""
        # Font analysis parameters
        self.font_size_bins = [8, 12, 16, 20, 24, 28, 32, 48, 64]
        self.font_styles = ['regular', 'bold', 'italic', 'underline']
        
        # Text detection configuration
        self.text_confidence_threshold = 60
    
    def _setup_layout_analysis(self):
        """Setup layout pattern analysis"""
        # Layout grid analysis
        self.grid_divisions = [(3, 3), (4, 3), (4, 4), (5, 4)]
        
        # Composition rules
        self.composition_rules = [
            'rule_of_thirds',
            'golden_ratio',
            'center_composition',
            'symmetry'
        ]
    
    def analyze_frame(self, frame: np.ndarray, frame_number: int = 0) -> Dict[str, Any]:
        """
        Analyze single frame for visual elements and consistency
        
        Args:
            frame: Input video frame
            frame_number: Frame number for tracking
            
        Returns:
            Dictionary with visual analysis results
        """
        try:
            # Extract visual elements
            color_elements = self._extract_color_elements(frame)
            logo_elements = self._extract_logo_elements(frame)
            text_elements = self._extract_text_elements(frame)
            layout_elements = self._extract_layout_elements(frame)
            
            # Store elements in history
            frame_elements = {
                'frame_number': frame_number,
                'colors': color_elements,
                'logos': logo_elements,
                'text': text_elements,
                'layout': layout_elements,
                'timestamp': datetime.now().isoformat()
            }
            
            self.element_history.append(frame_elements)
            
            # Calculate consistency if we have enough history
            consistency_metrics = None
            if len(self.element_history) > 1:
                consistency_metrics = self._calculate_consistency_metrics()
            
            return {
                'frame_elements': frame_elements,
                'consistency_metrics': consistency_metrics,
                'visual_summary': self._generate_visual_summary(frame_elements)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing frame {frame_number}: {e}")
            return {'error': str(e)}
    
    def _extract_color_elements(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Extract and analyze color elements from frame"""
        try:
            # Convert to different color spaces for analysis
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            frame_lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            
            # Extract dominant colors using multiple methods
            dominant_colors = []
            
            # Method 1: K-means clustering
            pixels = frame_rgb.reshape(-1, 3)
            kmeans = KMeans(n_clusters=self.palette_size, random_state=42, n_init=10)
            kmeans.fit(pixels)
            
            colors = kmeans.cluster_centers_.astype(int)
            percentages = np.bincount(kmeans.labels_) / len(kmeans.labels_)
            
            for i, color in enumerate(colors):
                # Find closest CSS color name
                closest_color_name = self._find_closest_color_name(color)
                
                dominant_colors.append({
                    'rgb': color.tolist(),
                    'hsv': self._rgb_to_hsv(color),
                    'percentage': float(percentages[i]),
                    'color_name': closest_color_name,
                    'hex': '#{:02x}{:02x}{:02x}'.format(color[0], color[1], color[2])
                })
            
            # Sort by percentage
            dominant_colors.sort(key=lambda x: x['percentage'], reverse=True)
            
            # Analyze color harmony
            harmony_score = self._calculate_color_harmony(colors)
            
            # Color temperature analysis
            avg_temperature = self._calculate_color_temperature(colors, percentages)
            
            return {
                'dominant_colors': dominant_colors,
                'color_count': len(dominant_colors),
                'color_harmony_score': harmony_score,
                'color_temperature': avg_temperature,
                'color_diversity': self._calculate_color_diversity(colors)
            }
            
        except Exception as e:
            logger.error(f"Color extraction error: {e}")
            return {'error': str(e)}
    
    def _extract_logo_elements(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Extract and detect logo elements from frame"""
        try:
            logo_detections = []
            
            # Template matching for known logos
            for template_info in self.logo_templates:
                template = template_info['image']
                
                for method in self.template_methods:
                    result = cv2.matchTemplate(frame, template, method)
                    
                    # Find matches above threshold
                    if method == cv2.TM_SQDIFF_NORMED:
                        locations = np.where(result <= (1 - self.logo_match_threshold))
                    else:
                        locations = np.where(result >= self.logo_match_threshold)
                    
                    for pt in zip(*locations[::-1]):
                        h, w = template.shape[:2]
                        confidence = float(result[pt[1], pt[0]])
                        
                        logo_detections.append({
                            'template_name': template_info['name'],
                            'bbox': (pt[0], pt[1], w, h),
                            'confidence': confidence,
                            'method': method,
                            'size_ratio': (w * h) / (frame.shape[0] * frame.shape[1])
                        })
            
            # Feature-based logo detection
            if self.feature_detector:
                keypoints, descriptors = self.feature_detector.detectAndCompute(frame, None)
                
                if descriptors is not None:
                    for logo_feature in self.logo_features:
                        matches = self.feature_matcher.knnMatch(
                            descriptors, logo_feature['descriptors'], k=2
                        )
                        
                        # Apply ratio test
                        good_matches = []
                        for match_pair in matches:
                            if len(match_pair) == 2:
                                m, n = match_pair
                                if m.distance < 0.7 * n.distance:
                                    good_matches.append(m)
                        
                        if len(good_matches) > 10:  # Minimum matches for logo detection
                            logo_detections.append({
                                'template_name': logo_feature['name'],
                                'feature_matches': len(good_matches),
                                'confidence': min(1.0, len(good_matches) / 50.0),
                                'detection_method': 'feature_based'
                            })
            
            # Remove duplicate detections
            logo_detections = self._remove_duplicate_detections(logo_detections)
            
            return logo_detections
            
        except Exception as e:
            logger.error(f"Logo extraction error: {e}")
            return []
    
    def _extract_text_elements(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Extract and analyze text elements from frame"""
        try:
            # Convert to grayscale for better OCR
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Get detailed OCR data
            ocr_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
            
            text_elements = []
            
            for i in range(len(ocr_data['text'])):
                confidence = int(ocr_data['conf'][i])
                
                if confidence > self.text_confidence_threshold:
                    text = ocr_data['text'][i].strip()
                    
                    if text:
                        # Extract text properties
                        bbox = (
                            ocr_data['left'][i],
                            ocr_data['top'][i],
                            ocr_data['width'][i],
                            ocr_data['height'][i]
                        )
                        
                        # Estimate font properties
                        font_size = self._estimate_font_size(bbox[3])  # Height-based estimation
                        font_properties = self._analyze_font_properties(gray, bbox)
                        
                        text_elements.append({
                            'text': text,
                            'bbox': bbox,
                            'confidence': confidence,
                            'font_size_category': font_size,
                            'font_properties': font_properties,
                            'text_length': len(text),
                            'word_count': len(text.split()),
                            'position': self._categorize_text_position(bbox, frame.shape)
                        })
            
            # Analyze text layout patterns
            text_layout_score = self._analyze_text_layout(text_elements, frame.shape)
            
            return {
                'text_elements': text_elements,
                'text_count': len(text_elements),
                'total_characters': sum(elem['text_length'] for elem in text_elements),
                'layout_score': text_layout_score,
                'font_diversity': self._calculate_font_diversity(text_elements)
            }
            
        except Exception as e:
            logger.error(f"Text extraction error: {e}")
            return {'error': str(e)}
    
    def _extract_layout_elements(self, frame: np.ndarray) -> Dict[str, Any]:
        """Extract and analyze layout composition elements"""
        try:
            h, w = frame.shape[:2]
            
            # Edge detection for layout analysis
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours for shape analysis
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Analyze major shapes and regions
            major_regions = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > (w * h) * 0.01:  # At least 1% of frame
                    rect = cv2.boundingRect(contour)
                    major_regions.append({
                        'bbox': rect,
                        'area': area,
                        'area_ratio': area / (w * h),
                        'aspect_ratio': rect[2] / rect[3] if rect[3] > 0 else 0
                    })
            
            # Composition rule analysis
            composition_scores = {}
            
            # Rule of thirds
            composition_scores['rule_of_thirds'] = self._check_rule_of_thirds(major_regions, w, h)
            
            # Symmetry analysis
            composition_scores['symmetry'] = self._check_symmetry(frame)
            
            # Balance analysis
            composition_scores['balance'] = self._check_visual_balance(major_regions, w, h)
            
            # Grid alignment
            composition_scores['grid_alignment'] = self._check_grid_alignment(major_regions, w, h)
            
            return {
                'major_regions': major_regions,
                'region_count': len(major_regions),
                'composition_scores': composition_scores,
                'overall_layout_score': np.mean(list(composition_scores.values())),
                'layout_complexity': len(major_regions) / ((w * h) / 10000)  # Normalized complexity
            }
            
        except Exception as e:
            logger.error(f"Layout extraction error: {e}")
            return {'error': str(e)}
    
    def _calculate_consistency_metrics(self) -> ConsistencyMetrics:
        """Calculate comprehensive consistency metrics across all frames"""
        try:
            if len(self.element_history) < 2:
                return None
            
            # Color consistency analysis
            color_consistency = self._analyze_color_consistency()
            
            # Logo consistency analysis
            logo_consistency = self._analyze_logo_consistency()
            
            # Font consistency analysis
            font_consistency = self._analyze_font_consistency()
            
            # Layout consistency analysis
            layout_consistency = self._analyze_layout_consistency()
            
            # Overall style consistency
            style_consistency = self._analyze_style_consistency()
            
            # Calculate overall consistency score
            overall_consistency = np.mean([
                color_consistency['score'],
                logo_consistency['score'],
                font_consistency['score'],
                layout_consistency['score'],
                style_consistency['score']
            ])
            
            # Identify variations and inconsistencies
            variations = self._identify_variations()
            inconsistency_alerts = self._generate_inconsistency_alerts()
            
            # Find dominant elements across all frames
            dominant_elements = self._find_dominant_elements()
            
            return ConsistencyMetrics(
                color_consistency=color_consistency['score'],
                logo_consistency=logo_consistency['score'],
                font_consistency=font_consistency['score'],
                layout_consistency=layout_consistency['score'],
                style_consistency=style_consistency['score'],
                overall_consistency=overall_consistency,
                variations=variations,
                dominant_elements=dominant_elements,
                inconsistency_alerts=inconsistency_alerts
            )
            
        except Exception as e:
            logger.error(f"Consistency calculation error: {e}")
            return None
    
    def _analyze_color_consistency(self) -> Dict[str, Any]:
        """Analyze color consistency across frames"""
        try:
            all_colors = []
            color_usage_patterns = defaultdict(list)
            
            for frame_data in self.element_history:
                colors = frame_data.get('colors', {})
                if 'dominant_colors' in colors:
                    for color_info in colors['dominant_colors']:
                        color_name = color_info['color_name']
                        percentage = color_info['percentage']
                        
                        all_colors.append(color_info)
                        color_usage_patterns[color_name].append(percentage)
            
            # Calculate color consistency score
            consistency_scores = []
            
            for color_name, percentages in color_usage_patterns.items():
                if len(percentages) > 1:
                    # Calculate coefficient of variation (std/mean)
                    cv = np.std(percentages) / np.mean(percentages) if np.mean(percentages) > 0 else 1
                    consistency_score = max(0, 1 - cv)  # Higher is more consistent
                    consistency_scores.append(consistency_score)
            
            avg_color_consistency = np.mean(consistency_scores) if consistency_scores else 0
            
            # Identify most consistent and inconsistent colors
            color_stability = {}
            for color_name, percentages in color_usage_patterns.items():
                if len(percentages) > 1:
                    stability = 1 - (np.std(percentages) / np.mean(percentages))
                    color_stability[color_name] = max(0, stability)
            
            return {
                'score': avg_color_consistency,
                'color_stability': color_stability,
                'unique_colors_count': len(color_usage_patterns),
                'most_consistent_color': max(color_stability.items(), key=lambda x: x[1])[0] if color_stability else None,
                'least_consistent_color': min(color_stability.items(), key=lambda x: x[1])[0] if color_stability else None
            }
            
        except Exception as e:
            logger.error(f"Color consistency analysis error: {e}")
            return {'score': 0, 'error': str(e)}
    
    def _analyze_logo_consistency(self) -> Dict[str, Any]:
        """Analyze logo consistency across frames"""
        try:
            logo_appearances = defaultdict(list)
            logo_positions = defaultdict(list)
            logo_sizes = defaultdict(list)
            
            for frame_data in self.element_history:
                logos = frame_data.get('logos', [])
                
                for logo in logos:
                    logo_name = logo.get('template_name', 'unknown')
                    logo_appearances[logo_name].append(1)
                    
                    if 'bbox' in logo:
                        bbox = logo['bbox']
                        logo_positions[logo_name].append((bbox[0], bbox[1]))
                        logo_sizes[logo_name].append((bbox[2], bbox[3]))
            
            # Calculate logo consistency metrics
            consistency_scores = []
            
            # Position consistency
            for logo_name, positions in logo_positions.items():
                if len(positions) > 1:
                    positions = np.array(positions)
                    position_variance = np.mean(np.var(positions, axis=0))
                    consistency_scores.append(max(0, 1 - position_variance / 10000))
            
            # Size consistency
            for logo_name, sizes in logo_sizes.items():
                if len(sizes) > 1:
                    sizes = np.array(sizes)
                    size_variance = np.mean(np.var(sizes, axis=0))
                    consistency_scores.append(max(0, 1 - size_variance / 1000))
            
            # Appearance frequency consistency
            appearance_frequencies = [len(appearances) for appearances in logo_appearances.values()]
            if len(appearance_frequencies) > 1:
                freq_consistency = 1 - (np.std(appearance_frequencies) / np.mean(appearance_frequencies))
                consistency_scores.append(max(0, freq_consistency))
            
            avg_logo_consistency = np.mean(consistency_scores) if consistency_scores else 1.0
            
            return {
                'score': avg_logo_consistency,
                'logo_types_count': len(logo_appearances),
                'total_appearances': sum(len(apps) for apps in logo_appearances.values()),
                'most_frequent_logo': max(logo_appearances.items(), key=lambda x: len(x[1]))[0] if logo_appearances else None
            }
            
        except Exception as e:
            logger.error(f"Logo consistency analysis error: {e}")
            return {'score': 1.0, 'error': str(e)}  # Default high score if no logos
    
    def _analyze_font_consistency(self) -> Dict[str, Any]:
        """Analyze font consistency across frames"""
        try:
            font_usage = defaultdict(list)
            font_sizes = []
            
            for frame_data in self.element_history:
                text_data = frame_data.get('text', {})
                text_elements = text_data.get('text_elements', [])
                
                for text_elem in text_elements:
                    font_size_cat = text_elem.get('font_size_category', 'medium')
                    font_usage[font_size_cat].append(1)
                    
                    # Extract font properties if available
                    font_props = text_elem.get('font_properties', {})
                    if font_props:
                        font_sizes.append(font_props.get('estimated_size', 16))
            
            # Calculate font consistency
            consistency_scores = []
            
            # Font size consistency
            if len(font_sizes) > 1:
                size_cv = np.std(font_sizes) / np.mean(font_sizes) if np.mean(font_sizes) > 0 else 1
                consistency_scores.append(max(0, 1 - size_cv))
            
            # Font category usage consistency
            usage_counts = [len(usage) for usage in font_usage.values()]
            if len(usage_counts) > 1:
                usage_cv = np.std(usage_counts) / np.mean(usage_counts) if np.mean(usage_counts) > 0 else 1
                consistency_scores.append(max(0, 1 - usage_cv))
            
            avg_font_consistency = np.mean(consistency_scores) if consistency_scores else 1.0
            
            return {
                'score': avg_font_consistency,
                'font_categories_used': len(font_usage),
                'total_text_elements': sum(usage_counts) if 'usage_counts' in locals() else 0,
                'average_font_size': np.mean(font_sizes) if font_sizes else 16
            }
            
        except Exception as e:
            logger.error(f"Font consistency analysis error: {e}")
            return {'score': 1.0, 'error': str(e)}
    
    def _analyze_layout_consistency(self) -> Dict[str, Any]:
        """Analyze layout consistency across frames"""
        try:
            composition_scores = defaultdict(list)
            region_counts = []
            
            for frame_data in self.element_history:
                layout_data = frame_data.get('layout', {})
                
                # Collect composition scores
                comp_scores = layout_data.get('composition_scores', {})
                for rule, score in comp_scores.items():
                    composition_scores[rule].append(score)
                
                # Collect region counts
                region_count = layout_data.get('region_count', 0)
                region_counts.append(region_count)
            
            # Calculate layout consistency
            consistency_scores = []
            
            # Composition rule consistency
            for rule, scores in composition_scores.items():
                if len(scores) > 1:
                    score_cv = np.std(scores) / np.mean(scores) if np.mean(scores) > 0 else 1
                    consistency_scores.append(max(0, 1 - score_cv))
            
            # Region count consistency
            if len(region_counts) > 1:
                region_cv = np.std(region_counts) / np.mean(region_counts) if np.mean(region_counts) > 0 else 1
                consistency_scores.append(max(0, 1 - region_cv))
            
            avg_layout_consistency = np.mean(consistency_scores) if consistency_scores else 1.0
            
            return {
                'score': avg_layout_consistency,
                'composition_rules_tracked': len(composition_scores),
                'average_regions_per_frame': np.mean(region_counts) if region_counts else 0,
                'layout_complexity_variance': np.var(region_counts) if region_counts else 0
            }
            
        except Exception as e:
            logger.error(f"Layout consistency analysis error: {e}")
            return {'score': 1.0, 'error': str(e)}
    
    def _analyze_style_consistency(self) -> Dict[str, Any]:
        """Analyze overall style consistency"""
        try:
            # Aggregate style indicators
            style_indicators = []
            
            for frame_data in self.element_history:
                # Color indicators
                colors = frame_data.get('colors', {})
                if 'color_harmony_score' in colors:
                    style_indicators.append(colors['color_harmony_score'])
                
                # Layout indicators
                layout = frame_data.get('layout', {})
                if 'overall_layout_score' in layout:
                    style_indicators.append(layout['overall_layout_score'])
                
                # Text indicators
                text = frame_data.get('text', {})
                if 'layout_score' in text:
                    style_indicators.append(text['layout_score'])
            
            # Calculate style consistency
            if len(style_indicators) > 1:
                style_cv = np.std(style_indicators) / np.mean(style_indicators) if np.mean(style_indicators) > 0 else 1
                style_consistency = max(0, 1 - style_cv)
            else:
                style_consistency = 1.0
            
            return {
                'score': style_consistency,
                'average_style_score': np.mean(style_indicators) if style_indicators else 0,
                'style_variance': np.var(style_indicators) if style_indicators else 0,
                'indicators_count': len(style_indicators)
            }
            
        except Exception as e:
            logger.error(f"Style consistency analysis error: {e}")
            return {'score': 1.0, 'error': str(e)}
    
    def _identify_variations(self) -> List[Dict[str, Any]]:
        """Identify specific variations in visual elements"""
        variations = []
        
        # Color variations
        color_changes = self._track_color_changes()
        if color_changes:
            variations.append({
                'type': 'color_variation',
                'description': 'Significant color palette changes detected',
                'details': color_changes
            })
        
        # Logo variations
        logo_changes = self._track_logo_changes()
        if logo_changes:
            variations.append({
                'type': 'logo_variation',
                'description': 'Logo appearance or positioning changes detected',
                'details': logo_changes
            })
        
        # Font variations
        font_changes = self._track_font_changes()
        if font_changes:
            variations.append({
                'type': 'font_variation',
                'description': 'Font size or style variations detected',
                'details': font_changes
            })
        
        return variations
    
    def _generate_inconsistency_alerts(self) -> List[Dict[str, Any]]:
        """Generate alerts for significant inconsistencies"""
        alerts = []
        
        if len(self.element_history) < 3:
            return alerts
        
        # Check for sudden changes in recent frames
        recent_frames = self.element_history[-3:]
        
        # Color inconsistency alerts
        recent_colors = [frame.get('colors', {}) for frame in recent_frames]
        if self._detect_sudden_color_change(recent_colors):
            alerts.append({
                'type': 'color_inconsistency',
                'severity': 'medium',
                'message': 'Sudden color palette change detected in recent frames'
            })
        
        # Layout inconsistency alerts
        recent_layouts = [frame.get('layout', {}) for frame in recent_frames]
        if self._detect_sudden_layout_change(recent_layouts):
            alerts.append({
                'type': 'layout_inconsistency',
                'severity': 'low',
                'message': 'Layout composition change detected'
            })
        
        return alerts
    
    def _find_dominant_elements(self) -> Dict[str, List[Dict]]:
        """Find most frequently appearing visual elements"""
        dominant_colors = defaultdict(int)
        dominant_logos = defaultdict(int)
        dominant_fonts = defaultdict(int)
        
        for frame_data in self.element_history:
            # Count color appearances
            colors = frame_data.get('colors', {})
            for color_info in colors.get('dominant_colors', []):
                color_name = color_info['color_name']
                dominant_colors[color_name] += color_info['percentage']
            
            # Count logo appearances
            logos = frame_data.get('logos', [])
            for logo in logos:
                logo_name = logo.get('template_name', 'unknown')
                dominant_logos[logo_name] += 1
            
            # Count font categories
            text = frame_data.get('text', {})
            text_elements = text.get('text_elements', [])
            for text_elem in text_elements:
                font_category = text_elem.get('font_size_category', 'medium')
                dominant_fonts[font_category] += 1
        
        return {
            'colors': sorted(dominant_colors.items(), key=lambda x: x[1], reverse=True)[:5],
            'logos': sorted(dominant_logos.items(), key=lambda x: x[1], reverse=True)[:3],
            'fonts': sorted(dominant_fonts.items(), key=lambda x: x[1], reverse=True)[:3]
        }
    
    # Helper methods for specific analysis tasks
    
    def _rgb_to_hsv(self, rgb: np.ndarray) -> Tuple[float, float, float]:
        """Convert RGB to HSV"""
        r, g, b = rgb / 255.0
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        return (h * 360, s * 100, v * 100)
    
    def _find_closest_color_name(self, rgb: np.ndarray) -> str:
        """Find closest CSS color name"""
        min_distance = float('inf')
        closest_color = 'unknown'
        
        for color_name, color_rgb in self.css_colors.items():
            distance = np.sqrt(np.sum((rgb - np.array(color_rgb)) ** 2))
            if distance < min_distance:
                min_distance = distance
                closest_color = color_name
        
        return closest_color
    
    def _calculate_color_harmony(self, colors: np.ndarray) -> float:
        """Calculate color harmony score"""
        if len(colors) < 2:
            return 100.0
        
        # Convert to HSV for harmony analysis
        hsv_colors = [self._rgb_to_hsv(color) for color in colors]
        hues = [hsv[0] for hsv in hsv_colors]
        
        # Analyze hue relationships
        harmony_score = 100.0
        
        for i in range(len(hues)):
            for j in range(i + 1, len(hues)):
                hue_diff = abs(hues[i] - hues[j])
                hue_diff = min(hue_diff, 360 - hue_diff)
                
                # Penalty for muddy combinations
                if hue_diff < 30:
                    harmony_score -= 10
                elif hue_diff > 150:
                    harmony_score -= 5
        
        return max(0, harmony_score)
    
    def _calculate_color_temperature(self, colors: np.ndarray, percentages: np.ndarray) -> str:
        """Calculate average color temperature"""
        warm_weight = 0
        cool_weight = 0
        
        for color, percentage in zip(colors, percentages):
            r, g, b = color
            
            # Simple temperature classification
            if r > g and r > b:  # Red dominant = warm
                warm_weight += percentage
            elif b > r and b > g:  # Blue dominant = cool
                cool_weight += percentage
        
        if warm_weight > cool_weight * 1.2:
            return 'warm'
        elif cool_weight > warm_weight * 1.2:
            return 'cool'
        else:
            return 'neutral'
    
    def _calculate_color_diversity(self, colors: np.ndarray) -> float:
        """Calculate color diversity index"""
        if len(colors) <= 1:
            return 0.0
        
        # Calculate average distance between colors
        total_distance = 0
        count = 0
        
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                distance = np.sqrt(np.sum((colors[i] - colors[j]) ** 2))
                total_distance += distance
                count += 1
        
        avg_distance = total_distance / count if count > 0 else 0
        
        # Normalize to 0-100 scale
        return min(100, avg_distance / 441.67)  # Max RGB distance is ~441.67
    
    def _estimate_font_size(self, text_height: int) -> str:
        """Estimate font size category from text height"""
        if text_height <= 12:
            return 'small'
        elif text_height <= 18:
            return 'medium'
        elif text_height <= 28:
            return 'large'
        else:
            return 'xlarge'
    
    def _analyze_font_properties(self, gray_image: np.ndarray, bbox: Tuple[int, int, int, int]) -> Dict[str, Any]:
        """Analyze font properties in text region"""
        x, y, w, h = bbox
        text_region = gray_image[y:y+h, x:x+w]
        
        # Basic font property analysis
        properties = {
            'estimated_size': h,  # Height as size estimate
            'thickness': 'regular',  # Would need more sophisticated analysis
            'style': 'normal'  # Would need more sophisticated analysis
        }
        
        # Analyze text thickness by edge density
        if text_region.size > 0:
            edges = cv2.Canny(text_region, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            
            if edge_density > 0.1:
                properties['thickness'] = 'bold'
            elif edge_density < 0.05:
                properties['thickness'] = 'light'
        
        return properties
    
    def _categorize_text_position(self, bbox: Tuple[int, int, int, int], frame_shape: Tuple[int, int, int]) -> str:
        """Categorize text position in frame"""
        x, y, w, h = bbox
        frame_h, frame_w = frame_shape[:2]
        
        center_x = x + w // 2
        center_y = y + h // 2
        
        # Divide frame into 9 regions
        if center_x < frame_w // 3:
            horizontal = 'left'
        elif center_x < 2 * frame_w // 3:
            horizontal = 'center'
        else:
            horizontal = 'right'
        
        if center_y < frame_h // 3:
            vertical = 'top'
        elif center_y < 2 * frame_h // 3:
            vertical = 'middle'
        else:
            vertical = 'bottom'
        
        return f"{vertical}_{horizontal}"
    
    def _analyze_text_layout(self, text_elements: List[Dict], frame_shape: Tuple[int, int, int]) -> float:
        """Analyze text layout quality"""
        if not text_elements:
            return 100.0
        
        # Check for text overlap
        overlap_penalty = 0
        
        for i, elem1 in enumerate(text_elements):
            for j, elem2 in enumerate(text_elements[i+1:], i+1):
                bbox1 = elem1['bbox']
                bbox2 = elem2['bbox']
                
                # Check for overlap
                if (bbox1[0] < bbox2[0] + bbox2[2] and
                    bbox1[0] + bbox1[2] > bbox2[0] and
                    bbox1[1] < bbox2[1] + bbox2[3] and
                    bbox1[1] + bbox1[3] > bbox2[1]):
                    overlap_penalty += 20
        
        # Check text positioning consistency
        positions = [elem['position'] for elem in text_elements]
        position_diversity = len(set(positions)) / len(positions) if positions else 0
        
        # Prefer some diversity but not too much
        if position_diversity < 0.3:
            position_score = 80  # Too clustered
        elif position_diversity > 0.8:
            position_score = 70  # Too scattered
        else:
            position_score = 100  # Good balance
        
        return max(0, position_score - overlap_penalty)
    
    def _calculate_font_diversity(self, text_elements: List[Dict]) -> float:
        """Calculate font diversity score"""
        if not text_elements:
            return 0.0
        
        font_categories = [elem.get('font_size_category', 'medium') for elem in text_elements]
        unique_categories = len(set(font_categories))
        total_categories = len(font_categories)
        
        # Normalize diversity score
        return unique_categories / total_categories if total_categories > 0 else 0
    
    def _check_rule_of_thirds(self, regions: List[Dict], width: int, height: int) -> float:
        """Check rule of thirds compliance"""
        # Rule of thirds intersection points
        thirds_x = [width // 3, 2 * width // 3]
        thirds_y = [height // 3, 2 * height // 3]
        
        intersection_points = [(x, y) for x in thirds_x for y in thirds_y]
        
        score = 0
        for region in regions:
            bbox = region['bbox']
            center_x = bbox[0] + bbox[2] // 2
            center_y = bbox[1] + bbox[3] // 2
            
            # Check proximity to intersection points
            for px, py in intersection_points:
                distance = np.sqrt((center_x - px) ** 2 + (center_y - py) ** 2)
                if distance < min(width, height) * 0.1:  # Within 10% of frame size
                    score += region['area_ratio']
        
        return min(100, score * 200)  # Scale score
    
    def _check_symmetry(self, frame: np.ndarray) -> float:
        """Check visual symmetry in frame"""
        h, w = frame.shape[:2]
        
        # Vertical symmetry check
        left_half = frame[:, :w//2]
        right_half = cv2.flip(frame[:, w//2:], 1)
        
        # Resize if needed for comparison
        if left_half.shape[1] != right_half.shape[1]:
            min_width = min(left_half.shape[1], right_half.shape[1])
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
        
        # Calculate similarity
        diff = cv2.absdiff(left_half, right_half)
        similarity = 100 - (np.mean(diff) / 255 * 100)
        
        return max(0, similarity)
    
    def _check_visual_balance(self, regions: List[Dict], width: int, height: int) -> float:
        """Check visual balance in composition"""
        if not regions:
            return 100.0
        
        # Calculate visual weight distribution
        left_weight = sum(r['area_ratio'] for r in regions if r['bbox'][0] + r['bbox'][2]//2 < width//2)
        right_weight = sum(r['area_ratio'] for r in regions if r['bbox'][0] + r['bbox'][2]//2 >= width//2)
        
        top_weight = sum(r['area_ratio'] for r in regions if r['bbox'][1] + r['bbox'][3]//2 < height//2)
        bottom_weight = sum(r['area_ratio'] for r in regions if r['bbox'][1] + r['bbox'][3]//2 >= height//2)
        
        # Calculate balance scores
        horizontal_balance = 1 - abs(left_weight - right_weight) if left_weight + right_weight > 0 else 1
        vertical_balance = 1 - abs(top_weight - bottom_weight) if top_weight + bottom_weight > 0 else 1
        
        return (horizontal_balance + vertical_balance) / 2 * 100
    
    def _check_grid_alignment(self, regions: List[Dict], width: int, height: int) -> float:
        """Check alignment to grid system"""
        if not regions:
            return 100.0
        
        # Check alignment to thirds grid
        grid_x = [0, width//3, 2*width//3, width]
        grid_y = [0, height//3, 2*height//3, height]
        
        alignment_score = 0
        total_regions = len(regions)
        
        for region in regions:
            bbox = region['bbox']
            x, y, w, h = bbox
            
            # Check edge alignment
            aligned_edges = 0
            
            # Check left and right edges
            for gx in grid_x:
                if abs(x - gx) < width * 0.05 or abs(x + w - gx) < width * 0.05:
                    aligned_edges += 1
                    break
            
            # Check top and bottom edges
            for gy in grid_y:
                if abs(y - gy) < height * 0.05 or abs(y + h - gy) < height * 0.05:
                    aligned_edges += 1
                    break
            
            alignment_score += aligned_edges / 2  # Max 2 edges per region
        
        return (alignment_score / total_regions) * 100 if total_regions > 0 else 100
    
    def _remove_duplicate_detections(self, detections: List[Dict]) -> List[Dict]:
        """Remove duplicate logo detections"""
        if not detections:
            return detections
        
        # Sort by confidence
        detections.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        # Remove duplicates based on spatial overlap
        filtered_detections = []
        
        for detection in detections:
            if 'bbox' not in detection:
                filtered_detections.append(detection)
                continue
            
            bbox1 = detection['bbox']
            is_duplicate = False
            
            for existing in filtered_detections:
                if 'bbox' not in existing:
                    continue
                
                bbox2 = existing['bbox']
                
                # Calculate IoU (Intersection over Union)
                iou = self._calculate_iou(bbox1, bbox2)
                
                if iou > 0.5:  # Significant overlap
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                filtered_detections.append(detection)
        
        return filtered_detections
    
    def _calculate_iou(self, bbox1: Tuple[int, int, int, int], bbox2: Tuple[int, int, int, int]) -> float:
        """Calculate Intersection over Union"""
        x1_1, y1_1, w1, h1 = bbox1
        x1_2, y1_2 = x1_1 + w1, y1_1 + h1
        
        x2_1, y2_1, w2, h2 = bbox2
        x2_2, y2_2 = x2_1 + w2, y2_1 + h2
        
        # Calculate intersection
        xi1 = max(x1_1, x2_1)
        yi1 = max(y1_1, y2_1)
        xi2 = min(x1_2, x2_2)
        yi2 = min(y1_2, y2_2)
        
        if xi2 <= xi1 or yi2 <= yi1:
            return 0.0
        
        intersection = (xi2 - xi1) * (yi2 - yi1)
        
        # Calculate union
        area1 = w1 * h1
        area2 = w2 * h2
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def _track_color_changes(self) -> List[Dict]:
        """Track significant color changes"""
        changes = []
        
        if len(self.element_history) < 2:
            return changes
        
        for i in range(1, len(self.element_history)):
            prev_colors = self.element_history[i-1].get('colors', {}).get('dominant_colors', [])
            curr_colors = self.element_history[i].get('colors', {}).get('dominant_colors', [])
            
            # Compare top colors
            if prev_colors and curr_colors:
                prev_top = prev_colors[0]['color_name'] if prev_colors else None
                curr_top = curr_colors[0]['color_name'] if curr_colors else None
                
                if prev_top != curr_top:
                    changes.append({
                        'frame': i,
                        'change_type': 'dominant_color_change',
                        'from_color': prev_top,
                        'to_color': curr_top
                    })
        
        return changes
    
    def _track_logo_changes(self) -> List[Dict]:
        """Track logo appearance changes"""
        changes = []
        
        if len(self.element_history) < 2:
            return changes
        
        for i in range(1, len(self.element_history)):
            prev_logos = set(logo.get('template_name') for logo in self.element_history[i-1].get('logos', []))
            curr_logos = set(logo.get('template_name') for logo in self.element_history[i].get('logos', []))
            
            # Detect logo appearances/disappearances
            appeared = curr_logos - prev_logos
            disappeared = prev_logos - curr_logos
            
            if appeared:
                changes.append({
                    'frame': i,
                    'change_type': 'logo_appeared',
                    'logos': list(appeared)
                })
            
            if disappeared:
                changes.append({
                    'frame': i,
                    'change_type': 'logo_disappeared',
                    'logos': list(disappeared)
                })
        
        return changes
    
    def _track_font_changes(self) -> List[Dict]:
        """Track font usage changes"""
        changes = []
        
        if len(self.element_history) < 2:
            return changes
        
        for i in range(1, len(self.element_history)):
            prev_text = self.element_history[i-1].get('text', {})
            curr_text = self.element_history[i].get('text', {})
            
            prev_count = prev_text.get('text_count', 0)
            curr_count = curr_text.get('text_count', 0)
            
            # Significant change in text element count
            if abs(prev_count - curr_count) > 2:
                changes.append({
                    'frame': i,
                    'change_type': 'text_count_change',
                    'from_count': prev_count,
                    'to_count': curr_count
                })
        
        return changes
    
    def _detect_sudden_color_change(self, recent_colors: List[Dict]) -> bool:
        """Detect sudden color palette changes"""
        if len(recent_colors) < 3:
            return False
        
        # Check if latest frame has dramatically different colors
        latest = recent_colors[-1].get('dominant_colors', [])
        previous = recent_colors[-2].get('dominant_colors', [])
        
        if not latest or not previous:
            return False
        
        # Compare top 3 colors
        latest_top = set(c['color_name'] for c in latest[:3])
        previous_top = set(c['color_name'] for c in previous[:3])
        
        overlap = len(latest_top.intersection(previous_top))
        
        # If less than 50% overlap, consider it a sudden change
        return overlap < min(len(latest_top), len(previous_top)) * 0.5
    
    def _detect_sudden_layout_change(self, recent_layouts: List[Dict]) -> bool:
        """Detect sudden layout changes"""
        if len(recent_layouts) < 3:
            return False
        
        # Check region count changes
        latest_regions = recent_layouts[-1].get('region_count', 0)
        previous_regions = recent_layouts[-2].get('region_count', 0)
        
        # Significant change in number of regions
        if abs(latest_regions - previous_regions) > max(3, previous_regions * 0.5):
            return True
        
        # Check composition score changes
        latest_comp = recent_layouts[-1].get('overall_layout_score', 0)
        previous_comp = recent_layouts[-2].get('overall_layout_score', 0)
        
        # Significant composition score change
        return abs(latest_comp - previous_comp) > 20
    
    def _generate_visual_summary(self, frame_elements: Dict) -> Dict[str, Any]:
        """Generate visual summary for frame"""
        colors = frame_elements.get('colors', {})
        logos = frame_elements.get('logos', [])
        text = frame_elements.get('text', {})
        layout = frame_elements.get('layout', {})
        
        return {
            'primary_colors': [c['color_name'] for c in colors.get('dominant_colors', [])[:3]],
            'logo_count': len(logos),
            'text_regions': text.get('text_count', 0),
            'layout_complexity': layout.get('layout_complexity', 0),
            'overall_quality': np.mean([
                colors.get('color_harmony_score', 0) / 100,
                text.get('layout_score', 0) / 100,
                layout.get('overall_layout_score', 0) / 100
            ]) * 100
        }

# Example usage and testing
if __name__ == "__main__":
    # Initialize analyzer
    analyzer = VisualConsistencyAnalyzer()
    
    # Test with sample frame
    test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    result = analyzer.analyze_frame(test_frame)
    
    print("Visual Consistency Analysis Result:")
    print(f"Frame elements detected: {len(result.get('frame_elements', {}))}")
    
    if result.get('consistency_metrics'):
        metrics = result['consistency_metrics']
        print(f"Overall consistency: {metrics.overall_consistency:.2f}")
        print(f"Inconsistency alerts: {len(metrics.inconsistency_alerts)}")
    
    logger.info("Visual Consistency Analyzer test completed successfully")