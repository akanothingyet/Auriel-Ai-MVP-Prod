# Clip Selection API Endpoints

## Overview

The Clip Selection API provides intelligent, AI-powered identification of viral-worthy video segments. These endpoints allow you to analyze videos and extract the most engaging clips optimized for various social media platforms.

## Endpoints

### Analyze Video for Clips

Analyze a video and select the best viral-worthy clips.

```
POST /api/v1/clips/analyze
```

#### Description

This endpoint performs intelligent clip selection using advanced AI algorithms to identify segments with the highest viral potential. The system analyzes multiple factors including visual engagement, emotional peaks, story arcs, and platform-specific patterns.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)
- `Content-Type: multipart/form-data` (required)

**Body Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| video_file | file | Yes | Video file to analyze (max 2GB) |
| target_platform | string | No | Platform to optimize for: `tiktok`, `youtube_shorts`, `instagram_reels`, `youtube`, `twitter` |
| target_duration | float | No | Desired clip duration in seconds |
| max_clips | integer | No | Maximum number of clips to return (default: 5, max: 20) |

#### Response

**Success Response (200 OK):**
```json
{
  "success": true,
  "message": "Successfully analyzed video and selected 5 clips",
  "data": {
    "clips": [
      {
        "start_time": 15.3,
        "end_time": 30.8,
        "duration": 15.5,
        "score": 0.92,
        "confidence": 0.88,
        "suggestions": [
          "Strong emotional peak at 0:18",
          "Perfect hook in first 3 seconds",
          "Consider adding captions for accessibility"
        ],
        "metadata": {
          "platform": "tiktok",
          "strategy": "emotion_peak_detection"
        }
      },
      {
        "start_time": 45.2,
        "end_time": 60.7,
        "duration": 15.5,
        "score": 0.87,
        "confidence": 0.85,
        "suggestions": [
          "Story arc completes perfectly",
          "Add trending audio for TikTok",
          "Crop to vertical format"
        ],
        "metadata": {
          "platform": "tiktok",
          "strategy": "story_arc_detection"
        }
      }
    ],
    "analysis_summary": {
      "total_segments_analyzed": 24,
      "selection_method": "multi_factor_scoring",
      "factors_considered": [
        "emotional_peaks",
        "visual_engagement",
        "story_coherence",
        "hook_strength",
        "platform_patterns"
      ]
    },
    "confidence_score": 0.89,
    "processing_time": 42.7
  }
}
```

**Error Responses:**
- `400 Bad Request`: Invalid video format or parameters
- `403 Forbidden`: ML access role required
- `429 Too Many Requests`: Rate limit exceeded

#### Example

```bash
curl -X POST https://api.auriel.ai/v1/clips/analyze \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "video_file=@content.mp4" \
  -F "target_platform=youtube_shorts" \
  -F "target_duration=30" \
  -F "max_clips=3"
```

---

### Analyze Pre-extracted Features

Analyze video features for clip selection without uploading video.

```
POST /api/v1/clips/analyze-features
```

#### Description

For advanced users who have already extracted video features, this endpoint allows direct feature analysis for clip selection. This is useful for integration with existing video processing pipelines or when working with pre-processed content.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)
- `Content-Type: application/json` (required)

**Body Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| features | object | Yes | Feature vectors extracted from video |
| timestamps | array | Yes | Timestamp array corresponding to features |
| target_platform | string | No | Target platform for optimization |
| target_duration | float | No | Desired clip duration |
| selection_criteria | object | No | Custom weights for selection criteria |

**Features Object Structure:**
```json
{
  "visual_features": [[0.1, 0.2, ...], [0.3, 0.4, ...]], // 2D array of visual features
  "audio_features": [[0.5, 0.6, ...], [0.7, 0.8, ...]],  // 2D array of audio features
  "motion_features": [[0.9, 1.0, ...], [1.1, 1.2, ...]], // 2D array of motion features
  "emotion_features": [[0.2, 0.3, ...], [0.4, 0.5, ...]] // 2D array of emotion features
}
```

**Selection Criteria Structure:**
```json
{
  "hook_strength": 0.3,      // Weight for strong opening (0-1)
  "emotion_intensity": 0.25, // Weight for emotional peaks (0-1)
  "story_coherence": 0.2,    // Weight for narrative flow (0-1)
  "pattern_match": 0.15,     // Weight for viral patterns (0-1)
  "viral_potential": 0.1     // Weight for overall viral score (0-1)
}
```

