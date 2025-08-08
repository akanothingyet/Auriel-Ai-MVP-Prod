# Feedback Collection System

A comprehensive feedback collection and analysis system for Auriel AI that enables continuous learning and improvement of viral prediction models.

## Overview

The Feedback Collection System is designed to:
- Collect performance metrics from multiple platforms
- Gather user ratings and multi-metric feedback
- Process and normalize data in real-time
- Detect trends and outliers
- Trigger automated learning cycles
- Integrate with the ML learning system

## Architecture

```
feedback/
├── api/              # API endpoints and webhooks
├── analytics/        # Trend analysis and pattern detection
├── core/            # Validation and security
├── input/           # Data collection interfaces
├── integration/     # ML system integration
├── processing/      # Data processing and normalization
├── storage/         # Database schema and access
└── triggers/        # Learning trigger system
```

## Key Features

### 1. Multiple Input Channels

#### Quick Rating System
Simple 1-10 scale ratings for rapid feedback:
```python
from feedback import RatingInterface

rating = RatingInterface()
result = rating.submit_rating(
    video_clip_id="uuid",
    rating=8,
    user_id="user123",
    comments="Great content!"
)
```

#### Multi-Metric Forms
Customizable forms for detailed feedback:
```python
from feedback import MultiMetricForms

forms = MultiMetricForms()
result = forms.submit_multi_metric_feedback(
    video_clip_id="uuid",
    template_name="engagement",
    metrics={
        "virality_potential": 9,
        "audience_engagement": 8,
        "shareability": 10
    }
)
```

#### Bulk Import
Import historical data from CSV/JSON:
```python
from feedback.input import CSVImporter

importer = CSVImporter()
results = importer.import_csv(
    file_path="performance_data.csv",
    platform="youtube"
)
```

#### API Webhooks
Receive data from external services:
```python
from feedback.api import WebhookManager

webhooks = WebhookManager()
webhooks.register_webhook(
    endpoint="youtube_analytics",
    provider=WebhookProvider.ZAPIER,
    secret="webhook_secret"
)
```

### 2. Data Processing

#### Platform Metric Mapping
Standardize metrics across platforms:
```python
from feedback.processing import PlatformMetricMapper

mapper = PlatformMetricMapper()
standard_metric, value, weight = mapper.map_metric(
    platform="youtube",
    platform_metric="watch_time",
    value=3600
)
```

#### Data Normalization
Normalize metrics to 0-1 scale:
```python
from feedback.processing import MetricNormalizer

normalizer = MetricNormalizer(method='percentile')
normalized = normalizer.normalize_metric(
    value=10000,
    metric_type='views',
    platform='tiktok'
)
```

#### Real-time Processing
Process feedback asynchronously:
```python
from feedback.processing import AsyncFeedbackProcessor

processor = AsyncFeedbackProcessor()
await processor.start()
await processor.process_metric({
    'video_clip_id': 'uuid',
    'platform': 'instagram',
    'metric_type': 'likes',
    'value': 5000
})
```

### 3. Analytics

#### Trend Analysis
Identify trending metrics:
```python
from feedback.analytics import TrendAnalyzer

analyzer = TrendAnalyzer()
trends = analyzer.identify_trending_metrics(
    platform='tiktok',
    time_window_days=30,
    trend_threshold=0.6
)
```

#### Outlier Detection
Detect anomalous performance:
```python
from feedback.analytics import OutlierDetector

detector = OutlierDetector(method='iqr')
analysis = detector.analyze_metric_outliers(
    platform='youtube',
    metric_type='views',
    time_window_days=7
)
```

#### Pattern Correlation
Find success patterns:
```python
from feedback.analytics import PatternCorrelator

correlator = PatternCorrelator()
patterns = correlator.find_success_patterns(
    success_metric='views',
    success_threshold_percentile=80
)
```

### 4. Learning Triggers

