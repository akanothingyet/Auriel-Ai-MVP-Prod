import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface VideoProcessingStatus {
  video_id: string
  status: 'queued' | 'processing' | 'completed' | 'failed' | 'partial'
  progress_percentage: number
  current_stage: string
  processing_stages: ProcessingStage[]
  ai_systems_status: AISystemStatus[]
  performance_metrics: PerformanceMetrics
  error_messages?: string[]
  estimated_completion_time?: number
  started_at?: string
  updated_at: string
}

interface ProcessingStage {
  stage_id: string
  stage_name: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  start_time?: string
  completion_time?: string
  ai_systems_involved: string[]
  dependencies?: string[]
}

interface AISystemStatus {
  system_id: string
  system_name: string
  status: 'idle' | 'processing' | 'completed' | 'failed' | 'skipped'
  progress: number
  confidence_score?: number
  processing_time_ms?: number
  error_message?: string
  results_preview?: any
  memory_usage?: number
  gpu_utilization?: number
  last_updated: string
}

interface PerformanceMetrics {
  total_processing_time_ms: number
  queue_wait_time_ms: number
  active_systems_count: number
  completed_systems_count: number
  failed_systems_count: number
  average_confidence_score: number
  memory_usage_mb: number
  gpu_utilization_percent: number
  throughput_videos_per_hour: number
}

