"""
System 45: Recommendation Engine
Generates personalized content suggestions based on user behavior and content features
"""

import json
import logging
import os
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import StandardScaler
import yaml
from datetime import datetime, timedelta
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RecommendationEngine:
    """System 45: Personalized content recommendation engine"""
    
    def __init__(self):
        self.name = "System 45: Recommendation Engine"
        self.version = "1.0.0"
        self.description = "Personalized content suggestions and collaborative filtering"
        
        # Recommendation components
        self.user_profiles = {}
        self.content_features = {}
        self.interaction_matrix = None
        self.svd_model = None
        self.scaler = StandardScaler()
        
        # Configuration
        self.config = {
            'n_recommendations': 10,
            'similarity_threshold': 0.3,
            'svd_components': 50,
            'recency_weight': 0.3,
            'popularity_weight': 0.2,
            'personalization_weight': 0.5,
            'cold_start_threshold': 5,
            'cache_duration': 3600  # 1 hour in seconds
        }
        
        # Cache for recommendations
        self.recommendation_cache = {}
        self.cache_timestamps = {}
        
        logger.info(f"{self.name} initialized (v{self.version})")
    
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Generate content recommendations based on user and content data
        
        Args:
            video_path: Path to the video file or content ID
            **kwargs: Additional parameters including user_id, content_metadata, interaction_data
        
        Returns:
            Dictionary containing recommendations and analytics
        """
        try:
            start_time = datetime.now()
            
            # Extract parameters
            user_id = kwargs.get('user_id', 'anonymous')
            content_metadata = kwargs.get('content_metadata', {})
            interaction_data = kwargs.get('interaction_data', {})
            recommendation_type = kwargs.get('recommendation_type', 'hybrid')
            
            # Check cache
            cache_key = self._generate_cache_key(user_id, video_path, recommendation_type)
            if self._is_cache_valid(cache_key):
                logger.info(f"Returning cached recommendations for user {user_id}")
                return self.recommendation_cache[cache_key]
            
            # Update user profile and content features
            self._update_user_profile(user_id, interaction_data)
            self._update_content_features(video_path, content_metadata)
            
            # Generate recommendations based on type
            recommendations = []
            scores = {}
            
            if recommendation_type == 'collaborative':
                recommendations = self._collaborative_filtering(user_id)
                scores['collaborative'] = self._calculate_collaborative_scores(user_id, recommendations)
            elif recommendation_type == 'content':
                recommendations = self._content_based_filtering(user_id, video_path)
                scores['content'] = self._calculate_content_scores(video_path, recommendations)
            else:  # hybrid
                collab_recs = self._collaborative_filtering(user_id)
                content_recs = self._content_based_filtering(user_id, video_path)
                recommendations = self._hybrid_recommendations(collab_recs, content_recs)
                scores['hybrid'] = self._calculate_hybrid_scores(user_id, video_path, recommendations)
            
            # Add popularity and recency factors
            recommendations = self._apply_ranking_factors(recommendations, user_id)
            
            # Personalization analysis
            personalization = self._analyze_personalization(user_id, recommendations)
            
            # Diversity analysis
            diversity = self._calculate_diversity(recommendations)
            
            # Performance metrics
            performance = self._calculate_performance_metrics(user_id, recommendations)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'recommendations': recommendations[:self.config['n_recommendations']],
                'scores': scores,
                'personalization': personalization,
                'diversity': diversity,
                'performance': performance,
                'user_profile': self.user_profiles.get(user_id, {}),
                'recommendation_type': recommendation_type,
                'processing_time': processing_time,
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache the result
            self.recommendation_cache[cache_key] = result
            self.cache_timestamps[cache_key] = datetime.now()
            
            logger.info(f"Generated {len(recommendations)} recommendations for user {user_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            return self._get_fallback_recommendations(video_path)
    
    def _update_user_profile(self, user_id: str, interaction_data: Dict[str, Any]):
        """Update user profile based on interaction data"""
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = {
                'preferences': {},
                'watch_history': [],
                'engagement_scores': {},
                'content_categories': {},
                'avg_watch_time': 0,
                'total_interactions': 0
            }
        
        profile = self.user_profiles[user_id]
        
        # Update watch history
        if 'watched_content' in interaction_data:
            profile['watch_history'].extend(interaction_data['watched_content'])
            profile['watch_history'] = profile['watch_history'][-100:]  # Keep last 100
        
        # Update engagement scores
        if 'engagement' in interaction_data:
            for content_id, score in interaction_data['engagement'].items():
                profile['engagement_scores'][content_id] = score
        
        # Update content categories
        if 'categories' in interaction_data:
            for category, count in interaction_data['categories'].items():
                profile['content_categories'][category] = \
                    profile['content_categories'].get(category, 0) + count
        
        # Update average watch time
        if 'watch_times' in interaction_data:
            watch_times = interaction_data['watch_times']
            if watch_times:
                current_avg = profile['avg_watch_time']
                current_total = profile['total_interactions']
                new_total = current_total + len(watch_times)
                new_avg = (current_avg * current_total + sum(watch_times)) / new_total
                profile['avg_watch_time'] = new_avg
                profile['total_interactions'] = new_total
    
    def _update_content_features(self, content_id: str, metadata: Dict[str, Any]):
        """Update content feature vectors"""
        if content_id not in self.content_features:
            self.content_features[content_id] = {
                'categories': [],
                'tags': [],
                'duration': 0,
                'popularity_score': 0,
                'quality_score': 0,
                'recency_score': 1.0,
                'engagement_rate': 0,
                'feature_vector': None
            }
        
        features = self.content_features[content_id]
        
        # Update metadata
        features['categories'] = metadata.get('categories', [])
        features['tags'] = metadata.get('tags', [])
        features['duration'] = metadata.get('duration', 0)
        features['popularity_score'] = metadata.get('popularity_score', 0)
        features['quality_score'] = metadata.get('quality_score', 0)
        features['engagement_rate'] = metadata.get('engagement_rate', 0)
        
        # Calculate recency score
        if 'upload_date' in metadata:
            upload_date = datetime.fromisoformat(metadata['upload_date'])
            days_old = (datetime.now() - upload_date).days
            features['recency_score'] = max(0, 1 - (days_old / 365))  # Decay over a year
        
        # Generate feature vector
        features['feature_vector'] = self._generate_feature_vector(features)
    
    def _generate_feature_vector(self, features: Dict[str, Any]) -> np.ndarray:
        """Generate numerical feature vector from content features"""
        vector = []
        
        # Numerical features
        vector.append(features.get('duration', 0) / 3600)  # Normalize to hours
        vector.append(features.get('popularity_score', 0))
        vector.append(features.get('quality_score', 0))
        vector.append(features.get('recency_score', 1.0))
        vector.append(features.get('engagement_rate', 0))
        
        # Category encoding (simplified - in production use proper encoding)
        common_categories = ['entertainment', 'education', 'music', 'gaming', 'sports']
        for category in common_categories:
            vector.append(1 if category in features.get('categories', []) else 0)
        
        return np.array(vector)
    
    def _collaborative_filtering(self, user_id: str) -> List[Dict[str, Any]]:
        """Generate recommendations using collaborative filtering"""
        recommendations = []
        
        # Check if user has enough history for collaborative filtering
        if user_id not in self.user_profiles or \
           len(self.user_profiles[user_id]['watch_history']) < self.config['cold_start_threshold']:
            logger.info(f"User {user_id} has insufficient history for collaborative filtering")
            return self._get_popular_recommendations()
        
        # Build or update interaction matrix
        self._build_interaction_matrix()
        
        if self.interaction_matrix is None or self.interaction_matrix.shape[0] < 2:
            return self._get_popular_recommendations()
        
        # Apply SVD for dimensionality reduction
        if self.svd_model is None:
            self.svd_model = TruncatedSVD(n_components=min(self.config['svd_components'], 
                                                           self.interaction_matrix.shape[0] - 1))
            self.svd_model.fit(self.interaction_matrix)
        
        # Get user vector
        user_idx = self._get_user_index(user_id)
        if user_idx is None:
            return self._get_popular_recommendations()
        
        user_vector = self.interaction_matrix[user_idx].reshape(1, -1)
        user_latent = self.svd_model.transform(user_vector)
        
        # Find similar users
        all_latent = self.svd_model.transform(self.interaction_matrix)
        similarities = cosine_similarity(user_latent, all_latent)[0]
        
        # Get recommendations from similar users
        similar_users = np.argsort(similarities)[::-1][1:11]  # Top 10 similar users
        
        for similar_user_idx in similar_users:
            similar_user_id = self._get_user_id_from_index(similar_user_idx)
            if similar_user_id and similar_user_id in self.user_profiles:
                similar_history = self.user_profiles[similar_user_id]['watch_history']
                user_history = self.user_profiles[user_id]['watch_history']
                
                # Find content watched by similar user but not by current user
                new_content = set(similar_history) - set(user_history)
                
                for content_id in new_content:
                    if content_id in self.content_features:
                        recommendations.append({
                            'content_id': content_id,
                            'similarity_score': float(similarities[similar_user_idx]),
                            'recommendation_reason': 'collaborative_filtering',
                            'source_user': similar_user_id
                        })
        
        # Sort by similarity score and remove duplicates
        recommendations = sorted(recommendations, key=lambda x: x['similarity_score'], reverse=True)
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec['content_id'] not in seen:
                seen.add(rec['content_id'])
                unique_recommendations.append(rec)
        
        return unique_recommendations
    
    def _content_based_filtering(self, user_id: str, current_content_id: str) -> List[Dict[str, Any]]:
        """Generate recommendations using content-based filtering"""
        recommendations = []
        
        # Get current content features
        if current_content_id not in self.content_features:
            return []
        
        current_features = self.content_features[current_content_id]
        if current_features['feature_vector'] is None:
            return []
        
        current_vector = current_features['feature_vector'].reshape(1, -1)
        
        # Calculate similarity with all other content
        for content_id, features in self.content_features.items():
            if content_id == current_content_id or features['feature_vector'] is None:
                continue
            
            other_vector = features['feature_vector'].reshape(1, -1)
            similarity = cosine_similarity(current_vector, other_vector)[0][0]
            
            if similarity > self.config['similarity_threshold']:
                recommendations.append({
                    'content_id': content_id,
                    'similarity_score': float(similarity),
                    'recommendation_reason': 'content_similarity',
                    'matched_features': self._get_matched_features(current_features, features)
                })
        
        # Consider user preferences if available
        if user_id in self.user_profiles:
            profile = self.user_profiles[user_id]
            for rec in recommendations:
                content_id = rec['content_id']
                if content_id in self.content_features:
                    features = self.content_features[content_id]
                    
                    # Boost score based on user's category preferences
                    category_boost = 0
                    for category in features['categories']:
                        if category in profile['content_categories']:
                            category_boost += profile['content_categories'][category] / 100
                    
                    rec['similarity_score'] *= (1 + min(category_boost, 0.5))
        
        # Sort by similarity score
        recommendations = sorted(recommendations, key=lambda x: x['similarity_score'], reverse=True)
        
        return recommendations
    
    def _hybrid_recommendations(self, collab_recs: List[Dict], content_recs: List[Dict]) -> List[Dict[str, Any]]:
        """Combine collaborative and content-based recommendations"""
        hybrid_scores = {}
        
        # Process collaborative recommendations
        for rec in collab_recs[:20]:
            content_id = rec['content_id']
            hybrid_scores[content_id] = {
                'collaborative_score': rec['similarity_score'] * self.config['personalization_weight'],
                'content_score': 0,
                'total_score': 0,
                'reasons': [rec['recommendation_reason']]
            }
        
        # Process content-based recommendations
        for rec in content_recs[:20]:
            content_id = rec['content_id']
            if content_id not in hybrid_scores:
                hybrid_scores[content_id] = {
                    'collaborative_score': 0,
                    'content_score': 0,
                    'total_score': 0,
                    'reasons': []
                }
            
            hybrid_scores[content_id]['content_score'] = rec['similarity_score'] * (1 - self.config['personalization_weight'])
            hybrid_scores[content_id]['reasons'].append(rec['recommendation_reason'])
        
        # Calculate total scores
        for content_id, scores in hybrid_scores.items():
            scores['total_score'] = scores['collaborative_score'] + scores['content_score']
        
        # Convert to recommendation list
        recommendations = []
        for content_id, scores in hybrid_scores.items():
            recommendations.append({
                'content_id': content_id,
                'score': scores['total_score'],
                'collaborative_score': scores['collaborative_score'],
                'content_score': scores['content_score'],
                'recommendation_reasons': scores['reasons']
            })
        
        # Sort by total score
        recommendations = sorted(recommendations, key=lambda x: x['score'], reverse=True)
        
        return recommendations
    
    def _apply_ranking_factors(self, recommendations: List[Dict], user_id: str) -> List[Dict[str, Any]]:
        """Apply popularity and recency factors to recommendations"""
        for rec in recommendations:
            content_id = rec['content_id']
            if content_id in self.content_features:
                features = self.content_features[content_id]
                
                # Apply popularity weight
                popularity_factor = features['popularity_score'] * self.config['popularity_weight']
                
                # Apply recency weight
                recency_factor = features['recency_score'] * self.config['recency_weight']
                
                # Adjust final score
                base_score = rec.get('score', rec.get('similarity_score', 0))
                rec['final_score'] = base_score * (1 + popularity_factor + recency_factor)
                
                # Add metadata
                rec['popularity_score'] = features['popularity_score']
                rec['recency_score'] = features['recency_score']
                rec['categories'] = features['categories']
                rec['tags'] = features['tags']
        
        # Re-sort by final score
        recommendations = sorted(recommendations, key=lambda x: x.get('final_score', 0), reverse=True)
        
        return recommendations
    
    def _analyze_personalization(self, user_id: str, recommendations: List[Dict]) -> Dict[str, Any]:
        """Analyze personalization level of recommendations"""
        if user_id not in self.user_profiles or not recommendations:
            return {'personalization_level': 0, 'matched_preferences': []}
        
        profile = self.user_profiles[user_id]
        matched_preferences = []
        personalization_score = 0
        
        for rec in recommendations[:10]:
            content_id = rec['content_id']
            if content_id in self.content_features:
                features = self.content_features[content_id]
                
                # Check category matches
                for category in features['categories']:
                    if category in profile['content_categories']:
                        matched_preferences.append(category)
                        personalization_score += 1
                
                # Check if in engagement history
                if content_id in profile['engagement_scores']:
                    personalization_score += profile['engagement_scores'][content_id]
        
        return {
            'personalization_level': min(personalization_score / 10, 1.0),
            'matched_preferences': list(set(matched_preferences)),
            'user_preference_coverage': len(matched_preferences) / max(len(profile['content_categories']), 1)
        }
    
    def _calculate_diversity(self, recommendations: List[Dict]) -> Dict[str, Any]:
        """Calculate diversity metrics for recommendations"""
        if not recommendations:
            return {'category_diversity': 0, 'tag_diversity': 0, 'unique_categories': 0}
        
        categories = []
        tags = []
        
        for rec in recommendations[:10]:
            content_id = rec['content_id']
            if content_id in self.content_features:
                features = self.content_features[content_id]
                categories.extend(features['categories'])
                tags.extend(features['tags'])
        
        unique_categories = len(set(categories))
        unique_tags = len(set(tags))
        
        return {
            'category_diversity': unique_categories / max(len(categories), 1),
            'tag_diversity': unique_tags / max(len(tags), 1),
            'unique_categories': unique_categories,
            'unique_tags': unique_tags
        }
    
    def _calculate_performance_metrics(self, user_id: str, recommendations: List[Dict]) -> Dict[str, Any]:
        """Calculate performance metrics for recommendations"""
        metrics = {
            'coverage': len(recommendations) / max(len(self.content_features), 1),
            'catalog_percentage': len(recommendations) / max(len(self.content_features), 1) * 100,
            'avg_score': 0,
            'score_variance': 0
        }
        
        if recommendations:
            scores = [rec.get('final_score', rec.get('score', 0)) for rec in recommendations]
            metrics['avg_score'] = np.mean(scores)
            metrics['score_variance'] = np.var(scores)
        
        return metrics
    
    def _build_interaction_matrix(self):
        """Build user-item interaction matrix"""
        if not self.user_profiles or not self.content_features:
            return
        
        users = list(self.user_profiles.keys())
        items = list(self.content_features.keys())
        
        matrix = np.zeros((len(users), len(items)))
        
        for i, user_id in enumerate(users):
            profile = self.user_profiles[user_id]
            for j, item_id in enumerate(items):
                # Use engagement score if available, otherwise binary interaction
                if item_id in profile['engagement_scores']:
                    matrix[i, j] = profile['engagement_scores'][item_id]
                elif item_id in profile['watch_history']:
                    matrix[i, j] = 1.0
        
        self.interaction_matrix = matrix
    
    def _get_user_index(self, user_id: str) -> Optional[int]:
        """Get user index in interaction matrix"""
        users = list(self.user_profiles.keys())
        try:
            return users.index(user_id)
        except ValueError:
            return None
    
    def _get_user_id_from_index(self, index: int) -> Optional[str]:
        """Get user ID from matrix index"""
        users = list(self.user_profiles.keys())
        if 0 <= index < len(users):
            return users[index]
        return None
    
    def _get_matched_features(self, features1: Dict, features2: Dict) -> List[str]:
        """Get matched features between two content items"""
        matched = []
        
        # Check category matches
        common_categories = set(features1['categories']) & set(features2['categories'])
        matched.extend([f"category:{cat}" for cat in common_categories])
        
        # Check tag matches
        common_tags = set(features1['tags']) & set(features2['tags'])
        matched.extend([f"tag:{tag}" for tag in common_tags])
        
        return matched
    
    def _calculate_collaborative_scores(self, user_id: str, recommendations: List[Dict]) -> Dict[str, float]:
        """Calculate collaborative filtering scores"""
        scores = {}
        for rec in recommendations:
            scores[rec['content_id']] = rec.get('similarity_score', 0)
        return scores
    
    def _calculate_content_scores(self, content_id: str, recommendations: List[Dict]) -> Dict[str, float]:
        """Calculate content-based filtering scores"""
        scores = {}
        for rec in recommendations:
            scores[rec['content_id']] = rec.get('similarity_score', 0)
        return scores
    
    def _calculate_hybrid_scores(self, user_id: str, content_id: str, recommendations: List[Dict]) -> Dict[str, float]:
        """Calculate hybrid recommendation scores"""
        scores = {}
        for rec in recommendations:
            scores[rec['content_id']] = rec.get('score', 0)
        return scores
    
    def _get_popular_recommendations(self) -> List[Dict[str, Any]]:
        """Get popular content as fallback recommendations"""
        recommendations = []
        
        # Sort content by popularity
        popular_content = []
        for content_id, features in self.content_features.items():
            popular_content.append({
                'content_id': content_id,
                'popularity_score': features['popularity_score'],
                'engagement_rate': features['engagement_rate']
            })
        
        popular_content = sorted(popular_content, 
                                key=lambda x: x['popularity_score'] * 0.7 + x['engagement_rate'] * 0.3,
                                reverse=True)
        
        for content in popular_content[:20]:
            recommendations.append({
                'content_id': content['content_id'],
                'score': content['popularity_score'],
                'recommendation_reason': 'popular_content'
            })
        
        return recommendations
    
    def _get_fallback_recommendations(self, video_path: str) -> Dict[str, Any]:
        """Get fallback recommendations when processing fails"""
        return {
            'recommendations': self._get_popular_recommendations()[:self.config['n_recommendations']],
            'scores': {},
            'personalization': {'personalization_level': 0},
            'diversity': {'category_diversity': 0},
            'performance': {'coverage': 0},
            'error': 'Failed to generate personalized recommendations',
            'timestamp': datetime.now().isoformat()
        }
    
    def _generate_cache_key(self, user_id: str, content_id: str, rec_type: str) -> str:
        """Generate cache key for recommendations"""
        key_string = f"{user_id}:{content_id}:{rec_type}"
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cached recommendations are still valid"""
        if cache_key not in self.recommendation_cache:
            return False
        
        if cache_key not in self.cache_timestamps:
            return False
        
        cache_age = (datetime.now() - self.cache_timestamps[cache_key]).total_seconds()
        return cache_age < self.config['cache_duration']
    
    def update_config(self, config: Dict[str, Any]):
        """Update recommendation engine configuration"""
        self.config.update(config)
        logger.info(f"Configuration updated: {config}")
    
    def clear_cache(self):
        """Clear recommendation cache"""
        self.recommendation_cache.clear()
        self.cache_timestamps.clear()
        logger.info("Recommendation cache cleared")
    
    def export_user_profiles(self, output_path: str):
        """Export user profiles for analysis"""
        with open(output_path, 'w') as f:
            json.dump(self.user_profiles, f, indent=2, default=str)
        logger.info(f"User profiles exported to {output_path}")
    
    def import_user_profiles(self, input_path: str):
        """Import user profiles from file"""
        with open(input_path, 'r') as f:
            self.user_profiles = json.load(f)
        logger.info(f"User profiles imported from {input_path}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get recommendation engine status"""
        return {
            'name': self.name,
            'version': self.version,
            'total_users': len(self.user_profiles),
            'total_content': len(self.content_features),
            'cache_size': len(self.recommendation_cache),
            'svd_trained': self.svd_model is not None,
            'config': self.config
        }


# System registration
def get_engine():
    """Factory function for engine registration"""
    return RecommendationEngine()