#### Threshold Triggers
Trigger learning when metrics cross thresholds:
```python
from feedback.triggers import LearningTriggerManager, TriggerType

triggers = LearningTriggerManager()
triggers.register_trigger(
    trigger_type=TriggerType.THRESHOLD,
    name="low_engagement",
    configuration={
        'metric_type': 'engagement_rate',
        'threshold_value': 0.05,
        'comparison': 'below'
    }
)
```

#### Scheduled Triggers
Regular learning cycles:
```python
triggers.register_trigger(
    trigger_type=TriggerType.SCHEDULED,
    name="daily_learning",
    configuration={
        'schedule_type': 'daily',
        'hour': 2  # 2 AM UTC
    }
)
```

### 5. ML Integration

#### Learning Integration
Connect feedback to ML system:
```python
from feedback.integration import FeedbackLearningIntegration

integration = FeedbackLearningIntegration()
results = integration.trigger_learning_cycle(
    trigger_reason="Performance degradation detected",
    force_retrain=True
)
```

## API Endpoints

### Rating Endpoints
- `POST /api/feedback/ratings/submit` - Submit rating
- `GET /api/feedback/ratings/{video_clip_id}/average` - Get average rating

### Performance Metrics
- `POST /api/feedback/performance/import` - Bulk import metrics
- `POST /api/feedback/performance/manual` - Add single metric
- `GET /api/feedback/performance/{video_clip_id}` - Get video metrics

### Analytics
- `GET /api/feedback/analytics/trends` - Analyze trends
- `GET /api/feedback/analytics/outliers/{platform}/{metric_type}` - Detect outliers

### Learning
- `POST /api/feedback/triggers/manual` - Manually trigger learning
- `GET /api/feedback/insights/learning` - Get learning insights

## Database Schema

### Core Tables
- `video_clips` - Video clip information
- `performance_metrics` - Platform performance data
- `feedback_entries` - User ratings and feedback
- `platform_mappings` - Metric standardization
- `learning_triggers` - Trigger configurations
- `trigger_events` - Trigger history
- `aggregated_metrics` - Pre-computed aggregations

## Security Features

### Input Validation
- SQL injection prevention
- XSS protection
- Input length limits
- Type validation

### Rate Limiting
```python
from feedback.core.security import RateLimiter

limiter = RateLimiter(
    max_requests=100,
    time_window=60  # seconds
)
```

### Webhook Security
- HMAC signature verification
- Secret management
- Payload validation

## Configuration

### Environment Variables
```bash
FEEDBACK_DB_URL=postgresql://user:pass@localhost/feedback
FEEDBACK_REDIS_URL=redis://localhost:6379
FEEDBACK_LOG_LEVEL=INFO
```

### Default Platform Mappings
The system includes default mappings for:
- YouTube
- TikTok
- Instagram
- Twitter
- Facebook

Custom mappings can be added:
```python
mapper.add_custom_mapping(
    platform='custom_platform',
    platform_metric='custom_views',
    standard_metric='views',
    conversion_factor=1.0,
    weight=0.8
)
```

## Performance Considerations

### Batch Processing
- Default batch size: 100 records
- Configurable timeout: 5 seconds
- Parallel processing with thread pool

### Caching
- Metric statistics cached for 1 hour
- Aggregated data cached for 24 hours
- Pattern database indexed for fast retrieval

### Database Optimization
- Indexed columns for common queries
- Aggregated metrics table for reporting
- Efficient bulk insert operations

## Testing

Run tests:
```bash
pytest tests/test_feedback_system.py -v
```

## Success Criteria

The system achieves:
- ✅ Multiple feedback channels
- ✅ Real-time processing
- ✅ Accurate data collection
- ✅ Automated learning triggers

## Future Enhancements

1. **Machine Learning**
   - Deep learning for pattern recognition
   - Predictive analytics
   - Automated feature engineering

2. **Scalability**
   - Message queue integration
   - Distributed processing
   - Cloud storage support

3. **Visualization**
   - Real-time dashboards
   - Trend visualization
   - Pattern exploration UI