# Feedback API Endpoints

Complete documentation for feedback and performance tracking endpoints in the Auriel AI system.

## Overview

The Feedback API enables performance tracking, rating collection, and learning system improvements. It processes user feedback, platform metrics, and performance data to continuously improve AI recommendations.

## Base URL

```
https://api.auriel.ai/api/feedback
```

## Authentication

All endpoints require Bearer token authentication:

```http
Authorization: Bearer YOUR_API_TOKEN
```

## Endpoints

### 1. Submit Quick Rating

**Endpoint:** `POST /ratings/submit`

**Description:** Submit a simple 1-10 rating for a video clip to help improve AI recommendations.

**Request:**
```http
POST /api/feedback/ratings/submit
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "rating": 8,
  "user_id": "user123",
  "comments": "Great hook but needs better ending",
  "tags": ["engaging", "needs_work"]
}
```

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_clip_id | UUID | Yes | ID of the clip being rated |
| rating | Integer | Yes | Rating from 1-10 |
| user_id | String | No | User identifier for tracking |
| comments | String | No | Optional feedback comments |
| tags | Array[String] | No | Optional tags for categorization |

**Response:**
```json
{
  "success": true,
  "rating_id": "rating_789xyz",
  "message": "Rating submitted successfully"
}
```

**Example cURL:**
```bash
curl -X POST https://api.auriel.ai/api/feedback/ratings/submit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
    "rating": 8,
    "user_id": "user123",
    "comments": "Great hook but needs better ending",
    "tags": ["engaging", "needs_work"]
  }'
```

### 2. Get Average Rating

**Endpoint:** `GET /ratings/{video_clip_id}/average`

**Description:** Get average rating and distribution for a specific video clip.

**Request:**
```http
GET /api/feedback/ratings/550e8400-e29b-41d4-a716-446655440000/average
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "average_rating": 7.8,
  "total_ratings": 156,
  "rating_distribution": {
    "1": 2,
    "2": 1,
    "3": 5,
    "4": 8,
    "5": 12,
    "6": 18,
    "7": 24,
    "8": 35,
    "9": 28,
    "10": 23
  },
  "confidence_level": 0.92,
  "last_updated": "2024-01-27T10:30:00Z"
}
```

### 3. Submit Multi-Metric Feedback

**Endpoint:** `POST /metrics/submit`

**Description:** Submit detailed multi-metric feedback using predefined templates for comprehensive analysis.

**Request:**
```http
POST /api/feedback/metrics/submit
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "template_name": "viral_potential_v2",
  "metrics": {
    "hook_strength": 9.2,
    "pacing": 7.8,
    "visual_appeal": 8.5,
    "audio_quality": 6.9,
    "engagement_prediction": 8.1
  },
  "user_id": "reviewer_456",
  "comments": "Strong opening but audio could be clearer",
  "tags": ["high_potential", "audio_issues"],
  "custom_fields": {
    "reviewer_expertise": "professional",
    "platform_familiarity": "expert"
  }
}
```

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_clip_id | UUID | Yes | ID of the clip being evaluated |
| template_name | String | Yes | Feedback template to use |
| metrics | Object | Yes | Key-value pairs of metric scores |
| user_id | String | No | User identifier |
| comments | String | No | Additional feedback |
| tags | Array[String] | No | Categorization tags |
| custom_fields | Object | No | Additional metadata |

**Response:**
```json
{
  "success": true,
  "submission_id": "multi_metric_abc123",
  "template_name": "viral_potential_v2",
  "processed_metrics": {
    "hook_strength": 9.2,
    "pacing": 7.8,
    "visual_appeal": 8.5,
    "audio_quality": 6.9,
    "engagement_prediction": 8.1,
    "weighted_score": 8.3
  },
  "impact_on_learning": "high",
  "next_recommendations": [
    "Consider audio enhancement suggestions",
    "Hook strength indicates high viral potential"
  ]
}
```

### 4. Get Feedback Templates

**Endpoint:** `GET /metrics/templates`

