"""
Pattern Extraction Pipeline
==========================

Integration module for extracting and storing patterns from video processing pipeline.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import cv2
import uuid
from pathlib import Path
from datetime import datetime
import logging
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from .enhanced_pattern_database import EnhancedPatternDatabase
from .visual_pattern_analyzer import VisualPatternAnalyzer
from .audio_pattern_analyzer import AudioPatternAnalyzer
from .pattern_performance_mapper import PatternPerformanceMapper
from .pattern_types import PatternCategory, PatternMetadata

logger = logging.getLogger(__name__)


class PatternExtractionPipeline:
    """Pipeline for extracting patterns from video content."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize pattern extraction pipeline.
        
        Args:
            db_path: Path to pattern database
        """
        # Initialize components
        self.pattern_db = EnhancedPatternDatabase(db_path)
        self.visual_analyzer = VisualPatternAnalyzer()
        self.audio_analyzer = AudioPatternAnalyzer()
        self.performance_mapper = PatternPerformanceMapper()
        
        # Processing configuration
        self.config = {
            'extract_visual': True,
            'extract_audio': True,
            'extract_temporal': True,
            'extract_emotional': True,
            'extract_engagement': True,
            'min_confidence': 0.7,
            'max_patterns_per_video': 50,
            'enable_parallel_processing': True,
            'num_workers': 4
        }
        
        # Pattern cache for batch processing
        self.pattern_cache = []
        self.cache_size_limit = 100
        
        logger.info("Pattern extraction pipeline initialized")
    
    def extract_patterns_from_video(self,
                                  video_path: str,
                                  video_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Extract all patterns from a video file.
        
        Args:
            video_path: Path to video file
            video_metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing extracted patterns
        """
        logger.info(f"Extracting patterns from video: {video_path}")
        
        results = {
            'video_path': video_path,
            'timestamp': datetime.now().isoformat(),
            'patterns': {
                'visual': [],
                'audio': [],
                'temporal': [],
                'emotional': [],
                'engagement': []
            },
            'summary': {},
            'errors': []
        }
        
        try:
            # Load video
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            # Extract video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            
            # Extract frames for analysis
            frames = self._extract_key_frames(cap, fps, frame_count)
            cap.release()
            
            # Extract audio
            audio_data = self._extract_audio(video_path)
            
            # Parallel pattern extraction
            if self.config['enable_parallel_processing']:
                results = self._extract_patterns_parallel(
                    frames, audio_data, video_metadata, results
                )
            else:
                results = self._extract_patterns_sequential(
                    frames, audio_data, video_metadata, results
                )
            
            # Store patterns in database
            stored_patterns = self._store_patterns(results['patterns'], video_metadata)
            results['stored_pattern_ids'] = stored_patterns
            
            # Generate summary
            results['summary'] = self._generate_extraction_summary(results['patterns'])
            
        except Exception as e:
            logger.error(f"Error extracting patterns: {e}")
            results['errors'].append(str(e))
        
        return results
    
    def extract_patterns_from_clip(self,
                                 clip_data: Dict[str, Any],
                                 parent_video_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Extract patterns from a video clip.
        
        Args:
            clip_data: Clip data including frames and metadata
            parent_video_id: ID of parent video
            
        Returns:
            Extracted patterns
        """
        results = {
            'clip_id': clip_data.get('clip_id', str(uuid.uuid4())),
            'timestamp': datetime.now().isoformat(),
            'patterns': {
                'visual': [],
                'audio': [],
                'temporal': [],
                'emotional': [],
                'engagement': []
            }
        }
        
        # Extract visual patterns from clip frames
        if self.config['extract_visual'] and 'frames' in clip_data:
            visual_patterns = self.visual_analyzer.analyze(clip_data['frames'])
            results['patterns']['visual'] = self._filter_patterns(
                visual_patterns, PatternCategory.VISUAL
            )
        
        # Extract audio patterns if available
        if self.config['extract_audio'] and 'audio' in clip_data:
            audio_patterns = self.audio_analyzer.analyze(
                clip_data['audio'],
                clip_data.get('sample_rate', 22050)
            )
            results['patterns']['audio'] = self._filter_patterns(
                audio_patterns, PatternCategory.AUDIO
            )
        
        # Store patterns with clip association
        clip_metadata = {
            'clip_id': results['clip_id'],
            'parent_video_id': parent_video_id,
            'platform': clip_data.get('platform', 'unknown'),
            'duration': clip_data.get('duration', 0)
        }
        
        stored_patterns = self._store_patterns(results['patterns'], clip_metadata)
        results['stored_pattern_ids'] = stored_patterns
        
        return results
    
    def update_pattern_performance(self,
                                 pattern_id: str,
                                 performance_data: Dict[str, Any],
                                 platform: str) -> Dict[str, Any]:
        """
        Update pattern performance based on content performance.
        
        Args:
            pattern_id: Pattern identifier
            performance_data: Performance metrics
            platform: Platform where content was published
            
        Returns:
            Performance mapping results
        """
        # Map pattern to performance
        mapping_results = self.performance_mapper.map_pattern_to_performance(
            pattern_id=pattern_id,
            performance_metrics=performance_data,
            platform=platform,
            content_metadata={
                'timestamp': datetime.now().isoformat()
            }
        )
        
        # Update pattern in database
        self.pattern_db.update_pattern_performance(
            pattern_id=pattern_id,
            platform=platform,
            performance_metrics=performance_data
        )
        
        return mapping_results
    
    def batch_extract_patterns(self,
                             video_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract patterns from multiple videos in batch.
        
        Args:
            video_list: List of video information dictionaries
            
        Returns:
            List of extraction results
        """
        logger.info(f"Batch extracting patterns from {len(video_list)} videos")
        
        results = []
        
        with ThreadPoolExecutor(max_workers=self.config['num_workers']) as executor:
            future_to_video = {
                executor.submit(
                    self.extract_patterns_from_video,
                    video['path'],
                    video.get('metadata')
                ): video
                for video in video_list
            }
            
            for future in as_completed(future_to_video):
                video = future_to_video[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"Error processing video {video['path']}: {e}")
                    results.append({
                        'video_path': video['path'],
                        'error': str(e)
                    })
        
        # Flush pattern cache
        self._flush_pattern_cache()
        
        return results
    
    def get_recommended_patterns(self,
                               content_metadata: Dict[str, Any],
                               platform: str,
                               limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recommended patterns for content creation.
        
        Args:
            content_metadata: Metadata about the content to create
            platform: Target platform
            limit: Maximum number of recommendations
            
        Returns:
            List of recommended patterns
        """
        recommendations = []
        
        # Get trending patterns for platform
        trending = self.pattern_db.get_trending_patterns_by_category(
            platform=platform,
            limit=limit * 2  # Get more to filter
        )
        
        # Filter by content type if specified
        content_type = content_metadata.get('content_type')
        
        for category, patterns in trending.items():
            for pattern in patterns:
                # Check if pattern matches content type
                if content_type and content_type in pattern.get('content_types', []):
                    pattern['recommendation_score'] = pattern.get('trend_score', 0) * 1.2
                else:
                    pattern['recommendation_score'] = pattern.get('trend_score', 0)
                
                recommendations.append(pattern)
        
        # Sort by recommendation score
        recommendations.sort(key=lambda x: x['recommendation_score'], reverse=True)
        
        # Add insights
        for rec in recommendations[:limit]:
            rec['insights'] = self._generate_pattern_insights(rec, platform)
        
        return recommendations[:limit]
    
    def _extract_key_frames(self, cap: cv2.VideoCapture, fps: float, frame_count: int) -> List[np.ndarray]:
        """Extract key frames from video for analysis."""
        frames = []
        
        # Sample frames at regular intervals
        sample_interval = max(1, int(fps))  # Sample every second
        max_frames = min(60, frame_count // sample_interval)  # Max 60 frames
        
        for i in range(0, frame_count, sample_interval):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if ret:
                frames.append(frame)
                if len(frames) >= max_frames:
                    break
        
        return frames
    
    def _extract_audio(self, video_path: str) -> Optional[np.ndarray]:
        """Extract audio from video file."""
        try:
            import librosa
            audio, sr = librosa.load(video_path, sr=22050, mono=True)
            return audio
        except Exception as e:
            logger.warning(f"Could not extract audio: {e}")
            return None
    
    def _extract_patterns_parallel(self,
                                 frames: List[np.ndarray],
                                 audio_data: Optional[np.ndarray],
                                 video_metadata: Optional[Dict[str, Any]],
                                 results: Dict[str, Any]) -> Dict[str, Any]:
        """Extract patterns in parallel."""
        with ThreadPoolExecutor(max_workers=self.config['num_workers']) as executor:
            futures = []
            
            # Visual pattern extraction
            if self.config['extract_visual'] and frames:
                future = executor.submit(self.visual_analyzer.analyze, frames)
                futures.append(('visual', future))
            
            # Audio pattern extraction
            if self.config['extract_audio'] and audio_data is not None:
                future = executor.submit(self.audio_analyzer.analyze, audio_data)
                futures.append(('audio', future))
            
            # Collect results
            for pattern_type, future in futures:
                try:
                    patterns = future.result()
                    category = PatternCategory[pattern_type.upper()]
                    results['patterns'][pattern_type] = self._filter_patterns(patterns, category)
                except Exception as e:
                    logger.error(f"Error extracting {pattern_type} patterns: {e}")
                    results['errors'].append(f"{pattern_type}: {str(e)}")
        
        return results
    
    def _extract_patterns_sequential(self,
                                   frames: List[np.ndarray],
                                   audio_data: Optional[np.ndarray],
                                   video_metadata: Optional[Dict[str, Any]],
                                   results: Dict[str, Any]) -> Dict[str, Any]:
        """Extract patterns sequentially."""
        # Visual patterns
        if self.config['extract_visual'] and frames:
            try:
                visual_patterns = self.visual_analyzer.analyze(frames)
                results['patterns']['visual'] = self._filter_patterns(
                    visual_patterns, PatternCategory.VISUAL
                )
            except Exception as e:
                logger.error(f"Error extracting visual patterns: {e}")
                results['errors'].append(f"visual: {str(e)}")
        
        # Audio patterns
        if self.config['extract_audio'] and audio_data is not None:
            try:
                audio_patterns = self.audio_analyzer.analyze(audio_data)
                results['patterns']['audio'] = self._filter_patterns(
                    audio_patterns, PatternCategory.AUDIO
                )
            except Exception as e:
                logger.error(f"Error extracting audio patterns: {e}")
                results['errors'].append(f"audio: {str(e)}")
        
        return results
    
    def _filter_patterns(self,
                        patterns: Dict[str, Any],
                        category: PatternCategory) -> List[Dict[str, Any]]:
        """Filter patterns based on confidence and limits."""
        filtered = []
        
        # Get all pattern lists from the analyzer output
        pattern_lists = []
        for key, value in patterns.items():
            if isinstance(value, list) and key != 'summary':
                pattern_lists.extend(value)
        
        # Filter by confidence
        for pattern in pattern_lists:
            confidence = pattern.get('confidence', pattern.get('confidence_score', 1.0))
            if confidence >= self.config['min_confidence']:
                # Add category if not present
                pattern['category'] = category.value
                filtered.append(pattern)
        
        # Limit number of patterns
        if len(filtered) > self.config['max_patterns_per_video']:
            # Sort by confidence/importance and take top N
            filtered.sort(
                key=lambda x: x.get('confidence', x.get('confidence_score', 0)),
                reverse=True
            )
            filtered = filtered[:self.config['max_patterns_per_video']]
        
        return filtered
    
    def _store_patterns(self,
                       patterns: Dict[str, List[Dict[str, Any]]],
                       metadata: Optional[Dict[str, Any]] = None) -> List[str]:
        """Store patterns in database."""
        stored_ids = []
        
        for category_name, pattern_list in patterns.items():
            if not pattern_list:
                continue
            
            category = PatternCategory[category_name.upper()]
            
            for pattern_data in pattern_list:
                try:
                    # Generate pattern ID
                    pattern_id = f"{category.value}_{uuid.uuid4().hex[:8]}"
                    
                    # Create pattern metadata
                    if category == PatternCategory.VISUAL:
                        pattern_metadata = self.visual_analyzer.create_pattern_metadata(
                            pattern_data, pattern_id
                        )
                    elif category == PatternCategory.AUDIO:
                        pattern_metadata = self.audio_analyzer.create_pattern_metadata(
                            pattern_data, pattern_id
                        )
                    else:
                        # Generic pattern metadata creation
                        pattern_metadata = self._create_generic_pattern_metadata(
                            pattern_data, pattern_id, category
                        )
                    
                    # Extract or generate embedding
                    if 'embedding' in pattern_data:
                        embedding = np.array(pattern_data['embedding'])
                    else:
                        embedding = self._generate_pattern_embedding(pattern_data, category)
                    
                    # Store in database
                    success = self.pattern_db.add_pattern(pattern_metadata, embedding)
                    
                    if success:
                        stored_ids.append(pattern_id)
                        
                        # Add to cache for batch processing
                        self.pattern_cache.append({
                            'pattern_id': pattern_id,
                            'metadata': metadata
                        })
                        
                        # Flush cache if needed
                        if len(self.pattern_cache) >= self.cache_size_limit:
                            self._flush_pattern_cache()
                    
                except Exception as e:
                    logger.error(f"Error storing pattern: {e}")
        
        return stored_ids
    
    def _create_generic_pattern_metadata(self,
                                       pattern_data: Dict[str, Any],
                                       pattern_id: str,
                                       category: PatternCategory) -> PatternMetadata:
        """Create generic pattern metadata."""
        return PatternMetadata(
            pattern_id=pattern_id,
            category=category,
            subcategory=pattern_data.get('type', 'generic'),
            name=pattern_data.get('name', f"{category.value} Pattern"),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics={
                'success_score': pattern_data.get('success_score', 0.5),
                'engagement_score': pattern_data.get('engagement_score', 0.5),
                'viral_score': pattern_data.get('viral_score', 0.5)
            },
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.8)
        )
    
    def _generate_pattern_embedding(self,
                                  pattern_data: Dict[str, Any],
                                  category: PatternCategory) -> np.ndarray:
        """Generate embedding for pattern."""
        # Get dimension for category
        dimensions = PatternTypeRegistry.get_pattern_dimensions()
        dim = dimensions.get(category, 128)
        
        # For now, generate random embedding
        # In production, this would use the actual pattern features
        embedding = np.random.randn(dim).astype(np.float32)
        
        # Normalize
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm
        
        return embedding
    
    def _flush_pattern_cache(self):
        """Flush pattern cache for batch updates."""
        if not self.pattern_cache:
            return
        
        # Group by metadata for batch operations
        # This is where you could implement batch performance updates
        logger.info(f"Flushing pattern cache with {len(self.pattern_cache)} patterns")
        
        self.pattern_cache.clear()
    
    def _generate_extraction_summary(self, patterns: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Generate summary of extracted patterns."""
        summary = {
            'total_patterns': sum(len(p) for p in patterns.values()),
            'by_category': {},
            'top_patterns': []
        }
        
        # Count by category
        for category, pattern_list in patterns.items():
            if pattern_list:
                summary['by_category'][category] = {
                    'count': len(pattern_list),
                    'avg_confidence': np.mean([
                        p.get('confidence', p.get('confidence_score', 0))
                        for p in pattern_list
                    ])
                }
                
                # Add top pattern from each category
                top_pattern = max(
                    pattern_list,
                    key=lambda x: x.get('confidence', x.get('confidence_score', 0))
                )
                summary['top_patterns'].append({
                    'category': category,
                    'type': top_pattern.get('type', 'unknown'),
                    'confidence': top_pattern.get('confidence', top_pattern.get('confidence_score', 0))
                })
        
        return summary
    
    def _generate_pattern_insights(self,
                                 pattern: Dict[str, Any],
                                 platform: str) -> List[str]:
        """Generate insights for a pattern recommendation."""
        insights = []
        
        # Trend insights
        if pattern.get('trend_score', 0) > 0.8:
            insights.append("Currently trending with high velocity")
        
        # Platform insights
        if platform in pattern.get('platforms', []):
            insights.append(f"Optimized for {platform}")
        
        # Performance insights
        if pattern.get('avg_recent_performance', 0) > 0.7:
            insights.append("Strong recent performance")
        
        # Usage insights
        usage = pattern.get('recent_usage', 0)
        if usage > 100:
            insights.append(f"Used {usage} times in past week")
        
        return insights


# Integration helper for existing pipeline
def integrate_pattern_extraction(video_processor):
    """
    Integrate pattern extraction into existing video processor.
    
    Args:
        video_processor: Existing video processor instance
    """
    # Create pattern extraction pipeline
    pattern_pipeline = PatternExtractionPipeline()
    
    # Add pattern extraction to video processing hooks
    def extract_patterns_hook(video_data):
        """Hook to extract patterns during video processing."""
        try:
            results = pattern_pipeline.extract_patterns_from_video(
                video_path=video_data['path'],
                video_metadata=video_data.get('metadata')
            )
            video_data['extracted_patterns'] = results
        except Exception as e:
            logger.error(f"Pattern extraction failed: {e}")
    
    def extract_clip_patterns_hook(clip_data):
        """Hook to extract patterns from clips."""
        try:
            results = pattern_pipeline.extract_patterns_from_clip(
                clip_data=clip_data,
                parent_video_id=clip_data.get('video_id')
            )
            clip_data['extracted_patterns'] = results
        except Exception as e:
            logger.error(f"Clip pattern extraction failed: {e}")
    
    # Register hooks
    if hasattr(video_processor, 'register_hook'):
        video_processor.register_hook('post_process', extract_patterns_hook)
        video_processor.register_hook('clip_created', extract_clip_patterns_hook)
    
    return pattern_pipeline