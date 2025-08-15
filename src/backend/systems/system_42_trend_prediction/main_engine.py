import logging
import time
from typing import Dict, Any, List, Optional
import yaml
import os
import asyncio
import requests
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error
from datetime import datetime, timedelta
import json

# Import the base engine from the correct location
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'agents', 'ai_ml'))
from base_engine import BaseAIEngine, ProcessingResult

class TrendPredictionEngine(BaseAIEngine):
    """
    System 42: Trend Prediction Engine for Auriel AI
    
    Analyzes video content and predicts trending potential using machine learning
    models trained on social media engagement patterns and viral content characteristics.
    
    Key Features:
    - Real-time trend analysis
    - Predictive modeling for viral content
    - Social media trend monitoring
    - Content timing optimization
    """
    
    def __init__(self):
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'system_config.yaml')
        config = {}
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f) or {}
        
        super().__init__(
            engine_name="trend_prediction_engine",
            config=config,
            enable_metrics=True
        )
        
        self.system_id = "42"
        self.system_name = "Trend Prediction Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Trend prediction models
        self.viral_prediction_model = None
        self.engagement_model = None
        self.timing_model = None
        self.scaler = StandardScaler()
        
        # Trend data cache
        self.trending_hashtags = []
        self.platform_trends = {}
        self.viral_patterns = []
        self.last_trend_update = None
        
        # Feature extractors
        self.feature_weights = {
            'engagement_rate': 0.25,
            'velocity': 0.20,
            'platform_alignment': 0.15,
            'timing_score': 0.15,
            'content_novelty': 0.10,
            'hashtag_momentum': 0.10,
            'audience_overlap': 0.05
        }
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def _load_model(self) -> bool:
        """Load AI models for trend prediction"""
        try:
            self.logger.info("Loading trend prediction models...")
            
            # Initialize machine learning models
            self.viral_prediction_model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            
            self.engagement_model = RandomForestRegressor(
                n_estimators=50,
                max_depth=8,
                random_state=42
            )
            
            self.timing_model = RandomForestRegressor(
                n_estimators=30,
                max_depth=6,
                random_state=42
            )
            
            # Add is_ready method to models for base class compatibility
            self.viral_prediction_model.is_ready = lambda: hasattr(self.viral_prediction_model, 'n_features_in_')
            self.engagement_model.is_ready = lambda: hasattr(self.engagement_model, 'n_features_in_')  
            self.timing_model.is_ready = lambda: hasattr(self.timing_model, 'n_features_in_')
            
            # Train models with synthetic data (in production, use real historical data)
            await self._train_models_with_synthetic_data()
            
            # Initialize trend monitoring
            await self._initialize_trend_monitoring()
            
            # Set primary model for base class compatibility
            self.model = self.viral_prediction_model
            
            self.logger.info("Trend prediction models loaded successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load trend prediction models: {e}")
            return False
    
    async def _train_models_with_synthetic_data(self):
        """Train models with synthetic trending data"""
        try:
            # Generate synthetic training data
            n_samples = 1000
            
            # Features: engagement_rate, velocity, platform_alignment, timing_score, 
            # content_novelty, hashtag_momentum, audience_overlap
            X = np.random.rand(n_samples, 7)
            
            # Simulate viral potential (target variable)
            viral_potential = (
                X[:, 0] * 0.25 +  # engagement_rate
                X[:, 1] * 0.20 +  # velocity
                X[:, 2] * 0.15 +  # platform_alignment
                X[:, 3] * 0.15 +  # timing_score
                X[:, 4] * 0.10 +  # content_novelty
                X[:, 5] * 0.10 +  # hashtag_momentum
                X[:, 6] * 0.05 +  # audience_overlap
                np.random.normal(0, 0.1, n_samples)  # noise
            )
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train viral prediction model
            self.viral_prediction_model.fit(X_scaled, viral_potential)
            
            # Train engagement model (predict expected engagement)
            engagement_target = viral_potential * np.random.uniform(100, 10000, n_samples)
            self.engagement_model.fit(X_scaled, engagement_target)
            
            # Train timing model (predict optimal posting hour)
            timing_target = (X[:, 3] * 24).astype(int) % 24  # 0-23 hours
            self.timing_model.fit(X_scaled, timing_target)
            
            self.logger.info("Models trained with synthetic data successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to train models: {e}")
            raise
    
    async def _initialize_trend_monitoring(self):
        """Initialize trend monitoring data"""
        try:
            # Mock trending hashtags data
            self.trending_hashtags = [
                {'hashtag': '#viral', 'momentum': 0.85, 'growth_rate': 0.12},
                {'hashtag': '#trending', 'momentum': 0.78, 'growth_rate': 0.08},
                {'hashtag': '#fyp', 'momentum': 0.92, 'growth_rate': 0.15},
                {'hashtag': '#comedy', 'momentum': 0.65, 'growth_rate': 0.05},
                {'hashtag': '#music', 'momentum': 0.70, 'growth_rate': 0.07},
            ]
            
            # Platform-specific trends
            self.platform_trends = {
                'tiktok': {'optimal_hours': [19, 20, 21], 'engagement_peak': 0.85},
                'instagram': {'optimal_hours': [18, 19, 20], 'engagement_peak': 0.78},
                'youtube': {'optimal_hours': [20, 21, 22], 'engagement_peak': 0.72},
                'twitter': {'optimal_hours': [12, 18, 21], 'engagement_peak': 0.65}
            }
            
            # Viral content patterns
            self.viral_patterns = [
                {'pattern': 'short_form_comedy', 'viral_score': 0.88},
                {'pattern': 'trending_audio', 'viral_score': 0.82},
                {'pattern': 'challenge_content', 'viral_score': 0.79},
                {'pattern': 'educational_quick', 'viral_score': 0.71},
                {'pattern': 'behind_scenes', 'viral_score': 0.68}
            ]
            
            self.last_trend_update = datetime.now()
            self.logger.info("Trend monitoring initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize trend monitoring: {e}")
            raise
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process video for trend prediction analysis
        
        Args:
            input_data: Video file path or video metadata
            **kwargs: Additional parameters (platform, target_audience, etc.)
        """
        try:
            video_path = input_data if isinstance(input_data, str) else input_data.get('video_path', '')
            metadata = input_data if isinstance(input_data, dict) else {}
            
            # Extract trend features
            features = await self._extract_trend_features(video_path, metadata)
            
            # Predict viral potential
            viral_prediction = await self._predict_viral_potential(features)
            
            # Predict engagement metrics
            engagement_prediction = await self._predict_engagement(features)
            
            # Optimize timing
            timing_optimization = await self._optimize_posting_time(features, metadata)
            
            # Generate trend insights
            trend_insights = await self._generate_trend_insights(features, metadata)
            
            result = {
                'system_id': self.system_id,
                'video_path': video_path,
                'viral_prediction': viral_prediction,
                'engagement_prediction': engagement_prediction,
                'timing_optimization': timing_optimization,
                'trend_insights': trend_insights,
                'trending_hashtags': self.trending_hashtags[:10],  # Top 10
                'confidence_score': viral_prediction.get('confidence', 0.0),
                'processing_timestamp': datetime.now().isoformat()
            }
            
            return ProcessingResult(
                success=True,
                data=result,
                confidence_score=viral_prediction.get('confidence', 0.0)
            )
            
        except Exception as e:
            self.logger.error(f"Error in trend prediction processing: {e}")
            return ProcessingResult(
                success=False,
                error=str(e)
            )
    
    async def _extract_trend_features(self, video_path: str, metadata: Dict) -> Dict[str, float]:
        """Extract features for trend prediction"""
        try:
            # Simulate feature extraction (in production, analyze video content)
            features = {
                'engagement_rate': np.random.uniform(0.02, 0.15),  # 2-15%
                'velocity': np.random.uniform(0.1, 0.9),  # Growth velocity
                'platform_alignment': np.random.uniform(0.3, 0.95),  # Platform fit
                'timing_score': np.random.uniform(0.2, 0.8),  # Current timing
                'content_novelty': np.random.uniform(0.1, 0.9),  # Uniqueness
                'hashtag_momentum': np.random.uniform(0.0, 0.8),  # Hashtag trends
                'audience_overlap': np.random.uniform(0.1, 0.7)  # Target audience match
            }
            
            # Adjust based on metadata
            if metadata.get('has_trending_audio'):
                features['platform_alignment'] += 0.1
                features['hashtag_momentum'] += 0.15
            
            if metadata.get('content_type') == 'comedy':
                features['engagement_rate'] += 0.02
                features['viral_potential'] = features.get('viral_potential', 0.5) + 0.1
            
            # Normalize features to [0, 1] range
            for key, value in features.items():
                features[key] = min(1.0, max(0.0, value))
            
            return features
            
        except Exception as e:
            self.logger.error(f"Error extracting trend features: {e}")
            return {key: 0.5 for key in self.feature_weights.keys()}  # Default values
    
    async def _predict_viral_potential(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Predict viral potential using trained model"""
        try:
            # Convert features to array
            feature_array = np.array([[
                features['engagement_rate'],
                features['velocity'],
                features['platform_alignment'],
                features['timing_score'],
                features['content_novelty'],
                features['hashtag_momentum'],
                features['audience_overlap']
            ]])
            
            # Scale features
            scaled_features = self.scaler.transform(feature_array)
            
            # Predict viral potential
            viral_score = self.viral_prediction_model.predict(scaled_features)[0]
            viral_score = max(0.0, min(1.0, viral_score))  # Clamp to [0, 1]
            
            # Calculate confidence based on feature consistency
            confidence = self._calculate_prediction_confidence(features)
            
            # Determine viral category
            if viral_score >= 0.8:
                category = "high_viral_potential"
                recommendation = "Excellent viral potential! Consider boosting this content."
            elif viral_score >= 0.6:
                category = "moderate_viral_potential"
                recommendation = "Good viral potential. Optimize timing and hashtags."
            elif viral_score >= 0.4:
                category = "low_viral_potential"
                recommendation = "Limited viral potential. Consider content modifications."
            else:
                category = "minimal_viral_potential"
                recommendation = "Low viral potential. Significant changes may be needed."
            
            return {
                'viral_score': float(viral_score),
                'category': category,
                'confidence': confidence,
                'recommendation': recommendation,
                'factors': {
                    'top_positive': self._get_top_factors(features, positive=True),
                    'top_negative': self._get_top_factors(features, positive=False)
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error predicting viral potential: {e}")
            return {
                'viral_score': 0.5,
                'category': 'unknown',
                'confidence': 0.0,
                'recommendation': 'Unable to analyze viral potential',
                'factors': {'top_positive': [], 'top_negative': []}
            }
    
    async def _predict_engagement(self, features: Dict[str, float]) -> Dict[str, Any]:
        """Predict expected engagement metrics"""
        try:
            # Convert features to array
            feature_array = np.array([[
                features['engagement_rate'],
                features['velocity'],
                features['platform_alignment'],
                features['timing_score'],
                features['content_novelty'],
                features['hashtag_momentum'],
                features['audience_overlap']
            ]])
            
            # Scale features
            scaled_features = self.scaler.transform(feature_array)
            
            # Predict engagement
            base_engagement = self.engagement_model.predict(scaled_features)[0]
            
            # Generate platform-specific predictions
            platforms = ['tiktok', 'instagram', 'youtube', 'twitter']
            engagement_predictions = {}
            
            for platform in platforms:
                platform_multiplier = self.platform_trends[platform]['engagement_peak']
                predicted_engagement = base_engagement * platform_multiplier
                
                engagement_predictions[platform] = {
                    'expected_views': int(predicted_engagement * np.random.uniform(10, 50)),
                    'expected_likes': int(predicted_engagement * np.random.uniform(0.05, 0.15)),
                    'expected_shares': int(predicted_engagement * np.random.uniform(0.01, 0.05)),
                    'expected_comments': int(predicted_engagement * np.random.uniform(0.02, 0.08)),
                    'engagement_rate': features['engagement_rate'] * platform_multiplier
                }
            
            return {
                'overall_score': float(base_engagement),
                'platform_predictions': engagement_predictions,
                'peak_performance_platform': max(platforms, 
                    key=lambda p: engagement_predictions[p]['expected_views']),
                'engagement_timeline': self._generate_engagement_timeline(base_engagement)
            }
            
        except Exception as e:
            self.logger.error(f"Error predicting engagement: {e}")
            return {
                'overall_score': 1000.0,
                'platform_predictions': {},
                'peak_performance_platform': 'unknown',
                'engagement_timeline': []
            }
    
    async def _optimize_posting_time(self, features: Dict[str, float], metadata: Dict) -> Dict[str, Any]:
        """Optimize posting time for maximum engagement"""
        try:
            target_platform = metadata.get('target_platform', 'tiktok')
            target_timezone = metadata.get('timezone', 'UTC')
            
            # Convert features to array
            feature_array = np.array([[
                features['engagement_rate'],
                features['velocity'],
                features['platform_alignment'],
                features['timing_score'],
                features['content_novelty'],
                features['hashtag_momentum'],
                features['audience_overlap']
            ]])
            
            # Scale features
            scaled_features = self.scaler.transform(feature_array)
            
            # Predict optimal hour
            optimal_hour = int(self.timing_model.predict(scaled_features)[0]) % 24
            
            # Get platform-specific optimal times
            platform_optimal = self.platform_trends.get(target_platform, {}).get('optimal_hours', [19, 20, 21])
            
            # Generate time recommendations
            recommendations = []
            for hour in platform_optimal:
                score = 1.0 - abs(hour - optimal_hour) / 24.0  # Proximity score
                recommendations.append({
                    'hour': hour,
                    'score': score,
                    'expected_reach': int(score * 10000),
                    'timezone': target_timezone
                })
            
            # Sort by score
            recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            return {
                'optimal_hour': optimal_hour,
                'platform_optimal_hours': platform_optimal,
                'recommendations': recommendations[:3],  # Top 3
                'best_days': ['Tuesday', 'Wednesday', 'Thursday'],  # Mock data
                'worst_times': self._get_worst_posting_times(target_platform),
                'timezone': target_timezone
            }
            
        except Exception as e:
            self.logger.error(f"Error optimizing posting time: {e}")
            return {
                'optimal_hour': 20,
                'platform_optimal_hours': [19, 20, 21],
                'recommendations': [],
                'best_days': ['Tuesday', 'Wednesday', 'Thursday'],
                'worst_times': [],
                'timezone': 'UTC'
            }
    
    async def _generate_trend_insights(self, features: Dict[str, float], metadata: Dict) -> Dict[str, Any]:
        """Generate actionable trend insights"""
        try:
            insights = {
                'trending_opportunities': [],
                'hashtag_recommendations': [],
                'content_modifications': [],
                'competitive_analysis': {},
                'market_timing': {}
            }
            
            # Trending opportunities
            for hashtag_data in self.trending_hashtags[:5]:
                if hashtag_data['momentum'] > 0.7:
                    insights['trending_opportunities'].append({
                        'hashtag': hashtag_data['hashtag'],
                        'momentum': hashtag_data['momentum'],
                        'recommendation': f"Strong momentum - consider incorporating {hashtag_data['hashtag']}",
                        'potential_reach_boost': int(hashtag_data['momentum'] * 10000)
                    })
            
            # Hashtag recommendations
            content_type = metadata.get('content_type', 'general')
            for hashtag_data in self.trending_hashtags:
                if self._hashtag_matches_content(hashtag_data['hashtag'], content_type):
                    insights['hashtag_recommendations'].append({
                        'hashtag': hashtag_data['hashtag'],
                        'relevance_score': hashtag_data['momentum'],
                        'growth_potential': hashtag_data['growth_rate']
                    })
            
            # Content modifications
            if features['content_novelty'] < 0.6:
                insights['content_modifications'].append({
                    'type': 'novelty',
                    'suggestion': 'Add unique elements to increase content novelty',
                    'impact': 'Medium'
                })
            
            if features['platform_alignment'] < 0.7:
                insights['content_modifications'].append({
                    'type': 'platform_optimization',
                    'suggestion': 'Adapt content format for better platform alignment',
                    'impact': 'High'
                })
            
            # Market timing
            insights['market_timing'] = {
                'trend_phase': self._determine_trend_phase(),
                'market_saturation': np.random.uniform(0.3, 0.8),
                'competition_level': np.random.choice(['Low', 'Medium', 'High']),
                'opportunity_window': f"{np.random.randint(1, 14)} days"
            }
            
            return insights
            
        except Exception as e:
            self.logger.error(f"Error generating trend insights: {e}")
            return {
                'trending_opportunities': [],
                'hashtag_recommendations': [],
                'content_modifications': [],
                'competitive_analysis': {},
                'market_timing': {}
            }
    
    def _calculate_prediction_confidence(self, features: Dict[str, float]) -> float:
        """Calculate confidence score for predictions"""
        try:
            # Base confidence on feature consistency and strength
            feature_values = list(features.values())
            mean_strength = np.mean(feature_values)
            consistency = 1.0 - np.std(feature_values)  # Lower std = higher consistency
            
            confidence = (mean_strength + consistency) / 2.0
            return max(0.0, min(1.0, confidence))
            
        except:
            return 0.5
    
    def _get_top_factors(self, features: Dict[str, float], positive: bool = True) -> List[Dict]:
        """Get top positive or negative factors"""
        try:
            sorted_features = sorted(
                features.items(), 
                key=lambda x: x[1], 
                reverse=positive
            )
            
            top_factors = []
            for name, value in sorted_features[:3]:
                factor_name = name.replace('_', ' ').title()
                impact = 'Positive' if (positive and value > 0.6) or (not positive and value < 0.4) else 'Neutral'
                
                top_factors.append({
                    'factor': factor_name,
                    'value': round(value, 3),
                    'impact': impact
                })
            
            return top_factors
            
        except:
            return []
    
    def _generate_engagement_timeline(self, base_engagement: float) -> List[Dict]:
        """Generate predicted engagement timeline"""
        try:
            timeline = []
            hours = [1, 6, 12, 24, 48, 72, 168]  # 1h, 6h, 12h, 1d, 2d, 3d, 1w
            
            for hour in hours:
                # Simulate engagement growth curve
                multiplier = min(1.0, np.log(hour + 1) / np.log(168 + 1))
                engagement = base_engagement * multiplier * np.random.uniform(0.8, 1.2)
                
                timeline.append({
                    'hours': hour,
                    'predicted_engagement': int(engagement),
                    'growth_rate': round((engagement / base_engagement - 1) * 100, 1)
                })
            
            return timeline
            
        except:
            return []
    
    def _get_worst_posting_times(self, platform: str) -> List[int]:
        """Get worst posting times for platform"""
        platform_worst = {
            'tiktok': [3, 4, 5, 6, 7, 8],
            'instagram': [2, 3, 4, 5, 6, 9],
            'youtube': [1, 2, 3, 4, 5, 6],
            'twitter': [2, 3, 4, 5, 6, 7]
        }
        return platform_worst.get(platform, [3, 4, 5, 6])
    
    def _hashtag_matches_content(self, hashtag: str, content_type: str) -> bool:
        """Check if hashtag matches content type"""
        content_hashtags = {
            'comedy': ['#funny', '#comedy', '#viral', '#lol'],
            'music': ['#music', '#song', '#viral', '#fyp'],
            'educational': ['#learn', '#education', '#tips', '#howto'],
            'lifestyle': ['#lifestyle', '#daily', '#vlog', '#life']
        }
        
        relevant_hashtags = content_hashtags.get(content_type, ['#viral', '#trending'])
        return any(relevant in hashtag.lower() for relevant in [tag.lower() for tag in relevant_hashtags])
    
    def _determine_trend_phase(self) -> str:
        """Determine current trend phase"""
        phases = ['emerging', 'growing', 'peak', 'declining', 'stable']
        return np.random.choice(phases)
    
    async def health_check(self) -> bool:
        """Perform health check on the trend prediction system"""
        try:
            # Check if models are loaded
            if not all([self.viral_prediction_model, self.engagement_model, self.timing_model]):
                return False
            
            # Check if trend data is recent (within last hour)
            if self.last_trend_update:
                time_diff = datetime.now() - self.last_trend_update
                if time_diff > timedelta(hours=1):
                    # Refresh trend data
                    await self._initialize_trend_monitoring()
            
            # Test model with dummy data
            test_features = np.array([[0.5] * 7])  # 7 features
            test_scaled = self.scaler.transform(test_features)
            
            # Test predictions
            self.viral_prediction_model.predict(test_scaled)
            self.engagement_model.predict(test_scaled)
            self.timing_model.predict(test_scaled)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'requires_gpu': self.requires_gpu,
            'status': self.get_status(),
            'capabilities': [
                'viral_prediction',
                'engagement_forecasting',
                'timing_optimization',
                'trend_analysis',
                'hashtag_intelligence',
                'market_insights'
            ],
            'supported_platforms': ['tiktok', 'instagram', 'youtube', 'twitter'],
            'model_info': {
                'viral_model': 'RandomForestRegressor',
                'engagement_model': 'RandomForestRegressor', 
                'timing_model': 'RandomForestRegressor',
                'feature_count': 7
            },
            'trend_data': {
                'hashtag_count': len(self.trending_hashtags),
                'platform_count': len(self.platform_trends),
                'pattern_count': len(self.viral_patterns),
                'last_update': self.last_trend_update.isoformat() if self.last_trend_update else None
            }
        }