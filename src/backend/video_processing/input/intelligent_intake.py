"""
Intelligent Video Intake System with Pattern Analysis
Checkpoint 1.1 Implementation
"""

import os
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging
import numpy as np

from backend.video_processing.input.handler import VideoInputHandler, VideoMetadata
from backend.agents.ai_ml.features.visual_extractor import VisualFeatureExtractor
from backend.agents.ai_ml.features.audio_extractor import AudioFeatureExtractor
from backend.agents.ai_ml.features.temporal_extractor import TemporalFeatureExtractor
from backend.agents.ai_ml.features.engagement_predictor import EngagementPredictor
from backend.agents.ai_ml.patterns.pattern_recognizer import PatternRecognizer
from backend.agents.ai_ml.patterns.pattern_database import PatternDatabase
from backend.agents.ai_ml.patterns.success_analyzer import SuccessAnalyzer
from backend.video_processing.input.historical_matcher import HistoricalMatcher
from backend.video_processing.input.success_predictor import EnhancedSuccessPredictor
from backend.core.filesystem import SafePath
from backend.core.platform import Platform

logger = logging.getLogger(__name__)

@dataclass
class ContentAnalysis:
    """Content analysis results"""
    content_type: str  # gaming, tutorial, vlog, etc.
    primary_category: str
    secondary_categories: List[str] = field(default_factory=list)
    detected_patterns: List[str] = field(default_factory=list)
    confidence_scores: Dict[str, float] = field(default_factory=dict)
    
@dataclass
class SimilarityMatch:
    """Similar video match result"""
    video_id: str
    similarity_score: float
    performance_metrics: Dict[str, float]
    successful: bool
    matched_patterns: List[str]
    
@dataclass
class OptimizationSuggestion:
    """Optimization suggestion for video"""
    category: str  # encoding, content, timing, etc.
    suggestion: str
    impact_score: float  # 0-1 predicted impact
    confidence: float  # 0-1 confidence in suggestion
    reference_examples: List[str] = field(default_factory=list)
    
@dataclass
class IntakeAnalysis:
    """Complete intake analysis results"""
    video_metadata: VideoMetadata
    content_analysis: ContentAnalysis
    success_prediction: float  # 0-1 score
    similar_videos: List[SimilarityMatch]
    optimization_suggestions: List[OptimizationSuggestion]
    warnings: List[str] = field(default_factory=list)
    success_factors: List[str] = field(default_factory=list)
    processing_priority: int = 5  # 1-10, higher is more priority
    resource_allocation: Dict[str, Any] = field(default_factory=dict)

