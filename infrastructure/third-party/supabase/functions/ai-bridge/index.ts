import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// AI Systems Bridge Configuration - All 52 Systems
const AI_SYSTEMS_CONFIG = {
  core: {
    intake: { name: 'Intelligent Video Intake System', endpoint: '/ai/intake', timeout: 30000 },
    clip_selection: { name: 'Intelligent Clip Selector', endpoint: '/ai/clip-selection', timeout: 45000 },
    face_emotion: { name: 'Face Emotion Intelligence System', endpoint: '/ai/face-emotion', timeout: 35000 },
    pattern_recognition: { name: 'Synchronized Pattern Recognition', endpoint: '/ai/pattern-recognition', timeout: 40000 },
    audio_intelligence: { name: 'Audio Intelligence System', endpoint: '/ai/audio-intelligence', timeout: 30000 }
  },
  analysis: {
    visual_learning: { name: 'Visual Learning AI System', endpoint: '/ai/visual-learning', timeout: 35000 },
    quality_prediction: { name: 'Quality Prediction System', endpoint: '/ai/quality-prediction', timeout: 25000 },
    platform_intelligence: { name: 'Platform Intelligence System', endpoint: '/ai/platform-intelligence', timeout: 20000 },
    viral_intelligence: { name: 'Viral Intelligence System', endpoint: '/ai/viral-intelligence', timeout: 30000 },
    transcription: { name: 'Contextual Transcription System', endpoint: '/ai/transcription', timeout: 60000 }
  },
  audio: {
    sound_effect_impact: { name: 'Sound Effect Impact Analyzer', endpoint: '/ai/sound-effect-impact', timeout: 25000 },
    music_sync: { name: 'Music Movement Sync System', endpoint: '/ai/music-sync', timeout: 30000 },
    voice_pattern: { name: 'Voice Pattern Analyzer', endpoint: '/ai/voice-pattern', timeout: 25000 },
    audio_trend: { name: 'Audio Trend Detection', endpoint: '/ai/audio-trend', timeout: 30000 },
    loop_point: { name: 'Loop Point Detector', endpoint: '/ai/loop-point', timeout: 20000 }
  },
  visual: {
    brand_consistency: { name: 'Brand Consistency Checker', endpoint: '/ai/brand-consistency', timeout: 25000 },
    visual_appeal: { name: 'Visual Appeal Optimizer', endpoint: '/ai/visual-appeal', timeout: 30000 },
    color_analysis: { name: 'Color Harmony Analyzer', endpoint: '/ai/color-analysis', timeout: 20000 },
    composition: { name: 'Composition Analysis System', endpoint: '/ai/composition', timeout: 25000 },
    lighting: { name: 'Lighting Quality Assessor', endpoint: '/ai/lighting', timeout: 20000 }
  },
  engagement: {
    engagement_predictor: { name: 'Engagement Prediction Engine', endpoint: '/ai/engagement-predictor', timeout: 35000 },
    emotion_matcher: { name: 'Speech Emotion Matcher', endpoint: '/ai/emotion-matcher', timeout: 30000 },
    hook_detector: { name: 'Hook Effectiveness Detector', endpoint: '/ai/hook-detector', timeout: 25000 },
    retention_analyzer: { name: 'Retention Point Analyzer', endpoint: '/ai/retention-analyzer', timeout: 35000 },
    call_to_action: { name: 'Call-to-Action Optimizer', endpoint: '/ai/call-to-action', timeout: 20000 }
  },
  platform: {
    tiktok_optimizer: { name: 'TikTok Format Optimizer', endpoint: '/ai/tiktok-optimizer', timeout: 25000 },
    youtube_optimizer: { name: 'YouTube SEO Optimizer', endpoint: '/ai/youtube-optimizer', timeout: 30000 },
    instagram_optimizer: { name: 'Instagram Story Optimizer', endpoint: '/ai/instagram-optimizer', timeout: 25000 },
    twitter_optimizer: { name: 'Twitter Video Optimizer', endpoint: '/ai/twitter-optimizer', timeout: 20000 },
    linkedin_optimizer: { name: 'LinkedIn Professional Optimizer', endpoint: '/ai/linkedin-optimizer', timeout: 25000 }
  },
  content: {
    story_arc: { name: 'Story Arc Detection System', endpoint: '/ai/story-arc', timeout: 35000 },
    pacing_analyzer: { name: 'Content Pacing Analyzer', endpoint: '/ai/pacing-analyzer', timeout: 30000 },
    theme_detector: { name: 'Theme & Topic Detector', endpoint: '/ai/theme-detector', timeout: 25000 },
    trend_alignment: { name: 'Trend Alignment Checker', endpoint: '/ai/trend-alignment', timeout: 30000 },
    authenticity: { name: 'Authenticity Assessment', endpoint: '/ai/authenticity', timeout: 25000 }
  },
  technical: {
    video_quality: { name: 'Video Quality Assessor', endpoint: '/ai/video-quality', timeout: 30000 },
    compression: { name: 'Compression Optimizer', endpoint: '/ai/compression', timeout: 25000 },
    resolution: { name: 'Resolution Enhancement', endpoint: '/ai/resolution', timeout: 35000 },
    frame_rate: { name: 'Frame Rate Optimizer', endpoint: '/ai/frame-rate', timeout: 25000 },
    bitrate: { name: 'Bitrate Analysis System', endpoint: '/ai/bitrate', timeout: 20000 }
  },
  intelligence: {
    sentiment_analysis: { name: 'Sentiment Analysis Engine', endpoint: '/ai/sentiment-analysis', timeout: 30000 },
    context_understanding: { name: 'Context Understanding AI', endpoint: '/ai/context-understanding', timeout: 40000 },
    cultural_analysis: { name: 'Cultural Relevance Analyzer', endpoint: '/ai/cultural-analysis', timeout: 35000 },
    demographic_targeting: { name: 'Demographic Targeting AI', endpoint: '/ai/demographic-targeting', timeout: 30000 },
    competitor_analysis: { name: 'Competitor Content Analyzer', endpoint: '/ai/competitor-analysis', timeout: 45000 }
  },
  optimization: {
    batch_coordinator: { name: 'Batch Processing Coordinator', endpoint: '/ai/batch-coordinator', timeout: 20000 },
    resource_allocator: { name: 'Resource Allocation Manager', endpoint: '/ai/resource-allocator', timeout: 15000 },
    gpu_accelerator: { name: 'GPU Video Accelerator', endpoint: '/ai/gpu-accelerator', timeout: 40000 },
    cache_optimizer: { name: 'Cache Optimization System', endpoint: '/ai/cache-optimizer', timeout: 15000 },
    load_balancer: { name: 'AI Load Balancing System', endpoint: '/ai/load-balancer', timeout: 10000 }
  },
  export: {
    export_engine: { name: 'Platform Export Engine', endpoint: '/ai/export-engine', timeout: 60000 },
    thumbnail_generator: { name: 'Thumbnail Generation AI', endpoint: '/ai/thumbnail-generator', timeout: 25000 }
  }
}