**Description:** Get available feedback templates and their metric definitions.

**Request:**
```http
GET /api/feedback/metrics/templates
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "templates": [
    {
      "name": "viral_potential_v2",
      "description": "Comprehensive viral potential assessment",
      "version": "2.1",
      "metrics": {
        "hook_strength": {
          "type": "float",
          "range": [0, 10],
          "description": "Strength of opening hook (0-3s)",
          "weight": 0.25
        },
        "pacing": {
          "type": "float", 
          "range": [0, 10],
          "description": "Overall pacing and rhythm",
          "weight": 0.20
        },
        "visual_appeal": {
          "type": "float",
          "range": [0, 10], 
          "description": "Visual quality and composition",
          "weight": 0.20
        },
        "audio_quality": {
          "type": "float",
          "range": [0, 10],
          "description": "Audio clarity and engagement",
          "weight": 0.15
        },
        "engagement_prediction": {
          "type": "float",
          "range": [0, 10],
          "description": "Predicted audience engagement",
          "weight": 0.20
        }
      },
      "total_weight": 1.0,
      "use_cases": ["tiktok", "instagram_reels", "youtube_shorts"]
    }
  ]
}
```

### 5. Bulk Import Performance Data

**Endpoint:** `POST /performance/import`

**Description:** Import performance metrics from external platforms in bulk.

**Request:**
```http
POST /api/feedback/performance/import
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "data": [
    {
      "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
      "platform": "tiktok",
      "metrics": {
        "views": 125000,
        "likes": 8900,
        "shares": 1200,
        "comments": 340,
        "completion_rate": 0.78,
        "engagement_rate": 0.082
      },
      "recorded_at": "2024-01-27T08:00:00Z"
    },
    {
      "video_clip_id": "550e8400-e29b-41d4-a716-446655440001",
      "platform": "instagram",
      "metrics": {
        "views": 89000,
        "likes": 6700,
        "saves": 890,
        "shares": 450,
        "reach": 76000,
        "impressions": 112000
      },
      "recorded_at": "2024-01-27T08:00:00Z"
    }
  ],
  "job_type": "platform_sync",
  "validate_clips": true
}
```

**Response:**
```json
{
  "success": true,
  "job_id": "import_job_xyz789",
  "total_items": 2,
  "estimated_processing_time": "2-5 minutes",
  "validation_summary": {
    "valid_clips": 2,
    "invalid_clips": 0,
    "warnings": []
  }
}
```

### 6. Get Import Job Status

**Endpoint:** `GET /performance/import/{job_id}`

**Description:** Check the status of a bulk import job.

**Request:**
```http
GET /api/feedback/performance/import/import_job_xyz789
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "job_id": "import_job_xyz789",
  "status": "completed",
  "progress": 100,
  "processed_items": 2,
  "failed_items": 0,
  "started_at": "2024-01-27T10:00:00Z",
  "completed_at": "2024-01-27T10:03:00Z",
  "summary": {
    "successful_imports": 2,
    "duplicate_entries": 0,
    "validation_errors": 0,
    "learning_triggers_activated": 1
  },
  "errors": []
}
```

### 7. Manual Performance Entry

**Endpoint:** `POST /performance/manual`

**Description:** Manually enter a single performance metric.

**Request:**
```http
POST /api/feedback/performance/manual
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "platform": "tiktok",
  "metric_type": "views",
  "value": 150000,
  "recorded_at": "2024-01-27T12:00:00Z",
  "normalize": true
}
```

**Response:**
```json
{
  "success": true,
  "metric_id": "manual_metric_123",
  "normalized_value": 150000,
  "impact_score": 0.15,
  "learning_triggered": true
}
```

### 8. Get Performance Data

**Endpoint:** `GET /performance/{video_clip_id}`

**Description:** Get comprehensive performance data for a video clip.

