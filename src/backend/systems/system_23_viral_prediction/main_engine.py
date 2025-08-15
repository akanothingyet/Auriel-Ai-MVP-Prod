"""
System 23: Viral Prediction Engine
Predicts viral potential of video content using ML models
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Optional
import yaml
import os
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import librosa
import time
from pathlib import Path
import sys
import asyncio

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

logger = logging.getLogger(__name__)

class ViralPredictionEngine(BaseAIEngine):
    def __init__(self):
        super().__init__(engine_name="Viral Prediction Engine")
        self.system_id = "23"
        self.system_name = "Viral Prediction Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Viral prediction parameters
        self.feature_weights = self.config['prediction']['feature_weights']
        self.viral_threshold = self.config['prediction']['viral_threshold']
        self.sample_rate = self.config['audio']['sample_rate']
        
        # Initialize models
        self.scaler = StandardScaler()
        self.rf_model = RandomForestRegressor(
            n_estimators=self.config['models']['random_forest']['n_estimators'],
            random_state=42
        )
        self.xgb_model = xgb.XGBRegressor(
            n_estimators=self.config['models']['xgboost']['n_estimators'],
            learning_rate=self.config['models']['xgboost']['learning_rate'],
            random_state=42
        )
        
        self.models_trained = False
        self._load_pretrained_models()
        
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
            import librosa
            import pandas
            import sklearn
            import xgboost
            
            # Try to load pretrained models if available
            self._load_pretrained_models()
            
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
            ProcessingResult with viral prediction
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
            
            # Process video for viral prediction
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
                confidence_score=result.get('prediction_confidence', 0.5)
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
        
        # Extract features from audio
        audio_features = self._extract_audio_features(video_path)
        
        # Extract metadata features
        metadata_features = self._extract_metadata_features(metadata or {})
        
        # Combine all features
        combined_features = {**audio_features, **metadata_features}
        
        # Make prediction
        prediction_results = self._predict_viral_potential(combined_features)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'viral_score': prediction_results['viral_score'],
            'viral_probability': prediction_results['viral_probability'],
            'prediction_confidence': prediction_results['confidence'],
            'viral_category': prediction_results['category'],
            'key_factors': prediction_results['key_factors'],
            'recommendations': prediction_results['recommendations'],
            'feature_importance': prediction_results['feature_importance'],
            'processing_time': self._get_processing_time(),
            'status': 'success'
        }
        
        return result
    
    def _extract_audio_features(self, video_path: str) -> Dict[str, float]:
        """Extract audio features relevant to viral potential."""
        try:
            # Load audio
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            features = {}
            
            # Energy and dynamics
            rms = librosa.feature.rms(y=audio)[0]
            features['energy_mean'] = float(np.mean(rms))
            features['energy_std'] = float(np.std(rms))
            features['energy_max'] = float(np.max(rms))
            
            # Spectral features
            spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            features['spectral_centroid_mean'] = float(np.mean(spectral_centroids))
            features['spectral_centroid_std'] = float(np.std(spectral_centroids))
            
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            features['spectral_rolloff_mean'] = float(np.mean(spectral_rolloff))
            
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)[0]
            features['zero_crossing_rate_mean'] = float(np.mean(zero_crossing_rate))
            
            # MFCCs for timbral characteristics
            mfccs = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
            for i in range(13):
                features[f'mfcc_{i}_mean'] = float(np.mean(mfccs[i]))
                features[f'mfcc_{i}_std'] = float(np.std(mfccs[i]))
            
            # Tempo and rhythm
            tempo, beats = librosa.beat.beat_track(y=audio, sr=sr)
            features['tempo'] = float(tempo)
            features['beat_strength'] = float(np.mean(librosa.util.sync(rms, beats)))
            
            # Chroma features (harmonic content)
            chroma = librosa.feature.chroma_stft(y=audio, sr=sr)
            features['chroma_deviation'] = float(np.std(np.mean(chroma, axis=1)))
            features['chroma_energy'] = float(np.sum(chroma))
            
            # Spectral contrast
            contrast = librosa.feature.spectral_contrast(y=audio, sr=sr)
            features['spectral_contrast_mean'] = float(np.mean(contrast))
            
            # Audio quality indicators
            features['duration'] = duration
            features['dynamic_range'] = float(20 * np.log10(np.max(np.abs(audio)) / (np.mean(rms) + 1e-10)))
            
            return features
            
        except Exception as e:
            self.logger.error(f"Audio feature extraction failed: {e}")
            return self._get_default_audio_features()
    
    def _extract_metadata_features(self, metadata: Dict[str, Any]) -> Dict[str, float]:
        """Extract features from video metadata."""
        features = {}
        
        # Video properties
        features['video_duration'] = float(metadata.get('duration', 0))
        features['video_width'] = float(metadata.get('width', 1920))
        features['video_height'] = float(metadata.get('height', 1080))
        features['aspect_ratio'] = features['video_width'] / max(features['video_height'], 1)
        
        # Content indicators
        features['has_music'] = float(metadata.get('has_music', False))
        features['has_speech'] = float(metadata.get('has_speech', False))
        features['has_effects'] = float(metadata.get('has_effects', False))
        
        # Timing features
        features['upload_hour'] = float(metadata.get('upload_time', {}).get('hour', 12))
        features['upload_day_of_week'] = float(metadata.get('upload_time', {}).get('day_of_week', 1))
        
        # Platform-specific features
        features['platform_tiktok'] = float(metadata.get('platform', '') == 'tiktok')
        features['platform_instagram'] = float(metadata.get('platform', '') == 'instagram')
        features['platform_youtube'] = float(metadata.get('platform', '') == 'youtube')
        
        # Content category (encoded)
        category_encoding = {
            'music': 1.0, 'dance': 2.0, 'comedy': 3.0, 'education': 4.0,
            'lifestyle': 5.0, 'food': 6.0, 'travel': 7.0, 'gaming': 8.0,
            'sports': 9.0, 'other': 0.0
        }
        features['content_category'] = category_encoding.get(metadata.get('category', 'other'), 0.0)
        
        # Engagement predictors
        features['hashtag_count'] = float(len(metadata.get('hashtags', [])))
        features['description_length'] = float(len(metadata.get('description', '')))
        features['has_trending_sounds'] = float(metadata.get('has_trending_sounds', False))
        
        return features
    
    def _predict_viral_potential(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Predict viral potential using trained models."""
        # Convert features to array
        feature_array = self._features_to_array(features)
        
        if self.models_trained:
            # Use trained models
            try:
                rf_prediction = self.rf_model.predict([feature_array])[0]
                xgb_prediction = self.xgb_model.predict([feature_array])[0]
                
                # Ensemble prediction (weighted average)
                viral_score = (rf_prediction * 0.6 + xgb_prediction * 0.4)
            except:
                # Fall back to rule-based if models fail
                viral_score = self._rule_based_prediction(features)
            
            # Get feature importance
            feature_importance = self._get_feature_importance(features)
            
        else:
            # Use rule-based prediction as fallback
            viral_score = self._rule_based_prediction(features)
            feature_importance = self._get_rule_based_importance(features)
        
        # Normalize score to 0-100 range
        viral_score = max(0, min(100, viral_score))
        
        # Calculate probability and confidence
        viral_probability = viral_score / 100.0
        confidence = self._calculate_confidence(features, viral_score)
        
        # Categorize prediction
        category = self._categorize_prediction(viral_score)
        
        # Identify key factors
        key_factors = self._identify_key_factors(feature_importance, features)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(features, viral_score)
        
        return {
            'viral_score': float(viral_score),
            'viral_probability': float(viral_probability),
            'confidence': float(confidence),
            'category': category,
            'key_factors': key_factors,
            'recommendations': recommendations,
            'feature_importance': feature_importance
        }
    
    def _features_to_array(self, features: Dict[str, float]) -> np.ndarray:
        """Convert feature dict to numpy array."""
        # Define expected feature order
        expected_features = [
            'energy_mean', 'energy_std', 'spectral_centroid_mean', 'tempo',
            'duration', 'video_duration', 'aspect_ratio', 'has_music',
            'has_speech', 'platform_tiktok', 'hashtag_count', 'content_category'
        ]
        
        # Add MFCC features
        for i in range(13):
            expected_features.extend([f'mfcc_{i}_mean', f'mfcc_{i}_std'])
        
        # Create array with default values
        feature_array = []
        for feature_name in expected_features:
            feature_array.append(features.get(feature_name, 0.0))
        
        return np.array(feature_array)
    
    def _rule_based_prediction(self, features: Dict[str, float]) -> float:
        """Rule-based viral prediction as fallback."""
        score = 50.0  # Base score
        
        # Audio quality factors
        if features.get('energy_mean', 0) > 0.3:
            score += 15
        if features.get('tempo', 0) > 120:
            score += 10
        if 80 < features.get('tempo', 0) < 140:  # Good dance tempo
            score += 5
        
        # Duration factors
        duration = features.get('video_duration', features.get('duration', 0))
        if 15 <= duration <= 60:  # Optimal duration
            score += 20
        elif duration < 15:
            score -= 10
        elif duration > 180:
            score -= 15
        
        # Content factors
        if features.get('has_music', 0):
            score += 15
        if features.get('platform_tiktok', 0):
            score += 10
        if features.get('hashtag_count', 0) > 5:
            score += 5
        
        # Category bonuses
        if features.get('content_category', 0) in [1.0, 2.0, 3.0]:  # Music, dance, comedy
            score += 10
        
        return score
    
    def _get_feature_importance(self, features: Dict[str, float]) -> Dict[str, float]:
        """Get feature importance from trained models."""
        if self.models_trained and hasattr(self.rf_model, 'feature_importances_'):
            try:
                # Get feature names and importance
                feature_names = list(features.keys())[:len(self.rf_model.feature_importances_)]
                importances = self.rf_model.feature_importances_
                
                # Create importance dict
                importance_dict = {}
                for name, importance in zip(feature_names, importances):
                    importance_dict[name] = float(importance)
                
                return importance_dict
            except:
                return self._get_rule_based_importance(features)
        else:
            return self._get_rule_based_importance(features)
    
    def _get_rule_based_importance(self, features: Dict[str, float]) -> Dict[str, float]:
        """Get rule-based feature importance."""
        return {
            'tempo': 0.15,
            'energy_mean': 0.12,
            'video_duration': 0.10,
            'has_music': 0.10,
            'platform_tiktok': 0.08,
            'content_category': 0.08,
            'hashtag_count': 0.06,
            'spectral_centroid_mean': 0.05,
            'has_speech': 0.04,
            'aspect_ratio': 0.03
        }
    
    def _calculate_confidence(self, features: Dict[str, float], viral_score: float) -> float:
        """Calculate prediction confidence."""
        confidence = 0.5  # Base confidence (lower for rule-based)
        
        # Increase confidence if we have key features
        if features.get('has_music', 0):
            confidence += 0.1
        if features.get('tempo', 0) > 0:
            confidence += 0.1
        if features.get('video_duration', 0) > 0:
            confidence += 0.1
        
        # Adjust based on score extremes (more confident about clear cases)
        if viral_score > 80 or viral_score < 20:
            confidence += 0.1
        
        # Increase confidence if models are trained
        if self.models_trained:
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _categorize_prediction(self, score: float) -> str:
        """Categorize viral prediction."""
        if score >= 80:
            return "High Viral Potential"
        elif score >= 60:
            return "Medium Viral Potential"
        elif score >= 40:
            return "Low-Medium Viral Potential"
        elif score >= 20:
            return "Low Viral Potential"
        else:
            return "Very Low Viral Potential"
    
    def _identify_key_factors(self, feature_importance: Dict[str, float], 
                            features: Dict[str, float]) -> List[Dict[str, Any]]:
        """Identify key factors contributing to viral potential."""
        # Sort features by importance
        sorted_features = sorted(feature_importance.items(), 
                               key=lambda x: x[1], reverse=True)[:5]
        
        key_factors = []
        for feature_name, importance in sorted_features:
            feature_value = features.get(feature_name, 0)
            
            key_factors.append({
                'factor': feature_name,
                'importance': float(importance),
                'value': float(feature_value),
                'impact': self._describe_factor_impact(feature_name, feature_value)
            })
        
        return key_factors
    
    def _describe_factor_impact(self, factor_name: str, value: float) -> str:
        """Describe the impact of a specific factor."""
        descriptions = {
            'tempo': f"Tempo of {value:.0f} BPM - {'Good for dancing' if 100 < value < 140 else 'May limit engagement'}",
            'energy_mean': f"Energy level {value:.2f} - {'High energy content' if value > 0.3 else 'Low energy may reduce engagement'}",
            'video_duration': f"Duration {value:.0f}s - {'Optimal length' if 15 <= value <= 60 else 'May be too long/short'}",
            'has_music': f"{'Contains music' if value else 'No music detected'} - Music increases viral potential",
            'platform_tiktok': f"{'TikTok platform' if value else 'Other platform'} - TikTok favors viral content",
            'hashtag_count': f"{value:.0f} hashtags - {'Good discoverability' if value >= 5 else 'Could use more hashtags'}"
        }
        
        return descriptions.get(factor_name, f"{factor_name}: {value:.2f}")
    
    def _generate_recommendations(self, features: Dict[str, float], 
                                viral_score: float) -> List[str]:
        """Generate recommendations to improve viral potential."""
        recommendations = []
        
        # Duration recommendations
        duration = features.get('video_duration', features.get('duration', 0))
        if duration > 60:
            recommendations.append("Consider shortening video to 15-60 seconds for better engagement")
        elif duration < 15:
            recommendations.append("Video might benefit from being slightly longer (15-30s)")
        
        # Audio recommendations
        if not features.get('has_music', 0):
            recommendations.append("Add background music to increase viral potential")
        
        tempo = features.get('tempo', 0)
        if tempo > 0 and (tempo < 100 or tempo > 140):
            recommendations.append("Consider music with 100-140 BPM for better danceability")
        
        # Energy recommendations
        if features.get('energy_mean', 0) < 0.2:
            recommendations.append("Increase audio energy/volume for more engaging content")
        
        # Platform recommendations
        if not features.get('platform_tiktok', 0) and viral_score < 60:
            recommendations.append("Consider posting on TikTok for higher viral potential")
        
        # Hashtag recommendations
        if features.get('hashtag_count', 0) < 5:
            recommendations.append("Use more relevant hashtags (aim for 5-10) to improve discoverability")
        
        # Content category recommendations
        category = features.get('content_category', 0)
        if category == 0:
            recommendations.append("Consider music, dance, or comedy content for higher viral potential")
        
        if viral_score > 70:
            recommendations.append("Great viral potential! Consider posting during peak hours for maximum reach")
        
        # Limit recommendations to top 5 most relevant
        return recommendations[:5]
    
    def _get_default_audio_features(self) -> Dict[str, float]:
        """Return default audio features when extraction fails."""
        features = {
            'energy_mean': 0.1, 'energy_std': 0.05, 'energy_max': 0.2,
            'spectral_centroid_mean': 1000.0, 'spectral_centroid_std': 500.0,
            'spectral_rolloff_mean': 2000.0, 'zero_crossing_rate_mean': 0.1,
            'tempo': 120.0, 'beat_strength': 0.1, 'chroma_deviation': 0.5,
            'chroma_energy': 10.0, 'spectral_contrast_mean': 20.0,
            'duration': 30.0, 'dynamic_range': 20.0
        }
        
        # Add MFCC defaults
        for i in range(13):
            features[f'mfcc_{i}_mean'] = 0.0
            features[f'mfcc_{i}_std'] = 1.0
        
        return features
    
    def _load_pretrained_models(self):
        """Load pre-trained models if available."""
        models_dir = os.path.join(os.path.dirname(__file__), 'models')
        rf_path = os.path.join(models_dir, 'viral_rf_model.pkl')
        xgb_path = os.path.join(models_dir, 'viral_xgb_model.pkl')
        scaler_path = os.path.join(models_dir, 'viral_scaler.pkl')
        
        try:
            if os.path.exists(rf_path):
                self.rf_model = joblib.load(rf_path)
                self.logger.info("Loaded Random Forest model")
            if os.path.exists(xgb_path):
                self.xgb_model = joblib.load(xgb_path)
                self.logger.info("Loaded XGBoost model")
            if os.path.exists(scaler_path):
                self.scaler = joblib.load(scaler_path)
                self.logger.info("Loaded feature scaler")
                
            if os.path.exists(rf_path) or os.path.exists(xgb_path):
                self.models_trained = True
                self.logger.info("Pre-trained models loaded successfully")
        except Exception as e:
            self.logger.warning(f"Could not load pre-trained models: {e}")
            self.models_trained = False
    
    async def _fallback_process_async(self, input_data: Any, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Async wrapper for fallback processing."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._fallback_process_sync, input_data, metadata)
    
    def _fallback_process_sync(self, input_data: Any, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing with simplified viral prediction."""
        try:
            # Extract video path
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
            else:
                video_path = str(input_data)
            
            # Simple rule-based prediction
            features = self._get_default_audio_features()
            metadata_features = self._extract_metadata_features(metadata or {})
            combined_features = {**features, **metadata_features}
            
            viral_score = self._rule_based_prediction(combined_features)
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'viral_score': viral_score,
                'viral_probability': viral_score / 100.0,
                'prediction_confidence': 0.5,
                'viral_category': self._categorize_prediction(viral_score),
                'fallback_mode': True,
                'recommendations': ["Upload during peak hours", "Use trending hashtags", "Keep content engaging"],
                'status': 'success'
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'error': str(e),
                'viral_score': 50.0,
                'viral_probability': 0.5,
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
                'id': '23',
                'name': 'Viral Prediction Engine',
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
            'prediction': {
                'viral_threshold': 70.0,
                'feature_weights': {
                    'audio_features': 0.4,
                    'content_features': 0.3,
                    'metadata_features': 0.2,
                    'platform_features': 0.1
                }
            },
            'models': {
                'random_forest': {
                    'n_estimators': 100,
                    'max_depth': 10,
                    'random_state': 42
                },
                'xgboost': {
                    'n_estimators': 100,
                    'learning_rate': 0.1,
                    'max_depth': 6,
                    'random_state': 42
                }
            },
            'categories': {
                'high_viral': 80,
                'medium_viral': 60,
                'low_medium_viral': 40,
                'low_viral': 20
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for viral prediction system."""
        return {
            'status': 'ready' if self.is_initialized else 'initializing',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'models_trained': self.models_trained,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import xgboost
            dependencies['xgboost'] = True
        except ImportError:
            dependencies['xgboost'] = False
        
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        return dependencies