// 52 AI Systems Configuration
const AI_SYSTEMS = [
  // Core Processing Systems
  { id: 'intake', name: 'Intelligent Video Intake System', category: 'core' },
  { id: 'clip_selection', name: 'Intelligent Clip Selector', category: 'core' },
  { id: 'face_emotion', name: 'Face Emotion Intelligence System', category: 'core' },
  { id: 'pattern_recognition', name: 'Synchronized Pattern Recognition', category: 'core' },
  { id: 'audio_intelligence', name: 'Audio Intelligence System', category: 'core' },
  
  // AI/ML Analysis Systems
  { id: 'visual_learning', name: 'Visual Learning AI System', category: 'analysis' },
  { id: 'quality_prediction', name: 'Quality Prediction System', category: 'analysis' },
  { id: 'platform_intelligence', name: 'Platform Intelligence System', category: 'analysis' },
  { id: 'viral_intelligence', name: 'Viral Intelligence System', category: 'analysis' },
  { id: 'transcription', name: 'Contextual Transcription System', category: 'analysis' },
  
  // Advanced Audio Systems
  { id: 'sound_effect_impact', name: 'Sound Effect Impact Analyzer', category: 'audio' },
  { id: 'music_sync', name: 'Music Movement Sync System', category: 'audio' },
  { id: 'voice_pattern', name: 'Voice Pattern Analyzer', category: 'audio' },
  { id: 'audio_trend', name: 'Audio Trend Detection', category: 'audio' },
  { id: 'loop_point', name: 'Loop Point Detector', category: 'audio' },
  
  // Visual Enhancement Systems
  { id: 'brand_consistency', name: 'Brand Consistency Checker', category: 'visual' },
  { id: 'visual_appeal', name: 'Visual Appeal Optimizer', category: 'visual' },
  { id: 'color_analysis', name: 'Color Harmony Analyzer', category: 'visual' },
  { id: 'composition', name: 'Composition Analysis System', category: 'visual' },
  { id: 'lighting', name: 'Lighting Quality Assessor', category: 'visual' },
  
  // Engagement Systems
  { id: 'engagement_predictor', name: 'Engagement Prediction Engine', category: 'engagement' },
  { id: 'emotion_matcher', name: 'Speech Emotion Matcher', category: 'engagement' },
  { id: 'hook_detector', name: 'Hook Effectiveness Detector', category: 'engagement' },
  { id: 'retention_analyzer', name: 'Retention Point Analyzer', category: 'engagement' },
  { id: 'call_to_action', name: 'Call-to-Action Optimizer', category: 'engagement' },
  
  // Platform-Specific Systems
  { id: 'tiktok_optimizer', name: 'TikTok Format Optimizer', category: 'platform' },
  { id: 'youtube_optimizer', name: 'YouTube SEO Optimizer', category: 'platform' },
  { id: 'instagram_optimizer', name: 'Instagram Story Optimizer', category: 'platform' },
  { id: 'twitter_optimizer', name: 'Twitter Video Optimizer', category: 'platform' },
  { id: 'linkedin_optimizer', name: 'LinkedIn Professional Optimizer', category: 'platform' },
  
  // Content Intelligence Systems
  { id: 'story_arc', name: 'Story Arc Detection System', category: 'content' },
  { id: 'pacing_analyzer', name: 'Content Pacing Analyzer', category: 'content' },
  { id: 'theme_detector', name: 'Theme & Topic Detector', category: 'content' },
  { id: 'trend_alignment', name: 'Trend Alignment Checker', category: 'content' },
  { id: 'authenticity', name: 'Authenticity Assessment', category: 'content' },
  
  // Technical Quality Systems
  { id: 'video_quality', name: 'Video Quality Assessor', category: 'technical' },
  { id: 'compression', name: 'Compression Optimizer', category: 'technical' },
  { id: 'resolution', name: 'Resolution Enhancement', category: 'technical' },
  { id: 'frame_rate', name: 'Frame Rate Optimizer', category: 'technical' },
  { id: 'bitrate', name: 'Bitrate Analysis System', category: 'technical' },
  
  // Advanced Intelligence Systems
  { id: 'sentiment_analysis', name: 'Sentiment Analysis Engine', category: 'intelligence' },
  { id: 'context_understanding', name: 'Context Understanding AI', category: 'intelligence' },
  { id: 'cultural_analysis', name: 'Cultural Relevance Analyzer', category: 'intelligence' },
  { id: 'demographic_targeting', name: 'Demographic Targeting AI', category: 'intelligence' },
  { id: 'competitor_analysis', name: 'Competitor Content Analyzer', category: 'intelligence' },
  
  // Performance & Optimization Systems
  { id: 'batch_coordinator', name: 'Batch Processing Coordinator', category: 'optimization' },
  { id: 'resource_allocator', name: 'Resource Allocation Manager', category: 'optimization' },
  { id: 'gpu_accelerator', name: 'GPU Video Accelerator', category: 'optimization' },
  { id: 'cache_optimizer', name: 'Cache Optimization System', category: 'optimization' },
  { id: 'load_balancer', name: 'AI Load Balancing System', category: 'optimization' },
  
  // Export & Publishing Systems
  { id: 'export_engine', name: 'Platform Export Engine', category: 'export' },
  { id: 'thumbnail_generator', name: 'Thumbnail Generation AI', category: 'export' }
];

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  const supabase = createClient(
    Deno.env.get('SUPABASE_URL') ?? '',
    Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
  )

  try {
    const { action, video_id, user_id, team_id } = await req.json()

    switch (action) {
      case 'get_processing_status':
        return await getProcessingStatus(supabase, video_id)
      
      case 'update_system_status':
        return await updateSystemStatus(supabase, req)
      
      case 'get_real_time_metrics':
        return await getRealTimeMetrics(supabase, team_id)
      
      case 'subscribe_to_processing':
        return await setupProcessingSubscription(supabase, video_id, user_id)
      
      case 'get_ai_systems_health':
        return await getAISystemsHealth(supabase)
      
      default:
        throw new Error(`Unknown action: ${action}`)
    }

  } catch (error) {
    console.error('Realtime processing error:', error)
    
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

async function getProcessingStatus(supabase: any, video_id: string) {
  // Get current processing status from database
  const { data: processing, error: processingError } = await supabase
    .from('video_processing_status')
    .select('*')
    .eq('video_id', video_id)
    .single()

  if (processingError && processingError.code !== 'PGRST116') {
    throw processingError
  }

  // Get AI systems status
  const { data: systemsStatus } = await supabase
    .from('ai_systems_status')
    .select('*')
    .eq('video_id', video_id)
    .order('last_updated', { ascending: false })

  // Get processing stages
  const { data: stages } = await supabase
    .from('processing_stages')
    .select('*')
    .eq('video_id', video_id)
    .order('stage_order')

  const result: VideoProcessingStatus = {
    video_id,
    status: processing?.status || 'queued',
    progress_percentage: processing?.progress_percentage || 0,
    current_stage: processing?.current_stage || 'intake',
    processing_stages: stages || [],
    ai_systems_status: systemsStatus || [],
    performance_metrics: {
      total_processing_time_ms: processing?.total_processing_time_ms || 0,
      queue_wait_time_ms: processing?.queue_wait_time_ms || 0,
      active_systems_count: systemsStatus?.filter(s => s.status === 'processing').length || 0,
      completed_systems_count: systemsStatus?.filter(s => s.status === 'completed').length || 0,
      failed_systems_count: systemsStatus?.filter(s => s.status === 'failed').length || 0,
      average_confidence_score: calculateAverageConfidence(systemsStatus),
      memory_usage_mb: processing?.memory_usage_mb || 0,
      gpu_utilization_percent: processing?.gpu_utilization_percent || 0,
      throughput_videos_per_hour: 0 // Calculate based on recent completions
    },
    error_messages: processing?.error_messages || [],
    estimated_completion_time: processing?.estimated_completion_time,
    started_at: processing?.started_at,
    updated_at: processing?.updated_at || new Date().toISOString()
  }

  return new Response(
    JSON.stringify(result),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function updateSystemStatus(supabase: any, req: Request) {
  const { 
    video_id, 
    system_id, 
    status, 
    progress, 
    confidence_score, 
    processing_time_ms,
    error_message,
    results_preview,
    memory_usage,
    gpu_utilization 
  } = await req.json()

  // Update AI system status
  const { error: systemError } = await supabase
    .from('ai_systems_status')
    .upsert({
      video_id,
      system_id,
      system_name: AI_SYSTEMS.find(s => s.system_id === system_id)?.name || system_id,
      status,
      progress,
      confidence_score,
      processing_time_ms,
      error_message,
      results_preview,
      memory_usage,
      gpu_utilization,
      last_updated: new Date().toISOString()
    })

  if (systemError) throw systemError

  // Update overall video processing status
  await updateOverallProcessingStatus(supabase, video_id)

  // Trigger real-time notifications
  await triggerRealTimeUpdate(supabase, video_id, {
    type: 'system_status_update',
    system_id,
    status,
    progress,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({ success: true }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function updateOverallProcessingStatus(supabase: any, video_id: string) {
  // Get all system statuses for this video
  const { data: systems } = await supabase
    .from('ai_systems_status')
    .select('*')
    .eq('video_id', video_id)

  if (!systems || systems.length === 0) return

  const totalSystems = AI_SYSTEMS.length
  const completedSystems = systems.filter(s => s.status === 'completed').length
  const failedSystems = systems.filter(s => s.status === 'failed').length
  const processingSystems = systems.filter(s => s.status === 'processing').length

  let overallStatus = 'processing'
  let progressPercentage = (completedSystems / totalSystems) * 100

  if (completedSystems === totalSystems) {
    overallStatus = 'completed'
    progressPercentage = 100
  } else if (failedSystems > 0 && processingSystems === 0) {
    overallStatus = failedSystems === totalSystems ? 'failed' : 'partial'
  } else if (completedSystems === 0 && processingSystems === 0) {
    overallStatus = 'queued'
    progressPercentage = 0
  }

  // Update video processing status
  const { error } = await supabase
    .from('video_processing_status')
    .upsert({
      video_id,
      status: overallStatus,
      progress_percentage: Math.round(progressPercentage),
      current_stage: getCurrentStage(systems),
      total_processing_time_ms: systems.reduce((sum, s) => sum + (s.processing_time_ms || 0), 0),
      memory_usage_mb: Math.max(...systems.map(s => s.memory_usage || 0)),
      gpu_utilization_percent: Math.max(...systems.map(s => s.gpu_utilization || 0)),
      error_messages: systems.filter(s => s.error_message).map(s => s.error_message),
      updated_at: new Date().toISOString()
    })

  if (error) console.error('Error updating overall status:', error)
}

async function getRealTimeMetrics(supabase: any, team_id?: string) {
  // Get system-wide processing metrics
  const { data: activeProcessing } = await supabase
    .from('video_processing_status')
    .select('*')
    .in('status', ['queued', 'processing'])

  const { data: recentlyCompleted } = await supabase
    .from('video_processing_status')
    .select('*')
    .eq('status', 'completed')
    .gte('updated_at', new Date(Date.now() - 3600000).toISOString()) // Last hour

  const { data: systemHealth } = await supabase
    .from('ai_systems_health')
    .select('*')
    .order('last_check', { ascending: false })
    .limit(52)

  const metrics = {
    active_processing_count: activeProcessing?.length || 0,
    queued_videos: activeProcessing?.filter(v => v.status === 'queued').length || 0,
    processing_videos: activeProcessing?.filter(v => v.status === 'processing').length || 0,
    completed_last_hour: recentlyCompleted?.length || 0,
    average_processing_time: calculateAverageProcessingTime(recentlyCompleted),
    system_health: {
      healthy_systems: systemHealth?.filter(s => s.status === 'healthy').length || 0,
      total_systems: AI_SYSTEMS.length,
      unhealthy_systems: systemHealth?.filter(s => s.status !== 'healthy') || []
    },
    performance_trends: await calculatePerformanceTrends(supabase),
    timestamp: new Date().toISOString()
  }

  return new Response(
    JSON.stringify(metrics),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function setupProcessingSubscription(supabase: any, video_id: string, user_id: string) {
  // Create subscription record for tracking
  const { error } = await supabase
    .from('realtime_subscriptions')
    .upsert({
      user_id,
      video_id,
      subscription_type: 'processing_status',
      created_at: new Date().toISOString(),
      last_ping: new Date().toISOString()
    })

  if (error) throw error

  return new Response(
    JSON.stringify({ 
      success: true, 
      channel: `processing-${video_id}`,
      events: [
        'video_processing_status:UPDATE',
        'ai_systems_status:INSERT',
        'ai_systems_status:UPDATE',
        'processing_stages:UPDATE'
      ]
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function getAISystemsHealth(supabase: any) {
  const { data: systemsHealth } = await supabase
    .from('ai_systems_health')
    .select('*')
    .order('system_id')

  const healthStatus = AI_SYSTEMS.map(system => {
    const health = systemsHealth?.find(h => h.system_id === system.id)
    return {
      ...system,
      status: health?.status || 'unknown',
      last_check: health?.last_check,
      response_time_ms: health?.response_time_ms,
      error_rate: health?.error_rate || 0,
      cpu_usage: health?.cpu_usage || 0,
      memory_usage: health?.memory_usage || 0,
      queue_size: health?.queue_size || 0
    }
  })

  const summary = {
    total_systems: AI_SYSTEMS.length,
    healthy_systems: healthStatus.filter(s => s.status === 'healthy').length,
    degraded_systems: healthStatus.filter(s => s.status === 'degraded').length,
    unhealthy_systems: healthStatus.filter(s => s.status === 'unhealthy').length,
    unknown_systems: healthStatus.filter(s => s.status === 'unknown').length,
    overall_health_percentage: (healthStatus.filter(s => s.status === 'healthy').length / AI_SYSTEMS.length) * 100
  }

  return new Response(
    JSON.stringify({
      summary,
      systems: healthStatus,
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function triggerRealTimeUpdate(supabase: any, video_id: string, payload: any) {
  // Send real-time update through Supabase Realtime
  const { error } = await supabase
    .from('realtime_events')
    .insert({
      video_id,
      event_type: payload.type,
      payload,
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error sending realtime update:', error)
}

// Helper functions
function calculateAverageConfidence(systemsStatus: any[]): number {
  if (!systemsStatus || systemsStatus.length === 0) return 0
  const confidenceScores = systemsStatus
    .map(s => s.confidence_score)
    .filter(s => s !== null && s !== undefined)
  if (confidenceScores.length === 0) return 0
  return confidenceScores.reduce((sum, score) => sum + score, 0) / confidenceScores.length
}

function getCurrentStage(systems: any[]): string {
  const processingSystem = systems.find(s => s.status === 'processing')
  if (processingSystem) return processingSystem.system_name
  
  const completedCount = systems.filter(s => s.status === 'completed').length
  const categories = ['core', 'analysis', 'audio', 'visual', 'engagement', 'platform', 'content', 'technical', 'intelligence', 'optimization', 'export']
  
  for (const category of categories) {
    const categorySystemsCount = AI_SYSTEMS.filter(s => s.category === category).length
    const categoryCompletedCount = systems.filter(s => 
      s.status === 'completed' && 
      AI_SYSTEMS.find(sys => sys.id === s.system_id)?.category === category
    ).length
    
    if (categoryCompletedCount < categorySystemsCount) {
      return `${category} processing`
    }
  }
  
  return 'finalizing'
}

function calculateAverageProcessingTime(videos: any[]): number {
  if (!videos || videos.length === 0) return 0
  const times = videos.map(v => v.total_processing_time_ms).filter(t => t > 0)
  if (times.length === 0) return 0
  return times.reduce((sum, time) => sum + time, 0) / times.length
}

async function calculatePerformanceTrends(supabase: any) {
  // Get processing times over the last 24 hours
  const { data: recentProcessing } = await supabase
    .from('video_processing_status')
    .select('total_processing_time_ms, completed_at')
    .eq('status', 'completed')
    .gte('completed_at', new Date(Date.now() - 86400000).toISOString())
    .order('completed_at')

  if (!recentProcessing || recentProcessing.length === 0) {
    return { trend: 'stable', change_percentage: 0 }
  }

  const firstHalf = recentProcessing.slice(0, Math.floor(recentProcessing.length / 2))
  const secondHalf = recentProcessing.slice(Math.floor(recentProcessing.length / 2))

  const firstHalfAvg = firstHalf.reduce((sum, v) => sum + v.total_processing_time_ms, 0) / firstHalf.length
  const secondHalfAvg = secondHalf.reduce((sum, v) => sum + v.total_processing_time_ms, 0) / secondHalf.length

  const changePercentage = ((secondHalfAvg - firstHalfAvg) / firstHalfAvg) * 100

  return {
    trend: changePercentage > 5 ? 'slower' : changePercentage < -5 ? 'faster' : 'stable',
    change_percentage: Math.round(changePercentage * 100) / 100
  }
}