#### Response

**Success Response (200 OK):**
```json
{
  "success": true,
  "message": "Successfully selected 3 clips from features",
  "data": {
    "clips": [
      {
        "start_time": 12.0,
        "end_time": 27.0,
        "duration": 15.0,
        "score": 0.94,
        "confidence": 0.91,
        "engagement_predictions": {
          "viral_score": 0.88,
          "completion_rate": 0.82,
          "like_rate": 0.15,
          "share_rate": 0.08
        },
        "suggestions": [
          "Peak engagement expected at 0:08",
          "Strong visual-audio synchronization",
          "Optimal for morning posting"
        ]
      }
    ],
    "analysis_summary": {
      "feature_quality_score": 0.92,
      "feature_completeness": 1.0,
      "analysis_method": "deep_learning_ensemble"
    },
    "confidence_score": 0.91
  }
}
```

#### Example

```python
import requests
import json

features = {
    "visual_features": visual_features_array,  # Your extracted features
    "audio_features": audio_features_array,
    "motion_features": motion_features_array,
    "emotion_features": emotion_features_array
}

timestamps = [0.0, 0.5, 1.0, 1.5, ...]  # Feature timestamps

response = requests.post(
    'https://api.auriel.ai/v1/clips/analyze-features',
    headers={'Authorization': 'Bearer YOUR_TOKEN'},
    json={
        'features': features,
        'timestamps': timestamps,
        'target_platform': 'instagram_reels',
        'target_duration': 20,
        'selection_criteria': {
            'hook_strength': 0.4,
            'emotion_intensity': 0.3,
            'story_coherence': 0.3
        }
    }
)
```

---

### Get Supported Platforms

List all supported platforms and their optimal settings.

```
GET /api/v1/clips/platforms
```

#### Description

Retrieve detailed information about all supported social media platforms, including optimal clip durations, aspect ratios, and platform-specific features to consider during clip selection.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)

#### Response

**Success Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "tiktok": {
      "name": "TikTok",
      "optimal_duration": 15.0,
      "max_duration": 60.0,
      "aspect_ratio": "9:16",
      "features": ["hooks", "trending_audio", "quick_cuts"],
      "best_practices": [
        "Hook viewers in first 3 seconds",
        "Use trending sounds when possible",
        "Keep energy high throughout",
        "End with a call to action"
      ],
      "posting_times": {
        "best": ["6-10am", "7-11pm"],
        "timezone": "local"
      }
    },
    "youtube_shorts": {
      "name": "YouTube Shorts",
      "optimal_duration": 30.0,
      "max_duration": 60.0,
      "aspect_ratio": "9:16",
      "features": ["story_arc", "hooks", "clear_audio"],
      "best_practices": [
        "Tell a complete story",
        "Use text overlays for context",
        "Optimize for sound-off viewing",
        "Include a strong thumbnail frame"
      ],
      "posting_times": {
        "best": ["12-3pm", "7-9pm"],
        "timezone": "EST"
      }
    },
    "instagram_reels": {
      "name": "Instagram Reels",
      "optimal_duration": 20.0,
      "max_duration": 90.0,
      "aspect_ratio": "9:16",
      "features": ["visual_appeal", "music_sync", "hooks"],
      "best_practices": [
        "Focus on visual aesthetics",
        "Sync cuts to music beats",
        "Use Instagram's native features",
        "Include relevant hashtags"
      ],
      "posting_times": {
        "best": ["11am-1pm", "7-9pm"],
        "timezone": "local"
      }
    },
    "youtube": {
      "name": "YouTube",
      "optimal_duration": 120.0,
      "max_duration": 600.0,
      "aspect_ratio": "16:9",
      "features": ["intro_hooks", "story_arc", "clear_narrative"],
      "best_practices": [
        "Strong intro hook (15 seconds)",
        "Clear value proposition",
        "Structured content sections",
        "End screen for engagement"
      ],
      "posting_times": {
        "best": ["2-4pm"],
        "timezone": "EST"
      }
    },
    "twitter": {
      "name": "Twitter/X",
      "optimal_duration": 45.0,
      "max_duration": 140.0,
      "aspect_ratio": "16:9",
      "features": ["quick_impact", "text_overlay", "newsworthy"],
      "best_practices": [
        "Get to the point quickly",
        "Include captions",
        "Make it shareable",
        "Consider thread potential"
      ],
      "posting_times": {
        "best": ["9-10am", "7-9pm"],
        "timezone": "EST"
      }
    }
  }
}
```

#### Example

```bash
curl -X GET https://api.auriel.ai/v1/clips/platforms \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### Get Selection Criteria

