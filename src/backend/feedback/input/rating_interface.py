"""
Quick rating system interface for collecting simple 1-10 scale feedback.
"""

from typing import Optional, Dict, Any
from datetime import datetime
from uuid import uuid4
import logging

from ..storage.database import get_session
from ..storage.schema import FeedbackEntry, VideoClip
from ..core.validation import validate_rating, validate_video_clip_id

logger = logging.getLogger(__name__)


class RatingInterface:
    """Interface for quick rating collection (1-10 scale)."""
    
    def __init__(self):
        """Initialize the rating interface."""
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def submit_rating(
        self,
        video_clip_id: str,
        rating: int,
        user_id: Optional[str] = None,
        comments: Optional[str] = None,
        tags: Optional[list] = None
    ) -> Dict[str, Any]:
        """Submit a quick rating for a video clip.
        
        Args:
            video_clip_id: ID of the video clip being rated
            rating: Rating value (1-10)
            user_id: Optional user identifier
            comments: Optional feedback comments
            tags: Optional list of tags
            
        Returns:
            Dict containing feedback ID and submission status
            
        Raises:
            ValueError: If rating is invalid or video clip not found
        """
        # Validate inputs
        validate_video_clip_id(video_clip_id)
        validate_rating(rating)
        
        try:
            with get_session() as session:
                # Verify video clip exists
                video_clip = session.query(VideoClip).filter_by(id=video_clip_id).first()
                if not video_clip:
                    raise ValueError(f"Video clip {video_clip_id} not found")
                
                # Create feedback entry
                feedback = FeedbackEntry(
                    video_clip_id=video_clip_id,
                    rating=rating,
                    feedback_type='quick_rating',
                    user_id=user_id,
                    comments=comments,
                    tags=tags,
                    metrics={'overall_rating': rating}
                )
                
                session.add(feedback)
                session.commit()
                
                self.logger.info(f"Rating submitted for clip {video_clip_id}: {rating}/10")
                
                return {
                    'feedback_id': feedback.id,
                    'status': 'success',
                    'message': 'Rating submitted successfully',
                    'rating': rating,
                    'video_clip_id': video_clip_id
                }
                
        except Exception as e:
            self.logger.error(f"Error submitting rating: {e}")
            raise
    
    def submit_bulk_ratings(
        self,
        ratings: list[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Submit multiple ratings at once.
        
        Args:
            ratings: List of rating dictionaries containing:
                - video_clip_id: str
                - rating: int (1-10)
                - user_id: Optional[str]
                - comments: Optional[str]
                - tags: Optional[list]
                
        Returns:
            Dict with submission results
        """
        results = {
            'total': len(ratings),
            'successful': 0,
            'failed': 0,
            'errors': []
        }
        
        for rating_data in ratings:
            try:
                self.submit_rating(**rating_data)
                results['successful'] += 1
            except Exception as e:
                results['failed'] += 1
                results['errors'].append({
                    'video_clip_id': rating_data.get('video_clip_id'),
                    'error': str(e)
                })
        
        self.logger.info(
            f"Bulk rating submission completed: "
            f"{results['successful']}/{results['total']} successful"
        )
        
        return results
    
    def get_average_rating(self, video_clip_id: str) -> Optional[float]:
        """Get the average rating for a video clip.
        
        Args:
            video_clip_id: ID of the video clip
            
        Returns:
            Average rating or None if no ratings exist
        """
        validate_video_clip_id(video_clip_id)
        
        try:
            with get_session() as session:
                ratings = session.query(FeedbackEntry.rating).filter(
                    FeedbackEntry.video_clip_id == video_clip_id,
                    FeedbackEntry.rating.isnot(None)
                ).all()
                
                if not ratings:
                    return None
                
                avg_rating = sum(r[0] for r in ratings) / len(ratings)
                return round(avg_rating, 2)
                
        except Exception as e:
            self.logger.error(f"Error calculating average rating: {e}")
            raise
    
    def get_rating_distribution(self, video_clip_id: str) -> Dict[int, int]:
        """Get the distribution of ratings for a video clip.
        
        Args:
            video_clip_id: ID of the video clip
            
        Returns:
            Dict mapping rating values to counts
        """
        validate_video_clip_id(video_clip_id)
        
        try:
            with get_session() as session:
                ratings = session.query(FeedbackEntry.rating).filter(
                    FeedbackEntry.video_clip_id == video_clip_id,
                    FeedbackEntry.rating.isnot(None)
                ).all()
                
                distribution = {i: 0 for i in range(1, 11)}
                for rating in ratings:
                    distribution[rating[0]] += 1
                
                return distribution
                
        except Exception as e:
            self.logger.error(f"Error getting rating distribution: {e}")
            raise