**Request:**
```http
GET /api/feedback/performance/550e8400-e29b-41d4-a716-446655440000?platforms=tiktok,instagram&time_range=7d
Authorization: Bearer YOUR_TOKEN
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| platforms | String | Comma-separated list of platforms |
| time_range | String | Time range: 1d, 7d, 30d, 90d |
| metrics | String | Specific metrics to include |

**Response:**
```json
{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "performance_summary": {
    "total_views": 234000,
    "total_engagement": 19890,
    "average_engagement_rate": 0.085,
    "viral_coefficient": 1.23,
    "performance_score": 8.4
  },
  "platform_breakdown": {
    "tiktok": {
      "views": 150000,
      "likes": 12000,
      "shares": 1800,
      "comments": 560,
      "completion_rate": 0.82,
      "engagement_rate": 0.095
    },
    "instagram": {
      "views": 84000,
      "likes": 6890,
      "saves": 1230,
      "shares": 410,
      "reach": 72000,
      "engagement_rate": 0.072
    }
  },
  "time_series": [
    {
      "date": "2024-01-27",
      "views": 45000,
      "engagement": 3800
    }
  ],
  "insights": [
    "Performance 23% above average for this content type",
    "Strong engagement on TikTok suggests good mobile optimization",
    "Instagram performance indicates broad appeal"
  ]
}
```

### 9. Register Webhook

**Endpoint:** `POST /webhooks/register`

**Description:** Register a webhook endpoint to receive real-time performance updates.

**Request:**
```http
POST /api/feedback/webhooks/register
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "endpoint": "https://your-app.com/webhooks/auriel-feedback",
  "provider": "custom",
  "secret": "your-webhook-secret",
  "events": ["performance_update", "rating_submitted", "learning_triggered"]
}
```

**Response:**
```json
{
  "webhook_id": "webhook_abc123",
  "status": "active",
  "verification_token": "verify_token_xyz",
  "created_at": "2024-01-27T10:30:00Z"
}
```

### 10. Get Webhooks

**Endpoint:** `GET /webhooks`

**Description:** List all registered webhooks for your account.

**Request:**
```http
GET /api/feedback/webhooks
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "webhooks": [
    {
      "webhook_id": "webhook_abc123",
      "endpoint": "https://your-app.com/webhooks/auriel-feedback",
      "provider": "custom",
      "status": "active",
      "events": ["performance_update", "rating_submitted"],
      "last_triggered": "2024-01-27T09:15:00Z",
      "success_rate": 0.98
    }
  ],
  "total_count": 1
}
```

### 11. Get Performance Trends

**Endpoint:** `GET /trends/{video_clip_id}`

**Description:** Analyze performance trends for a video clip across platforms.

**Request:**
```http
GET /api/feedback/trends/550e8400-e29b-41d4-a716-446655440000?time_range=week&platforms=tiktok,instagram
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
  "time_range": "week",
  "trends": {
    "views": {
      "current": 125000,
      "previous": 95000,
      "change_percentage": 31.6,
      "trend": "increasing",
      "momentum": "accelerating"
    },
    "engagement_rate": {
      "current": 0.082,
      "previous": 0.071,
      "change_percentage": 15.5,
      "trend": "increasing",
      "momentum": "steady"
    },
    "viral_velocity": {
      "current": 1.23,
      "peak": 1.89,
      "trend": "declining",
      "stage": "mature"
    }
  },
  "platform_trends": {
    "tiktok": {
      "primary_trend": "increasing",
      "growth_rate": 0.45,
      "peak_hours": ["19:00", "21:00"]
    },
    "instagram": {
      "primary_trend": "steady",
      "growth_rate": 0.12,
      "peak_hours": ["20:00", "22:00"]
    }
  },
  "insights": [
    "Strong performance on TikTok after adding trending audio",
    "Instagram Reels showing steady growth",
    "Peak engagement times: 7-9 PM EST",
    "Viral momentum suggests continued growth potential"
  ],
  "anomalies": [],
  "predictions": {
    "7_day_forecast": {
      "views": 185000,
      "confidence": 0.78
    },
    "growth_potential": "high",
    "recommended_actions": [
      "Consider cross-posting to YouTube Shorts",
      "Engage with comments during peak hours"
    ]
  }
}
```

### 12. Get Outlier Analysis

**Endpoint:** `GET /analytics/outliers/{platform}/{metric_type}`

**Description:** Get clips with exceptional performance (positive or negative outliers).

**Request:**
```http
GET /api/feedback/analytics/outliers/tiktok/engagement_rate?type=positive&limit=10
Authorization: Bearer YOUR_TOKEN
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| type | String | "positive", "negative", or "all" |
| limit | Integer | Number of results (1-100) |
| time_range | String | Analysis time range |

