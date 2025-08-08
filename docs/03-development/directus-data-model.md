This file has been moved to docs/03-development/directus-data-model.md
      "meta": {
        "interface": "select-dropdown-m2o",
        "display": "related-values",
        "display_options": {
          "template": "{{title}} ({{id}})"
        },
        "required": true,
        "note": "Source video for this analysis"
      }
    },
    {
      "field": "analysis_type",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Scene Detection", "value": "scene_detection" },
            { "text": "Object Recognition", "value": "object_recognition" },
            { "text": "Face Emotion", "value": "face_emotion" },
            { "text": "Audio Analysis", "value": "audio_analysis" },
            { "text": "Text Extraction", "value": "text_extraction" },
            { "text": "Motion Analysis", "value": "motion_analysis" },
            { "text": "Color Grading", "value": "color_grading" },
            { "text": "Viral Scoring", "value": "viral_scoring" }
          ]
        },
        "required": true,
        "width": "half"
      }
    },
    {
      "field": "confidence_score",
      "type": "float",
      "meta": {
        "interface": "slider",
        "display": "formatted-value",
        "display_options": {
          "format": true,
          "suffix": "%"
        },
        "options": {
          "min": 0,
          "max": 100,
          "step": 0.1
        },
        "width": "half"
      }
    },
    {
      "field": "results",
      "type": "json",
      "meta": {
        "interface": "input-code",
        "options": {
          "language": "json",
          "lineNumbers": true,
          "template": {
            "detected_objects": [],
            "scene_boundaries": [],
            "emotions": [],
            "key_moments": [],
            "recommendations": []
          }
        },
        "note": "Detailed analysis results in JSON format"
      }
    },
    {
      "field": "processing_time_ms",
      "type": "integer",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "display_options": {
          "suffix": "ms"
        },
        "width": "half"
      }
    },
    {
      "field": "ai_model_version",
      "type": "string",
      "meta": {
        "interface": "input",
        "width": "half",
        "note": "Version of AI model used"
      }
    },
    {
      "field": "status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Pending", "value": "pending", "color": "#FFA500" },
            { "text": "Processing", "value": "processing", "color": "#2196F3" },
            { "text": "Completed", "value": "completed", "color": "#4CAF50" },
            { "text": "Failed", "value": "failed", "color": "#F44336" }
          ]
        },
        "display": "labels",
        "width": "half"
      }
    },
    {
      "field": "error_message",
      "type": "text",
      "meta": {
        "interface": "input-multiline",
        "conditional": {
          "rule": {
            "_and": [
              {
                "status": {
                  "_eq": "failed"
                }
              }
            ]
          }
        }
      }
    },
    {
      "field": "created_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true,
        "display": "datetime",
        "width": "half"
      }
    },
    {
      "field": "updated_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true,
        "display": "datetime",
        "width": "half"
      }
    }
  ]
}
```

### 2. Generated Clips Collection
```json
{
  "collection": "generated_clips",
  "meta": {
    "icon": "movie_creation",
    "color": "#9333EA",
    "note": "AI-generated video clips optimized for viral potential",
    "display_template": "{{clip_name}} - Score: {{viral_score}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid",
      "meta": {
        "hidden": true,
        "readonly": true
      }
    },
    {
      "field": "video_project_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true,
        "note": "Parent video project"
      }
    },
    {
      "field": "processing_job_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "note": "Associated processing job"
      }
    },
    {
      "field": "clip_name",
      "type": "string",
      "meta": {
        "interface": "input",
        "required": true,
        "width": "half",
        "note": "Auto-generated or custom clip name"
      }
    },
    {
      "field": "start_time_seconds",
      "type": "float",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "display_options": {
          "suffix": "s"
        },
        "width": "quarter"
      }
    },
    {
      "field": "end_time_seconds",
      "type": "float",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "display_options": {
          "suffix": "s"
        },
        "width": "quarter"
      }
    },
    {
      "field": "duration_seconds",
      "type": "float",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "display_options": {
          "suffix": "s"
        },
        "readonly": true,
        "width": "quarter"
      }
    },
    {
      "field": "viral_score",
      "type": "float",
      "meta": {
        "interface": "slider",
        "display": "rating",
        "options": {
          "min": 0,
          "max": 100,
          "step": 0.1
        },
        "width": "quarter"
      }
    },
    {
      "field": "file_path",
      "type": "string",
      "meta": {
        "interface": "file",
        "options": {
          "folder": "generated_clips"
        }
      }
    },
    {
      "field": "thumbnail_path",
      "type": "string",
      "meta": {
        "interface": "file-image",
        "display": "image",
        "options": {
          "folder": "thumbnails"
        }
      }
    },
    {
      "field": "detected_patterns",
      "type": "json",
      "meta": {
        "interface": "tags",
        "options": {
          "placeholder": "Add detected patterns...",
          "iconRight": "local_offer"
        },
        "note": "AI-detected viral patterns in this clip"
      }
    },
    {
      "field": "platform_optimizations",
      "type": "json",
      "meta": {
        "interface": "repeater",
        "options": {
          "template": [
            {
              "field": "platform",
              "type": "string",
              "meta": {
                "interface": "select-dropdown",
                "options": {
                  "choices": [
                    { "text": "TikTok", "value": "tiktok" },
                    { "text": "Instagram Reels", "value": "instagram_reels" },
                    { "text": "YouTube Shorts", "value": "youtube_shorts" },
                    { "text": "Twitter", "value": "twitter" }
                  ]
                }
              }
            },
            {
              "field": "optimized",
              "type": "boolean",
              "meta": {
                "interface": "boolean"
              }
            },
            {
              "field": "format",
              "type": "string",
              "meta": {
                "interface": "input"
              }
            }
          ]
        }
      }
    },
    {
      "field": "engagement_metrics",
      "type": "json",
      "meta": {
        "interface": "group",
        "options": {
          "fields": [
            {
              "field": "predicted_views",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "predicted_likes",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "predicted_shares",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            }
          ]
        }
      }
    },
    {
      "field": "export_status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Not Exported", "value": "not_exported" },
            { "text": "Exporting", "value": "exporting" },
            { "text": "Exported", "value": "exported" },
            { "text": "Published", "value": "published" }
          ]
        }
      }
    },
    {
      "field": "created_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true
      }
    }
  ]
}
```

### 3. Processing Jobs Collection
```json
{
  "collection": "processing_jobs",
  "meta": {
    "icon": "engineering",
    "color": "#7C3AED",
    "note": "Video processing job queue and status tracking",
    "display_template": "Job {{id}} - {{status}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid",
      "meta": {
        "readonly": true
      }
    },
    {
      "field": "user_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "video_project_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "job_type",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Full Analysis", "value": "full_analysis" },
            { "text": "Quick Clips", "value": "quick_clips" },
            { "text": "Platform Optimization", "value": "platform_optimization" },
            { "text": "Batch Processing", "value": "batch_processing" },
            { "text": "AI Training", "value": "ai_training" }
          ]
        },
        "required": true
      }
    },
    {
      "field": "priority",
      "type": "integer",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Low", "value": 1 },
            { "text": "Normal", "value": 5 },
            { "text": "High", "value": 8 },
            { "text": "Urgent", "value": 10 }
          ]
        },
        "default": 5
      }
    },
    {
      "field": "status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "display": "labels",
        "options": {
          "choices": [
            { "text": "Queued", "value": "queued", "color": "#757575" },
            { "text": "Processing", "value": "processing", "color": "#2196F3" },
            { "text": "Completed", "value": "completed", "color": "#4CAF50" },
            { "text": "Failed", "value": "failed", "color": "#F44336" },
            { "text": "Cancelled", "value": "cancelled", "color": "#FF9800" }
          ]
        }
      }
    },
    {
      "field": "progress_percentage",
      "type": "integer",
      "meta": {
        "interface": "slider",
        "display": "progress",
        "options": {
          "min": 0,
          "max": 100,
          "step": 1
        }
      }
    },
    {
      "field": "current_step",
      "type": "string",
      "meta": {
        "interface": "input",
        "note": "Current processing step description"
      }
    },
    {
      "field": "configuration",
      "type": "json",
      "meta": {
        "interface": "input-code",
        "options": {
          "language": "json",
          "template": {
            "clip_duration": 15,
            "quality": "high",
            "platforms": ["tiktok", "instagram"],
            "ai_models": ["viral_scorer", "clip_selector"],
            "export_formats": ["mp4", "webm"]
          }
        }
      }
    },
    {
      "field": "results_summary",
      "type": "json",
      "meta": {
        "interface": "presentation",
        "options": {
          "text": "{{clips_generated}} clips generated with average viral score of {{average_viral_score}}%"
        }
      }
    },
    {
      "field": "error_details",
      "type": "json",
      "meta": {
        "interface": "input-code",
        "conditional": {
          "rule": {
            "status": {
              "_eq": "failed"
            }
          }
        }
      }
    },
    {
      "field": "started_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true
      }
    },
    {
      "field": "completed_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true
      }
    },
    {
      "field": "processing_time_seconds",
      "type": "integer",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "display_options": {
          "suffix": "s"
        },
        "readonly": true
      }
    }
  ]
}
```

### 4. Video Projects Collection
```json
{
  "collection": "video_projects",
  "meta": {
    "icon": "video_library",
    "color": "#6D28D9",
    "note": "Master video projects and source content",
    "display_template": "{{title}} - {{platform}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "user_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "title",
      "type": "string",
      "meta": {
        "interface": "input",
        "required": true,
        "options": {
          "placeholder": "Enter project title..."
        }
      }
    },
    {
      "field": "description",
      "type": "text",
      "meta": {
        "interface": "input-rich-text-html",
        "options": {
          "toolbar": ["bold", "italic", "underline", "link", "bulletList", "orderedList"]
        }
      }
    },
    {
      "field": "source_file_path",
      "type": "string",
      "meta": {
        "interface": "file",
        "options": {
          "folder": "source_videos",
          "accept": "video/*"
        }
      }
    },
    {
      "field": "video_metadata",
      "type": "json",
      "meta": {
        "interface": "group",
        "options": {
          "fields": [
            {
              "field": "duration",
              "type": "float",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "resolution",
              "type": "string",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "fps",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "codec",
              "type": "string",
              "meta": {
                "interface": "input",
                "width": "half"
              }
            },
            {
              "field": "bitrate",
              "type": "string",
              "meta": {
                "interface": "input",
                "width": "half"
              }
            }
          ]
        }
      }
    },
    {
      "field": "target_platforms",
      "type": "json",
      "meta": {
        "interface": "select-multiple-checkbox",
        "options": {
          "choices": [
            { "text": "TikTok", "value": "tiktok" },
            { "text": "Instagram Reels", "value": "instagram_reels" },
            { "text": "YouTube Shorts", "value": "youtube_shorts" },
            { "text": "Twitter", "value": "twitter" },
            { "text": "LinkedIn", "value": "linkedin" },
            { "text": "Facebook", "value": "facebook" }
          ]
        }
      }
    },
    {
      "field": "project_settings",
      "type": "json",
      "meta": {
        "interface": "group",
        "special": ["cast-json"],
        "options": {
          "fields": [
            {
              "field": "auto_generate_clips",
              "type": "boolean",
              "meta": {
                "interface": "boolean",
                "width": "half"
              }
            },
            {
              "field": "clip_duration_preference",
              "type": "integer",
              "meta": {
                "interface": "slider",
                "options": {
                  "min": 5,
                  "max": 60,
                  "step": 5
                },
                "width": "half"
              }
            },
            {
              "field": "quality_threshold",
              "type": "float",
              "meta": {
                "interface": "slider",
                "options": {
                  "min": 0,
                  "max": 100
                }
              }
            }
          ]
        }
      }
    },
    {
      "field": "tags",
      "type": "json",
      "meta": {
        "interface": "tags",
        "options": {
          "placeholder": "Add tags...",
          "whitespace": ", ",
          "capitalization": "lowercase"
        }
      }
    },
    {
      "field": "status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Draft", "value": "draft" },
            { "text": "Processing", "value": "processing" },
            { "text": "Ready", "value": "ready" },
            { "text": "Published", "value": "published" },
            { "text": "Archived", "value": "archived" }
          ]
        }
      }
    },
    {
      "field": "created_at",
      "type": "timestamp"
    },
    {
      "field": "updated_at",
      "type": "timestamp"
    }
  ]
}
```

### 5. Viral Patterns Collection
```json
{
  "collection": "viral_patterns",
  "meta": {
    "icon": "trending_up",
    "color": "#5B21B6",
    "note": "Machine learning patterns for viral content",
    "display_template": "{{pattern_name}} - Success: {{success_rate}}%"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "pattern_name",
      "type": "string",
      "meta": {
        "interface": "input",
        "required": true,
        "options": {
          "placeholder": "e.g., Quick Hook Pattern, Emotional Peak"
        }
      }
    },
    {
      "field": "pattern_type",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Visual", "value": "visual" },
            { "text": "Audio", "value": "audio" },
            { "text": "Temporal", "value": "temporal" },
            { "text": "Narrative", "value": "narrative" },
            { "text": "Engagement", "value": "engagement" },
            { "text": "Multi-Modal", "value": "multi_modal" }
          ]
        }
      }
    },
    {
      "field": "pattern_embedding",
      "type": "json",
      "meta": {
        "interface": "input-code",
        "options": {
          "language": "json",
          "lineNumbers": false
        },
        "hidden": true
      }
    },
    {
      "field": "feature_importance",
      "type": "json",
      "meta": {
        "interface": "repeater",
        "options": {
          "template": [
            {
              "field": "feature",
              "type": "string"
            },
            {
              "field": "importance",
              "type": "float",
              "meta": {
                "interface": "slider",
                "options": {
                  "min": 0,
                  "max": 1
                }
              }
            }
          ]
        }
      }
    },
    {
      "field": "success_rate",
      "type": "float",
      "meta": {
        "interface": "slider",
        "display": "progress",
        "options": {
          "min": 0,
          "max": 100,
          "step": 0.1
        }
      }
    },
    {
      "field": "sample_count",
      "type": "integer",
      "meta": {
        "interface": "input",
        "display": "formatted-value",
        "note": "Number of samples used to learn this pattern"
      }
    },
    {
      "field": "platform_performance",
      "type": "json",
      "meta": {
        "interface": "group",
        "options": {
          "fields": [
            {
              "field": "tiktok",
              "type": "float",
              "meta": {
                "interface": "input",
                "width": "quarter"
              }
            },
            {
              "field": "instagram",
              "type": "float",
              "meta": {
                "interface": "input",
                "width": "quarter"
              }
            },
            {
              "field": "youtube",
              "type": "float",
              "meta": {
                "interface": "input",
                "width": "quarter"
              }
            },
            {
              "field": "twitter",
              "type": "float",
              "meta": {
                "interface": "input",
                "width": "quarter"
              }
            }
          ]
        }
      }
    },
    {
      "field": "learned_from_videos",
      "type": "alias",
      "meta": {
        "interface": "list-m2m",
        "special": ["m2m"],
        "options": {
          "template": "{{video_project_id.title}}"
        }
      }
    },
    {
      "field": "last_updated",
      "type": "timestamp",
      "meta": {
        "interface": "datetime",
        "readonly": true
      }
    },
    {
      "field": "is_active",
      "type": "boolean",
      "meta": {
        "interface": "boolean",
        "default": true,
        "note": "Whether this pattern is actively used in predictions"
      }
    }
  ]
}
```

### 6. System Metrics Collection
```json
{
  "collection": "system_metrics",
  "meta": {
    "icon": "analytics",
    "color": "#4C1D95",
    "note": "System performance and health metrics",
    "display_template": "{{metric_name}}: {{value}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "metric_name",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "CPU Usage", "value": "cpu_usage" },
            { "text": "Memory Usage", "value": "memory_usage" },
            { "text": "GPU Usage", "value": "gpu_usage" },
            { "text": "Disk Usage", "value": "disk_usage" },
            { "text": "API Latency", "value": "api_latency" },
            { "text": "Processing Queue", "value": "processing_queue" },
            { "text": "Active Users", "value": "active_users" },
            { "text": "Videos Processed", "value": "videos_processed" }
          ]
        }
      }
    },
    {
      "field": "value",
      "type": "float",
      "meta": {
        "interface": "input",
        "display": "formatted-value"
      }
    },
    {
      "field": "unit",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Percentage", "value": "percent" },
            { "text": "Bytes", "value": "bytes" },
            { "text": "Milliseconds", "value": "ms" },
            { "text": "Count", "value": "count" },
            { "text": "GB", "value": "gb" }
          ]
        }
      }
    },
    {
      "field": "threshold_warning",
      "type": "float",
      "meta": {
        "interface": "input",
        "width": "half",
        "note": "Warning threshold"
      }
    },
    {
      "field": "threshold_critical",
      "type": "float",
      "meta": {
        "interface": "input",
        "width": "half",
        "note": "Critical threshold"
      }
    },
    {
      "field": "status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "display": "labels",
        "options": {
          "choices": [
            { "text": "Normal", "value": "normal", "color": "#4CAF50" },
            { "text": "Warning", "value": "warning", "color": "#FF9800" },
            { "text": "Critical", "value": "critical", "color": "#F44336" }
          ]
        }
      }
    },
    {
      "field": "recorded_at",
      "type": "timestamp",
      "meta": {
        "interface": "datetime"
      }
    }
  ]
}
```

### 7. User Feedback Collection
```json
{
  "collection": "user_feedback",
  "meta": {
    "icon": "rate_review",
    "color": "#312E81",
    "note": "User feedback for improving AI models",
    "display_template": "{{user_id.email}} - {{rating}}/5"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "user_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "clip_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "feedback_type",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Quality", "value": "quality" },
            { "text": "Relevance", "value": "relevance" },
            { "text": "Timing", "value": "timing" },
            { "text": "Platform Fit", "value": "platform_fit" },
            { "text": "General", "value": "general" }
          ]
        }
      }
    },
    {
      "field": "rating",
      "type": "integer",
      "meta": {
        "interface": "select-radio",
        "display": "rating",
        "options": {
          "choices": [
            { "text": "1", "value": 1 },
            { "text": "2", "value": 2 },
            { "text": "3", "value": 3 },
            { "text": "4", "value": 4 },
            { "text": "5", "value": 5 }
          ]
        }
      }
    },
    {
      "field": "comment",
      "type": "text",
      "meta": {
        "interface": "input-multiline",
        "options": {
          "placeholder": "Additional comments..."
        }
      }
    },
    {
      "field": "improvement_suggestions",
      "type": "json",
      "meta": {
        "interface": "tags",
        "options": {
          "placeholder": "Suggest improvements..."
        }
      }
    },
    {
      "field": "actual_performance",
      "type": "json",
      "meta": {
        "interface": "group",
        "options": {
          "fields": [
            {
              "field": "views",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "likes",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            },
            {
              "field": "shares",
              "type": "integer",
              "meta": {
                "interface": "input",
                "width": "third"
              }
            }
          ]
        }
      }
    },
    {
      "field": "used_for_training",
      "type": "boolean",
      "meta": {
        "interface": "boolean",
        "default": false,
        "note": "Whether this feedback was used to train AI models"
      }
    },
    {
      "field": "created_at",
      "type": "timestamp"
    }
  ]
}
```

## Missing Collections to Implement

### 8. Training Videos Collection
```json
{
  "collection": "training_videos",
  "meta": {
    "icon": "model_training",
    "color": "#6366F1",
    "note": "Videos used for training AI models",
    "display_template": "{{title}} - {{platform}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "user_id",
      "type": "uuid",
      "meta": {
        "interface": "select-dropdown-m2o",
        "required": true
      }
    },
    {
      "field": "video_url",
      "type": "string",
      "meta": {
        "interface": "input",
        "options": {
          "placeholder": "https://..."
        }
      }
    },
    {
      "field": "storage_path",
      "type": "string",
      "meta": {
        "interface": "file"
      }
    },
    {
      "field": "original_filename",
      "type": "string"
    },
    {
      "field": "platform",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "TikTok", "value": "tiktok" },
            { "text": "Instagram", "value": "instagram" },
            { "text": "YouTube", "value": "youtube" },
            { "text": "Twitter", "value": "twitter" }
          ]
        }
      }
    },
    {
      "field": "performance_metrics",
      "type": "json",
      "meta": {
        "interface": "group",
        "options": {
          "fields": [
            {
              "field": "views",
              "type": "integer"
            },
            {
              "field": "likes",
              "type": "integer"
            },
            {
              "field": "shares",
              "type": "integer"
            },
            {
              "field": "comments",
              "type": "integer"
            },
            {
              "field": "engagement_rate",
              "type": "float"
            }
          ]
        }
      }
    },
    {
      "field": "viral_score",
      "type": "float",
      "meta": {
        "interface": "slider",
        "options": {
          "min": 0,
          "max": 100
        }
      }
    },
    {
      "field": "training_status",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Pending", "value": "pending" },
            { "text": "In Training", "value": "training" },
            { "text": "Completed", "value": "completed" },
            { "text": "Excluded", "value": "excluded" }
          ]
        }
      }
    },
    {
      "field": "created_at",
      "type": "timestamp"
    }
  ]
}
```

### 9. AI Models Registry Collection
```json
{
  "collection": "ai_models",
  "meta": {
    "icon": "psychology",
    "color": "#4F46E5",
    "note": "Registry of AI models and versions",
    "display_template": "{{model_name}} v{{version}}"
  },
  "fields": [
    {
      "field": "id",
      "type": "uuid"
    },
    {
      "field": "model_name",
      "type": "string",
      "meta": {
        "interface": "input",
        "required": true
      }
    },
    {
      "field": "model_type",
      "type": "string",
      "meta": {
        "interface": "select-dropdown",
        "options": {
          "choices": [
            { "text": "Video Analysis", "value": "video_analysis" },
            { "text": "Clip Selection", "value": "clip_selection" },
            { "text": "Audio Processing", "value": "audio_processing" },
            { "text": "Pattern Recognition", "value": "pattern_recognition" },
            { "text": "Engagement Prediction", "value": "engagement_prediction" }
          ]
        }
      }
    },
    {
      "field": "version",
      "type": "string",
      "meta": {
        "interface": "input",
        "required": true
      }
    },
    {
      "field": "model_path",
      "type": "string",
      "meta": {
        "interface": "input"
      }
    },
    {
      "field": "performance_metrics",
      "type": "json",
      "meta": {
        "interface": "input-code",
        "options": {
          "language": "json"
        }
      }
    },
    {
      "field": "is_active",
      "type": "boolean",
      "meta": {
        "interface": "boolean",
        "default": true
      }
    },
    {
      "field": "deployed_at",
      "type": "timestamp"
    }
  ]
}
```

## Directus Configuration Scripts

### Apply All Configurations
```javascript
// apply-directus-config.js
const axios = require('axios');

