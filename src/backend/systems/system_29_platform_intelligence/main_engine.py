"""
Platform Intelligence Engine (System 29)
Platform-specific optimization for viral content
"""

import os
import sys
import json
import yaml
import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import hashlib
import requests
from pathlib import Path

# Simple base engine for System 29
class BaseEngine:
    def __init__(self):
        self.is_initialized = False
        self.status = "initializing"

class PlatformIntelligenceEngine(BaseEngine):
    """
    Platform Intelligence System for optimizing content for different social media platforms.
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Platform Intelligence Engine"
        self.version = "1.0.0"
        self.platform_configs = self._initialize_platform_configs()
        self.trend_cache = {}
        self.optimization_history = []
        self.logger = logging.getLogger(__name__)
        
    def _initialize_platform_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize platform-specific configurations."""
        return {
            'tiktok': {
                'optimal_duration': {'min': 15, 'max': 60, 'sweet_spot': 30},
                'aspect_ratio': '9:16',
                'resolution': {'width': 1080, 'height': 1920},
                'fps': 30,
                'max_file_size_mb': 287,
                'features': {
                    'captions': True,
                    'effects': True,
                    'music': True,
                    'hashtags_limit': 100,
                    'description_limit': 2200
                },
                'best_posting_times': {
                    'weekday': ['6-10', '19-23'],
                    'weekend': ['11-13', '19-23']
                },
                'engagement_factors': {
                    'watch_time': 0.4,
                    'completion_rate': 0.3,
                    'shares': 0.2,
                    'comments': 0.1
                }
            },
            'youtube_shorts': {
                'optimal_duration': {'min': 15, 'max': 60, 'sweet_spot': 45},
                'aspect_ratio': '9:16',
                'resolution': {'width': 1080, 'height': 1920},
                'fps': 30,
                'max_file_size_mb': 128,
                'features': {
                    'captions': True,
                    'end_screen': False,
                    'music': True,
                    'hashtags_limit': 30,
                    'title_limit': 100,
                    'description_limit': 5000
                },
                'best_posting_times': {
                    'weekday': ['12-15', '19-21'],
                    'weekend': ['10-12', '14-16']
                },
                'engagement_factors': {
                    'watch_time': 0.5,
                    'click_through_rate': 0.2,
                    'likes': 0.2,
                    'comments': 0.1
                }
            },
            'instagram_reels': {
                'optimal_duration': {'min': 15, 'max': 90, 'sweet_spot': 30},
                'aspect_ratio': '9:16',
                'resolution': {'width': 1080, 'height': 1920},
                'fps': 30,
                'max_file_size_mb': 250,
                'features': {
                    'captions': True,
                    'effects': True,
                    'music': True,
                    'hashtags_limit': 30,
                    'caption_limit': 2200
                },
                'best_posting_times': {
                    'weekday': ['11-13', '19-21'],
                    'weekend': ['11-13', '17-19']
                },
                'engagement_factors': {
                    'reach': 0.3,
                    'saves': 0.3,
                    'shares': 0.2,
                    'likes': 0.2
                }
            },
            'twitter': {
                'optimal_duration': {'min': 5, 'max': 140, 'sweet_spot': 45},
                'aspect_ratio': '16:9',
                'resolution': {'width': 1920, 'height': 1080},
                'fps': 30,
                'max_file_size_mb': 512,
                'features': {
                    'captions': True,
                    'gif_support': True,
                    'hashtags_limit': 10,
                    'text_limit': 280
                },
                'best_posting_times': {
                    'weekday': ['8-10', '19-21'],
                    'weekend': ['9-10', '19-21']
                },
                'engagement_factors': {
                    'retweets': 0.4,
                    'quotes': 0.3,
                    'likes': 0.2,
                    'replies': 0.1
                }
            },
            'facebook': {
                'optimal_duration': {'min': 15, 'max': 240, 'sweet_spot': 60},
                'aspect_ratio': '16:9',
                'resolution': {'width': 1920, 'height': 1080},
                'fps': 30,
                'max_file_size_mb': 4096,
                'features': {
                    'captions': True,
                    'live_support': True,
                    'hashtags_limit': 30,
                    'description_limit': 63206
                },
                'best_posting_times': {
                    'weekday': ['13-16', '19-21'],
                    'weekend': ['12-14', '19-21']
                },
                'engagement_factors': {
                    'watch_time': 0.4,
                    'shares': 0.3,
                    'reactions': 0.2,
                    'comments': 0.1
                }
            },
            'linkedin': {
                'optimal_duration': {'min': 30, 'max': 600, 'sweet_spot': 90},
                'aspect_ratio': '16:9',
                'resolution': {'width': 1920, 'height': 1080},
                'fps': 30,
                'max_file_size_mb': 5120,
                'features': {
                    'captions': True,
                    'professional_tone': True,
                    'hashtags_limit': 5,
                    'description_limit': 3000
                },
                'best_posting_times': {
                    'weekday': ['7-9', '12-13', '17-18'],
                    'weekend': []  # Not recommended
                },
                'engagement_factors': {
                    'views': 0.3,
                    'shares': 0.3,
                    'likes': 0.2,
                    'comments': 0.2
                }
            }
        }
    
    async def process(self, input_data):
        """Process input with automatic dict wrapping"""
        if isinstance(input_data, str):
            input_data = {"text": input_data, "type": "wrapped_string"}
        return await self._process_internal(input_data)
    
    async def _process_internal(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process video for platform-specific optimization.
        """
        try:
            self.logger.info(f"Processing platform intelligence for: {input_data.get('video_path', 'unknown')}")
            
            # Extract input parameters
            video_metadata = input_data.get('metadata', {})
            target_platforms = input_data.get('target_platforms', ['tiktok', 'youtube_shorts', 'instagram_reels'])
            content_type = input_data.get('content_type', 'general')
            audience_demographics = input_data.get('audience', {})
            
            # Analyze content for each platform
            platform_recommendations = {}
            for platform in target_platforms:
                if platform in self.platform_configs:
                    recommendations = self._analyze_platform_fit(
                        platform,
                        video_metadata,
                        content_type,
                        audience_demographics
                    )
                    platform_recommendations[platform] = recommendations
            
            # Calculate engagement predictions
            engagement_predictions = self._predict_engagement(
                platform_recommendations,
                content_type,
                audience_demographics
            )
            
            # Generate optimization strategies
            optimization_strategies = self._generate_optimization_strategies(
                platform_recommendations,
                engagement_predictions
            )
            
            # Get trending insights
            trending_insights = self._get_trending_insights(target_platforms, content_type)
            
            # Build comprehensive result
            result = {
                'status': 'success',
                'timestamp': datetime.now().isoformat(),
                'platform_recommendations': platform_recommendations,
                'engagement_predictions': engagement_predictions,
                'optimization_strategies': optimization_strategies,
                'trending_insights': trending_insights,
                'export_settings': self._generate_export_settings(platform_recommendations),
                'best_platform': self._determine_best_platform(engagement_predictions),
                'cross_platform_strategy': self._generate_cross_platform_strategy(
                    platform_recommendations,
                    engagement_predictions
                )
            }
            
            # Store in history for learning
            self.optimization_history.append({
                'timestamp': datetime.now(),
                'input': input_data,
                'result': result
            })
            
            return result
            
        except Exception as e:
            self.logger.error(f"Platform intelligence processing failed: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _analyze_platform_fit(self, platform: str, metadata: Dict, 
                             content_type: str, audience: Dict) -> Dict[str, Any]:
        """Analyze how well content fits a specific platform."""
        config = self.platform_configs[platform]
        
        # Duration analysis
        duration = metadata.get('duration', 30)
        duration_score = self._calculate_duration_score(duration, config['optimal_duration'])
        
        # Aspect ratio analysis
        aspect_ratio = metadata.get('aspect_ratio', '16:9')
        aspect_ratio_match = aspect_ratio == config['aspect_ratio']
        
        # Resolution analysis
        resolution = metadata.get('resolution', {})
        resolution_score = self._calculate_resolution_score(resolution, config['resolution'])
        
        # Content type compatibility
        content_compatibility = self._assess_content_compatibility(content_type, platform)
        
        # Audience match
        audience_match = self._calculate_audience_match(audience, platform)
        
        # Calculate overall fit score
        fit_score = (
            duration_score * 0.25 +
            (1.0 if aspect_ratio_match else 0.5) * 0.20 +
            resolution_score * 0.15 +
            content_compatibility * 0.25 +
            audience_match * 0.15
        )
        
        # Generate recommendations
        recommendations = {
            'fit_score': round(fit_score, 2),
            'duration': {
                'current': duration,
                'optimal': config['optimal_duration']['sweet_spot'],
                'recommendation': self._get_duration_recommendation(duration, config['optimal_duration'])
            },
            'format': {
                'aspect_ratio': {
                    'current': aspect_ratio,
                    'required': config['aspect_ratio'],
                    'needs_adjustment': not aspect_ratio_match
                },
                'resolution': {
                    'current': resolution,
                    'optimal': config['resolution'],
                    'score': resolution_score
                }
            },
            'posting_schedule': config['best_posting_times'],
            'content_features': self._recommend_features(platform, content_type),
            'optimization_priority': self._calculate_optimization_priority(fit_score)
        }
        
        return recommendations
    
    def _calculate_duration_score(self, duration: float, optimal: Dict) -> float:
        """Calculate how well duration matches platform requirements."""
        if optimal['min'] <= duration <= optimal['max']:
            # Within acceptable range
            sweet_spot = optimal['sweet_spot']
            if duration == sweet_spot:
                return 1.0
            else:
                # Calculate distance from sweet spot
                max_distance = max(sweet_spot - optimal['min'], optimal['max'] - sweet_spot)
                distance = abs(duration - sweet_spot)
                return max(0.5, 1.0 - (distance / max_distance) * 0.5)
        else:
            return 0.0
    
    def _calculate_resolution_score(self, current: Dict, optimal: Dict) -> float:
        """Calculate resolution compatibility score."""
        if not current:
            return 0.5
        
        width_ratio = min(current.get('width', 0) / optimal['width'], 1.0) if optimal['width'] > 0 else 0
        height_ratio = min(current.get('height', 0) / optimal['height'], 1.0) if optimal['height'] > 0 else 0
        
        return (width_ratio + height_ratio) / 2
    
    def _assess_content_compatibility(self, content_type: str, platform: str) -> float:
        """Assess how well content type matches platform culture."""
        compatibility_matrix = {
            'tiktok': {
                'entertainment': 1.0,
                'educational': 0.8,
                'music': 0.9,
                'comedy': 1.0,
                'lifestyle': 0.9,
                'business': 0.5,
                'news': 0.6,
                'general': 0.7
            },
            'youtube_shorts': {
                'entertainment': 0.9,
                'educational': 1.0,
                'music': 0.8,
                'comedy': 0.9,
                'lifestyle': 0.8,
                'business': 0.7,
                'news': 0.8,
                'general': 0.8
            },
            'instagram_reels': {
                'entertainment': 0.9,
                'educational': 0.7,
                'music': 0.8,
                'comedy': 0.8,
                'lifestyle': 1.0,
                'business': 0.6,
                'news': 0.5,
                'general': 0.7
            },
            'twitter': {
                'entertainment': 0.7,
                'educational': 0.8,
                'music': 0.6,
                'comedy': 0.8,
                'lifestyle': 0.6,
                'business': 0.9,
                'news': 1.0,
                'general': 0.7
            },
            'facebook': {
                'entertainment': 0.8,
                'educational': 0.8,
                'music': 0.7,
                'comedy': 0.8,
                'lifestyle': 0.9,
                'business': 0.8,
                'news': 0.9,
                'general': 0.8
            },
            'linkedin': {
                'entertainment': 0.3,
                'educational': 0.9,
                'music': 0.2,
                'comedy': 0.4,
                'lifestyle': 0.5,
                'business': 1.0,
                'news': 0.8,
                'general': 0.5
            }
        }
        
        return compatibility_matrix.get(platform, {}).get(content_type, 0.5)
    
    def _calculate_audience_match(self, audience: Dict, platform: str) -> float:
        """Calculate how well audience demographics match platform user base."""
        platform_demographics = {
            'tiktok': {'age_range': (16, 34), 'primary_age': 24},
            'youtube_shorts': {'age_range': (18, 44), 'primary_age': 29},
            'instagram_reels': {'age_range': (18, 34), 'primary_age': 27},
            'twitter': {'age_range': (25, 49), 'primary_age': 38},
            'facebook': {'age_range': (25, 54), 'primary_age': 40},
            'linkedin': {'age_range': (25, 54), 'primary_age': 39}
        }
        
        if not audience or platform not in platform_demographics:
            return 0.5
        
        demo = platform_demographics[platform]
        target_age = audience.get('age', demo['primary_age'])
        
        if demo['age_range'][0] <= target_age <= demo['age_range'][1]:
            # Calculate how close to primary age
            distance = abs(target_age - demo['primary_age'])
            max_distance = max(demo['primary_age'] - demo['age_range'][0],
                              demo['age_range'][1] - demo['primary_age'])
            return max(0.5, 1.0 - (distance / max_distance) * 0.5)
        
        return 0.3
    
    def _get_duration_recommendation(self, current: float, optimal: Dict) -> str:
        """Generate duration adjustment recommendation."""
        if current < optimal['min']:
            return f"Extend content to at least {optimal['min']} seconds"
        elif current > optimal['max']:
            return f"Trim content to under {optimal['max']} seconds"
        elif abs(current - optimal['sweet_spot']) > 5:
            return f"Consider adjusting to {optimal['sweet_spot']} seconds for optimal engagement"
        else:
            return "Duration is optimal"
    
    def _recommend_features(self, platform: str, content_type: str) -> List[str]:
        """Recommend platform-specific features to use."""
        features = []
        config = self.platform_configs[platform]
        
        if config['features'].get('captions'):
            features.append("Add engaging captions with keywords")
        
        if config['features'].get('music') and content_type != 'music':
            features.append("Include trending audio/music")
        
        if config['features'].get('effects'):
            features.append("Use platform-native effects and filters")
        
        if platform == 'tiktok':
            features.extend([
                "Use trending hashtags",
                "Add interactive elements (polls, questions)",
                "Create loop-worthy content"
            ])
        elif platform == 'youtube_shorts':
            features.extend([
                "Add compelling thumbnail",
                "Use Shorts shelf optimization",
                "Include clear CTA"
            ])
        elif platform == 'instagram_reels':
            features.extend([
                "Use Instagram's music library",
                "Add location tags",
                "Cross-promote in stories"
            ])
        
        return features
    
    def _calculate_optimization_priority(self, fit_score: float) -> str:
        """Determine optimization priority based on fit score."""
        if fit_score >= 0.8:
            return "low"
        elif fit_score >= 0.6:
            return "medium"
        else:
            return "high"
    
    def _predict_engagement(self, recommendations: Dict, content_type: str, 
                           audience: Dict) -> Dict[str, Dict]:
        """Predict engagement metrics for each platform."""
        predictions = {}
        
        for platform, rec in recommendations.items():
            config = self.platform_configs[platform]
            base_score = rec['fit_score']
            
            # Calculate predicted metrics
            engagement_factors = config['engagement_factors']
            predicted_metrics = {}
            
            for metric, weight in engagement_factors.items():
                # Base prediction on fit score and weight
                metric_score = base_score * weight
                
                # Adjust for content type
                if content_type in ['entertainment', 'comedy'] and metric in ['shares', 'retweets']:
                    metric_score *= 1.2
                elif content_type == 'educational' and metric in ['saves', 'watch_time']:
                    metric_score *= 1.15
                
                predicted_metrics[metric] = round(metric_score * 100, 1)
            
            # Calculate overall engagement score
            overall_engagement = sum(predicted_metrics.values()) / len(predicted_metrics)
            
            predictions[platform] = {
                'overall_score': round(overall_engagement, 1),
                'metrics': predicted_metrics,
                'virality_potential': self._calculate_virality_potential(
                    overall_engagement, platform, content_type
                ),
                'estimated_reach_multiplier': self._estimate_reach_multiplier(
                    overall_engagement, platform
                )
            }
        
        return predictions
    
    def _calculate_virality_potential(self, engagement_score: float, 
                                     platform: str, content_type: str) -> str:
        """Calculate viral potential rating."""
        # Platform-specific virality thresholds
        virality_thresholds = {
            'tiktok': {'low': 40, 'medium': 60, 'high': 75},
            'youtube_shorts': {'low': 35, 'medium': 55, 'high': 70},
            'instagram_reels': {'low': 38, 'medium': 58, 'high': 73},
            'twitter': {'low': 35, 'medium': 50, 'high': 65},
            'facebook': {'low': 30, 'medium': 45, 'high': 60},
            'linkedin': {'low': 25, 'medium': 40, 'high': 55}
        }
        
        thresholds = virality_thresholds.get(platform, {'low': 35, 'medium': 55, 'high': 70})
        
        if engagement_score >= thresholds['high']:
            return "high"
        elif engagement_score >= thresholds['medium']:
            return "medium"
        else:
            return "low"
    
    def _estimate_reach_multiplier(self, engagement_score: float, platform: str) -> float:
        """Estimate potential reach multiplier based on engagement."""
        base_multipliers = {
            'tiktok': 10.0,
            'youtube_shorts': 8.0,
            'instagram_reels': 7.0,
            'twitter': 6.0,
            'facebook': 5.0,
            'linkedin': 4.0
        }
        
        base = base_multipliers.get(platform, 5.0)
        return round(base * (engagement_score / 50), 1)
    
    def _generate_optimization_strategies(self, recommendations: Dict, 
                                         predictions: Dict) -> List[Dict]:
        """Generate specific optimization strategies."""
        strategies = []
        
        for platform in recommendations:
            if platform not in predictions:
                continue
                
            rec = recommendations[platform]
            pred = predictions[platform]
            
            strategy = {
                'platform': platform,
                'priority': rec['optimization_priority'],
                'actions': []
            }
            
            # Duration optimization
            if 'Extend' in rec['duration']['recommendation'] or 'Trim' in rec['duration']['recommendation']:
                strategy['actions'].append({
                    'type': 'duration',
                    'action': rec['duration']['recommendation'],
                    'impact': 'high'
                })
            
            # Format optimization
            if rec['format']['aspect_ratio']['needs_adjustment']:
                strategy['actions'].append({
                    'type': 'aspect_ratio',
                    'action': f"Convert to {rec['format']['aspect_ratio']['required']}",
                    'impact': 'critical'
                })
            
            # Feature recommendations
            for feature in rec['content_features'][:3]:  # Top 3 features
                strategy['actions'].append({
                    'type': 'feature',
                    'action': feature,
                    'impact': 'medium'
                })
            
            # Engagement optimization
            if pred['virality_potential'] == 'low':
                strategy['actions'].append({
                    'type': 'content',
                    'action': 'Enhance hook in first 3 seconds',
                    'impact': 'high'
                })
            
            strategies.append(strategy)
        
        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        strategies.sort(key=lambda x: priority_order.get(x['priority'], 3))
        
        return strategies
    
    def _get_trending_insights(self, platforms: List[str], content_type: str) -> Dict:
        """Get trending insights for platforms."""
        # This would normally fetch real trending data
        # For now, return simulated insights
        insights = {
            'trending_topics': self._get_trending_topics(platforms, content_type),
            'optimal_posting_windows': self._get_optimal_posting_windows(platforms),
            'hashtag_recommendations': self._get_hashtag_recommendations(platforms, content_type),
            'audio_trends': self._get_audio_trends(platforms)
        }
        
        return insights
    
    def _get_trending_topics(self, platforms: List[str], content_type: str) -> List[str]:
        """Get current trending topics."""
        # Simulated trending topics
        topics_by_type = {
            'entertainment': ['challenges', 'reactions', 'behind-the-scenes'],
            'educational': ['quick-tips', 'how-to', 'explained'],
            'comedy': ['pranks', 'sketches', 'memes'],
            'lifestyle': ['routines', 'transformation', 'hauls'],
            'business': ['productivity', 'success-stories', 'tips'],
            'news': ['breaking', 'analysis', 'updates'],
            'general': ['trending', 'viral', 'popular']
        }
        
        return topics_by_type.get(content_type, ['trending', 'viral', 'popular'])
    
    def _get_optimal_posting_windows(self, platforms: List[str]) -> Dict:
        """Get optimal posting windows for next 7 days."""
        windows = {}
        for platform in platforms:
            if platform in self.platform_configs:
                config = self.platform_configs[platform]
                windows[platform] = {
                    'weekday': config['best_posting_times']['weekday'],
                    'weekend': config['best_posting_times']['weekend']
                }
        return windows
    
    def _get_hashtag_recommendations(self, platforms: List[str], content_type: str) -> Dict:
        """Get hashtag recommendations per platform."""
        hashtags = {}
        
        base_tags = {
            'entertainment': ['#entertainment', '#viral', '#trending'],
            'educational': ['#learn', '#education', '#tips'],
            'comedy': ['#funny', '#comedy', '#lol'],
            'lifestyle': ['#lifestyle', '#life', '#daily'],
            'business': ['#business', '#entrepreneur', '#success'],
            'news': ['#news', '#breaking', '#update'],
            'general': ['#video', '#content', '#share']
        }
        
        for platform in platforms:
            if platform in self.platform_configs:
                limit = self.platform_configs[platform]['features'].get('hashtags_limit', 10)
                tags = base_tags.get(content_type, ['#video', '#content'])
                
                # Add platform-specific tags
                if platform == 'tiktok':
                    tags.extend(['#fyp', '#foryou', '#tiktok'])
                elif platform == 'instagram_reels':
                    tags.extend(['#reels', '#instagram', '#explore'])
                elif platform == 'youtube_shorts':
                    tags.extend(['#shorts', '#youtube'])
                
                hashtags[platform] = tags[:min(len(tags), limit)]
        
        return hashtags
    
    def _get_audio_trends(self, platforms: List[str]) -> Dict:
        """Get trending audio for platforms that support it."""
        audio_trends = {}
        
        for platform in platforms:
            if platform in ['tiktok', 'instagram_reels', 'youtube_shorts']:
                audio_trends[platform] = {
                    'trending_sounds': [
                        'Original audio - Creator',
                        'Trending Song 1',
                        'Viral Sound Effect'
                    ],
                    'recommendation': 'Use trending audio for 2x reach'
                }
        
        return audio_trends
    
    def _generate_export_settings(self, recommendations: Dict) -> Dict:
        """Generate export settings for each platform."""
        export_settings = {}
        
        for platform, rec in recommendations.items():
            config = self.platform_configs[platform]
            
            export_settings[platform] = {
                'resolution': f"{config['resolution']['width']}x{config['resolution']['height']}",
                'aspect_ratio': config['aspect_ratio'],
                'fps': config['fps'],
                'max_file_size_mb': config['max_file_size_mb'],
                'format': 'mp4',
                'codec': 'h264',
                'bitrate': self._calculate_optimal_bitrate(config),
                'audio': {
                    'codec': 'aac',
                    'bitrate': '128k',
                    'sample_rate': 44100
                }
            }
        
        return export_settings
    
    def _calculate_optimal_bitrate(self, config: Dict) -> str:
        """Calculate optimal video bitrate for platform."""
        resolution = config['resolution']
        pixels = resolution['width'] * resolution['height']
        
        # Calculate bitrate based on resolution
        if pixels > 2000000:  # > 1080p
            return '8M'
        elif pixels > 1000000:  # > 720p
            return '5M'
        else:
            return '3M'
    
    def _determine_best_platform(self, predictions: Dict) -> Dict:
        """Determine the best platform based on predictions."""
        if not predictions:
            return {'platform': 'unknown', 'reason': 'No predictions available'}
        
        best_platform = max(predictions.items(), 
                          key=lambda x: x[1]['overall_score'])
        
        return {
            'platform': best_platform[0],
            'score': best_platform[1]['overall_score'],
            'virality_potential': best_platform[1]['virality_potential'],
            'reason': f"Highest engagement score of {best_platform[1]['overall_score']}%"
        }
    
    def _generate_cross_platform_strategy(self, recommendations: Dict, 
                                         predictions: Dict) -> Dict:
        """Generate strategy for cross-platform distribution."""
        strategy = {
            'approach': 'waterfall',
            'sequence': [],
            'timing': {},
            'customizations': {}
        }
        
        # Sort platforms by predicted engagement
        sorted_platforms = sorted(
            predictions.items(),
            key=lambda x: x[1]['overall_score'],
            reverse=True
        )
        
        # Build distribution sequence
        for i, (platform, pred) in enumerate(sorted_platforms):
            sequence_item = {
                'platform': platform,
                'priority': i + 1,
                'delay_hours': i * 4,  # Stagger releases
                'expected_performance': pred['virality_potential']
            }
            strategy['sequence'].append(sequence_item)
            
            # Platform-specific customizations
            strategy['customizations'][platform] = {
                'optimize_for': list(self.platform_configs[platform]['engagement_factors'].keys())[0],
                'use_features': recommendations[platform]['content_features'][:2]
            }
        
        # Add timing recommendations
        strategy['timing'] = {
            'start': 'Best time on primary platform',
            'cascade': 'Every 4-6 hours for maximum reach',
            'avoid': 'Late night posts (11 PM - 5 AM)'
        }
        
        return strategy
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the Platform Intelligence Engine."""
        return {
            'name': self.name,
            'version': self.version,
            'is_initialized': True,
            'supported_platforms': list(self.platform_configs.keys()),
            'optimization_history_count': len(self.optimization_history),
            'cache_size': len(self.trend_cache),
            'last_analysis': self.optimization_history[-1]['timestamp'].isoformat() if self.optimization_history else None
        }
    
    def cleanup(self):
        """Cleanup resources."""
        self.trend_cache.clear()
        self.optimization_history.clear()
        self.logger.info("Platform Intelligence Engine cleaned up")