**Response:**
```json
{
  "platform": "tiktok",
  "metric_type": "engagement_rate",
  "outlier_type": "positive",
  "analysis_period": "30d",
  "outliers": [
    {
      "video_clip_id": "550e8400-e29b-41d4-a716-446655440000",
      "metric_value": 0.156,
      "percentile": 99.2,
      "standard_deviations": 3.2,
      "significance": "extremely_high",
      "contributing_factors": [
        "Perfect timing with trending sound",
        "High hook strength (9.1/10)",
        "Optimal posting time"
      ],
      "clip_metadata": {
        "duration": 15,
        "platform_fit_score": 0.98,
        "content_type": "entertainment"
      }
    }
  ],
  "analysis_metadata": {
    "total_clips_analyzed": 1247,
    "baseline_median": 0.067,
    "baseline_std": 0.028,
    "outlier_threshold": 0.123
  },
  "insights": [
    "Top 1% clips show 2.3x higher engagement than median",
    "Strong correlation between hook strength and outlier performance", 
    "Trending audio usage increases outlier probability by 340%"
  ]
}
```

### 13. Trigger Manual Learning Update

**Endpoint:** `POST /triggers/manual`

**Description:** Manually trigger a learning system update with new feedback data.

**Request:**
```http
POST /api/feedback/triggers/manual
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
  "reason": "Significant performance data update from TikTok integration",
  "user_id": "admin_user",
  "force_retrain": false,
  "priority": "high",
  "affected_systems": ["clip_selector", "viral_predictor"]
}
```

**Response:**
```json
{
  "trigger_id": "trigger_abc123",
  "status": "initiated",
  "estimated_completion": "2024-01-27T11:30:00Z",
  "affected_systems": ["clip_selector", "viral_predictor"],
  "learning_queue_position": 2
}
```

### 14. Get Learning Trigger History

**Endpoint:** `GET /triggers/history`

**Description:** Get history of learning system triggers and their outcomes.

**Request:**
```http
GET /api/feedback/triggers/history?limit=20&status=completed
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "triggers": [
    {
      "trigger_id": "trigger_abc123",
      "reason": "Significant performance data update from TikTok integration",
      "timestamp": "2024-01-27T10:00:00Z",
      "status": "completed",
      "duration_minutes": 18,
      "improvements_detected": [
        "Clip selection accuracy improved by 3.2%",
        "Viral prediction confidence increased by 1.8%"
      ],
      "data_points_processed": 15047
    }
  ],
  "pagination": {
    "total": 156,
    "page": 1,
    "per_page": 20
  }
}
```

### 15. Get Learning Insights

**Endpoint:** `GET /insights/learning`

**Description:** Get insights from the learning system about performance patterns and improvements.

**Request:**
```http
GET /api/feedback/insights/learning
Authorization: Bearer YOUR_TOKEN
```