const DIRECTUS_URL = 'http://localhost:8055';
const ACCESS_TOKEN = process.env.DIRECTUS_TOKEN;

async function configureCollections() {
  const collections = [
    // Add all collection configurations here
  ];
  
  for (const collection of collections) {
    try {
      // Update collection metadata
      await axios.patch(
        `${DIRECTUS_URL}/collections/${collection.collection}`,
        { meta: collection.meta },
        {
          headers: {
            'Authorization': `Bearer ${ACCESS_TOKEN}`
          }
        }
      );
      
      // Update fields
      for (const field of collection.fields) {
        await axios.patch(
          `${DIRECTUS_URL}/fields/${collection.collection}/${field.field}`,
          field,
          {
            headers: {
              'Authorization': `Bearer ${ACCESS_TOKEN}`
            }
          }
        );
      }
      
      console.log(`✓ Configured ${collection.collection}`);
    } catch (error) {
      console.error(`✗ Error configuring ${collection.collection}:`, error.message);
    }
  }
}

configureCollections();
```

## Summary

This comprehensive configuration provides:

1. **Complete Field Definitions**: Every field has proper types, interfaces, and validation
2. **User Experience**: Intuitive interfaces with helpful notes and placeholders
3. **Data Relationships**: Proper foreign keys and relationships between collections
4. **Visual Design**: Consistent violet theme with appropriate icons
5. **AI Integration**: Fields specifically designed for AI/ML data storage
6. **Performance Tracking**: Comprehensive metrics and analytics fields
7. **Security**: Proper access controls and data validation
8. **Scalability**: JSON fields for flexible data storage as the system evolves

Each collection is optimized for Auriel AI's specific needs, ensuring the database can support all 52 AI systems and provide a robust foundation for viral content creation.