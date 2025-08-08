"""
Improvement Suggester
=====================

AI-powered improvement suggestion engine with actionable recommendations.
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ImprovementCategory(Enum):
    """Categories of improvements."""
    CONTENT_QUALITY = "content_quality"
    VISUAL_APPEAL = "visual_appeal"
    AUDIO_QUALITY = "audio_quality"
    ENGAGEMENT = "engagement"
    TECHNICAL = "technical"
    PLATFORM_OPTIMIZATION = "platform_optimization"
    TRENDING = "trending"
    STRUCTURE = "structure"
    TIMING = "timing"
    HOOK = "hook"


class Priority(Enum):
    """Priority levels for improvements."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class ImprovementSuggestion:
    """Data class for improvement suggestions."""
    category: ImprovementCategory
    priority: Priority
    title: str
    description: str
    action_items: List[str]
    expected_impact: float  # 0-1 scale
    implementation_difficulty: float  # 0-1 scale
    time_to_implement: str  # e.g., "5 minutes", "1 hour"
    current_score: float
    target_score: float
    confidence: float
    platform_specific: bool = False
    platforms: List[str] = None


class ImprovementSuggester:
    """AI-powered improvement suggestion engine."""
    
    def __init__(self, min_impact_threshold: float = 0.1):
        """
        Initialize improvement suggester.
        
        Args:
            min_impact_threshold: Minimum impact threshold for suggestions
        """
        self.min_impact_threshold = min_impact_threshold
        
        # Improvement templates
        self.improvement_templates = self._initialize_improvement_templates()
        
        # Historical improvement tracking
        self.improvement_history = []
        self.effectiveness_tracking = {}
        
    def _initialize_improvement_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize improvement suggestion templates."""
        return {
            'hook_strength': {
                'category': ImprovementCategory.HOOK,
                'templates': [
                    {
                        'condition': lambda x: x < 0.3,
                        'priority': Priority.CRITICAL,
                        'title': "Create a Stronger Hook",
                        'description': "Your video's opening lacks the punch needed to grab attention immediately.",
                        'action_items': [
                            "Start with a compelling question or statement",
                            "Show the most exciting moment first",
                            "Use pattern interrupts within the first 3 seconds",
                            "Create curiosity gaps that demand answers"
                        ],
                        'expected_impact': 0.4,
                        'implementation_difficulty': 0.3,
                        'time_to_implement': "30 minutes"
                    },
                    {
                        'condition': lambda x: 0.3 <= x < 0.6,
                        'priority': Priority.HIGH,
                        'title': "Strengthen Your Opening",
                        'description': "Your hook is decent but could be more compelling.",
                        'action_items': [
                            "Add more emotion or energy to the opening",
                            "Use stronger action words",
                            "Include a preview of the payoff",
                            "Test different opening variations"
                        ],
                        'expected_impact': 0.25,
                        'implementation_difficulty': 0.2,
                        'time_to_implement': "15 minutes"
                    }
                ]
            },
            'visual_quality': {
                'category': ImprovementCategory.VISUAL_APPEAL,
                'templates': [
                    {
                        'condition': lambda x: x < 0.4,
                        'priority': Priority.HIGH,
                        'title': "Improve Visual Quality",
                        'description': "Visual quality is significantly impacting your video's performance.",
                        'action_items': [
                            "Ensure proper lighting - avoid harsh shadows",
                            "Check focus and stability",
                            "Use rule of thirds for composition",
                            "Consider color grading for consistency",
                            "Remove visual distractions from background"
                        ],
                        'expected_impact': 0.3,
                        'implementation_difficulty': 0.5,
                        'time_to_implement': "45 minutes"
                    },
                    {
                        'condition': lambda x: 0.4 <= x < 0.7,
                        'priority': Priority.MEDIUM,
                        'title': "Enhance Visual Appeal",
                        'description': "Good visual foundation - focus on polish and aesthetics.",
                        'action_items': [
                            "Fine-tune color balance",
                            "Add subtle visual effects if appropriate",
                            "Ensure consistent visual style",
                            "Optimize for mobile viewing"
                        ],
                        'expected_impact': 0.2,
                        'implementation_difficulty': 0.3,
                        'time_to_implement': "20 minutes"
                    }
                ]
            },
            'audio_quality': {
                'category': ImprovementCategory.AUDIO_QUALITY,
                'templates': [
                    {
                        'condition': lambda x: x < 0.5,
                        'priority': Priority.HIGH,
                        'title': "Fix Audio Issues",
                        'description': "Audio quality problems are hurting viewer retention.",
                        'action_items': [
                            "Reduce background noise",
                            "Normalize audio levels",
                            "Ensure clear speech/dialogue",
                            "Add music that enhances mood",
                            "Check audio sync with visuals"
                        ],
                        'expected_impact': 0.3,
                        'implementation_difficulty': 0.4,
                        'time_to_implement': "30 minutes"
                    }
                ]
            },
            'engagement_triggers': {
                'category': ImprovementCategory.ENGAGEMENT,
                'templates': [
                    {
                        'condition': lambda x: x < 0.6,
                        'priority': Priority.HIGH,
                        'title': "Add Engagement Triggers",
                        'description': "Your video needs more elements that drive engagement.",
                        'action_items': [
                            "Ask questions that encourage comments",
                            "Create moments that demand reactions",
                            "Add call-to-action elements",
                            "Include shareable moments",
                            "Use surprise or unexpected elements"
                        ],
                        'expected_impact': 0.35,
                        'implementation_difficulty': 0.3,
                        'time_to_implement': "20 minutes"
                    }
                ]
            },
            'pacing': {
                'category': ImprovementCategory.STRUCTURE,
                'templates': [
                    {
                        'condition': lambda x: x < 0.5,
                        'priority': Priority.MEDIUM,
                        'title': "Improve Video Pacing",
                        'description': "Video pacing is affecting viewer retention.",
                        'action_items': [
                            "Vary shot lengths for dynamic pacing",
                            "Remove or trim slow sections",
                            "Add quick cuts during high-energy moments",
                            "Use music to guide pacing",
                            "Create rhythm with editing"
                        ],
                        'expected_impact': 0.25,
                        'implementation_difficulty': 0.6,
                        'time_to_implement': "1 hour"
                    }
                ]
            },
            'platform_optimization': {
                'category': ImprovementCategory.PLATFORM_OPTIMIZATION,
                'templates': [
                    {
                        'condition': lambda x: x < 0.7,
                        'priority': Priority.HIGH,
                        'title': "Optimize for Platform",
                        'description': "Your video isn't optimized for your target platform.",
                        'action_items': [
                            "Adjust aspect ratio for platform",
                            "Optimize video length",
                            "Use platform-specific features",
                            "Follow platform best practices",
                            "Consider platform audience preferences"
                        ],
                        'expected_impact': 0.3,
                        'implementation_difficulty': 0.4,
                        'time_to_implement': "25 minutes"
                    }
                ]
            },
            'trending_elements': {
                'category': ImprovementCategory.TRENDING,
                'templates': [
                    {
                        'condition': lambda x: x < 0.5,
                        'priority': Priority.MEDIUM,
                        'title': "Add Trending Elements",
                        'description': "Incorporating trending elements could boost discoverability.",
                        'action_items': [
                            "Research current trending topics",
                            "Use trending hashtags appropriately",
                            "Incorporate trending sounds/music",
                            "Reference current events or memes",
                            "Follow trending content formats"
                        ],
                        'expected_impact': 0.2,
                        'implementation_difficulty': 0.3,
                        'time_to_implement': "15 minutes"
                    }
                ]
            },
            'technical_quality': {
                'category': ImprovementCategory.TECHNICAL,
                'templates': [
                    {
                        'condition': lambda x: x < 0.6,
                        'priority': Priority.MEDIUM,
                        'title': "Improve Technical Quality",
                        'description': "Technical issues are impacting video quality.",
                        'action_items': [
                            "Check video resolution and compression",
                            "Ensure stable frame rate",
                            "Optimize file size for platform",
                            "Fix any encoding issues",
                            "Test playback on different devices"
                        ],
                        'expected_impact': 0.2,
                        'implementation_difficulty': 0.5,
                        'time_to_implement': "40 minutes"
                    }
                ]
            }
        }
        
    def generate_suggestions(self, 
                           video_features: Dict[str, Any],
                           platform: str = 'general',
                           current_performance: Optional[Dict[str, Any]] = None) -> List[ImprovementSuggestion]:
        """
        Generate improvement suggestions for a video.
        
        Args:
            video_features: Video feature dictionary
            platform: Target platform
            current_performance: Current performance metrics
            
        Returns:
            List of improvement suggestions
        """
        try:
            suggestions = []
            
            # Analyze each feature category
            for feature_name, feature_value in video_features.items():
                if feature_name in self.improvement_templates:
                    feature_suggestions = self._generate_feature_suggestions(
                        feature_name, feature_value, platform, video_features
                    )
                    suggestions.extend(feature_suggestions)
                    
            # Generate composite suggestions
            composite_suggestions = self._generate_composite_suggestions(
                video_features, platform, current_performance
            )
            suggestions.extend(composite_suggestions)
            
            # Generate platform-specific suggestions
            platform_suggestions = self._generate_platform_suggestions(
                video_features, platform
            )
            suggestions.extend(platform_suggestions)
            
            # Filter and prioritize suggestions
            filtered_suggestions = self._filter_suggestions(suggestions)
            prioritized_suggestions = self._prioritize_suggestions(filtered_suggestions)
            
            # Add confidence scores
            for suggestion in prioritized_suggestions:
                suggestion.confidence = self._calculate_confidence(suggestion, video_features)
                
            return prioritized_suggestions
            
        except Exception as e:
            logger.error(f"Error generating suggestions: {e}")
            return []
            
    def _generate_feature_suggestions(self, 
                                    feature_name: str,
                                    feature_value: float,
                                    platform: str,
                                    video_features: Dict[str, Any]) -> List[ImprovementSuggestion]:
        """Generate suggestions for a specific feature."""
        suggestions = []
        
        if feature_name not in self.improvement_templates:
            return suggestions
            
        templates = self.improvement_templates[feature_name]['templates']
        
        for template in templates:
            if template['condition'](feature_value):
                suggestion = ImprovementSuggestion(
                    category=self.improvement_templates[feature_name]['category'],
                    priority=template['priority'],
                    title=template['title'],
                    description=template['description'],
                    action_items=template['action_items'].copy(),
                    expected_impact=template['expected_impact'],
                    implementation_difficulty=template['implementation_difficulty'],
                    time_to_implement=template['time_to_implement'],
                    current_score=feature_value,
                    target_score=min(1.0, feature_value + template['expected_impact']),
                    confidence=0.8,  # Will be recalculated
                    platform_specific=False
                )
                
                # Customize for platform
                suggestion = self._customize_for_platform(suggestion, platform, video_features)
                suggestions.append(suggestion)
                
                # Only return the first matching template
                break
                
        return suggestions
        
    def _generate_composite_suggestions(self, 
                                      video_features: Dict[str, Any],
                                      platform: str,
                                      current_performance: Optional[Dict[str, Any]] = None) -> List[ImprovementSuggestion]:
        """Generate suggestions based on multiple features."""
        suggestions = []
        
        # Check for low overall engagement
        engagement_score = self._calculate_overall_engagement(video_features)
        if engagement_score < 0.5:
            suggestions.append(ImprovementSuggestion(
                category=ImprovementCategory.ENGAGEMENT,
                priority=Priority.HIGH,
                title="Boost Overall Engagement",
                description="Multiple factors are contributing to low engagement potential.",
                action_items=[
                    "Strengthen the opening hook",
                    "Add more emotional moments",
                    "Include interactive elements",
                    "Improve pacing and rhythm",
                    "Add surprising or unexpected elements"
                ],
                expected_impact=0.3,
                implementation_difficulty=0.5,
                time_to_implement="45 minutes",
                current_score=engagement_score,
                target_score=min(1.0, engagement_score + 0.3),
                confidence=0.7
            ))
            
        # Check for technical issues
        technical_score = self._calculate_technical_score(video_features)
        if technical_score < 0.6:
            suggestions.append(ImprovementSuggestion(
                category=ImprovementCategory.TECHNICAL,
                priority=Priority.MEDIUM,
                title="Address Technical Issues",
                description="Several technical aspects need attention.",
                action_items=[
                    "Review video and audio quality",
                    "Check compression settings",
                    "Ensure proper aspect ratio",
                    "Test on multiple devices",
                    "Optimize for streaming"
                ],
                expected_impact=0.2,
                implementation_difficulty=0.6,
                time_to_implement="1 hour",
                current_score=technical_score,
                target_score=min(1.0, technical_score + 0.2),
                confidence=0.8
            ))
            
        # Check for story structure issues
        structure_score = self._calculate_structure_score(video_features)
        if structure_score < 0.5:
            suggestions.append(ImprovementSuggestion(
                category=ImprovementCategory.STRUCTURE,
                priority=Priority.MEDIUM,
                title="Improve Story Structure",
                description="Video structure could be more engaging.",
                action_items=[
                    "Create a clearer narrative arc",
                    "Add tension and resolution",
                    "Improve transitions between sections",
                    "Build to a satisfying conclusion",
                    "Remove unnecessary tangents"
                ],
                expected_impact=0.25,
                implementation_difficulty=0.7,
                time_to_implement="1.5 hours",
                current_score=structure_score,
                target_score=min(1.0, structure_score + 0.25),
                confidence=0.6
            ))
            
        return suggestions
        
    def _generate_platform_suggestions(self, 
                                     video_features: Dict[str, Any],
                                     platform: str) -> List[ImprovementSuggestion]:
        """Generate platform-specific suggestions."""
        suggestions = []
        
        platform_specific_advice = {
            'tiktok': {
                'vertical_format': "Ensure 9:16 aspect ratio for TikTok",
                'quick_hooks': "Hook viewers in first 3 seconds",
                'trending_sounds': "Use trending audio clips",
                'captions': "Add engaging captions for silent viewing",
                'hashtags': "Use relevant trending hashtags"
            },
            'youtube': {
                'thumbnails': "Create compelling custom thumbnails",
                'titles': "Optimize titles for search and click-through",
                'descriptions': "Write detailed descriptions with keywords",
                'retention': "Focus on watch time and retention",
                'end_screens': "Add end screens and cards"
            },
            'instagram': {
                'aesthetics': "Maintain consistent visual aesthetic",
                'stories': "Create story-friendly content",
                'hashtags': "Use strategic hashtag combinations",
                'user_generated': "Encourage user-generated content",
                'reels': "Optimize for Instagram Reels format"
            }
        }
        
        if platform in platform_specific_advice:
            advice = platform_specific_advice[platform]
            
            for key, description in advice.items():
                feature_score = video_features.get(f"{platform}_{key}", 0.5)
                
                if feature_score < 0.7:
                    suggestions.append(ImprovementSuggestion(
                        category=ImprovementCategory.PLATFORM_OPTIMIZATION,
                        priority=Priority.HIGH,
                        title=f"Optimize {key.title()} for {platform.title()}",
                        description=description,
                        action_items=[
                            description,
                            f"Research {platform} best practices for {key}",
                            f"Analyze successful {platform} content",
                            f"Test different {key} approaches"
                        ],
                        expected_impact=0.25,
                        implementation_difficulty=0.3,
                        time_to_implement="20 minutes",
                        current_score=feature_score,
                        target_score=min(1.0, feature_score + 0.25),
                        confidence=0.8,
                        platform_specific=True,
                        platforms=[platform]
                    ))
                    
        return suggestions
        
    def _customize_for_platform(self, 
                              suggestion: ImprovementSuggestion,
                              platform: str,
                              video_features: Dict[str, Any]) -> ImprovementSuggestion:
        """Customize suggestion for specific platform."""
        platform_customizations = {
            'tiktok': {
                ImprovementCategory.HOOK: [
                    "Start with movement or action",
                    "Use trending TikTok opening phrases",
                    "Show the payoff immediately"
                ],
                ImprovementCategory.VISUAL_APPEAL: [
                    "Ensure good lighting for mobile screens",
                    "Use vertical composition effectively",
                    "Add text overlays for key points"
                ],
                ImprovementCategory.AUDIO_QUALITY: [
                    "Use trending TikTok sounds",
                    "Ensure audio works without headphones",
                    "Match music to video rhythm"
                ]
            },
            'youtube': {
                ImprovementCategory.HOOK: [
                    "Preview the main value proposition",
                    "Use pattern interrupts",
                    "Reference the title/thumbnail"
                ],
                ImprovementCategory.ENGAGEMENT: [
                    "Ask for likes and subscriptions",
                    "Encourage comments with questions",
                    "Create anticipation for next video"
                ]
            },
            'instagram': {
                ImprovementCategory.VISUAL_APPEAL: [
                    "Maintain brand aesthetic",
                    "Use consistent color palette",
                    "Optimize for square or vertical format"
                ],
                ImprovementCategory.ENGAGEMENT: [
                    "Use Instagram-specific features",
                    "Encourage story shares",
                    "Create shareable moments"
                ]
            }
        }
        
        if platform in platform_customizations:
            customizations = platform_customizations[platform]
            if suggestion.category in customizations:
                additional_actions = customizations[suggestion.category]
                suggestion.action_items.extend(additional_actions)
                suggestion.platform_specific = True
                suggestion.platforms = [platform]
                
        return suggestion
        
    def _calculate_overall_engagement(self, video_features: Dict[str, Any]) -> float:
        """Calculate overall engagement score."""
        engagement_factors = [
            'hook_strength',
            'emotional_peaks',
            'engagement_triggers',
            'shareability_score',
            'surprise_elements'
        ]
        
        scores = []
        for factor in engagement_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_technical_score(self, video_features: Dict[str, Any]) -> float:
        """Calculate technical quality score."""
        technical_factors = [
            'video_quality',
            'audio_quality',
            'compression_quality',
            'resolution_score',
            'stability_score'
        ]
        
        scores = []
        for factor in technical_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _calculate_structure_score(self, video_features: Dict[str, Any]) -> float:
        """Calculate structure quality score."""
        structure_factors = [
            'story_coherence',
            'pacing_score',
            'narrative_arc',
            'transition_quality',
            'conclusion_strength'
        ]
        
        scores = []
        for factor in structure_factors:
            score = video_features.get(factor, 0.5)
            scores.append(score)
            
        return np.mean(scores) if scores else 0.5
        
    def _filter_suggestions(self, suggestions: List[ImprovementSuggestion]) -> List[ImprovementSuggestion]:
        """Filter suggestions based on criteria."""
        filtered = []
        
        for suggestion in suggestions:
            # Filter by minimum impact
            if suggestion.expected_impact >= self.min_impact_threshold:
                filtered.append(suggestion)
                
        # Remove duplicates
        seen_titles = set()
        deduplicated = []
        
        for suggestion in filtered:
            if suggestion.title not in seen_titles:
                seen_titles.add(suggestion.title)
                deduplicated.append(suggestion)
                
        return deduplicated
        
    def _prioritize_suggestions(self, suggestions: List[ImprovementSuggestion]) -> List[ImprovementSuggestion]:
        """Prioritize suggestions by impact and priority."""
        def priority_value(priority: Priority) -> int:
            return {
                Priority.CRITICAL: 4,
                Priority.HIGH: 3,
                Priority.MEDIUM: 2,
                Priority.LOW: 1
            }[priority]
            
        # Sort by priority and expected impact
        sorted_suggestions = sorted(
            suggestions,
            key=lambda x: (priority_value(x.priority), x.expected_impact),
            reverse=True
        )
        
        return sorted_suggestions
        
    def _calculate_confidence(self, 
                            suggestion: ImprovementSuggestion,
                            video_features: Dict[str, Any]) -> float:
        """Calculate confidence score for suggestion."""
        base_confidence = 0.8
        
        # Adjust based on current score
        if suggestion.current_score < 0.3:
            base_confidence += 0.1  # More confident about low scores
        elif suggestion.current_score > 0.7:
            base_confidence -= 0.1  # Less confident about high scores
            
        # Adjust based on expected impact
        if suggestion.expected_impact > 0.3:
            base_confidence += 0.05
        elif suggestion.expected_impact < 0.1:
            base_confidence -= 0.1
            
        # Adjust based on historical effectiveness
        if suggestion.category.value in self.effectiveness_tracking:
            historical_effectiveness = self.effectiveness_tracking[suggestion.category.value]
            base_confidence = (base_confidence + historical_effectiveness) / 2
            
        return max(0.1, min(1.0, base_confidence))
        
    def track_suggestion_effectiveness(self, 
                                     suggestion: ImprovementSuggestion,
                                     before_score: float,
                                     after_score: float):
        """Track effectiveness of implemented suggestions."""
        try:
            actual_impact = after_score - before_score
            expected_impact = suggestion.expected_impact
            
            # Calculate effectiveness ratio
            if expected_impact > 0:
                effectiveness = actual_impact / expected_impact
            else:
                effectiveness = 0.5
                
            # Update tracking
            category = suggestion.category.value
            if category not in self.effectiveness_tracking:
                self.effectiveness_tracking[category] = effectiveness
            else:
                # Use exponential moving average
                alpha = 0.3
                self.effectiveness_tracking[category] = (
                    (1 - alpha) * self.effectiveness_tracking[category] + 
                    alpha * effectiveness
                )
                
            # Store in history
            self.improvement_history.append({
                'suggestion': suggestion,
                'before_score': before_score,
                'after_score': after_score,
                'actual_impact': actual_impact,
                'expected_impact': expected_impact,
                'effectiveness': effectiveness,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Error tracking suggestion effectiveness: {e}")
            
    def get_suggestion_summary(self, suggestions: List[ImprovementSuggestion]) -> Dict[str, Any]:
        """Get summary of suggestions."""
        if not suggestions:
            return {'total_suggestions': 0}
            
        summary = {
            'total_suggestions': len(suggestions),
            'by_category': {},
            'by_priority': {},
            'total_expected_impact': sum(s.expected_impact for s in suggestions),
            'avg_confidence': np.mean([s.confidence for s in suggestions]),
            'estimated_time': self._calculate_total_time(suggestions),
            'quick_wins': [],
            'high_impact': []
        }
        
        # Group by category
        for suggestion in suggestions:
            category = suggestion.category.value
            if category not in summary['by_category']:
                summary['by_category'][category] = 0
            summary['by_category'][category] += 1
            
        # Group by priority
        for suggestion in suggestions:
            priority = suggestion.priority.value
            if priority not in summary['by_priority']:
                summary['by_priority'][priority] = 0
            summary['by_priority'][priority] += 1
            
        # Find quick wins (high impact, low difficulty)
        for suggestion in suggestions:
            if (suggestion.expected_impact > 0.2 and 
                suggestion.implementation_difficulty < 0.3):
                summary['quick_wins'].append(suggestion.title)
                
        # Find high impact suggestions
        for suggestion in suggestions:
            if suggestion.expected_impact > 0.25:
                summary['high_impact'].append(suggestion.title)
                
        return summary
        
    def _calculate_total_time(self, suggestions: List[ImprovementSuggestion]) -> str:
        """Calculate total implementation time."""
        total_minutes = 0
        
        for suggestion in suggestions:
            time_str = suggestion.time_to_implement
            try:
                if 'minute' in time_str:
                    minutes = int(time_str.split()[0])
                    total_minutes += minutes
                elif 'hour' in time_str:
                    hours = float(time_str.split()[0])
                    total_minutes += hours * 60
            except (ValueError, IndexError):
                total_minutes += 30  # Default estimate
                
        if total_minutes < 60:
            return f"{total_minutes} minutes"
        else:
            hours = total_minutes // 60
            minutes = total_minutes % 60
            if minutes > 0:
                return f"{hours} hours {minutes} minutes"
            else:
                return f"{hours} hours"
                
    def get_effectiveness_report(self) -> Dict[str, Any]:
        """Get report on suggestion effectiveness."""
        if not self.improvement_history:
            return {'message': 'No improvement history available'}
            
        report = {
            'total_tracked': len(self.improvement_history),
            'category_effectiveness': self.effectiveness_tracking.copy(),
            'avg_effectiveness': np.mean(list(self.effectiveness_tracking.values())),
            'most_effective_category': max(self.effectiveness_tracking.items(), key=lambda x: x[1])[0],
            'least_effective_category': min(self.effectiveness_tracking.items(), key=lambda x: x[1])[0],
            'recent_improvements': []
        }
        
        # Add recent improvements
        recent = self.improvement_history[-5:] if len(self.improvement_history) >= 5 else self.improvement_history
        for improvement in recent:
            report['recent_improvements'].append({
                'category': improvement['suggestion'].category.value,
                'title': improvement['suggestion'].title,
                'actual_impact': improvement['actual_impact'],
                'effectiveness': improvement['effectiveness'],
                'timestamp': improvement['timestamp']
            })
            
        return report