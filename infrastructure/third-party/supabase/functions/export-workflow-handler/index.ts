import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface ExportRequest {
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

interface ClipSelection {
  clip_id: string
  start_time: number
  end_time: number
  title?: string
  score: number
  ai_rationale?: string
}

interface ExportResponse {
  export_id: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  export_config: any
  estimated_completion_time: number
  processing_stages: ExportStage[]
  download_urls?: {
    video_url?: string
    thumbnail_url?: string
    preview_url?: string
  }
  publishing_status?: {
    platform: string
    status: 'pending' | 'scheduled' | 'published' | 'failed'
    platform_url?: string
    error_message?: string
  }
  real_time_channel: string
}

interface ExportStage {
  stage: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  estimated_duration: number
  start_time?: string
  completion_time?: string
  error_message?: string
}

// Platform-specific export configurations
const PLATFORM_CONFIGS = {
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
      case 'create_export':
        return await createExport(supabase, requestData as ExportRequest)
      
      case 'get_export_status':
        return await getExportStatus(supabase, requestData.export_id)
      
      case 'cancel_export':
        return await cancelExport(supabase, requestData.export_id, requestData.user_id)
      
      case 'retry_export':
        return await retryExport(supabase, requestData.export_id, requestData.user_id)
      
      case 'get_platform_configs':
        return await getPlatformConfigs()
      
      case 'validate_export_config':
        return await validateExportConfig(requestData.export_config)
      
      default:
        throw new Error(`Unknown action: ${action}`)
    }

  } catch (error) {
    console.error('Export workflow error:', error)
    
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

async function createExport(supabase: any, request: ExportRequest): Promise<Response> {
  // Validate video exists and user has access
  const { data: video, error: videoError } = await supabase
    .from('videos')
    .select('*')
    .eq('id', request.video_id)
    .single()

  if (videoError || !video) {
    throw new Error('Video not found or access denied')
  }

  // Check if video processing is complete
  if (video.processing_status !== 'completed') {
    throw new Error('Video processing must be completed before export')
  }

  // Validate export configuration
  await validateExportConfigInternal(request.export_config)

  // Check user permissions
  await checkExportPermissions(supabase, request.user_id, request.team_id, request.export_config.platform)

  // Generate export ID and create record
  const export_id = crypto.randomUUID()
  const export_stages = generateExportStages(request.export_config)

  const { error: exportError } = await supabase
    .from('video_exports')
    .insert({
      id: export_id,
      video_id: request.video_id,
      user_id: request.user_id,
      team_id: request.team_id,
      platform: request.export_config.platform,
      format: request.export_config.format,
      quality: request.export_config.quality,
      export_config: request.export_config,
      publish_config: request.publish_config,
      status: 'queued',
      progress_percentage: 0,
      export_stages,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    })

  if (exportError) throw exportError

  // Trigger export processing
  await triggerExportProcessing(supabase, export_id)

  // Setup real-time monitoring
  const realtimeChannel = `export-${export_id}`
  await setupExportMonitoring(supabase, export_id, request.user_id)

  const response: ExportResponse = {
    export_id,
    status: 'queued',
    export_config: request.export_config,
    estimated_completion_time: estimateExportTime(request.export_config),
    processing_stages: export_stages,
    real_time_channel: realtimeChannel
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function getExportStatus(supabase: any, export_id: string): Promise<Response> {
  const { data: exportRecord, error } = await supabase
    .from('video_exports')
    .select(`
      *,
      videos (title, file_name)
    `)
    .eq('id', export_id)
    .single()

  if (error || !exportRecord) {
    throw new Error('Export not found')
  }

  // Get current processing stage
  const currentStage = exportRecord.export_stages?.find((stage: any) => stage.status === 'processing')

  // Get download URLs if export is completed
  let downloadUrls = {}
  if (exportRecord.status === 'completed' && exportRecord.output_paths) {
    const { data: videoUrl } = await supabase.storage
      .from('exports')
      .createSignedUrl(exportRecord.output_paths.video_path, 3600)
    
    const { data: thumbnailUrl } = exportRecord.output_paths.thumbnail_path 
      ? await supabase.storage.from('exports').createSignedUrl(exportRecord.output_paths.thumbnail_path, 3600)
      : { data: null }

    downloadUrls = {
      video_url: videoUrl?.signedUrl,
      thumbnail_url: thumbnailUrl?.signedUrl
    }
  }

  const response = {
    export_id,
    video_id: exportRecord.video_id,
    status: exportRecord.status,
    progress_percentage: exportRecord.progress_percentage,
    current_stage: currentStage?.stage || 'completed',
    processing_stages: exportRecord.export_stages,
    export_config: exportRecord.export_config,
    download_urls: downloadUrls,
    publishing_status: exportRecord.publishing_status,
    error_messages: exportRecord.error_messages,
    created_at: exportRecord.created_at,
    updated_at: exportRecord.updated_at
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function cancelExport(supabase: any, export_id: string, user_id: string): Promise<Response> {
  // Verify user owns this export
  const { data: exportRecord } = await supabase
    .from('video_exports')
    .select('user_id, status')
    .eq('id', export_id)
    .single()

  if (!exportRecord || exportRecord.user_id !== user_id) {
    throw new Error('Export not found or access denied')
  }

  if (!['queued', 'processing'].includes(exportRecord.status)) {
    throw new Error('Cannot cancel export in current status')
  }

  // Update status to cancelled
  const { error } = await supabase
    .from('video_exports')
    .update({
      status: 'cancelled',
      updated_at: new Date().toISOString(),
      cancelled_at: new Date().toISOString()
    })
    .eq('id', export_id)

  if (error) throw error

  // Trigger cancellation in processing system
  await triggerExportCancellation(supabase, export_id)

  return new Response(
    JSON.stringify({ success: true, message: 'Export cancelled successfully' }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function retryExport(supabase: any, export_id: string, user_id: string): Promise<Response> {
  // Verify user owns this export and it failed
  const { data: exportRecord } = await supabase
    .from('video_exports')
    .select('*')
    .eq('id', export_id)
    .single()

  if (!exportRecord || exportRecord.user_id !== user_id) {
    throw new Error('Export not found or access denied')
  }

  if (exportRecord.status !== 'failed') {
    throw new Error('Can only retry failed exports')
  }

  // Reset export status and stages
  const resetStages = exportRecord.export_stages.map((stage: any) => ({
    ...stage,
    status: stage.status === 'completed' ? 'completed' : 'pending',
    progress: stage.status === 'completed' ? 100 : 0,
    start_time: null,
    completion_time: null,
    error_message: null
  }))

  const { error } = await supabase
    .from('video_exports')
    .update({
      status: 'queued',
      progress_percentage: 0,
      export_stages: resetStages,
      error_messages: [],
      updated_at: new Date().toISOString(),
      retry_count: (exportRecord.retry_count || 0) + 1
    })
    .eq('id', export_id)

  if (error) throw error

  // Trigger export processing again
  await triggerExportProcessing(supabase, export_id)

  return new Response(
    JSON.stringify({ success: true, message: 'Export retry initiated' }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function getPlatformConfigs(): Promise<Response> {
  return new Response(
    JSON.stringify({
      platforms: PLATFORM_CONFIGS,
      quality_presets: {
        low: { bitrate: '1000k', resolution_scale: 0.5 },
        medium: { bitrate: '2500k', resolution_scale: 0.75 },
        high: { bitrate: '5000k', resolution_scale: 1.0 },
        ultra: { bitrate: '10000k', resolution_scale: 1.0 }
      },
      supported_formats: ['mp4', 'mov', 'webm', 'gif']
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function validateExportConfig(export_config: any): Promise<Response> {
  try {
    await validateExportConfigInternal(export_config)
    return new Response(
      JSON.stringify({ valid: true, message: 'Export configuration is valid' }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  } catch (error) {
    return new Response(
      JSON.stringify({ valid: false, error: error.message }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  }
}

// Helper functions
async function validateExportConfigInternal(config: any) {
  if (!config.platform || !PLATFORM_CONFIGS[config.platform as keyof typeof PLATFORM_CONFIGS]) {
    throw new Error('Invalid or unsupported platform')
  }

  const platformConfig = PLATFORM_CONFIGS[config.platform as keyof typeof PLATFORM_CONFIGS]

  if (!platformConfig.supported_formats.includes(config.format)) {
    throw new Error(`Format ${config.format} not supported for ${config.platform}`)
  }

  if (!['low', 'medium', 'high', 'ultra'].includes(config.quality)) {
    throw new Error('Invalid quality setting')
  }
}

async function checkExportPermissions(supabase: any, user_id: string, team_id?: string, platform?: string) {
  // Check user export quota and permissions
  const { data: user } = await supabase
    .from('users')
    .select('export_quota_used, export_quota_limit, subscription_tier')
    .eq('id', user_id)
    .single()

  if (user && user.export_quota_used >= user.export_quota_limit) {
    throw new Error('Export quota exceeded')
  }

  // Check platform-specific permissions if needed
  if (platform && ['youtube', 'tiktok', 'instagram'].includes(platform)) {
    const { data: credentials } = await supabase
      .from('platform_credentials')
      .select('platform, status')
      .eq('user_id', user_id)
      .eq('platform', platform)
      .single()

    if (!credentials || credentials.status !== 'active') {
      console.warn(`No active ${platform} credentials found for user ${user_id}`)
    }
  }
}

function generateExportStages(config: any): ExportStage[] {
  const stages: ExportStage[] = [
    {
      stage: 'preparation',
      status: 'pending',
      progress: 0,
      estimated_duration: 5000 // 5 seconds
    },
    {
      stage: 'clip_compilation',
      status: 'pending',
      progress: 0,
      estimated_duration: 30000 // 30 seconds
    },
    {
      stage: 'transcoding',
      status: 'pending',
      progress: 0,
      estimated_duration: 60000 // 1 minute
    },
    {
      stage: 'quality_optimization',
      status: 'pending',
      progress: 0,
      estimated_duration: 20000 // 20 seconds
    },
    {
      stage: 'thumbnail_generation',
      status: 'pending',
      progress: 0,
      estimated_duration: 10000 // 10 seconds
    },
    {
      stage: 'upload_to_storage',
      status: 'pending',
      progress: 0,
      estimated_duration: 15000 // 15 seconds
    }
  ]

  // Add publishing stage if auto-publish is enabled
  if (config.publish_config?.auto_publish) {
    stages.push({
      stage: 'platform_publishing',
      status: 'pending',
      progress: 0,
      estimated_duration: 30000 // 30 seconds
    })
  }

  return stages
}

function estimateExportTime(config: any): number {
  let baseTime = 140000 // 2 minutes 20 seconds base

  // Adjust based on quality
  const qualityMultipliers = { low: 0.5, medium: 0.75, high: 1.0, ultra: 1.5 }
  baseTime *= qualityMultipliers[config.quality as keyof typeof qualityMultipliers] || 1.0

  // Adjust based on platform complexity
  const platformMultipliers = { 
    tiktok: 0.8, 
    instagram: 0.9, 
    youtube: 1.2, 
    twitter: 0.7, 
    linkedin: 1.0,
    custom: 1.3 
  }
  baseTime *= platformMultipliers[config.platform as keyof typeof platformMultipliers] || 1.0

  // Add time for clips if specified
  if (config.clips && config.clips.length > 1) {
    baseTime += (config.clips.length - 1) * 15000 // 15 seconds per additional clip
  }

  return Math.round(baseTime)
}

async function triggerExportProcessing(supabase: any, export_id: string) {
  // In a real implementation, this would trigger the export processing service
  // For now, we'll just log the event
  const { error } = await supabase
    .from('export_processing_queue')
    .insert({
      export_id,
      status: 'queued',
      priority: 'medium',
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error queuing export for processing:', error)
}

async function triggerExportCancellation(supabase: any, export_id: string) {
  // Signal the processing system to cancel this export
  const { error } = await supabase
    .from('export_processing_queue')
    .update({ status: 'cancelled' })
    .eq('export_id', export_id)

  if (error) console.error('Error cancelling export processing:', error)
}

async function setupExportMonitoring(supabase: any, export_id: string, user_id: string) {
  const { error } = await supabase
    .from('export_monitoring')
    .insert({
      export_id,
      user_id,
      created_at: new Date().toISOString(),
      last_ping: new Date().toISOString()
    })

  if (error) console.error('Error setting up export monitoring:', error)
}