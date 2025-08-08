"""
Style Consistency Analyzer - Analyzes and maintains visual/audio style coherence across batch videos
"""

import logging
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Dict, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import cv2
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import colorsys

logger = logging.getLogger(__name__)

@dataclass
class StyleProfile:
    """Visual and audio style characteristics"""
    # Visual style
    color_palette: List[Tuple[int, int, int]]
    dominant_colors: np.ndarray
    brightness_mean: float
    contrast_level: float
    saturation_mean: float
    
    # Composition
    shot_types: Dict[str, float]  # closeup, medium, wide
    camera_movement: Dict[str, float]  # static, pan, zoom, handheld
    aspect_ratio: str
    
    # Editing style
    avg_shot_duration: float
    transition_types: Dict[str, float]  # cut, fade, dissolve
    pacing_rhythm: str  # fast, medium, slow
    
    # Audio style
    audio_energy_profile: np.ndarray
    dominant_frequencies: List[float]
    dynamic_range: float
    
    # Text/graphics style
    text_position_preference: Dict[str, float]
    font_characteristics: Dict[str, Any]
    overlay_density: float
    

class StyleConsistencyAnalyzer:
    """
    Analyzes style consistency across batch videos and provides
    recommendations for maintaining coherent visual/audio style
    """
    
    def __init__(
        self,
        consistency_threshold: float = 0.7,
        style_dimensions: int = 64,
        enable_style_transfer: bool = True
    ):
        self.consistency_threshold = consistency_threshold
        self.style_dimensions = style_dimensions
        self.enable_style_transfer = enable_style_transfer
        
        # Style analysis models
        self.visual_encoder = self._build_visual_encoder()
        self.audio_encoder = self._build_audio_encoder()
        self.style_comparator = self._build_style_comparator()
        
        # Style statistics
        self.style_profiles: Dict[str, StyleProfile] = {}
        self.consistency_scores: Dict[str, float] = {}
        
        # PCA for style dimensionality reduction
        self.visual_pca = PCA(n_components=style_dimensions)
        self.audio_pca = PCA(n_components=style_dimensions // 2)
        self.scaler = StandardScaler()
        
        logger.info("Initialized Style Consistency Analyzer")
        
    def _build_visual_encoder(self) -> nn.Module:
        """Build neural network for visual style encoding"""
        return nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2, padding=1),
            
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten()
        )
        
    def _build_audio_encoder(self) -> nn.Module:
        """Build neural network for audio style encoding"""
        return nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=9, stride=2, padding=4),
            nn.BatchNorm1d(32),
            nn.ReLU(inplace=True),
            
            nn.Conv1d(32, 64, kernel_size=5, stride=2, padding=2),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            
            nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            
            nn.AdaptiveAvgPool1d(1),
            nn.Flatten()
        )
        
    def _build_style_comparator(self) -> nn.Module:
        """Build network for comparing style vectors"""
        return nn.Sequential(
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
    async def analyze_batch_consistency(
        self,
        video_paths: List[str],
        video_metadata: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Analyze style consistency across a batch of videos
        
        Args:
            video_paths: List of video file paths
            video_metadata: Optional metadata for each video
            
        Returns:
            Consistency analysis results
        """
        # Extract style profiles for each video
        style_profiles = {}
        for video_path in video_paths:
            profile = await self._extract_style_profile(video_path, video_metadata)
            style_profiles[video_path] = profile
            self.style_profiles[video_path] = profile
            
        # Calculate consistency metrics
        consistency_metrics = self._calculate_consistency_metrics(style_profiles)
        
        # Identify style outliers
        outliers = self._identify_style_outliers(style_profiles)
        
        # Generate recommendations
        recommendations = self._generate_consistency_recommendations(
            style_profiles,
            consistency_metrics,
            outliers
        )
        
        # Create style guide
        style_guide = self._create_batch_style_guide(style_profiles)
        
        return {
            'overall_consistency': consistency_metrics['overall_score'],
            'consistency_breakdown': consistency_metrics,
            'style_outliers': outliers,
            'recommendations': recommendations,
            'style_guide': style_guide,
            'individual_profiles': style_profiles
        }
        
    async def _extract_style_profile(
        self,
        video_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> StyleProfile:
        """Extract comprehensive style profile from video"""
        # Visual style extraction
        visual_features = await self._extract_visual_style(video_path)
        
        # Audio style extraction
        audio_features = await self._extract_audio_style(video_path)
        
        # Composition analysis
        composition = await self._analyze_composition(video_path)
        
        # Editing style analysis
        editing_style = await self._analyze_editing_style(video_path)
        
        # Create style profile
        profile = StyleProfile(
            color_palette=visual_features['color_palette'],
            dominant_colors=visual_features['dominant_colors'],
            brightness_mean=visual_features['brightness'],
            contrast_level=visual_features['contrast'],
            saturation_mean=visual_features['saturation'],
            shot_types=composition['shot_types'],
            camera_movement=composition['camera_movement'],
            aspect_ratio=composition['aspect_ratio'],
            avg_shot_duration=editing_style['avg_shot_duration'],
            transition_types=editing_style['transitions'],
            pacing_rhythm=editing_style['pacing'],
            audio_energy_profile=audio_features['energy_profile'],
            dominant_frequencies=audio_features['dominant_frequencies'],
            dynamic_range=audio_features['dynamic_range'],
            text_position_preference=composition.get('text_positions', {}),
            font_characteristics=composition.get('font_info', {}),
            overlay_density=composition.get('overlay_density', 0.0)
        )
        
        return profile
        
    async def _extract_visual_style(self, video_path: str) -> Dict[str, Any]:
        """Extract visual style characteristics"""
        # This would use actual video processing
        # For now, return mock data
        return {
            'color_palette': [(255, 0, 0), (0, 255, 0), (0, 0, 255)],
            'dominant_colors': np.random.rand(5, 3),
            'brightness': np.random.uniform(0.3, 0.8),
            'contrast': np.random.uniform(0.4, 0.9),
            'saturation': np.random.uniform(0.3, 0.7)
        }
        
    async def _extract_audio_style(self, video_path: str) -> Dict[str, Any]:
        """Extract audio style characteristics"""
        # This would use actual audio processing
        # For now, return mock data
        return {
            'energy_profile': np.random.rand(100),
            'dominant_frequencies': [440.0, 880.0, 1320.0],
            'dynamic_range': np.random.uniform(10, 40)
        }
        
    async def _analyze_composition(self, video_path: str) -> Dict[str, Any]:
        """Analyze visual composition"""
        return {
            'shot_types': {
                'closeup': 0.3,
                'medium': 0.5,
                'wide': 0.2
            },
            'camera_movement': {
                'static': 0.6,
                'pan': 0.2,
                'zoom': 0.1,
                'handheld': 0.1
            },
            'aspect_ratio': '16:9',
            'text_positions': {
                'center': 0.4,
                'bottom': 0.4,
                'top': 0.2
            },
            'overlay_density': 0.15
        }
        
    async def _analyze_editing_style(self, video_path: str) -> Dict[str, Any]:
        """Analyze editing style and pacing"""
        return {
            'avg_shot_duration': 3.5,  # seconds
            'transitions': {
                'cut': 0.8,
                'fade': 0.1,
                'dissolve': 0.1
            },
            'pacing': 'medium'
        }
        
    def _calculate_consistency_metrics(
        self,
        style_profiles: Dict[str, StyleProfile]
    ) -> Dict[str, float]:
        """Calculate consistency metrics across profiles"""
        if len(style_profiles) < 2:
            return {'overall_score': 1.0}
            
        metrics = {
            'color_consistency': self._calculate_color_consistency(style_profiles),
            'brightness_consistency': self._calculate_brightness_consistency(style_profiles),
            'composition_consistency': self._calculate_composition_consistency(style_profiles),
            'pacing_consistency': self._calculate_pacing_consistency(style_profiles),
            'audio_consistency': self._calculate_audio_consistency(style_profiles)
        }
        
        # Overall consistency score
        weights = {
            'color_consistency': 0.25,
            'brightness_consistency': 0.15,
            'composition_consistency': 0.25,
            'pacing_consistency': 0.20,
            'audio_consistency': 0.15
        }
        
        overall_score = sum(
            metrics[key] * weights[key]
            for key in metrics if key in weights
        )
        
        metrics['overall_score'] = overall_score
        self.consistency_scores = metrics
        
        return metrics
        
    def _calculate_color_consistency(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> float:
        """Calculate color palette consistency"""
        all_colors = []
        
        for profile in profiles.values():
            # Convert RGB to LAB for better color comparison
            for color in profile.dominant_colors:
                all_colors.append(color)
                
        if not all_colors:
            return 1.0
            
        # Calculate variance in color space
        colors_array = np.array(all_colors)
        color_variance = np.var(colors_array, axis=0).mean()
        
        # Convert to consistency score (lower variance = higher consistency)
        consistency = 1.0 / (1.0 + color_variance)
        
        return consistency
        
    def _calculate_brightness_consistency(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> float:
        """Calculate brightness consistency"""
        brightness_values = [p.brightness_mean for p in profiles.values()]
        
        if not brightness_values:
            return 1.0
            
        # Calculate coefficient of variation
        mean_brightness = np.mean(brightness_values)
        std_brightness = np.std(brightness_values)
        
        if mean_brightness == 0:
            return 1.0
            
        cv = std_brightness / mean_brightness
        
        # Convert to consistency score
        consistency = 1.0 / (1.0 + cv)
        
        return consistency
        
    def _calculate_composition_consistency(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> float:
        """Calculate composition consistency"""
        # Compare shot type distributions
        shot_distributions = []
        
        for profile in profiles.values():
            dist = [
                profile.shot_types.get('closeup', 0),
                profile.shot_types.get('medium', 0),
                profile.shot_types.get('wide', 0)
            ]
            shot_distributions.append(dist)
            
        if len(shot_distributions) < 2:
            return 1.0
            
        # Calculate average pairwise similarity
        similarities = []
        for i in range(len(shot_distributions)):
            for j in range(i + 1, len(shot_distributions)):
                # Cosine similarity
                sim = np.dot(shot_distributions[i], shot_distributions[j]) / (
                    np.linalg.norm(shot_distributions[i]) * 
                    np.linalg.norm(shot_distributions[j]) + 1e-10
                )
                similarities.append(sim)
                
        return np.mean(similarities) if similarities else 1.0
        
    def _calculate_pacing_consistency(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> float:
        """Calculate pacing/rhythm consistency"""
        shot_durations = [p.avg_shot_duration for p in profiles.values()]
        
        if len(shot_durations) < 2:
            return 1.0
            
        # Calculate variance in shot durations
        duration_variance = np.var(shot_durations)
        
        # Also check pacing categories
        pacing_types = [p.pacing_rhythm for p in profiles.values()]
        unique_pacing = len(set(pacing_types))
        
        # Combine metrics
        duration_consistency = 1.0 / (1.0 + duration_variance)
        pacing_consistency = 1.0 / unique_pacing if unique_pacing > 0 else 1.0
        
        return (duration_consistency + pacing_consistency) / 2
        
    def _calculate_audio_consistency(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> float:
        """Calculate audio style consistency"""
        # Compare dynamic range
        dynamic_ranges = [p.dynamic_range for p in profiles.values()]
        
        if len(dynamic_ranges) < 2:
            return 1.0
            
        dr_variance = np.var(dynamic_ranges)
        dr_consistency = 1.0 / (1.0 + dr_variance / 100)  # Normalize by typical range
        
        # Compare frequency profiles
        freq_similarities = []
        profile_list = list(profiles.values())
        
        for i in range(len(profile_list)):
            for j in range(i + 1, len(profile_list)):
                # Compare dominant frequencies
                freq1 = set(profile_list[i].dominant_frequencies[:3])
                freq2 = set(profile_list[j].dominant_frequencies[:3])
                
                if freq1 or freq2:
                    similarity = len(freq1 & freq2) / len(freq1 | freq2)
                    freq_similarities.append(similarity)
                    
        freq_consistency = np.mean(freq_similarities) if freq_similarities else 1.0
        
        return (dr_consistency + freq_consistency) / 2
        
    def _identify_style_outliers(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> List[Dict[str, Any]]:
        """Identify videos that deviate significantly from batch style"""
        outliers = []
        
        if len(profiles) < 3:
            return outliers
            
        # Calculate median style characteristics
        median_brightness = np.median([p.brightness_mean for p in profiles.values()])
        median_saturation = np.median([p.saturation_mean for p in profiles.values()])
        median_shot_duration = np.median([p.avg_shot_duration for p in profiles.values()])
        
        # Check each video for significant deviations
        for video_path, profile in profiles.items():
            deviations = []
            
            # Brightness deviation
            brightness_dev = abs(profile.brightness_mean - median_brightness) / median_brightness
            if brightness_dev > 0.3:  # 30% deviation
                deviations.append({
                    'metric': 'brightness',
                    'deviation': brightness_dev,
                    'value': profile.brightness_mean,
                    'median': median_brightness
                })
                
            # Saturation deviation
            saturation_dev = abs(profile.saturation_mean - median_saturation) / median_saturation
            if saturation_dev > 0.3:
                deviations.append({
                    'metric': 'saturation',
                    'deviation': saturation_dev,
                    'value': profile.saturation_mean,
                    'median': median_saturation
                })
                
            # Pacing deviation
            pacing_dev = abs(profile.avg_shot_duration - median_shot_duration) / median_shot_duration
            if pacing_dev > 0.4:  # 40% deviation
                deviations.append({
                    'metric': 'pacing',
                    'deviation': pacing_dev,
                    'value': profile.avg_shot_duration,
                    'median': median_shot_duration
                })
                
            if deviations:
                outliers.append({
                    'video_path': video_path,
                    'deviations': deviations,
                    'severity': max(d['deviation'] for d in deviations)
                })
                
        # Sort by severity
        outliers.sort(key=lambda x: x['severity'], reverse=True)
        
        return outliers
        
    def _generate_consistency_recommendations(
        self,
        profiles: Dict[str, StyleProfile],
        metrics: Dict[str, float],
        outliers: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for improving consistency"""
        recommendations = []
        
        # Color consistency recommendations
        if metrics.get('color_consistency', 1.0) < self.consistency_threshold:
            recommendations.append({
                'type': 'color_grading',
                'priority': 'high',
                'description': 'Apply consistent color grading across all videos',
                'specific_actions': [
                    'Use a common LUT (Look-Up Table) for color correction',
                    'Standardize white balance settings',
                    'Match exposure levels'
                ]
            })
            
        # Brightness consistency recommendations
        if metrics.get('brightness_consistency', 1.0) < self.consistency_threshold:
            recommendations.append({
                'type': 'exposure',
                'priority': 'medium',
                'description': 'Normalize brightness levels',
                'specific_actions': [
                    'Adjust exposure in post-processing',
                    'Use histogram matching for consistency',
                    f"Target brightness: {np.median([p.brightness_mean for p in profiles.values()]):.2f}"
                ]
            })
            
        # Composition consistency recommendations
        if metrics.get('composition_consistency', 1.0) < self.consistency_threshold:
            recommendations.append({
                'type': 'composition',
                'priority': 'medium',
                'description': 'Standardize shot composition',
                'specific_actions': [
                    'Maintain consistent shot type distribution',
                    'Use similar framing techniques',
                    'Keep text/graphics placement consistent'
                ]
            })
            
        # Pacing consistency recommendations
        if metrics.get('pacing_consistency', 1.0) < self.consistency_threshold:
            recommendations.append({
                'type': 'editing',
                'priority': 'high',
                'description': 'Align editing rhythm across videos',
                'specific_actions': [
                    f"Target average shot duration: {np.median([p.avg_shot_duration for p in profiles.values()]):.1f}s",
                    'Use consistent transition styles',
                    'Match the overall pacing rhythm'
                ]
            })
            
        # Outlier-specific recommendations
        for outlier in outliers[:3]:  # Top 3 outliers
            video_name = Path(outlier['video_path']).stem
            for deviation in outlier['deviations']:
                recommendations.append({
                    'type': 'outlier_correction',
                    'priority': 'high',
                    'description': f"Correct {deviation['metric']} in {video_name}",
                    'specific_actions': [
                        f"Current: {deviation['value']:.2f}",
                        f"Target: {deviation['median']:.2f}",
                        f"Deviation: {deviation['deviation']*100:.0f}%"
                    ]
                })
                
        return recommendations
        
    def _create_batch_style_guide(
        self,
        profiles: Dict[str, StyleProfile]
    ) -> Dict[str, Any]:
        """Create a style guide based on batch analysis"""
        if not profiles:
            return {}
            
        # Calculate median/mode values for style guide
        all_profiles = list(profiles.values())
        
        # Visual style guide
        median_brightness = np.median([p.brightness_mean for p in all_profiles])
        median_contrast = np.median([p.contrast_level for p in all_profiles])
        median_saturation = np.median([p.saturation_mean for p in all_profiles])
        
        # Collect all colors and find most common
        all_colors = []
        for profile in all_profiles:
            all_colors.extend(profile.color_palette)
            
        # Shot composition guide
        avg_shot_types = defaultdict(float)
        for profile in all_profiles:
            for shot_type, weight in profile.shot_types.items():
                avg_shot_types[shot_type] += weight
                
        for shot_type in avg_shot_types:
            avg_shot_types[shot_type] /= len(all_profiles)
            
        # Pacing guide
        median_shot_duration = np.median([p.avg_shot_duration for p in all_profiles])
        
        # Audio guide
        median_dynamic_range = np.median([p.dynamic_range for p in all_profiles])
        
        style_guide = {
            'visual': {
                'brightness': {
                    'target': median_brightness,
                    'range': (median_brightness * 0.8, median_brightness * 1.2)
                },
                'contrast': {
                    'target': median_contrast,
                    'range': (median_contrast * 0.85, median_contrast * 1.15)
                },
                'saturation': {
                    'target': median_saturation,
                    'range': (median_saturation * 0.85, median_saturation * 1.15)
                },
                'color_palette': self._extract_common_palette(all_colors)
            },
            'composition': {
                'shot_distribution': dict(avg_shot_types),
                'aspect_ratio': '16:9',  # Most common
                'text_safe_areas': {
                    'top': '10%',
                    'bottom': '10%',
                    'sides': '5%'
                }
            },
            'editing': {
                'avg_shot_duration': median_shot_duration,
                'shot_duration_range': (median_shot_duration * 0.5, median_shot_duration * 1.5),
                'preferred_transitions': ['cut', 'fade'],
                'pacing': 'medium'
            },
            'audio': {
                'dynamic_range': median_dynamic_range,
                'target_loudness': -16,  # LUFS for streaming
                'frequency_balance': 'balanced'
            }
        }
        
        return style_guide
        
    def _extract_common_palette(
        self,
        colors: List[Tuple[int, int, int]],
        n_colors: int = 5
    ) -> List[Dict[str, Any]]:
        """Extract common color palette using clustering"""
        if not colors:
            return []
            
        # Convert to numpy array
        color_array = np.array(colors)
        
        # Use k-means to find common colors
        from sklearn.cluster import KMeans
        
        n_clusters = min(n_colors, len(colors))
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        kmeans.fit(color_array)
        
        palette = []
        for center in kmeans.cluster_centers_:
            rgb = tuple(int(c) for c in center)
            hsv = colorsys.rgb_to_hsv(rgb[0]/255, rgb[1]/255, rgb[2]/255)
            
            palette.append({
                'rgb': rgb,
                'hex': '#{:02x}{:02x}{:02x}'.format(*rgb),
                'hsv': {
                    'h': int(hsv[0] * 360),
                    's': int(hsv[1] * 100),
                    'v': int(hsv[2] * 100)
                }
            })
            
        return palette
        
    def apply_style_corrections(
        self,
        video_path: str,
        target_profile: StyleProfile,
        correction_strength: float = 0.7
    ) -> Dict[str, Any]:
        """Apply style corrections to match target profile"""
        # This would implement actual video processing
        # For now, return correction parameters
        
        current_profile = self.style_profiles.get(video_path)
        if not current_profile:
            return {}
            
        corrections = {
            'color_correction': {
                'brightness_adjustment': (
                    target_profile.brightness_mean - current_profile.brightness_mean
                ) * correction_strength,
                'contrast_adjustment': (
                    target_profile.contrast_level - current_profile.contrast_level
                ) * correction_strength,
                'saturation_adjustment': (
                    target_profile.saturation_mean - current_profile.saturation_mean
                ) * correction_strength
            },
            'temporal_correction': {
                'speed_adjustment': (
                    target_profile.avg_shot_duration / current_profile.avg_shot_duration
                ) if current_profile.avg_shot_duration > 0 else 1.0
            }
        }
        
        return corrections
        
    def export_style_preset(
        self,
        profile: StyleProfile,
        preset_name: str
    ) -> Dict[str, Any]:
        """Export style profile as reusable preset"""
        preset = {
            'name': preset_name,
            'created_at': datetime.now().isoformat(),
            'visual_settings': {
                'brightness': profile.brightness_mean,
                'contrast': profile.contrast_level,
                'saturation': profile.saturation_mean,
                'color_palette': [
                    {'rgb': color, 'hex': '#{:02x}{:02x}{:02x}'.format(*color)}
                    for color in profile.color_palette
                ]
            },
            'composition_settings': {
                'shot_types': profile.shot_types,
                'camera_movement': profile.camera_movement,
                'aspect_ratio': profile.aspect_ratio
            },
            'editing_settings': {
                'avg_shot_duration': profile.avg_shot_duration,
                'transitions': profile.transition_types,
                'pacing': profile.pacing_rhythm
            },
            'audio_settings': {
                'dynamic_range': profile.dynamic_range,
                'dominant_frequencies': profile.dominant_frequencies
            }
        }
        
        return preset
        

from pathlib import Path