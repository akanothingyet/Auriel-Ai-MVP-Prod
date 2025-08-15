"""
System 24: Trend Analysis System
Analyzes trending patterns and provides insights for content optimization
"""

import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from datetime import datetime, timedelta
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import librosa
from collections import defaultdict, Counter
import time
from pathlib import Path
import sys
import asyncio

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

logger = logging.getLogger(__name__)

class TrendAnalysisEngine(BaseAIEngine):
    def __init__(self):
        super().__init__(engine_name="Trend Analysis System")
        self.system_id = "24"
        self.system_name = "Trend Analysis System"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Trend analysis parameters
        self.sample_rate = self.config['audio']['sample_rate']
        self.trend_window_days = self.config['analysis']['trend_window_days']
        self.min_samples_for_trend = self.config['analysis']['min_samples_for_trend']
        self.clustering_n_clusters = self.config['clustering']['n_clusters']
        
        # Initialize components
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=self.config['clustering']['pca_components'])
        self.kmeans = KMeans(n_clusters=self.clustering_n_clusters, random_state=42)
        
        # Trend storage (in production, this would be a database)
        self.trend_data = defaultdict(list)
        self.audio_fingerprints = []
        self.content_metadata = []
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
        
        # Initialize processing time tracking
        self._start_time = None
        self.is_initialized = False
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        """
        try:
            # Verify dependencies are available
            import pandas
            import sklearn
            import librosa
            import matplotlib
            
            self.logger.info("All required dependencies loaded successfully")
            self.is_initialized = True
            return True
        except ImportError as e:
            self.logger.error(f"Failed to load dependencies: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with trend analysis
        """
        start_time = time.time()
        
        try:
            # Extract video path and metadata
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
                metadata = input_data.get('metadata', {})
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            # Process video for trend analysis
            result = await self._process_video_async(video_path, metadata)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                },
                confidence_score=result.get('trend_insights', {}).get('trend_assessment', {}).get('confidence', 0.5)
            )
            
        except Exception as e:
            self.logger.error(f"Processing failed: {e}")
            processing_time = time.time() - start_time
            
            # Try fallback processing
            try:
                fallback_result = await self._fallback_process_async(input_data, kwargs.get('metadata'))
                return ProcessingResult(
                    success=True,
                    data=fallback_result,
                    processing_time=processing_time,
                    metadata={'fallback_mode': True}
                )
            except Exception as fallback_error:
                return ProcessingResult(
                    success=False,
                    error=str(e),
                    processing_time=processing_time
                )
    
    async def _process_video_async(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Async wrapper for video processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._process_video_sync, video_path, metadata)
    
    def _process_video_sync(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Synchronous video processing implementation."""
        self._start_time = time.time()
        
        # Extract audio fingerprint
        audio_fingerprint = self._extract_audio_fingerprint(video_path)
        
        # Extract content features
        content_features = self._extract_content_features(metadata or {})
        
        # Analyze current trends
        trend_analysis = self._analyze_current_trends(audio_fingerprint, content_features)
        
        # Update trend database
        self._update_trend_database(audio_fingerprint, content_features, metadata)
        
        # Generate trend insights
        trend_insights = self._generate_trend_insights(trend_analysis)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'trending_score': trend_analysis['trending_score'],
            'trend_category': trend_analysis['trend_category'],
            'similar_trends': trend_analysis['similar_trends'],
            'emerging_patterns': trend_analysis['emerging_patterns'],
            'trend_insights': trend_insights,
            'recommendations': self._generate_trend_recommendations(trend_analysis),
            'processing_time': self._get_processing_time(),
            'status': 'success'
        }
        
        return result
    
    def _extract_audio_fingerprint(self, video_path: str) -> Dict[str, Any]:
        """Extract distinctive audio fingerprint for trend matching."""
        try:
            # Load audio
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            fingerprint = {}
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            fingerprint['spectral_centroid_mean'] = float(np.mean(spectral_centroids))
            fingerprint['spectral_centroid_std'] = float(np.std(spectral_centroids))
            
            # MFCCs (reduced set for efficiency)
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=8)
            for i in range(8):
                fingerprint[f'mfcc_{i}'] = float(np.mean(mfccs[i]))
            
            # Tempo and rhythm
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            fingerprint['tempo'] = float(tempo)
            fingerprint['beat_consistency'] = self._calculate_beat_consistency(beats, sr)
            
            # Chroma (key/harmony)
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
            chroma_mean = np.mean(chroma, axis=1)
            dominant_chroma = np.argmax(chroma_mean)
            fingerprint['dominant_key'] = int(dominant_chroma)
            fingerprint['key_strength'] = float(chroma_mean[dominant_chroma])
            
            # Energy distribution
            rms = librosa.feature.rms(y=audio)[0]
            fingerprint['energy_mean'] = float(np.mean(rms))
            fingerprint['energy_variation'] = float(np.std(rms) / (np.mean(rms) + 1e-10))
            
            # Spectral rolloff and bandwidth
            rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
            fingerprint['spectral_rolloff'] = float(np.mean(rolloff))
            fingerprint['spectral_bandwidth'] = float(np.mean(bandwidth))
            
            # Duration and structure
            fingerprint['duration'] = duration
            fingerprint['structure_complexity'] = self._analyze_structure_complexity(audio, sr)
            
            return fingerprint
            
        except Exception as e:
            self.logger.error(f"Audio fingerprint extraction failed: {e}")
            return self._get_default_fingerprint()
    
    def _calculate_beat_consistency(self, beats: np.ndarray, sr: int) -> float:
        """Calculate consistency of beat timing."""
        if len(beats) < 3:
            return 0.0
        
        beat_times = librosa.frames_to_time(beats, sr=sr)
        beat_intervals = np.diff(beat_times)
        
        if len(beat_intervals) == 0:
            return 0.0
        
        # Consistency is inverse of coefficient of variation
        mean_interval = np.mean(beat_intervals)
        std_interval = np.std(beat_intervals)
        
        if mean_interval == 0:
            return 0.0
        
        consistency = 1.0 - min(1.0, std_interval / mean_interval)
        return float(consistency)
    
    def _analyze_structure_complexity(self, audio: np.ndarray, sr: int) -> float:
        """Analyze structural complexity of audio."""
        # Simple structure analysis based on spectral variation
        hop_length = 512
        stft = librosa.stft(audio, hop_length=hop_length)
        spectral_magnitude = np.abs(stft)
        
        # Calculate spectral variation over time
        spectral_variation = np.std(spectral_magnitude, axis=0)
        structure_complexity = np.std(spectral_variation)
        
        # Normalize to 0-1 range
        return float(min(1.0, structure_complexity / 100.0))
    
    def _extract_content_features(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract content features from metadata."""
        features = {}
        
        # Content type and category
        features['content_category'] = metadata.get('category', 'other')
        features['platform'] = metadata.get('platform', 'unknown')
        
        # Timing features
        upload_time = metadata.get('upload_time', {})
        features['upload_hour'] = upload_time.get('hour', 12)
        features['upload_day'] = upload_time.get('day_of_week', 1)
        features['upload_month'] = upload_time.get('month', 1)
        
        # Engagement indicators
        features['hashtags'] = metadata.get('hashtags', [])
        features['hashtag_count'] = len(features['hashtags'])
        features['description_length'] = len(metadata.get('description', ''))
        
        # Technical features
        features['video_duration'] = metadata.get('duration', 0)
        features['resolution'] = f"{metadata.get('width', 1920)}x{metadata.get('height', 1080)}"
        
        # Engagement metrics (if available)
        features['initial_views'] = metadata.get('views', 0)
        features['initial_likes'] = metadata.get('likes', 0)
        features['initial_shares'] = metadata.get('shares', 0)
        
        return features
    
    def _analyze_current_trends(self, audio_fingerprint: Dict[str, Any], 
                              content_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze current trends against historical data."""
        # Find similar audio patterns
        similar_audio = self._find_similar_audio_patterns(audio_fingerprint)
        
        # Find similar content patterns
        similar_content = self._find_similar_content_patterns(content_features)
        
        # Calculate trending score
        trending_score = self._calculate_trending_score(similar_audio, similar_content)
        
        # Identify emerging patterns
        emerging_patterns = self._identify_emerging_patterns(audio_fingerprint, content_features)
        
        return {
            'trending_score': trending_score,
            'trend_category': self._categorize_trend(trending_score),
            'similar_trends': {
                'audio_similarity': similar_audio,
                'content_similarity': similar_content
            },
            'emerging_patterns': emerging_patterns
        }
    
    def _find_similar_audio_patterns(self, fingerprint: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find similar audio patterns in trend database."""
        if not self.audio_fingerprints:
            return []
        
        similarities = []
        current_features = np.array([fingerprint.get(key, 0.0) for key in fingerprint.keys()])
        
        for i, stored_fingerprint in enumerate(self.audio_fingerprints[:100]):  # Limit to recent 100
            stored_features = np.array([stored_fingerprint.get(key, 0.0) for key in fingerprint.keys()])
            
            # Calculate cosine similarity
            norm_current = np.linalg.norm(current_features)
            norm_stored = np.linalg.norm(stored_features)
            
            if norm_current > 0 and norm_stored > 0:
                similarity = np.dot(current_features, stored_features) / (norm_current * norm_stored)
            else:
                similarity = 0.0
            
            if similarity > self.config['similarity']['audio_threshold']:
                similarities.append({
                    'index': i,
                    'similarity': float(similarity),
                    'fingerprint': stored_fingerprint
                })
        
        # Sort by similarity and return top matches
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return similarities[:self.config['analysis']['max_similar_results']]
    
    def _find_similar_content_patterns(self, content_features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find similar content patterns in trend database."""
        if not self.content_metadata:
            return []
        
        similarities = []
        
        for i, stored_content in enumerate(self.content_metadata[:100]):  # Limit to recent 100
            similarity_score = self._calculate_content_similarity(content_features, stored_content)
            
            if similarity_score > self.config['similarity']['content_threshold']:
                similarities.append({
                    'index': i,
                    'similarity': float(similarity_score),
                    'content': stored_content
                })
        
        # Sort by similarity and return top matches
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return similarities[:self.config['analysis']['max_similar_results']]
    
    def _calculate_content_similarity(self, content1: Dict[str, Any], 
                                    content2: Dict[str, Any]) -> float:
        """Calculate similarity between content features."""
        similarity = 0.0
        
        # Category similarity
        if content1.get('content_category') == content2.get('content_category'):
            similarity += 0.3
        
        # Platform similarity
        if content1.get('platform') == content2.get('platform'):
            similarity += 0.2
        
        # Hashtag overlap
        hashtags1 = set(content1.get('hashtags', []))
        hashtags2 = set(content2.get('hashtags', []))
        if hashtags1 and hashtags2:
            overlap = len(hashtags1.intersection(hashtags2)) / len(hashtags1.union(hashtags2))
            similarity += 0.3 * overlap
        
        # Duration similarity
        duration1 = content1.get('video_duration', 0)
        duration2 = content2.get('video_duration', 0)
        if duration1 > 0 and duration2 > 0:
            duration_similarity = 1.0 - abs(duration1 - duration2) / max(duration1, duration2)
            similarity += 0.2 * max(0, duration_similarity)
        
        return similarity
    
    def _calculate_trending_score(self, similar_audio: List[Dict], 
                                similar_content: List[Dict]) -> float:
        """Calculate overall trending score."""
        base_score = 50.0
        
        # Audio trend contribution
        if similar_audio:
            avg_audio_similarity = np.mean([item['similarity'] for item in similar_audio])
            audio_trend_boost = min(30.0, avg_audio_similarity * 50.0)
            base_score += audio_trend_boost
        
        # Content trend contribution
        if similar_content:
            avg_content_similarity = np.mean([item['similarity'] for item in similar_content])
            content_trend_boost = min(20.0, avg_content_similarity * 40.0)
            base_score += content_trend_boost
        
        # Recency bonus (more recent similar content gets higher score)
        recency_bonus = self._calculate_recency_bonus(similar_audio, similar_content)
        base_score += recency_bonus
        
        return min(100.0, base_score)
    
    def _calculate_recency_bonus(self, similar_audio: List[Dict], 
                               similar_content: List[Dict]) -> float:
        """Calculate bonus score for recent similar content."""
        # Simulate recency by giving bonus to similar content
        if similar_audio or similar_content:
            return 5.0
        return 0.0
    
    def _identify_emerging_patterns(self, fingerprint: Dict[str, Any], 
                                  content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify emerging trend patterns."""
        patterns = []
        
        # Tempo-based patterns
        tempo = fingerprint.get('tempo', 0)
        if 120 <= tempo <= 140:
            patterns.append({
                'pattern_type': 'tempo',
                'description': 'High-energy dance tempo',
                'trend_strength': 0.8,
                'category': 'audio'
            })
        elif 60 <= tempo < 90:
            patterns.append({
                'pattern_type': 'tempo',
                'description': 'Chill/lo-fi tempo',
                'trend_strength': 0.6,
                'category': 'audio'
            })
        
        # Key-based patterns
        dominant_key = fingerprint.get('dominant_key', 0)
        key_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        if dominant_key in [0, 4, 7]:  # C, E, G major patterns
            patterns.append({
                'pattern_type': 'harmony',
                'description': f'Popular {key_names[dominant_key]} key signature',
                'trend_strength': 0.6,
                'category': 'audio'
            })
        
        # Duration patterns
        duration = content.get('video_duration', fingerprint.get('duration', 0))
        if 15 <= duration <= 30:
            patterns.append({
                'pattern_type': 'duration',
                'description': 'Optimal short-form content length',
                'trend_strength': 0.7,
                'category': 'content'
            })
        elif 5 <= duration < 15:
            patterns.append({
                'pattern_type': 'duration',
                'description': 'Ultra-short viral format',
                'trend_strength': 0.8,
                'category': 'content'
            })
        
        # Platform-specific patterns
        platform = content.get('platform', '')
        if platform == 'tiktok':
            patterns.append({
                'pattern_type': 'platform',
                'description': 'TikTok-optimized content',
                'trend_strength': 0.9,
                'category': 'platform'
            })
        elif platform == 'instagram':
            patterns.append({
                'pattern_type': 'platform',
                'description': 'Instagram Reels format',
                'trend_strength': 0.7,
                'category': 'platform'
            })
        
        # Energy patterns
        energy_mean = fingerprint.get('energy_mean', 0)
        if energy_mean > 0.3:
            patterns.append({
                'pattern_type': 'energy',
                'description': 'High-energy content',
                'trend_strength': 0.7,
                'category': 'audio'
            })
        
        return patterns
    
    def _categorize_trend(self, trending_score: float) -> str:
        """Categorize trend based on score."""
        if trending_score >= 80:
            return "Hot Trend"
        elif trending_score >= 60:
            return "Rising Trend"
        elif trending_score >= 40:
            return "Moderate Trend"
        else:
            return "Emerging Trend"
    
    def _update_trend_database(self, fingerprint: Dict[str, Any], 
                             content: Dict[str, Any], metadata: Optional[Dict] = None):
        """Update trend database with new data."""
        # Add timestamp
        fingerprint['timestamp'] = datetime.now().isoformat()
        content['timestamp'] = datetime.now().isoformat()
        
        # Add to storage (in production, this would be a database)
        self.audio_fingerprints.append(fingerprint)
        self.content_metadata.append(content)
        
        # Limit storage size to prevent memory issues
        max_storage = self.config['storage']['max_entries']
        if len(self.audio_fingerprints) > max_storage:
            self.audio_fingerprints = self.audio_fingerprints[-max_storage:]
            self.content_metadata = self.content_metadata[-max_storage:]
        
        self.logger.debug(f"Updated trend database. Total entries: {len(self.audio_fingerprints)}")
    
    def _generate_trend_insights(self, trend_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate actionable insights from trend analysis."""
        insights = {}
        
        # Overall trend assessment
        trending_score = trend_analysis['trending_score']
        insights['trend_assessment'] = {
            'score': trending_score,
            'category': trend_analysis['trend_category'],
            'confidence': self._calculate_insight_confidence(trend_analysis)
        }
        
        # Pattern analysis
        patterns = trend_analysis.get('emerging_patterns', [])
        insights['pattern_insights'] = self._analyze_pattern_significance(patterns)
        
        # Timing insights
        insights['timing_insights'] = self._generate_timing_insights()
        
        # Competitive analysis
        insights['competitive_analysis'] = self._analyze_competition_level(trending_score)
        
        return insights
    
    def _calculate_insight_confidence(self, trend_analysis: Dict[str, Any]) -> float:
        """Calculate confidence level of trend insights."""
        confidence = 0.5  # Base confidence
        
        # Increase confidence based on similar trends found
        similar_audio = trend_analysis.get('similar_trends', {}).get('audio_similarity', [])
        similar_content = trend_analysis.get('similar_trends', {}).get('content_similarity', [])
        
        if len(similar_audio) >= 3:
            confidence += 0.2
        if len(similar_content) >= 3:
            confidence += 0.2
        
        # Adjust based on database size
        if len(self.audio_fingerprints) >= self.min_samples_for_trend:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _analyze_pattern_significance(self, patterns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze significance of detected patterns."""
        if not patterns:
            return {'significant_patterns': [], 'pattern_count': 0}
        
        significant_patterns = [p for p in patterns if p.get('trend_strength', 0) >= 0.6]
        
        analysis = {
            'significant_patterns': significant_patterns,
            'pattern_count': len(significant_patterns),
            'pattern_diversity': len(set(p.get('category') for p in patterns))
        }
        
        if patterns:
            analysis['strongest_pattern'] = max(patterns, key=lambda x: x.get('trend_strength', 0))
        
        return analysis
    
    def _generate_timing_insights(self) -> Dict[str, Any]:
        """Generate insights about optimal timing."""
        current_time = datetime.now()
        
        return {
            'optimal_posting_times': ['18:00-20:00', '12:00-14:00'],  # General recommendations
            'current_time_score': self._score_current_time(current_time),
            'day_of_week_recommendation': self._get_optimal_day_recommendation(),
            'seasonal_factor': self._calculate_seasonal_factor(current_time.month)
        }
    
    def _score_current_time(self, current_time: datetime) -> float:
        """Score the current time for posting."""
        hour = current_time.hour
        
        # Peak engagement hours (simplified)
        if 18 <= hour <= 20 or 12 <= hour <= 14:
            return 0.9
        elif 8 <= hour <= 10 or 20 <= hour <= 22:
            return 0.7
        elif 10 <= hour <= 12 or 14 <= hour <= 18:
            return 0.5
        else:
            return 0.3
    
    def _get_optimal_day_recommendation(self) -> str:
        """Get optimal day of week recommendation."""
        # Simplified recommendation based on general social media patterns
        current_day = datetime.now().weekday()  # 0 = Monday
        
        optimal_days = {
            0: "Tuesday", 1: "Wednesday", 2: "Thursday",
            3: "Friday", 4: "Saturday", 5: "Sunday", 6: "Monday"
        }
        
        return optimal_days.get(current_day, "Tuesday")
    
    def _calculate_seasonal_factor(self, month: int) -> float:
        """Calculate seasonal factor for content performance."""
        # Seasonal engagement patterns (simplified)
        seasonal_scores = {
            1: 0.7, 2: 0.6, 3: 0.8, 4: 0.9, 5: 0.9, 6: 0.8,
            7: 0.9, 8: 0.9, 9: 0.8, 10: 0.9, 11: 0.8, 12: 0.9
        }
        
        return seasonal_scores.get(month, 0.7)
    
    def _analyze_competition_level(self, trending_score: float) -> Dict[str, Any]:
        """Analyze competition level for this trend."""
        if trending_score >= 80:
            competition = "High"
            recommendation = "Act quickly - trend is saturated"
        elif trending_score >= 60:
            competition = "Medium"
            recommendation = "Good opportunity with manageable competition"
        elif trending_score >= 40:
            competition = "Low"
            recommendation = "Early opportunity - consider investing"
        else:
            competition = "Very Low"
            recommendation = "Potential early trend - monitor closely"
        
        return {
            'level': competition,
            'recommendation': recommendation,
            'saturation_risk': trending_score / 100.0
        }
    
    def _generate_trend_recommendations(self, trend_analysis: Dict[str, Any]) -> List[str]:
        """Generate actionable trend-based recommendations."""
        recommendations = []
        trending_score = trend_analysis['trending_score']
        
        if trending_score >= 70:
            recommendations.append("This content aligns with hot trends - post immediately for maximum impact")
            recommendations.append("Consider slight variations to stand out in saturated trend")
        elif trending_score >= 50:
            recommendations.append("Good trend alignment - optimize posting time for better reach")
            recommendations.append("Monitor trend development over next 24-48 hours")
        else:
            recommendations.append("Low trend alignment - consider incorporating trending elements")
            recommendations.append("Focus on unique value proposition rather than trend-following")
        
        # Pattern-based recommendations
        patterns = trend_analysis.get('emerging_patterns', [])
        for pattern in patterns[:2]:  # Top 2 patterns
            if pattern['trend_strength'] >= 0.7:
                recommendations.append(f"Strong {pattern['pattern_type']} pattern detected - leverage this element")
        
        # Limit recommendations
        return recommendations[:5]
    
    def _get_default_fingerprint(self) -> Dict[str, Any]:
        """Return default fingerprint when extraction fails."""
        fingerprint = {
            'spectral_centroid_mean': 1000.0,
            'spectral_centroid_std': 500.0,
            'tempo': 120.0,
            'beat_consistency': 0.5,
            'dominant_key': 0,
            'key_strength': 0.5,
            'energy_mean': 0.1,
            'energy_variation': 0.5,
            'spectral_rolloff': 2000.0,
            'spectral_bandwidth': 1000.0,
            'duration': 30.0,
            'structure_complexity': 0.5
        }
        
        # Add MFCCs
        for i in range(8):
            fingerprint[f'mfcc_{i}'] = 0.0
        
        return fingerprint
    
    async def _fallback_process_async(self, input_data: Any, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Async wrapper for fallback processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._fallback_process_sync, input_data, metadata)
    
    def _fallback_process_sync(self, input_data: Any, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing with basic trend analysis."""
        try:
            # Extract video path
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
            else:
                video_path = str(input_data)
            
            # Simple trend assessment based on metadata
            content_features = self._extract_content_features(metadata or {})
            
            # Basic trending score calculation
            trending_score = 50.0  # Base score
            
            # Platform bonus
            if content_features.get('platform') == 'tiktok':
                trending_score += 20
            
            # Duration bonus
            duration = content_features.get('video_duration', 0)
            if 15 <= duration <= 60:
                trending_score += 15
            
            # Hashtag bonus
            if content_features.get('hashtag_count', 0) >= 5:
                trending_score += 10
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'trending_score': min(100.0, trending_score),
                'trend_category': self._categorize_trend(trending_score),
                'fallback_mode': True,
                'recommendations': [
                    "Use trending hashtags for better discoverability",
                    "Post during peak engagement hours (6-8 PM)",
                    "Keep content length between 15-60 seconds"
                ],
                'status': 'success'
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'error': str(e),
                'trending_score': 50.0,
                'trend_category': 'Unknown',
                'status': 'error'
            }
    
    def _get_processing_time(self) -> float:
        """Get processing time in seconds."""
        if self._start_time:
            return time.time() - self._start_time
        return 0.0
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config file is missing."""
        return {
            'system': {
                'id': '24',
                'name': 'Trend Analysis System',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'audio': {
                'sample_rate': 22050
            },
            'processing': {
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            },
            'analysis': {
                'trend_window_days': 7,
                'min_samples_for_trend': 10,
                'max_similar_results': 10,
                'trend_categories': {
                    'hot': 80,
                    'rising': 60,
                    'moderate': 40,
                    'emerging': 0
                }
            },
            'similarity': {
                'audio_threshold': 0.7,
                'content_threshold': 0.6
            },
            'clustering': {
                'n_clusters': 10,
                'pca_components': 5
            },
            'storage': {
                'max_entries': 1000,
                'retention_days': 30
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for trend analysis system."""
        return {
            'status': 'ready' if self.is_initialized else 'initializing',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'trend_database_size': len(self.audio_fingerprints),
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import matplotlib
            dependencies['matplotlib'] = True
        except ImportError:
            dependencies['matplotlib'] = False
        
        return dependencies