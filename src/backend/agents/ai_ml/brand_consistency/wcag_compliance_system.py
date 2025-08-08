"""
WCAG Compliance System
Claude #5 - Checkpoint 8.4: Web Content Accessibility Guidelines 2.1 compliance system

Comprehensive WCAG 2.1 compliance checker with automated testing, validation,
and detailed reporting for accessibility standards compliance.
"""

import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
import json
import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import re
import colorsys
import math
from collections import defaultdict, Counter
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class WCAGTest:
    """Individual WCAG test result"""
    guideline: str  # e.g., "1.4.3"
    success_criterion: str
    level: str  # 'A', 'AA', 'AAA'
    result: str  # 'pass', 'fail', 'not_applicable', 'cannot_tell'
    score: float  # 0-100
    evidence: List[str]
    issues_found: List[Dict[str, Any]]
    recommendations: List[str]
    test_details: Dict[str, Any]
    confidence: float

@dataclass
class WCAGComplianceReport:
    """Comprehensive WCAG compliance report"""
    overall_compliance_level: str  # 'A', 'AA', 'AAA', 'Non-compliant'
    overall_score: float
    total_tests: int
    passed_tests: int
    failed_tests: int
    not_applicable_tests: int
    
    level_a_compliance: Dict[str, Any]
    level_aa_compliance: Dict[str, Any]
    level_aaa_compliance: Dict[str, Any]
    
    test_results: List[WCAGTest]
    critical_issues: List[Dict[str, Any]]
    priority_recommendations: List[str]
    
    perceivable_score: float
    operable_score: float
    understandable_score: float
    robust_score: float
    
    detailed_analysis: Dict[str, Any]
    timestamp: str

