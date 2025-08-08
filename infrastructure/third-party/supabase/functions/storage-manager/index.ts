import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Storage bucket configurations
const STORAGE_BUCKETS = {
  videos: {
    name: 'videos',
    public: false,
    file_size_limit: '10GB',
    allowed_mime_types: [
      'video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 
      'video/webm', 'video/x-flv', 'video/3gpp', 'video/x-ms-wmv'
    ],
    folder_structure: 'users/{user_id}/videos/{video_id}/'
  },
  clips: {
    name: 'clips',
    public: false,
    file_size_limit: '5GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime'],
    folder_structure: 'users/{user_id}/clips/{video_id}/'
  },
  thumbnails: {
    name: 'thumbnails',
    public: true,
    file_size_limit: '50MB',
    allowed_mime_types: ['image/jpeg', 'image/png', 'image/webp', 'image/gif'],
    folder_structure: 'users/{user_id}/thumbnails/{video_id}/'
  },
  exports: {
    name: 'exports',
    public: false,
    file_size_limit: '15GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime', 'image/jpeg', 'image/png'],
    folder_structure: 'users/{user_id}/exports/{export_id}/'
  },
  temp: {
    name: 'temp',
    public: false,
    file_size_limit: '20GB',
    allowed_mime_types: ['*/*'],
    folder_structure: 'temp/{processing_id}/',
    auto_cleanup_hours: 24
  }
}

interface StorageRequest {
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

interface StorageResponse {
  success: boolean
  data?: any
  error?: string
  file_info?: {
    name: string
    size: number
    mime_type: string
    path: string
    url?: string
    signed_url?: string
    expires_at?: string
  }
  storage_stats?: {
    total_files: number
    total_size_bytes: number
    quota_used_percentage: number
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

    // Validate bucket exists
    if (!STORAGE_BUCKETS[request.bucket as keyof typeof STORAGE_BUCKETS]) {
      throw new Error(`Invalid bucket: ${request.bucket}`)
    }

    const bucketConfig = STORAGE_BUCKETS[request.bucket as keyof typeof STORAGE_BUCKETS]

    switch (request.action) {
      case 'upload':
        return await handleUpload(supabase, request, bucketConfig)
      
      case 'download':
        return await handleDownload(supabase, request, bucketConfig)
      
      case 'delete':
        return await handleDelete(supabase, request, bucketConfig)
      
      case 'move':
        return await handleMove(supabase, request, bucketConfig)
      
      case 'copy':
        return await handleCopy(supabase, request, bucketConfig)
      
      case 'list':
        return await handleList(supabase, request, bucketConfig)
      
      case 'create_signed_url':
        return await handleCreateSignedUrl(supabase, request, bucketConfig)
      
      case 'get_info':
        return await handleGetInfo(supabase, request, bucketConfig)
      
      default:
        throw new Error(`Unknown action: ${request.action}`)
    }

  } catch (error) {
    console.error('Storage manager error:', error)
    
    return new Response(
      JSON.stringify({ 
        success: false,
        error: error.message,
        timestamp: new Date().toISOString()
      } as StorageResponse),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }
})

async function handleUpload(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path) {
    throw new Error('file_path is required for upload')
  }

  // Generate full path using folder structure
  const fullPath = generateFilePath(bucketConfig.folder_structure, request)

  // Check file size and type (if file_data contains metadata)
  if (request.file_data?.size) {
    const maxSize = parseFileSize(bucketConfig.file_size_limit)
    if (request.file_data.size > maxSize) {
      throw new Error(`File size exceeds limit of ${bucketConfig.file_size_limit}`)
    }
  }

  if (request.file_data?.type) {
    const allowedTypes = bucketConfig.allowed_mime_types
    if (!allowedTypes.includes('*/*') && !allowedTypes.includes(request.file_data.type)) {
      throw new Error(`File type ${request.file_data.type} not allowed`)
    }
  }