Get available clip selection criteria and their descriptions.

```
GET /api/v1/clips/criteria
```

#### Description

Retrieve detailed information about all selection criteria used by the AI system, including descriptions, value ranges, and default weights. This helps in understanding and customizing the clip selection process.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)

#### Response

**Success Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "hook_strength": {
      "name": "Hook Strength",
      "description": "How effectively the clip grabs attention in the first few seconds",
      "range": [0.0, 1.0],
      "default": 0.2,
      "factors": [
        "Visual change rate",
        "Audio peak detection",
        "Face appearance",
        "Text overlay timing"
      ]
    },
    "emotion_intensity": {
      "name": "Emotion Intensity",
      "description": "The emotional impact and peaks within the clip",
      "range": [0.0, 1.0],
      "default": 0.2,
      "factors": [
        "Facial expression changes",
        "Voice emotion detection",
        "Music sentiment",
        "Visual mood"
      ]
    },
    "story_coherence": {
      "name": "Story Coherence",
      "description": "How well the clip tells a complete, coherent story",
      "range": [0.0, 1.0],
      "default": 0.2,
      "factors": [
        "Narrative structure",
        "Beginning-middle-end",
        "Context completeness",
        "Resolution satisfaction"
      ]
    },
    "pattern_match": {
      "name": "Pattern Match",
      "description": "How closely the clip matches successful viral patterns",
      "range": [0.0, 1.0],
      "default": 0.2,
      "factors": [
        "Similarity to viral content",
        "Trending format alignment",
        "Platform-specific patterns",
        "Temporal patterns"
      ]
    },
    "viral_potential": {
      "name": "Viral Potential",
      "description": "Overall predicted viral potential based on all factors",
      "range": [0.0, 1.0],
      "default": 0.2,
      "factors": [
        "Shareability score",
        "Engagement prediction",
        "Trend alignment",
        "Uniqueness factor"
      ]
    }
  }
}
```

#### Example

```bash
curl -X GET https://api.auriel.ai/v1/clips/criteria \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### Export Clip Data

Export clip selection data in various formats.

```
POST /api/v1/clips/export/{clip_id}
```

#### Description

Export detailed clip data including timestamps, scores, and recommendations in JSON or CSV format. Useful for integration with video editing software or further analysis.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)

**Path Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| clip_id | string | Yes | Clip ID to export |

**Query Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| output_format | string | No | Format: `json` or `csv` (default: json) |

#### Response

**Success Response (200 OK) - JSON Format:**
```json
{
  "success": true,
  "message": "Clip data exported successfully",
  "data": {
    "export_path": "/outputs/user123/clip_export_clip001_20240127_120000.json",
    "clip_data": {
      "clip_id": "clip_001",
      "video_id": "video_123",
      "timeline": {
        "start_time": 15.3,
        "end_time": 30.8,
        "duration": 15.5,
        "start_frame": 459,
        "end_frame": 924
      },
      "scores": {
        "overall": 0.92,
        "hook_strength": 0.95,
        "emotion_intensity": 0.89,
        "story_coherence": 0.87,
        "pattern_match": 0.91,
        "viral_potential": 0.93
      },
      "platform_optimization": {
        "tiktok": {
          "score": 0.98,
          "format": "9:16",
          "suggested_effects": ["speed_ramp", "transition_01"],
          "audio_recommendation": "trending_sound_id_123"
        }
      },
      "editing_markers": {
        "cut_points": [18.2, 22.7, 27.1],
        "highlight_moments": [19.5, 25.3],
        "text_overlay_points": [15.3, 20.0, 28.5]
      },
      "export_settings": {
        "resolution": "1080x1920",
        "fps": 30,
        "bitrate": "8000k",
        "codec": "h264"
      }
    }
  }
}
```

#### Example

