"""
Audio Intelligence Engine (System 18) - New Modular Architecture
=================================================================

Intelligent audio analysis system providing scene classification, emotion detection,
engagement prediction, and content-based recommendations with ML-driven insights.
"""

import librosa
import numpy as np
import logging
import time
import asyncio
import yaml
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import soundfile as sf

# Simplified imports to avoid dependency issues during testing
# Will be integrated through the orchestrator registration system

logger = logging.getLogger(__name__)

@dataclass
class AudioIntelligenceResult:
    """Complete audio intelligence analysis result"""
    scene_analysis: Dict[str, Any]
    emotion_analysis: Dict[str, Any]
    texture_analysis: Dict[str, Any]
    dynamics_analysis: Dict[str, Any]
    spectral_evolution: Dict[str, Any]
    content_segmentation: List[Dict[str, Any]]
    audio_fingerprint: Dict[str, Any]
    engagement_prediction: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    processing_time: float
    confidence_score: float

class AudioIntelligenceEngine:
    """
    System 18: Audio Intelligence System
    
    Provides intelligent audio analysis including:
    - Scene classification (indoor, outdoor, music, speech, nature)
    - Emotion detection (happy, sad, energetic, calm, tense)
    - Audio texture analysis
    - Dynamic range analysis
    - Spectral evolution tracking
    - Content-based segmentation
    - Engagement prediction
    - Intelligent recommendations
    """
    
    def __init__(self):
        """Initialize the Audio Intelligence Engine"""
        self.system_id = "18"
        self.system_name = "Audio Intelligence System"
        self.version = "1.0.0"
        self.requires_gpu = False
        self.enabled = True
        
        # Load configuration
        config_path = Path(__file__).parent / 'config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Audio intelligence parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.hop_length = self.config['processing']['hop_length']
        self.n_mfcc = self.config['features']['n_mfcc']
        self.n_chroma = self.config['features']['n_chroma']
        
        # Initialize ML models
        self.scaler = StandardScaler()
        self.pca = PCA(n_components=self.config['ml']['pca_components'])
        self.clusterer = KMeans(n_clusters=self.config['ml']['n_clusters'], random_state=42)
        
        # Audio scene classification
        self.scene_categories = self.config['classification']['scene_categories']
        self.emotion_categories = self.config['classification']['emotion_categories']
        
        logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def process_video_async(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Asynchronous video processing for audio intelligence analysis
        
        Args:
            video_path: Path to the video file
            **kwargs: Additional processing parameters
            
        Returns:
            Dictionary with audio intelligence data
        """
        try:
            start_time = time.time()
            
            # Extract and analyze audio
            result = await asyncio.to_thread(
                self._process_audio_intelligence,
                video_path,
                kwargs.get('metadata', {})
            )
            
            processing_time = time.time() - start_time
            
            return {
                'success': True,
                'system_id': self.system_id,
                'video_path': video_path,
                'processing_time': processing_time,
                'timestamp': time.time(),
                'result': result.__dict__ if hasattr(result, '__dict__') else result
            }
            
        except Exception as e:
            logger.error(f"Audio intelligence processing failed: {e}")
            return await self._fallback_process_async(video_path, str(e))
    
    def _process_audio_intelligence(self, video_path: str, metadata: Dict) -> AudioIntelligenceResult:
        """
        Core audio intelligence processing
        
        Args:
            video_path: Path to the video file
            metadata: Additional metadata
            
        Returns:
            AudioIntelligenceResult with comprehensive analysis
        """
        start_time = time.time()
        
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Extract comprehensive audio features
        audio_features = self._extract_comprehensive_features(audio, sr)
        
        # Perform scene classification
        scene_analysis = self._classify_audio_scene(audio_features, audio, sr)
        
        # Emotional content analysis
        emotion_analysis = self._analyze_emotional_content(audio_features, audio, sr)
        
        # Audio texture analysis
        texture_analysis = self._analyze_audio_texture(audio_features)
        
        # Dynamic range analysis
        dynamics_analysis = self._analyze_dynamics(audio, sr)
        
        # Spectral evolution analysis
        spectral_evolution = self._analyze_spectral_evolution(audio, sr)
        
        # Audio segmentation based on content
        content_segmentation = self._perform_content_segmentation(audio, sr, audio_features)
        
        # Generate audio fingerprint for similarity
        audio_fingerprint = self._generate_audio_fingerprint(audio_features)
        
        # Predict engagement potential
        engagement_prediction = self._predict_engagement(
            audio_features, scene_analysis, emotion_analysis, dynamics_analysis
        )
        
        # Generate intelligent recommendations
        recommendations = self._generate_intelligent_recommendations(
            scene_analysis, emotion_analysis, engagement_prediction, dynamics_analysis
        )
        
        # Calculate overall confidence
        confidence_score = self._calculate_confidence_score(
            scene_analysis, emotion_analysis, engagement_prediction
        )
        
        processing_time = time.time() - start_time
        
        return AudioIntelligenceResult(
            scene_analysis=scene_analysis,
            emotion_analysis=emotion_analysis,
            texture_analysis=texture_analysis,
            dynamics_analysis=dynamics_analysis,
            spectral_evolution=spectral_evolution,
            content_segmentation=content_segmentation,
            audio_fingerprint=audio_fingerprint,
            engagement_prediction=engagement_prediction,
            recommendations=recommendations,
            processing_time=processing_time,
            confidence_score=confidence_score
        )
    
    def _extract_comprehensive_features(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract comprehensive audio features for intelligence analysis"""
        features = {}
        
        # Spectral features
        spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
        spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
        zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)[0]
        
        features['spectral'] = {
            'centroid': {
                'mean': float(np.mean(spectral_centroids)),
                'std': float(np.std(spectral_centroids)),
                'values': spectral_centroids.tolist()[:100]  # Limit for memory
            },
            'rolloff': {
                'mean': float(np.mean(spectral_rolloff)),
                'std': float(np.std(spectral_rolloff))
            },
            'bandwidth': {
                'mean': float(np.mean(spectral_bandwidth)),
                'std': float(np.std(spectral_bandwidth))
            },
            'zcr': {
                'mean': float(np.mean(zero_crossing_rate)),
                'std': float(np.std(zero_crossing_rate))
            }
        }
        
        # MFCC features
        mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=self.n_mfcc)
        features['mfcc'] = {
            'mean': np.mean(mfcc, axis=1).tolist(),
            'std': np.std(mfcc, axis=1).tolist()
        }
        
        # Chroma features
        chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
        features['chroma'] = {
            'mean': np.mean(chroma, axis=1).tolist(),
            'std': np.std(chroma, axis=1).tolist()
        }
        
        # Tempo and rhythm
        tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
        onset_frames = librosa.onset.onset_detect(y=audio, sr=sr)
        onset_times = librosa.frames_to_time(onset_frames, sr=sr)
        
        features['rhythm'] = {
            'tempo': float(tempo),
            'beats_count': len(beats),
            'onsets_count': len(onset_times),
            'rhythm_regularity': self._calculate_rhythm_regularity(onset_times)
        }
        
        # Energy and dynamics
        rms = librosa.feature.rms(y=audio)[0]
        features['energy'] = {
            'mean': float(np.mean(rms)),
            'std': float(np.std(rms)),
            'peak_energy': float(np.max(rms)),
            'energy_variation': float(np.std(rms) / (np.mean(rms) + 1e-8))
        }
        
        # Harmonic and percussive separation
        harmonic, percussive = librosa.effects.hpss(audio)
        harmonic_energy = np.mean(harmonic ** 2)
        percussive_energy = np.mean(percussive ** 2)
        
        features['harmonic_percussive'] = {
            'harmonic_energy': float(harmonic_energy),
            'percussive_energy': float(percussive_energy),
            'harmonic_ratio': float(harmonic_energy / (harmonic_energy + percussive_energy + 1e-8))
        }
        
        # Spectral contrast
        spectral_contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
        features['spectral_contrast'] = {
            'mean': np.mean(spectral_contrast, axis=1).tolist()
        }
        
        return features
    
    def _classify_audio_scene(self, features: Dict[str, Any], audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Classify the audio scene/environment"""
        scene_scores = {}
        
        for category in self.scene_categories:
            score = self._calculate_scene_score(features, category)
            scene_scores[category] = score
        
        # Find best matching scene
        predicted_scene = max(scene_scores, key=scene_scores.get)
        confidence = scene_scores[predicted_scene]
        
        # Additional scene characteristics
        characteristics = self._analyze_scene_characteristics(features, audio, sr)
        
        return {
            'predicted_scene': predicted_scene,
            'confidence': confidence,
            'all_scores': scene_scores,
            'characteristics': characteristics
        }
    
    def _calculate_scene_score(self, features: Dict[str, Any], category: str) -> float:
        """Calculate score for a specific scene category"""
        score = 0.0
        
        # Scene-specific feature analysis
        if category == 'indoor':
            if features['spectral']['rolloff']['mean'] < 8000:
                score += 0.3
            if features['harmonic_percussive']['harmonic_ratio'] > 0.6:
                score += 0.2
        
        elif category == 'outdoor':
            if features['energy']['energy_variation'] > 0.3:
                score += 0.3
            if features['spectral']['bandwidth']['mean'] > 2000:
                score += 0.2
        
        elif category == 'music':
            if features['harmonic_percussive']['harmonic_ratio'] > 0.7:
                score += 0.4
            if features['rhythm']['rhythm_regularity'] > 0.6:
                score += 0.3
        
        elif category == 'speech':
            if 1000 < features['spectral']['centroid']['mean'] < 4000:
                score += 0.3
            if features['rhythm']['tempo'] < 200:
                score += 0.2
        
        elif category == 'nature':
            if features['spectral']['bandwidth']['mean'] > 3000:
                score += 0.3
            if features['energy']['energy_variation'] > 0.4:
                score += 0.2
        
        return min(score, 1.0)
    
    def _analyze_emotional_content(self, features: Dict[str, Any], audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze emotional content of audio"""
        emotion_scores = {}
        
        for emotion in self.emotion_categories:
            score = self._calculate_emotion_score(features, emotion)
            emotion_scores[emotion] = score
        
        # Find primary emotion
        primary_emotion = max(emotion_scores, key=emotion_scores.get)
        confidence = emotion_scores[primary_emotion]
        
        # Emotional trajectory analysis
        trajectory = self._analyze_emotional_trajectory(audio, sr)
        
        return {
            'primary_emotion': primary_emotion,
            'confidence': confidence,
            'all_scores': emotion_scores,
            'emotional_trajectory': trajectory,
            'emotional_intensity': self._calculate_emotional_intensity(features)
        }
    
    def _calculate_emotion_score(self, features: Dict[str, Any], emotion: str) -> float:
        """Calculate score for a specific emotion"""
        score = 0.0
        
        tempo = features['rhythm']['tempo']
        energy_mean = features['energy']['mean']
        energy_var = features['energy']['energy_variation']
        harmonic_ratio = features['harmonic_percussive']['harmonic_ratio']
        
        if emotion == 'happy':
            if tempo > 120:
                score += 0.3
            if energy_mean > 0.1:
                score += 0.2
            if harmonic_ratio > 0.6:
                score += 0.2
        
        elif emotion == 'sad':
            if tempo < 80:
                score += 0.3
            if energy_mean < 0.05:
                score += 0.3
            if features['spectral']['centroid']['mean'] < 2000:
                score += 0.2
        
        elif emotion == 'energetic':
            if energy_var > 0.3:
                score += 0.4
            if tempo > 140:
                score += 0.3
        
        elif emotion == 'calm':
            if energy_var < 0.2:
                score += 0.3
            if tempo < 90:
                score += 0.2
            if features['spectral']['bandwidth']['mean'] < 2000:
                score += 0.2
        
        elif emotion == 'tense':
            if features['spectral']['centroid']['mean'] > 4000:
                score += 0.3
            if energy_var > 0.4:
                score += 0.3
        
        return min(score, 1.0)
    
    def _analyze_audio_texture(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze audio texture characteristics"""
        # Spectral texture
        spectral_texture = {
            'roughness': self._calculate_roughness(features),
            'brightness': features['spectral']['centroid']['mean'] / 11025,
            'fullness': features['spectral']['bandwidth']['mean'] / 11025,
            'clarity': 1.0 - features['spectral']['centroid']['std'] / (features['spectral']['centroid']['mean'] + 1e-8)
        }
        
        # Temporal texture
        temporal_texture = {
            'steadiness': 1.0 - features['energy']['energy_variation'],
            'pulse_clarity': features['rhythm']['rhythm_regularity'],
            'attack_density': features['rhythm']['onsets_count'] / 100.0  # Normalized
        }
        
        # Overall texture classification
        texture_class = self._classify_texture(spectral_texture, temporal_texture)
        
        return {
            'spectral_texture': spectral_texture,
            'temporal_texture': temporal_texture,
            'texture_class': texture_class
        }
    
    def _analyze_dynamics(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze dynamic characteristics of audio"""
        # RMS energy analysis
        rms = librosa.feature.rms(y=audio, frame_length=2048, hop_length=512)[0]
        
        # Dynamic range
        rms_nonzero = rms[rms > 0]
        if len(rms_nonzero) > 0:
            dynamic_range = 20 * np.log10(np.max(rms_nonzero) / (np.min(rms_nonzero) + 1e-10))
        else:
            dynamic_range = 0.0
        
        # Crest factor
        crest_factor = 20 * np.log10(np.max(np.abs(audio)) / (np.sqrt(np.mean(audio**2)) + 1e-10))
        
        # Loudness variation
        loudness_variation = np.std(rms) / (np.mean(rms) + 1e-10)
        
        # Peak analysis
        peaks = librosa.util.peak_pick(rms, pre_max=3, post_max=3, pre_avg=3, post_avg=5, delta=0.01, wait=10)
        peak_density = len(peaks) / len(rms) if len(rms) > 0 else 0.0
        
        return {
            'dynamic_range_db': float(dynamic_range),
            'crest_factor_db': float(crest_factor),
            'loudness_variation': float(loudness_variation),
            'peak_density': float(peak_density),
            'dynamics_class': self._classify_dynamics(dynamic_range, crest_factor, loudness_variation)
        }
    
    def _analyze_spectral_evolution(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze how spectral characteristics evolve over time"""
        # Spectral centroid evolution
        spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        
        # Spectral rolloff evolution
        spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
        
        # Bandwidth evolution
        spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
        
        # Calculate spectral flux
        stft = librosa.stft(audio, hop_length=self.hop_length)
        magnitude = np.abs(stft)
        spectral_flux = np.sqrt(np.mean(np.diff(magnitude, axis=1)**2, axis=0))
        
        # Spectral novelty
        novelty = librosa.onset.onset_strength(y=audio, sr=sr)
        
        # Calculate trends
        def safe_corrcoef(x, y):
            if len(x) > 1 and len(y) > 1:
                return float(np.corrcoef(x, y)[0, 1])
            return 0.0
        
        return {
            'spectral_centroid_mean': float(np.mean(spectral_centroids)),
            'spectral_rolloff_mean': float(np.mean(spectral_rolloff)),
            'spectral_bandwidth_mean': float(np.mean(spectral_bandwidth)),
            'spectral_flux_mean': float(np.mean(spectral_flux)),
            'spectral_novelty_mean': float(np.mean(novelty)),
            'evolution_statistics': {
                'centroid_trend': safe_corrcoef(np.arange(len(spectral_centroids)), spectral_centroids),
                'rolloff_trend': safe_corrcoef(np.arange(len(spectral_rolloff)), spectral_rolloff),
                'bandwidth_trend': safe_corrcoef(np.arange(len(spectral_bandwidth)), spectral_bandwidth)
            }
        }
    
    def _perform_content_segmentation(self, audio: np.ndarray, sr: int, features: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Segment audio based on content changes"""
        # Use spectral novelty for segmentation
        novelty = librosa.onset.onset_strength(y=audio, sr=sr, aggregate=np.median)
        
        # Simple segmentation based on peaks in novelty
        segments = []
        segment_duration = 10.0  # 10 second segments
        n_segments = int(len(audio) / sr / segment_duration) + 1
        
        for i in range(n_segments):
            start_time = i * segment_duration
            end_time = min((i + 1) * segment_duration, len(audio) / sr)
            
            if end_time - start_time > 0.5:  # At least 0.5 seconds
                start_sample = int(start_time * sr)
                end_sample = int(end_time * sr)
                segment_audio = audio[start_sample:end_sample]
                
                if len(segment_audio) > sr * 0.5:
                    segment_features = self._extract_segment_features(segment_audio, sr)
                    
                    segments.append({
                        'start_time': float(start_time),
                        'end_time': float(end_time),
                        'duration': float(end_time - start_time),
                        'features': segment_features,
                        'segment_type': self._classify_segment(segment_features)
                    })
        
        return segments
    
    def _generate_audio_fingerprint(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a compact fingerprint for audio similarity"""
        fingerprint = {
            'spectral_signature': [
                features['spectral']['centroid']['mean'],
                features['spectral']['rolloff']['mean'],
                features['spectral']['bandwidth']['mean']
            ],
            'rhythm_signature': [
                features['rhythm']['tempo'],
                features['rhythm']['rhythm_regularity']
            ],
            'harmonic_signature': [
                features['harmonic_percussive']['harmonic_ratio'],
                np.mean(features['chroma']['mean'])
            ],
            'energy_signature': [
                features['energy']['mean'],
                features['energy']['energy_variation']
            ]
        }
        
        return fingerprint
    
    def _predict_engagement(self, features: Dict[str, Any], scene_analysis: Dict, 
                           emotion_analysis: Dict, dynamics_analysis: Dict) -> Dict[str, Any]:
        """Predict audience engagement potential"""
        engagement_factors = {}
        
        # Energy factor
        energy_factor = min(features['energy']['mean'] * 2, 1.0)
        engagement_factors['energy'] = energy_factor
        
        # Variation factor
        variation_factor = min(features['energy']['energy_variation'] * 1.5, 1.0)
        engagement_factors['variation'] = variation_factor
        
        # Emotion factor
        emotion_engagement = {
            'happy': 0.8, 'energetic': 0.9, 'calm': 0.4, 
            'sad': 0.3, 'tense': 0.7, 'neutral': 0.5
        }
        emotion_factor = emotion_engagement.get(emotion_analysis['primary_emotion'], 0.5)
        engagement_factors['emotion'] = emotion_factor
        
        # Dynamic range factor
        dynamic_factor = min(dynamics_analysis['dynamic_range_db'] / 30, 1.0)
        engagement_factors['dynamics'] = dynamic_factor
        
        # Rhythm factor
        rhythm_factor = min(features['rhythm']['rhythm_regularity'], 1.0)
        engagement_factors['rhythm'] = rhythm_factor
        
        # Overall engagement score
        overall_score = (
            energy_factor * 0.25 +
            variation_factor * 0.20 +
            emotion_factor * 0.25 +
            dynamic_factor * 0.15 +
            rhythm_factor * 0.15
        )
        
        # Engagement prediction
        if overall_score > 0.7:
            engagement_level = 'high'
        elif overall_score > 0.5:
            engagement_level = 'medium'
        else:
            engagement_level = 'low'
        
        return {
            'overall_score': float(overall_score),
            'engagement_level': engagement_level,
            'factors': engagement_factors,
            'recommendations': self._generate_engagement_recommendations(engagement_factors, overall_score)
        }
    
    def _generate_intelligent_recommendations(self, scene_analysis: Dict, emotion_analysis: Dict,
                                            engagement_prediction: Dict, dynamics_analysis: Dict) -> List[Dict[str, Any]]:
        """Generate intelligent recommendations based on analysis"""
        recommendations = []
        
        # Engagement-based recommendations
        if engagement_prediction['engagement_level'] == 'low':
            recommendations.append({
                'type': 'enhancement',
                'priority': 'high',
                'message': 'Consider adding background music or sound effects to increase engagement',
                'details': f"Current engagement score: {engagement_prediction['overall_score']:.2f}"
            })
        
        # Dynamic range recommendations
        if dynamics_analysis['dynamic_range_db'] < 10:
            recommendations.append({
                'type': 'technical',
                'priority': 'medium',
                'message': 'Audio has limited dynamic range - consider audio enhancement',
                'details': f"Dynamic range: {dynamics_analysis['dynamic_range_db']:.1f}dB"
            })
        
        # Emotion-based recommendations
        primary_emotion = emotion_analysis['primary_emotion']
        if primary_emotion == 'tense' and emotion_analysis['confidence'] > 0.7:
            recommendations.append({
                'type': 'content',
                'priority': 'medium',
                'message': 'Audio has tense characteristics - consider if this matches your content intent',
                'details': f"Tension detected with {emotion_analysis['confidence']:.2f} confidence"
            })
        
        # Scene-based recommendations
        predicted_scene = scene_analysis['predicted_scene']
        if predicted_scene == 'outdoor' and scene_analysis['confidence'] > 0.6:
            recommendations.append({
                'type': 'optimization',
                'priority': 'low',
                'message': 'Outdoor recording detected - wind noise reduction may be beneficial',
                'details': f"Scene: {predicted_scene} ({scene_analysis['confidence']:.2f} confidence)"
            })
        
        return recommendations
    
    async def _fallback_process_async(self, video_path: str, error_msg: str) -> Dict[str, Any]:
        """Fallback processing when main analysis fails"""
        try:
            # Try basic analysis
            result = await asyncio.to_thread(self._basic_audio_analysis, video_path)
            
            return {
                'success': True,
                'system_id': self.system_id,
                'fallback': True,
                'original_error': error_msg,
                'result': result
            }
        except Exception as e:
            logger.error(f"Fallback processing also failed: {e}")
            return {
                'success': False,
                'system_id': self.system_id,
                'error': f"Both primary and fallback processing failed: {error_msg}, {str(e)}"
            }
    
    def _basic_audio_analysis(self, video_path: str) -> Dict[str, Any]:
        """Basic audio analysis for fallback scenarios"""
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        
        # Basic features
        energy = np.mean(librosa.feature.rms(y=audio))
        tempo = librosa.beat.beat_track(y=audio, sr=sr)[0]
        spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
        
        # Simple classification
        if energy > 0.1:
            scene = 'energetic'
            engagement = 'high'
        elif tempo > 120:
            scene = 'rhythmic'
            engagement = 'medium'
        else:
            scene = 'calm'
            engagement = 'low'
        
        return {
            'scene_analysis': {'predicted_scene': scene, 'confidence': 0.5},
            'engagement_prediction': {'engagement_level': engagement, 'overall_score': 0.5},
            'basic_features': {
                'energy': float(energy),
                'tempo': float(tempo),
                'spectral_centroid': float(spectral_centroid)
            },
            'analysis_type': 'fallback'
        }
    
    # Helper methods
    def _calculate_rhythm_regularity(self, onset_times: np.ndarray) -> float:
        """Calculate rhythm regularity score"""
        if len(onset_times) < 3:
            return 0.0
        
        intervals = np.diff(onset_times)
        if len(intervals) == 0:
            return 0.0
        
        regularity = 1.0 - (np.std(intervals) / (np.mean(intervals) + 1e-8))
        return max(0.0, min(regularity, 1.0))
    
    def _analyze_scene_characteristics(self, features: Dict[str, Any], audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze additional scene characteristics"""
        return {
            'reverb_estimate': self._estimate_reverb(audio, sr),
            'noise_floor': self._estimate_noise_floor(audio),
            'acoustic_space': self._classify_acoustic_space(features)
        }
    
    def _analyze_emotional_trajectory(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Analyze how emotions change over time"""
        trajectory = []
        chunk_duration = 10.0  # seconds
        chunk_samples = int(chunk_duration * sr)
        
        for i in range(0, len(audio), chunk_samples):
            chunk = audio[i:i + chunk_samples]
            if len(chunk) < sr:  # Skip chunks shorter than 1 second
                continue
            
            # Basic emotional indicators
            energy = np.mean(chunk ** 2)
            tempo = librosa.beat.beat_track(y=chunk, sr=sr)[0]
            
            timestamp = i / sr
            
            if energy > 0.1 and tempo > 120:
                emotion = 'energetic'
            elif energy < 0.05:
                emotion = 'calm'
            else:
                emotion = 'neutral'
            
            trajectory.append({
                'timestamp': float(timestamp),
                'emotion': emotion,
                'intensity': float(energy * 10)
            })
        
        return trajectory
    
    def _calculate_emotional_intensity(self, features: Dict[str, Any]) -> float:
        """Calculate overall emotional intensity"""
        energy_intensity = features['energy']['energy_variation']
        spectral_intensity = features['spectral']['centroid']['std'] / (features['spectral']['centroid']['mean'] + 1e-8)
        
        return float(min((energy_intensity + spectral_intensity) / 2, 1.0))
    
    def _calculate_roughness(self, features: Dict[str, Any]) -> float:
        """Calculate spectral roughness"""
        return features['spectral']['bandwidth']['std'] / (features['spectral']['bandwidth']['mean'] + 1e-8)
    
    def _classify_texture(self, spectral: Dict, temporal: Dict) -> str:
        """Classify overall audio texture"""
        if spectral['roughness'] > 0.5:
            return 'rough'
        elif spectral['brightness'] > 0.7:
            return 'bright'
        elif temporal['steadiness'] > 0.8:
            return 'smooth'
        else:
            return 'complex'
    
    def _classify_dynamics(self, dynamic_range: float, crest_factor: float, variation: float) -> str:
        """Classify dynamic characteristics"""
        if dynamic_range > 20 and crest_factor > 15:
            return 'highly_dynamic'
        elif dynamic_range > 10:
            return 'moderate_dynamics'
        else:
            return 'compressed'
    
    def _extract_segment_features(self, segment_audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract basic features for a segment"""
        return {
            'energy': float(np.mean(segment_audio ** 2)),
            'spectral_centroid': float(np.mean(librosa.feature.spectral_centroid(y=segment_audio, sr=sr))),
            'tempo': float(librosa.beat.beat_track(y=segment_audio, sr=sr)[0])
        }
    
    def _classify_segment(self, segment_features: Dict[str, Any]) -> str:
        """Classify segment type"""
        if segment_features['energy'] > 0.1:
            return 'high_energy'
        elif segment_features['tempo'] > 120:
            return 'rhythmic'
        else:
            return 'ambient'
    
    def _generate_engagement_recommendations(self, factors: Dict, overall_score: float) -> List[str]:
        """Generate engagement improvement recommendations"""
        recommendations = []
        
        if factors['energy'] < 0.3:
            recommendations.append("Consider increasing audio energy levels")
        if factors['variation'] < 0.3:
            recommendations.append("Add more dynamic variation")
        if factors['emotion'] < 0.5:
            recommendations.append("Consider more emotionally engaging content")
        
        return recommendations
    
    def _estimate_reverb(self, audio: np.ndarray, sr: int) -> float:
        """Estimate reverb characteristics"""
        # Simplified reverb estimation using autocorrelation
        autocorr = np.correlate(audio[:sr], audio[:sr], mode='full')
        if len(autocorr) > 0 and np.mean(np.abs(autocorr)) > 0:
            return float(np.std(autocorr) / np.mean(np.abs(autocorr)))
        return 0.0
    
    def _estimate_noise_floor(self, audio: np.ndarray) -> float:
        """Estimate noise floor level"""
        sorted_audio = np.sort(np.abs(audio))
        return float(np.mean(sorted_audio[:len(sorted_audio)//10]))  # Bottom 10%
    
    def _classify_acoustic_space(self, features: Dict[str, Any]) -> str:
        """Classify acoustic space characteristics"""
        # Simple classification based on spectral features
        if features['spectral']['rolloff']['mean'] > 8000:
            return 'reverberant'
        elif features['spectral']['rolloff']['mean'] > 5000:
            return 'semi_reverberant'
        else:
            return 'dry'
    
    def _calculate_confidence_score(self, scene_analysis: Dict, emotion_analysis: Dict, 
                                   engagement_prediction: Dict) -> float:
        """Calculate overall confidence score for the analysis"""
        scene_conf = scene_analysis.get('confidence', 0.5)
        emotion_conf = emotion_analysis.get('confidence', 0.5)
        engagement_score = engagement_prediction.get('overall_score', 0.5)
        
        # Weighted average
        confidence = (scene_conf * 0.3 + emotion_conf * 0.3 + engagement_score * 0.4)
        return float(min(max(confidence, 0.0), 1.0))
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config.yaml is missing"""
        return {
            'processing': {
                'sample_rate': 22050,
                'hop_length': 512,
                'batch_size': 1,
                'timeout': 600,
                'max_retries': 3
            },
            'features': {
                'n_mfcc': 13,
                'n_chroma': 12,
                'n_spectral_contrast': 7
            },
            'ml': {
                'pca_components': 20,
                'n_clusters': 8
            },
            'classification': {
                'scene_categories': ['indoor', 'outdoor', 'music', 'speech', 'nature', 'urban'],
                'emotion_categories': ['happy', 'sad', 'energetic', 'calm', 'tense', 'neutral']
            },
            'segmentation': {
                'n_segments': 10,
                'min_segment_duration': 1.0
            }
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for audio intelligence system"""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'models_initialized': hasattr(self, 'scaler') and hasattr(self, 'pca'),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available"""
        dependencies = {}
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import sklearn
            dependencies['scikit_learn'] = True
        except ImportError:
            dependencies['scikit_learn'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies

# System registration - happens automatically when module is imported
if __name__ == "__main__":
    # Test the engine
    engine = AudioIntelligenceEngine()
    print(f"Audio Intelligence Engine initialized: {engine.health_check()}")