  // Check user storage quota if user_id provided
  if (request.user_id) {
    await checkStorageQuota(supabase, request.user_id, request.file_data?.size || 0)
  }

  try {
    // Create signed upload URL for client-side upload
    const { data: uploadData, error: uploadError } = await supabase.storage
      .from(request.bucket)
      .createSignedUploadUrl(fullPath, {
        expiresIn: 3600, // 1 hour
        upsert: false
      })

    if (uploadError) throw uploadError

    // Log upload attempt
    await logStorageOperation(supabase, {
      operation: 'upload_initiated',
      bucket: request.bucket,
      file_path: fullPath,
      user_id: request.user_id,
      file_size: request.file_data?.size,
      mime_type: request.file_data?.type
    })

    const response: StorageResponse = {
      success: true,
      data: {
        upload_url: uploadData.signedUrl,
        file_path: fullPath,
        expires_at: new Date(Date.now() + 3600000).toISOString()
      },
      file_info: {
        name: request.file_path.split('/').pop() || '',
        size: request.file_data?.size || 0,
        mime_type: request.file_data?.type || 'application/octet-stream',
        path: fullPath
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Upload failed: ${error.message}`)
  }
}

async function handleDownload(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path) {
    throw new Error('file_path is required for download')
  }

  const fullPath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path

  try {
    // Check if file exists
    const { data: fileData, error: fileError } = await supabase.storage
      .from(request.bucket)
      .list(fullPath.split('/').slice(0, -1).join('/'), {
        search: fullPath.split('/').pop()
      })

    if (fileError || !fileData?.length) {
      throw new Error('File not found')
    }

    // Create signed URL for download
    const expiresIn = request.expires_in || 3600 // Default 1 hour
    const { data: urlData, error: urlError } = await supabase.storage
      .from(request.bucket)
      .createSignedUrl(fullPath, expiresIn, {
        transform: request.transform
      })

    if (urlError) throw urlError

    // Log download
    await logStorageOperation(supabase, {
      operation: 'download',
      bucket: request.bucket,
      file_path: fullPath,
      user_id: request.user_id
    })

    const fileInfo = fileData[0]
    const response: StorageResponse = {
      success: true,
      data: {
        download_url: urlData.signedUrl,
        expires_at: new Date(Date.now() + (expiresIn * 1000)).toISOString()
      },
      file_info: {
        name: fileInfo.name,
        size: fileInfo.metadata?.size || 0,
        mime_type: fileInfo.metadata?.mimetype || 'application/octet-stream',
        path: fullPath,
        signed_url: urlData.signedUrl,
        expires_at: new Date(Date.now() + (expiresIn * 1000)).toISOString()
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Download failed: ${error.message}`)
  }
}

async function handleDelete(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path) {
    throw new Error('file_path is required for delete')
  }

  const fullPath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path

  try {
    // Get file info before deletion
    const { data: fileData } = await supabase.storage
      .from(request.bucket)
      .list(fullPath.split('/').slice(0, -1).join('/'), {
        search: fullPath.split('/').pop()
      })

    const { data, error } = await supabase.storage
      .from(request.bucket)
      .remove([fullPath])

    if (error) throw error

    // Log deletion
    await logStorageOperation(supabase, {
      operation: 'delete',
      bucket: request.bucket,
      file_path: fullPath,
      user_id: request.user_id,
      file_size: fileData?.[0]?.metadata?.size
    })

    // Update user storage quota if applicable
    if (request.user_id && fileData?.[0]?.metadata?.size) {
      await updateStorageQuota(supabase, request.user_id, -fileData[0].metadata.size)
    }

    const response: StorageResponse = {
      success: true,
      data: { deleted_files: data }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Delete failed: ${error.message}`)
  }
}

async function handleMove(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path || !request.metadata?.destination_path) {
    throw new Error('file_path and destination_path are required for move')
  }

  const sourcePath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path
  const destPath = request.metadata.destination_path.startsWith('/') ? 
    request.metadata.destination_path.slice(1) : request.metadata.destination_path

  try {
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .move(sourcePath, destPath)

    if (error) throw error

    await logStorageOperation(supabase, {
      operation: 'move',
      bucket: request.bucket,
      file_path: sourcePath,
      user_id: request.user_id,
      metadata: { destination_path: destPath }
    })

    const response: StorageResponse = {
      success: true,
      data: { 
        source_path: sourcePath,
        destination_path: destPath,
        result: data
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Move failed: ${error.message}`)
  }
}

