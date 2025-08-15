"""
Fallback Audio Intelligence Processor
=====================================

Simplified audio intelligence for fallback scenarios when the main system fails.
Provides basic audio analysis using minimal dependencies and simple heuristics.
"""

import librosa
import numpy as np
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

class FallbackAudioIntelligenceProcessor:
    """Simplified audio intelligence for fallback scenarios"""
    
    def __init__(self):
        """Initialize fallback processor with minimal configuration"""
        self.sample_rate = 22050
        self.hop_length = 512
        
        # Simple classification thresholds
        self.energy_thresholds = {
            'high': 0.1,
            'medium': 0.05,
            'low': 0.0
        }
        
        self.tempo_thresholds = {
            'fast': 140,
            'medium': 90,
            'slow': 0
        }
        
        logger.info("Initialized FallbackAudioIntelligenceProcessor")
    
    def process_audio(self, audio_path: str) -> Dict[str, Any]:
        """
        Basic audio intelligence when main system fails
        
        Args:
            audio_path: Path to the audio/video file
            
        Returns:
            Dictionary with basic audio intelligence results
        """
        try:
            # Load audio
            if not Path(audio_path).exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            
            audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            if duration < 0.1:  # Too short
                return self._create_minimal_result("Audio too short for analysis")
            
            # Extract basic features
            basic_features = self._extract_basic_features(audio, sr)
            
            # Simple scene classification
            scene_analysis = self._classify_scene_simple(basic_features)
            
            # Basic emotion detection
            emotion_analysis = self._detect_emotion_simple(basic_features)
            
            # Simple engagement prediction
            engagement_prediction = self._predict_engagement_simple(basic_features)
            
            # Generate basic recommendations
            recommendations = self._generate_simple_recommendations(
                basic_features, scene_analysis, emotion_analysis
            )
            
            return {
                'system_id': '18',
                'analysis_type': 'fallback',
                'duration': float(duration),
                'scene_analysis': scene_analysis,
                'emotion_analysis': emotion_analysis,
                'engagement_prediction': engagement_prediction,
                'basic_features': basic_features,
                'recommendations': recommendations,
                'confidence_score': 0.4,  # Lower confidence for fallback
                'success': True
            }
            
        except Exception as e:
            logger.error(f"Fallback audio processing failed: {e}")
            return self._create_error_result(str(e))
    
    def _extract_basic_features(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract basic audio features with minimal processing"""
        features = {}
        
        try:
            # Energy (RMS)
            rms = librosa.feature.rms(y=audio)[0]
            features['energy'] = {
                'mean': float(np.mean(rms)),
                'std': float(np.std(rms)),
                'max': float(np.max(rms)),
                'variation': float(np.std(rms) / (np.mean(rms) + 1e-8))
            }
            
            # Tempo
            tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)
            features['tempo'] = float(tempo)
            
            # Spectral centroid
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            features['spectral_centroid'] = {
                'mean': float(np.mean(spectral_centroid)),
                'std': float(np.std(spectral_centroid))
            }
            
            # Zero crossing rate
            zcr = librosa.feature.zero_crossing_rate(audio)[0]
            features['zero_crossing_rate'] = {
                'mean': float(np.mean(zcr)),
                'std': float(np.std(zcr))
            }
            
            # Spectral rolloff
            rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            features['spectral_rolloff'] = {
                'mean': float(np.mean(rolloff)),
                'std': float(np.std(rolloff))
            }
            
            # Basic MFCC (just first few coefficients)
            mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=5)
            features['mfcc'] = {
                'mean': np.mean(mfcc, axis=1).tolist(),
                'std': np.std(mfcc, axis=1).tolist()
            }
            
        except Exception as e:
            logger.warning(f"Feature extraction error, using minimal features: {e}")
            # Minimal features if advanced extraction fails
            features = {
                'energy': {'mean': float(np.mean(audio**2)), 'variation': 0.5},
                'tempo': 120.0,
                'spectral_centroid': {'mean': 2000.0},
                'basic_analysis': True
            }
        
        return features
    
    def _classify_scene_simple(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Simple scene classification using basic heuristics"""
        scene_scores = {
            'music': 0.0,
            'speech': 0.0,
            'outdoor': 0.0,
            'indoor': 0.0,
            'nature': 0.0,
            'urban': 0.0
        }
        
        energy_mean = features.get('energy', {}).get('mean', 0.0)
        tempo = features.get('tempo', 120.0)
        spectral_centroid = features.get('spectral_centroid', {}).get('mean', 2000.0)
        zcr_mean = features.get('zero_crossing_rate', {}).get('mean', 0.1)
        
        # Music detection
        if tempo > 60 and tempo < 200 and energy_mean > 0.01:
            scene_scores['music'] = min(0.8, energy_mean * 5)
        
        # Speech detection
        if 1000 < spectral_centroid < 4000 and zcr_mean > 0.1:
            scene_scores['speech'] = 0.7
        
        # Outdoor/Nature detection (higher energy variation, broader spectrum)
        energy_var = features.get('energy', {}).get('variation', 0.0)
        if energy_var > 0.3 and spectral_centroid > 3000:
            scene_scores['outdoor'] = 0.6
            scene_scores['nature'] = 0.5
        
        # Indoor detection (more controlled acoustics)
        if energy_var < 0.2 and spectral_centroid < 3000:
            scene_scores['indoor'] = 0.6
        
        # Urban detection (mid-range characteristics)
        if 100 < tempo < 150 and 2000 < spectral_centroid < 5000:
            scene_scores['urban'] = 0.5
        
        # Find best match
        predicted_scene = max(scene_scores, key=scene_scores.get)
        confidence = scene_scores[predicted_scene]
        
        # Ensure minimum confidence
        if confidence < 0.3:
            predicted_scene = 'unknown'
            confidence = 0.3
        
        return {
            'predicted_scene': predicted_scene,
            'confidence': confidence,
            'all_scores': scene_scores,
            'method': 'heuristic'
        }
    
    def _detect_emotion_simple(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Simple emotion detection using basic audio characteristics"""
        emotion_scores = {
            'happy': 0.0,
            'sad': 0.0,
            'energetic': 0.0,
            'calm': 0.0,
            'tense': 0.0,
            'neutral': 0.5  # Default baseline
        }
        
        energy_mean = features.get('energy', {}).get('mean', 0.0)
        energy_var = features.get('energy', {}).get('variation', 0.0)
        tempo = features.get('tempo', 120.0)
        spectral_centroid = features.get('spectral_centroid', {}).get('mean', 2000.0)
        
        # Happy: High energy, moderate to fast tempo
        if energy_mean > 0.05 and tempo > 120:
            emotion_scores['happy'] = min(0.8, energy_mean * 8 + (tempo - 120) / 100)
        
        # Sad: Low energy, slow tempo, low spectral centroid
        if energy_mean < 0.03 and tempo < 80 and spectral_centroid < 2000:
            emotion_scores['sad'] = 0.7
        
        # Energetic: High energy variation, fast tempo
        if energy_var > 0.3 and tempo > 140:
            emotion_scores['energetic'] = min(0.9, energy_var * 2 + (tempo - 140) / 60)
        
        # Calm: Low energy variation, slow tempo
        if energy_var < 0.2 and tempo < 90:
            emotion_scores['calm'] = min(0.8, (90 - tempo) / 90 + (0.2 - energy_var) * 3)
        
        # Tense: High spectral centroid, moderate energy variation
        if spectral_centroid > 4000 and energy_var > 0.25:
            emotion_scores['tense'] = min(0.7, (spectral_centroid - 4000) / 2000 + energy_var)
        
        # Find primary emotion
        primary_emotion = max(emotion_scores, key=emotion_scores.get)
        confidence = emotion_scores[primary_emotion]
        
        # Calculate emotional intensity
        intensity = min(1.0, (energy_mean * 5 + energy_var * 3) / 2)
        
        return {
            'primary_emotion': primary_emotion,
            'confidence': confidence,
            'all_scores': emotion_scores,
            'emotional_intensity': intensity,
            'method': 'heuristic'
        }
    
    def _predict_engagement_simple(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Simple engagement prediction based on basic metrics"""
        energy_mean = features.get('energy', {}).get('mean', 0.0)
        energy_var = features.get('energy', {}).get('variation', 0.0)
        tempo = features.get('tempo', 120.0)
        
        # Engagement factors
        energy_factor = min(energy_mean * 10, 1.0)  # 0-1 scale
        variation_factor = min(energy_var * 2, 1.0)  # 0-1 scale
        tempo_factor = min(abs(tempo - 120) / 60, 1.0)  # Deviation from ideal tempo
        
        # Overall engagement score
        engagement_score = (energy_factor * 0.4 + variation_factor * 0.4 + tempo_factor * 0.2)
        
        # Classify engagement level
        if engagement_score > 0.7:
            engagement_level = 'high'
        elif engagement_score > 0.4:
            engagement_level = 'medium'
        else:
            engagement_level = 'low'
        
        return {
            'overall_score': float(engagement_score),
            'engagement_level': engagement_level,
            'factors': {
                'energy': energy_factor,
                'variation': variation_factor,
                'tempo': tempo_factor
            },
            'method': 'heuristic'
        }
    
    def _generate_simple_recommendations(self, features: Dict[str, Any], 
                                       scene_analysis: Dict, emotion_analysis: Dict) -> List[Dict[str, Any]]:
        """Generate basic recommendations based on simple analysis"""
        recommendations = []
        
        energy_mean = features.get('energy', {}).get('mean', 0.0)
        energy_var = features.get('energy', {}).get('variation', 0.0)
        
        # Energy-based recommendations
        if energy_mean < 0.01:
            recommendations.append({
                'type': 'technical',
                'priority': 'high',
                'message': 'Audio energy is very low - check microphone levels',
                'category': 'audio_quality'
            })
        
        # Variation-based recommendations
        if energy_var < 0.1:
            recommendations.append({
                'type': 'content',
                'priority': 'medium',
                'message': 'Audio lacks variation - consider adding music or varying delivery',
                'category': 'engagement'
            })
        
        # Scene-based recommendations
        if scene_analysis.get('predicted_scene') == 'outdoor' and scene_analysis.get('confidence', 0) > 0.5:
            recommendations.append({
                'type': 'technical',
                'priority': 'medium',
                'message': 'Outdoor recording detected - consider wind noise reduction',
                'category': 'audio_enhancement'
            })
        
        # Emotion-based recommendations
        primary_emotion = emotion_analysis.get('primary_emotion', 'neutral')
        if primary_emotion == 'sad' and emotion_analysis.get('confidence', 0) > 0.6:
            recommendations.append({
                'type': 'content',
                'priority': 'low',
                'message': 'Content has sad emotional tone - ensure this matches your intent',
                'category': 'emotional_impact'
            })
        
        return recommendations
    
    def _create_minimal_result(self, message: str) -> Dict[str, Any]:
        """Create minimal result when analysis cannot proceed"""
        return {
            'system_id': '18',
            'analysis_type': 'minimal',
            'message': message,
            'scene_analysis': {'predicted_scene': 'unknown', 'confidence': 0.0},
            'emotion_analysis': {'primary_emotion': 'neutral', 'confidence': 0.0},
            'engagement_prediction': {'engagement_level': 'unknown', 'overall_score': 0.0},
            'success': False
        }
    
    def _create_error_result(self, error_message: str) -> Dict[str, Any]:
        """Create error result when processing completely fails"""
        return {
            'system_id': '18',
            'analysis_type': 'error',
            'error': error_message,
            'success': False,
            'recommendations': [
                {
                    'type': 'technical',
                    'priority': 'high',
                    'message': 'Audio analysis failed - check file format and integrity',
                    'category': 'system_error'
                }
            ]
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check if fallback processor is ready"""
        try:
            # Test basic librosa functionality
            test_audio = np.random.randn(1000)
            _ = librosa.feature.rms(y=test_audio)
            
            return {
                'status': 'ready',
                'processor': 'fallback',
                'dependencies_ok': True,
                'test_passed': True
            }
        except Exception as e:
            return {
                'status': 'error',
                'processor': 'fallback',
                'dependencies_ok': False,
                'error': str(e)
            }

# Standalone test
if __name__ == "__main__":
    processor = FallbackAudioIntelligenceProcessor()
    health = processor.health_check()
    print(f"Fallback processor health: {health}")