interface AIBridgeRequest {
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

interface AISystemResult {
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

interface AIBridgeResponse {
  request_id: string
  video_id: string
  processing_status: 'completed' | 'partial' | 'failed'
  total_processing_time_ms: number
  systems_processed: number
  systems_successful: number
  systems_failed: number
  overall_confidence: number
  system_results: AISystemResult[]
  performance_metrics: {
    throughput_systems_per_second: number
    average_system_time_ms: number
    total_memory_usage_mb: number
    peak_gpu_utilization: number
  }
  errors: string[]
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  const supabase = createClient(
    Deno.env.get('SUPABASE_URL') ?? '',
    Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
  )

  try {
    const { action, ...requestData } = await req.json()

    switch (action) {
      case 'process_video':
        return await processVideoThroughAISystems(supabase, requestData as AIBridgeRequest)
      
      case 'get_system_health':
        return await getAISystemsHealth(supabase)
      
      case 'test_system':
        return await testIndividualSystem(supabase, requestData.system_id, requestData.test_payload)
      
      case 'batch_process':
        return await batchProcessVideos(supabase, requestData.video_batch)
      
      case 'stream_process':
        return await streamProcessVideo(supabase, requestData as AIBridgeRequest)
      
      default:
        throw new Error(`Unknown action: ${action}`)
    }

  } catch (error) {
    console.error('AI Bridge error:', error)
    
    return new Response(
      JSON.stringify({ 
        error: error.message,
        timestamp: new Date().toISOString()
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }
})

async function processVideoThroughAISystems(supabase: any, request: AIBridgeRequest): Promise<Response> {
  const startTime = Date.now()
  const request_id = crypto.randomUUID()

  // Get all systems to run
  const systemsToRun = request.systems_to_run || getAllSystemIds()
  const results: AISystemResult[] = []
  const errors: string[] = []
  
  // Update video processing status to 'processing'
  await updateVideoProcessingStatus(supabase, request.video_id, 'processing', 0)

  console.log(`AI Bridge: Processing video ${request.video_id} with ${systemsToRun.length} systems`)

  // Determine processing strategy
  const parallelExecution = request.processing_config?.parallel_execution !== false
  const maxConcurrent = request.processing_config?.max_concurrent_systems || 8
  const streamingResponse = request.processing_config?.streaming_response || false

  if (parallelExecution) {
    // Process systems in parallel batches
    const systemBatches = chunkArray(systemsToRun, maxConcurrent)
    
    for (let batchIndex = 0; batchIndex < systemBatches.length; batchIndex++) {
      const batch = systemBatches[batchIndex]
      console.log(`Processing batch ${batchIndex + 1}/${systemBatches.length}: ${batch.join(', ')}`)
      
      const batchPromises = batch.map(systemId => 
        processIndividualSystem(supabase, request.video_id, request.video_path, systemId, request.processing_config?.timeout_override)
      )
      
      const batchResults = await Promise.allSettled(batchPromises)
      
      batchResults.forEach((result, index) => {
        const systemId = batch[index]
        if (result.status === 'fulfilled') {
          results.push(result.value)
        } else {
          console.error(`System ${systemId} failed:`, result.reason)
          errors.push(`${systemId}: ${result.reason.message}`)
          results.push({
            system_id: systemId,
            system_name: getSystemName(systemId),
            status: 'failed',
            processing_time_ms: 0,
            results: null,
            error_message: result.reason.message
          })
        }
      })
      
      // Update progress after each batch
      const progress = Math.round(((batchIndex + 1) / systemBatches.length) * 100)
      await updateVideoProcessingStatus(supabase, request.video_id, 'processing', progress)
      
      // Stream progress if enabled
      if (streamingResponse && request.callback_url) {
        await sendProgressUpdate(request.callback_url, {
          video_id: request.video_id,
          progress_percentage: progress,
          batch_completed: batchIndex + 1,
          total_batches: systemBatches.length,
          completed_systems: results.filter(r => r.status === 'completed').length
        })
      }
    }
  } else {
    // Process systems sequentially
    for (let i = 0; i < systemsToRun.length; i++) {
      const systemId = systemsToRun[i]
      console.log(`Processing system ${i + 1}/${systemsToRun.length}: ${systemId}`)
      
      try {
        const result = await processIndividualSystem(
          supabase, 
          request.video_id, 
          request.video_path, 
          systemId, 
          request.processing_config?.timeout_override
        )
        results.push(result)
      } catch (error) {
        console.error(`System ${systemId} failed:`, error)
        errors.push(`${systemId}: ${error.message}`)
        results.push({
          system_id: systemId,
          system_name: getSystemName(systemId),
          status: 'failed',
          processing_time_ms: 0,
          results: null,
          error_message: error.message
        })
      }
      
      // Update progress
      const progress = Math.round(((i + 1) / systemsToRun.length) * 100)
      await updateVideoProcessingStatus(supabase, request.video_id, 'processing', progress)
    }
  }

  const totalTime = Date.now() - startTime
  const successfulSystems = results.filter(r => r.status === 'completed').length
  const failedSystems = results.filter(r => r.status === 'failed').length
  
  // Calculate overall metrics
  const overallConfidence = results
    .filter(r => r.confidence_score !== undefined)
    .reduce((sum, r) => sum + (r.confidence_score || 0), 0) / 
    results.filter(r => r.confidence_score !== undefined).length || 0

  const totalMemoryUsage = results.reduce((sum, r) => sum + (r.memory_usage_mb || 0), 0)
  const peakGpuUtilization = Math.max(...results.map(r => r.gpu_utilization || 0))
  const averageSystemTime = results.reduce((sum, r) => sum + r.processing_time_ms, 0) / results.length

  // Determine final status
  const finalStatus = failedSystems === 0 ? 'completed' : 
                     successfulSystems > 0 ? 'partial' : 'failed'

  // Update final processing status
  await updateVideoProcessingStatus(supabase, request.video_id, finalStatus, 100)

  const response: AIBridgeResponse = {
    request_id,
    video_id: request.video_id,
    processing_status: finalStatus,
    total_processing_time_ms: totalTime,
    systems_processed: results.length,
    systems_successful: successfulSystems,
    systems_failed: failedSystems,
    overall_confidence: overallConfidence,
    system_results: results,
    performance_metrics: {
      throughput_systems_per_second: results.length / (totalTime / 1000),
      average_system_time_ms: averageSystemTime,
      total_memory_usage_mb: totalMemoryUsage,
      peak_gpu_utilization: peakGpuUtilization
    },
    errors
  }

  console.log(`AI Bridge: Completed processing for video ${request.video_id} - ${successfulSystems}/${results.length} systems successful`)

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function processIndividualSystem(
  supabase: any,
  video_id: string, 
  video_path: string, 
  system_id: string,
  timeout_override?: number
): Promise<AISystemResult> {
  const systemConfig = findSystemConfig(system_id)
  if (!systemConfig) {
    throw new Error(`System ${system_id} not found in configuration`)
  }

  const startTime = Date.now()
  
  // Update system status to 'processing'
  await updateAISystemStatus(supabase, video_id, system_id, {
    status: 'processing',
    progress: 0,
    started_at: new Date().toISOString()
  })

  try {
    // Get AI service base URL with environment detection
    const isDocker = Deno.env.get('DOCKER_CONTAINER') === 'true'
    const aiServiceUrl = isDocker 
      ? (Deno.env.get('AI_SERVICE_INTERNAL_URL') || 'http://ai-orchestrator:8001')
      : (Deno.env.get('AI_SERVICE_URL') || 'http://vcom-tunnel:8001')
    const timeout = timeout_override || systemConfig.timeout

    // Prepare request payload
    const payload = {
      video_id,
      video_path,
      system_id,
      processing_config: {
        enable_caching: true,
        optimize_performance: true,
        detailed_analysis: true
      }
    }

    console.log(`Calling AI system ${system_id} at ${aiServiceUrl}${systemConfig.endpoint}`)

    // Call AI system with timeout
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), timeout)

    const response = await fetch(`${aiServiceUrl}${systemConfig.endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${Deno.env.get('AI_SERVICE_TOKEN') || 'default-token'}`
      },
      body: JSON.stringify(payload),
      signal: controller.signal
    })

