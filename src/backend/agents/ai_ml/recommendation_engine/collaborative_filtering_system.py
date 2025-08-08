"""
Advanced Collaborative Filtering System
Learns from similar users' success patterns for sophisticated content recommendations
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import json
import os
from datetime import datetime, timedelta
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD, NMF
from sklearn.preprocessing import StandardScaler
from scipy.sparse import csr_matrix
import pandas as pd
import logging

class CollaborativeFilteringSystem:
    """
    Advanced collaborative filtering system for creator success pattern learning
    Implements multiple CF approaches: user-based, item-based, and matrix factorization
    """
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # User-item interaction matrices
        self.user_item_matrix = None
        self.item_user_matrix = None
        
        # Model components
        self.svd_model = TruncatedSVD(n_components=50, random_state=42)
        self.nmf_model = NMF(n_components=50, random_state=42, max_iter=200)
        self.scaler = StandardScaler()
        
        # Similarity matrices
        self.user_similarity = None
        self.item_similarity = None
        
        # User and content profiles
        self.user_profiles = {}
        self.content_profiles = {}
        
        # Success patterns and metrics
        self.success_patterns = {}
        self.engagement_metrics = {}
        
        # Configuration
        self.min_interactions = 5
        self.similarity_threshold = 0.1
        self.top_k_similar = 20
        
        self.logger.info("Collaborative filtering system initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('CollaborativeFiltering')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def build_user_item_matrix(self, interaction_data: List[Dict]) -> Dict[str, Any]:
        """
        Build user-item interaction matrix from engagement data
        
        Args:
            interaction_data: List of interaction records
            
        Returns:
            Dict with matrix statistics
        """
        try:
            # Convert interactions to DataFrame
            df = pd.DataFrame(interaction_data)
            
            # Create pivot matrix (users x content)
            self.user_item_matrix = df.pivot_table(
                index='user_id', 
                columns='content_id', 
                values='engagement_score',
                fill_value=0
            )
            
            # Create item-user matrix (content x users)
            self.item_user_matrix = self.user_item_matrix.T
            
            # Store user and item mappings
            self.users = list(self.user_item_matrix.index)
            self.items = list(self.user_item_matrix.columns)
            
            stats = {
                'n_users': len(self.users),
                'n_items': len(self.items),
                'n_interactions': len(interaction_data),
                'sparsity': 1 - (len(interaction_data) / (len(self.users) * len(self.items))),
                'avg_interactions_per_user': len(interaction_data) / len(self.users),
                'avg_interactions_per_item': len(interaction_data) / len(self.items)
            }
            
            self.logger.info(f"Built user-item matrix: {stats['n_users']} users, {stats['n_items']} items")
            return stats
            
        except Exception as e:
            self.logger.error(f"Error building user-item matrix: {str(e)}")
            return {}
    
    def compute_user_similarity(self) -> np.ndarray:
        """
        Compute user similarity matrix using cosine similarity
        
        Returns:
            User similarity matrix
        """
        try:
            if self.user_item_matrix is None:
                raise ValueError("User-item matrix not built")
            
            # Compute cosine similarity between users
            self.user_similarity = cosine_similarity(self.user_item_matrix.values)
            
            # Set diagonal to 0 (user shouldn't be similar to themselves for recommendations)
            np.fill_diagonal(self.user_similarity, 0)
            
            self.logger.info("Computed user similarity matrix")
            return self.user_similarity
            
        except Exception as e:
            self.logger.error(f"Error computing user similarity: {str(e)}")
            return np.array([])
    
    def compute_item_similarity(self) -> np.ndarray:
        """
        Compute item similarity matrix using cosine similarity
        
        Returns:
            Item similarity matrix
        """
        try:
            if self.item_user_matrix is None:
                raise ValueError("Item-user matrix not built")
            
            # Compute cosine similarity between items
            self.item_similarity = cosine_similarity(self.item_user_matrix.values)
            
            # Set diagonal to 0
            np.fill_diagonal(self.item_similarity, 0)
            
            self.logger.info("Computed item similarity matrix")
            return self.item_similarity
            
        except Exception as e:
            self.logger.error(f"Error computing item similarity: {str(e)}")
            return np.array([])
    
    def fit_matrix_factorization(self) -> Dict[str, Any]:
        """
        Fit matrix factorization models (SVD and NMF)
        
        Returns:
            Model performance metrics
        """
        try:
            if self.user_item_matrix is None:
                raise ValueError("User-item matrix not built")
            
            # Prepare data
            matrix = self.user_item_matrix.values
            
            # Fit SVD model
            self.svd_model.fit(matrix)
            svd_explained_variance = np.sum(self.svd_model.explained_variance_ratio_)
            
            # Fit NMF model (requires non-negative values)
            matrix_nn = np.maximum(matrix, 0)  # Ensure non-negative
            self.nmf_model.fit(matrix_nn)
            nmf_reconstruction_error = self.nmf_model.reconstruction_err_
            
            metrics = {
                'svd_explained_variance': svd_explained_variance,
                'svd_components': self.svd_model.n_components,
                'nmf_reconstruction_error': nmf_reconstruction_error,
                'nmf_components': self.nmf_model.n_components
            }
            
            self.logger.info(f"Matrix factorization models fitted: SVD variance={svd_explained_variance:.3f}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error fitting matrix factorization: {str(e)}")
            return {}
    
    def get_user_recommendations(self, user_id: str, method: str = 'user_based', 
                               n_recommendations: int = 10) -> List[Dict[str, Any]]:
        """
        Generate recommendations for a user using specified method
        
        Args:
            user_id: Target user ID
            method: Recommendation method ('user_based', 'item_based', 'svd', 'nmf')
            n_recommendations: Number of recommendations to return
            
        Returns:
            List of recommendation dictionaries
        """
        try:
            if user_id not in self.users:
                return self._handle_cold_start_user(user_id, n_recommendations)
            
            user_idx = self.users.index(user_id)
            
            if method == 'user_based':
                return self._user_based_recommendations(user_idx, n_recommendations)
            elif method == 'item_based':
                return self._item_based_recommendations(user_idx, n_recommendations)
            elif method == 'svd':
                return self._svd_recommendations(user_idx, n_recommendations)
            elif method == 'nmf':
                return self._nmf_recommendations(user_idx, n_recommendations)
            else:
                raise ValueError(f"Unknown recommendation method: {method}")
                
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {str(e)}")
            return []
    
    def _user_based_recommendations(self, user_idx: int, n_recommendations: int) -> List[Dict[str, Any]]:
        """Generate user-based collaborative filtering recommendations"""
        if self.user_similarity is None:
            self.compute_user_similarity()
        
        # Get similar users
        similar_users = np.argsort(self.user_similarity[user_idx])[::-1][:self.top_k_similar]
        
        # Get user's interaction history
        user_interactions = self.user_item_matrix.iloc[user_idx]
        unrated_items = user_interactions[user_interactions == 0].index
        
        # Calculate predicted ratings
        predictions = []
        for item in unrated_items:
            item_idx = list(self.user_item_matrix.columns).index(item)
            
            # Weighted average of similar users' ratings
            numerator = 0
            denominator = 0
            
            for similar_user_idx in similar_users:
                similarity = self.user_similarity[user_idx][similar_user_idx]
                rating = self.user_item_matrix.iloc[similar_user_idx, item_idx]
                
                if rating > 0 and similarity > self.similarity_threshold:
                    numerator += similarity * rating
                    denominator += similarity
            
            if denominator > 0:
                predicted_rating = numerator / denominator
                predictions.append({
                    'content_id': item,
                    'predicted_score': predicted_rating,
                    'method': 'user_based',
                    'confidence': min(denominator / 10, 1.0),  # Normalize confidence
                    'similar_users_count': len([s for s in similar_users if self.user_similarity[user_idx][s] > self.similarity_threshold])
                })
        
        # Sort by predicted score and return top N
        predictions.sort(key=lambda x: x['predicted_score'], reverse=True)
        return predictions[:n_recommendations]
    
    def _item_based_recommendations(self, user_idx: int, n_recommendations: int) -> List[Dict[str, Any]]:
        """Generate item-based collaborative filtering recommendations"""
        if self.item_similarity is None:
            self.compute_item_similarity()
        
        # Get user's interaction history
        user_interactions = self.user_item_matrix.iloc[user_idx]
        rated_items = user_interactions[user_interactions > 0]
        unrated_items = user_interactions[user_interactions == 0].index
        
        # Calculate predicted ratings
        predictions = []
        for item in unrated_items:
            item_idx = list(self.user_item_matrix.columns).index(item)
            
            # Weighted average based on item similarity
            numerator = 0
            denominator = 0
            
            for rated_item in rated_items.index:
                rated_item_idx = list(self.user_item_matrix.columns).index(rated_item)
                similarity = self.item_similarity[item_idx][rated_item_idx]
                rating = rated_items[rated_item]
                
                if similarity > self.similarity_threshold:
                    numerator += similarity * rating
                    denominator += similarity
            
            if denominator > 0:
                predicted_rating = numerator / denominator
                predictions.append({
                    'content_id': item,
                    'predicted_score': predicted_rating,
                    'method': 'item_based',
                    'confidence': min(denominator / 10, 1.0),
                    'similar_items_count': len([s for s in self.item_similarity[item_idx] if s > self.similarity_threshold])
                })
        
        # Sort by predicted score and return top N
        predictions.sort(key=lambda x: x['predicted_score'], reverse=True)
        return predictions[:n_recommendations]
    
    def _svd_recommendations(self, user_idx: int, n_recommendations: int) -> List[Dict[str, Any]]:
        """Generate SVD-based recommendations"""
        # Transform user profile through SVD
        user_profile = self.user_item_matrix.iloc[user_idx].values.reshape(1, -1)
        user_latent = self.svd_model.transform(user_profile)
        
        # Reconstruct full rating predictions
        all_predictions = self.svd_model.inverse_transform(user_latent)[0]
        
        # Get unrated items
        user_interactions = self.user_item_matrix.iloc[user_idx]
        unrated_items = user_interactions[user_interactions == 0].index
        
        predictions = []
        for item in unrated_items:
            item_idx = list(self.user_item_matrix.columns).index(item)
            predicted_rating = all_predictions[item_idx]
            
            if predicted_rating > 0:
                predictions.append({
                    'content_id': item,
                    'predicted_score': predicted_rating,
                    'method': 'svd',
                    'confidence': 0.8,  # SVD generally has good confidence
                    'latent_factors': self.svd_model.n_components
                })
        
        # Sort by predicted score and return top N
        predictions.sort(key=lambda x: x['predicted_score'], reverse=True)
        return predictions[:n_recommendations]
    
    def _nmf_recommendations(self, user_idx: int, n_recommendations: int) -> List[Dict[str, Any]]:
        """Generate NMF-based recommendations"""
        # Transform user profile through NMF
        user_profile = np.maximum(self.user_item_matrix.iloc[user_idx].values, 0).reshape(1, -1)
        user_latent = self.nmf_model.transform(user_profile)
        
        # Reconstruct ratings
        all_predictions = (user_latent @ self.nmf_model.components_)[0]
        
        # Get unrated items
        user_interactions = self.user_item_matrix.iloc[user_idx]
        unrated_items = user_interactions[user_interactions == 0].index
        
        predictions = []
        for item in unrated_items:
            item_idx = list(self.user_item_matrix.columns).index(item)
            predicted_rating = all_predictions[item_idx]
            
            if predicted_rating > 0:
                predictions.append({
                    'content_id': item,
                    'predicted_score': predicted_rating,
                    'method': 'nmf',
                    'confidence': 0.75,
                    'latent_factors': self.nmf_model.n_components
                })
        
        # Sort by predicted score and return top N
        predictions.sort(key=lambda x: x['predicted_score'], reverse=True)
        return predictions[:n_recommendations]
    
    def _handle_cold_start_user(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """Handle recommendations for new users (cold start problem)"""
        # Return popular items or trending content
        if self.user_item_matrix is not None:
            # Calculate item popularity
            item_popularity = self.user_item_matrix.sum(axis=0).sort_values(ascending=False)
            
            recommendations = []
            for item, popularity_score in item_popularity.head(n_recommendations).items():
                recommendations.append({
                    'content_id': item,
                    'predicted_score': float(popularity_score) / len(self.users),  # Normalize
                    'method': 'popularity_based',
                    'confidence': 0.5,  # Lower confidence for cold start
                    'reason': 'popular_content'
                })
            
            return recommendations
        
        return []
    
    def analyze_success_patterns(self, user_interactions: List[Dict]) -> Dict[str, Any]:
        """
        Analyze success patterns across similar users
        
        Args:
            user_interactions: User interaction data with success metrics
            
        Returns:
            Success pattern analysis
        """
        try:
            # Group by user and content characteristics
            patterns = {
                'content_type_success': {},
                'timing_patterns': {},
                'engagement_patterns': {},
                'platform_preferences': {},
                'user_clusters': {}
            }
            
            # Analyze content type success
            df = pd.DataFrame(user_interactions)
            if 'content_type' in df.columns and 'success_score' in df.columns:
                content_success = df.groupby('content_type')['success_score'].agg([
                    'mean', 'median', 'std', 'count'
                ]).to_dict('index')
                patterns['content_type_success'] = content_success
            
            # Analyze timing patterns
            if 'post_time' in df.columns:
                df['hour'] = pd.to_datetime(df['post_time']).dt.hour
                df['day_of_week'] = pd.to_datetime(df['post_time']).dt.dayofweek
                
                timing_success = df.groupby(['hour', 'day_of_week'])['success_score'].mean()
                patterns['timing_patterns'] = timing_success.to_dict()
            
            # Analyze engagement patterns
            if 'engagement_metrics' in df.columns:
                engagement_stats = df['engagement_metrics'].apply(pd.Series).describe().to_dict()
                patterns['engagement_patterns'] = engagement_stats
            
            # Store patterns
            self.success_patterns = patterns
            
            self.logger.info(f"Analyzed success patterns for {len(user_interactions)} interactions")
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error analyzing success patterns: {str(e)}")
            return {}
    
    def get_similar_users(self, user_id: str, n_similar: int = 10) -> List[Dict[str, Any]]:
        """
        Find users similar to the given user
        
        Args:
            user_id: Target user ID
            n_similar: Number of similar users to return
            
        Returns:
            List of similar users with similarity scores
        """
        try:
            if user_id not in self.users or self.user_similarity is None:
                return []
            
            user_idx = self.users.index(user_id)
            similarities = self.user_similarity[user_idx]
            
            # Get top similar users
            similar_indices = np.argsort(similarities)[::-1][:n_similar]
            
            similar_users = []
            for idx in similar_indices:
                if similarities[idx] > self.similarity_threshold:
                    similar_users.append({
                        'user_id': self.users[idx],
                        'similarity_score': float(similarities[idx]),
                        'common_interactions': self._count_common_interactions(user_idx, idx)
                    })
            
            return similar_users
            
        except Exception as e:
            self.logger.error(f"Error finding similar users: {str(e)}")
            return []
    
    def _count_common_interactions(self, user1_idx: int, user2_idx: int) -> int:
        """Count common interactions between two users"""
        user1_interactions = self.user_item_matrix.iloc[user1_idx] > 0
        user2_interactions = self.user_item_matrix.iloc[user2_idx] > 0
        return int((user1_interactions & user2_interactions).sum())
    
    def evaluate_recommendations(self, test_interactions: List[Dict]) -> Dict[str, float]:
        """
        Evaluate recommendation quality using test data
        
        Args:
            test_interactions: Test interaction data
            
        Returns:
            Evaluation metrics
        """
        try:
            metrics = {
                'precision_at_10': 0,
                'recall_at_10': 0,
                'f1_at_10': 0,
                'mean_reciprocal_rank': 0,
                'coverage': 0
            }
            
            total_users = 0
            total_precision = 0
            total_recall = 0
            total_mrr = 0
            recommended_items = set()
            
            for interaction in test_interactions:
                user_id = interaction['user_id']
                actual_item = interaction['content_id']
                
                if user_id in self.users:
                    # Get recommendations for user
                    recommendations = self.get_user_recommendations(user_id, method='user_based', n_recommendations=10)
                    recommended_items_list = [rec['content_id'] for rec in recommendations]
                    recommended_items.update(recommended_items_list)
                    
                    # Calculate metrics
                    if actual_item in recommended_items_list:
                        rank = recommended_items_list.index(actual_item) + 1
                        total_precision += 1 / len(recommended_items_list)
                        total_recall += 1
                        total_mrr += 1 / rank
                    
                    total_users += 1
            
            if total_users > 0:
                metrics['precision_at_10'] = total_precision / total_users
                metrics['recall_at_10'] = total_recall / total_users
                metrics['mean_reciprocal_rank'] = total_mrr / total_users
                
                if metrics['precision_at_10'] + metrics['recall_at_10'] > 0:
                    metrics['f1_at_10'] = 2 * (metrics['precision_at_10'] * metrics['recall_at_10']) / (metrics['precision_at_10'] + metrics['recall_at_10'])
                
                # Coverage: percentage of items that can be recommended
                metrics['coverage'] = len(recommended_items) / len(self.items) if len(self.items) > 0 else 0
            
            self.logger.info(f"Evaluation metrics: Precision={metrics['precision_at_10']:.3f}, Recall={metrics['recall_at_10']:.3f}")
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error evaluating recommendations: {str(e)}")
            return {}
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            stats = {
                'matrix_stats': {},
                'model_stats': {},
                'similarity_stats': {},
                'recommendation_stats': {}
            }
            
            if self.user_item_matrix is not None:
                stats['matrix_stats'] = {
                    'n_users': len(self.users),
                    'n_items': len(self.items),
                    'sparsity': 1 - (self.user_item_matrix.values > 0).sum() / self.user_item_matrix.size,
                    'avg_user_interactions': float((self.user_item_matrix > 0).sum(axis=1).mean()),
                    'avg_item_interactions': float((self.user_item_matrix > 0).sum(axis=0).mean())
                }
            
            if self.user_similarity is not None:
                stats['similarity_stats'] = {
                    'avg_user_similarity': float(np.mean(self.user_similarity)),
                    'max_user_similarity': float(np.max(self.user_similarity)),
                    'users_above_threshold': int((self.user_similarity > self.similarity_threshold).sum()),
                    'similarity_distribution': {
                        'q25': float(np.percentile(self.user_similarity, 25)),
                        'q50': float(np.percentile(self.user_similarity, 50)),
                        'q75': float(np.percentile(self.user_similarity, 75))
                    }
                }
            
            stats['model_stats'] = {
                'svd_components': getattr(self.svd_model, 'n_components', 0),
                'nmf_components': getattr(self.nmf_model, 'n_components', 0),
                'min_interactions': self.min_interactions,
                'similarity_threshold': self.similarity_threshold,
                'top_k_similar': self.top_k_similar
            }
            
            stats['recommendation_stats'] = {
                'success_patterns_count': len(self.success_patterns),
                'user_profiles_count': len(self.user_profiles),
                'content_profiles_count': len(self.content_profiles)
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {str(e)}")
            return {}

def main():
    """Demonstration of collaborative filtering system"""
    # Initialize system
    cf_system = CollaborativeFilteringSystem()
    
    # Example interaction data
    interaction_data = [
        {'user_id': 'user1', 'content_id': 'video1', 'engagement_score': 4.5, 'timestamp': '2024-01-01'},
        {'user_id': 'user1', 'content_id': 'video2', 'engagement_score': 3.8, 'timestamp': '2024-01-02'},
        {'user_id': 'user2', 'content_id': 'video1', 'engagement_score': 4.2, 'timestamp': '2024-01-01'},
        {'user_id': 'user2', 'content_id': 'video3', 'engagement_score': 4.7, 'timestamp': '2024-01-03'},
        {'user_id': 'user3', 'content_id': 'video2', 'engagement_score': 3.9, 'timestamp': '2024-01-02'},
        {'user_id': 'user3', 'content_id': 'video3', 'engagement_score': 4.1, 'timestamp': '2024-01-03'},
    ]
    
    # Build user-item matrix
    matrix_stats = cf_system.build_user_item_matrix(interaction_data)
    print("Matrix Statistics:", json.dumps(matrix_stats, indent=2))
    
    # Compute similarities
    cf_system.compute_user_similarity()
    cf_system.compute_item_similarity()
    
    # Fit matrix factorization models
    model_metrics = cf_system.fit_matrix_factorization()
    print("Model Metrics:", json.dumps(model_metrics, indent=2))
    
    # Generate recommendations
    recommendations = cf_system.get_user_recommendations('user1', method='user_based', n_recommendations=5)
    print("User-based Recommendations:", json.dumps(recommendations, indent=2))
    
    # Get similar users
    similar_users = cf_system.get_similar_users('user1', n_similar=5)
    print("Similar Users:", json.dumps(similar_users, indent=2))
    
    # System statistics
    stats = cf_system.get_system_stats()
    print("System Statistics:", json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()