"""
Temporal Pattern Analyzer
========================

Analyzes timing patterns, duration preferences, and pacing rhythms in video content.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from pathlib import Path
import torch
import torch.nn as nn
from collections import defaultdict
import scipy.stats as stats
from scipy.signal import find_peaks

from .pattern_types import (
    TemporalPatternType, PatternMetadata, PatternCategory,
    PatternTypeRegistry
)


@dataclass
class TemporalEvent:
    """Represents a temporal event in video content."""
    timestamp: float  # In seconds
    duration: float
    event_type: str
    confidence: float
    metadata: Dict[str, Any]


class TimingPatternAnalyzer:
    """Analyzes timing patterns in video content."""
    
    def __init__(self):
        self.model = TimingLSTM()
        self.event_detectors = {
            'cut': self._detect_cuts,
            'transition': self._detect_transitions,
            'beat': self._detect_beats,
            'action': self._detect_actions,
            'dialogue': self._detect_dialogue
        }
        
    def analyze(self, video_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze timing patterns in video."""
        results = {
            'cut_timing': [],
            'transition_timing': [],
            'beat_sync_timing': [],
            'action_timing': [],
            'overall_rhythm': None
        }
        
        # Extract temporal events
        events = self._extract_temporal_events(video_features)
        
        # Analyze cut timing patterns
        cut_events = [e for e in events if e.event_type == 'cut']
        if cut_events:
            results['cut_timing'] = self._analyze_cut_patterns(cut_events)
        
        # Analyze transition timing
        transition_events = [e for e in events if e.event_type == 'transition']
        if transition_events:
            results['transition_timing'] = self._analyze_transition_patterns(transition_events)
        
        # Analyze beat synchronization
        beat_events = [e for e in events if e.event_type == 'beat']
        if beat_events:
            results['beat_sync_timing'] = self._analyze_beat_sync(beat_events, events)
        
        # Analyze action timing
        action_events = [e for e in events if e.event_type == 'action']
        if action_events:
            results['action_timing'] = self._analyze_action_timing(action_events)
        
        # Calculate overall rhythm
        results['overall_rhythm'] = self._calculate_overall_rhythm(events)
        
        return results
    
    def _extract_temporal_events(self, video_features: Dict[str, Any]) -> List[TemporalEvent]:
        """Extract temporal events from video features."""
        events = []
        
        for event_type, detector in self.event_detectors.items():
            detected_events = detector(video_features)
            events.extend(detected_events)
        
        # Sort by timestamp
        events.sort(key=lambda e: e.timestamp)
        
        return events
    
    def _detect_cuts(self, features: Dict[str, Any]) -> List[TemporalEvent]:
        """Detect cut points in video."""
        events = []
        
        if 'frame_differences' in features:
            diffs = features['frame_differences']
            # Find peaks in frame differences
            peaks, properties = find_peaks(
                diffs, 
                height=np.percentile(diffs, 90),
                distance=10  # Minimum 10 frames between cuts
            )
            
            for i, peak in enumerate(peaks):
                timestamp = peak * features.get('frame_interval', 0.033)  # Default 30fps
                events.append(TemporalEvent(
                    timestamp=timestamp,
                    duration=0.0,  # Cuts are instantaneous
                    event_type='cut',
                    confidence=properties['peak_heights'][i] / np.max(diffs),
                    metadata={'sharpness': properties['peak_heights'][i]}
                ))
        
        return events
    
    def _detect_transitions(self, features: Dict[str, Any]) -> List[TemporalEvent]:
        """Detect transition effects."""
        events = []
        
        # Placeholder for transition detection
        # In production, would analyze visual effects, fades, wipes, etc.
        
        return events
    
    def _detect_beats(self, features: Dict[str, Any]) -> List[TemporalEvent]:
        """Detect music beats and rhythm points."""
        events = []
        
        if 'audio_beats' in features:
            for beat in features['audio_beats']:
                events.append(TemporalEvent(
                    timestamp=beat['timestamp'],
                    duration=0.0,
                    event_type='beat',
                    confidence=beat.get('confidence', 0.8),
                    metadata={'strength': beat.get('strength', 1.0)}
                ))
        
        return events
    
    def _detect_actions(self, features: Dict[str, Any]) -> List[TemporalEvent]:
        """Detect action sequences."""
        events = []
        
        if 'motion_vectors' in features:
            motion = features['motion_vectors']
            # Find high motion segments
            high_motion_threshold = np.percentile(motion, 75)
            
            in_action = False
            start_time = 0
            
            for i, m in enumerate(motion):
                timestamp = i * features.get('frame_interval', 0.033)
                
                if m > high_motion_threshold and not in_action:
                    in_action = True
                    start_time = timestamp
                elif m <= high_motion_threshold and in_action:
                    in_action = False
                    events.append(TemporalEvent(
                        timestamp=start_time,
                        duration=timestamp - start_time,
                        event_type='action',
                        confidence=0.8,
                        metadata={'intensity': np.mean(motion[int(start_time/0.033):i])}
                    ))
        
        return events
    
    def _detect_dialogue(self, features: Dict[str, Any]) -> List[TemporalEvent]:
        """Detect dialogue sequences."""
        events = []
        
        if 'speech_segments' in features:
            for segment in features['speech_segments']:
                events.append(TemporalEvent(
                    timestamp=segment['start'],
                    duration=segment['end'] - segment['start'],
                    event_type='dialogue',
                    confidence=segment.get('confidence', 0.9),
                    metadata={'speaker': segment.get('speaker', 'unknown')}
                ))
        
        return events
    
    def _analyze_cut_patterns(self, cut_events: List[TemporalEvent]) -> List[Dict[str, Any]]:
        """Analyze patterns in video cuts."""
        patterns = []
        
        if len(cut_events) < 2:
            return patterns
        
        # Calculate inter-cut intervals
        intervals = []
        for i in range(1, len(cut_events)):
            interval = cut_events[i].timestamp - cut_events[i-1].timestamp
            intervals.append(interval)
        
        # Detect regular patterns
        if len(intervals) >= 3:
            # Check for consistent pacing
            std_dev = np.std(intervals)
            mean_interval = np.mean(intervals)
            
            if std_dev < mean_interval * 0.2:  # Low variation
                patterns.append({
                    'type': 'regular_cuts',
                    'interval': mean_interval,
                    'confidence': 1.0 - (std_dev / mean_interval),
                    'count': len(intervals)
                })
            
            # Check for accelerating/decelerating cuts
            correlation = np.corrcoef(range(len(intervals)), intervals)[0, 1]
            if abs(correlation) > 0.7:
                patterns.append({
                    'type': 'accelerating_cuts' if correlation < 0 else 'decelerating_cuts',
                    'correlation': abs(correlation),
                    'start_interval': intervals[0],
                    'end_interval': intervals[-1]
                })
        
        return patterns
    
    def _analyze_transition_patterns(self, transitions: List[TemporalEvent]) -> List[Dict[str, Any]]:
        """Analyze transition timing patterns."""
        patterns = []
        
        # Group transitions by duration
        duration_groups = defaultdict(list)
        for trans in transitions:
            duration_bucket = round(trans.duration, 1)  # 0.1s buckets
            duration_groups[duration_bucket].append(trans)
        
        # Find dominant transition durations
        for duration, trans_list in duration_groups.items():
            if len(trans_list) >= 2:
                patterns.append({
                    'type': 'consistent_transition_duration',
                    'duration': duration,
                    'count': len(trans_list),
                    'confidence': len(trans_list) / len(transitions)
                })
        
        return patterns
    
    def _analyze_beat_sync(self, beats: List[TemporalEvent], all_events: List[TemporalEvent]) -> List[Dict[str, Any]]:
        """Analyze synchronization with beats."""
        patterns = []
        
        # Check for events synchronized with beats
        sync_threshold = 0.1  # 100ms tolerance
        
        for event_type in ['cut', 'transition', 'action']:
            type_events = [e for e in all_events if e.event_type == event_type]
            if not type_events:
                continue
            
            synced_count = 0
            for event in type_events:
                # Find nearest beat
                min_distance = float('inf')
                for beat in beats:
                    distance = abs(event.timestamp - beat.timestamp)
                    min_distance = min(min_distance, distance)
                
                if min_distance < sync_threshold:
                    synced_count += 1
            
            if synced_count > 0:
                sync_ratio = synced_count / len(type_events)
                if sync_ratio > 0.5:  # More than half are synced
                    patterns.append({
                        'type': f'{event_type}_beat_sync',
                        'sync_ratio': sync_ratio,
                        'synced_events': synced_count,
                        'confidence': sync_ratio
                    })
        
        return patterns
    
    def _analyze_action_timing(self, actions: List[TemporalEvent]) -> List[Dict[str, Any]]:
        """Analyze action sequence timing."""
        patterns = []
        
        # Analyze action durations
        durations = [a.duration for a in actions]
        if durations:
            patterns.append({
                'type': 'action_duration_stats',
                'mean_duration': np.mean(durations),
                'std_duration': np.std(durations),
                'min_duration': np.min(durations),
                'max_duration': np.max(durations)
            })
        
        # Check for action clustering
        if len(actions) >= 3:
            timestamps = [a.timestamp for a in actions]
            gaps = np.diff(timestamps)
            
            # Find clusters (small gaps between actions)
            cluster_threshold = np.percentile(gaps, 25)
            clusters = []
            current_cluster = [actions[0]]
            
            for i, gap in enumerate(gaps):
                if gap < cluster_threshold:
                    current_cluster.append(actions[i + 1])
                else:
                    if len(current_cluster) >= 2:
                        clusters.append(current_cluster)
                    current_cluster = [actions[i + 1]]
            
            if len(current_cluster) >= 2:
                clusters.append(current_cluster)
            
            if clusters:
                patterns.append({
                    'type': 'action_clusters',
                    'cluster_count': len(clusters),
                    'avg_cluster_size': np.mean([len(c) for c in clusters]),
                    'cluster_locations': [[c[0].timestamp, c[-1].timestamp] for c in clusters]
                })
        
        return patterns
    
    def _calculate_overall_rhythm(self, events: List[TemporalEvent]) -> Dict[str, Any]:
        """Calculate overall rhythm characteristics."""
        if len(events) < 3:
            return {'type': 'insufficient_data'}
        
        # Get all event timestamps
        timestamps = [e.timestamp for e in events]
        intervals = np.diff(timestamps)
        
        # Calculate rhythm metrics
        rhythm = {
            'type': 'overall_rhythm',
            'avg_event_interval': np.mean(intervals),
            'rhythm_regularity': 1.0 - (np.std(intervals) / (np.mean(intervals) + 1e-6)),
            'tempo': 60.0 / np.median(intervals) if np.median(intervals) > 0 else 0,  # Events per minute
            'complexity': len(set(e.event_type for e in events)) / 5.0  # Normalized by max event types
        }
        
        # Classify rhythm style
        if rhythm['rhythm_regularity'] > 0.8:
            rhythm['style'] = 'regular'
        elif rhythm['rhythm_regularity'] < 0.3:
            rhythm['style'] = 'chaotic'
        else:
            rhythm['style'] = 'dynamic'
        
        return rhythm


