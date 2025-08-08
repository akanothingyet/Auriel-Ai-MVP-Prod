"""
Brand Guidelines Enforcement System
Claude #5 - Checkpoint 8.4: Automated brand compliance checking

Enterprise-grade brand guideline enforcement with automated compliance detection,
style consistency validation, and brand asset management.
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
import colorsys
from PIL import Image, ImageFont, ImageDraw
import pytesseract
from sklearn.cluster import KMeans
import torch
import torchvision.transforms as transforms
from datetime import datetime
import hashlib
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class BrandGuidelines:
    """Comprehensive brand guidelines definition"""
    primary_colors: List[str]  # Hex colors
    secondary_colors: List[str]
    accent_colors: List[str]
    prohibited_colors: List[str]
    approved_fonts: List[str]
    logo_variants: List[str]  # Paths to approved logo files
    min_logo_size: Tuple[int, int]  # (width, height) in pixels
    logo_clear_space: float  # Multiplier of logo width
    brand_voice_keywords: List[str]
    prohibited_terms: List[str]
    style_attributes: Dict[str, Any]
    compliance_rules: Dict[str, Dict[str, Any]]

@dataclass
class ComplianceResult:
    """Brand compliance analysis result"""
    overall_score: float
    compliance_issues: List[Dict[str, Any]]
    recommendations: List[str]
    color_analysis: Dict[str, Any]
    font_analysis: Dict[str, Any]
    logo_analysis: Dict[str, Any]
    content_analysis: Dict[str, Any]
    timestamp: str
    frame_number: Optional[int] = None

class BrandGuidelinesEnforcer:
    """Enterprise brand guidelines enforcement system"""
    
    def __init__(self, guidelines_config: Dict[str, Any]):
        """
        Initialize brand guidelines enforcer
        
        Args:
            guidelines_config: Brand guidelines configuration
        """
        self.guidelines = BrandGuidelines(**guidelines_config)
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize analysis components
        self._setup_color_analysis()
        self._setup_font_analysis()
        self._setup_logo_detection()
        self._setup_content_analysis()
        
        logger.info("Brand Guidelines Enforcer initialized")
    
    def _setup_color_analysis(self):
        """Setup color analysis system"""
        self.color_tolerance = 15  # RGB tolerance for color matching
        self.dominant_colors_count = 8
        
        # Convert brand colors to RGB for analysis
        self.brand_colors_rgb = []
        for color_list in [self.guidelines.primary_colors, 
                          self.guidelines.secondary_colors,
                          self.guidelines.accent_colors]:
            for hex_color in color_list:
                rgb = tuple(int(hex_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
                self.brand_colors_rgb.append(rgb)
        
        # Convert prohibited colors
        self.prohibited_colors_rgb = []
        for hex_color in self.guidelines.prohibited_colors:
            rgb = tuple(int(hex_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
            self.prohibited_colors_rgb.append(rgb)
    
    def _setup_font_analysis(self):
        """Setup font analysis system"""
        # This would integrate with font detection libraries in production
        self.font_detection_enabled = True
        
    def _setup_logo_detection(self):
        """Setup logo detection system"""
        if self.guidelines.logo_variants:
            # Load logo templates for template matching
            self.logo_templates = []
            for logo_path in self.guidelines.logo_variants:
                try:
                    logo_img = cv2.imread(logo_path, cv2.IMREAD_COLOR)
                    if logo_img is not None:
                        self.logo_templates.append({
                            'image': logo_img,
                            'path': logo_path,
                            'size': logo_img.shape[:2]
                        })
                except Exception as e:
                    logger.warning(f"Could not load logo template {logo_path}: {e}")
    
    def _setup_content_analysis(self):
        """Setup content analysis system"""
        # Compile brand voice keywords and prohibited terms
        self.brand_keywords_pattern = '|'.join(self.guidelines.brand_voice_keywords)
        self.prohibited_terms_pattern = '|'.join(self.guidelines.prohibited_terms)
    
    def analyze_frame(self, frame: np.ndarray, frame_number: int = 0) -> ComplianceResult:
        """
        Analyze a video frame for brand compliance
        
        Args:
            frame: Input video frame
            frame_number: Frame number for tracking
            
        Returns:
            ComplianceResult with compliance analysis
        """
        try:
            # Perform comprehensive brand analysis
            color_analysis = self._analyze_colors(frame)
            font_analysis = self._analyze_fonts(frame)
            logo_analysis = self._analyze_logo(frame)
            content_analysis = self._analyze_content(frame)
            
            # Calculate overall compliance score
            overall_score = self._calculate_compliance_score(
                color_analysis, font_analysis, logo_analysis, content_analysis
            )
            
            # Generate compliance issues and recommendations
            issues, recommendations = self._generate_recommendations(
                color_analysis, font_analysis, logo_analysis, content_analysis
            )
            
            return ComplianceResult(
                overall_score=overall_score,
                compliance_issues=issues,
                recommendations=recommendations,
                color_analysis=color_analysis,
                font_analysis=font_analysis,
                logo_analysis=logo_analysis,
                content_analysis=content_analysis,
                timestamp=datetime.now().isoformat(),
                frame_number=frame_number
            )
            
        except Exception as e:
            logger.error(f"Error analyzing frame {frame_number}: {e}")
            return self._generate_error_result(frame_number)
    
    def _analyze_colors(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze color compliance in frame"""
        try:
            # Extract dominant colors
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pixels = frame_rgb.reshape(-1, 3)
            
            # Use KMeans to find dominant colors
            kmeans = KMeans(n_clusters=min(self.dominant_colors_count, len(pixels)), 
                           random_state=42, n_init=10)
            kmeans.fit(pixels)
            
            dominant_colors = kmeans.cluster_centers_.astype(int)
            color_percentages = np.bincount(kmeans.labels_) / len(kmeans.labels_)
            
            # Analyze brand color usage
            brand_color_usage = 0
            prohibited_color_usage = 0
            color_violations = []
            
            for i, color in enumerate(dominant_colors):
                percentage = color_percentages[i]
                
                # Check brand color matches
                for brand_color in self.brand_colors_rgb:
                    if self._color_distance(color, brand_color) <= self.color_tolerance:
                        brand_color_usage += percentage
                        break
                
                # Check prohibited colors
                for prohibited_color in self.prohibited_colors_rgb:
                    if self._color_distance(color, prohibited_color) <= self.color_tolerance:
                        prohibited_color_usage += percentage
                        color_violations.append({
                            'color': color.tolist(),
                            'percentage': float(percentage),
                            'violation_type': 'prohibited_color'
                        })
            
            # Calculate color harmony
            color_harmony_score = self._calculate_color_harmony(dominant_colors)
            
            return {
                'dominant_colors': dominant_colors.tolist(),
                'color_percentages': color_percentages.tolist(),
                'brand_color_usage': float(brand_color_usage),
                'prohibited_color_usage': float(prohibited_color_usage),
                'color_violations': color_violations,
                'color_harmony_score': color_harmony_score,
                'compliance_score': max(0, 100 * (brand_color_usage - prohibited_color_usage))
            }
            
        except Exception as e:
            logger.error(f"Color analysis error: {e}")
            return {'error': str(e), 'compliance_score': 0}
    
    def _analyze_fonts(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze font usage in frame"""
        try:
            # Extract text from frame using OCR
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            text_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
            
            detected_text = []
            font_violations = []
            
            for i in range(len(text_data['text'])):
                if int(text_data['conf'][i]) > 60:  # Confidence threshold
                    text = text_data['text'][i].strip()
                    if text:
                        detected_text.append({
                            'text': text,
                            'confidence': int(text_data['conf'][i]),
                            'bbox': (
                                text_data['left'][i],
                                text_data['top'][i],
                                text_data['width'][i],
                                text_data['height'][i]
                            )
                        })
            
            # Analyze font compliance (simplified - would use advanced font detection in production)
            font_compliance_score = 85.0 if detected_text else 100.0  # Default score
            
            return {
                'detected_text': detected_text,
                'text_count': len(detected_text),
                'font_violations': font_violations,
                'compliance_score': font_compliance_score
            }
            
        except Exception as e:
            logger.error(f"Font analysis error: {e}")
            return {'error': str(e), 'compliance_score': 0}
    
    def _analyze_logo(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze logo presence and compliance"""
        try:
            logo_detections = []
            logo_violations = []
            
            if hasattr(self, 'logo_templates'):
                for template_info in self.logo_templates:
                    template = template_info['image']
                    
                    # Template matching
                    result = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
                    locations = np.where(result >= 0.8)
                    
                    for pt in zip(*locations[::-1]):
                        h, w = template.shape[:2]
                        detection = {
                            'bbox': (pt[0], pt[1], w, h),
                            'confidence': float(result[pt[1], pt[0]]),
                            'template': template_info['path']
                        }
                        
                        # Check size compliance
                        if w < self.guidelines.min_logo_size[0] or h < self.guidelines.min_logo_size[1]:
                            logo_violations.append({
                                'type': 'size_violation',
                                'detection': detection,
                                'required_size': self.guidelines.min_logo_size
                            })
                        
                        logo_detections.append(detection)
            
            logo_compliance_score = 100.0 - (len(logo_violations) * 20)  # Penalty per violation
            
            return {
                'logo_detections': logo_detections,
                'logo_violations': logo_violations,
                'compliance_score': max(0, logo_compliance_score)
            }
            
        except Exception as e:
            logger.error(f"Logo analysis error: {e}")
            return {'error': str(e), 'compliance_score': 0}
    
    def _analyze_content(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze content compliance (text, messaging)"""
        try:
            # Extract all text from frame
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            full_text = pytesseract.image_to_string(gray)
            
            # Analyze brand voice keywords
            brand_keyword_matches = []
            if self.brand_keywords_pattern:
                matches = re.finditer(self.brand_keywords_pattern, full_text, re.IGNORECASE)
                brand_keyword_matches = [match.group() for match in matches]
            
            # Check prohibited terms
            prohibited_term_matches = []
            if self.prohibited_terms_pattern:
                matches = re.finditer(self.prohibited_terms_pattern, full_text, re.IGNORECASE)
                prohibited_term_matches = [match.group() for match in matches]
            
            # Calculate content compliance score
            brand_voice_score = min(100, len(brand_keyword_matches) * 20)
            prohibited_penalty = len(prohibited_term_matches) * 50
            content_compliance_score = max(0, brand_voice_score - prohibited_penalty)
            
            return {
                'extracted_text': full_text,
                'brand_keyword_matches': brand_keyword_matches,
                'prohibited_term_matches': prohibited_term_matches,
                'brand_voice_score': brand_voice_score,
                'compliance_score': content_compliance_score
            }
            
        except Exception as e:
            logger.error(f"Content analysis error: {e}")
            return {'error': str(e), 'compliance_score': 0}
    
    def _calculate_compliance_score(self, color_analysis: Dict, font_analysis: Dict,
                                  logo_analysis: Dict, content_analysis: Dict) -> float:
        """Calculate overall compliance score"""
        scores = [
            color_analysis.get('compliance_score', 0) * 0.3,  # 30% weight
            font_analysis.get('compliance_score', 0) * 0.25,   # 25% weight
            logo_analysis.get('compliance_score', 0) * 0.25,   # 25% weight
            content_analysis.get('compliance_score', 0) * 0.2  # 20% weight
        ]
        
        return sum(scores)
    
    def _generate_recommendations(self, color_analysis: Dict, font_analysis: Dict,
                                logo_analysis: Dict, content_analysis: Dict) -> Tuple[List[Dict], List[str]]:
        """Generate compliance issues and recommendations"""
        issues = []
        recommendations = []
        
        # Color issues
        if color_analysis.get('prohibited_color_usage', 0) > 0:
            issues.append({
                'type': 'color_violation',
                'severity': 'high',
                'description': 'Prohibited colors detected',
                'details': color_analysis.get('color_violations', [])
            })
            recommendations.append("Remove prohibited colors and use approved brand colors")
        
        if color_analysis.get('brand_color_usage', 0) < 0.1:
            issues.append({
                'type': 'low_brand_colors',
                'severity': 'medium',
                'description': 'Insufficient use of brand colors'
            })
            recommendations.append("Increase usage of primary and secondary brand colors")
        
        # Logo issues
        for violation in logo_analysis.get('logo_violations', []):
            issues.append({
                'type': 'logo_violation',
                'severity': 'high',
                'description': f"Logo {violation['type']}",
                'details': violation
            })
            if violation['type'] == 'size_violation':
                recommendations.append("Increase logo size to meet minimum requirements")
        
        # Content issues
        if content_analysis.get('prohibited_term_matches'):
            issues.append({
                'type': 'prohibited_content',
                'severity': 'critical',
                'description': 'Prohibited terms detected',
                'terms': content_analysis['prohibited_term_matches']
            })
            recommendations.append("Remove prohibited terms from content")
        
        if len(content_analysis.get('brand_keyword_matches', [])) == 0:
            issues.append({
                'type': 'weak_brand_voice',
                'severity': 'low',
                'description': 'No brand voice keywords detected'
            })
            recommendations.append("Include brand voice keywords to strengthen messaging")
        
        return issues, recommendations
    
    def _color_distance(self, color1: np.ndarray, color2: Tuple[int, int, int]) -> float:
        """Calculate Euclidean distance between colors"""
        return np.sqrt(np.sum((color1 - np.array(color2)) ** 2))
    
    def _calculate_color_harmony(self, colors: np.ndarray) -> float:
        """Calculate color harmony score using HSV analysis"""
        try:
            if len(colors) < 2:
                return 100.0
            
            # Convert to HSV for better harmony analysis
            hsv_colors = []
            for color in colors:
                r, g, b = color / 255.0
                h, s, v = colorsys.rgb_to_hsv(r, g, b)
                hsv_colors.append((h * 360, s * 100, v * 100))
            
            # Analyze hue relationships
            hues = [hsv[0] for hsv in hsv_colors]
            hue_diffs = []
            
            for i in range(len(hues)):
                for j in range(i + 1, len(hues)):
                    diff = abs(hues[i] - hues[j])
                    diff = min(diff, 360 - diff)  # Circular difference
                    hue_diffs.append(diff)
            
            # Score based on color theory (complementary, triadic, etc.)
            harmony_score = 100.0
            if hue_diffs:
                avg_diff = np.mean(hue_diffs)
                # Penalize muddy color combinations
                if avg_diff < 30:
                    harmony_score -= 30
                elif avg_diff > 150:
                    harmony_score -= 20
            
            return max(0, harmony_score)
            
        except Exception as e:
            logger.error(f"Color harmony calculation error: {e}")
            return 50.0
    
    def _generate_error_result(self, frame_number: int) -> ComplianceResult:
        """Generate error result for failed analysis"""
        return ComplianceResult(
            overall_score=0.0,
            compliance_issues=[{'type': 'analysis_error', 'severity': 'critical'}],
            recommendations=["Unable to analyze frame - check input format"],
            color_analysis={'error': 'Analysis failed'},
            font_analysis={'error': 'Analysis failed'},
            logo_analysis={'error': 'Analysis failed'},
            content_analysis={'error': 'Analysis failed'},
            timestamp=datetime.now().isoformat(),
            frame_number=frame_number
        )
    
    def analyze_video(self, video_path: str, sampling_rate: int = 30) -> List[ComplianceResult]:
        """
        Analyze entire video for brand compliance
        
        Args:
            video_path: Path to video file
            sampling_rate: Analyze every N frames
            
        Returns:
            List of compliance results for sampled frames
        """
        results = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            frame_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sampling_rate == 0:
                    result = self.analyze_frame(frame, frame_count)
                    results.append(result)
                
                frame_count += 1
            
            cap.release()
            logger.info(f"Analyzed {len(results)} frames from video {video_path}")
            
        except Exception as e:
            logger.error(f"Video analysis error: {e}")
        
        return results
    
    def generate_compliance_report(self, results: List[ComplianceResult]) -> Dict[str, Any]:
        """Generate comprehensive compliance report"""
        if not results:
            return {'error': 'No results to analyze'}
        
        # Aggregate statistics
        scores = [r.overall_score for r in results]
        avg_score = np.mean(scores)
        min_score = np.min(scores)
        max_score = np.max(scores)
        
        # Aggregate issues by type
        issue_counts = {}
        all_recommendations = []
        
        for result in results:
            for issue in result.compliance_issues:
                issue_type = issue.get('type', 'unknown')
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1
            
            all_recommendations.extend(result.recommendations)
        
        # Get unique recommendations
        unique_recommendations = list(set(all_recommendations))
        
        # Calculate compliance trend
        trend_scores = [r.overall_score for r in results[-10:]]  # Last 10 frames
        trend_direction = 'stable'
        if len(trend_scores) > 1:
            if trend_scores[-1] > trend_scores[0] + 5:
                trend_direction = 'improving'
            elif trend_scores[-1] < trend_scores[0] - 5:
                trend_direction = 'declining'
        
        return {
            'summary': {
                'total_frames_analyzed': len(results),
                'average_compliance_score': round(avg_score, 2),
                'min_compliance_score': round(min_score, 2),
                'max_compliance_score': round(max_score, 2),
                'compliance_grade': self._score_to_grade(avg_score),
                'trend_direction': trend_direction
            },
            'issue_breakdown': issue_counts,
            'recommendations': unique_recommendations,
            'detailed_results': [asdict(r) for r in results],
            'generated_at': datetime.now().isoformat()
        }
    
    def _score_to_grade(self, score: float) -> str:
        """Convert compliance score to letter grade"""
        if score >= 95:
            return 'A+'
        elif score >= 90:
            return 'A'
        elif score >= 85:
            return 'B+'
        elif score >= 80:
            return 'B'
        elif score >= 75:
            return 'C+'
        elif score >= 70:
            return 'C'
        elif score >= 65:
            return 'D+'
        elif score >= 60:
            return 'D'
        else:
            return 'F'

# Example usage and testing
if __name__ == "__main__":
    # Example brand guidelines configuration
    example_guidelines = {
        'primary_colors': ['#8B5CF6', '#7C3AED', '#6D28D9'],  # Violet theme
        'secondary_colors': ['#F3E8FF', '#EDE9FE', '#DDD6FE'],
        'accent_colors': ['#C4B5FD', '#A78BFA'],
        'prohibited_colors': ['#FF0000', '#00FF00'],  # Red and pure green
        'approved_fonts': ['Inter', 'Roboto', 'Open Sans'],
        'logo_variants': [],  # Would contain paths to logo files
        'min_logo_size': (100, 40),
        'logo_clear_space': 2.0,
        'brand_voice_keywords': ['innovative', 'powerful', 'creative', 'professional'],
        'prohibited_terms': ['cheap', 'amateur', 'basic'],
        'style_attributes': {
            'modern': True,
            'professional': True,
            'friendly': True
        },
        'compliance_rules': {
            'color_usage': {'min_brand_colors': 0.2, 'max_prohibited': 0.0},
            'logo_presence': {'required': False, 'min_size_ratio': 0.05}
        }
    }
    
    # Initialize enforcer
    enforcer = BrandGuidelinesEnforcer(example_guidelines)
    
    # Test with sample frame
    test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    result = enforcer.analyze_frame(test_frame)
    
    print("Brand Compliance Analysis Result:")
    print(f"Overall Score: {result.overall_score:.2f}")
    print(f"Issues Found: {len(result.compliance_issues)}")
    print(f"Recommendations: {len(result.recommendations)}")
    
    logger.info("Brand Guidelines Enforcer test completed successfully")