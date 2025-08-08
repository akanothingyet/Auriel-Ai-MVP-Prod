"""
Advanced Content-Based Filtering Engine
Recommends content based on similarity analysis and content characteristics
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import json
import os
from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA
import pandas as pd
import logging
from collections import Counter

class ContentBasedFilteringEngine:
    """
    Advanced content-based filtering for personalized content recommendations
    Analyzes content features, user preferences, and similarity patterns
    """
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # Content feature extractors
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 3),
            min_df=2,
            max_df=0.8
        )
        
        # Scaling and dimensionality reduction
        self.feature_scaler = StandardScaler()
        self.pca_reducer = PCA(n_components=100, random_state=42)
        
        # Content and user data
        self.content_features = {}
        self.content_vectors = None
        self.user_profiles = {}
        self.content_similarity_matrix = None
        
        # Feature categories
        self.textual_features = {}
        self.visual_features = {}
        self.audio_features = {}
        self.metadata_features = {}
        self.engagement_features = {}
        
        # Configuration
        self.similarity_threshold = 0.1
        self.top_k_similar = 50
        self.feature_weights = {
            'textual': 0.3,
            'visual': 0.25,
            'audio': 0.2,
            'metadata': 0.15,
            'engagement': 0.1
        }
        
        self.logger.info("Content-based filtering engine initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('ContentBasedFiltering')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def extract_content_features(self, content_data: List[Dict]) -> Dict[str, Any]:
        """
        Extract comprehensive features from content data
        
        Args:
            content_data: List of content dictionaries
            
        Returns:
            Feature extraction statistics
        """
        try:
            # Convert to DataFrame for easier processing
            df = pd.DataFrame(content_data)
            
            # Extract textual features
            if 'title' in df.columns or 'description' in df.columns or 'transcript' in df.columns:
                self._extract_textual_features(df)
            
            # Extract visual features
            if 'visual_features' in df.columns:
                self._extract_visual_features(df)
            
            # Extract audio features
            if 'audio_features' in df.columns:
                self._extract_audio_features(df)
            
            # Extract metadata features
            self._extract_metadata_features(df)
            
            # Extract engagement features
            if 'engagement_metrics' in df.columns:
                self._extract_engagement_features(df)
            
            # Combine all features
            self._combine_features(df)
            
            stats = {
                'total_content_items': len(content_data),
                'textual_features_count': len(self.textual_features),
                'visual_features_count': len(self.visual_features),
                'audio_features_count': len(self.audio_features),
                'metadata_features_count': len(self.metadata_features),
                'engagement_features_count': len(self.engagement_features),
                'combined_feature_dimensions': self.content_vectors.shape[1] if self.content_vectors is not None else 0
            }
            
            self.logger.info(f"Extracted features for {stats['total_content_items']} content items")
            return stats
            
        except Exception as e:
            self.logger.error(f"Error extracting content features: {str(e)}")
            return {}
    
    def _extract_textual_features(self, df: pd.DataFrame):
        """Extract textual features from content"""
        # Combine text fields
        text_columns = ['title', 'description', 'transcript', 'captions']
        existing_columns = [col for col in text_columns if col in df.columns]
        
        if existing_columns:
            # Combine all text into single field
            df['combined_text'] = df[existing_columns].fillna('').apply(
                lambda x: ' '.join(x.astype(str)), axis=1
            )
            
            # Extract TF-IDF features
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(df['combined_text'])
            feature_names = self.tfidf_vectorizer.get_feature_names_out()
            
            # Store features for each content item
            for idx, content_id in enumerate(df['content_id']):
                self.textual_features[content_id] = {
                    'tfidf_vector': tfidf_matrix[idx].toarray().flatten(),
                    'word_count': len(df.iloc[idx]['combined_text'].split()),
                    'char_count': len(df.iloc[idx]['combined_text']),
                    'top_keywords': self._extract_top_keywords(
                        tfidf_matrix[idx], feature_names, top_k=10
                    )
                }
            
            self.logger.info(f"Extracted textual features with {len(feature_names)} TF-IDF dimensions")
    
    def _extract_top_keywords(self, tfidf_vector, feature_names: List[str], top_k: int = 10) -> List[Tuple[str, float]]:
        """Extract top keywords from TF-IDF vector"""
        tfidf_scores = tfidf_vector.toarray().flatten()
        top_indices = np.argsort(tfidf_scores)[-top_k:][::-1]
        return [(feature_names[i], float(tfidf_scores[i])) for i in top_indices if tfidf_scores[i] > 0]
    
    def _extract_visual_features(self, df: pd.DataFrame):
        """Extract visual features from content"""
        for idx, content_id in enumerate(df['content_id']):
            visual_data = df.iloc[idx].get('visual_features', {})
            
            if isinstance(visual_data, dict):
                self.visual_features[content_id] = {
                    'color_histogram': visual_data.get('color_histogram', []),
                    'brightness_avg': visual_data.get('brightness_avg', 0),
                    'contrast_score': visual_data.get('contrast_score', 0),
                    'face_count': visual_data.get('face_count', 0),
                    'object_count': visual_data.get('object_count', 0),
                    'scene_type': visual_data.get('scene_type', 'unknown'),
                    'visual_complexity': visual_data.get('visual_complexity', 0),
                    'motion_intensity': visual_data.get('motion_intensity', 0),
                    'aspect_ratio': visual_data.get('aspect_ratio', 1.0),
                    'resolution_quality': visual_data.get('resolution_quality', 'medium')
                }
            else:
                # Default values if visual features are not available
                self.visual_features[content_id] = {
                    'color_histogram': [],
                    'brightness_avg': 0.5,
                    'contrast_score': 0.5,
                    'face_count': 0,
                    'object_count': 0,
                    'scene_type': 'unknown',
                    'visual_complexity': 0.5,
                    'motion_intensity': 0.5,
                    'aspect_ratio': 1.0,
                    'resolution_quality': 'medium'
                }
        
        self.logger.info(f"Extracted visual features for {len(self.visual_features)} items")
    
    def _extract_audio_features(self, df: pd.DataFrame):
        """Extract audio features from content"""
        for idx, content_id in enumerate(df['content_id']):
            audio_data = df.iloc[idx].get('audio_features', {})
            
            if isinstance(audio_data, dict):
                self.audio_features[content_id] = {
                    'tempo': audio_data.get('tempo', 120),
                    'key': audio_data.get('key', 'C'),
                    'energy': audio_data.get('energy', 0.5),
                    'valence': audio_data.get('valence', 0.5),
                    'danceability': audio_data.get('danceability', 0.5),
                    'speech_ratio': audio_data.get('speech_ratio', 0.5),
                    'music_ratio': audio_data.get('music_ratio', 0.5),
                    'volume_avg': audio_data.get('volume_avg', 0.5),
                    'frequency_range': audio_data.get('frequency_range', [20, 20000]),
                    'audio_quality': audio_data.get('audio_quality', 'medium')
                }
            else:
                # Default values
                self.audio_features[content_id] = {
                    'tempo': 120,
                    'key': 'C',
                    'energy': 0.5,
                    'valence': 0.5,
                    'danceability': 0.5,
                    'speech_ratio': 0.5,
                    'music_ratio': 0.5,
                    'volume_avg': 0.5,
                    'frequency_range': [20, 20000],
                    'audio_quality': 'medium'
                }
        
        self.logger.info(f"Extracted audio features for {len(self.audio_features)} items")
    
    def _extract_metadata_features(self, df: pd.DataFrame):
        """Extract metadata features from content"""
        for idx, content_id in enumerate(df['content_id']):
            row = df.iloc[idx]
            
            self.metadata_features[content_id] = {
                'duration': row.get('duration', 0),
                'upload_time': row.get('upload_time', datetime.now().isoformat()),
                'category': row.get('category', 'general'),
                'platform': row.get('platform', 'unknown'),
                'language': row.get('language', 'en'),
                'hashtags': row.get('hashtags', []),
                'creator_id': row.get('creator_id', 'unknown'),
                'content_type': row.get('content_type', 'video'),
                'is_original': row.get('is_original', True),
                'content_rating': row.get('content_rating', 'general')
            }
        
        self.logger.info(f"Extracted metadata features for {len(self.metadata_features)} items")
    
    def _extract_engagement_features(self, df: pd.DataFrame):
        """Extract engagement-based features from content"""
        for idx, content_id in enumerate(df['content_id']):
            engagement_data = df.iloc[idx].get('engagement_metrics', {})
            
            if isinstance(engagement_data, dict):
                self.engagement_features[content_id] = {
                    'view_count': engagement_data.get('views', 0),
                    'like_count': engagement_data.get('likes', 0),
                    'share_count': engagement_data.get('shares', 0),
                    'comment_count': engagement_data.get('comments', 0),
                    'engagement_rate': engagement_data.get('engagement_rate', 0),
                    'retention_rate': engagement_data.get('retention_rate', 0),
                    'click_through_rate': engagement_data.get('ctr', 0),
                    'viral_coefficient': engagement_data.get('viral_coefficient', 0),
                    'time_to_peak': engagement_data.get('time_to_peak', 24),
                    'audience_overlap': engagement_data.get('audience_overlap', 0)
                }
            else:
                # Default values
                self.engagement_features[content_id] = {
                    'view_count': 0,
                    'like_count': 0,
                    'share_count': 0,
                    'comment_count': 0,
                    'engagement_rate': 0,
                    'retention_rate': 0,
                    'click_through_rate': 0,
                    'viral_coefficient': 0,
                    'time_to_peak': 24,
                    'audience_overlap': 0
                }
        
        self.logger.info(f"Extracted engagement features for {len(self.engagement_features)} items")
    
    def _combine_features(self, df: pd.DataFrame):
        """Combine all feature types into unified vectors"""
        content_ids = df['content_id'].tolist()
        combined_vectors = []
        
        for content_id in content_ids:
            feature_vector = []
            
            # Add textual features
            if content_id in self.textual_features:
                tfidf_vector = self.textual_features[content_id]['tfidf_vector']
                feature_vector.extend(tfidf_vector * self.feature_weights['textual'])
                
                # Add text statistics
                feature_vector.extend([
                    self.textual_features[content_id]['word_count'] / 1000,  # Normalize
                    self.textual_features[content_id]['char_count'] / 10000  # Normalize
                ])
            else:
                # Add zeros if textual features not available
                feature_vector.extend([0] * (self.tfidf_vectorizer.max_features + 2))
            
            # Add visual features
            if content_id in self.visual_features:
                visual_data = self.visual_features[content_id]
                visual_vector = [
                    visual_data['brightness_avg'],
                    visual_data['contrast_score'],
                    visual_data['face_count'] / 10,  # Normalize
                    visual_data['object_count'] / 50,  # Normalize
                    visual_data['visual_complexity'],
                    visual_data['motion_intensity'],
                    visual_data['aspect_ratio'],
                    1.0 if visual_data['resolution_quality'] == 'high' else 0.5 if visual_data['resolution_quality'] == 'medium' else 0.0
                ]
                feature_vector.extend(np.array(visual_vector) * self.feature_weights['visual'])
            else:
                feature_vector.extend([0] * 8)
            
            # Add audio features
            if content_id in self.audio_features:
                audio_data = self.audio_features[content_id]
                audio_vector = [
                    audio_data['tempo'] / 200,  # Normalize
                    audio_data['energy'],
                    audio_data['valence'],
                    audio_data['danceability'],
                    audio_data['speech_ratio'],
                    audio_data['music_ratio'],
                    audio_data['volume_avg']
                ]
                feature_vector.extend(np.array(audio_vector) * self.feature_weights['audio'])
            else:
                feature_vector.extend([0] * 7)
            
            # Add metadata features (categorical encoded)
            if content_id in self.metadata_features:
                metadata = self.metadata_features[content_id]
                metadata_vector = [
                    metadata['duration'] / 3600,  # Normalize to hours
                    len(metadata['hashtags']) / 20,  # Normalize
                    1.0 if metadata['is_original'] else 0.0,
                    1.0 if metadata['content_type'] == 'video' else 0.5 if metadata['content_type'] == 'audio' else 0.0
                ]
                feature_vector.extend(np.array(metadata_vector) * self.feature_weights['metadata'])
            else:
                feature_vector.extend([0] * 4)
            
            # Add engagement features
            if content_id in self.engagement_features:
                engagement = self.engagement_features[content_id]
                engagement_vector = [
                    np.log1p(engagement['view_count']) / 20,  # Log-normalize
                    np.log1p(engagement['like_count']) / 15,
                    np.log1p(engagement['share_count']) / 10,
                    np.log1p(engagement['comment_count']) / 15,
                    engagement['engagement_rate'],
                    engagement['retention_rate'],
                    engagement['viral_coefficient']
                ]
                feature_vector.extend(np.array(engagement_vector) * self.feature_weights['engagement'])
            else:
                feature_vector.extend([0] * 7)
            
            combined_vectors.append(feature_vector)
        
        # Convert to numpy array and normalize
        self.content_vectors = np.array(combined_vectors)
        if self.content_vectors.size > 0:
            self.content_vectors = self.feature_scaler.fit_transform(self.content_vectors)
            
            # Apply PCA for dimensionality reduction if needed
            if self.content_vectors.shape[1] > 100:
                self.content_vectors = self.pca_reducer.fit_transform(self.content_vectors)
        
        # Store content ID mapping
        self.content_ids = content_ids
        
        self.logger.info(f"Combined features into {self.content_vectors.shape} matrix")
    
    def compute_content_similarity(self) -> np.ndarray:
        """
        Compute content similarity matrix
        
        Returns:
            Content similarity matrix
        """
        try:
            if self.content_vectors is None:
                raise ValueError("Content features not extracted")
            
            # Compute cosine similarity
            self.content_similarity_matrix = cosine_similarity(self.content_vectors)
            
            # Set diagonal to 0 (content shouldn't be similar to itself)
            np.fill_diagonal(self.content_similarity_matrix, 0)
            
            self.logger.info("Computed content similarity matrix")
            return self.content_similarity_matrix
            
        except Exception as e:
            self.logger.error(f"Error computing content similarity: {str(e)}")
            return np.array([])
    
    def build_user_profile(self, user_id: str, user_interactions: List[Dict]) -> Dict[str, Any]:
        """
        Build user profile based on interaction history
        
        Args:
            user_id: User identifier
            user_interactions: List of user interaction records
            
        Returns:
            User profile dictionary
        """
        try:
            if not user_interactions:
                return {}
            
            # Extract content IDs and ratings
            interacted_content = []
            ratings = []
            
            for interaction in user_interactions:
                content_id = interaction.get('content_id')
                rating = interaction.get('rating', interaction.get('engagement_score', 0))
                
                if content_id in self.content_ids:
                    content_idx = self.content_ids.index(content_id)
                    interacted_content.append(content_idx)
                    ratings.append(rating)
            
            if not interacted_content:
                return {}
            
            # Compute weighted average of content vectors
            content_vectors = self.content_vectors[interacted_content]
            ratings = np.array(ratings)
            
            # Normalize ratings to [0, 1]
            ratings_normalized = (ratings - ratings.min()) / (ratings.max() - ratings.min()) if ratings.max() > ratings.min() else np.ones_like(ratings)
            
            # Weighted average profile
            user_vector = np.average(content_vectors, axis=0, weights=ratings_normalized)
            
            # Additional profile statistics
            profile = {
                'user_vector': user_vector,
                'n_interactions': len(user_interactions),
                'avg_rating': float(np.mean(ratings)),
                'rating_std': float(np.std(ratings)),
                'preferred_categories': self._get_preferred_categories(user_interactions),
                'preferred_durations': self._get_preferred_durations(user_interactions),
                'activity_patterns': self._get_activity_patterns(user_interactions),
                'content_diversity': self._calculate_content_diversity(interacted_content)
            }
            
            self.user_profiles[user_id] = profile
            
            self.logger.info(f"Built profile for user {user_id} with {len(user_interactions)} interactions")
            return profile
            
        except Exception as e:
            self.logger.error(f"Error building user profile: {str(e)}")
            return {}
    
    def _get_preferred_categories(self, interactions: List[Dict]) -> Dict[str, int]:
        """Get user's preferred content categories"""
        categories = [interaction.get('category', 'general') for interaction in interactions]
        return dict(Counter(categories).most_common(10))
    
    def _get_preferred_durations(self, interactions: List[Dict]) -> Dict[str, float]:
        """Get user's preferred content durations"""
        durations = [interaction.get('duration', 0) for interaction in interactions]
        if durations:
            return {
                'avg_duration': float(np.mean(durations)),
                'preferred_range': [float(np.percentile(durations, 25)), float(np.percentile(durations, 75))]
            }
        return {'avg_duration': 0, 'preferred_range': [0, 0]}
    
    def _get_activity_patterns(self, interactions: List[Dict]) -> Dict[str, Any]:
        """Analyze user's activity patterns"""
        timestamps = []
        for interaction in interactions:
            timestamp = interaction.get('timestamp')
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    timestamps.append(dt)
                except:
                    continue
        
        if timestamps:
            hours = [dt.hour for dt in timestamps]
            days = [dt.weekday() for dt in timestamps]
            
            return {
                'most_active_hours': dict(Counter(hours).most_common(5)),
                'most_active_days': dict(Counter(days).most_common(7)),
                'activity_span_days': (max(timestamps) - min(timestamps)).days
            }
        
        return {'most_active_hours': {}, 'most_active_days': {}, 'activity_span_days': 0}
    
    def _calculate_content_diversity(self, content_indices: List[int]) -> float:
        """Calculate diversity of user's content consumption"""
        if len(content_indices) < 2:
            return 0.0
        
        # Calculate pairwise similarities
        similarities = []
        for i in range(len(content_indices)):
            for j in range(i + 1, len(content_indices)):
                idx1, idx2 = content_indices[i], content_indices[j]
                similarity = self.content_similarity_matrix[idx1][idx2] if self.content_similarity_matrix is not None else 0
                similarities.append(similarity)
        
        # Diversity is inverse of average similarity
        avg_similarity = np.mean(similarities) if similarities else 0
        return 1.0 - avg_similarity
    
    def get_content_recommendations(self, user_id: str, n_recommendations: int = 10,
                                 exclude_seen: bool = True) -> List[Dict[str, Any]]:
        """
        Generate content-based recommendations for a user
        
        Args:
            user_id: Target user ID
            n_recommendations: Number of recommendations to return
            exclude_seen: Whether to exclude previously seen content
            
        Returns:
            List of recommendation dictionaries
        """
        try:
            if user_id not in self.user_profiles:
                return self._handle_cold_start_user(user_id, n_recommendations)
            
            user_profile = self.user_profiles[user_id]
            user_vector = user_profile['user_vector']
            
            # Calculate similarity between user profile and all content
            content_scores = cosine_similarity([user_vector], self.content_vectors)[0]
            
            # Get content recommendations
            content_indices = np.argsort(content_scores)[::-1]
            
            recommendations = []
            seen_content = set()
            
            # If excluding seen content, get user's interaction history
            if exclude_seen:
                # This would typically come from a database query
                # For now, we'll use a placeholder
                seen_content = set()
            
            for idx in content_indices:
                content_id = self.content_ids[idx]
                
                if exclude_seen and content_id in seen_content:
                    continue
                
                if content_scores[idx] > self.similarity_threshold:
                    recommendation = {
                        'content_id': content_id,
                        'similarity_score': float(content_scores[idx]),
                        'method': 'content_based',
                        'confidence': min(content_scores[idx] * 2, 1.0),
                        'explanation': self._generate_explanation(user_profile, content_id),
                        'feature_contributions': self._analyze_feature_contributions(user_vector, self.content_vectors[idx])
                    }
                    
                    recommendations.append(recommendation)
                    
                    if len(recommendations) >= n_recommendations:
                        break
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating content recommendations: {str(e)}")
            return []
    
    def _handle_cold_start_user(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """Handle recommendations for new users"""
        # Return popular or trending content
        if self.engagement_features:
            # Sort by engagement metrics
            content_popularity = []
            for content_id in self.content_ids:
                if content_id in self.engagement_features:
                    engagement = self.engagement_features[content_id]
                    popularity_score = (
                        np.log1p(engagement['view_count']) * 0.4 +
                        engagement['engagement_rate'] * 0.3 +
                        engagement['viral_coefficient'] * 0.3
                    )
                    content_popularity.append((content_id, popularity_score))
            
            # Sort by popularity and return top N
            content_popularity.sort(key=lambda x: x[1], reverse=True)
            
            recommendations = []
            for content_id, score in content_popularity[:n_recommendations]:
                recommendations.append({
                    'content_id': content_id,
                    'similarity_score': float(score) / 10,  # Normalize
                    'method': 'popularity_based',
                    'confidence': 0.5,
                    'explanation': f"Popular content with high engagement",
                    'reason': 'cold_start'
                })
            
            return recommendations
        
        return []
    
    def _generate_explanation(self, user_profile: Dict, content_id: str) -> str:
        """Generate explanation for why content is recommended"""
        explanations = []
        
        # Check preferred categories
        if 'preferred_categories' in user_profile and content_id in self.metadata_features:
            content_category = self.metadata_features[content_id]['category']
            if content_category in user_profile['preferred_categories']:
                explanations.append(f"matches your interest in {content_category}")
        
        # Check content similarity
        explanations.append("similar to content you've enjoyed before")
        
        # Check engagement patterns
        if content_id in self.engagement_features:
            engagement = self.engagement_features[content_id]
            if engagement['engagement_rate'] > 0.05:  # 5% threshold
                explanations.append("has high engagement from other users")
        
        return ", ".join(explanations) if explanations else "recommended based on your profile"
    
    def _analyze_feature_contributions(self, user_vector: np.ndarray, content_vector: np.ndarray) -> Dict[str, float]:
        """Analyze which features contribute most to the similarity"""
        # Calculate feature-wise similarities (simplified)
        feature_similarities = user_vector * content_vector
        
        # Group by feature types (approximation based on known feature positions)
        contributions = {
            'textual': float(np.mean(feature_similarities[:100])) if len(feature_similarities) > 100 else 0,
            'visual': float(np.mean(feature_similarities[100:108])) if len(feature_similarities) > 108 else 0,
            'audio': float(np.mean(feature_similarities[108:115])) if len(feature_similarities) > 115 else 0,
            'metadata': float(np.mean(feature_similarities[115:119])) if len(feature_similarities) > 119 else 0,
            'engagement': float(np.mean(feature_similarities[119:])) if len(feature_similarities) > 119 else 0
        }
        
        return contributions
    
    def find_similar_content(self, content_id: str, n_similar: int = 10) -> List[Dict[str, Any]]:
        """
        Find content similar to the given content
        
        Args:
            content_id: Target content ID
            n_similar: Number of similar items to return
            
        Returns:
            List of similar content with similarity scores
        """
        try:
            if content_id not in self.content_ids or self.content_similarity_matrix is None:
                return []
            
            content_idx = self.content_ids.index(content_id)
            similarities = self.content_similarity_matrix[content_idx]
            
            # Get top similar content
            similar_indices = np.argsort(similarities)[::-1][:n_similar]
            
            similar_content = []
            for idx in similar_indices:
                if similarities[idx] > self.similarity_threshold:
                    similar_content.append({
                        'content_id': self.content_ids[idx],
                        'similarity_score': float(similarities[idx]),
                        'content_features': self._get_content_summary(self.content_ids[idx])
                    })
            
            return similar_content
            
        except Exception as e:
            self.logger.error(f"Error finding similar content: {str(e)}")
            return []
    
    def _get_content_summary(self, content_id: str) -> Dict[str, Any]:
        """Get summary of content features"""
        summary = {}
        
        if content_id in self.metadata_features:
            metadata = self.metadata_features[content_id]
            summary.update({
                'category': metadata['category'],
                'duration': metadata['duration'],
                'platform': metadata['platform']
            })
        
        if content_id in self.textual_features:
            textual = self.textual_features[content_id]
            summary['top_keywords'] = textual['top_keywords'][:3]
        
        if content_id in self.engagement_features:
            engagement = self.engagement_features[content_id]
            summary.update({
                'engagement_rate': engagement['engagement_rate'],
                'viral_coefficient': engagement['viral_coefficient']
            })
        
        return summary
    
    def evaluate_recommendations(self, test_data: List[Dict]) -> Dict[str, float]:
        """
        Evaluate recommendation quality using test data
        
        Args:
            test_data: Test interaction data
            
        Returns:
            Evaluation metrics
        """
        try:
            metrics = {
                'precision_at_10': 0,
                'recall_at_10': 0,
                'f1_at_10': 0,
                'mean_reciprocal_rank': 0,
                'coverage': 0,
                'diversity': 0
            }
            
            total_users = 0
            total_precision = 0
            total_recall = 0
            total_mrr = 0
            all_recommended = set()
            diversity_scores = []
            
            # Group test data by user
            user_test_data = {}
            for item in test_data:
                user_id = item['user_id']
                if user_id not in user_test_data:
                    user_test_data[user_id] = []
                user_test_data[user_id].append(item['content_id'])
            
            for user_id, actual_items in user_test_data.items():
                if user_id in self.user_profiles:
                    # Get recommendations
                    recommendations = self.get_content_recommendations(user_id, n_recommendations=10)
                    recommended_items = [rec['content_id'] for rec in recommendations]
                    all_recommended.update(recommended_items)
                    
                    # Calculate metrics
                    hits = len(set(actual_items) & set(recommended_items))
                    if len(recommended_items) > 0:
                        total_precision += hits / len(recommended_items)
                    if len(actual_items) > 0:
                        total_recall += hits / len(actual_items)
                    
                    # MRR
                    for actual_item in actual_items:
                        if actual_item in recommended_items:
                            rank = recommended_items.index(actual_item) + 1
                            total_mrr += 1 / rank
                            break
                    
                    # Diversity
                    if len(recommended_items) > 1:
                        diversity_scores.append(self._calculate_recommendation_diversity(recommended_items))
                    
                    total_users += 1
            
            if total_users > 0:
                metrics['precision_at_10'] = total_precision / total_users
                metrics['recall_at_10'] = total_recall / total_users
                metrics['mean_reciprocal_rank'] = total_mrr / total_users
                
                if metrics['precision_at_10'] + metrics['recall_at_10'] > 0:
                    metrics['f1_at_10'] = 2 * (metrics['precision_at_10'] * metrics['recall_at_10']) / (metrics['precision_at_10'] + metrics['recall_at_10'])
                
                metrics['coverage'] = len(all_recommended) / len(self.content_ids) if len(self.content_ids) > 0 else 0
                metrics['diversity'] = np.mean(diversity_scores) if diversity_scores else 0
            
            self.logger.info(f"Evaluation metrics: Precision={metrics['precision_at_10']:.3f}, Diversity={metrics['diversity']:.3f}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error evaluating recommendations: {str(e)}")
            return {}
    
    def _calculate_recommendation_diversity(self, recommended_items: List[str]) -> float:
        """Calculate diversity of a recommendation list"""
        if len(recommended_items) < 2:
            return 0.0
        
        similarities = []
        for i in range(len(recommended_items)):
            for j in range(i + 1, len(recommended_items)):
                item1_idx = self.content_ids.index(recommended_items[i]) if recommended_items[i] in self.content_ids else -1
                item2_idx = self.content_ids.index(recommended_items[j]) if recommended_items[j] in self.content_ids else -1
                
                if item1_idx != -1 and item2_idx != -1 and self.content_similarity_matrix is not None:
                    similarity = self.content_similarity_matrix[item1_idx][item2_idx]
                    similarities.append(similarity)
        
        return 1.0 - np.mean(similarities) if similarities else 0.0
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            stats = {
                'content_stats': {},
                'feature_stats': {},
                'user_stats': {},
                'model_stats': {}
            }
            
            # Content statistics
            stats['content_stats'] = {
                'total_content_items': len(self.content_ids) if hasattr(self, 'content_ids') else 0,
                'content_with_textual_features': len(self.textual_features),
                'content_with_visual_features': len(self.visual_features),
                'content_with_audio_features': len(self.audio_features),
                'content_with_engagement_features': len(self.engagement_features)
            }
            
            # Feature statistics
            if self.content_vectors is not None:
                stats['feature_stats'] = {
                    'feature_dimensions': self.content_vectors.shape[1],
                    'feature_density': float(np.mean(self.content_vectors != 0)),
                    'feature_variance': float(np.mean(np.var(self.content_vectors, axis=0)))
                }
            
            # User statistics
            stats['user_stats'] = {
                'total_user_profiles': len(self.user_profiles),
                'avg_user_interactions': float(np.mean([profile['n_interactions'] for profile in self.user_profiles.values()])) if self.user_profiles else 0
            }
            
            # Model statistics
            stats['model_stats'] = {
                'tfidf_features': self.tfidf_vectorizer.max_features,
                'similarity_threshold': self.similarity_threshold,
                'top_k_similar': self.top_k_similar,
                'feature_weights': self.feature_weights
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {str(e)}")
            return {}

def main():
    """Demonstration of content-based filtering engine"""
    # Initialize engine
    cb_engine = ContentBasedFilteringEngine()
    
    # Example content data
    content_data = [
        {
            'content_id': 'video1',
            'title': 'Amazing cooking tutorial',
            'description': 'Learn to cook delicious pasta',
            'category': 'cooking',
            'duration': 300,
            'platform': 'youtube',
            'engagement_metrics': {'views': 10000, 'likes': 800, 'engagement_rate': 0.08}
        },
        {
            'content_id': 'video2',
            'title': 'Travel vlog from Italy',
            'description': 'Exploring beautiful Italian cities',
            'category': 'travel',
            'duration': 600,
            'platform': 'youtube',
            'engagement_metrics': {'views': 15000, 'likes': 1200, 'engagement_rate': 0.08}
        }
    ]
    
    # Extract features
    extraction_stats = cb_engine.extract_content_features(content_data)
    print("Feature Extraction Stats:", json.dumps(extraction_stats, indent=2))
    
    # Compute similarity
    cb_engine.compute_content_similarity()
    
    # Build user profile
    user_interactions = [
        {'content_id': 'video1', 'rating': 4.5, 'timestamp': '2024-01-01T10:00:00Z'},
        {'content_id': 'video2', 'rating': 4.0, 'timestamp': '2024-01-02T15:00:00Z'}
    ]
    
    user_profile = cb_engine.build_user_profile('user1', user_interactions)
    print("User Profile Keys:", list(user_profile.keys()))
    
    # Get recommendations
    recommendations = cb_engine.get_content_recommendations('user1', n_recommendations=5)
    print("Recommendations:", json.dumps(recommendations, indent=2))
    
    # System statistics
    stats = cb_engine.get_system_stats()
    print("System Statistics:", json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()