async function handleCopy(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path || !request.metadata?.destination_path) {
    throw new Error('file_path and destination_path are required for copy')
  }

  const sourcePath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path
  const destPath = request.metadata.destination_path.startsWith('/') ? 
    request.metadata.destination_path.slice(1) : request.metadata.destination_path

  try {
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .copy(sourcePath, destPath)

    if (error) throw error

    await logStorageOperation(supabase, {
      operation: 'copy',
      bucket: request.bucket,
      file_path: sourcePath,
      user_id: request.user_id,
      metadata: { destination_path: destPath }
    })

    const response: StorageResponse = {
      success: true,
      data: { 
        source_path: sourcePath,
        destination_path: destPath,
        result: data
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Copy failed: ${error.message}`)
  }
}

async function handleList(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  const folderPath = request.file_path || ''

  try {
    const { data: files, error } = await supabase.storage
      .from(request.bucket)
      .list(folderPath, {
        limit: request.metadata?.limit || 100,
        offset: request.metadata?.offset || 0,
        sortBy: { column: 'name', order: 'asc' }
      })

    if (error) throw error

    // Calculate total size
    const totalSize = files.reduce((sum: number, file: any) => sum + (file.metadata?.size || 0), 0)

    // Get storage stats if user_id provided
    let storageStats = undefined
    if (request.user_id) {
      storageStats = await getStorageStats(supabase, request.user_id)
    }

    const response: StorageResponse = {
      success: true,
      data: {
        files: files.map((file: any) => ({
          name: file.name,
          size: file.metadata?.size || 0,
          mime_type: file.metadata?.mimetype || 'application/octet-stream',
          path: `${folderPath}/${file.name}`.replace(/^\//, ''),
          last_modified: file.updated_at || file.created_at,
          is_folder: !file.metadata
        })),
        folder_path: folderPath,
        total_files: files.length,
        total_size: totalSize
      },
      storage_stats: storageStats
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`List failed: ${error.message}`)
  }
}

async function handleCreateSignedUrl(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path) {
    throw new Error('file_path is required for signed URL')
  }

  const fullPath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path
  const expiresIn = request.expires_in || 3600

  try {
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .createSignedUrl(fullPath, expiresIn, {
        transform: request.transform
      })

    if (error) throw error

    await logStorageOperation(supabase, {
      operation: 'signed_url_created',
      bucket: request.bucket,
      file_path: fullPath,
      user_id: request.user_id
    })

    const response: StorageResponse = {
      success: true,
      data: {
        signed_url: data.signedUrl,
        expires_at: new Date(Date.now() + (expiresIn * 1000)).toISOString(),
        file_path: fullPath
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Signed URL creation failed: ${error.message}`)
  }
}