    clearTimeout(timeoutId)

    if (!response.ok) {
      throw new Error(`AI system ${system_id} returned ${response.status}: ${response.statusText}`)
    }

    const result = await response.json()
    const processingTime = Date.now() - startTime

    // Update system status to 'completed'
    await updateAISystemStatus(supabase, video_id, system_id, {
      status: 'completed',
      progress: 100,
      confidence_score: result.confidence_score || 0.8,
      processing_time_ms: processingTime,
      results_preview: result,
      completed_at: new Date().toISOString()
    })

    return {
      system_id,
      system_name: systemConfig.name,
      status: 'completed',
      processing_time_ms: processingTime,
      confidence_score: result.confidence_score || 0.8,
      results: result,
      memory_usage_mb: result.memory_usage_mb,
      gpu_utilization: result.gpu_utilization
    }

  } catch (error) {
    const processingTime = Date.now() - startTime
    
    // Update system status to 'failed'
    await updateAISystemStatus(supabase, video_id, system_id, {
      status: 'failed',
      progress: 0,
      error_message: error.message,
      processing_time_ms: processingTime
    })

    if (error.name === 'AbortError') {
      return {
        system_id,
        system_name: systemConfig.name,
        status: 'timeout',
        processing_time_ms: processingTime,
        results: null,
        error_message: `System timed out after ${timeout}ms`
      }
    }

    return {
      system_id,
      system_name: systemConfig.name,
      status: 'failed',
      processing_time_ms: processingTime,
      results: null,
      error_message: error.message
    }
  }
}

async function updateVideoProcessingStatus(supabase: any, video_id: string, status: string, progress: number) {
  const { error } = await supabase
    .from('video_processing_status')
    .upsert({
      video_id,
      status,
      progress_percentage: progress,
      updated_at: new Date().toISOString()
    })

  if (error) {
    console.error('Error updating video processing status:', error)
  }
}

async function updateAISystemStatus(supabase: any, video_id: string, system_id: string, updates: any) {
  const systemConfig = findSystemConfig(system_id)
  
  const { error } = await supabase
    .from('ai_systems_status')
    .upsert({
      video_id,
      system_id,
      system_name: systemConfig?.name || system_id,
      ...updates,
      last_updated: new Date().toISOString()
    })

  if (error) {
    console.error(`Error updating AI system status for ${system_id}:`, error)
  }
}

async function getAISystemsHealth(supabase: any): Promise<Response> {
  const { data: healthData } = await supabase
    .from('ai_systems_health')
    .select('*')
    .order('system_id')

  const systemsHealth = getAllSystemIds().map(systemId => {
    const health = healthData?.find(h => h.system_id === systemId)
    const config = findSystemConfig(systemId)
    
    return {
      system_id: systemId,
      system_name: config?.name || systemId,
      category: getSystemCategory(systemId),
      status: health?.status || 'unknown',
      last_check: health?.last_check,
      response_time_ms: health?.response_time_ms,
      error_rate: health?.error_rate || 0,
      endpoint: config?.endpoint
    }
  })

  const summary = {
    total_systems: systemsHealth.length,
    healthy_systems: systemsHealth.filter(s => s.status === 'healthy').length,
    degraded_systems: systemsHealth.filter(s => s.status === 'degraded').length,
    unhealthy_systems: systemsHealth.filter(s => s.status === 'unhealthy').length,
    unknown_systems: systemsHealth.filter(s => s.status === 'unknown').length
  }

  return new Response(
    JSON.stringify({
      summary,
      systems: systemsHealth,
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function testIndividualSystem(supabase: any, system_id: string, test_payload: any): Promise<Response> {
  try {
    const result = await processIndividualSystem(
      supabase,
      'test-video-id',
      '/test/video.mp4',
      system_id
    )

    return new Response(
      JSON.stringify({
        success: true,
        system_id,
        test_result: result,
        timestamp: new Date().toISOString()
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  } catch (error) {
    return new Response(
      JSON.stringify({
        success: false,
        system_id,
        error: error.message,
        timestamp: new Date().toISOString()
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  }
}

async function batchProcessVideos(supabase: any, videoBatch: any[]): Promise<Response> {
  const results = []
  
  for (const videoRequest of videoBatch) {
    try {
      const response = await processVideoThroughAISystems(supabase, videoRequest)
      const result = await response.json()
      results.push({ video_id: videoRequest.video_id, success: true, result })
    } catch (error) {
      results.push({ 
        video_id: videoRequest.video_id, 
        success: false, 
        error: error.message 
      })
    }
  }

  return new Response(
    JSON.stringify({
      batch_id: crypto.randomUUID(),
      processed_count: results.length,
      successful_count: results.filter(r => r.success).length,
      failed_count: results.filter(r => !r.success).length,
      results,
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function streamProcessVideo(supabase: any, request: AIBridgeRequest): Promise<Response> {
  // For streaming, we'll return immediately and process asynchronously
  const request_id = crypto.randomUUID()
  
  // Start processing asynchronously
  processVideoThroughAISystems(supabase, {
    ...request,
    processing_config: {
      ...request.processing_config,
      streaming_response: true
    }
  }).catch(error => {
    console.error('Async processing error:', error)
  })

  return new Response(
    JSON.stringify({
      request_id,
      status: 'processing_started',
      video_id: request.video_id,
      estimated_completion_time: new Date(Date.now() + (60 * 1000)).toISOString(), // 1 minute estimate
      real_time_channel: `ai-processing-${request.video_id}`,
      callback_url: request.callback_url
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function sendProgressUpdate(callbackUrl: string, progress: any) {
  try {
    await fetch(callbackUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(progress)
    })
  } catch (error) {
    console.error('Error sending progress update:', error)
  }
}

// Utility functions
function getAllSystemIds(): string[] {
  const allSystems = []
  for (const category of Object.values(AI_SYSTEMS_CONFIG)) {
    allSystems.push(...Object.keys(category))
  }
  return allSystems
}

function findSystemConfig(system_id: string) {
  for (const category of Object.values(AI_SYSTEMS_CONFIG)) {
    if (category[system_id as keyof typeof category]) {
      return category[system_id as keyof typeof category]
    }
  }
  return null
}

function getSystemName(system_id: string): string {
  const config = findSystemConfig(system_id)
  return config?.name || system_id
}

function getSystemCategory(system_id: string): string {
  for (const [categoryName, systems] of Object.entries(AI_SYSTEMS_CONFIG)) {
    if (systems[system_id as keyof typeof systems]) {
      return categoryName
    }
  }
  return 'unknown'
}

function chunkArray<T>(array: T[], chunkSize: number): T[][] {
  const chunks = []
  for (let i = 0; i < array.length; i += chunkSize) {
    chunks.push(array.slice(i, i + chunkSize))
  }
  return chunks
}