```bash
# Export as JSON
curl -X POST https://api.auriel.ai/v1/clips/export/clip_001 \
  -H "Authorization: Bearer YOUR_TOKEN"

# Export as CSV
curl -X POST "https://api.auriel.ai/v1/clips/export/clip_001?output_format=csv" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### Get ML System Status

Get machine learning system status and usage statistics.

```
GET /api/v1/clips/status
```

#### Description

Check the status of ML systems, GPU availability, and your current usage statistics. This helps in planning batch operations and understanding system capacity.

#### Request

**Headers:**
- `Authorization: Bearer {token}` (required)

#### Response

**Success Response (200 OK):**
```json
{
  "success": true,
  "data": {
    "user_limits": {
      "ml_operations_remaining": 85,
      "ml_operations_limit": 100,
      "reset_time": "2024-01-28T00:00:00Z",
      "concurrent_operations": 2,
      "concurrent_limit": 5
    },
    "system_status": {
      "models_loaded": true,
      "gpu_available": true,
      "gpu_count": 4,
      "gpu_memory": {
        "used": "12.4GB",
        "total": "64GB"
      },
      "model_versions": {
        "clip_selector": "v2.4.1",
        "emotion_detector": "v1.8.3",
        "pattern_matcher": "v3.1.0"
      },
      "average_processing_time": 45.2,
      "success_rate": 0.97,
      "queue_length": 12
    },
    "usage_statistics": {
      "videos_processed_today": 15,
      "clips_generated_today": 67,
      "average_clips_per_video": 4.5,
      "most_used_platform": "tiktok",
      "total_processing_time_minutes": 678
    }
  }
}
```

#### Example

```bash
curl -X GET https://api.auriel.ai/v1/clips/status \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Selection Algorithms

### Multi-Factor Scoring

The clip selection system uses a sophisticated multi-factor scoring algorithm:

1. **Hook Analysis**: First 3-5 seconds evaluated for attention-grabbing elements
2. **Emotion Tracking**: Continuous emotion detection throughout the video
3. **Story Arc Detection**: Identifies complete narrative segments
4. **Pattern Matching**: Compares against successful viral content patterns
5. **Platform Optimization**: Adjusts scoring based on target platform

### Score Calculation

```
Overall Score = Σ(weight[i] × factor_score[i]) × confidence_multiplier

Where:
- weight[i] = User-defined or default weight for factor i
- factor_score[i] = Normalized score (0-1) for factor i
- confidence_multiplier = System confidence in the analysis (0.7-1.0)
```

## Best Practices

1. **Video Quality**: Higher quality videos (1080p+) yield better analysis results
2. **Platform Selection**: Always specify target platform for optimized results
3. **Custom Criteria**: Adjust selection criteria weights based on your content type
4. **Batch Processing**: Use feature extraction for processing multiple similar videos
5. **Result Validation**: Review AI suggestions and refine based on actual performance

## Feature Extraction Guide

For advanced users wanting to use the analyze-features endpoint:

```python
# Example feature extraction pipeline
import cv2
import numpy as np
from your_ml_library import extract_features

# Load video
cap = cv2.VideoCapture('video.mp4')
fps = cap.get(cv2.CAP_PROP_FPS)

# Extract features
visual_features = []
timestamps = []

frame_count = 0
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break
    
    # Extract features every 0.5 seconds
    if frame_count % (fps * 0.5) == 0:
        features = extract_features(frame)
        visual_features.append(features)
        timestamps.append(frame_count / fps)
    
    frame_count += 1

cap.release()

# Submit to API
response = requests.post(
    'https://api.auriel.ai/v1/clips/analyze-features',
    headers={'Authorization': 'Bearer YOUR_TOKEN'},
    json={
        'features': {
            'visual_features': visual_features
        },
        'timestamps': timestamps
    }
)
```

## Rate Limits

Clip selection endpoints have the following limits:
- **Analyze Video**: 100 requests per hour
- **Analyze Features**: 200 requests per hour
- **Platform/Criteria Info**: No limit
- **Export**: 1000 requests per hour

## Error Codes

| Code | Description | Resolution |
|------|-------------|------------|
| `INVALID_VIDEO_FORMAT` | Unsupported video format | Convert to MP4, MOV, or AVI |
| `VIDEO_TOO_SHORT` | Video less than 5 seconds | Use longer videos |
| `FEATURES_INCOMPLETE` | Missing required feature arrays | Include all feature types |
| `ML_ACCESS_REQUIRED` | Missing ML access permission | Upgrade account or request access |
| `GPU_UNAVAILABLE` | No GPU resources available | Retry in a few minutes |