class DurationPatternAnalyzer:
    """Analyzes duration preferences and patterns."""
    
    def __init__(self):
        self.platform_durations = {
            'tiktok': {'min': 15, 'max': 60, 'optimal': [15, 30, 60]},
            'instagram': {'min': 15, 'max': 90, 'optimal': [30, 60, 90]},
            'youtube': {'min': 60, 'max': 600, 'optimal': [60, 180, 300]},
            'twitter': {'min': 15, 'max': 140, 'optimal': [30, 45, 60]}
        }
    
    def analyze(self, content_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze duration patterns for content."""
        results = {
            'segment_durations': [],
            'platform_optimization': {},
            'golden_ratio_segments': [],
            'micro_content_opportunities': []
        }
        
        duration = content_metadata.get('duration', 0)
        content_type = content_metadata.get('content_type', 'general')
        
        # Analyze segment durations
        if 'segments' in content_metadata:
            results['segment_durations'] = self._analyze_segment_durations(
                content_metadata['segments']
            )
        
        # Platform-specific optimization
        for platform, specs in self.platform_durations.items():
            results['platform_optimization'][platform] = self._optimize_for_platform(
                duration, specs, content_type
            )
        
        # Find golden ratio segments
        results['golden_ratio_segments'] = self._find_golden_ratio_segments(duration)
        
        # Identify micro-content opportunities
        if 'highlights' in content_metadata:
            results['micro_content_opportunities'] = self._find_micro_content(
                content_metadata['highlights'], duration
            )
        
        return results
    
    def _analyze_segment_durations(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze duration patterns in content segments."""
        patterns = []
        
        # Group segments by type
        segment_groups = defaultdict(list)
        for segment in segments:
            seg_type = segment.get('type', 'unknown')
            duration = segment.get('duration', segment.get('end', 0) - segment.get('start', 0))
            segment_groups[seg_type].append(duration)
        
        # Analyze each segment type
        for seg_type, durations in segment_groups.items():
            if durations:
                patterns.append({
                    'segment_type': seg_type,
                    'avg_duration': np.mean(durations),
                    'std_duration': np.std(durations),
                    'count': len(durations),
                    'total_duration': sum(durations)
                })
        
        return patterns
    
    def _optimize_for_platform(self, duration: float, specs: Dict[str, Any], 
                              content_type: str) -> Dict[str, Any]:
        """Optimize duration for specific platform."""
        optimization = {
            'current_duration': duration,
            'is_valid': specs['min'] <= duration <= specs['max'],
            'recommendations': []
        }
        
        # Find nearest optimal duration
        if specs['optimal']:
            distances = [abs(duration - opt) for opt in specs['optimal']]
            nearest_idx = np.argmin(distances)
            nearest_optimal = specs['optimal'][nearest_idx]
            
            optimization['nearest_optimal'] = nearest_optimal
            optimization['adjustment_needed'] = duration - nearest_optimal
            
            if abs(optimization['adjustment_needed']) > 5:  # More than 5 seconds off
                if optimization['adjustment_needed'] > 0:
                    optimization['recommendations'].append(
                        f"Trim {optimization['adjustment_needed']:.1f}s to reach optimal {nearest_optimal}s"
                    )
                else:
                    optimization['recommendations'].append(
                        f"Extend {-optimization['adjustment_needed']:.1f}s to reach optimal {nearest_optimal}s"
                    )
        
        # Content-type specific recommendations
        if content_type == 'tutorial' and duration < 60:
            optimization['recommendations'].append(
                "Tutorials typically perform better at 60s+ durations"
            )
        elif content_type == 'comedy' and duration > 30:
            optimization['recommendations'].append(
                "Comedy content often works best in bite-sized 15-30s clips"
            )
        
        return optimization
    
    def _find_golden_ratio_segments(self, total_duration: float) -> List[Dict[str, Any]]:
        """Find golden ratio points in content duration."""
        golden_ratio = 1.618
        segments = []
        
        # Primary golden ratio point
        golden_point = total_duration / golden_ratio
        segments.append({
            'type': 'primary_golden_ratio',
            'timestamp': golden_point,
            'description': 'Ideal point for major reveal or transition'
        })
        
        # Secondary golden ratio (from the golden point)
        secondary_point = golden_point / golden_ratio
        segments.append({
            'type': 'secondary_golden_ratio',
            'timestamp': secondary_point,
            'description': 'Good point for hook or initial engagement'
        })
        
        # Inverse golden ratio
        inverse_point = total_duration * (1 - 1/golden_ratio)
        segments.append({
            'type': 'inverse_golden_ratio',
            'timestamp': inverse_point,
            'description': 'Ideal for climax or call-to-action'
        })
        
        return segments
    
    def _find_micro_content(self, highlights: List[Dict[str, Any]], 
                           total_duration: float) -> List[Dict[str, Any]]:
        """Identify opportunities for micro-content extraction."""
        opportunities = []
        
        for highlight in highlights:
            start = highlight.get('start', 0)
            end = highlight.get('end', start + 5)
            duration = end - start
            
            # Check if highlight fits micro-content criteria
            if 5 <= duration <= 30:  # 5-30 second range
                opportunity = {
                    'start': start,
                    'end': end,
                    'duration': duration,
                    'type': highlight.get('type', 'highlight'),
                    'platforms': []
                }
                
                # Determine suitable platforms
                if duration <= 15:
                    opportunity['platforms'] = ['tiktok', 'instagram', 'twitter']
                elif duration <= 30:
                    opportunity['platforms'] = ['tiktok', 'instagram', 'youtube_shorts']
                else:
                    opportunity['platforms'] = ['instagram', 'youtube_shorts']
                
                opportunities.append(opportunity)
        
        return opportunities


class PacingRhythmAnalyzer:
    """Analyzes pacing and rhythm patterns in content."""
    
    def __init__(self):
        self.model = PacingRNN()
        
    def analyze(self, temporal_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze pacing and rhythm."""
        results = {
            'pacing_curve': [],
            'rhythm_patterns': [],
            'energy_flow': [],
            'tension_release_cycles': []
        }
        
        # Extract pacing curve
        results['pacing_curve'] = self._extract_pacing_curve(temporal_features)
        
        # Identify rhythm patterns
        results['rhythm_patterns'] = self._identify_rhythm_patterns(temporal_features)
        
        # Analyze energy flow
        results['energy_flow'] = self._analyze_energy_flow(temporal_features)
        
        # Find tension and release cycles
        results['tension_release_cycles'] = self._find_tension_release_cycles(
            temporal_features
        )
        
        return results
    
    def _extract_pacing_curve(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract pacing curve over time."""
        curve = []
        
        # Combine multiple signals for pacing
        timestamps = features.get('timestamps', [])
        motion_intensity = features.get('motion_intensity', [])
        audio_energy = features.get('audio_energy', [])
        cut_density = features.get('cut_density', [])
        
        if not timestamps:
            return curve
        
        # Normalize and combine signals
        for i, t in enumerate(timestamps):
            pacing_score = 0
            signals = 0
            
            if i < len(motion_intensity):
                pacing_score += motion_intensity[i]
                signals += 1
                
            if i < len(audio_energy):
                pacing_score += audio_energy[i]
                signals += 1
                
            if i < len(cut_density):
                pacing_score += cut_density[i] * 2  # Weight cuts more heavily
                signals += 2
            
            if signals > 0:
                curve.append({
                    'timestamp': t,
                    'pacing': pacing_score / signals,
                    'components': {
                        'motion': motion_intensity[i] if i < len(motion_intensity) else 0,
                        'audio': audio_energy[i] if i < len(audio_energy) else 0,
                        'cuts': cut_density[i] if i < len(cut_density) else 0
                    }
                })
        
        return curve
    
    def _identify_rhythm_patterns(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify rhythmic patterns in content."""
        patterns = []
        
        pacing_curve = self._extract_pacing_curve(features)
        if len(pacing_curve) < 10:
            return patterns
        
        pacing_values = [p['pacing'] for p in pacing_curve]
        
        # Use FFT to find periodic patterns
        fft = np.fft.fft(pacing_values)
        frequencies = np.fft.fftfreq(len(pacing_values))
        
        # Find dominant frequencies
        magnitudes = np.abs(fft)
        peaks, _ = find_peaks(magnitudes, height=np.percentile(magnitudes, 90))
        
        for peak in peaks[:5]:  # Top 5 frequencies
            if frequencies[peak] > 0:  # Positive frequencies only
                period = 1 / frequencies[peak]
                patterns.append({
                    'type': 'periodic_rhythm',
                    'period': period,
                    'frequency': frequencies[peak],
                    'strength': magnitudes[peak] / np.max(magnitudes),
                    'description': self._describe_rhythm_pattern(period)
                })
        
        return patterns
    
    def _analyze_energy_flow(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the flow of energy throughout content."""
        pacing_curve = self._extract_pacing_curve(features)
        if not pacing_curve:
            return {}
        
        pacing_values = [p['pacing'] for p in pacing_curve]
        timestamps = [p['timestamp'] for p in pacing_curve]
        
        # Find energy peaks and valleys
        peaks, peak_props = find_peaks(pacing_values, prominence=0.3)
        valleys, valley_props = find_peaks(-np.array(pacing_values), prominence=0.3)
        
        # Analyze overall energy trajectory
        energy_flow = {
            'avg_energy': np.mean(pacing_values),
            'energy_variance': np.var(pacing_values),
            'peak_count': len(peaks),
            'valley_count': len(valleys),
            'peaks': [
                {
                    'timestamp': timestamps[p],
                    'energy': pacing_values[p],
                    'prominence': peak_props['prominences'][i]
                }
                for i, p in enumerate(peaks)
            ],
            'valleys': [
                {
                    'timestamp': timestamps[v],
                    'energy': pacing_values[v],
                    'prominence': valley_props['prominences'][i]
                }
                for i, v in enumerate(valleys)
            ]
        }
        
        # Classify energy profile
        if len(peaks) == 1:
            energy_flow['profile'] = 'single_climax'
        elif len(peaks) > 3:
            energy_flow['profile'] = 'roller_coaster'
        elif np.argmax(pacing_values) < len(pacing_values) * 0.3:
            energy_flow['profile'] = 'front_loaded'
        elif np.argmax(pacing_values) > len(pacing_values) * 0.7:
            energy_flow['profile'] = 'building_climax'
        else:
            energy_flow['profile'] = 'balanced'
        
        return energy_flow
    
    def _find_tension_release_cycles(self, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find cycles of tension building and release."""
        cycles = []
        
        pacing_curve = self._extract_pacing_curve(features)
        if len(pacing_curve) < 5:
            return cycles
        
        pacing_values = [p['pacing'] for p in pacing_curve]
        timestamps = [p['timestamp'] for p in pacing_curve]
        
        # Look for rising sequences followed by drops
        in_tension = False
        tension_start = 0
        tension_values = []
        
        for i in range(1, len(pacing_values)):
            if pacing_values[i] > pacing_values[i-1] * 1.1:  # Rising
                if not in_tension:
                    in_tension = True
                    tension_start = i - 1
                    tension_values = [pacing_values[i-1]]
                tension_values.append(pacing_values[i])
                
            elif in_tension and pacing_values[i] < pacing_values[i-1] * 0.8:  # Drop
                # Tension release detected
                if len(tension_values) >= 3:  # Minimum tension build
                    cycles.append({
                        'type': 'tension_release',
                        'tension_start': timestamps[tension_start],
                        'peak': timestamps[i-1],
                        'release': timestamps[i],
                        'duration': timestamps[i] - timestamps[tension_start],
                        'intensity': max(tension_values) - min(tension_values)
                    })
                in_tension = False
                tension_values = []
        
        return cycles
    
    def _describe_rhythm_pattern(self, period: float) -> str:
        """Generate description for rhythm pattern based on period."""
        if period < 0.5:
            return "Rapid micro-rhythm"
        elif period < 2:
            return "Fast-paced rhythm"
        elif period < 5:
            return "Moderate rhythm"
        elif period < 10:
            return "Slow rhythm"
        else:
            return "Long-form rhythm"


class TemporalPatternAnalyzer:
    """Main temporal pattern analyzer combining all components."""
    
    def __init__(self):
        self.timing_analyzer = TimingPatternAnalyzer()
        self.duration_analyzer = DurationPatternAnalyzer()
        self.pacing_analyzer = PacingRhythmAnalyzer()
        
    def analyze(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze all temporal patterns in video."""
        results = {
            'timing_patterns': {},
            'duration_patterns': {},
            'pacing_patterns': {},
            'temporal_insights': []
        }
        
        # Extract features for analysis
        video_features = self._extract_video_features(video_data)
        content_metadata = self._extract_content_metadata(video_data)
        
        # Run timing analysis
        results['timing_patterns'] = self.timing_analyzer.analyze(video_features)
        
        # Run duration analysis
        results['duration_patterns'] = self.duration_analyzer.analyze(content_metadata)
        
        # Run pacing analysis
        temporal_features = self._prepare_temporal_features(video_features)
        results['pacing_patterns'] = self.pacing_analyzer.analyze(temporal_features)
        
        # Generate insights
        results['temporal_insights'] = self._generate_temporal_insights(results)
        
        return results
    
    def _extract_video_features(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract features needed for timing analysis."""
        features = {}
        
        # Frame-based features
        if 'frames' in video_data:
            features['frame_differences'] = self._calculate_frame_differences(
                video_data['frames']
            )
            features['frame_interval'] = 1.0 / video_data.get('fps', 30)
        
        # Audio features
        if 'audio' in video_data:
            features['audio_beats'] = video_data['audio'].get('beats', [])
            features['audio_energy'] = video_data['audio'].get('energy', [])
        
        # Motion features
        if 'motion' in video_data:
            features['motion_vectors'] = video_data['motion'].get('magnitudes', [])
        
        # Speech features
        if 'transcription' in video_data:
            features['speech_segments'] = video_data['transcription'].get('segments', [])
        
        return features
    
    def _extract_content_metadata(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata for duration analysis."""
        metadata = {
            'duration': video_data.get('duration', 0),
            'content_type': video_data.get('content_type', 'general'),
            'platform': video_data.get('platform', 'unknown')
        }
        
        # Extract segments
        if 'segments' in video_data:
            metadata['segments'] = video_data['segments']
        
        # Extract highlights
        if 'highlights' in video_data:
            metadata['highlights'] = video_data['highlights']
        
        return metadata
    
    def _prepare_temporal_features(self, video_features: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare features for pacing analysis."""
        temporal_features = {}
        
        # Create timeline
        duration = video_features.get('duration', 60)
        fps = video_features.get('fps', 30)
        num_samples = int(duration * 2)  # Sample every 0.5 seconds
        
        temporal_features['timestamps'] = np.linspace(0, duration, num_samples).tolist()
        
        # Interpolate motion intensity
        if 'motion_vectors' in video_features:
            motion = video_features['motion_vectors']
            if motion:
                # Resample to match timeline
                indices = np.linspace(0, len(motion)-1, num_samples)
                temporal_features['motion_intensity'] = np.interp(
                    indices, range(len(motion)), motion
                ).tolist()
        
        # Calculate cut density
        if 'frame_differences' in video_features:
            temporal_features['cut_density'] = self._calculate_cut_density(
                video_features['frame_differences'],
                num_samples
            )
        
        # Add audio energy if available
        if 'audio_energy' in video_features:
            energy = video_features['audio_energy']
            if energy:
                indices = np.linspace(0, len(energy)-1, num_samples)
                temporal_features['audio_energy'] = np.interp(
                    indices, range(len(energy)), energy
                ).tolist()
        
        return temporal_features
    
    def _calculate_frame_differences(self, frames: List[Any]) -> List[float]:
        """Calculate differences between consecutive frames."""
        # Placeholder - in production would calculate actual frame differences
        return np.random.rand(len(frames) - 1).tolist()
    
    def _calculate_cut_density(self, frame_diffs: List[float], num_samples: int) -> List[float]:
        """Calculate cut density over time."""
        if not frame_diffs:
            return [0] * num_samples
        
        # Find cuts (high frame differences)
        threshold = np.percentile(frame_diffs, 90)
        cuts = [i for i, diff in enumerate(frame_diffs) if diff > threshold]
        
        # Calculate density in windows
        window_size = len(frame_diffs) // num_samples
        densities = []
        
        for i in range(num_samples):
            start = i * window_size
            end = min((i + 1) * window_size, len(frame_diffs))
            window_cuts = sum(1 for c in cuts if start <= c < end)
            density = window_cuts / (end - start) if end > start else 0
            densities.append(density)
        
        return densities
    
    def _generate_temporal_insights(self, analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate actionable insights from temporal analysis."""
        insights = []
        
        # Timing insights
        timing = analysis_results.get('timing_patterns', {})
        if timing.get('cut_timing'):
            for pattern in timing['cut_timing']:
                if pattern['type'] == 'regular_cuts':
                    insights.append({
                        'type': 'timing',
                        'insight': f"Regular cutting rhythm detected: {pattern['interval']:.1f}s intervals",
                        'recommendation': "Maintains consistent pacing - good for tutorials or explanations"
                    })
                elif pattern['type'] == 'accelerating_cuts':
                    insights.append({
                        'type': 'timing',
                        'insight': "Accelerating cut pattern builds tension",
                        'recommendation': "Effective for building to a climax or reveal"
                    })
        
        # Duration insights
        duration = analysis_results.get('duration_patterns', {})
        platform_opt = duration.get('platform_optimization', {})
        for platform, opt in platform_opt.items():
            if not opt['is_valid']:
                insights.append({
                    'type': 'duration',
                    'platform': platform,
                    'insight': f"Duration not optimal for {platform}",
                    'recommendation': opt['recommendations'][0] if opt['recommendations'] else None
                })
        
        # Pacing insights
        pacing = analysis_results.get('pacing_patterns', {})
        energy_flow = pacing.get('energy_flow', {})
        if energy_flow.get('profile'):
            profile_insights = {
                'single_climax': "Single peak structure - classic storytelling arc",
                'roller_coaster': "Multiple peaks maintain engagement throughout",
                'front_loaded': "Strong start may lose viewers - consider redistributing energy",
                'building_climax': "Building to finale - ensure payoff matches buildup",
                'balanced': "Even pacing - suitable for educational content"
            }
            
            if energy_flow['profile'] in profile_insights:
                insights.append({
                    'type': 'pacing',
                    'insight': profile_insights[energy_flow['profile']],
                    'energy_profile': energy_flow['profile']
                })
        
        return insights
    
    def create_pattern_metadata(self, pattern_data: Dict[str, Any], pattern_id: str) -> PatternMetadata:
        """Create pattern metadata for storage."""
        # Determine subcategory based on pattern type
        if 'cut_timing' in pattern_data:
            subcategory = TemporalPatternType.TIMING_RHYTHM.value
        elif 'duration_optimization' in pattern_data:
            subcategory = TemporalPatternType.DURATION_PATTERN.value
        elif 'pacing_curve' in pattern_data:
            subcategory = TemporalPatternType.PACING_CURVE.value
        else:
            subcategory = TemporalPatternType.EVENT_SEQUENCE.value
        
        return PatternMetadata(
            pattern_id=pattern_id,
            category=PatternCategory.TEMPORAL,
            subcategory=subcategory,
            name=pattern_data.get('name', 'Temporal Pattern'),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics={
                'engagement_score': pattern_data.get('engagement_score', 0.5),
                'retention_score': pattern_data.get('retention_score', 0.5),
                'effectiveness': pattern_data.get('effectiveness', 0.5)
            },
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.7)
        )


# Neural network models for temporal analysis
class TimingLSTM(nn.Module):
    """LSTM model for timing pattern recognition."""
    
    def __init__(self, input_size=32, hidden_size=64, num_layers=2):
        super(TimingLSTM, self).__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, 16)
        
    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        output = self.fc(lstm_out[:, -1, :])
        return output


class PacingRNN(nn.Module):
    """RNN model for pacing analysis."""
    
    def __init__(self, input_size=16, hidden_size=32, num_layers=1):
        super(PacingRNN, self).__init__()
        self.rnn = nn.GRU(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, 8)
        
    def forward(self, x):
        rnn_out, _ = self.rnn(x)
        output = self.fc(rnn_out)
        return output