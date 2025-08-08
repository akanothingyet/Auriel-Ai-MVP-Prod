import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface StorageRequest {
  action: 'upload_chunk' | 'complete_upload' | 'get_streaming_url' | 'create_progressive_upload' | 'check_access' | 'generate_thumbnail'
  video_id?: string
  user_id: string
  team_id?: string
  chunk_data?: {
    chunk_number: number
    total_chunks: number
    chunk_size: number
    file_data: string // Base64 encoded
    chunk_hash: string
  }
  upload_session?: {
    session_id: string
    upload_id: string
  }
  access_config?: {
    access_level: 'public' | 'team' | 'private'
    expires_in?: number
    watermark?: boolean
    quality?: 'source' | 'high' | 'medium' | 'low'
  }
}

interface StorageResponse {
  success: boolean
  data?: any
  error?: string
  progress?: {
    uploaded_chunks: number
    total_chunks: number
    percentage: number
    bytes_uploaded: number
    upload_speed_bps?: number
    estimated_completion?: number
  }
}

interface UploadSession {
  session_id: string
  video_id: string
  user_id: string
  total_chunks: number
  uploaded_chunks: number[]
  file_size: number
  chunk_size: number
  created_at: string
  expires_at: string
  status: 'active' | 'completed' | 'failed' | 'expired'
}