**Response:**
```json
{
  "insights": {
    "performance_patterns": [
      "Clips with strong hooks (>8/10) have 2.1x higher engagement",
      "Mobile-first content shows 45% better performance on TikTok",
      "Emotional peaks between 3-7 seconds drive 89% more shares"
    ],
    "learning_improvements": [
      "Viral prediction accuracy increased to 89.2% (+2.1% this month)",
      "Hook detection improved by 15% with recent feedback",
      "Platform optimization now considers 47 new engagement factors"
    ],
    "recommendation_updates": [
      "Updated TikTok optimization for trending audio patterns",
      "Enhanced Instagram Reels pacing recommendations",
      "Improved YouTube Shorts thumbnail suggestions"
    ]
  },
  "model_metrics": {
    "clip_selection_accuracy": 0.912,
    "viral_prediction_confidence": 0.847,
    "platform_optimization_effectiveness": 0.923,
    "user_satisfaction_score": 8.6
  },
  "data_health": {
    "total_feedback_points": 47532,
    "recent_data_quality": 0.94,
    "learning_velocity": "optimal",
    "next_major_update": "2024-02-15T00:00:00Z"
  },
  "recommendations": [
    "Continue submitting detailed multi-metric feedback",
    "Consider A/B testing recommended optimizations",
    "Monitor performance during upcoming algorithm updates"
  ]
}
```

## WebSocket Events

Subscribe to real-time feedback and performance updates:

```javascript
const ws = new WebSocket('wss://api.auriel.ai/feedback/ws');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  switch(data.type) {
    case 'performance_update':
      console.log('New performance data:', data.metrics);
      break;
      
    case 'learning_triggered':
      console.log('Learning system update triggered:', data.trigger_id);
      break;
      
    case 'viral_alert':
      console.log('Viral performance detected:', data.clip_id, data.metrics);
      break;
      
    case 'feedback_processed':
      console.log('Feedback integrated into learning system:', data.impact);
      break;
  }
};
```

## Error Codes

| Code | Description |
|------|-------------|
| `INVALID_CLIP_ID` | Video clip ID not found |
| `INVALID_RATING` | Rating must be between 1-10 |
| `TEMPLATE_NOT_FOUND` | Feedback template does not exist |
| `METRICS_VALIDATION_FAILED` | Metric values don't match template |
| `IMPORT_JOB_FAILED` | Bulk import processing failed |
| `WEBHOOK_REGISTRATION_FAILED` | Unable to register webhook endpoint |
| `INSUFFICIENT_DATA` | Not enough data for trend analysis |

## Rate Limits

- **Rating submissions:** 100 per hour per user
- **Performance imports:** 10 jobs per hour
- **Trend analysis:** 50 requests per hour
- **Learning triggers:** 5 per hour

## Best Practices

1. **Use structured feedback templates** for consistent data collection
2. **Submit performance data regularly** to maintain learning velocity
3. **Tag feedback appropriately** for better categorization
4. **Monitor learning trigger outcomes** to understand system improvements
5. **Set up webhooks** for real-time performance alerts
6. **Analyze outliers** to understand exceptional performance patterns

## Code Examples

### Python Feedback Client
```python
import requests
from datetime import datetime

class AurielFeedbackClient:
    def __init__(self, api_token):
        self.api_token = api_token
        self.base_url = "https://api.auriel.ai/api/feedback"
        
    def submit_rating(self, clip_id, rating, comments=None):
        """Submit a quick rating for a clip"""
        data = {
            "video_clip_id": clip_id,
            "rating": rating,
            "comments": comments,
            "user_id": "python_client"
        }
        
        response = requests.post(
            f"{self.base_url}/ratings/submit",
            json=data,
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()
    
    def submit_multi_metrics(self, clip_id, metrics, template="viral_potential_v2"):
        """Submit detailed multi-metric feedback"""
        data = {
            "video_clip_id": clip_id,
            "template_name": template,
            "metrics": metrics,
            "user_id": "python_client"
        }
        
        response = requests.post(
            f"{self.base_url}/metrics/submit",
            json=data,
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()
    
    def get_performance_trends(self, clip_id, time_range="7d"):
        """Get performance trends for a clip"""
        response = requests.get(
            f"{self.base_url}/trends/{clip_id}",
            params={"time_range": time_range},
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()
    
    def bulk_import_performance(self, performance_data):
        """Import performance data in bulk"""
        data = {
            "data": performance_data,
            "job_type": "api_import",
            "validate_clips": True
        }
        
        response = requests.post(
            f"{self.base_url}/performance/import",
            json=data,
            headers={"Authorization": f"Bearer {self.api_token}"}
        )
        return response.json()

# Example usage
client = AurielFeedbackClient("your-api-token")

# Submit a rating
rating_result = client.submit_rating(
    clip_id="550e8400-e29b-41d4-a716-446655440000",
    rating=9,
    comments="Excellent hook and pacing!"
)

# Submit detailed metrics
metrics_result = client.submit_multi_metrics(
    clip_id="550e8400-e29b-41d4-a716-446655440000",
    metrics={
        "hook_strength": 9.2,
        "pacing": 8.7,
        "visual_appeal": 8.9,
        "audio_quality": 7.8,
        "engagement_prediction": 8.8
    }
)

# Get performance trends
trends = client.get_performance_trends(
    clip_id="550e8400-e29b-41d4-a716-446655440000",
    time_range="30d"
)

print(f"Viral velocity: {trends['trends']['viral_velocity']['current']}")
```

