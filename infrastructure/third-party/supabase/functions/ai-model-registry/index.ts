import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Model Registry Interface
interface AIModelConfig {
  model_id: string
  model_name: string
  category: string
  description: string
  input_types: string[]
  output_types: string[]
  capabilities: string[]
  parameters: Record<string, any>
  version: string
  status: 'active' | 'inactive' | 'deprecated'
  metadata: Record<string, any>
}

interface ModelInferenceRequest {
  model_id: string
  input_data: any
  parameters?: Record<string, any>
  request_id?: string
}

interface ModelInferenceResponse {
  request_id: string
  model_id: string
  results: any
  processing_time_ms: number
  model_version: string
  confidence?: number
  metadata?: Record<string, any>
}

// Comprehensive AI Model Registry based on the 52+ models found in src/agents/ai_ml/
const AI_MODEL_REGISTRY: Record<string, AIModelConfig> = {
  // Action Recognition Models
  'action_engine': {
    model_id: 'action_engine',
    model_name: 'Action Recognition Engine',
    category: 'action_recognition',
    description: 'Recognizes and classifies human actions in video content',
    input_types: ['video', 'video_frames'],
    output_types: ['action_classification', 'confidence_scores'],
    capabilities: ['action_detection', 'temporal_localization', 'multi_action_recognition'],
    parameters: { confidence_threshold: 0.7, frame_sampling_rate: 1 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.action_recognition.action_engine' }
  },
  
  'skeleton_recognizer': {
    model_id: 'skeleton_recognizer',
    model_name: 'Skeleton-based Action Recognition',
    category: 'action_recognition',
    description: 'Skeleton-based human pose and action recognition',
    input_types: ['video', 'pose_keypoints'],
    output_types: ['skeleton_actions', 'pose_sequence'],
    capabilities: ['pose_estimation', 'skeleton_tracking', 'action_recognition'],
    parameters: { skeleton_confidence: 0.6, joint_tracking: true },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.action_recognition.skeleton_recognizer' }
  },

  'viral_dance_detector': {
    model_id: 'viral_dance_detector',
    model_name: 'Viral Dance Movement Detector',
    category: 'action_recognition',
    description: 'Detects viral dance moves and trending choreography',
    input_types: ['video', 'pose_sequence'],
    output_types: ['dance_classification', 'viral_score'],
    capabilities: ['dance_recognition', 'trend_detection', 'choreography_analysis'],
    parameters: { viral_threshold: 0.8, dance_library_size: 1000 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.action_recognition.viral_dance_detector' }
  },

  // Audio Intelligence Models
  'intelligent_audio_system': {
    model_id: 'intelligent_audio_system',
    model_name: 'Intelligent Audio Processing System',
    category: 'audio_intelligence',
    description: 'Comprehensive audio analysis and enhancement system',
    input_types: ['audio', 'audio_waveform'],
    output_types: ['audio_features', 'enhancement_suggestions', 'quality_metrics'],
    capabilities: ['audio_analysis', 'quality_assessment', 'enhancement', 'feature_extraction'],
    parameters: { sample_rate: 44100, window_size: 2048 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.audio_intelligence.intelligent_audio_system' }
  },

  'copyright_protection_system': {
    model_id: 'copyright_protection_system',
    model_name: 'Audio Copyright Protection',
    category: 'audio_intelligence',
    description: 'Detects copyrighted audio content and provides protection',
    input_types: ['audio', 'audio_fingerprint'],
    output_types: ['copyright_detection', 'fair_use_analysis', 'alternative_suggestions'],
    capabilities: ['fingerprinting', 'copyright_detection', 'fair_use_analysis'],
    parameters: { fingerprint_length: 10, similarity_threshold: 0.85 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.audio_intelligence.copyright_protection_system' }
  },

  'music_trend_detector': {
    model_id: 'music_trend_detector',
    model_name: 'Music Trend Detection',
    category: 'audio_intelligence',
    description: 'Identifies trending music patterns and viral audio elements',
    input_types: ['audio', 'music_features'],
    output_types: ['trend_score', 'music_classification', 'viral_potential'],
    capabilities: ['trend_analysis', 'music_classification', 'viral_prediction'],
    parameters: { trend_window_days: 7, viral_threshold: 0.75 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.audio_intelligence.music_trend_detector' }
  },

  // Batch Processing Models
  'batch_processor': {
    model_id: 'batch_processor',
    model_name: 'Intelligent Batch Processor',
    category: 'batch_processing',
    description: 'Handles large-scale batch processing of multiple videos',
    input_types: ['video_batch', 'processing_config'],
    output_types: ['batch_results', 'processing_metrics', 'optimization_insights'],
    capabilities: ['batch_optimization', 'resource_management', 'parallel_processing'],
    parameters: { max_parallel_jobs: 4, optimization_profile: 'balanced' },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.batch_processing.batch_processor' }
  },

  'cross_pollinator': {
    model_id: 'cross_pollinator',
    model_name: 'Cross-Content Learning Engine',
    category: 'batch_processing',
    description: 'Learns patterns across different content types and applies insights',
    input_types: ['content_batch', 'pattern_data'],
    output_types: ['cross_patterns', 'learning_insights', 'optimization_suggestions'],
    capabilities: ['pattern_correlation', 'cross_learning', 'insight_generation'],
    parameters: { correlation_threshold: 0.6, learning_rate: 0.01 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.batch_processing.cross_pollinator' }
  },

  // Pattern Recognition Models
  'pattern_recognizer': {
    model_id: 'pattern_recognizer',
    model_name: 'Viral Pattern Recognition',
    category: 'patterns',
    description: 'Recognizes viral content patterns for engagement prediction',
    input_types: ['video_features', 'audio_features', 'metadata'],
    output_types: ['pattern_classification', 'viral_score', 'pattern_embedding'],
    capabilities: ['pattern_detection', 'viral_prediction', 'pattern_learning'],
    parameters: { pattern_threshold: 0.7, embedding_dim: 128 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.patterns.pattern_recognizer' }
  },

  'viral_moment_detector': {
    model_id: 'viral_moment_detector',
    model_name: 'Viral Moment Detection',
    category: 'patterns',
    description: 'Identifies specific moments in content that have viral potential',
    input_types: ['video', 'temporal_features'],
    output_types: ['viral_moments', 'moment_scores', 'timing_analysis'],
    capabilities: ['moment_detection', 'temporal_analysis', 'viral_scoring'],
    parameters: { moment_window_seconds: 3, viral_threshold: 0.8 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.patterns.viral_moment_detector' }
  },

  'engagement_pattern_analyzer': {
    model_id: 'engagement_pattern_analyzer',
    model_name: 'Engagement Pattern Analysis',
    category: 'patterns',
    description: 'Analyzes patterns that drive user engagement',
    input_types: ['engagement_data', 'content_features'],
    output_types: ['engagement_patterns', 'optimization_suggestions', 'prediction_scores'],
    capabilities: ['engagement_analysis', 'pattern_correlation', 'optimization'],
    parameters: { engagement_threshold: 0.65, pattern_depth: 5 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.patterns.engagement_pattern_analyzer' }
  },

  // Face and Emotion Models
  'face_emotion_engine': {
    model_id: 'face_emotion_engine',
    model_name: 'Face Emotion Analysis',
    category: 'face_emotion',
    description: 'Detects faces and analyzes emotional expressions',
    input_types: ['video', 'image', 'face_regions'],
    output_types: ['emotion_classification', 'face_landmarks', 'confidence_scores'],
    capabilities: ['face_detection', 'emotion_recognition', 'expression_analysis'],
    parameters: { emotion_threshold: 0.6, max_faces: 10 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.face_emotion.face_emotion_engine' }
  },

  'intelligent_face_emotion_system': {
    model_id: 'intelligent_face_emotion_system',
    model_name: 'Intelligent Face Emotion System',
    category: 'face_emotion_intelligence',
    description: 'Advanced emotional intelligence for face analysis with cultural adaptation',
    input_types: ['video', 'face_sequence'],
    output_types: ['emotion_analysis', 'cultural_context', 'engagement_prediction'],
    capabilities: ['advanced_emotion_detection', 'cultural_adaptation', 'temporal_emotion_tracking'],
    parameters: { cultural_context: true, emotion_smoothing: 0.8 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.face_emotion_intelligence.intelligent_face_emotion_system' }
  },

  // Clip Selection Models
  'intelligent_clip_selector': {
    model_id: 'intelligent_clip_selector',
    model_name: 'Intelligent Clip Selection',
    category: 'clip_selection',
    description: 'Selects optimal video clips based on engagement prediction',
    input_types: ['video', 'engagement_metrics', 'platform_requirements'],
    output_types: ['clip_segments', 'engagement_scores', 'optimization_rationale'],
    capabilities: ['clip_optimization', 'engagement_prediction', 'platform_adaptation'],
    parameters: { clip_length_range: [15, 60], optimization_metric: 'engagement' },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.clip_selection.intelligent_clip_selector' }
  },

  'hook_detector': {
    model_id: 'hook_detector',
    model_name: 'Content Hook Detection',
    category: 'clip_selection',
    description: 'Detects compelling hooks and attention-grabbing moments',
    input_types: ['video', 'audio', 'text'],
    output_types: ['hook_moments', 'attention_scores', 'hook_types'],
    capabilities: ['hook_detection', 'attention_analysis', 'engagement_prediction'],
    parameters: { hook_threshold: 0.75, attention_window: 5 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.clip_selection.hook_detector' }
  },

  // Object Detection and Tracking
  'yolox_detector': {
    model_id: 'yolox_detector',
    model_name: 'YOLOX Object Detection',
    category: 'object_detection',
    description: 'High-performance object detection using YOLOX architecture',
    input_types: ['video', 'image'],
    output_types: ['object_detections', 'bounding_boxes', 'confidence_scores'],
    capabilities: ['object_detection', 'real_time_detection', 'multi_class_detection'],
    parameters: { confidence_threshold: 0.5, nms_threshold: 0.45 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.object_detection.yolox_detector' }
  },

  'object_tracking_engine': {
    model_id: 'object_tracking_engine',
    model_name: 'Object Tracking System',
    category: 'object_tracking',
    description: 'Tracks objects across video frames with motion compensation',
    input_types: ['video', 'object_detections'],
    output_types: ['tracking_results', 'motion_vectors', 'tracking_confidence'],
    capabilities: ['multi_object_tracking', 'motion_compensation', 'tracking_consistency'],
    parameters: { tracking_threshold: 0.7, max_tracks: 50 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.object_tracking.tracking_engine' }
  },

  // Text and Transcription Models
  'contextual_transcription_intelligence': {
    model_id: 'contextual_transcription_intelligence',
    model_name: 'Contextual Transcription AI',
    category: 'contextual_transcription',
    description: 'Intelligent transcription with context awareness and optimization',
    input_types: ['audio', 'video_context'],
    output_types: ['transcription', 'context_analysis', 'optimization_suggestions'],
    capabilities: ['contextual_transcription', 'language_optimization', 'engagement_enhancement'],
    parameters: { language_detection: true, context_window: 30 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence' }
  },

  'viral_phrase_detector': {
    model_id: 'viral_phrase_detector',
    model_name: 'Viral Phrase Detection',
    category: 'contextual_transcription',
    description: 'Detects phrases and words with viral potential',
    input_types: ['text', 'transcription'],
    output_types: ['viral_phrases', 'phrase_scores', 'trend_analysis'],
    capabilities: ['phrase_analysis', 'viral_detection', 'trend_prediction'],
    parameters: { viral_threshold: 0.8, phrase_length_range: [2, 8] },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.contextual_transcription.viral_phrase_detector' }
  },

  // Quality and Performance Models
  'quality_prediction_engine': {
    model_id: 'quality_prediction_engine',
    model_name: 'Content Quality Prediction',
    category: 'quality_prediction',
    description: 'Predicts content quality and success probability',
    input_types: ['video', 'audio', 'metadata'],
    output_types: ['quality_scores', 'success_prediction', 'improvement_suggestions'],
    capabilities: ['quality_assessment', 'success_prediction', 'optimization_recommendations'],
    parameters: { quality_threshold: 0.7, prediction_horizon: '7_days' },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.quality_prediction.quality_prediction_engine' }
  },

  // Platform Intelligence Models
  'adaptive_optimization_engine': {
    model_id: 'adaptive_optimization_engine',
    model_name: 'Platform Adaptive Optimization',
    category: 'platform_intelligence',
    description: 'Optimizes content for different platforms using adaptive algorithms',
    input_types: ['content', 'platform_requirements', 'audience_data'],
    output_types: ['platform_optimizations', 'adaptation_suggestions', 'performance_predictions'],
    capabilities: ['platform_adaptation', 'audience_targeting', 'performance_optimization'],
    parameters: { adaptation_strength: 0.8, platform_weights: { 'tiktok': 0.3, 'youtube': 0.4, 'instagram': 0.3 } },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.platform_intelligence.adaptive_optimization_engine' }
  },

  // Learning and Continuous Improvement
  'continuous_learner': {
    model_id: 'continuous_learner',
    model_name: 'Continuous Learning System',
    category: 'learning',
    description: 'Continuously learns and adapts from user feedback and performance data',
    input_types: ['feedback_data', 'performance_metrics', 'user_interactions'],
    output_types: ['learning_insights', 'model_updates', 'adaptation_recommendations'],
    capabilities: ['online_learning', 'feedback_integration', 'model_adaptation'],
    parameters: { learning_rate: 0.001, adaptation_threshold: 0.05 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.learning.continuous_learner' }
  },

  // Analytics and Insights
  'analytics_dashboard': {
    model_id: 'analytics_dashboard',
    model_name: 'Performance Analytics Engine',
    category: 'clip_performance_analytics',
    description: 'Comprehensive analytics for content performance tracking',
    input_types: ['performance_data', 'engagement_metrics', 'user_behavior'],
    output_types: ['analytics_report', 'performance_insights', 'recommendations'],
    capabilities: ['performance_tracking', 'insight_generation', 'predictive_analytics'],
    parameters: { analysis_window_days: 30, confidence_level: 0.95 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.clip_performance_analytics.analytics_dashboard' }
  },

  'engagement_predictor': {
    model_id: 'engagement_predictor',
    model_name: 'Engagement Prediction Model',
    category: 'clip_performance_analytics',
    description: 'Predicts user engagement based on content features',
    input_types: ['content_features', 'historical_data', 'user_context'],
    output_types: ['engagement_prediction', 'confidence_intervals', 'feature_importance'],
    capabilities: ['engagement_prediction', 'uncertainty_quantification', 'feature_analysis'],
    parameters: { prediction_horizon_hours: 24, confidence_threshold: 0.8 },
    version: '1.0.0',
    status: 'active',
    metadata: { python_module: 'src.agents.ai_ml.clip_performance_analytics.engagement_predictor' }
  }
}

// Model capability routing
const MODEL_CATEGORIES = {
  'action_recognition': ['action_engine', 'skeleton_recognizer', 'viral_dance_detector'],
  'audio_intelligence': ['intelligent_audio_system', 'copyright_protection_system', 'music_trend_detector'],
  'batch_processing': ['batch_processor', 'cross_pollinator'],
  'patterns': ['pattern_recognizer', 'viral_moment_detector', 'engagement_pattern_analyzer'],
  'face_emotion': ['face_emotion_engine', 'intelligent_face_emotion_system'],
  'clip_selection': ['intelligent_clip_selector', 'hook_detector'],
  'object_detection': ['yolox_detector'],
  'object_tracking': ['object_tracking_engine'],
  'contextual_transcription': ['contextual_transcription_intelligence', 'viral_phrase_detector'],
  'quality_prediction': ['quality_prediction_engine'],
  'platform_intelligence': ['adaptive_optimization_engine'],
  'learning': ['continuous_learner'],
  'analytics': ['analytics_dashboard', 'engagement_predictor']
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const url = new URL(req.url)
    const path = url.pathname
    const method = req.method

    // Model Registry Endpoints
    if (path === '/ai-model-registry/list-models' && method === 'GET') {
      return await handleListModels(req)
    }
    
    if (path === '/ai-model-registry/get-model' && method === 'GET') {
      return await handleGetModel(req)
    }
    
    if (path === '/ai-model-registry/models-by-category' && method === 'GET') {
      return await handleModelsByCategory(req)
    }
    
    if (path === '/ai-model-registry/model-capabilities' && method === 'GET') {
      return await handleModelCapabilities(req)  
    }

    // Model Inference Endpoints
    if (path === '/ai-model-registry/infer' && method === 'POST') {
      return await handleModelInference(req)
    }
    
    if (path === '/ai-model-registry/batch-infer' && method === 'POST') {
      return await handleBatchInference(req)
    }

    // Model Discovery and Recommendation
    if (path === '/ai-model-registry/recommend-models' && method === 'POST') {
      return await handleRecommendModels(req)
    }
    
    if (path === '/ai-model-registry/compatible-models' && method === 'POST') {
      return await handleCompatibleModels(req)
    }

    // Health and Status
    if (path === '/ai-model-registry/health' && method === 'GET') {
      return new Response(
        JSON.stringify({ 
          status: 'healthy',
          timestamp: new Date().toISOString(),
          total_models: Object.keys(AI_MODEL_REGISTRY).length,
          active_models: Object.values(AI_MODEL_REGISTRY).filter(m => m.status === 'active').length,
          categories: Object.keys(MODEL_CATEGORIES).length
        }),
        { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      )
    }

    return new Response(
      JSON.stringify({ error: 'Endpoint not found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )

  } catch (error) {
    console.error('Error:', error)
    return new Response(
      JSON.stringify({ error: 'Internal server error', details: error.message }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 500 
      }
    )
  }
})

// Handler Functions

async function handleListModels(req: Request) {
  const url = new URL(req.url)
  const category = url.searchParams.get('category')
  const status = url.searchParams.get('status') || 'active'
  const capabilities = url.searchParams.get('capabilities')?.split(',')

  let models = Object.values(AI_MODEL_REGISTRY)

  // Filter by status
  if (status) {
    models = models.filter(model => model.status === status)
  }

  // Filter by category
  if (category) {
    models = models.filter(model => model.category === category)
  }

  // Filter by capabilities
  if (capabilities && capabilities.length > 0) {
    models = models.filter(model => 
      capabilities.some(cap => model.capabilities.includes(cap))
    )
  }

  return new Response(
    JSON.stringify({
      success: true,
      total_models: models.length,
      models: models.map(model => ({
        model_id: model.model_id,
        model_name: model.model_name,
        category: model.category,
        description: model.description,
        capabilities: model.capabilities,
        version: model.version,
        status: model.status
      }))
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleGetModel(req: Request) {
  const url = new URL(req.url)
  const model_id = url.searchParams.get('model_id')

  if (!model_id) {
    return new Response(
      JSON.stringify({ error: 'model_id parameter is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const model = AI_MODEL_REGISTRY[model_id]
  if (!model) {
    return new Response(
      JSON.stringify({ error: `Model ${model_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  return new Response(
    JSON.stringify({
      success: true,
      model: model
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleModelsByCategory(req: Request) {
  const categoryModels: Record<string, AIModelConfig[]> = {}

  for (const [category, modelIds] of Object.entries(MODEL_CATEGORIES)) {
    categoryModels[category] = modelIds
      .map(id => AI_MODEL_REGISTRY[id])
      .filter(model => model && model.status === 'active')
  }

  return new Response(
    JSON.stringify({
      success: true,
      categories: categoryModels,
      total_categories: Object.keys(categoryModels).length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleModelCapabilities(req: Request) {
  const capabilities: Record<string, string[]> = {}

  for (const model of Object.values(AI_MODEL_REGISTRY)) {
    if (model.status === 'active') {
      for (const capability of model.capabilities) {
        if (!capabilities[capability]) {
          capabilities[capability] = []
        }
        capabilities[capability].push(model.model_id)
      }
    }
  }

  return new Response(
    JSON.stringify({
      success: true,
      capabilities: capabilities,
      total_capabilities: Object.keys(capabilities).length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleModelInference(req: Request) {
  const { model_id, input_data, parameters, request_id } = await req.json()

  if (!model_id || input_data === undefined) {
    return new Response(
      JSON.stringify({ error: 'model_id and input_data are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const model = AI_MODEL_REGISTRY[model_id]
  if (!model) {
    return new Response(
      JSON.stringify({ error: `Model ${model_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  if (model.status !== 'active') {
    return new Response(
      JSON.stringify({ error: `Model ${model_id} is not active (status: ${model.status})` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  // Simulate model inference (in production, this would call the actual Python models)
  const startTime = Date.now()
  const results = await simulateModelInference(model, input_data, parameters)
  const processingTime = Date.now() - startTime

  const response: ModelInferenceResponse = {
    request_id: request_id || crypto.randomUUID(),
    model_id: model_id,
    results: results,
    processing_time_ms: processingTime,
    model_version: model.version,
    confidence: results.confidence,
    metadata: {
      model_category: model.category,
      capabilities_used: model.capabilities
    }
  }

  return new Response(
    JSON.stringify({
      success: true,
      ...response
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleBatchInference(req: Request) {
  const { requests } = await req.json()

  if (!Array.isArray(requests) || requests.length === 0) {
    return new Response(
      JSON.stringify({ error: 'requests array is required and must not be empty' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const results = []
  const startTime = Date.now()

  for (const request of requests) {
    const { model_id, input_data, parameters, request_id } = request

    if (!model_id || input_data === undefined) {
      results.push({
        request_id: request_id || crypto.randomUUID(),
        error: 'model_id and input_data are required',
        success: false
      })
      continue
    }

    const model = AI_MODEL_REGISTRY[model_id]
    if (!model || model.status !== 'active') {
      results.push({
        request_id: request_id || crypto.randomUUID(),
        error: `Model ${model_id} not found or not active`,
        success: false
      })
      continue
    }

    try {
      const inferenceResults = await simulateModelInference(model, input_data, parameters)
      results.push({
        request_id: request_id || crypto.randomUUID(),
        model_id: model_id,
        results: inferenceResults,
        model_version: model.version,
        success: true
      })
    } catch (error) {
      results.push({
        request_id: request_id || crypto.randomUUID(),
        error: error.message,
        success: false
      })
    }
  }

  const totalProcessingTime = Date.now() - startTime

  return new Response(
    JSON.stringify({
      success: true,
      batch_results: results,
      total_requests: requests.length,
      successful_requests: results.filter(r => r.success).length,
      failed_requests: results.filter(r => !r.success).length,
      total_processing_time_ms: totalProcessingTime
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleRecommendModels(req: Request) {
  const { task_description, input_types, desired_outputs, max_recommendations = 5 } = await req.json()

  if (!task_description) {
    return new Response(
      JSON.stringify({ error: 'task_description is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  // Simple recommendation based on task description keywords and input/output matching
  const recommendations = []
  const keywords = task_description.toLowerCase().split(/\s+/)

  for (const model of Object.values(AI_MODEL_REGISTRY)) {
    if (model.status !== 'active') continue

    let score = 0

    // Score based on description match
    const modelDescription = model.description.toLowerCase()
    for (const keyword of keywords) {
      if (modelDescription.includes(keyword)) {
        score += 2
      }
    }

    // Score based on capability match
    for (const keyword of keywords) {
      for (const capability of model.capabilities) {
        if (capability.toLowerCase().includes(keyword)) {
          score += 3
        }
      }
    }

    // Score based on input type match
    if (input_types && Array.isArray(input_types)) {
      for (const inputType of input_types) {
        if (model.input_types.includes(inputType)) {
          score += 4
        }
      }
    }

    // Score based on output type match
    if (desired_outputs && Array.isArray(desired_outputs)) {
      for (const outputType of desired_outputs) {
        if (model.output_types.includes(outputType)) {
          score += 4
        }
      }
    }

    if (score > 0) {
      recommendations.push({
        model: model,
        relevance_score: score,
        match_reasons: []
      })
    }
  }

  // Sort by relevance score and limit results
  recommendations.sort((a, b) => b.relevance_score - a.relevance_score)
  const topRecommendations = recommendations.slice(0, max_recommendations)

  return new Response(
    JSON.stringify({
      success: true,
      task_description,
      recommendations: topRecommendations.map(rec => ({
        model_id: rec.model.model_id,
        model_name: rec.model.model_name,
        category: rec.model.category,
        description: rec.model.description,
        capabilities: rec.model.capabilities,
        relevance_score: rec.relevance_score,
        input_types: rec.model.input_types,
        output_types: rec.model.output_types
      })),
      total_recommendations: topRecommendations.length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleCompatibleModels(req: Request) {
  const { output_requirements, input_data_type } = await req.json()

  const compatibleModels = Object.values(AI_MODEL_REGISTRY).filter(model => {
    if (model.status !== 'active') return false

    // Check input compatibility
    if (input_data_type && !model.input_types.includes(input_data_type)) {
      return false
    }

    // Check output compatibility
    if (output_requirements && Array.isArray(output_requirements)) {
      return output_requirements.some(req => model.output_types.includes(req))
    }

    return true
  })

  return new Response(
    JSON.stringify({
      success: true,
      compatible_models: compatibleModels.map(model => ({
        model_id: model.model_id,
        model_name: model.model_name,
        category: model.category,
        input_types: model.input_types,
        output_types: model.output_types,
        capabilities: model.capabilities
      })),
      total_compatible: compatibleModels.length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// Simulation function for model inference (replace with actual model calls in production)
async function simulateModelInference(model: AIModelConfig, inputData: any, parameters: any = {}) {
  // Simulate processing delay based on model complexity
  const processingDelay = Math.random() * 500 + 100
  await new Promise(resolve => setTimeout(resolve, processingDelay))

  // Generate realistic mock results based on model category
  switch (model.category) {
    case 'action_recognition':
      return {
        detected_actions: ['walking', 'jumping', 'dancing'],
        confidence: Math.random() * 0.3 + 0.7,
        temporal_segments: [
          { start: 0, end: 5, action: 'walking', confidence: 0.85 },
          { start: 5, end: 12, action: 'dancing', confidence: 0.92 }
        ]
      }

    case 'audio_intelligence':
      return {
        audio_features: {
          tempo: 120 + Math.random() * 60,
          key: 'C major',
          energy: Math.random(),
          valence: Math.random()
        },
        trend_score: Math.random(),
        copyright_status: 'clear',
        confidence: Math.random() * 0.2 + 0.8
      }

    case 'patterns':
      return {
        detected_patterns: ['hook_pattern', 'emotional_arc', 'viral_trigger'],
        viral_score: Math.random() * 0.5 + 0.5,
        pattern_confidence: Math.random() * 0.3 + 0.7,
        optimization_suggestions: [
          'Enhance hook in first 3 seconds',
          'Add emotional peak at 15-second mark'
        ]
      }

    case 'face_emotion':
      return {
        faces_detected: Math.floor(Math.random() * 3) + 1,
        emotions: [
          { emotion: 'joy', confidence: Math.random() * 0.3 + 0.7 },
          { emotion: 'surprise', confidence: Math.random() * 0.2 + 0.6 }
        ],
        dominant_emotion: 'joy',
        confidence: Math.random() * 0.2 + 0.8
      }

    case 'object_detection':
      return {
        objects: [
          { class: 'person', confidence: 0.95, bbox: [100, 100, 200, 300] },
          { class: 'car', confidence: 0.82, bbox: [300, 150, 500, 350] }
        ],
        total_objects: 2,
        confidence: Math.random() * 0.2 + 0.8
      }

    case 'quality_prediction':
      return {
        quality_score: Math.random() * 0.4 + 0.6,
        success_probability: Math.random() * 0.3 + 0.5,
        improvement_areas: ['audio_quality', 'visual_composition', 'pacing'],
        confidence: Math.random() * 0.2 + 0.8
      }

    default:
      return {
        processed: true,
        result_type: model.category,
        confidence: Math.random() * 0.3 + 0.7,
        processing_metadata: {
          model_used: model.model_id,
          parameters_applied: parameters
        }
      }
  }
}