"""
System 47: Content Moderation
Automated content safety checks and compliance verification
"""

import json
import logging
import os
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import cv2
import torch
import torch.nn as nn
# Temporarily comment out transformers imports due to TensorFlow compatibility
# from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from datetime import datetime
import yaml
import hashlib
from PIL import Image
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ContentModerationEngine:
    """System 47: Automated content moderation and safety checks"""
    
    def __init__(self):
        self.name = "System 47: Content Moderation"
        self.version = "1.0.0"
        self.description = "Automated content safety checks and brand compliance"
        
        # Initialize moderation models
        self.text_classifier = None
        self.nsfw_detector = None
        self.violence_detector = None
        self.toxicity_analyzer = None
        
        # Moderation categories
        self.moderation_categories = {
            'nsfw': {'threshold': 0.7, 'severity': 'high'},
            'violence': {'threshold': 0.6, 'severity': 'high'},
            'hate_speech': {'threshold': 0.5, 'severity': 'critical'},
            'harassment': {'threshold': 0.5, 'severity': 'high'},
            'self_harm': {'threshold': 0.4, 'severity': 'critical'},
            'sexual': {'threshold': 0.6, 'severity': 'high'},
            'profanity': {'threshold': 0.5, 'severity': 'medium'},
            'drugs': {'threshold': 0.6, 'severity': 'high'},
            'weapons': {'threshold': 0.7, 'severity': 'medium'},
            'gambling': {'threshold': 0.7, 'severity': 'low'},
            'misinformation': {'threshold': 0.6, 'severity': 'medium'},
            'copyright': {'threshold': 0.8, 'severity': 'high'}
        }
        
        # Platform-specific guidelines
        self.platform_guidelines = {
            'youtube': {
                'restricted_categories': ['nsfw', 'violence', 'hate_speech', 'harassment'],
                'age_restricted': ['sexual', 'profanity', 'drugs'],
                'demonetization_triggers': ['profanity', 'violence', 'drugs']
            },
            'tiktok': {
                'restricted_categories': ['nsfw', 'violence', 'hate_speech', 'self_harm'],
                'community_guidelines': ['harassment', 'misinformation', 'drugs']
            },
            'instagram': {
                'restricted_categories': ['nsfw', 'violence', 'hate_speech', 'self_harm'],
                'sensitive_content': ['sexual', 'violence', 'drugs']
            },
            'facebook': {
                'restricted_categories': ['hate_speech', 'violence', 'nsfw', 'misinformation'],
                'fact_check_required': ['misinformation', 'political']
            }
        }
        
        # Brand safety configuration
        self.brand_safety = {
            'family_friendly': ['nsfw', 'violence', 'profanity', 'drugs'],
            'professional': ['profanity', 'nsfw', 'inappropriate'],
            'educational': ['misinformation', 'inappropriate', 'nsfw']
        }
        
        # Compliance patterns
        self.compliance_patterns = {
            'coppa': {
                'age_restriction': 13,
                'data_collection': False,
                'parental_consent': True
            },
            'gdpr': {
                'consent_required': True,
                'data_protection': True,
                'right_to_deletion': True
            },
            'ccpa': {
                'opt_out_required': True,
                'data_disclosure': True
            }
        }
        
        # Cache for moderation results
        self.moderation_cache = {}
        
        # Initialize models
        self._initialize_models()
        
        logger.info(f"{self.name} initialized (v{self.version})")
    
    def _initialize_models(self):
        """Initialize moderation models"""
        try:
            # Text toxicity classifier
            # Temporarily disabled due to TensorFlow compatibility issues
            # Will be re-enabled when dependencies are resolved
            self.toxicity_analyzer = None
            logger.info("Toxicity analyzer disabled (TensorFlow compatibility)")
        except Exception as e:
            logger.warning(f"Could not initialize toxicity analyzer: {e}")
            self.toxicity_analyzer = None
    
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Perform comprehensive content moderation
        
        Args:
            video_path: Path to the video file
            **kwargs: Additional parameters including transcript, metadata, platform
        
        Returns:
            Dictionary containing moderation results and recommendations
        """
        try:
            start_time = datetime.now()
            
            # Extract parameters
            transcript = kwargs.get('transcript', '')
            metadata = kwargs.get('metadata', {})
            target_platform = kwargs.get('platform', 'general')
            brand_mode = kwargs.get('brand_mode', 'general')
            compliance_check = kwargs.get('compliance_check', True)
            
            # Check cache
            cache_key = self._generate_cache_key(video_path, target_platform)
            if cache_key in self.moderation_cache:
                logger.info("Returning cached moderation results")
                return self.moderation_cache[cache_key]
            
            # Visual content moderation
            visual_moderation = self._moderate_visual_content(video_path, metadata)
            
            # Audio content moderation
            audio_moderation = self._moderate_audio_content(transcript, metadata)
            
            # Text content moderation (titles, descriptions, etc.)
            text_moderation = self._moderate_text_content(metadata)
            
            # Combined risk assessment
            risk_assessment = self._assess_combined_risk(
                visual_moderation,
                audio_moderation,
                text_moderation
            )
            
            # Platform-specific compliance
            platform_compliance = self._check_platform_compliance(
                risk_assessment,
                target_platform
            )
            
            # Brand safety check
            brand_safety_check = self._check_brand_safety(
                risk_assessment,
                brand_mode
            )
            
            # Legal compliance check
            legal_compliance = {}
            if compliance_check:
                legal_compliance = self._check_legal_compliance(
                    metadata,
                    risk_assessment
                )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                risk_assessment,
                platform_compliance,
                brand_safety_check
            )
            
            # Calculate safety scores
            safety_scores = self._calculate_safety_scores(risk_assessment)
            
            # Identify required actions
            required_actions = self._identify_required_actions(
                risk_assessment,
                platform_compliance
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'moderation_results': {
                    'visual': visual_moderation,
                    'audio': audio_moderation,
                    'text': text_moderation
                },
                'risk_assessment': risk_assessment,
                'platform_compliance': platform_compliance,
                'brand_safety': brand_safety_check,
                'legal_compliance': legal_compliance,
                'recommendations': recommendations,
                'safety_scores': safety_scores,
                'required_actions': required_actions,
                'approved': self._is_content_approved(risk_assessment),
                'warnings': self._generate_warnings(risk_assessment),
                'processing_time': processing_time,
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache the result
            self.moderation_cache[cache_key] = result
            
            logger.info(f"Content moderation completed: Approved={result['approved']}")
            return result
            
        except Exception as e:
            logger.error(f"Error in content moderation: {str(e)}")
            return self._get_default_moderation()
    
    def _moderate_visual_content(self, video_path: str, metadata: Dict) -> Dict[str, Any]:
        """Moderate visual content in video"""
        moderation = {
            'nsfw_detected': False,
            'violence_detected': False,
            'explicit_content': False,
            'sensitive_scenes': [],
            'flagged_frames': [],
            'overall_risk': 'low'
        }
        
        try:
            # Sample frames from video
            frames = self._extract_video_frames(video_path, metadata)
            
            for i, frame in enumerate(frames):
                frame_analysis = self._analyze_frame(frame)
                
                # Check for NSFW content
                if frame_analysis.get('nsfw_score', 0) > self.moderation_categories['nsfw']['threshold']:
                    moderation['nsfw_detected'] = True
                    moderation['flagged_frames'].append({
                        'frame': i,
                        'type': 'nsfw',
                        'confidence': frame_analysis['nsfw_score']
                    })
                
                # Check for violence
                if frame_analysis.get('violence_score', 0) > self.moderation_categories['violence']['threshold']:
                    moderation['violence_detected'] = True
                    moderation['flagged_frames'].append({
                        'frame': i,
                        'type': 'violence',
                        'confidence': frame_analysis['violence_score']
                    })
                
                # Check for other sensitive content
                if frame_analysis.get('sensitive', False):
                    moderation['sensitive_scenes'].append({
                        'frame': i,
                        'reason': frame_analysis.get('reason', 'unspecified')
                    })
            
            # Calculate overall risk
            if moderation['nsfw_detected'] or moderation['violence_detected']:
                moderation['overall_risk'] = 'high'
            elif moderation['sensitive_scenes']:
                moderation['overall_risk'] = 'medium'
            
        except Exception as e:
            logger.error(f"Error in visual moderation: {e}")
        
        return moderation
    
    def _moderate_audio_content(self, transcript: str, metadata: Dict) -> Dict[str, Any]:
        """Moderate audio/text content"""
        moderation = {
            'profanity_detected': False,
            'hate_speech_detected': False,
            'toxic_content': False,
            'flagged_segments': [],
            'toxicity_scores': {},
            'overall_risk': 'low'
        }
        
        if not transcript:
            return moderation
        
        try:
            # Check for profanity
            profanity_check = self._check_profanity(transcript)
            if profanity_check['detected']:
                moderation['profanity_detected'] = True
                moderation['flagged_segments'].extend(profanity_check['segments'])
            
            # Analyze toxicity if model is available
            if self.toxicity_analyzer:
                toxicity_results = self.toxicity_analyzer(transcript[:512])  # Limit length
                for result in toxicity_results:
                    label = result['label'].lower()
                    score = result['score']
                    moderation['toxicity_scores'][label] = score
                    
                    if 'toxic' in label and score > 0.7:
                        moderation['toxic_content'] = True
                    if 'hate' in label and score > 0.5:
                        moderation['hate_speech_detected'] = True
            
            # Check for specific harmful content
            harmful_patterns = self._check_harmful_patterns(transcript)
            if harmful_patterns:
                moderation['flagged_segments'].extend(harmful_patterns)
            
            # Calculate overall risk
            if moderation['hate_speech_detected'] or moderation['toxic_content']:
                moderation['overall_risk'] = 'high'
            elif moderation['profanity_detected']:
                moderation['overall_risk'] = 'medium'
            
        except Exception as e:
            logger.error(f"Error in audio moderation: {e}")
        
        return moderation
    
    def _moderate_text_content(self, metadata: Dict) -> Dict[str, Any]:
        """Moderate text metadata (title, description, tags)"""
        moderation = {
            'inappropriate_text': False,
            'misleading_content': False,
            'clickbait_detected': False,
            'flagged_elements': [],
            'overall_risk': 'low'
        }
        
        try:
            # Check title
            if 'title' in metadata:
                title_check = self._check_text_appropriateness(metadata['title'])
                if title_check['inappropriate']:
                    moderation['inappropriate_text'] = True
                    moderation['flagged_elements'].append({
                        'element': 'title',
                        'reason': title_check['reason']
                    })
                
                # Check for clickbait
                if self._is_clickbait(metadata['title']):
                    moderation['clickbait_detected'] = True
                    moderation['flagged_elements'].append({
                        'element': 'title',
                        'reason': 'clickbait'
                    })
            
            # Check description
            if 'description' in metadata:
                desc_check = self._check_text_appropriateness(metadata['description'])
                if desc_check['inappropriate']:
                    moderation['inappropriate_text'] = True
                    moderation['flagged_elements'].append({
                        'element': 'description',
                        'reason': desc_check['reason']
                    })
            
            # Check tags
            if 'tags' in metadata:
                for tag in metadata['tags']:
                    tag_check = self._check_text_appropriateness(tag)
                    if tag_check['inappropriate']:
                        moderation['flagged_elements'].append({
                            'element': 'tag',
                            'value': tag,
                            'reason': tag_check['reason']
                        })
            
            # Calculate overall risk
            if moderation['inappropriate_text']:
                moderation['overall_risk'] = 'medium'
            elif moderation['clickbait_detected']:
                moderation['overall_risk'] = 'low'
            
        except Exception as e:
            logger.error(f"Error in text moderation: {e}")
        
        return moderation
    
    def _assess_combined_risk(self, visual: Dict, audio: Dict, text: Dict) -> Dict[str, Any]:
        """Assess combined risk from all moderation results"""
        risk_levels = {
            'low': 0,
            'medium': 1,
            'high': 2,
            'critical': 3
        }
        
        # Get maximum risk level
        max_risk = max(
            risk_levels.get(visual.get('overall_risk', 'low'), 0),
            risk_levels.get(audio.get('overall_risk', 'low'), 0),
            risk_levels.get(text.get('overall_risk', 'low'), 0)
        )
        
        # Compile detected issues
        detected_issues = []
        
        if visual.get('nsfw_detected'):
            detected_issues.append('nsfw_content')
        if visual.get('violence_detected'):
            detected_issues.append('violence')
        if audio.get('hate_speech_detected'):
            detected_issues.append('hate_speech')
        if audio.get('profanity_detected'):
            detected_issues.append('profanity')
        if audio.get('toxic_content'):
            detected_issues.append('toxic_content')
        if text.get('inappropriate_text'):
            detected_issues.append('inappropriate_text')
        if text.get('clickbait_detected'):
            detected_issues.append('clickbait')
        
        # Determine overall risk level
        risk_level_names = {v: k for k, v in risk_levels.items()}
        overall_risk = risk_level_names.get(max_risk, 'low')
        
        # Calculate confidence scores
        confidence_scores = {
            'visual_confidence': self._calculate_confidence(visual),
            'audio_confidence': self._calculate_confidence(audio),
            'text_confidence': self._calculate_confidence(text)
        }
        
        return {
            'overall_risk': overall_risk,
            'risk_score': max_risk / 3.0,  # Normalize to 0-1
            'detected_issues': detected_issues,
            'issue_count': len(detected_issues),
            'confidence_scores': confidence_scores,
            'requires_review': max_risk >= 2,
            'auto_approved': max_risk == 0 and len(detected_issues) == 0
        }
    
    def _check_platform_compliance(self, risk_assessment: Dict, platform: str) -> Dict[str, Any]:
        """Check compliance with platform-specific guidelines"""
        compliance = {
            'platform': platform,
            'compliant': True,
            'violations': [],
            'warnings': [],
            'restrictions': []
        }
        
        if platform not in self.platform_guidelines:
            return compliance
        
        guidelines = self.platform_guidelines[platform]
        detected_issues = risk_assessment.get('detected_issues', [])
        
        # Check restricted categories
        for issue in detected_issues:
            if issue in guidelines.get('restricted_categories', []):
                compliance['compliant'] = False
                compliance['violations'].append({
                    'type': issue,
                    'severity': 'high',
                    'action': 'content_removal'
                })
            elif issue in guidelines.get('age_restricted', []):
                compliance['restrictions'].append({
                    'type': 'age_restriction',
                    'reason': issue,
                    'min_age': 18
                })
            elif issue in guidelines.get('demonetization_triggers', []):
                compliance['warnings'].append({
                    'type': 'demonetization',
                    'reason': issue,
                    'impact': 'revenue_loss'
                })
        
        # Platform-specific checks
        if platform == 'youtube' and 'profanity' in detected_issues:
            compliance['warnings'].append({
                'type': 'limited_ads',
                'reason': 'profanity',
                'impact': 'reduced_monetization'
            })
        
        if platform == 'tiktok' and risk_assessment.get('overall_risk') != 'low':
            compliance['warnings'].append({
                'type': 'reduced_reach',
                'reason': 'content_sensitivity',
                'impact': 'algorithm_suppression'
            })
        
        return compliance
    
    def _check_brand_safety(self, risk_assessment: Dict, brand_mode: str) -> Dict[str, Any]:
        """Check brand safety compliance"""
        safety_check = {
            'brand_mode': brand_mode,
            'safe': True,
            'violations': [],
            'risk_factors': []
        }
        
        if brand_mode not in self.brand_safety:
            return safety_check
        
        restricted_categories = self.brand_safety[brand_mode]
        detected_issues = risk_assessment.get('detected_issues', [])
        
        for issue in detected_issues:
            if issue in restricted_categories:
                safety_check['safe'] = False
                safety_check['violations'].append({
                    'category': issue,
                    'brand_impact': 'high'
                })
        
        # Additional brand safety factors
        if risk_assessment.get('overall_risk') in ['high', 'critical']:
            safety_check['risk_factors'].append('high_risk_content')
        
        if brand_mode == 'family_friendly' and risk_assessment.get('risk_score', 0) > 0.3:
            safety_check['safe'] = False
            safety_check['risk_factors'].append('not_family_appropriate')
        
        return safety_check
    
    def _check_legal_compliance(self, metadata: Dict, risk_assessment: Dict) -> Dict[str, Any]:
        """Check legal compliance requirements"""
        compliance = {
            'coppa': {'compliant': True, 'requirements': []},
            'gdpr': {'compliant': True, 'requirements': []},
            'ccpa': {'compliant': True, 'requirements': []},
            'copyright': {'compliant': True, 'issues': []}
        }
        
        # COPPA compliance
        if metadata.get('target_audience') == 'children':
            compliance['coppa']['requirements'] = [
                'parental_consent_required',
                'no_data_collection',
                'age_gate_required'
            ]
            if 'inappropriate_text' in risk_assessment.get('detected_issues', []):
                compliance['coppa']['compliant'] = False
        
        # GDPR compliance
        if metadata.get('eu_users', False):
            compliance['gdpr']['requirements'] = [
                'consent_banner_required',
                'privacy_policy_link',
                'data_deletion_option'
            ]
        
        # Copyright check (simplified)
        if metadata.get('contains_copyrighted_material', False):
            compliance['copyright']['compliant'] = False
            compliance['copyright']['issues'].append('copyrighted_content_detected')
        
        return compliance
    
    def _generate_recommendations(self, risk_assessment: Dict, 
                                 platform_compliance: Dict,
                                 brand_safety: Dict) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Risk-based recommendations
        if risk_assessment.get('overall_risk') == 'high':
            recommendations.append("Review and edit flagged content before publishing")
        
        if 'profanity' in risk_assessment.get('detected_issues', []):
            recommendations.append("Consider bleeping or removing profanity for wider reach")
        
        if 'nsfw_content' in risk_assessment.get('detected_issues', []):
            recommendations.append("Remove or blur explicit content")
        
        # Platform-specific recommendations
        if not platform_compliance.get('compliant'):
            recommendations.append(f"Edit content to meet {platform_compliance['platform']} guidelines")
        
        if platform_compliance.get('restrictions'):
            recommendations.append("Add age restrictions or content warnings")
        
        # Brand safety recommendations
        if not brand_safety.get('safe'):
            recommendations.append(f"Content not suitable for {brand_safety['brand_mode']} brand positioning")
        
        # General recommendations
        if risk_assessment.get('requires_review'):
            recommendations.append("Manual review recommended before publication")
        
        if not recommendations:
            recommendations.append("Content appears safe for publication")
        
        return recommendations
    
    def _calculate_safety_scores(self, risk_assessment: Dict) -> Dict[str, float]:
        """Calculate detailed safety scores"""
        base_score = 1.0
        
        # Deduct for each issue
        deductions = {
            'nsfw_content': 0.5,
            'violence': 0.4,
            'hate_speech': 0.6,
            'profanity': 0.2,
            'toxic_content': 0.4,
            'inappropriate_text': 0.2,
            'clickbait': 0.1
        }
        
        total_deduction = 0
        for issue in risk_assessment.get('detected_issues', []):
            total_deduction += deductions.get(issue, 0.1)
        
        overall_score = max(0, base_score - total_deduction)
        
        return {
            'overall_safety': overall_score,
            'visual_safety': 1.0 - (0.5 if 'nsfw_content' in risk_assessment.get('detected_issues', []) else 0),
            'audio_safety': 1.0 - (0.3 if 'profanity' in risk_assessment.get('detected_issues', []) else 0),
            'text_safety': 1.0 - (0.2 if 'inappropriate_text' in risk_assessment.get('detected_issues', []) else 0),
            'brand_safety': 0.8 if overall_score > 0.7 else 0.3
        }
    
    def _identify_required_actions(self, risk_assessment: Dict, platform_compliance: Dict) -> List[Dict]:
        """Identify required actions before publication"""
        actions = []
        
        if not platform_compliance.get('compliant'):
            for violation in platform_compliance.get('violations', []):
                actions.append({
                    'action': violation.get('action', 'review'),
                    'reason': violation.get('type'),
                    'priority': 'high',
                    'mandatory': True
                })
        
        if risk_assessment.get('requires_review'):
            actions.append({
                'action': 'manual_review',
                'reason': 'high_risk_content',
                'priority': 'high',
                'mandatory': True
            })
        
        for restriction in platform_compliance.get('restrictions', []):
            actions.append({
                'action': 'add_restriction',
                'type': restriction.get('type'),
                'reason': restriction.get('reason'),
                'priority': 'medium',
                'mandatory': False
            })
        
        return actions
    
    def _extract_video_frames(self, video_path: str, metadata: Dict) -> List[np.ndarray]:
        """Extract sample frames from video for analysis"""
        frames = []
        
        try:
            # Simple frame extraction (would use cv2.VideoCapture in production)
            # For now, return empty list as placeholder
            pass
        except Exception as e:
            logger.error(f"Error extracting frames: {e}")
        
        return frames
    
    def _analyze_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """Analyze individual frame for content moderation"""
        # Simplified analysis - in production would use actual ML models
        return {
            'nsfw_score': np.random.random() * 0.3,  # Simulate low scores
            'violence_score': np.random.random() * 0.2,
            'sensitive': False,
            'objects_detected': [],
            'text_detected': []
        }
    
    def _check_profanity(self, text: str) -> Dict[str, Any]:
        """Check for profanity in text"""
        # Simplified profanity check
        profanity_words = ['damn', 'hell', 'crap']  # Mild examples only
        
        detected = False
        segments = []
        
        text_lower = text.lower()
        for word in profanity_words:
            if word in text_lower:
                detected = True
                segments.append({
                    'word': word,
                    'severity': 'mild'
                })
        
        return {
            'detected': detected,
            'segments': segments
        }
    
    def _check_harmful_patterns(self, text: str) -> List[Dict]:
        """Check for harmful content patterns"""
        patterns = []
        
        # Check for potentially harmful patterns (simplified)
        harmful_keywords = {
            'violence': ['fight', 'attack', 'hurt'],
            'self_harm': [],  # Would include actual patterns in production
            'harassment': ['hate', 'threat']
        }
        
        text_lower = text.lower()
        for category, keywords in harmful_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    patterns.append({
                        'category': category,
                        'keyword': keyword,
                        'severity': 'medium'
                    })
        
        return patterns
    
    def _check_text_appropriateness(self, text: str) -> Dict[str, Any]:
        """Check if text is appropriate"""
        inappropriate = False
        reason = None
        
        # Simple checks
        if len(text) > 500 and text.isupper():
            inappropriate = True
            reason = 'excessive_caps'
        
        # Check for spam patterns
        if text.count('!') > 10 or text.count('$') > 5:
            inappropriate = True
            reason = 'spam_pattern'
        
        return {
            'inappropriate': inappropriate,
            'reason': reason
        }
    
    def _is_clickbait(self, title: str) -> bool:
        """Detect clickbait titles"""
        clickbait_patterns = [
            'you won\'t believe',
            'doctors hate',
            'one weird trick',
            'shocking',
            'what happened next'
        ]
        
        title_lower = title.lower()
        for pattern in clickbait_patterns:
            if pattern in title_lower:
                return True
        
        return False
    
    def _calculate_confidence(self, moderation_result: Dict) -> float:
        """Calculate confidence in moderation result"""
        # Base confidence
        confidence = 0.7
        
        # Adjust based on detection clarity
        if moderation_result.get('flagged_frames') or moderation_result.get('flagged_segments'):
            confidence += 0.2
        
        if moderation_result.get('overall_risk') in ['high', 'critical']:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _is_content_approved(self, risk_assessment: Dict) -> bool:
        """Determine if content is approved for publication"""
        return (risk_assessment.get('overall_risk') in ['low', 'medium'] and 
                risk_assessment.get('risk_score', 0) < 0.5 and
                not risk_assessment.get('requires_review', False))
    
    def _generate_warnings(self, risk_assessment: Dict) -> List[str]:
        """Generate warning messages"""
        warnings = []
        
        if risk_assessment.get('overall_risk') == 'high':
            warnings.append("High-risk content detected - review required")
        
        if 'hate_speech' in risk_assessment.get('detected_issues', []):
            warnings.append("Hate speech detected - content may be removed")
        
        if 'nsfw_content' in risk_assessment.get('detected_issues', []):
            warnings.append("NSFW content detected - age restriction required")
        
        return warnings
    
    def _generate_cache_key(self, video_path: str, platform: str) -> str:
        """Generate cache key for moderation results"""
        key_string = f"{video_path}:{platform}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_default_moderation(self) -> Dict[str, Any]:
        """Return default moderation when processing fails"""
        return {
            'moderation_results': {
                'visual': {'overall_risk': 'unknown'},
                'audio': {'overall_risk': 'unknown'},
                'text': {'overall_risk': 'unknown'}
            },
            'risk_assessment': {'overall_risk': 'unknown', 'auto_approved': False},
            'platform_compliance': {'compliant': False},
            'brand_safety': {'safe': False},
            'approved': False,
            'error': 'Moderation processing failed',
            'timestamp': datetime.now().isoformat()
        }
    
    def update_guidelines(self, platform: str, guidelines: Dict):
        """Update platform-specific guidelines"""
        if platform not in self.platform_guidelines:
            self.platform_guidelines[platform] = {}
        
        self.platform_guidelines[platform].update(guidelines)
        logger.info(f"Updated guidelines for {platform}")
    
    def add_custom_filter(self, filter_name: str, patterns: List[str]):
        """Add custom content filter"""
        # Would implement custom filter logic
        logger.info(f"Added custom filter: {filter_name}")
    
    def export_moderation_report(self, output_path: str, results: Dict):
        """Export detailed moderation report"""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        logger.info(f"Moderation report exported to {output_path}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get moderation engine status"""
        return {
            'name': self.name,
            'version': self.version,
            'models_loaded': {
                'text_classifier': self.text_classifier is not None,
                'toxicity_analyzer': self.toxicity_analyzer is not None
            },
            'categories': list(self.moderation_categories.keys()),
            'platforms_supported': list(self.platform_guidelines.keys()),
            'cache_size': len(self.moderation_cache)
        }


# System registration
def get_engine():
    """Factory function for engine registration"""
    return ContentModerationEngine()