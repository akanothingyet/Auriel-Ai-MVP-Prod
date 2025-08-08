"""
Warning System
==============

AI-powered warning system that identifies potential issues and risks
in video content before publication.
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class WarningSeverity(Enum):
    """Severity levels for warnings."""
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class WarningCategory(Enum):
    """Categories of warnings."""
    CONTENT_QUALITY = "content_quality"
    TECHNICAL_ISSUES = "technical_issues"
    PLATFORM_COMPLIANCE = "platform_compliance"
    PERFORMANCE_RISK = "performance_risk"
    ENGAGEMENT_RISK = "engagement_risk"
    VIRAL_POTENTIAL = "viral_potential"
    SAFETY_CONCERN = "safety_concern"
    COPYRIGHT_RISK = "copyright_risk"
    MONETIZATION_RISK = "monetization_risk"
    ACCESSIBILITY = "accessibility"


@dataclass
class Warning:
    """Data class for warnings."""
    warning_id: str
    category: WarningCategory
    severity: WarningSeverity
    title: str
    description: str
    affected_metrics: List[str]
    potential_impact: float  # 0-1 scale (negative impact)
    confidence: float  # 0-1 scale
    recommended_actions: List[str]
    auto_fixable: bool = False
    platform_specific: bool = False
    platforms: List[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class WarningSystem:
    """AI-powered warning system for video content."""
    
    def __init__(self, warning_threshold: float = 0.3):
        """
        Initialize warning system.
        
        Args:
            warning_threshold: Minimum confidence threshold for warnings
        """
        self.warning_threshold = warning_threshold
        
        # Warning rules and patterns
        self.warning_rules = self._initialize_warning_rules()
        
        # Historical warning tracking
        self.warning_history = []
        self.false_positive_tracking = {}
        
        # Platform-specific warning configurations
        self.platform_configs = self._initialize_platform_configs()
        
    def _initialize_warning_rules(self) -> Dict[str, Dict[str, Any]]:
        """Initialize warning rules and patterns."""
        return {
            'quality_score': {
                'thresholds': {
                    'critical': 0.2,
                    'high': 0.3,
                    'medium': 0.4,
                    'low': 0.5
                },
                'category': WarningCategory.CONTENT_QUALITY,
                'message_templates': {
                    'critical': "Extremely low quality score detected - high risk of poor performance",
                    'high': "Low quality score may significantly impact engagement",
                    'medium': "Quality score below average - consider improvements",
                    'low': "Quality score could be improved for better performance"
                }
            },
            'engagement_prediction': {
                'thresholds': {
                    'critical': 0.1,
                    'high': 0.2,
                    'medium': 0.3,
                    'low': 0.4
                },
                'category': WarningCategory.ENGAGEMENT_RISK,
                'message_templates': {
                    'critical': "Very low engagement prediction - major performance risk",
                    'high': "Low engagement prediction detected",
                    'medium': "Below average engagement prediction",
                    'low': "Engagement prediction could be improved"
                }
            },
            'viral_potential': {
                'thresholds': {
                    'critical': 0.05,
                    'high': 0.1,
                    'medium': 0.15,
                    'low': 0.2
                },
                'category': WarningCategory.VIRAL_POTENTIAL,
                'message_templates': {
                    'critical': "Extremely low viral potential - unlikely to gain traction",
                    'high': "Low viral potential detected",
                    'medium': "Below average viral potential",
                    'low': "Viral potential could be enhanced"
                }
            },
            'audio_quality': {
                'thresholds': {
                    'critical': 0.3,
                    'high': 0.4,
                    'medium': 0.5,
                    'low': 0.6
                },
                'category': WarningCategory.TECHNICAL_ISSUES,
                'message_templates': {
                    'critical': "Poor audio quality detected - major technical issue",
                    'high': "Audio quality issues may affect viewer experience",
                    'medium': "Audio quality could be improved",
                    'low': "Consider audio enhancements"
                }
            },
            'visual_quality': {
                'thresholds': {
                    'critical': 0.3,
                    'high': 0.4,
                    'medium': 0.5,
                    'low': 0.6
                },
                'category': WarningCategory.TECHNICAL_ISSUES,
                'message_templates': {
                    'critical': "Poor visual quality detected - major technical issue",
                    'high': "Visual quality issues may affect viewer experience",
                    'medium': "Visual quality could be improved",
                    'low': "Consider visual enhancements"
                }
            },
            'hook_strength': {
                'thresholds': {
                    'critical': 0.2,
                    'high': 0.3,
                    'medium': 0.4,
                    'low': 0.5
                },
                'category': WarningCategory.ENGAGEMENT_RISK,
                'message_templates': {
                    'critical': "Very weak hook - high risk of immediate viewer drop-off",
                    'high': "Weak hook detected - may lose viewers quickly",
                    'medium': "Hook strength below average",
                    'low': "Hook could be more compelling"
                }
            },
            'retention_prediction': {
                'thresholds': {
                    'critical': 0.2,
                    'high': 0.3,
                    'medium': 0.4,
                    'low': 0.5
                },
                'category': WarningCategory.PERFORMANCE_RISK,
                'message_templates': {
                    'critical': "Very low retention prediction - major performance risk",
                    'high': "Low retention prediction detected",
                    'medium': "Below average retention prediction",
                    'low': "Retention prediction could be improved"
                }
            },
            'platform_compliance': {
                'thresholds': {
                    'critical': 0.3,
                    'high': 0.4,
                    'medium': 0.5,
                    'low': 0.6
                },
                'category': WarningCategory.PLATFORM_COMPLIANCE,
                'message_templates': {
                    'critical': "Major platform compliance issues detected",
                    'high': "Platform compliance concerns identified",
                    'medium': "Some platform compliance issues",
                    'low': "Minor platform compliance considerations"
                }
            }
        }
    
    def _initialize_platform_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific warning configurations."""
        return {
            'tiktok': {
                'critical_metrics': ['hook_strength', 'viral_potential', 'engagement_prediction'],
                'warning_multipliers': {
                    'hook_strength': 1.5,
                    'viral_potential': 1.3,
                    'engagement_prediction': 1.2
                },
                'platform_specific_rules': {
                    'duration_warning': {
                        'max_duration': 60,
                        'optimal_duration': 15,
                        'warning_message': "Content may be too long for TikTok audience"
                    }
                }
            },
            'youtube': {
                'critical_metrics': ['retention_prediction', 'quality_score', 'engagement_prediction'],
                'warning_multipliers': {
                    'retention_prediction': 1.4,
                    'quality_score': 1.2,
                    'engagement_prediction': 1.1
                },
                'platform_specific_rules': {
                    'duration_warning': {
                        'min_duration': 30,
                        'optimal_duration': 600,
                        'warning_message': "Content may be too short for YouTube algorithm"
                    }
                }
            },
            'instagram': {
                'critical_metrics': ['visual_quality', 'engagement_prediction', 'hook_strength'],
                'warning_multipliers': {
                    'visual_quality': 1.3,
                    'engagement_prediction': 1.2,
                    'hook_strength': 1.1
                },
                'platform_specific_rules': {
                    'duration_warning': {
                        'max_duration': 30,
                        'optimal_duration': 15,
                        'warning_message': "Content may be too long for Instagram Reels"
                    }
                }
            }
        }
    
    def analyze_content(self, content_metrics: Dict[str, Any], 
                       platform: str = None) -> List[Warning]:
        """
        Analyze content and generate warnings.
        
        Args:
            content_metrics: Dictionary of content metrics
            platform: Target platform (optional)
            
        Returns:
            List of warnings
        """
        warnings = []
        
        # Generate general warnings
        general_warnings = self._generate_general_warnings(content_metrics)
        warnings.extend(general_warnings)
        
        # Generate platform-specific warnings
        if platform:
            platform_warnings = self._generate_platform_warnings(content_metrics, platform)
            warnings.extend(platform_warnings)
        
        # Generate technical warnings
        technical_warnings = self._generate_technical_warnings(content_metrics)
        warnings.extend(technical_warnings)
        
        # Generate performance warnings
        performance_warnings = self._generate_performance_warnings(content_metrics)
        warnings.extend(performance_warnings)
        
        # Filter warnings by confidence threshold
        filtered_warnings = [w for w in warnings if w.confidence >= self.warning_threshold]
        
        # Sort by severity and confidence
        filtered_warnings.sort(key=lambda w: (w.severity.value, -w.confidence))
        
        # Store warnings for tracking
        self.warning_history.extend(filtered_warnings)
        
        return filtered_warnings
    
    def _generate_general_warnings(self, metrics: Dict[str, Any]) -> List[Warning]:
        """Generate general content warnings."""
        warnings = []
        
        for metric_name, rule in self.warning_rules.items():
            if metric_name in metrics:
                metric_value = metrics[metric_name]
                
                # Check thresholds
                for severity_name, threshold in rule['thresholds'].items():
                    if metric_value <= threshold:
                        warning = Warning(
                            warning_id=f"{metric_name}_{severity_name}_{datetime.now().timestamp()}",
                            category=rule['category'],
                            severity=WarningSeverity(severity_name),
                            title=f"{metric_name.replace('_', ' ').title()} Issue",
                            description=rule['message_templates'][severity_name],
                            affected_metrics=[metric_name],
                            potential_impact=self._calculate_potential_impact(metric_value, threshold),
                            confidence=self._calculate_confidence(metric_value, threshold),
                            recommended_actions=self._get_recommended_actions(metric_name, severity_name)
                        )
                        warnings.append(warning)
                        break  # Only add the most severe warning per metric
        
        return warnings
    
    def _generate_platform_warnings(self, metrics: Dict[str, Any], platform: str) -> List[Warning]:
        """Generate platform-specific warnings."""
        warnings = []
        
        if platform not in self.platform_configs:
            return warnings
        
        platform_config = self.platform_configs[platform]
        
        # Check critical metrics for this platform
        for metric_name in platform_config['critical_metrics']:
            if metric_name in metrics:
                metric_value = metrics[metric_name]
                multiplier = platform_config['warning_multipliers'].get(metric_name, 1.0)
                
                # Apply platform-specific multiplier to threshold
                if metric_name in self.warning_rules:
                    rule = self.warning_rules[metric_name]
                    adjusted_thresholds = {
                        severity: threshold * multiplier 
                        for severity, threshold in rule['thresholds'].items()
                    }
                    
                    for severity_name, threshold in adjusted_thresholds.items():
                        if metric_value <= threshold:
                            warning = Warning(
                                warning_id=f"{platform}_{metric_name}_{severity_name}_{datetime.now().timestamp()}",
                                category=rule['category'],
                                severity=WarningSeverity(severity_name),
                                title=f"{platform.title()} {metric_name.replace('_', ' ').title()} Issue",
                                description=f"Platform-specific issue: {rule['message_templates'][severity_name]}",
                                affected_metrics=[metric_name],
                                potential_impact=self._calculate_potential_impact(metric_value, threshold),
                                confidence=self._calculate_confidence(metric_value, threshold),
                                recommended_actions=self._get_platform_specific_actions(metric_name, platform),
                                platform_specific=True,
                                platforms=[platform]
                            )
                            warnings.append(warning)
                            break
        
        # Check platform-specific rules
        for rule_name, rule_config in platform_config['platform_specific_rules'].items():
            if rule_name == 'duration_warning' and 'duration' in metrics:
                duration = metrics['duration']
                
                if 'max_duration' in rule_config and duration > rule_config['max_duration']:
                    warning = Warning(
                        warning_id=f"{platform}_duration_long_{datetime.now().timestamp()}",
                        category=WarningCategory.PLATFORM_COMPLIANCE,
                        severity=WarningSeverity.MEDIUM,
                        title="Duration Warning",
                        description=rule_config['warning_message'],
                        affected_metrics=['duration'],
                        potential_impact=0.3,
                        confidence=0.8,
                        recommended_actions=[f"Consider shortening content to {rule_config['optimal_duration']} seconds"],
                        platform_specific=True,
                        platforms=[platform]
                    )
                    warnings.append(warning)
                
                elif 'min_duration' in rule_config and duration < rule_config['min_duration']:
                    warning = Warning(
                        warning_id=f"{platform}_duration_short_{datetime.now().timestamp()}",
                        category=WarningCategory.PLATFORM_COMPLIANCE,
                        severity=WarningSeverity.MEDIUM,
                        title="Duration Warning",
                        description=rule_config['warning_message'],
                        affected_metrics=['duration'],
                        potential_impact=0.2,
                        confidence=0.7,
                        recommended_actions=[f"Consider extending content to at least {rule_config['min_duration']} seconds"],
                        platform_specific=True,
                        platforms=[platform]
                    )
                    warnings.append(warning)
        
        return warnings
    
    def _generate_technical_warnings(self, metrics: Dict[str, Any]) -> List[Warning]:
        """Generate technical quality warnings."""
        warnings = []
        
        # Check for technical issues
        technical_metrics = ['audio_quality', 'visual_quality', 'bitrate', 'frame_rate']
        
        for metric_name in technical_metrics:
            if metric_name in metrics:
                metric_value = metrics[metric_name]
                
                # Define technical thresholds
                if metric_name == 'bitrate' and metric_value < 1000:  # kbps
                    warning = Warning(
                        warning_id=f"technical_bitrate_{datetime.now().timestamp()}",
                        category=WarningCategory.TECHNICAL_ISSUES,
                        severity=WarningSeverity.HIGH,
                        title="Low Bitrate Warning",
                        description="Video bitrate is very low, may result in poor quality",
                        affected_metrics=[metric_name],
                        potential_impact=0.4,
                        confidence=0.9,
                        recommended_actions=["Increase video bitrate to at least 2000 kbps"],
                        auto_fixable=True
                    )
                    warnings.append(warning)
                
                elif metric_name == 'frame_rate' and metric_value < 24:  # fps
                    warning = Warning(
                        warning_id=f"technical_framerate_{datetime.now().timestamp()}",
                        category=WarningCategory.TECHNICAL_ISSUES,
                        severity=WarningSeverity.MEDIUM,
                        title="Low Frame Rate Warning",
                        description="Video frame rate is low, may appear choppy",
                        affected_metrics=[metric_name],
                        potential_impact=0.3,
                        confidence=0.8,
                        recommended_actions=["Increase frame rate to at least 24 fps"],
                        auto_fixable=True
                    )
                    warnings.append(warning)
        
        return warnings
    
    def _generate_performance_warnings(self, metrics: Dict[str, Any]) -> List[Warning]:
        """Generate performance-related warnings."""
        warnings = []
        
        # Check for performance risks
        if 'engagement_prediction' in metrics and 'retention_prediction' in metrics:
            engagement = metrics['engagement_prediction']
            retention = metrics['retention_prediction']
            
            # Combined performance warning
            if engagement < 0.3 and retention < 0.3:
                warning = Warning(
                    warning_id=f"performance_combined_{datetime.now().timestamp()}",
                    category=WarningCategory.PERFORMANCE_RISK,
                    severity=WarningSeverity.CRITICAL,
                    title="Poor Performance Prediction",
                    description="Both engagement and retention predictions are very low",
                    affected_metrics=['engagement_prediction', 'retention_prediction'],
                    potential_impact=0.7,
                    confidence=0.9,
                    recommended_actions=[
                        "Review and improve content hook",
                        "Enhance visual and audio quality",
                        "Consider restructuring content flow",
                        "Add more engaging elements"
                    ]
                )
                warnings.append(warning)
        
        # Check for viral potential issues
        if 'viral_potential' in metrics and 'engagement_prediction' in metrics:
            viral = metrics['viral_potential']
            engagement = metrics['engagement_prediction']
            
            if viral < 0.1 and engagement > 0.6:
                warning = Warning(
                    warning_id=f"viral_mismatch_{datetime.now().timestamp()}",
                    category=WarningCategory.VIRAL_POTENTIAL,
                    severity=WarningSeverity.MEDIUM,
                    title="Viral Potential Mismatch",
                    description="Good engagement prediction but low viral potential",
                    affected_metrics=['viral_potential', 'engagement_prediction'],
                    potential_impact=0.3,
                    confidence=0.6,
                    recommended_actions=[
                        "Add more shareable elements",
                        "Include trending topics or hashtags",
                        "Create more memorable moments",
                        "Enhance emotional impact"
                    ]
                )
                warnings.append(warning)
        
        return warnings
    
    def _calculate_potential_impact(self, metric_value: float, threshold: float) -> float:
        """Calculate potential impact of the issue."""
        if metric_value <= 0:
            return 1.0
        
        # Calculate impact based on how far below threshold
        impact = min(1.0, (threshold - metric_value) / threshold)
        return max(0.0, impact)
    
    def _calculate_confidence(self, metric_value: float, threshold: float) -> float:
        """Calculate confidence in the warning."""
        if metric_value <= 0:
            return 1.0
        
        # Higher confidence for values further below threshold
        confidence = min(1.0, (threshold - metric_value) / threshold * 2)
        return max(0.3, confidence)
    
    def _get_recommended_actions(self, metric_name: str, severity: str) -> List[str]:
        """Get recommended actions for a specific metric and severity."""
        action_templates = {
            'quality_score': [
                "Review and improve overall content quality",
                "Enhance visual and audio elements",
                "Consider professional editing tools",
                "Get feedback from target audience"
            ],
            'engagement_prediction': [
                "Strengthen the opening hook",
                "Add more interactive elements",
                "Improve pacing and flow",
                "Include call-to-action elements"
            ],
            'viral_potential': [
                "Add trending elements or topics",
                "Create more shareable moments",
                "Enhance emotional impact",
                "Include surprising or unexpected elements"
            ],
            'hook_strength': [
                "Start with a compelling question",
                "Show the most exciting part first",
                "Create immediate curiosity",
                "Use pattern interrupts"
            ],
            'retention_prediction': [
                "Improve content pacing",
                "Add variety and visual interest",
                "Strengthen story structure",
                "Remove unnecessary sections"
            ]
        }
        
        return action_templates.get(metric_name, ["Review and improve this aspect of your content"])
    
    def _get_platform_specific_actions(self, metric_name: str, platform: str) -> List[str]:
        """Get platform-specific recommended actions."""
        platform_actions = {
            'tiktok': {
                'hook_strength': [
                    "Use trending sounds or effects",
                    "Start with movement or action",
                    "Include text overlays for context",
                    "Jump straight to the point"
                ],
                'viral_potential': [
                    "Use trending hashtags",
                    "Include popular challenges",
                    "Add trending audio",
                    "Create content around current events"
                ]
            },
            'youtube': {
                'retention_prediction': [
                    "Add chapter markers",
                    "Include engaging thumbnails",
                    "Use compelling titles",
                    "Add cards and end screens"
                ],
                'quality_score': [
                    "Improve video resolution",
                    "Add professional lighting",
                    "Use high-quality audio",
                    "Include detailed descriptions"
                ]
            },
            'instagram': {
                'visual_quality': [
                    "Use high-resolution images",
                    "Add aesthetic filters",
                    "Ensure good lighting",
                    "Use consistent visual style"
                ],
                'engagement_prediction': [
                    "Add story polls or questions",
                    "Use location tags",
                    "Include relevant hashtags",
                    "Post at optimal times"
                ]
            }
        }
        
        base_actions = self._get_recommended_actions(metric_name, 'medium')
        platform_specific = platform_actions.get(platform, {}).get(metric_name, [])
        
        return platform_specific + base_actions
    
    def get_warning_summary(self, warnings: List[Warning]) -> Dict[str, Any]:
        """Get a summary of warnings."""
        if not warnings:
            return {
                'total_warnings': 0,
                'critical_count': 0,
                'high_count': 0,
                'overall_risk': 'LOW',
                'top_concerns': []
            }
        
        severity_counts = {}
        category_counts = {}
        
        for warning in warnings:
            severity_counts[warning.severity.value] = severity_counts.get(warning.severity.value, 0) + 1
            category_counts[warning.category.value] = category_counts.get(warning.category.value, 0) + 1
        
        # Determine overall risk
        overall_risk = 'LOW'
        if severity_counts.get('critical', 0) > 0:
            overall_risk = 'CRITICAL'
        elif severity_counts.get('high', 0) > 1:
            overall_risk = 'HIGH'
        elif severity_counts.get('high', 0) > 0 or severity_counts.get('medium', 0) > 2:
            overall_risk = 'MEDIUM'
        
        # Get top concerns
        top_concerns = sorted(
            [(cat, count) for cat, count in category_counts.items()],
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        return {
            'total_warnings': len(warnings),
            'severity_breakdown': severity_counts,
            'category_breakdown': category_counts,
            'overall_risk': overall_risk,
            'top_concerns': [cat for cat, _ in top_concerns],
            'critical_count': severity_counts.get('critical', 0),
            'high_count': severity_counts.get('high', 0),
            'auto_fixable_count': sum(1 for w in warnings if w.auto_fixable),
            'platform_specific_count': sum(1 for w in warnings if w.platform_specific)
        }
    
    def get_critical_warnings(self, warnings: List[Warning]) -> List[Warning]:
        """Get only critical warnings."""
        return [w for w in warnings if w.severity == WarningSeverity.CRITICAL]
    
    def get_auto_fixable_warnings(self, warnings: List[Warning]) -> List[Warning]:
        """Get warnings that can be automatically fixed."""
        return [w for w in warnings if w.auto_fixable]
    
    def track_warning_accuracy(self, warning_id: str, was_accurate: bool):
        """Track the accuracy of warnings for continuous improvement."""
        if warning_id not in self.false_positive_tracking:
            self.false_positive_tracking[warning_id] = {
                'total_predictions': 0,
                'accurate_predictions': 0
            }
        
        self.false_positive_tracking[warning_id]['total_predictions'] += 1
        if was_accurate:
            self.false_positive_tracking[warning_id]['accurate_predictions'] += 1
    
    def get_warning_accuracy_stats(self) -> Dict[str, float]:
        """Get accuracy statistics for warnings."""
        if not self.false_positive_tracking:
            return {'overall_accuracy': 0.0, 'total_tracked': 0}
        
        total_predictions = sum(data['total_predictions'] for data in self.false_positive_tracking.values())
        total_accurate = sum(data['accurate_predictions'] for data in self.false_positive_tracking.values())
        
        overall_accuracy = total_accurate / total_predictions if total_predictions > 0 else 0.0
        
        return {
            'overall_accuracy': overall_accuracy,
            'total_tracked': len(self.false_positive_tracking),
            'total_predictions': total_predictions
        }