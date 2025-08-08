// Shared TypeScript types for Auriel AI Edge Functions

export interface VideoProcessingRequest {
  video_id: string
  video_path?: string
  processing_type?: string
  platform_target?: string
  priority?: 'low' | 'medium' | 'high' | 'critical'
  systems_required?: string[]
  user_preferences?: Record<string, any>
  processing_config?: Record<string, any>
  enable_progress_tracking?: boolean
  callback_url?: string
}

export interface AISystemResult {
  system_id: string
  system_name: string
  status: 'completed' | 'failed' | 'timeout' | 'skipped'
  processing_time_ms: number
  confidence_score?: number
  results: any
  error_message?: string
  memory_usage_mb?: number
  gpu_utilization?: number
}

export interface ProcessingStage {
  stage_id: string
  stage_name: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  start_time?: string
  completion_time?: string
  ai_systems_involved: string[]
  dependencies?: string[]
}

export interface VideoUploadRequest {
  file_name: string
  file_size: number
  content_type: string
  user_id: string
  team_id?: string
  metadata?: {
    title?: string
    description?: string
    tags?: string[]
    platform_targets?: string[]
    priority?: 'low' | 'medium' | 'high' | 'critical'
    processing_config?: any
  }
  upload_config?: {
    enable_progressive_upload?: boolean
    chunk_size?: number
    enable_resumable?: boolean
    auto_process?: boolean
  }
}

export interface ExportRequest {
  video_id: string
  user_id: string
  team_id?: string
  export_config: {
    platform: 'tiktok' | 'youtube' | 'instagram' | 'twitter' | 'linkedin' | 'custom'
    format: 'mp4' | 'mov' | 'webm' | 'gif'
    quality: 'low' | 'medium' | 'high' | 'ultra'
    clips?: ClipSelection[]
    custom_settings?: {
      resolution?: string
      fps?: number
      bitrate?: number
      audio_bitrate?: number
      codec?: string
    }
    metadata?: {
      title?: string
      description?: string
      tags?: string[]
      thumbnail?: string
    }
  }
  publish_config?: {
    auto_publish: boolean
    schedule_time?: string
    platform_credentials?: Record<string, any>
    privacy_settings?: 'public' | 'unlisted' | 'private'
  }
}

export interface ClipSelection {
  clip_id: string
  start_time: number
  end_time: number
  title?: string
  score: number
  ai_rationale?: string
}

export interface WebhookPayload {
  event_type: string
  event_id: string
  timestamp: string
  data: any
  user_id?: string
  team_id?: string
  video_id?: string
  metadata?: Record<string, any>
}

export interface StorageRequest {
  action: 'upload' | 'download' | 'delete' | 'move' | 'copy' | 'list' | 'create_signed_url' | 'get_info'
  bucket: string
  file_path?: string
  user_id?: string
  video_id?: string
  export_id?: string
  processing_id?: string
  file_data?: any
  metadata?: Record<string, any>
  expires_in?: number
  transform?: {
    width?: number
    height?: number
    quality?: number
    format?: string
  }
}

export interface AIBridgeRequest {
  video_id: string
  video_path: string
  systems_to_run?: string[]
  priority?: 'low' | 'medium' | 'high' | 'critical'
  processing_config?: {
    parallel_execution?: boolean
    streaming_response?: boolean
    max_concurrent_systems?: number
    timeout_override?: number
  }
  callback_url?: string
}

// Comprehensive list of all 52 AI Systems
export const AI_SYSTEMS = [
  // Core Processing Systems (5)
  'intake', 'clip_selection', 'face_emotion', 'pattern_recognition', 'audio_intelligence',
  
  // AI/ML Analysis Systems (5) 
  'visual_learning', 'quality_prediction', 'platform_intelligence', 'viral_intelligence', 'transcription',
  
  // Advanced Audio Systems (5)
  'sound_effect_impact', 'music_sync', 'voice_pattern', 'audio_trend', 'loop_point',
  
  // Visual Enhancement Systems (5)
  'brand_consistency', 'visual_appeal', 'color_analysis', 'composition', 'lighting',
  
  // Engagement Systems (5)
  'engagement_predictor', 'emotion_matcher', 'hook_detector', 'retention_analyzer', 'call_to_action',
  
  // Platform-Specific Systems (5)
  'tiktok_optimizer', 'youtube_optimizer', 'instagram_optimizer', 'twitter_optimizer', 'linkedin_optimizer',
  
  // Content Intelligence Systems (5)
  'story_arc', 'pacing_analyzer', 'theme_detector', 'trend_alignment', 'authenticity',
  
  // Technical Quality Systems (5)
  'video_quality', 'compression', 'resolution', 'frame_rate', 'bitrate',
  
  // Advanced Intelligence Systems (5)
  'sentiment_analysis', 'context_understanding', 'cultural_analysis', 'demographic_targeting', 'competitor_analysis',
  
  // Performance & Optimization Systems (5)
  'batch_coordinator', 'resource_allocator', 'gpu_accelerator', 'cache_optimizer', 'load_balancer',
  
  // Export & Publishing Systems (2)
  'export_engine', 'thumbnail_generator'
] as const

