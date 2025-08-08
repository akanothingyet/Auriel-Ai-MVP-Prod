"""
Basic tests for feedback collection system.
"""

import pytest
from datetime import datetime
from uuid import uuid4

from backend.feedback.storage.database import get_database, get_session
from backend.feedback.storage.schema import VideoClip, Base
from backend.feedback.input.rating_interface import RatingInterface
from backend.feedback.input.multi_metric_forms import MultiMetricForms
from backend.feedback.processing.normalization import MetricNormalizer
from backend.feedback.analytics.outlier_detection import OutlierDetector


@pytest.fixture
def test_db():
    """Create test database."""
    # Use in-memory SQLite for tests
    db = get_database("sqlite:///:memory:")
    yield db
    db.close()


@pytest.fixture
def sample_video_clip(test_db):
    """Create a sample video clip."""
    with get_session() as session:
        clip = VideoClip(
            id=str(uuid4()),
            original_video_id=str(uuid4()),
            title="Test Video",
            duration=120.5,
            processing_params={"resolution": "1080p", "fps": 30}
        )
        session.add(clip)
        session.commit()
        return clip.id


class TestRatingInterface:
    """Test rating interface functionality."""
    
    def test_submit_rating(self, sample_video_clip):
        """Test submitting a rating."""
        rating_interface = RatingInterface()
        
        result = rating_interface.submit_rating(
            video_clip_id=sample_video_clip,
            rating=8,
            user_id="test_user",
            comments="Great video!",
            tags=["engaging", "viral"]
        )
        
        assert result['status'] == 'success'
        assert result['rating'] == 8
        assert 'feedback_id' in result
    
    def test_get_average_rating(self, sample_video_clip):
        """Test getting average rating."""
        rating_interface = RatingInterface()
        
        # Submit multiple ratings
        ratings = [7, 8, 9, 8, 10]
        for rating in ratings:
            rating_interface.submit_rating(
                video_clip_id=sample_video_clip,
                rating=rating
            )
        
        # Get average
        avg_rating = rating_interface.get_average_rating(sample_video_clip)
        assert avg_rating == 8.4
    
    def test_rating_distribution(self, sample_video_clip):
        """Test rating distribution."""
        rating_interface = RatingInterface()
        
        # Submit ratings
        ratings = [7, 8, 8, 9, 10, 10]
        for rating in ratings:
            rating_interface.submit_rating(
                video_clip_id=sample_video_clip,
                rating=rating
            )
        
        # Get distribution
        distribution = rating_interface.get_rating_distribution(sample_video_clip)
        assert distribution[7] == 1
        assert distribution[8] == 2
        assert distribution[9] == 1
        assert distribution[10] == 2


class TestMultiMetricForms:
    """Test multi-metric forms functionality."""
    
    def test_submit_engagement_metrics(self, sample_video_clip):
        """Test submitting engagement metrics."""
        forms = MultiMetricForms()
        
        metrics = {
            'virality_potential': 8,
            'audience_engagement': 7,
            'shareability': 9,
            'hook_strength': 8,
            'retention_score': 75
        }
        
        result = forms.submit_multi_metric_feedback(
            video_clip_id=sample_video_clip,
            template_name='engagement',
            metrics=metrics,
            user_id="test_user"
        )
        
        assert result['status'] == 'success'
        assert result['template'] == 'engagement'
        assert 'overall_score' in result
    
    def test_custom_template(self):
        """Test creating custom template."""
        forms = MultiMetricForms()
        
        custom_metrics = [
            {
                'name': 'custom_score',
                'type': 'rating',
                'min_value': 0,
                'max_value': 100,
                'required': True,
                'description': 'Custom metric'
            }
        ]
        
        template = forms.create_custom_template(
            name='custom_test',
            metrics=custom_metrics
        )
        
        assert template.name == 'custom_test'
        assert len(template.metrics) == 1
        
        # Verify template is registered
        assert 'custom_test' in forms.list_templates()


class TestMetricNormalization:
    """Test metric normalization."""
    
    def test_min_max_normalization(self):
        """Test min-max normalization."""
        normalizer = MetricNormalizer(method='min_max')
        
        # Test with default statistics
        normalized = normalizer.normalize_metric(
            value=5000,
            metric_type='views',
            platform='youtube',
            use_historical=False
        )
        
        assert 0 <= normalized <= 1
    
    def test_percentile_normalization(self):
        """Test percentile normalization."""
        normalizer = MetricNormalizer(method='percentile')
        
        # Test with default statistics
        normalized = normalizer.normalize_metric(
            value=1000,
            metric_type='likes',
            platform='tiktok',
            use_historical=False
        )
        
        assert 0 <= normalized <= 1
    
    def test_batch_normalization(self):
        """Test batch normalization."""
        normalizer = MetricNormalizer()
        
        metrics = [
            (1000, 'views', 'youtube'),
            (50, 'likes', 'youtube'),
            (10000, 'views', 'tiktok'),
            (500, 'likes', 'tiktok')
        ]
        
        normalized_values = normalizer.normalize_batch(
            metrics,
            use_historical=False
        )
        
        assert len(normalized_values) == 4
        assert all(0 <= v <= 1 for v in normalized_values)


class TestOutlierDetection:
    """Test outlier detection."""
    
    def test_iqr_outlier_detection(self):
        """Test IQR outlier detection."""
        detector = OutlierDetector(method='iqr', threshold=1.5)
        
        # Create data with outliers
        values = [10, 12, 11, 13, 12, 11, 10, 100, 1]  # 100 and 1 are outliers
        
        outliers = detector.detect_outliers(values)
        
        assert len(outliers) == len(values)
        assert outliers[7] == True  # 100 is outlier
        assert outliers[8] == True  # 1 is outlier
    
    def test_zscore_outlier_detection(self):
        """Test z-score outlier detection."""
        detector = OutlierDetector(method='zscore', threshold=2)
        
        # Create normal data with one extreme outlier
        import numpy as np
        np.random.seed(42)
        values = list(np.random.normal(50, 10, 100))
        values.append(200)  # Add extreme outlier
        
        outliers = detector.detect_outliers(values)
        
        assert outliers[-1] == True  # Last value should be outlier


class TestValidation:
    """Test validation functions."""
    
    def test_rating_validation(self):
        """Test rating validation."""
        from backend.feedback.core.validation import validate_rating
        
        # Valid ratings
        validate_rating(5)
        validate_rating(1)
        validate_rating(10)
        
        # Invalid ratings
        with pytest.raises(ValueError):
            validate_rating(0)
        
        with pytest.raises(ValueError):
            validate_rating(11)
        
        with pytest.raises(ValueError):
            validate_rating(5.5)  # Must be integer
    
    def test_platform_validation(self):
        """Test platform validation."""
        from backend.feedback.core.validation import validate_platform
        
        # Valid platforms
        validate_platform('youtube')
        validate_platform('tiktok')
        validate_platform('instagram')
        
        # Invalid platform
        with pytest.raises(ValueError):
            validate_platform('invalid_platform')
    
    def test_metrics_dict_validation(self):
        """Test metrics dictionary validation."""
        from backend.feedback.core.validation import validate_metrics_dict
        
        # Valid metrics
        validate_metrics_dict({'views': 1000, 'likes': 50})
        
        # Invalid metrics
        with pytest.raises(ValueError):
            validate_metrics_dict({'views': -100})  # Negative value
        
        with pytest.raises(ValueError):
            validate_metrics_dict({'views': 'many'})  # Non-numeric value


if __name__ == '__main__':
    pytest.main([__file__, '-v'])