class IntelligentIntakeSystem:
    """Smart video input system with pattern analysis"""
    
    # Content type definitions
    CONTENT_TYPES = {
        'gaming': ['gameplay', 'walkthrough', 'lets_play', 'gaming_tutorial'],
        'tutorial': ['how_to', 'educational', 'diy', 'tech_tutorial'],
        'vlog': ['daily_vlog', 'travel', 'lifestyle', 'personal'],
        'entertainment': ['comedy', 'sketch', 'reaction', 'challenge'],
        'music': ['music_video', 'cover', 'original', 'lyric_video'],
        'news': ['news_report', 'documentary', 'interview', 'commentary'],
        'sports': ['highlights', 'analysis', 'live_sports', 'training'],
        'animation': ['2d_animation', '3d_animation', 'motion_graphics', 'animated_story']
    }
    
    def __init__(self, working_directory: str = None, defer_ml_init: bool = False):
        # Initialize base components
        self.video_handler = VideoInputHandler(working_directory)
        self.platform = Platform()
        self.safe_path = SafePath()
        
        # Deferred initialization flag
        self._defer_ml_init = defer_ml_init
        self._ml_initialized = False
        
        if not defer_ml_init:
            self._initialize_ml_components()
        else:
            # Initialize with None placeholders to avoid AttributeError
            self.visual_extractor = None
            self.audio_extractor = None
            self.temporal_extractor = None
            self.engagement_predictor = None
            self.pattern_recognizer = None
            self.pattern_database = None
            self.success_analyzer = None
            self.historical_matcher = None
            self.success_predictor = None
            logger.info("IntelligentIntakeSystem initialized with deferred ML component loading")
        
        # Initialize caches
        self._content_type_cache = {}
        self._pattern_cache = {}
        self._similarity_cache = {}
    
    def _initialize_ml_components(self):
        """Initialize ML components (can be called later if deferred)"""
        logger.info("Initializing ML components for IntelligentIntakeSystem...")
        
        # Initialize ML components
        self.visual_extractor = VisualFeatureExtractor()
        self.audio_extractor = AudioFeatureExtractor()
        self.temporal_extractor = TemporalFeatureExtractor()
        self.engagement_predictor = EngagementPredictor()
        self.pattern_recognizer = PatternRecognizer()
        self.pattern_database = PatternDatabase()
        self.success_analyzer = SuccessAnalyzer()
        
        # Initialize enhanced components
        self.historical_matcher = HistoricalMatcher()
        self.success_predictor = EnhancedSuccessPredictor()
        
        self._ml_initialized = True
        logger.info("ML components initialized successfully for IntelligentIntakeSystem")
    
    def ensure_ml_initialized(self):
        """Ensure ML components are initialized before use"""
        if self._defer_ml_init and not self._ml_initialized:
            self._initialize_ml_components()
        
    async def analyze_video_intake(self, file_path: Union[str, Path]) -> Optional[IntakeAnalysis]:
        """Perform complete intelligent analysis on video intake"""
        # Ensure ML components are initialized
        self.ensure_ml_initialized()
        
        path = self.safe_path.validate(file_path)
        
        # First validate the video
        validation = self.video_handler.validate_video(path)
        if not validation['valid']:
            logger.error(f"Video validation failed: {validation['errors']}")
            return None
            
        # Extract basic metadata
        metadata = self.video_handler.extract_metadata(path)
        if not metadata:
            logger.error(f"Could not extract metadata from {path}")
            return None
            
        try:
            # Perform content analysis
            content_analysis = await self._analyze_content_type(path, metadata)
            
            # Find similar videos
            similar_videos = await self._find_similar_videos(path, metadata, content_analysis)
            
            # Predict success
            success_prediction = await self._predict_success(path, metadata, content_analysis, similar_videos)
            
            # Generate optimization suggestions
            suggestions = await self._generate_optimization_suggestions(
                metadata, content_analysis, similar_videos, success_prediction
            )
            
            # Extract warnings and success factors
            warnings = self._generate_warnings(metadata, similar_videos, success_prediction)
            success_factors = self._identify_success_factors(metadata, content_analysis, similar_videos)
            
            # Calculate processing priority
            processing_priority = self._calculate_priority(metadata, success_prediction, content_analysis)
            
            # Determine resource allocation
            resource_allocation = self._determine_resource_allocation(metadata, content_analysis)
            
            # Create complete analysis
            analysis = IntakeAnalysis(
                video_metadata=metadata,
                content_analysis=content_analysis,
                success_prediction=success_prediction,
                similar_videos=similar_videos,
                optimization_suggestions=suggestions,
                warnings=warnings,
                success_factors=success_factors,
                processing_priority=processing_priority,
                resource_allocation=resource_allocation
            )
            
            # Cache the analysis
            await self._cache_analysis(path, analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error during intelligent intake analysis: {e}")
            return None
            
    async def _analyze_content_type(self, path: Path, metadata: VideoMetadata) -> ContentAnalysis:
        """Analyze and detect content type using ML"""
        # Check if ML components are available
        if not self.visual_extractor or not self.audio_extractor or not self.pattern_recognizer:
            logger.debug("ML components not available, using basic content type detection")
            return ContentAnalysis(
                content_type='unknown',
                primary_category='unknown',
                secondary_categories=[],
                detected_patterns=[],
                confidence_scores={'unknown': 0.5}
            )
        
        # Extract initial features for content detection
        visual_features = await self.visual_extractor.extract_sample_features(str(path))
        audio_features = await self.audio_extractor.extract_sample_features(str(path))
        
        # Combine features for content type detection
        combined_features = np.concatenate([visual_features, audio_features])
        
        # Detect content type patterns
        detected_patterns = await self.pattern_recognizer.recognize_content_patterns(combined_features)
        
        # Calculate confidence scores for each content type
        confidence_scores = {}
        for content_type, subtypes in self.CONTENT_TYPES.items():
            score = self._calculate_content_type_confidence(
                detected_patterns, content_type, subtypes
            )
            confidence_scores[content_type] = score
            
        # Determine primary and secondary categories
        sorted_types = sorted(confidence_scores.items(), key=lambda x: x[1], reverse=True)
        primary_category = sorted_types[0][0] if sorted_types else 'unknown'
        secondary_categories = [t[0] for t in sorted_types[1:3] if t[1] > 0.3]
        
        return ContentAnalysis(
            content_type=primary_category,
            primary_category=primary_category,
            secondary_categories=secondary_categories,
            detected_patterns=[p['pattern_name'] for p in detected_patterns],
            confidence_scores=confidence_scores
        )
        
    async def _find_similar_videos(self, path: Path, metadata: VideoMetadata, 
                                   content_analysis: ContentAnalysis) -> List[SimilarityMatch]:
        """Find similar videos using historical matcher"""
        # Check if historical matcher is available
        if not self.historical_matcher:
            logger.debug("Historical matcher not available, returning empty similarity matches")
            return []
        
        # Extract feature vector for similarity matching
        feature_vector = await self._extract_intake_features(path, metadata)
        
        # Use historical matcher for comprehensive matching
        historical_matches = await self.historical_matcher.find_historical_matches(
            feature_vector,
            content_analysis.content_type,
            metadata.__dict__,
            limit=20
        )
        
        # Convert to SimilarityMatch format
        matches = []
        for hist_match in historical_matches:
            match = SimilarityMatch(
                video_id=hist_match.video.video_id,
                similarity_score=hist_match.similarity_score,
                performance_metrics=hist_match.video.performance_metrics,
                successful=hist_match.video.performance_metrics.get('success_score', 0) > 0.7,
                matched_patterns=hist_match.matching_patterns
            )
            matches.append(match)
            
        return matches
        
    async def _predict_success(self, path: Path, metadata: VideoMetadata,
                              content_analysis: ContentAnalysis, 
                              similar_videos: List[SimilarityMatch]) -> float:
        """Predict success score using enhanced predictor"""
        # Check if success predictor is available
        if not self.success_predictor:
            logger.debug("Success predictor not available, using fallback prediction")
            # Fallback prediction based on basic metrics
            duration_score = 0.8 if 15 <= metadata.duration <= 180 else 0.5
            resolution_score = 0.9 if metadata.resolution[1] >= 720 else 0.6
            similarity_score = np.mean([m.similarity_score for m in similar_videos]) if similar_videos else 0.5
            return (duration_score + resolution_score + similarity_score) / 3
        
        # Extract comprehensive features
        features = await self._extract_comprehensive_features(path, metadata)
        
        # Convert similar videos back to historical matches for predictor
        historical_matches = []
        if similar_videos and self.historical_matcher:
            historical_matches = await self.historical_matcher.find_historical_matches(
                features,
                content_analysis.content_type,
                metadata.__dict__,
                limit=10
            )
        
        # Use enhanced success predictor
        prediction_result = await self.success_predictor.predict_success(
            features,
            content_analysis.__dict__,
            metadata.__dict__,
            historical_matches
        )
        
        # Store detailed prediction for later use
        self._last_prediction_details = prediction_result
        
        return prediction_result.overall_score
        
    async def _generate_optimization_suggestions(self, metadata: VideoMetadata,
                                               content_analysis: ContentAnalysis,
                                               similar_videos: List[SimilarityMatch],
                                               success_prediction: float) -> List[OptimizationSuggestion]:
        """Generate optimization suggestions based on analysis"""
        suggestions = []
        
        # Duration optimization
        if metadata.duration > 600:  # > 10 minutes
            optimal_duration = await self._get_optimal_duration(content_analysis.content_type)
            suggestions.append(OptimizationSuggestion(
                category='duration',
                suggestion=f"Consider creating shorter clips. Optimal duration for {content_analysis.content_type} is {optimal_duration}s",
                impact_score=0.7,
                confidence=0.8,
                reference_examples=[v.video_id for v in similar_videos[:3] if v.successful]
            ))
            
        # Resolution optimization
        if metadata.resolution[1] < 1080:
            suggestions.append(OptimizationSuggestion(
                category='quality',
                suggestion="Consider uploading in 1080p or higher for better engagement",
                impact_score=0.5,
                confidence=0.9
            ))
            
        # Content-specific suggestions
        content_suggestions = await self._get_content_specific_suggestions(
            content_analysis, similar_videos, success_prediction
        )
        suggestions.extend(content_suggestions)
        
        # Pattern-based suggestions
        if similar_videos:
            pattern_suggestions = self._generate_pattern_suggestions(similar_videos)
            suggestions.extend(pattern_suggestions)
            
        return sorted(suggestions, key=lambda x: x.impact_score, reverse=True)
        
    def _generate_warnings(self, metadata: VideoMetadata, 
                          similar_videos: List[SimilarityMatch],
                          success_prediction: float) -> List[str]:
        """Generate warnings for potential issues"""
        warnings = []
        
        # Low success prediction warning
        if success_prediction < 0.3:
            warnings.append("Low success prediction - consider reviewing optimization suggestions")
            
        # Similar videos performed poorly
        if similar_videos:
            poor_performers = [v for v in similar_videos[:5] if not v.successful]
            if len(poor_performers) > 3:
                warnings.append("Similar videos have historically performed poorly")
                
        # Technical warnings
        if metadata.fps < 24:
            warnings.append("Low frame rate may impact viewer experience")
            
        if metadata.bitrate < 1000000:  # < 1 Mbps
            warnings.append("Low bitrate may result in poor quality")
            
        return warnings
        
    def _identify_success_factors(self, metadata: VideoMetadata,
                                 content_analysis: ContentAnalysis,
                                 similar_videos: List[SimilarityMatch]) -> List[str]:
        """Identify positive success factors"""
        factors = []
        
        # High-performing content type
        if content_analysis.content_type in ['tutorial', 'gaming', 'entertainment']:
            factors.append(f"Strong content category: {content_analysis.content_type}")
            
        # Good technical quality
        if metadata.resolution[1] >= 1080 and metadata.fps >= 30:
            factors.append("High quality video format")
            
        # Successful similar videos
        if similar_videos:
            successful_similar = [v for v in similar_videos[:5] if v.successful]
            if len(successful_similar) >= 3:
                factors.append("Similar videos have performed well")
                
        # Optimal duration
        if 60 <= metadata.duration <= 300:  # 1-5 minutes
            factors.append("Optimal video duration for engagement")
            
        return factors
        
    def _calculate_priority(self, metadata: VideoMetadata, 
                           success_prediction: float,
                           content_analysis: ContentAnalysis) -> int:
        """Calculate processing priority (1-10)"""
        base_priority = 5
        
        # Adjust based on success prediction
        priority_modifier = int((success_prediction - 0.5) * 4)
        
        # Boost for certain content types
        if content_analysis.content_type in ['tutorial', 'news']:
            priority_modifier += 1
            
        # Adjust for video length (shorter videos process faster)
        if metadata.duration < 300:  # < 5 minutes
            priority_modifier += 1
            
        return max(1, min(10, base_priority + priority_modifier))
        
    def _determine_resource_allocation(self, metadata: VideoMetadata,
                                     content_analysis: ContentAnalysis) -> Dict[str, Any]:
        """Determine optimal resource allocation"""
        allocation = {
            'gpu_required': True,
            'cpu_cores': 4,
            'memory_gb': 8,
            'processing_profile': 'standard'
        }
        
        # High resolution videos need more resources
        if metadata.resolution[1] >= 2160:  # 4K
            allocation['gpu_required'] = True
            allocation['memory_gb'] = 16
            allocation['processing_profile'] = 'high_quality'
            
        # Long videos need more memory
        if metadata.duration > 1800:  # > 30 minutes
            allocation['memory_gb'] = max(16, allocation['memory_gb'])
            
        # Gaming content benefits from GPU
        if content_analysis.content_type == 'gaming':
            allocation['gpu_required'] = True
            allocation['processing_profile'] = 'gaming_optimized'
            
        return allocation
        
    async def batch_analyze(self, file_paths: List[Union[str, Path]], 
                          batch_optimization: bool = True) -> Dict[str, Any]:
        """Analyze multiple videos with pattern sharing and batch optimization"""
        
        batch_start_time = datetime.now()
        analyses = []
        failed_paths = []
        
        # First pass - quick feature extraction and categorization
        batch_features = []
        metadata_list = []
        
        for path in file_paths:
            try:
                path = self.safe_path.validate(path)
                metadata = self.video_handler.extract_metadata(path)
                if metadata:
                    features = await self._extract_batch_features(path)
                    if features is not None:
                        batch_features.append({
                            'path': path,
                            'features': features,
                            'metadata': metadata
                        })
                        metadata_list.append(metadata)
                else:
                    failed_paths.append(str(path))
            except Exception as e:
                logger.error(f"Failed to extract features from {path}: {e}")
                failed_paths.append(str(path))
                
        if not batch_features:
            return {
                'success': False,
                'message': 'No valid videos found in batch',
                'failed_paths': failed_paths
            }
            
        # Find common patterns across batch
        common_patterns = await self._analyze_batch_patterns(
            [bf['features'] for bf in batch_features]
        )
        
        # Group videos by content type for optimized processing
        content_groups = await self._group_by_content_type(batch_features)
        
        # Find series or related content
        series_detection = self._detect_video_series(metadata_list, file_paths)
        
        # Analyze each video with batch context
        for i, batch_item in enumerate(batch_features):
            try:
                # Get content group for this video
                content_group = self._find_content_group(batch_item, content_groups)
                
                # Perform full analysis with batch context
                analysis = await self._analyze_with_batch_context(
                    batch_item['path'],
                    batch_item['metadata'],
                    batch_item['features'],
                    common_patterns,
                    content_group,
                    series_detection
                )
                
                if analysis:
                    analyses.append(analysis)
                else:
                    failed_paths.append(str(batch_item['path']))
                    
            except Exception as e:
                logger.error(f"Failed to analyze {batch_item['path']}: {e}")
                failed_paths.append(str(batch_item['path']))
                
        # Generate batch-wide insights
        batch_insights = self._generate_batch_insights(
            analyses, common_patterns, content_groups, series_detection
        )
        
        # Optimize processing order
        if batch_optimization:
            processing_order = self._optimize_processing_order(analyses)
        else:
            processing_order = list(range(len(analyses)))
            
        processing_time = (datetime.now() - batch_start_time).total_seconds()
        
        return {
            'success': True,
            'total_videos': len(file_paths),
            'analyzed': len(analyses),
            'failed': len(failed_paths),
            'analyses': analyses,
            'failed_paths': failed_paths,
            'common_patterns': common_patterns,
            'content_groups': content_groups,
            'series_detection': series_detection,
            'batch_insights': batch_insights,
            'processing_order': processing_order,
            'processing_time': processing_time
        }
        
    # Helper methods
    
    def _calculate_content_type_confidence(self, patterns: List[Dict], 
                                         content_type: str, 
                                         subtypes: List[str]) -> float:
        """Calculate confidence score for content type"""
        relevant_patterns = [p for p in patterns 
                           if any(subtype in p.get('pattern_name', '').lower() 
                                 for subtype in subtypes)]
        
        if not patterns:
            return 0.0
            
        return len(relevant_patterns) / len(patterns)
        
    async def _extract_intake_features(self, path: Path, metadata: VideoMetadata) -> np.ndarray:
        """Extract basic features for intake analysis"""
        # Quick feature extraction for intake
        duration_feature = np.log1p(metadata.duration)
        resolution_feature = metadata.resolution[1] / 2160.0  # Normalize by 4K
        fps_feature = metadata.fps / 60.0
        
        basic_features = np.array([duration_feature, resolution_feature, fps_feature])
        
        # Add quick visual sample if extractor is available
        if self.visual_extractor:
            visual_sample = await self.visual_extractor.extract_keyframe_features(str(path), max_frames=5)
        else:
            # Fallback to basic visual features
            visual_sample = np.zeros(128)  # Default feature size
        
        return np.concatenate([basic_features, visual_sample])
        
    async def _extract_comprehensive_features(self, path: Path, metadata: VideoMetadata) -> np.ndarray:
        """Extract comprehensive features for prediction"""
        # Get all feature types (with fallbacks if extractors not available)
        if self.visual_extractor:
            visual_features = await self.visual_extractor.extract_features(str(path))
        else:
            visual_features = np.zeros(256)  # Default visual feature size
            
        if self.audio_extractor:
            audio_features = await self.audio_extractor.extract_features(str(path))
        else:
            audio_features = np.zeros(128)  # Default audio feature size
            
        if self.temporal_extractor:
            temporal_features = await self.temporal_extractor.extract_features(str(path))
        else:
            temporal_features = np.zeros(64)  # Default temporal feature size
        
        # Combine all features
        return np.concatenate([visual_features, audio_features, temporal_features])
        
    async def _get_content_type_modifier(self, content_type: str) -> float:
        """Get success modifier based on content type performance"""
        # This would query historical performance by content type
        modifiers = {
            'tutorial': 1.1,
            'gaming': 1.05,
            'entertainment': 1.0,
            'vlog': 0.95,
            'music': 0.9,
            'unknown': 0.8
        }
        return modifiers.get(content_type, 1.0)
        
    async def _get_optimal_duration(self, content_type: str) -> int:
        """Get optimal duration for content type in seconds"""
        optimal_durations = {
            'tutorial': 480,  # 8 minutes
            'gaming': 900,   # 15 minutes
            'entertainment': 180,  # 3 minutes
            'vlog': 600,     # 10 minutes
            'music': 210,    # 3.5 minutes
            'news': 300      # 5 minutes
        }
        return optimal_durations.get(content_type, 300)
        
    async def _get_content_specific_suggestions(self, content_analysis: ContentAnalysis,
                                              similar_videos: List[SimilarityMatch],
                                              success_prediction: float) -> List[OptimizationSuggestion]:
        """Generate content-specific optimization suggestions"""
        suggestions = []
        
        if content_analysis.content_type == 'tutorial':
            suggestions.append(OptimizationSuggestion(
                category='content',
                suggestion="Ensure clear chapter markers and step-by-step progression",
                impact_score=0.6,
                confidence=0.85
            ))
            
        elif content_analysis.content_type == 'gaming':
            suggestions.append(OptimizationSuggestion(
                category='content',
                suggestion="Focus on highlight moments and action sequences",
                impact_score=0.7,
                confidence=0.8
            ))
            
        return suggestions
        
    def _generate_pattern_suggestions(self, similar_videos: List[SimilarityMatch]) -> List[OptimizationSuggestion]:
        """Generate suggestions based on successful patterns"""
        suggestions = []
        
        # Find common patterns in successful videos
        successful_videos = [v for v in similar_videos if v.successful]
        if successful_videos:
            common_patterns = self._find_common_patterns(successful_videos)
            
            for pattern in common_patterns[:3]:  # Top 3 patterns
                suggestions.append(OptimizationSuggestion(
                    category='pattern',
                    suggestion=f"Apply successful pattern: {pattern}",
                    impact_score=0.65,
                    confidence=0.75,
                    reference_examples=[v.video_id for v in successful_videos[:2]]
                ))
                
        return suggestions
        
    def _find_common_patterns(self, videos: List[SimilarityMatch]) -> List[str]:
        """Find common patterns across successful videos"""
        all_patterns = []
        for video in videos:
            all_patterns.extend(video.matched_patterns)
            
        # Count pattern occurrences
        pattern_counts = {}
        for pattern in all_patterns:
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
            
        # Sort by frequency
        sorted_patterns = sorted(pattern_counts.items(), key=lambda x: x[1], reverse=True)
        
        return [pattern for pattern, count in sorted_patterns if count >= len(videos) * 0.5]
        
    async def _extract_batch_features(self, path: Union[str, Path]) -> Optional[np.ndarray]:
        """Extract features for batch processing"""
        try:
            path = self.safe_path.validate(path)
            metadata = self.video_handler.extract_metadata(path)
            if metadata:
                return await self._extract_intake_features(path, metadata)
        except Exception as e:
            logger.error(f"Error extracting batch features: {e}")
            
        return None
        
    def _enhance_with_batch_patterns(self, analysis: IntakeAnalysis, 
                                   batch_patterns: List[Dict], 
                                   index: int) -> IntakeAnalysis:
        """Enhance analysis with patterns found across batch"""
        # Add batch-specific suggestions
        if batch_patterns:
            batch_suggestion = OptimizationSuggestion(
                category='batch',
                suggestion="Consider applying consistent style across this batch",
                impact_score=0.5,
                confidence=0.7
            )
            analysis.optimization_suggestions.append(batch_suggestion)
            
        return analysis
        
    async def _cache_analysis(self, path: Path, analysis: IntakeAnalysis):
        """Cache analysis results for quick retrieval"""
        cache_key = f"{path.stem}_{analysis.video_metadata.checksum}"
        self._content_type_cache[cache_key] = analysis.content_analysis
        self._similarity_cache[cache_key] = analysis.similar_videos
        
    async def _analyze_batch_patterns(self, feature_list: List[np.ndarray]) -> List[str]:
        """Analyze patterns across batch of videos"""
        if not feature_list:
            return []
        
        # Check if pattern recognizer is available
        if not self.pattern_recognizer:
            logger.debug("Pattern recognizer not available for batch pattern analysis")
            return []
            
        # Stack features for batch analysis
        feature_matrix = np.vstack(feature_list)
        
        # Find common patterns using pattern recognizer
        batch_patterns = await self.pattern_recognizer.find_common_patterns(feature_matrix)
        
        # Extract pattern names
        pattern_names = [p['pattern_name'] for p in batch_patterns if p['frequency'] > 0.5]
        
        return pattern_names
        
    async def _group_by_content_type(self, batch_features: List[Dict]) -> Dict[str, List[int]]:
        """Group videos by detected content type"""
        content_groups = {}
        
        for i, item in enumerate(batch_features):
            # Quick content type detection
            quick_analysis = await self._quick_content_detection(item['features'])
            content_type = quick_analysis.get('content_type', 'unknown')
            
            if content_type not in content_groups:
                content_groups[content_type] = []
            content_groups[content_type].append(i)
            
        return content_groups
        
    def _detect_video_series(self, metadata_list: List[VideoMetadata], 
                           file_paths: List[Union[str, Path]]) -> Dict[str, Any]:
        """Detect if videos are part of a series"""
        series_info = {
            'is_series': False,
            'series_name': None,
            'episode_order': [],
            'common_prefix': None
        }
        
        if len(metadata_list) < 2:
            return series_info
            
        # Check for common naming patterns
        file_names = [Path(p).stem for p in file_paths]
        
        # Find common prefix
        common_prefix = os.path.commonprefix(file_names)
        if len(common_prefix) > 3:  # Meaningful prefix
            series_info['common_prefix'] = common_prefix
            
            # Check for episode numbers
            import re
            episode_pattern = re.compile(r'(\d+)')
            episodes = []
            
            for i, name in enumerate(file_names):
                matches = episode_pattern.findall(name)
                if matches:
                    episodes.append((i, int(matches[-1])))  # Use last number as episode
                    
            if len(episodes) >= len(file_names) * 0.7:  # 70% have numbers
                series_info['is_series'] = True
                series_info['series_name'] = common_prefix.strip('_- ')
                series_info['episode_order'] = [e[0] for e in sorted(episodes, key=lambda x: x[1])]
                
        # Check for similar durations (typical of series)
        durations = [m.duration for m in metadata_list]
        if durations:
            avg_duration = np.mean(durations)
            duration_variance = np.std(durations) / avg_duration
            
            if duration_variance < 0.2:  # Low variance suggests series
                series_info['is_series'] = True
                
        return series_info
        
    def _find_content_group(self, batch_item: Dict, content_groups: Dict[str, List[int]]) -> Optional[str]:
        """Find which content group a video belongs to"""
        # This would be determined during grouping, storing for lookup
        for content_type, indices in content_groups.items():
            # Check if this item's index is in the group
            # (Would need to track index during batch processing)
            return content_type
        return None
        
    async def _analyze_with_batch_context(
        self,
        path: Path,
        metadata: VideoMetadata,
        features: np.ndarray,
        common_patterns: List[str],
        content_group: Optional[str],
        series_info: Dict[str, Any]
    ) -> Optional[IntakeAnalysis]:
        """Analyze video with batch context information"""
        
        # Perform standard analysis
        analysis = await self.analyze_video_intake(path)
        if not analysis:
            return None
            
        # Enhance with batch context
        
        # Add common patterns to optimization suggestions
        if common_patterns:
            batch_suggestion = OptimizationSuggestion(
                category='batch',
                suggestion=f"Apply common batch patterns: {', '.join(common_patterns[:3])}",
                impact_score=0.6,
                confidence=0.8
            )
            analysis.optimization_suggestions.insert(0, batch_suggestion)
            
        # Adjust priority if part of series
        if series_info['is_series']:
            analysis.processing_priority += 1  # Boost priority for series
            analysis.success_factors.append(f"Part of series: {series_info['series_name']}")
            
        # Add content group insights
        if content_group:
            analysis.success_factors.append(f"Batch contains similar {content_group} content")
            
        return analysis
        
    def _generate_batch_insights(
        self,
        analyses: List[IntakeAnalysis],
        common_patterns: List[str],
        content_groups: Dict[str, List[int]],
        series_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights across the entire batch"""
        
        insights = {
            'batch_summary': {},
            'recommendations': [],
            'processing_strategy': {}
        }
        
        # Summarize content types
        content_distribution = {}
        for analysis in analyses:
            ct = analysis.content_analysis.content_type
            content_distribution[ct] = content_distribution.get(ct, 0) + 1
            
        insights['batch_summary']['content_distribution'] = content_distribution
        insights['batch_summary']['total_duration'] = sum(a.video_metadata.duration for a in analyses)
        insights['batch_summary']['avg_success_prediction'] = np.mean([a.success_prediction for a in analyses])
        
        # Series recommendations
        if series_info['is_series']:
            insights['recommendations'].append({
                'type': 'series_optimization',
                'message': f"Process as series '{series_info['series_name']}' for consistency",
                'impact': 'high'
            })
            
        # Batch processing recommendations
        if len(content_groups) == 1:
            insights['recommendations'].append({
                'type': 'uniform_processing',
                'message': 'All videos are similar type - use same processing profile',
                'impact': 'medium'
            })
            
        # Processing strategy
        if insights['batch_summary']['total_duration'] > 3600:  # > 1 hour total
            insights['processing_strategy']['approach'] = 'distributed'
            insights['processing_strategy']['reason'] = 'Large total duration benefits from parallel processing'
        else:
            insights['processing_strategy']['approach'] = 'sequential'
            insights['processing_strategy']['reason'] = 'Small batch can be processed sequentially'
            
        return insights
        
    def _optimize_processing_order(self, analyses: List[IntakeAnalysis]) -> List[int]:
        """Optimize the order of processing for efficiency"""
        
        # Create processing items with index
        processing_items = []
        for i, analysis in enumerate(analyses):
            processing_items.append({
                'index': i,
                'priority': analysis.processing_priority,
                'duration': analysis.video_metadata.duration,
                'resolution': analysis.video_metadata.resolution[1],
                'success_prediction': analysis.success_prediction
            })
            
        # Sort by multiple criteria:
        # 1. Priority (descending)
        # 2. Success prediction (descending)
        # 3. Duration (ascending - process shorter videos first)
        sorted_items = sorted(
            processing_items,
            key=lambda x: (-x['priority'], -x['success_prediction'], x['duration'])
        )
        
        return [item['index'] for item in sorted_items]
        
    async def _quick_content_detection(self, features: np.ndarray) -> Dict[str, str]:
        """Quick content type detection from features"""
        # Simplified content detection for batch processing
        # Would use a lightweight model or heuristics
        
        # For now, use feature statistics
        feature_stats = {
            'mean': np.mean(features),
            'std': np.std(features),
            'max': np.max(features)
        }
        
        # Simple heuristic mapping
        if feature_stats['std'] > 0.5:
            return {'content_type': 'entertainment'}
        elif feature_stats['mean'] > 0.3:
            return {'content_type': 'tutorial'}
        else:
            return {'content_type': 'vlog'}
    
    async def analyze_video(self, file_path: Union[str, Path]) -> Optional[Dict[str, Any]]:
        """
        Wrapper method to match the interface expected by the orchestration engine.
        Returns a dictionary representation of the analysis results.
        """
        analysis = await self.analyze_video_intake(file_path)
        if not analysis:
            return None
            
        # Convert to dictionary format expected by orchestration engine
        return {
            'video_id': analysis.video_metadata.checksum[:12],
            'content_type': analysis.content_analysis.content_type,
            'success_prediction': analysis.success_prediction,
            'processing_priority': analysis.processing_priority,
            'warnings': analysis.warnings,
            'success_factors': analysis.success_factors,
            'optimization_suggestions': [
                {
                    'category': s.category,
                    'suggestion': s.suggestion,
                    'impact_score': s.impact_score,
                    'confidence': s.confidence
                }
                for s in analysis.optimization_suggestions
            ],
            'similar_videos': [
                {
                    'video_id': v.video_id,
                    'similarity_score': v.similarity_score,
                    'successful': v.successful
                }
                for v in analysis.similar_videos
            ],
            'resource_allocation': analysis.resource_allocation,
            'detected_patterns': analysis.content_analysis.detected_patterns,
            'confidence_scores': analysis.content_analysis.confidence_scores
        }
    
    async def quick_analyze(self, video_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Quick analysis for batch priority calculation.
        Returns basic metrics without full ML processing.
        """
        try:
            path = self.safe_path.validate(video_path)
            metadata = self.video_handler.extract_metadata(path)
            
            if not metadata:
                return {'success_score': 0.3}
            
            # Basic heuristic scoring
            duration_score = 0.8 if 15 <= metadata.duration <= 180 else 0.5
            resolution_score = 0.9 if metadata.resolution[1] >= 720 else 0.6
            fps_score = 0.8 if metadata.fps >= 24 else 0.5
            
            success_score = (duration_score + resolution_score + fps_score) / 3
            
            return {
                'success_score': success_score,
                'duration': metadata.duration,
                'resolution': metadata.resolution,
                'fps': metadata.fps,
                'content_type': 'unknown'
            }
            
        except Exception as e:
            logger.warning(f"Quick analysis failed for {video_path}: {e}")
            return {'success_score': 0.3}
    
    async def analyze_with_context(
        self, 
        video_path: Union[str, Path],
        features: Dict[str, Any],
        shared_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze video with shared context from batch processing.
        """
        # Ensure ML components are initialized
        self.ensure_ml_initialized()
        
        try:
            # Perform full analysis
            analysis = await self.analyze_video_intake(video_path)
            
            if not analysis:
                return {
                    'success_score': 0.4,
                    'patterns': [],
                    'shared_insights': []
                }
            
            # Apply shared context to enhance results
            enhanced_patterns = analysis.content_analysis.detected_patterns.copy()
            shared_insights = []
            
            if shared_context.get('patterns'):
                # Add patterns that were successful in other videos
                for pattern in shared_context['patterns']:
                    if pattern not in enhanced_patterns:
                        enhanced_patterns.append(pattern)
                        shared_insights.append(f"Applied pattern from batch: {pattern}")
            
            return {
                'success_score': analysis.success_prediction,
                'patterns': enhanced_patterns,
                'shared_insights': shared_insights,
                'content_type': analysis.content_analysis.content_type,
                'optimization_suggestions': [
                    {
                        'category': s.category,
                        'suggestion': s.suggestion,
                        'impact_score': s.impact_score
                    }
                    for s in analysis.optimization_suggestions
                ]
            }
            
        except Exception as e:
            logger.error(f"Context analysis failed for {video_path}: {e}")
            return {
                'success_score': 0.4,
                'patterns': [],
                'shared_insights': []
            }