export type AISystem = typeof AI_SYSTEMS[number]

export const CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

export const WEBHOOK_EVENTS = {
  video_processing: {
    started: 'video.processing.started',
    progress: 'video.processing.progress',
    completed: 'video.processing.completed',
    failed: 'video.processing.failed',
    system_update: 'video.processing.system_update'
  },
  upload: {
    started: 'upload.started',
    progress: 'upload.progress',
    completed: 'upload.completed',
    failed: 'upload.failed'
  },
  export: {
    started: 'export.started',
    progress: 'export.progress',
    completed: 'export.completed',
    failed: 'export.failed',
    published: 'export.published'
  },
  ai_system: {
    health_check: 'ai_system.health_check',
    status_update: 'ai_system.status_update',
    milestone: 'ai_system.milestone'
  },
  collaboration: {
    user_joined: 'collaboration.user_joined',
    user_left: 'collaboration.user_left',
    comment_added: 'collaboration.comment_added',
    approval_requested: 'collaboration.approval_requested'
  }
} as const

export const STORAGE_BUCKETS = {
  videos: {
    name: 'videos',
    public: false,
    file_size_limit: '10GB',
    allowed_mime_types: [
      'video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 
      'video/webm', 'video/x-flv', 'video/3gpp', 'video/x-ms-wmv'
    ]
  },
  clips: {
    name: 'clips',
    public: false,
    file_size_limit: '5GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime']
  },
  thumbnails: {
    name: 'thumbnails',
    public: true,
    file_size_limit: '50MB',
    allowed_mime_types: ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
  },
  exports: {
    name: 'exports',
    public: false,
    file_size_limit: '15GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime', 'image/jpeg', 'image/png']
  },
  temp: {
    name: 'temp',
    public: false,
    file_size_limit: '20GB',
    allowed_mime_types: ['*/*'],
    auto_cleanup_hours: 24
  }
} as const

// Platform-specific export configurations
export const PLATFORM_CONFIGS = {
  tiktok: {
    max_duration: 600, // 10 minutes
    recommended_resolution: '1080x1920',
    aspect_ratio: '9:16',
    max_file_size: 287 * 1024 * 1024, // 287MB
    supported_formats: ['mp4'],
    optimal_fps: 30,
    audio_required: true
  },
  youtube: {
    max_duration: 43200, // 12 hours
    recommended_resolution: '1920x1080',
    aspect_ratio: '16:9',
    max_file_size: 128 * 1024 * 1024 * 1024, // 128GB
    supported_formats: ['mp4', 'mov', 'webm'],
    optimal_fps: 60,
    audio_required: false
  },
  instagram: {
    max_duration: 3600, // 60 minutes
    recommended_resolution: '1080x1080', // Square for feed, 1080x1920 for stories
    aspect_ratio: '1:1',
    max_file_size: 100 * 1024 * 1024, // 100MB
    supported_formats: ['mp4'],
    optimal_fps: 30,
    audio_required: false
  },
  twitter: {
    max_duration: 140, // 2 minutes 20 seconds
    recommended_resolution: '1280x720',
    aspect_ratio: '16:9',
    max_file_size: 512 * 1024 * 1024, // 512MB
    supported_formats: ['mp4'],
    optimal_fps: 30,
    audio_required: false
  },
  linkedin: {
    max_duration: 600, // 10 minutes
    recommended_resolution: '1920x1080',
    aspect_ratio: '16:9',
    max_file_size: 5 * 1024 * 1024 * 1024, // 5GB
    supported_formats: ['mp4'],
    optimal_fps: 30,
    audio_required: false
  }
} as const