"""
Series Detector - Identifies episodic content and video series
"""

import logging
import re
from typing import List, Dict, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
import difflib
from pathlib import Path
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)

@dataclass
class SeriesInfo:
    """Information about a detected series"""
    series_id: str
    series_name: str
    episodes: List[Tuple[str, int]]  # (video_path, episode_number)
    confidence: float
    series_type: str  # numbered, dated, titled, mixed
    common_prefix: str
    common_suffix: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    

class SeriesDetector:
    """
    Detects and groups episodic content or video series
    for optimized batch processing and style consistency
    """
    
    def __init__(
        self,
        min_series_size: int = 2,
        similarity_threshold: float = 0.8,
        enable_fuzzy_matching: bool = True
    ):
        self.min_series_size = min_series_size
        self.similarity_threshold = similarity_threshold
        self.enable_fuzzy_matching = enable_fuzzy_matching
        
        # Common episode patterns
        self.episode_patterns = [
            # Numbered episodes
            (r'[Ee]p(?:isode)?\s*(\d+)', 'numbered'),
            (r'[Pp]art\s*(\d+)', 'numbered'),
            (r'#(\d+)', 'numbered'),
            (r'(\d+)\s*of\s*\d+', 'numbered'),
            (r'[Vv]ideo\s*(\d+)', 'numbered'),
            # Dated episodes
            (r'(\d{4}[-_]\d{2}[-_]\d{2})', 'dated'),
            (r'(\d{2}[-_]\d{2}[-_]\d{4})', 'dated'),
            # Season/Episode format
            (r'[Ss](\d+)[Ee](\d+)', 'season_episode'),
            (r'(\d+)x(\d+)', 'season_episode'),
        ]
        
        # Common series indicators
        self.series_indicators = [
            'series', 'episode', 'part', 'chapter', 'season',
            'ep', 'pt', 'ch', 's', 'tutorial', 'lesson', 'day'
        ]
        
        logger.info("Initialized Series Detector")
        
    async def detect_series(
        self,
        video_paths: List[str]
    ) -> Dict[str, Any]:
        """
        Detect if videos belong to a series
        
        Args:
            video_paths: List of video file paths
            
        Returns:
            Dictionary with series detection results
        """
        if len(video_paths) < self.min_series_size:
            return {
                'is_series': False,
                'series_count': 0,
                'series_list': []
            }
            
        # Extract filenames for analysis
        filenames = [Path(path).stem for path in video_paths]
        
        # Try different detection methods
        series_results = []
        
        # Method 1: Pattern-based detection
        pattern_series = self._detect_by_patterns(video_paths, filenames)
        series_results.extend(pattern_series)
        
        # Method 2: Common prefix/suffix detection
        prefix_series = self._detect_by_common_parts(video_paths, filenames)
        series_results.extend(prefix_series)
        
        # Method 3: Similarity clustering
        if self.enable_fuzzy_matching:
            similarity_series = self._detect_by_similarity(video_paths, filenames)
            series_results.extend(similarity_series)
            
        # Merge and deduplicate results
        merged_series = self._merge_series_results(series_results)
        
        # Prepare output
        result = {
            'is_series': len(merged_series) > 0,
            'series_count': len(merged_series),
            'series_list': merged_series
        }
        
        # Add primary series info if detected
        if merged_series:
            primary_series = max(merged_series, key=lambda s: len(s.episodes))
            result.update({
                'series_id': primary_series.series_id,
                'series_name': primary_series.series_name,
                'total_episodes': len(primary_series.episodes),
                'series_type': primary_series.series_type,
                'confidence': primary_series.confidence
            })
            
        return result
        
    def _detect_by_patterns(
        self,
        video_paths: List[str],
        filenames: List[str]
    ) -> List[SeriesInfo]:
        """Detect series using regex patterns"""
        detected_series = []
        pattern_matches = defaultdict(list)
        
        # Check each filename against patterns
        for idx, (path, filename) in enumerate(zip(video_paths, filenames)):
            for pattern, pattern_type in self.episode_patterns:
                match = re.search(pattern, filename, re.IGNORECASE)
                if match:
                    # Extract base name without episode number
                    base_name = re.sub(pattern, '', filename).strip()
                    base_name = self._normalize_name(base_name)
                    
                    if pattern_type == 'season_episode':
                        season, episode = match.groups()
                        episode_num = int(season) * 100 + int(episode)
                    else:
                        episode_num = int(match.group(1))
                        
                    pattern_matches[(base_name, pattern_type)].append(
                        (path, episode_num, idx)
                    )
                    break
                    
        # Create series from matches
        for (base_name, pattern_type), episodes in pattern_matches.items():
            if len(episodes) >= self.min_series_size:
                # Sort by episode number
                episodes.sort(key=lambda x: x[1])
                
                series_info = SeriesInfo(
                    series_id=f"series_{hash(base_name) % 10000}",
                    series_name=self._clean_series_name(base_name),
                    episodes=[(ep[0], ep[1]) for ep in episodes],
                    confidence=0.9,
                    series_type=pattern_type,
                    common_prefix=base_name,
                    common_suffix="",
                    metadata={
                        'detection_method': 'pattern',
                        'pattern_type': pattern_type
                    }
                )
                
                detected_series.append(series_info)
                
        return detected_series
        
    def _detect_by_common_parts(
        self,
        video_paths: List[str],
        filenames: List[str]
    ) -> List[SeriesInfo]:
        """Detect series by common prefix/suffix"""
        detected_series = []
        
        if len(filenames) < self.min_series_size:
            return detected_series
            
        # Find longest common prefix
        common_prefix = self._find_common_prefix(filenames)
        
        # Find longest common suffix
        reversed_names = [name[::-1] for name in filenames]
        common_suffix_rev = self._find_common_prefix(reversed_names)
        common_suffix = common_suffix_rev[::-1] if common_suffix_rev else ""
        
        # Check if common parts are significant
        min_common_length = 5
        if len(common_prefix) >= min_common_length:
            # Extract varying parts (potential episode identifiers)
            episodes = []
            for idx, (path, filename) in enumerate(zip(video_paths, filenames)):
                # Remove common parts
                variable_part = filename
                if common_prefix:
                    variable_part = variable_part[len(common_prefix):]
                if common_suffix:
                    variable_part = variable_part[:-len(common_suffix)]
                    
                # Try to extract episode number
                episode_num = self._extract_episode_number(variable_part)
                if episode_num is None:
                    episode_num = idx + 1  # Use order as episode number
                    
                episodes.append((path, episode_num))
                
            # Sort by episode number
            episodes.sort(key=lambda x: x[1])
            
            # Check if this looks like a series
            if self._is_likely_series(filenames, common_prefix):
                series_info = SeriesInfo(
                    series_id=f"series_{hash(common_prefix) % 10000}",
                    series_name=self._clean_series_name(common_prefix),
                    episodes=episodes,
                    confidence=0.7,
                    series_type='titled',
                    common_prefix=common_prefix,
                    common_suffix=common_suffix,
                    metadata={
                        'detection_method': 'common_parts'
                    }
                )
                
                detected_series.append(series_info)
                
        return detected_series
        
    def _detect_by_similarity(
        self,
        video_paths: List[str],
        filenames: List[str]
    ) -> List[SeriesInfo]:
        """Detect series using fuzzy string matching"""
        detected_series = []
        
        # Group similar filenames
        groups = self._group_similar_names(filenames)
        
        for group_idx, group_indices in enumerate(groups):
            if len(group_indices) >= self.min_series_size:
                group_files = [(video_paths[i], filenames[i]) for i in group_indices]
                
                # Find common elements
                group_names = [f[1] for f in group_files]
                common_prefix = self._find_common_prefix(group_names)
                
                # Create episodes list
                episodes = []
                for idx, (path, filename) in enumerate(group_files):
                    episode_num = self._extract_episode_number(filename)
                    if episode_num is None:
                        episode_num = idx + 1
                    episodes.append((path, episode_num))
                    
                episodes.sort(key=lambda x: x[1])
                
                series_info = SeriesInfo(
                    series_id=f"series_fuzzy_{group_idx}",
                    series_name=self._clean_series_name(common_prefix or "Series"),
                    episodes=episodes,
                    confidence=0.6,
                    series_type='mixed',
                    common_prefix=common_prefix,
                    common_suffix="",
                    metadata={
                        'detection_method': 'similarity'
                    }
                )
                
                detected_series.append(series_info)
                
        return detected_series
        
    def _normalize_name(self, name: str) -> str:
        """Normalize filename for comparison"""
        # Remove common separators and clean up
        name = re.sub(r'[-_\s]+', ' ', name)
        name = re.sub(r'[^\w\s]', '', name)
        name = name.strip().lower()
        return name
        
    def _find_common_prefix(self, strings: List[str]) -> str:
        """Find longest common prefix among strings"""
        if not strings:
            return ""
            
        # Use first string as reference
        prefix = strings[0]
        
        for string in strings[1:]:
            # Reduce prefix until it matches
            while not string.startswith(prefix):
                prefix = prefix[:-1]
                if not prefix:
                    return ""
                    
        # Trim to word boundary if possible
        if ' ' in prefix:
            prefix = prefix[:prefix.rfind(' ') + 1]
        elif '_' in prefix:
            prefix = prefix[:prefix.rfind('_') + 1]
        elif '-' in prefix:
            prefix = prefix[:prefix.rfind('-') + 1]
            
        return prefix.strip()
        
    def _extract_episode_number(self, text: str) -> Optional[int]:
        """Extract episode number from text"""
        # Try various number patterns
        patterns = [
            r'(\d+)',  # Simple number
            r'[Ee]p?\s*(\d+)',  # Ep or Episode
            r'[Pp]art\s*(\d+)',  # Part
            r'#(\d+)',  # Hash number
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return int(match.group(1))
                except:
                    pass
                    
        return None
        
    def _is_likely_series(
        self,
        filenames: List[str],
        common_prefix: str
    ) -> bool:
        """Check if files are likely a series"""
        # Check for series indicators
        prefix_lower = common_prefix.lower()
        for indicator in self.series_indicators:
            if indicator in prefix_lower:
                return True
                
        # Check if files have sequential numbering
        numbers = []
        for filename in filenames:
            num = self._extract_episode_number(filename)
            if num is not None:
                numbers.append(num)
                
        if len(numbers) >= len(filenames) * 0.7:  # 70% have numbers
            # Check if numbers are roughly sequential
            numbers.sort()
            if numbers[-1] - numbers[0] < len(numbers) * 3:  # Allow some gaps
                return True
                
        return False
        
    def _clean_series_name(self, name: str) -> str:
        """Clean up series name for display"""
        # Remove extra whitespace
        name = ' '.join(name.split())
        
        # Remove trailing separators
        name = name.rstrip('_- ')
        
        # Capitalize properly
        words = name.split()
        cleaned_words = []
        
        for word in words:
            if word.lower() not in ['of', 'the', 'in', 'and', 'or']:
                word = word.capitalize()
            cleaned_words.append(word)
            
        return ' '.join(cleaned_words)
        
    def _group_similar_names(
        self,
        filenames: List[str]
    ) -> List[List[int]]:
        """Group similar filenames using fuzzy matching"""
        groups = []
        used_indices = set()
        
        for i, name1 in enumerate(filenames):
            if i in used_indices:
                continue
                
            group = [i]
            used_indices.add(i)
            
            for j, name2 in enumerate(filenames[i+1:], i+1):
                if j in used_indices:
                    continue
                    
                # Calculate similarity
                similarity = difflib.SequenceMatcher(
                    None,
                    self._normalize_name(name1),
                    self._normalize_name(name2)
                ).ratio()
                
                if similarity >= self.similarity_threshold:
                    group.append(j)
                    used_indices.add(j)
                    
            if len(group) >= self.min_series_size:
                groups.append(group)
                
        return groups
        
    def _merge_series_results(
        self,
        series_list: List[SeriesInfo]
    ) -> List[SeriesInfo]:
        """Merge overlapping series detections"""
        if not series_list:
            return []
            
        # Sort by confidence
        series_list.sort(key=lambda s: s.confidence, reverse=True)
        
        merged = []
        used_videos = set()
        
        for series in series_list:
            # Get video paths in this series
            series_videos = set(ep[0] for ep in series.episodes)
            
            # Check overlap with already used videos
            overlap = series_videos & used_videos
            
            if len(overlap) < len(series_videos) * 0.5:  # Less than 50% overlap
                # Update series to exclude overlapping videos
                new_episodes = [
                    ep for ep in series.episodes
                    if ep[0] not in used_videos
                ]
                
                if len(new_episodes) >= self.min_series_size:
                    series.episodes = new_episodes
                    merged.append(series)
                    used_videos.update(ep[0] for ep in new_episodes)
                    
        return merged
        
    def get_optimal_processing_order(
        self,
        series_info: SeriesInfo
    ) -> List[str]:
        """Get optimal processing order for a series"""
        # Sort by episode number
        sorted_episodes = sorted(series_info.episodes, key=lambda x: x[1])
        
        # Return paths in order
        return [ep[0] for ep in sorted_episodes]
        
    def analyze_series_consistency(
        self,
        series_info: SeriesInfo,
        video_metadata: Dict[str, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze consistency within a series"""
        consistency_report = {
            'overall_consistency': 1.0,
            'resolution_consistency': 1.0,
            'fps_consistency': 1.0,
            'duration_consistency': 1.0,
            'codec_consistency': 1.0,
            'style_recommendations': []
        }
        
        if len(series_info.episodes) < 2:
            return consistency_report
            
        # Collect metadata for series videos
        series_metadata = []
        for video_path, _ in series_info.episodes:
            if video_path in video_metadata:
                series_metadata.append(video_metadata[video_path])
                
        if not series_metadata:
            return consistency_report
            
        # Check resolution consistency
        resolutions = [m.get('resolution') for m in series_metadata if 'resolution' in m]
        if resolutions:
            unique_resolutions = set(resolutions)
            consistency_report['resolution_consistency'] = 1.0 / len(unique_resolutions)
            if len(unique_resolutions) > 1:
                consistency_report['style_recommendations'].append(
                    f"Standardize resolution to {max(set(resolutions), key=resolutions.count)}"
                )
                
        # Check FPS consistency
        fps_values = [m.get('fps') for m in series_metadata if 'fps' in m]
        if fps_values:
            fps_variance = np.var(fps_values)
            consistency_report['fps_consistency'] = 1.0 / (1.0 + fps_variance)
            if fps_variance > 5:
                consistency_report['style_recommendations'].append(
                    f"Standardize FPS to {int(np.median(fps_values))}"
                )
                
        # Check duration consistency
        durations = [m.get('duration', 0) for m in series_metadata if 'duration' in m]
        if durations:
            duration_cv = np.std(durations) / np.mean(durations) if np.mean(durations) > 0 else 0
            consistency_report['duration_consistency'] = 1.0 / (1.0 + duration_cv)
            
        # Check codec consistency
        codecs = [m.get('codec') for m in series_metadata if 'codec' in m]
        if codecs:
            unique_codecs = set(codecs)
            consistency_report['codec_consistency'] = 1.0 / len(unique_codecs)
            if len(unique_codecs) > 1:
                consistency_report['style_recommendations'].append(
                    f"Standardize codec to {max(set(codecs), key=codecs.count)}"
                )
                
        # Calculate overall consistency
        consistency_scores = [
            consistency_report['resolution_consistency'],
            consistency_report['fps_consistency'],
            consistency_report['duration_consistency'],
            consistency_report['codec_consistency']
        ]
        consistency_report['overall_consistency'] = np.mean(consistency_scores)
        
        return consistency_report