async function handleGetInfo(supabase: any, request: StorageRequest, bucketConfig: any): Promise<Response> {
  if (!request.file_path) {
    throw new Error('file_path is required for get info')
  }

  const fullPath = request.file_path.startsWith('/') ? request.file_path.slice(1) : request.file_path

  try {
    const { data: files, error } = await supabase.storage
      .from(request.bucket)
      .list(fullPath.split('/').slice(0, -1).join('/'), {
        search: fullPath.split('/').pop()
      })

    if (error || !files?.length) {
      throw new Error('File not found')
    }

    const fileInfo = files[0]
    const response: StorageResponse = {
      success: true,
      file_info: {
        name: fileInfo.name,
        size: fileInfo.metadata?.size || 0,
        mime_type: fileInfo.metadata?.mimetype || 'application/octet-stream',
        path: fullPath,
        // Additional metadata
        ...fileInfo.metadata
      },
      data: {
        created_at: fileInfo.created_at,
        updated_at: fileInfo.updated_at,
        bucket: request.bucket,
        public_url: bucketConfig.public ? 
          `${Deno.env.get('SUPABASE_URL')}/storage/v1/object/public/${request.bucket}/${fullPath}` : 
          null
      }
    }

    return new Response(
      JSON.stringify(response),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    throw new Error(`Get info failed: ${error.message}`)
  }
}

// Utility functions
function generateFilePath(template: string, request: StorageRequest): string {
  let path = template
  
  if (request.user_id) path = path.replace('{user_id}', request.user_id)
  if (request.video_id) path = path.replace('{video_id}', request.video_id)
  if (request.export_id) path = path.replace('{export_id}', request.export_id)
  if (request.processing_id) path = path.replace('{processing_id}', request.processing_id)
  
  // Add filename
  if (request.file_path) {
    const filename = request.file_path.split('/').pop()
    path += filename
  }
  
  return path.replace(/\/+/g, '/').replace(/^\//, '')
}

function parseFileSize(sizeStr: string): number {
  const units: Record<string, number> = {
    'B': 1,
    'KB': 1024,
    'MB': 1024 * 1024,
    'GB': 1024 * 1024 * 1024,
    'TB': 1024 * 1024 * 1024 * 1024
  }
  
  const match = sizeStr.match(/^(\d+(?:\.\d+)?)\s*([A-Z]{1,2})$/)
  if (!match) return 0
  
  const [, size, unit] = match
  return parseFloat(size) * (units[unit] || 1)
}

async function checkStorageQuota(supabase: any, user_id: string, additionalSize: number) {
  const { data: user } = await supabase
    .from('users')
    .select('storage_quota_used, storage_quota_limit')
    .eq('id', user_id)
    .single()

  if (user) {
    const quotaLimit = user.storage_quota_limit || (10 * 1024 * 1024 * 1024) // 10GB default
    const newUsage = (user.storage_quota_used || 0) + additionalSize
    
    if (newUsage > quotaLimit) {
      throw new Error(`Storage quota would be exceeded. Limit: ${formatFileSize(quotaLimit)}, Would use: ${formatFileSize(newUsage)}`)
    }
  }
}

async function updateStorageQuota(supabase: any, user_id: string, sizeChange: number) {
  const { error } = await supabase
    .from('users')
    .update({
      storage_quota_used: supabase.rpc('increment_storage_quota', { 
        user_id, 
        increment: sizeChange 
      })
    })
    .eq('id', user_id)

  if (error) {
    console.error('Error updating storage quota:', error)
  }
}

async function getStorageStats(supabase: any, user_id: string) {
  const { data: user } = await supabase
    .from('users')
    .select('storage_quota_used, storage_quota_limit')
    .eq('id', user_id)
    .single()

  if (!user) return null

  const quotaLimit = user.storage_quota_limit || (10 * 1024 * 1024 * 1024)
  const quotaUsed = user.storage_quota_used || 0

  return {
    total_files: 0, // Would need additional query to count files
    total_size_bytes: quotaUsed,
    quota_used_percentage: Math.round((quotaUsed / quotaLimit) * 100),
    quota_limit_bytes: quotaLimit,
    available_bytes: quotaLimit - quotaUsed
  }
}

async function logStorageOperation(supabase: any, operation: any) {
  const { error } = await supabase
    .from('storage_operations_log')
    .insert({
      ...operation,
      timestamp: new Date().toISOString()
    })

  if (error) {
    console.error('Error logging storage operation:', error)
  }
}

function formatFileSize(bytes: number): string {
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let size = bytes
  let unitIndex = 0
  
  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024
    unitIndex++
  }
  
  return `${size.toFixed(2)} ${units[unitIndex]}`
}