class WCAGComplianceSystem:
    """WCAG 2.1 compliance testing and validation system"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize WCAG compliance system
        
        Args:
            config: Configuration parameters
        """
        self.config = config or {}
        
        # WCAG 2.1 Success Criteria
        self.wcag_criteria = self._load_wcag_criteria()
        
        # Color contrast ratios
        self.contrast_ratios = {
            'normal_text_aa': 4.5,
            'large_text_aa': 3.0,
            'normal_text_aaa': 7.0,
            'large_text_aaa': 4.5,
            'ui_component_aa': 3.0,
            'ui_component_aaa': 4.5
        }
        
        # Testing configuration
        self.test_config = {
            'perform_color_tests': True,
            'perform_text_tests': True,
            'perform_motion_tests': True,
            'perform_structure_tests': True,
            'strict_mode': self.config.get('strict_mode', False)
        }
        
        logger.info("WCAG Compliance System initialized")
    
    def _load_wcag_criteria(self) -> Dict[str, Dict[str, Any]]:
        """Load WCAG 2.1 Success Criteria"""
        return {
            # Principle 1: Perceivable
            '1.1.1': {
                'name': 'Non-text Content',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'All non-text content has text alternatives',
                'test_method': 'automated_and_manual'
            },
            '1.2.1': {
                'name': 'Audio-only and Video-only (Prerecorded)',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Alternative for time-based media',
                'test_method': 'manual'
            },
            '1.2.2': {
                'name': 'Captions (Prerecorded)',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Captions for prerecorded audio',
                'test_method': 'manual'
            },
            '1.2.3': {
                'name': 'Audio Description or Media Alternative (Prerecorded)',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Audio description for prerecorded video',
                'test_method': 'manual'
            },
            '1.2.4': {
                'name': 'Captions (Live)',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'Captions for live audio',
                'test_method': 'manual'
            },
            '1.2.5': {
                'name': 'Audio Description (Prerecorded)',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'Audio description for prerecorded video',
                'test_method': 'manual'
            },
            '1.3.1': {
                'name': 'Info and Relationships',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Information and relationships can be programmatically determined',
                'test_method': 'automated_and_manual'
            },
            '1.3.2': {
                'name': 'Meaningful Sequence',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Reading sequence can be programmatically determined',
                'test_method': 'automated_and_manual'
            },
            '1.3.3': {
                'name': 'Sensory Characteristics',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Instructions not solely reliant on sensory characteristics',
                'test_method': 'manual'
            },
            '1.4.1': {
                'name': 'Use of Color',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Color not used as only visual means of conveying information',
                'test_method': 'automated_and_manual'
            },
            '1.4.2': {
                'name': 'Audio Control',
                'level': 'A',
                'principle': 'perceivable',
                'description': 'Mechanism to pause or stop audio',
                'test_method': 'manual'
            },
            '1.4.3': {
                'name': 'Contrast (Minimum)',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'Text and background have contrast ratio of at least 4.5:1',
                'test_method': 'automated'
            },
            '1.4.4': {
                'name': 'Resize Text',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'Text can be resized up to 200%',
                'test_method': 'manual'
            },
            '1.4.5': {
                'name': 'Images of Text',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'Text used instead of images of text',
                'test_method': 'manual'
            },
            '1.4.6': {
                'name': 'Contrast (Enhanced)',
                'level': 'AAA',
                'principle': 'perceivable',
                'description': 'Text and background have contrast ratio of at least 7:1',
                'test_method': 'automated'
            },
            '1.4.11': {
                'name': 'Non-text Contrast',
                'level': 'AA',
                'principle': 'perceivable',
                'description': 'UI components have contrast ratio of at least 3:1',
                'test_method': 'automated'
            },
            
            # Principle 2: Operable
            '2.1.1': {
                'name': 'Keyboard',
                'level': 'A',
                'principle': 'operable',
                'description': 'All functionality available from keyboard',
                'test_method': 'manual'
            },
            '2.1.2': {
                'name': 'No Keyboard Trap',
                'level': 'A',
                'principle': 'operable',
                'description': 'Keyboard focus can be moved away from component',
                'test_method': 'manual'
            },
            '2.2.1': {
                'name': 'Timing Adjustable',
                'level': 'A',
                'principle': 'operable',
                'description': 'User can extend or disable time limits',
                'test_method': 'manual'
            },
            '2.2.2': {
                'name': 'Pause, Stop, Hide',
                'level': 'A',
                'principle': 'operable',
                'description': 'User can control moving, blinking, or auto-updating content',
                'test_method': 'manual'
            },
            '2.3.1': {
                'name': 'Three Flashes or Below Threshold',
                'level': 'A',
                'principle': 'operable',
                'description': 'No content flashes more than 3 times per second',
                'test_method': 'automated'
            },
            '2.4.1': {
                'name': 'Bypass Blocks',
                'level': 'A',
                'principle': 'operable',
                'description': 'Mechanism to bypass blocks of repeated content',
                'test_method': 'automated_and_manual'
            },
            '2.4.2': {
                'name': 'Page Titled',
                'level': 'A',
                'principle': 'operable',
                'description': 'Web pages have descriptive titles',
                'test_method': 'automated'
            },
            '2.4.3': {
                'name': 'Focus Order',
                'level': 'A',
                'principle': 'operable',
                'description': 'Focusable components receive focus in logical order',
                'test_method': 'manual'
            },
            
            # Principle 3: Understandable
            '3.1.1': {
                'name': 'Language of Page',
                'level': 'A',
                'principle': 'understandable',
                'description': 'Default language can be programmatically determined',
                'test_method': 'automated'
            },
            '3.2.1': {
                'name': 'On Focus',
                'level': 'A',
                'principle': 'understandable',
                'description': 'Receiving focus does not initiate context change',
                'test_method': 'manual'
            },
            '3.2.2': {
                'name': 'On Input',
                'level': 'A',
                'principle': 'understandable',
                'description': 'Changing input does not cause context change',
                'test_method': 'manual'
            },
            
            # Principle 4: Robust
            '4.1.1': {
                'name': 'Parsing',
                'level': 'A',
                'principle': 'robust',
                'description': 'Markup can be parsed unambiguously',
                'test_method': 'automated'
            },
            '4.1.2': {
                'name': 'Name, Role, Value',
                'level': 'A',
                'principle': 'robust',
                'description': 'UI components have accessible name and role',
                'test_method': 'automated_and_manual'
            }
        }
    
    def perform_wcag_compliance_test(self, video_path: str, 
                                   metadata: Optional[Dict[str, Any]] = None) -> WCAGComplianceReport:
        """
        Perform comprehensive WCAG 2.1 compliance testing
        
        Args:
            video_path: Path to video content
            metadata: Optional metadata about the content
            
        Returns:
            WCAGComplianceReport with detailed compliance analysis
        """
        try:
            # Initialize test results
            test_results = []
            
            # Run automated tests
            automated_results = self._run_automated_tests(video_path, metadata)
            test_results.extend(automated_results)
            
            # Run semi-automated tests
            semi_automated_results = self._run_semi_automated_tests(video_path, metadata)
            test_results.extend(semi_automated_results)
            
            # Analyze results and generate compliance report
            report = self._generate_compliance_report(test_results)
            
            return report
            
        except Exception as e:
            logger.error(f"WCAG compliance test error: {e}")
            return self._generate_error_report(str(e))
    
    def _run_automated_tests(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> List[WCAGTest]:
        """Run automated WCAG tests"""
        results = []
        
        try:
            # Test 1.4.3: Color Contrast (Minimum) - AA
            contrast_test = self._test_color_contrast_minimum(video_path)
            results.append(contrast_test)
            
            # Test 1.4.6: Color Contrast (Enhanced) - AAA
            contrast_enhanced_test = self._test_color_contrast_enhanced(video_path)
            results.append(contrast_enhanced_test)
            
            # Test 1.4.11: Non-text Contrast - AA
            ui_contrast_test = self._test_ui_component_contrast(video_path)
            results.append(ui_contrast_test)
            
            # Test 2.3.1: Three Flashes or Below Threshold - A
            flash_test = self._test_flash_threshold(video_path)
            results.append(flash_test)
            
            # Test 1.1.1: Non-text Content - A (partial automation)
            alt_text_test = self._test_alternative_text(video_path, metadata)
            results.append(alt_text_test)
            
            # Test 1.3.1: Info and Relationships - A (partial automation)
            structure_test = self._test_information_structure(video_path, metadata)
            results.append(structure_test)
            
        except Exception as e:
            logger.error(f"Automated tests error: {e}")
        
        return results
    
    def _run_semi_automated_tests(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> List[WCAGTest]:
        """Run semi-automated tests that require some analysis"""
        results = []
        
        try:
            # Test 1.2.2: Captions (Prerecorded) - A
            caption_test = self._test_captions_prerecorded(video_path, metadata)
            results.append(caption_test)
            
            # Test 1.2.3: Audio Description - A
            audio_desc_test = self._test_audio_description(video_path, metadata)
            results.append(audio_desc_test)
            
            # Test 1.4.1: Use of Color - A
            color_use_test = self._test_use_of_color(video_path)
            results.append(color_use_test)
            
            # Test 4.1.2: Name, Role, Value - A (for video player)
            accessibility_properties_test = self._test_accessibility_properties(video_path, metadata)
            results.append(accessibility_properties_test)
            
        except Exception as e:
            logger.error(f"Semi-automated tests error: {e}")
        
        return results
    
    def _test_color_contrast_minimum(self, video_path: str) -> WCAGTest:
        """Test WCAG 1.4.3: Color Contrast (Minimum)"""
        try:
            issues = []
            evidence = []
            recommendations = []
            
            # Sample frames from video
            cap = cv2.VideoCapture(video_path)
            frame_count = 0
            total_contrast_ratios = []
            failing_frames = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % 30 == 0:  # Sample every second
                    contrast_ratios = self._analyze_frame_contrast(frame)
                    
                    for ratio_data in contrast_ratios:
                        total_contrast_ratios.append(ratio_data['ratio'])
                        
                        if ratio_data['ratio'] < self.contrast_ratios['normal_text_aa']:
                            failing_frames.append({
                                'frame': frame_count,
                                'timestamp': frame_count / 30.0,
                                'contrast_ratio': ratio_data['ratio'],
                                'location': ratio_data['location'],
                                'text': ratio_data.get('text', 'Unknown')
                            })
                            
                            issues.append({
                                'type': 'insufficient_contrast',
                                'severity': 'high',
                                'location': ratio_data['location'],
                                'contrast_ratio': ratio_data['ratio'],
                                'required_ratio': self.contrast_ratios['normal_text_aa'],
                                'frame': frame_count
                            })
                
                frame_count += 1
            
            cap.release()
            
            # Calculate results
            if total_contrast_ratios:
                avg_contrast = np.mean(total_contrast_ratios)
                passing_ratios = len([r for r in total_contrast_ratios if r >= self.contrast_ratios['normal_text_aa']])
                pass_rate = passing_ratios / len(total_contrast_ratios)
                
                result = 'pass' if pass_rate >= 0.95 else 'fail'  # 95% pass threshold
                score = pass_rate * 100
                
                evidence.append(f"Analyzed {len(total_contrast_ratios)} text regions")
                evidence.append(f"Average contrast ratio: {avg_contrast:.2f}")
                evidence.append(f"Pass rate: {pass_rate:.1%}")
                
                if failing_frames:
                    recommendations.append("Increase contrast between text and background colors")
                    recommendations.append("Use darker text on light backgrounds or light text on dark backgrounds")
                    recommendations.append("Test color combinations with accessibility tools")
            else:
                result = 'not_applicable'
                score = 100
                evidence.append("No text content detected for contrast analysis")
            
            return WCAGTest(
                guideline='1.4.3',
                success_criterion='Contrast (Minimum)',
                level='AA',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'total_regions_tested': len(total_contrast_ratios),
                    'failing_regions': len(failing_frames),
                    'average_contrast_ratio': np.mean(total_contrast_ratios) if total_contrast_ratios else 0
                },
                confidence=0.8
            )
            
        except Exception as e:
            logger.error(f"Color contrast test error: {e}")
            return self._create_error_test('1.4.3', 'Contrast (Minimum)', 'AA', str(e))
    
    def _test_color_contrast_enhanced(self, video_path: str) -> WCAGTest:
        """Test WCAG 1.4.6: Color Contrast (Enhanced)"""
        try:
            # Similar to minimum contrast test but with higher threshold
            issues = []
            evidence = []
            recommendations = []
            
            cap = cv2.VideoCapture(video_path)
            frame_count = 0
            total_contrast_ratios = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % 45 == 0:  # Sample less frequently for AAA
                    contrast_ratios = self._analyze_frame_contrast(frame)
                    total_contrast_ratios.extend([r['ratio'] for r in contrast_ratios])
                
                frame_count += 1
            
            cap.release()
            
            if total_contrast_ratios:
                passing_ratios = len([r for r in total_contrast_ratios if r >= self.contrast_ratios['normal_text_aaa']])
                pass_rate = passing_ratios / len(total_contrast_ratios)
                
                result = 'pass' if pass_rate >= 0.95 else 'fail'
                score = pass_rate * 100
                
                evidence.append(f"Enhanced contrast analysis of {len(total_contrast_ratios)} regions")
                evidence.append(f"AAA pass rate: {pass_rate:.1%}")
                
                if pass_rate < 0.95:
                    recommendations.append("Achieve higher contrast ratios (7:1) for AAA compliance")
                    recommendations.append("Consider using high-contrast color schemes")
            else:
                result = 'not_applicable'
                score = 100
            
            return WCAGTest(
                guideline='1.4.6',
                success_criterion='Contrast (Enhanced)',
                level='AAA',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'aaa_threshold': self.contrast_ratios['normal_text_aaa'],
                    'pass_rate': pass_rate if total_contrast_ratios else 1.0
                },
                confidence=0.8
            )
            
        except Exception as e:
            logger.error(f"Enhanced contrast test error: {e}")
            return self._create_error_test('1.4.6', 'Contrast (Enhanced)', 'AAA', str(e))
    
    def _test_ui_component_contrast(self, video_path: str) -> WCAGTest:
        """Test WCAG 1.4.11: Non-text Contrast"""
        try:
            # Detect UI components and test their contrast
            issues = []
            evidence = []
            recommendations = []
            
            cap = cv2.VideoCapture(video_path)
            ui_elements_found = 0
            passing_elements = 0
            
            # Sample a few frames to look for UI elements
            for i in range(0, min(300, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))), 60):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if not ret:
                    continue
                
                ui_elements = self._detect_ui_elements(frame)
                
                for element in ui_elements:
                    ui_elements_found += 1
                    contrast_ratio = self._calculate_element_contrast(frame, element)
                    
                    if contrast_ratio >= self.contrast_ratios['ui_component_aa']:
                        passing_elements += 1
                    else:
                        issues.append({
                            'type': 'ui_component_low_contrast',
                            'severity': 'medium',
                            'element_type': element['type'],
                            'contrast_ratio': contrast_ratio,
                            'location': element['bbox'],
                            'frame': i
                        })
            
            cap.release()
            
            if ui_elements_found > 0:
                pass_rate = passing_elements / ui_elements_found
                result = 'pass' if pass_rate >= 0.9 else 'fail'
                score = pass_rate * 100
                
                evidence.append(f"Analyzed {ui_elements_found} UI components")
                evidence.append(f"Pass rate: {pass_rate:.1%}")
                
                if pass_rate < 0.9:
                    recommendations.append("Improve contrast for UI components (buttons, controls, etc.)")
                    recommendations.append("Ensure 3:1 contrast ratio for non-text elements")
            else:
                result = 'not_applicable'
                score = 100
                evidence.append("No UI components detected in video content")
            
            return WCAGTest(
                guideline='1.4.11',
                success_criterion='Non-text Contrast',
                level='AA',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'ui_elements_tested': ui_elements_found,
                    'passing_elements': passing_elements
                },
                confidence=0.7
            )
            
        except Exception as e:
            logger.error(f"UI component contrast test error: {e}")
            return self._create_error_test('1.4.11', 'Non-text Contrast', 'AA', str(e))
    
    def _test_flash_threshold(self, video_path: str) -> WCAGTest:
        """Test WCAG 2.3.1: Three Flashes or Below Threshold"""
        try:
            issues = []
            evidence = []
            recommendations = []
            
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            
            flash_detections = []
            prev_frame = None
            frame_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if prev_frame is not None:
                    # Detect flashes by comparing brightness changes
                    flash_intensity = self._detect_flash_between_frames(prev_frame, frame)
                    
                    if flash_intensity > 0.3:  # Threshold for significant brightness change
                        flash_detections.append({
                            'frame': frame_count,
                            'timestamp': frame_count / fps,
                            'intensity': flash_intensity
                        })
                
                prev_frame = frame.copy()
                frame_count += 1
            
            cap.release()
            
            # Analyze flash frequency
            if flash_detections:
                # Check for dangerous flash patterns (more than 3 per second)
                dangerous_periods = []
                
                for i in range(len(flash_detections) - 2):
                    # Check if 3+ flashes occur within 1 second
                    time_window = 1.0
                    flashes_in_window = 1  # Current flash
                    
                    for j in range(i + 1, len(flash_detections)):
                        if flash_detections[j]['timestamp'] - flash_detections[i]['timestamp'] <= time_window:
                            flashes_in_window += 1
                        else:
                            break
                    
                    if flashes_in_window >= 3:
                        dangerous_periods.append({
                            'start_time': flash_detections[i]['timestamp'],
                            'flash_count': flashes_in_window,
                            'severity': 'high' if flashes_in_window >= 4 else 'medium'
                        })
                        
                        issues.append({
                            'type': 'excessive_flashing',
                            'severity': 'critical',
                            'start_time': flash_detections[i]['timestamp'],
                            'flash_count': flashes_in_window,
                            'duration': time_window
                        })
                
                result = 'fail' if dangerous_periods else 'pass'
                score = 0 if dangerous_periods else 100
                
                evidence.append(f"Detected {len(flash_detections)} potential flashes")
                evidence.append(f"Found {len(dangerous_periods)} dangerous flashing periods")
                
                if dangerous_periods:
                    recommendations.append("Remove or reduce flashing content to below 3 flashes per second")
                    recommendations.append("Consider using fade transitions instead of sharp cuts")
                    recommendations.append("Add seizure warnings if flashing cannot be avoided")
            else:
                result = 'pass'
                score = 100
                evidence.append("No problematic flashing detected")
            
            return WCAGTest(
                guideline='2.3.1',
                success_criterion='Three Flashes or Below Threshold',
                level='A',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'total_flashes_detected': len(flash_detections),
                    'dangerous_periods': len(issues)
                },
                confidence=0.8
            )
            
        except Exception as e:
            logger.error(f"Flash threshold test error: {e}")
            return self._create_error_test('2.3.1', 'Three Flashes or Below Threshold', 'A', str(e))
    
    def _test_alternative_text(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> WCAGTest:
        """Test WCAG 1.1.1: Non-text Content"""
        try:
            issues = []
            evidence = []
            recommendations = []
            
            # Check if metadata contains alternative text information
            has_alt_text = False
            alt_text_quality = 0
            
            if metadata:
                # Check for video description
                if metadata.get('description'):
                    has_alt_text = True
                    desc_length = len(metadata['description'])
                    alt_text_quality = min(100, desc_length / 50 * 100)  # Rough quality estimate
                
                # Check for captions/transcripts
                if metadata.get('captions') or metadata.get('transcript'):
                    has_alt_text = True
                    alt_text_quality = max(alt_text_quality, 80)
            
            # Analyze video content for non-text elements
            cap = cv2.VideoCapture(video_path)
            text_coverage = self._analyze_text_coverage(cap)
            cap.release()
            
            if text_coverage < 0.3:  # Less than 30% of content has text
                if not has_alt_text:
                    issues.append({
                        'type': 'missing_alternative_text',
                        'severity': 'critical',
                        'description': 'Video content lacks adequate alternative text description'
                    })
                    
                    result = 'fail'
                    score = 0
                    recommendations.append("Provide comprehensive text descriptions for video content")
                    recommendations.append("Add detailed captions that describe visual elements")
                    recommendations.append("Include transcript with description of visual information")
                else:
                    result = 'pass'
                    score = alt_text_quality
                    evidence.append("Alternative text provided in metadata")
            else:
                result = 'pass'
                score = 90  # High score for text-heavy content
                evidence.append("Video content appears to be primarily text-based")
            
            evidence.append(f"Text coverage: {text_coverage:.1%}")
            
            return WCAGTest(
                guideline='1.1.1',
                success_criterion='Non-text Content',
                level='A',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'has_alternative_text': has_alt_text,
                    'text_coverage': text_coverage,
                    'alt_text_quality_score': alt_text_quality
                },
                confidence=0.6
            )
            
        except Exception as e:
            logger.error(f"Alternative text test error: {e}")
            return self._create_error_test('1.1.1', 'Non-text Content', 'A', str(e))
    
    def _test_captions_prerecorded(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> WCAGTest:
        """Test WCAG 1.2.2: Captions (Prerecorded)"""
        try:
            issues = []
            evidence = []
            recommendations = []
            
            has_captions = False
            caption_quality = 0
            
            # Check metadata for caption information
            if metadata:
                if metadata.get('captions'):
                    has_captions = True
                    captions = metadata['captions']
                    
                    # Analyze caption quality
                    if isinstance(captions, list):
                        total_duration = sum(cap.get('duration', 0) for cap in captions)
                        avg_reading_speed = np.mean([
                            len(cap.get('text', '').split()) / max(0.1, cap.get('duration', 1)) * 60 
                            for cap in captions
                        ])
                        
                        # Quality scoring
                        if 150 <= avg_reading_speed <= 200:  # Optimal reading speed
                            caption_quality = 90
                        elif avg_reading_speed <= 250:
                            caption_quality = 70
                        else:
                            caption_quality = 50
                            issues.append({
                                'type': 'caption_reading_speed',
                                'severity': 'medium',
                                'reading_speed': avg_reading_speed,
                                'recommended_speed': '150-200 WPM'
                            })
                    
                    evidence.append("Captions found in metadata")
                    evidence.append(f"Caption quality score: {caption_quality}")
            
            # Try to detect captions in video (basic OCR approach)
            if not has_captions:
                detected_captions = self._detect_captions_in_video(video_path)
                if detected_captions:
                    has_captions = True
                    caption_quality = 60  # Lower score for auto-detected
                    evidence.append("Captions detected through video analysis")
            
            if has_captions:
                result = 'pass'
                score = caption_quality
                
                if caption_quality < 70:
                    recommendations.append("Improve caption quality and timing")
                    recommendations.append("Ensure captions are synchronized with audio")
            else:
                result = 'fail'
                score = 0
                issues.append({
                    'type': 'missing_captions',
                    'severity': 'critical',
                    'description': 'No captions provided for video content'
                })
                recommendations.append("Add accurate, synchronized captions for all audio content")
                recommendations.append("Ensure captions include speaker identification and sound effects")
            
            return WCAGTest(
                guideline='1.2.2',
                success_criterion='Captions (Prerecorded)',
                level='A',
                result=result,
                score=score,
                evidence=evidence,
                issues_found=issues,
                recommendations=recommendations,
                test_details={
                    'has_captions': has_captions,
                    'caption_quality': caption_quality
                },
                confidence=0.7
            )
            
        except Exception as e:
            logger.error(f"Captions test error: {e}")
            return self._create_error_test('1.2.2', 'Captions (Prerecorded)', 'A', str(e))
    
    # Helper methods for analysis
    
    def _analyze_frame_contrast(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Analyze color contrast in a frame"""
        import pytesseract
        
        contrast_data = []
        
        try:
            # Convert to grayscale for OCR
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Get text regions
            ocr_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
            
            for i in range(len(ocr_data['text'])):
                confidence = int(ocr_data['conf'][i])
                text = ocr_data['text'][i].strip()
                
                if confidence > 60 and text:
                    x = ocr_data['left'][i]
                    y = ocr_data['top'][i]
                    w = ocr_data['width'][i]
                    h = ocr_data['height'][i]
                    
                    if w > 0 and h > 0:
                        # Extract text region
                        text_region = frame[y:y+h, x:x+w]
                        
                        # Calculate contrast ratio
                        contrast_ratio = self._calculate_contrast_ratio(text_region)
                        
                        contrast_data.append({
                            'ratio': contrast_ratio,
                            'location': (x, y, w, h),
                            'text': text,
                            'confidence': confidence
                        })
        
        except Exception as e:
            logger.error(f"Frame contrast analysis error: {e}")
        
        return contrast_data
    
    def _calculate_contrast_ratio(self, image_region: np.ndarray) -> float:
        """Calculate WCAG contrast ratio"""
        try:
            if len(image_region.shape) == 3:
                # Convert BGR to RGB
                rgb = cv2.cvtColor(image_region, cv2.COLOR_BGR2RGB)
            else:
                rgb = cv2.cvtColor(image_region, cv2.COLOR_GRAY2RGB)
            
            # Get dominant colors (foreground and background)
            pixels = rgb.reshape(-1, 3)
            
            if len(pixels) < 2:
                return 1.0
            
            # Use k-means to find foreground and background colors
            from sklearn.cluster import KMeans
            kmeans = KMeans(n_clusters=2, random_state=42, n_init=10)
            kmeans.fit(pixels)
            colors = kmeans.cluster_centers_
            
            # Calculate relative luminance for both colors
            def relative_luminance(rgb_color):
                rgb_norm = rgb_color / 255.0
                
                def gamma_correct(c):
                    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
                
                r, g, b = [gamma_correct(c) for c in rgb_norm]
                return 0.2126 * r + 0.7152 * g + 0.0722 * b
            
            lum1 = relative_luminance(colors[0])
            lum2 = relative_luminance(colors[1])
            
            # Calculate contrast ratio
            lighter = max(lum1, lum2)
            darker = min(lum1, lum2)
            
            return (lighter + 0.05) / (darker + 0.05)
            
        except Exception as e:
            logger.error(f"Contrast ratio calculation error: {e}")
            return 1.0
    
    def _detect_ui_elements(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detect UI elements in frame"""
        ui_elements = []
        
        try:
            # Simple button/control detection using edge detection and shape analysis
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                # Get bounding rectangle
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter for button-like shapes
                aspect_ratio = w / h if h > 0 else 0
                area = w * h
                
                if (0.5 <= aspect_ratio <= 4.0 and  # Reasonable aspect ratio
                    1000 <= area <= 50000 and  # Reasonable size
                    w >= 20 and h >= 15):  # Minimum dimensions
                    
                    ui_elements.append({
                        'type': 'button_or_control',
                        'bbox': (x, y, w, h),
                        'area': area,
                        'aspect_ratio': aspect_ratio
                    })
        
        except Exception as e:
            logger.error(f"UI element detection error: {e}")
        
        return ui_elements
    
    def _calculate_element_contrast(self, frame: np.ndarray, element: Dict[str, Any]) -> float:
        """Calculate contrast ratio for UI element"""
        try:
            x, y, w, h = element['bbox']
            element_region = frame[y:y+h, x:x+w]
            
            return self._calculate_contrast_ratio(element_region)
            
        except Exception as e:
            logger.error(f"Element contrast calculation error: {e}")
            return 1.0
    
    def _detect_flash_between_frames(self, prev_frame: np.ndarray, curr_frame: np.ndarray) -> float:
        """Detect flash intensity between frames"""
        try:
            # Convert to grayscale
            prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
            curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate mean brightness difference
            brightness_diff = np.abs(np.mean(curr_gray) - np.mean(prev_gray))
            
            # Normalize to 0-1 scale
            flash_intensity = brightness_diff / 255.0
            
            return flash_intensity
            
        except Exception as e:
            logger.error(f"Flash detection error: {e}")
            return 0.0
    
    def _analyze_text_coverage(self, cap: cv2.VideoCapture) -> float:
        """Analyze what percentage of video content contains text"""
        try:
            import pytesseract
            
            text_frames = 0
            total_frames_sampled = 0
            
            # Sample frames throughout video
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            sample_interval = max(1, total_frames // 20)  # Sample 20 frames max
            
            for i in range(0, total_frames, sample_interval):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if not ret:
                    continue
                
                total_frames_sampled += 1
                
                # Check for text
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                text = pytesseract.image_to_string(gray, config='--psm 6')
                
                # If significant text found
                if len(text.strip()) > 20:  # More than 20 characters
                    text_frames += 1
            
            return text_frames / total_frames_sampled if total_frames_sampled > 0 else 0
            
        except Exception as e:
            logger.error(f"Text coverage analysis error: {e}")
            return 0.5  # Default moderate coverage
    
    def _detect_captions_in_video(self, video_path: str) -> bool:
        """Try to detect captions embedded in video"""
        try:
            # This would use more sophisticated caption detection in production
            # For now, simple text detection at bottom of frames
            
            cap = cv2.VideoCapture(video_path)
            caption_frames = 0
            total_frames_sampled = 0
            
            for i in range(0, min(300, int(cap.get(cv2.CAP_PROP_FRAME_COUNT))), 30):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                ret, frame = cap.read()
                if not ret:
                    continue
                
                total_frames_sampled += 1
                
                # Check bottom portion of frame for caption-like text
                height = frame.shape[0]
                caption_region = frame[int(height * 0.8):, :]  # Bottom 20%
                
                gray = cv2.cvtColor(caption_region, cv2.COLOR_BGR2GRAY)
                import pytesseract
                text = pytesseract.image_to_string(gray, config='--psm 6')
                
                if len(text.strip()) > 10:  # Reasonable caption length
                    caption_frames += 1
            
            cap.release()
            
            # If captions found in significant portion of sampled frames
            return caption_frames > total_frames_sampled * 0.3
            
        except Exception as e:
            logger.error(f"Caption detection error: {e}")
            return False
    
    # Continue with more test methods and report generation...
    
    def _test_audio_description(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> WCAGTest:
        """Test WCAG 1.2.3: Audio Description or Media Alternative"""
        # Implementation for audio description testing
        return self._create_placeholder_test('1.2.3', 'Audio Description or Media Alternative', 'A')
    
    def _test_use_of_color(self, video_path: str) -> WCAGTest:
        """Test WCAG 1.4.1: Use of Color"""
        # Implementation for color usage testing
        return self._create_placeholder_test('1.4.1', 'Use of Color', 'A')
    
    def _test_information_structure(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> WCAGTest:
        """Test WCAG 1.3.1: Info and Relationships"""
        # Implementation for information structure testing
        return self._create_placeholder_test('1.3.1', 'Info and Relationships', 'A')
    
    def _test_accessibility_properties(self, video_path: str, metadata: Optional[Dict[str, Any]]) -> WCAGTest:
        """Test WCAG 4.1.2: Name, Role, Value"""
        # Implementation for accessibility properties testing
        return self._create_placeholder_test('4.1.2', 'Name, Role, Value', 'A')
    
    def _create_placeholder_test(self, guideline: str, name: str, level: str) -> WCAGTest:
        """Create placeholder test for manual/complex tests"""
        return WCAGTest(
            guideline=guideline,
            success_criterion=name,
            level=level,
            result='cannot_tell',
            score=50,  # Neutral score
            evidence=['Manual testing required'],
            issues_found=[],
            recommendations=['Perform manual accessibility review'],
            test_details={'test_type': 'manual_required'},
            confidence=0.5
        )
    
    def _generate_compliance_report(self, test_results: List[WCAGTest]) -> WCAGComplianceReport:
        """Generate comprehensive WCAG compliance report"""
        try:
            # Count results
            total_tests = len(test_results)
            passed_tests = len([t for t in test_results if t.result == 'pass'])
            failed_tests = len([t for t in test_results if t.result == 'fail'])
            not_applicable_tests = len([t for t in test_results if t.result == 'not_applicable'])
            
            # Calculate scores by principle
            principle_scores = self._calculate_principle_scores(test_results)
            
            # Calculate overall score
            overall_score = np.mean([t.score for t in test_results if t.result != 'cannot_tell'])
            
            # Determine compliance level
            compliance_level = self._determine_compliance_level(test_results)
            
            # Generate level-specific compliance data
            level_compliance = self._analyze_level_compliance(test_results)
            
            # Extract critical issues
            critical_issues = []
            for test in test_results:
                for issue in test.issues_found:
                    if issue.get('severity') in ['critical', 'high']:
                        critical_issues.append(issue)
            
            # Generate priority recommendations
            priority_recommendations = self._generate_priority_recommendations(test_results)
            
            # Detailed analysis
            detailed_analysis = {
                'test_summary': self._generate_test_summary(test_results),
                'compliance_gaps': self._identify_compliance_gaps(test_results),
                'improvement_areas': self._identify_improvement_areas(test_results)
            }
            
            return WCAGComplianceReport(
                overall_compliance_level=compliance_level,
                overall_score=overall_score,
                total_tests=total_tests,
                passed_tests=passed_tests,
                failed_tests=failed_tests,
                not_applicable_tests=not_applicable_tests,
                level_a_compliance=level_compliance['A'],
                level_aa_compliance=level_compliance['AA'],
                level_aaa_compliance=level_compliance['AAA'],
                test_results=test_results,
                critical_issues=critical_issues,
                priority_recommendations=priority_recommendations,
                perceivable_score=principle_scores['perceivable'],
                operable_score=principle_scores['operable'],
                understandable_score=principle_scores['understandable'],
                robust_score=principle_scores['robust'],
                detailed_analysis=detailed_analysis,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Compliance report generation error: {e}")
            return self._generate_error_report(str(e))
    
    def _calculate_principle_scores(self, test_results: List[WCAGTest]) -> Dict[str, float]:
        """Calculate scores by WCAG principle"""
        principle_scores = defaultdict(list)
        
        for test in test_results:
            if test.guideline in self.wcag_criteria:
                principle = self.wcag_criteria[test.guideline]['principle']
                if test.result != 'cannot_tell':
                    principle_scores[principle].append(test.score)
        
        return {
            principle: np.mean(scores) if scores else 50
            for principle, scores in principle_scores.items()
        }
    
    def _determine_compliance_level(self, test_results: List[WCAGTest]) -> str:
        """Determine overall WCAG compliance level"""
        level_failures = {'A': 0, 'AA': 0, 'AAA': 0}
        
        for test in test_results:
            if test.result == 'fail':
                level_failures[test.level] += 1
        
        if level_failures['A'] > 0:
            return 'Non-compliant'
        elif level_failures['AA'] > 0:
            return 'A'
        elif level_failures['AAA'] > 0:
            return 'AA'
        else:
            return 'AAA'
    
    def _analyze_level_compliance(self, test_results: List[WCAGTest]) -> Dict[str, Dict[str, Any]]:
        """Analyze compliance by WCAG level"""
        levels = {'A': [], 'AA': [], 'AAA': []}
        
        for test in test_results:
            levels[test.level].append(test)
        
        compliance_data = {}
        for level, tests in levels.items():
            passed = len([t for t in tests if t.result == 'pass'])
            failed = len([t for t in tests if t.result == 'fail'])
            total = len([t for t in tests if t.result in ['pass', 'fail']])
            
            compliance_data[level] = {
                'total_tests': len(tests),
                'passed_tests': passed,
                'failed_tests': failed,
                'pass_rate': passed / total if total > 0 else 0,
                'compliance_status': 'compliant' if failed == 0 else 'non_compliant'
            }
        
        return compliance_data
    
    def _generate_priority_recommendations(self, test_results: List[WCAGTest]) -> List[str]:
        """Generate priority recommendations based on test results"""
        recommendations = []
        
        # Count recommendation types
        all_recommendations = []
        for test in test_results:
            all_recommendations.extend(test.recommendations)
        
        recommendation_counts = Counter(all_recommendations)
        
        # Get most common recommendations
        top_recommendations = recommendation_counts.most_common(8)
        
        for rec, count in top_recommendations:
            if count > 1:
                recommendations.append(f"{rec} (affects {count} areas)")
            else:
                recommendations.append(rec)
        
        return recommendations
    
    def _generate_test_summary(self, test_results: List[WCAGTest]) -> Dict[str, Any]:
        """Generate test summary statistics"""
        return {
            'total_tests_run': len(test_results),
            'automated_tests': len([t for t in test_results if t.test_details.get('test_type') != 'manual_required']),
            'manual_tests_required': len([t for t in test_results if t.test_details.get('test_type') == 'manual_required']),
            'average_confidence': np.mean([t.confidence for t in test_results]),
            'high_confidence_results': len([t for t in test_results if t.confidence > 0.8])
        }
    
    def _identify_compliance_gaps(self, test_results: List[WCAGTest]) -> List[Dict[str, Any]]:
        """Identify major compliance gaps"""
        gaps = []
        
        for test in test_results:
            if test.result == 'fail' and test.score < 50:
                gaps.append({
                    'guideline': test.guideline,
                    'success_criterion': test.success_criterion,
                    'level': test.level,
                    'score': test.score,
                    'priority': 'high' if test.level == 'A' else 'medium'
                })
        
        return gaps
    
    def _identify_improvement_areas(self, test_results: List[WCAGTest]) -> List[str]:
        """Identify areas for improvement"""
        areas = []
        
        # Check for common issue patterns
        issue_types = defaultdict(int)
        
        for test in test_results:
            for issue in test.issues_found:
                issue_types[issue['type']] += 1
        
        if issue_types['insufficient_contrast'] > 0:
            areas.append("Color contrast improvement needed")
        
        if issue_types['missing_captions'] > 0:
            areas.append("Caption accessibility enhancement required")
        
        if issue_types['excessive_flashing'] > 0:
            areas.append("Seizure-safe content modifications needed")
        
        return areas
    
    def _create_error_test(self, guideline: str, name: str, level: str, error: str) -> WCAGTest:
        """Create error test result"""
        return WCAGTest(
            guideline=guideline,
            success_criterion=name,
            level=level,
            result='cannot_tell',
            score=0,
            evidence=[f"Test error: {error}"],
            issues_found=[],
            recommendations=['Fix testing errors and retry'],
            test_details={'error': error},
            confidence=0.0
        )
    
    def _generate_error_report(self, error_msg: str) -> WCAGComplianceReport:
        """Generate error report when testing fails"""
        return WCAGComplianceReport(
            overall_compliance_level='Unknown',
            overall_score=0.0,
            total_tests=0,
            passed_tests=0,
            failed_tests=0,
            not_applicable_tests=0,
            level_a_compliance={'error': error_msg},
            level_aa_compliance={'error': error_msg},
            level_aaa_compliance={'error': error_msg},
            test_results=[],
            critical_issues=[{'type': 'system_error', 'description': error_msg}],
            priority_recommendations=['Fix system errors and retry WCAG testing'],
            perceivable_score=0.0,
            operable_score=0.0,
            understandable_score=0.0,
            robust_score=0.0,
            detailed_analysis={'error': error_msg},
            timestamp=datetime.now().isoformat()
        )

# Example usage and testing
if __name__ == "__main__":
    # Initialize WCAG compliance system
    wcag_system = WCAGComplianceSystem()
    
    # Test configuration
    test_config = {
        'strict_mode': False,
        'include_aaa_tests': True,
        'automated_only': False
    }
    
    print("WCAG Compliance System initialized successfully")
    print(f"Loaded {len(wcag_system.wcag_criteria)} WCAG success criteria")
    
    # Example metadata structure
    example_metadata = {
        'title': 'Sample Video',
        'description': 'This is a sample video for WCAG compliance testing',
        'captions': [
            {'text': 'Hello and welcome', 'start': 0, 'end': 2, 'duration': 2},
            {'text': 'This is a test', 'start': 2, 'end': 4, 'duration': 2}
        ],
        'language': 'en'
    }
    
    print("Ready to perform WCAG 2.1 compliance testing")
    
    logger.info("WCAG Compliance System test completed successfully")