### JavaScript Real-time Feedback
```javascript
class AurielFeedbackTracker {
  constructor(apiToken) {
    this.apiToken = apiToken;
    this.baseUrl = 'https://api.auriel.ai/api/feedback';
    this.ws = null;
  }

  async submitRating(clipId, rating, comments = null) {
    const response = await fetch(`${this.baseUrl}/ratings/submit`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${this.apiToken}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        video_clip_id: clipId,
        rating: rating,
        comments: comments,
        user_id: 'js_client'
      })
    });
    return response.json();
  }

  async getPerformanceTrends(clipId, timeRange = '7d') {
    const response = await fetch(
      `${this.baseUrl}/trends/${clipId}?time_range=${timeRange}`,
      {
        headers: {
          'Authorization': `Bearer ${this.apiToken}`
        }
      }
    );
    return response.json();
  }

  connectWebSocket() {
    this.ws = new WebSocket('wss://api.auriel.ai/feedback/ws');
    
    this.ws.onopen = () => {
      console.log('Connected to Auriel Feedback WebSocket');
      this.ws.send(JSON.stringify({
        type: 'authenticate',
        token: this.apiToken
      }));
    };

    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleWebSocketMessage(data);
    };

    return this.ws;
  }

  handleWebSocketMessage(data) {
    switch(data.type) {
      case 'performance_update':
        this.onPerformanceUpdate(data);
        break;
      case 'viral_alert':
        this.onViralAlert(data);
        break;
      case 'learning_triggered':
        this.onLearningTriggered(data);
        break;
    }
  }

  onPerformanceUpdate(data) {
    console.log(`Performance update for ${data.clip_id}:`, data.metrics);
    // Update your UI here
  }

  onViralAlert(data) {
    console.log(`🚀 Viral alert! Clip ${data.clip_id} is trending!`);
    // Show notification or update dashboard
  }

  onLearningTriggered(data) {
    console.log(`🧠 Learning system updated: ${data.trigger_id}`);
    // Log learning system improvements
  }
}

// Usage example
const feedbackTracker = new AurielFeedbackTracker('your-api-token');

// Connect to real-time updates
feedbackTracker.connectWebSocket();

// Submit feedback
feedbackTracker.submitRating(
  '550e8400-e29b-41d4-a716-446655440000',
  9,
  'Amazing viral potential!'
);

// Get trends
feedbackTracker.getPerformanceTrends(
  '550e8400-e29b-41d4-a716-446655440000',
  '30d'
).then(trends => {
  console.log('Current viral velocity:', trends.trends.viral_velocity.current);
});
```

## Support

For additional help with feedback endpoints:

- **Documentation:** [https://docs.auriel.ai/feedback-api](https://docs.auriel.ai/feedback-api)
- **Feedback Templates:** [https://docs.auriel.ai/feedback-templates](https://docs.auriel.ai/feedback-templates)
- **Learning System:** [https://docs.auriel.ai/learning-system](https://docs.auriel.ai/learning-system)
- **Support Email:** [feedback-api@auriel.ai](mailto:feedback-api@auriel.ai)
- **Discord Community:** [https://discord.gg/auriel-ai](https://discord.gg/auriel-ai)