interface VideoAccess {
  video_id: string
  user_id: string
  access_level: 'owner' | 'team_member' | 'viewer' | 'public'
  permissions: {
    can_view: boolean
    can_download: boolean
    can_share: boolean
    can_edit: boolean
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
    const request: StorageRequest = await req.json()

    switch (request.action) {
      case 'create_progressive_upload':
        return await createProgressiveUpload(supabase, request)
      
      case 'upload_chunk':
        return await uploadChunk(supabase, request)
      
      case 'complete_upload':
        return await completeUpload(supabase, request)
      
      case 'get_streaming_url':
        return await getStreamingUrl(supabase, request)
      
      case 'check_access':
        return await checkVideoAccess(supabase, request)
      
      case 'generate_thumbnail':
        return await generateThumbnail(supabase, request)
      
      default:
        throw new Error(`Unknown action: ${request.action}`)
    }

  } catch (error) {
    console.error('Video storage error:', error)
    
    return new Response(
      JSON.stringify({ 
        success: false,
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

async function createProgressiveUpload(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.video_id || !request.user_id) {
    throw new Error('video_id and user_id are required')
  }

  // Verify video exists and user has access
  const { data: video, error: videoError } = await supabase
    .from('videos')
    .select('*')
    .eq('id', request.video_id)
    .single()

  if (videoError || !video) {
    throw new Error('Video not found or access denied')
  }

  if (video.user_id !== request.user_id && !request.team_id) {
    throw new Error('Access denied')
  }

  // Create upload session
  const session_id = crypto.randomUUID()
  const expires_at = new Date(Date.now() + 24 * 60 * 60 * 1000) // 24 hours

  const uploadSession: UploadSession = {
    session_id,
    video_id: request.video_id,
    user_id: request.user_id,
    total_chunks: Math.ceil(video.file_size / (10 * 1024 * 1024)), // 10MB chunks
    uploaded_chunks: [],
    file_size: video.file_size,
    chunk_size: 10 * 1024 * 1024,
    created_at: new Date().toISOString(),
    expires_at: expires_at.toISOString(),
    status: 'active'
  }

  const { error: sessionError } = await supabase
    .from('upload_sessions')
    .insert(uploadSession)

  if (sessionError) throw sessionError

  // Create storage bucket path structure
  const basePath = `videos/${request.user_id}/${request.video_id}`
  const chunksPath = `${basePath}/chunks`
  
  const response: StorageResponse = {
    success: true,
    data: {
      session_id,
      upload_config: {
        chunk_size: uploadSession.chunk_size,
        total_chunks: uploadSession.total_chunks,
        chunks_path: chunksPath,
        expires_at: expires_at.toISOString()
      },
      endpoints: {
        upload_chunk: `/functions/v1/video-storage-manager`,
        complete_upload: `/functions/v1/video-storage-manager`,
        progress_check: `/functions/v1/video-storage-manager`
      }
    }
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function uploadChunk(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.upload_session?.session_id || !request.chunk_data) {
    throw new Error('session_id and chunk_data are required')
  }

  // Get upload session
  const { data: session, error: sessionError } = await supabase
    .from('upload_sessions')
    .select('*')
    .eq('session_id', request.upload_session.session_id)
    .single()

  if (sessionError || !session) {
    throw new Error('Upload session not found or expired')
  }

  if (session.status !== 'active') {
    throw new Error('Upload session is not active')
  }

  if (new Date() > new Date(session.expires_at)) {
    throw new Error('Upload session has expired')
  }

  // Verify chunk hash for integrity
  const chunkBuffer = Uint8Array.from(atob(request.chunk_data.file_data), c => c.charCodeAt(0))
  const computedHash = await crypto.subtle.digest('SHA-256', chunkBuffer)
  const computedHashHex = Array.from(new Uint8Array(computedHash))
    .map(b => b.toString(16).padStart(2, '0'))
    .join('')

  if (computedHashHex !== request.chunk_data.chunk_hash) {
    throw new Error('Chunk integrity check failed')
  }

  // Upload chunk to storage
  const chunkPath = `videos/${session.user_id}/${session.video_id}/chunks/chunk_${request.chunk_data.chunk_number.toString().padStart(4, '0')}`
  
  const { error: uploadError } = await supabase.storage
    .from('videos')
    .upload(chunkPath, chunkBuffer, {
      contentType: 'application/octet-stream',
      upsert: true
    })

  if (uploadError) throw uploadError

  // Update session with uploaded chunk
  const updatedChunks = [...session.uploaded_chunks, request.chunk_data.chunk_number].sort((a, b) => a - b)
  
  const { error: updateError } = await supabase
    .from('upload_sessions')
    .update({
      uploaded_chunks: updatedChunks,
      updated_at: new Date().toISOString()
    })
    .eq('session_id', request.upload_session.session_id)

  if (updateError) throw updateError

  // Calculate progress
  const progress = {
    uploaded_chunks: updatedChunks.length,
    total_chunks: session.total_chunks,
    percentage: Math.round((updatedChunks.length / session.total_chunks) * 100),
    bytes_uploaded: updatedChunks.length * session.chunk_size
  }

  // Trigger real-time progress update
  await triggerProgressUpdate(supabase, session.video_id, progress)

  const response: StorageResponse = {
    success: true,
    data: {
      chunk_number: request.chunk_data.chunk_number,
      status: 'uploaded'
    },
    progress
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function completeUpload(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.upload_session?.session_id) {
    throw new Error('session_id is required')
  }

  // Get upload session
  const { data: session, error: sessionError } = await supabase
    .from('upload_sessions')
    .select('*')
    .eq('session_id', request.upload_session.session_id)
    .single()

  if (sessionError || !session) {
    throw new Error('Upload session not found')
  }

  // Verify all chunks are uploaded
  if (session.uploaded_chunks.length !== session.total_chunks) {
    throw new Error(`Missing chunks: ${session.uploaded_chunks.length}/${session.total_chunks} uploaded`)
  }

  // Combine chunks into final video file
  const finalPath = `videos/${session.user_id}/${session.video_id}/video.mp4`
  const combinedFile = await combineChunks(supabase, session)

  // Upload combined file
  const { error: finalUploadError } = await supabase.storage
    .from('videos')
    .upload(finalPath, combinedFile, {
      contentType: 'video/mp4',
      upsert: true
    })

  if (finalUploadError) throw finalUploadError

  // Clean up chunk files
  await cleanupChunks(supabase, session)

  // Update video record
  const { error: videoUpdateError } = await supabase
    .from('videos')
    .update({
      file_path: finalPath,
      upload_status: 'completed',
      upload_completed_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    })
    .eq('id', session.video_id)

  if (videoUpdateError) throw videoUpdateError

  // Update session status
  const { error: sessionUpdateError } = await supabase
    .from('upload_sessions')
    .update({
      status: 'completed',
      completed_at: new Date().toISOString()
    })
    .eq('session_id', request.upload_session.session_id)

  if (sessionUpdateError) throw sessionUpdateError

  // Trigger video processing if auto-process is enabled
  await triggerVideoProcessing(supabase, session.video_id)

  // Generate initial thumbnail
  await initiateeThumbnailGeneration(supabase, session.video_id, finalPath)

  const response: StorageResponse = {
    success: true,
    data: {
      video_id: session.video_id,
      file_path: finalPath,
      status: 'completed',
      processing_initiated: true
    }
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function getStreamingUrl(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.video_id || !request.user_id) {
    throw new Error('video_id and user_id are required')
  }

  // Check video access permissions
  const access = await checkVideoAccessInternal(supabase, request.video_id, request.user_id, request.team_id)
  
  if (!access.permissions.can_view) {
    throw new Error('Access denied')
  }

  // Get video information
  const { data: video, error: videoError } = await supabase
    .from('videos')
    .select('file_path, processing_status, metadata')
    .eq('id', request.video_id)
    .single()

  if (videoError || !video) {
    throw new Error('Video not found')
  }

  // Generate streaming URLs based on quality and access level
  const baseUrl = `${Deno.env.get('SUPABASE_URL')}/storage/v1/object`
  const config = request.access_config || { access_level: 'private', quality: 'source' }
  
  let streamingUrls: any = {}

  // Generate signed URLs for different qualities
  const qualities = ['source', 'high', 'medium', 'low']
  
  for (const quality of qualities) {
    const qualityPath = quality === 'source' 
      ? video.file_path 
      : video.file_path.replace('.mp4', `_${quality}.mp4`)

    const expiresIn = config.expires_in || 3600 // 1 hour default
    
    const { data: urlData, error: urlError } = await supabase.storage
      .from('videos')
      .createSignedUrl(qualityPath, expiresIn)

    if (!urlError && urlData) {
      streamingUrls[quality] = {
        url: urlData.signedUrl,
        expires_at: new Date(Date.now() + expiresIn * 1000).toISOString()
      }
    }
  }

  // Add watermark URL if requested
  if (config.watermark && access.access_level !== 'owner') {
    const watermarkPath = video.file_path.replace('.mp4', '_watermarked.mp4')
    const { data: watermarkUrl } = await supabase.storage
      .from('videos')
      .createSignedUrl(watermarkPath, config.expires_in || 3600)
    
    if (watermarkUrl) {
      streamingUrls.watermarked = {
        url: watermarkUrl.signedUrl,
        expires_at: new Date(Date.now() + (config.expires_in || 3600) * 1000).toISOString()
      }
    }
  }

  // Log access for analytics
  await logVideoAccess(supabase, request.video_id, request.user_id, {
    access_type: 'streaming',
    quality: config.quality,
    user_agent: req.headers.get('user-agent') || '',
    ip_address: req.headers.get('x-forwarded-for') || 'unknown'
  })

  const response: StorageResponse = {
    success: true,
    data: {
      video_id: request.video_id,
      streaming_urls: streamingUrls,
      video_info: {
        duration: video.metadata?.duration || 0,
        resolution: video.metadata?.resolution || 'unknown',
        file_size: video.metadata?.file_size || 0,
        processing_status: video.processing_status
      },
      access_info: {
        access_level: access.access_level,
        permissions: access.permissions,
        expires_at: streamingUrls.source?.expires_at
      }
    }
  }

  return new Response(
    JSON.stringify(response),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function checkVideoAccess(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.video_id || !request.user_id) {
    throw new Error('video_id and user_id are required')
  }

  const access = await checkVideoAccessInternal(supabase, request.video_id, request.user_id, request.team_id)

  return new Response(
    JSON.stringify({
      success: true,
      data: access
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function generateThumbnail(supabase: any, request: StorageRequest): Promise<Response> {
  if (!request.video_id || !request.user_id) {
    throw new Error('video_id and user_id are required')
  }

  // Check access permissions
  const access = await checkVideoAccessInternal(supabase, request.video_id, request.user_id, request.team_id)
  
  if (!access.permissions.can_edit) {
    throw new Error('Access denied - edit permission required')
  }

  // Get video information
  const { data: video, error: videoError } = await supabase
    .from('videos')
    .select('file_path, processing_status')
    .eq('id', request.video_id)
    .single()

  if (videoError || !video) {
    throw new Error('Video not found')
  }

  // Trigger thumbnail generation
  const thumbnailJobId = await triggerThumbnailGeneration(supabase, request.video_id, video.file_path)

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        job_id: thumbnailJobId,
        status: 'processing',
        estimated_completion: new Date(Date.now() + 30000).toISOString() // 30 seconds
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// Helper functions
async function combineChunks(supabase: any, session: UploadSession): Promise<Uint8Array> {
  const chunks: Uint8Array[] = []

  for (let i = 1; i <= session.total_chunks; i++) {
    const chunkPath = `videos/${session.user_id}/${session.video_id}/chunks/chunk_${i.toString().padStart(4, '0')}`
    
    const { data: chunkData, error } = await supabase.storage
      .from('videos')
      .download(chunkPath)

    if (error) throw new Error(`Failed to download chunk ${i}: ${error.message}`)
    
    const chunkBuffer = new Uint8Array(await chunkData.arrayBuffer())
    chunks.push(chunkBuffer)
  }

  // Combine all chunks
  const totalSize = chunks.reduce((sum, chunk) => sum + chunk.length, 0)
  const combined = new Uint8Array(totalSize)
  let offset = 0

  for (const chunk of chunks) {
    combined.set(chunk, offset)
    offset += chunk.length
  }

  return combined
}

async function cleanupChunks(supabase: any, session: UploadSession) {
  const chunksToDelete = []
  
  for (let i = 1; i <= session.total_chunks; i++) {
    chunksToDelete.push(`videos/${session.user_id}/${session.video_id}/chunks/chunk_${i.toString().padStart(4, '0')}`)
  }

  const { error } = await supabase.storage
    .from('videos')
    .remove(chunksToDelete)

  if (error) console.error('Error cleaning up chunks:', error)
}

async function checkVideoAccessInternal(supabase: any, video_id: string, user_id: string, team_id?: string): Promise<VideoAccess> {
  // Get video information
  const { data: video, error: videoError } = await supabase
    .from('videos')
    .select('user_id, team_id, visibility, access_permissions')
    .eq('id', video_id)
    .single()

  if (videoError || !video) {
    throw new Error('Video not found')
  }

  let access_level: 'owner' | 'team_member' | 'viewer' | 'public' = 'viewer'
  let permissions = {
    can_view: false,
    can_download: false,
    can_share: false,
    can_edit: false
  }

  // Owner access
  if (video.user_id === user_id) {
    access_level = 'owner'
    permissions = {
      can_view: true,
      can_download: true,
      can_share: true,
      can_edit: true
    }
  }
  // Team member access
  else if (video.team_id && team_id === video.team_id) {
    const { data: membership } = await supabase
      .from('team_members')
      .select('role, permissions')
      .eq('team_id', team_id)
      .eq('user_id', user_id)
      .single()

    if (membership) {
      access_level = 'team_member'
      permissions = {
        can_view: true,
        can_download: membership.permissions?.can_download_videos || false,
        can_share: membership.permissions?.can_share_videos || false,
        can_edit: membership.permissions?.can_edit_videos || false
      }
    }
  }
  // Public access
  else if (video.visibility === 'public') {
    access_level = 'public'
    permissions = {
      can_view: true,
      can_download: false,
      can_share: true,
      can_edit: false
    }
  }

  return {
    video_id,
    user_id,
    access_level,
    permissions
  }
}

async function triggerProgressUpdate(supabase: any, video_id: string, progress: any) {
  const { error } = await supabase
    .from('realtime_events')
    .insert({
      video_id,
      event_type: 'upload_progress',
      payload: progress,
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error sending progress update:', error)
}

async function triggerVideoProcessing(supabase: any, video_id: string) {
  // Queue video for processing
  const { error } = await supabase
    .from('processing_queue')
    .insert({
      video_id,
      task_type: 'full_analysis',
      priority: 5,
      status: 'pending',
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error queuing video for processing:', error)
}

async function initiateeThumbnailGeneration(supabase: any, video_id: string, video_path: string) {
  const { error } = await supabase
    .from('thumbnail_generation_queue')
    .insert({
      video_id,
      video_path,
      status: 'queued',
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error queuing thumbnail generation:', error)
}

async function triggerThumbnailGeneration(supabase: any, video_id: string, video_path: string): Promise<string> {
  const job_id = crypto.randomUUID()
  
  const { error } = await supabase
    .from('thumbnail_jobs')
    .insert({
      job_id,
      video_id,
      video_path,
      status: 'processing',
      created_at: new Date().toISOString()
    })

  if (error) throw error
  return job_id
}

async function logVideoAccess(supabase: any, video_id: string, user_id: string, accessInfo: any) {
  const { error } = await supabase
    .from('video_access_logs')
    .insert({
      video_id,
      user_id,
      access_type: accessInfo.access_type,
      quality: accessInfo.quality,
      user_agent: accessInfo.user_agent,
      ip_address: accessInfo.ip_address,
      accessed_at: new Date().toISOString()
    })

  if (error) console.error('Error logging video access:', error)
}