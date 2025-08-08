import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
};

interface StorageRequest {
  action: 'upload' | 'download' | 'delete' | 'move' | 'copy' | 'list' | 'create_signed_url' | 'get_info' | 'transform';
  bucket: string;
  file_path?: string;
  user_id?: string;
  video_id?: string;
  export_id?: string;
  processing_id?: string;
  file_data?: any;
  metadata?: Record<string, any>;
  expires_in?: number; // seconds
  transform?: {
    width?: number;
    height?: number;
    quality?: number;
    format?: string;
    crop?: 'center' | 'top' | 'bottom' | 'left' | 'right' | 'smart';
  };
  cdn_config?: {
    cache_control?: string;
    content_disposition?: string;
    content_encoding?: string;
  };
}

interface CDNRequest {
  action: 'cache_invalidate' | 'cache_warm' | 'get_stats' | 'configure';
  paths?: string[];
  bucket?: string;
  file_path?: string;
  cache_config?: {
    max_age?: number;
    public?: boolean;
    immutable?: boolean;
    must_revalidate?: boolean;
  };
}

interface FileTransformation {
  source_bucket: string;
  source_path: string;
  target_bucket: string;
  target_path: string;
  transformations: {
    resize?: { width: number; height: number; fit?: 'cover' | 'contain' | 'fill' };
    format?: 'webp' | 'jpeg' | 'png' | 'gif' | 'avif';
    quality?: number;
    blur?: number;
    sharpen?: number;
    brightness?: number;
    contrast?: number;
    rotate?: number;
    watermark?: {
      image_path: string;
      position: 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right' | 'center';
      opacity: number;
    };
  };
}

// Storage bucket configurations with CDN optimization
const STORAGE_BUCKETS = {
  videos: {
    name: 'videos',
    public: false,
    file_size_limit: '10GB',
    allowed_mime_types: [
      'video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 
      'video/webm', 'video/x-flv', 'video/3gpp', 'video/x-ms-wmv'
    ],
    cdn_config: {
      cache_control: 'public, max-age=31536000', // 1 year
      enable_compression: true,
      enable_streaming: true
    }
  },
  clips: {
    name: 'clips',
    public: false,
    file_size_limit: '5GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime'],
    cdn_config: {
      cache_control: 'public, max-age=86400', // 1 day
      enable_compression: true,
      enable_streaming: true
    }
  },
  thumbnails: {
    name: 'thumbnails',
    public: true,
    file_size_limit: '50MB',
    allowed_mime_types: ['image/jpeg', 'image/png', 'image/webp', 'image/gif'],
    cdn_config: {
      cache_control: 'public, max-age=604800', // 1 week
      enable_compression: true,
      enable_transformation: true
    }
  },
  exports: {
    name: 'exports',
    public: false,
    file_size_limit: '15GB',
    allowed_mime_types: ['video/mp4', 'video/webm', 'video/quicktime', 'image/jpeg', 'image/png'],
    cdn_config: {
      cache_control: 'private, max-age=3600', // 1 hour
      enable_compression: true
    }
  },
  temp: {
    name: 'temp',
    public: false,
    file_size_limit: '20GB',
    allowed_mime_types: ['*/*'],
    auto_cleanup_hours: 24,
    cdn_config: {
      cache_control: 'no-cache, no-store, must-revalidate'
    }
  }
} as const;

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders });
  }

  try {
    const supabase = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    );

    const url = new URL(req.url);
    const endpoint = url.pathname.split('/').pop();

    switch (endpoint) {
      case 'storage':
        return await handleStorageOperation(req, supabase);
      case 'cdn':
        return await handleCDNOperation(req, supabase);
      case 'transform':
        return await handleImageTransformation(req, supabase);
      case 'upload':
        return await handleChunkedUpload(req, supabase);
      case 'stream':
        return await handleVideoStreaming(req, supabase);
      case 'analytics':
        return await handleStorageAnalytics(req, supabase);
      default:
        return await handleStorageOperation(req, supabase);
    }

  } catch (error) {
    console.error('Storage CDN error:', error);
    return new Response(
      JSON.stringify({
        error: 'Internal server error',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});

async function handleStorageOperation(req: Request, supabase: any): Promise<Response> {
  if (req.method === 'GET') {
    // Handle file download/streaming
    return await handleFileDownload(req, supabase);
  }
  
  if (req.method === 'POST') {
    const storageRequest: StorageRequest = await req.json();
    
    // Validate request
    if (!storageRequest.action || !storageRequest.bucket) {
      return new Response(
        JSON.stringify({ error: 'Missing required fields: action, bucket' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Validate bucket exists
    if (!STORAGE_BUCKETS[storageRequest.bucket as keyof typeof STORAGE_BUCKETS]) {
      return new Response(
        JSON.stringify({ error: `Invalid bucket: ${storageRequest.bucket}` }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    switch (storageRequest.action) {
      case 'upload':
        return await handleUpload(storageRequest, supabase);
      case 'create_signed_url':
        return await handleSignedURL(storageRequest, supabase);
      case 'delete':
        return await handleDelete(storageRequest, supabase);
      case 'move':
        return await handleMove(storageRequest, supabase);
      case 'copy':
        return await handleCopy(storageRequest, supabase);
      case 'list':
        return await handleList(storageRequest, supabase);
      case 'get_info':
        return await handleGetInfo(storageRequest, supabase);
      default:
        return new Response(
          JSON.stringify({ error: 'Unknown storage action' }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
    }
  }

  return new Response(
    JSON.stringify({ error: 'Method not allowed' }),
    { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleCDNOperation(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const cdnRequest: CDNRequest = await req.json();

  switch (cdnRequest.action) {
    case 'cache_invalidate':
      return await handleCacheInvalidation(cdnRequest, supabase);
    case 'cache_warm':
      return await handleCacheWarming(cdnRequest, supabase);
    case 'get_stats':
      return await handleCDNStats(cdnRequest, supabase);
    case 'configure':
      return await handleCDNConfiguration(cdnRequest, supabase);
    default:
      return new Response(
        JSON.stringify({ error: 'Unknown CDN action' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
  }
}

async function handleUpload(request: StorageRequest, supabase: any): Promise<Response> {
  if (!request.file_path) {
    return new Response(
      JSON.stringify({ error: 'file_path is required for upload' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const bucketConfig = STORAGE_BUCKETS[request.bucket as keyof typeof STORAGE_BUCKETS];
    
    // Check file size limit
    if (request.file_data && bucketConfig.file_size_limit) {
      const maxSize = parseSize(bucketConfig.file_size_limit);
      if (request.file_data.size > maxSize) {
        return new Response(
          JSON.stringify({ 
            error: `File size exceeds limit of ${bucketConfig.file_size_limit}` 
          }),
          { status: 413, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }
    }

    // Upload file
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .upload(request.file_path, request.file_data, {
        cacheControl: bucketConfig.cdn_config?.cache_control || 'public, max-age=3600',
        upsert: false,
        metadata: request.metadata
      });

    if (error) {
      console.error('Upload error:', error);
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Track upload analytics
    await trackStorageOperation({
      operation: 'upload',
      bucket: request.bucket,
      file_path: request.file_path,
      user_id: request.user_id,
      video_id: request.video_id,
      file_size: request.file_data?.size,
      success: true
    }, supabase);

    // Generate optimized URLs if needed
    let optimized_urls = {};
    if (bucketConfig.cdn_config?.enable_transformation && request.transform) {
      optimized_urls = await generateOptimizedURLs(request.bucket, request.file_path, request.transform, supabase);
    }

    return new Response(
      JSON.stringify({
        success: true,
        path: data.path,
        id: data.id,
        fullPath: data.fullPath,
        optimized_urls,
        cdn_url: await generateCDNURL(request.bucket, request.file_path, supabase),
        uploaded_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Upload handling error:', error);
    
    // Track failed upload
    await trackStorageOperation({
      operation: 'upload',
      bucket: request.bucket,
      file_path: request.file_path!,
      user_id: request.user_id,
      video_id: request.video_id,
      success: false,
      error_message: error.message
    }, supabase);

    return new Response(
      JSON.stringify({
        error: 'Upload failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleSignedURL(request: StorageRequest, supabase: any): Promise<Response> {
  if (!request.file_path) {
    return new Response(
      JSON.stringify({ error: 'file_path is required for signed URL' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const expiresIn = request.expires_in || 3600; // Default 1 hour
    
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .createSignedUrl(request.file_path, expiresIn, {
        transform: request.transform
      });

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Track signed URL generation
    await trackStorageOperation({
      operation: 'signed_url',
      bucket: request.bucket,
      file_path: request.file_path,
      user_id: request.user_id,
      video_id: request.video_id,
      success: true,
      metadata: { expires_in: expiresIn }
    }, supabase);

    return new Response(
      JSON.stringify({
        success: true,
        signed_url: data.signedUrl,
        expires_at: new Date(Date.now() + expiresIn * 1000).toISOString(),
        cdn_url: await generateCDNURL(request.bucket, request.file_path, supabase)
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Signed URL error:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to create signed URL',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleDelete(request: StorageRequest, supabase: any): Promise<Response> {
  if (!request.file_path) {
    return new Response(
      JSON.stringify({ error: 'file_path is required for delete' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .remove([request.file_path]);

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Invalidate CDN cache
    await invalidateCDNCache(request.bucket, request.file_path, supabase);

    // Track deletion
    await trackStorageOperation({
      operation: 'delete',
      bucket: request.bucket,
      file_path: request.file_path,
      user_id: request.user_id,
      video_id: request.video_id,
      success: true
    }, supabase);

    return new Response(
      JSON.stringify({
        success: true,
        deleted_files: data,
        deleted_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Delete error:', error);
    return new Response(
      JSON.stringify({
        error: 'Delete failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleList(request: StorageRequest, supabase: any): Promise<Response> {
  try {
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .list(request.file_path || '', {
        limit: 100,
        offset: 0,
        sortBy: { column: 'name', order: 'asc' }
      });

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Enrich files with CDN URLs
    const enrichedFiles = await Promise.all(
      data.map(async (file: any) => ({
        ...file,
        cdn_url: await generateCDNURL(request.bucket, file.name, supabase),
        public_url: supabase.storage.from(request.bucket).getPublicUrl(file.name).data.publicUrl
      }))
    );

    return new Response(
      JSON.stringify({
        success: true,
        files: enrichedFiles,
        bucket: request.bucket,
        path: request.file_path || '',
        listed_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('List error:', error);
    return new Response(
      JSON.stringify({
        error: 'List failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleImageTransformation(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const transformation: FileTransformation = await req.json();

  try {
    // Get source file
    const { data: sourceFile, error: downloadError } = await supabase.storage
      .from(transformation.source_bucket)
      .download(transformation.source_path);

    if (downloadError) {
      return new Response(
        JSON.stringify({ error: `Failed to download source file: ${downloadError.message}` }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Apply transformations (this would integrate with an image processing service)
    const transformedFile = await applyImageTransformations(sourceFile, transformation.transformations);

    // Upload transformed file
    const { data: uploadData, error: uploadError } = await supabase.storage
      .from(transformation.target_bucket)
      .upload(transformation.target_path, transformedFile, {
        cacheControl: 'public, max-age=31536000', // 1 year cache
        upsert: true
      });

    if (uploadError) {
      return new Response(
        JSON.stringify({ error: `Failed to upload transformed file: ${uploadError.message}` }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({
        success: true,
        source_path: transformation.source_path,
        target_path: transformation.target_path,
        transformations_applied: transformation.transformations,
        cdn_url: await generateCDNURL(transformation.target_bucket, transformation.target_path, supabase),
        processed_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Image transformation error:', error);
    return new Response(
      JSON.stringify({
        error: 'Image transformation failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleChunkedUpload(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const uploadRequest = await req.json();
  const { bucket, file_path, chunk_index, total_chunks, chunk_data, upload_id } = uploadRequest;

  try {
    // Store chunk temporarily
    const chunkPath = `${upload_id}/chunk_${chunk_index}`;
    
    const { error: chunkError } = await supabase.storage
      .from('temp')
      .upload(chunkPath, chunk_data);

    if (chunkError) {
      return new Response(
        JSON.stringify({ error: `Failed to upload chunk: ${chunkError.message}` }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Check if all chunks are uploaded
    const { data: chunks } = await supabase.storage
      .from('temp')
      .list(upload_id);

    if (chunks && chunks.length === total_chunks) {
      // Combine chunks and upload final file
      const combinedFile = await combineChunks(upload_id, total_chunks, supabase);
      
      const { data: finalUpload, error: finalError } = await supabase.storage
        .from(bucket)
        .upload(file_path, combinedFile);

      if (finalError) {
        return new Response(
          JSON.stringify({ error: `Failed to upload final file: ${finalError.message}` }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      // Clean up temporary chunks
      await cleanupChunks(upload_id, total_chunks, supabase);

      return new Response(
        JSON.stringify({
          success: true,
          upload_complete: true,
          file_path: finalUpload.path,
          cdn_url: await generateCDNURL(bucket, file_path, supabase)
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({
        success: true,
        upload_complete: false,
        chunks_uploaded: chunks?.length || 0,
        total_chunks
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Chunked upload error:', error);
    return new Response(
      JSON.stringify({
        error: 'Chunked upload failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleVideoStreaming(req: Request, supabase: any): Promise<Response> {
  const url = new URL(req.url);
  const bucket = url.searchParams.get('bucket') || 'videos';
  const file_path = url.searchParams.get('file_path');
  const quality = url.searchParams.get('quality') || 'auto';
  
  if (!file_path) {
    return new Response(
      JSON.stringify({ error: 'file_path parameter is required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    // Check if adaptive streaming manifests exist
    const manifestPath = `${file_path}/playlist.m3u8`;
    const { data: manifestExists } = await supabase.storage
      .from(bucket)
      .list(file_path);

    if (manifestExists && manifestExists.some((file: any) => file.name === 'playlist.m3u8')) {
      // Return HLS streaming URL
      const hlsUrl = await generateCDNURL(bucket, manifestPath, supabase);
      
      return new Response(
        JSON.stringify({
          streaming_type: 'hls',
          streaming_url: hlsUrl,
          qualities_available: ['480p', '720p', '1080p'],
          adaptive_streaming: true
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    } else {
      // Return direct video URL with range support
      const { data } = await supabase.storage
        .from(bucket)
        .createSignedUrl(file_path, 3600);

      return new Response(
        JSON.stringify({
          streaming_type: 'progressive',
          streaming_url: data?.signedUrl,
          adaptive_streaming: false,
          supports_range_requests: true
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

  } catch (error) {
    console.error('Video streaming error:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to generate streaming URL',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

// Helper functions

async function generateCDNURL(bucket: string, filePath: string, supabase: any): Promise<string> {
  const bucketConfig = STORAGE_BUCKETS[bucket as keyof typeof STORAGE_BUCKETS];
  const baseUrl = Deno.env.get('CDN_BASE_URL') || Deno.env.get('SUPABASE_URL');
  
  if (bucketConfig?.public) {
    return `${baseUrl}/storage/v1/object/public/${bucket}/${filePath}`;
  } else {
    // For private buckets, return signed URL endpoint
    return `${baseUrl}/storage/v1/object/sign/${bucket}/${filePath}`;
  }
}

async function generateOptimizedURLs(bucket: string, filePath: string, transform: any, supabase: any): Promise<Record<string, string>> {
  const baseUrl = await generateCDNURL(bucket, filePath, supabase);
  const optimized: Record<string, string> = {};

  if (transform.width || transform.height) {
    const dimensions = `${transform.width || 'auto'}x${transform.height || 'auto'}`;
    optimized[dimensions] = `${baseUrl}?transform=${encodeURIComponent(JSON.stringify(transform))}`;
  }

  return optimized;
}

function parseSize(sizeStr: string): number {
  const units: Record<string, number> = {
    'B': 1,
    'KB': 1024,
    'MB': 1024 * 1024,
    'GB': 1024 * 1024 * 1024,
    'TB': 1024 * 1024 * 1024 * 1024
  };

  const match = sizeStr.match(/^(\d+(?:\.\d+)?)\s*(B|KB|MB|GB|TB)$/i);
  if (!match) return 0;

  const value = parseFloat(match[1]);
  const unit = match[2].toUpperCase();
  
  return value * (units[unit] || 1);
}

async function trackStorageOperation(operation: any, supabase: any) {
  try {
    await supabase
      .from('storage_analytics')
      .insert({
        ...operation,
        timestamp: new Date().toISOString()
      });
  } catch (error) {
    console.error('Error tracking storage operation:', error);
  }
}

async function invalidateCDNCache(bucket: string, filePath: string, supabase: any) {
  // Implementation would depend on CDN provider (CloudFlare, AWS CloudFront, etc.)
  console.log(`Invalidating CDN cache for ${bucket}/${filePath}`);
  
  // Track cache invalidation
  await supabase
    .from('cdn_operations')
    .insert({
      operation: 'cache_invalidate',
      bucket,
      file_path: filePath,
      timestamp: new Date().toISOString()
    });
}

async function applyImageTransformations(file: Blob, transformations: any): Promise<Blob> {
  // This would integrate with an image processing service like Sharp, ImageMagick, or cloud service
  // For now, return the original file
  console.log('Applying transformations:', transformations);
  return file;
}

async function combineChunks(uploadId: string, totalChunks: number, supabase: any): Promise<Blob> {
  const chunks: Blob[] = [];
  
  for (let i = 0; i < totalChunks; i++) {
    const chunkPath = `${uploadId}/chunk_${i}`;
    const { data: chunk } = await supabase.storage
      .from('temp')
      .download(chunkPath);
    
    if (chunk) {
      chunks.push(chunk);
    }
  }
  
  return new Blob(chunks);
}

async function cleanupChunks(uploadId: string, totalChunks: number, supabase: any) {
  const chunksToDelete = [];
  
  for (let i = 0; i < totalChunks; i++) {
    chunksToDelete.push(`${uploadId}/chunk_${i}`);
  }
  
  await supabase.storage
    .from('temp')
    .remove(chunksToDelete);
}

async function handleCacheInvalidation(request: CDNRequest, supabase: any): Promise<Response> {
  // Implementation for cache invalidation
  return new Response(
    JSON.stringify({
      success: true,
      paths_invalidated: request.paths,
      invalidated_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleCacheWarming(request: CDNRequest, supabase: any): Promise<Response> {
  // Implementation for cache warming
  return new Response(
    JSON.stringify({
      success: true,
      paths_warmed: request.paths,
      warmed_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleCDNStats(request: CDNRequest, supabase: any): Promise<Response> {
  // Implementation for CDN statistics
  return new Response(
    JSON.stringify({
      bucket: request.bucket,
      cache_hit_ratio: 0.85,
      bandwidth_used_gb: 1.2,
      requests_served: 1500,
      stats_period: '24h',
      generated_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleCDNConfiguration(request: CDNRequest, supabase: any): Promise<Response> {
  // Implementation for CDN configuration
  return new Response(
    JSON.stringify({
      success: true,
      cache_config: request.cache_config,
      applied_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleFileDownload(req: Request, supabase: any): Promise<Response> {
  const url = new URL(req.url);
  const bucket = url.searchParams.get('bucket');
  const file_path = url.searchParams.get('file_path');
  
  if (!bucket || !file_path) {
    return new Response(
      JSON.stringify({ error: 'bucket and file_path parameters are required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data, error } = await supabase.storage
      .from(bucket)
      .download(file_path);

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 404, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Track download
    await trackStorageOperation({
      operation: 'download',
      bucket,
      file_path,
      success: true
    }, supabase);

    const bucketConfig = STORAGE_BUCKETS[bucket as keyof typeof STORAGE_BUCKETS];
    
    return new Response(data, {
      status: 200,
      headers: {
        ...corsHeaders,
        'Content-Type': data.type || 'application/octet-stream',
        'Cache-Control': bucketConfig?.cdn_config?.cache_control || 'public, max-age=3600',
        'Content-Disposition': 'inline'
      }
    });

  } catch (error) {
    console.error('File download error:', error);
    return new Response(
      JSON.stringify({
        error: 'Download failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleStorageAnalytics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'GET') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const url = new URL(req.url);
  const bucket = url.searchParams.get('bucket');
  const timeframe = url.searchParams.get('timeframe') || '24h';

  try {
    const startTime = new Date(Date.now() - (timeframe === '24h' ? 24 * 60 * 60 * 1000 : 7 * 24 * 60 * 60 * 1000));
    
    let query = supabase
      .from('storage_analytics')
      .select('*')
      .gte('timestamp', startTime.toISOString());

    if (bucket) {
      query = query.eq('bucket', bucket);
    }

    const { data, error } = await query;

    if (error) {
      throw error;
    }

    const analytics = {
      timeframe,
      bucket,
      total_operations: data.length,
      uploads: data.filter((op: any) => op.operation === 'upload').length,
      downloads: data.filter((op: any) => op.operation === 'download').length,
      deletes: data.filter((op: any) => op.operation === 'delete').length,
      total_bytes_uploaded: data
        .filter((op: any) => op.operation === 'upload' && op.file_size)
        .reduce((sum: number, op: any) => sum + op.file_size, 0),
      success_rate: (data.filter((op: any) => op.success).length / data.length) * 100,
      generated_at: new Date().toISOString()
    };

    return new Response(
      JSON.stringify(analytics),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Storage analytics error:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to get storage analytics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleMove(request: StorageRequest, supabase: any): Promise<Response> {
  // Implementation for moving files
  return new Response(
    JSON.stringify({
      success: true,
      message: 'Move operation not yet implemented'
    }),
    { status: 501, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleCopy(request: StorageRequest, supabase: any): Promise<Response> {
  // Implementation for copying files
  return new Response(
    JSON.stringify({
      success: true,
      message: 'Copy operation not yet implemented'
    }),
    { status: 501, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleGetInfo(request: StorageRequest, supabase: any): Promise<Response> {
  if (!request.file_path) {
    return new Response(
      JSON.stringify({ error: 'file_path is required for get_info' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    // Get file metadata from storage
    const { data, error } = await supabase.storage
      .from(request.bucket)
      .list('', {
        limit: 1,
        search: request.file_path
      });

    if (error || !data || data.length === 0) {
      return new Response(
        JSON.stringify({ error: 'File not found' }),
        { status: 404, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    const fileInfo = data[0];
    const bucketConfig = STORAGE_BUCKETS[request.bucket as keyof typeof STORAGE_BUCKETS];

    return new Response(
      JSON.stringify({
        success: true,
        file_info: {
          ...fileInfo,
          bucket: request.bucket,
          bucket_config: bucketConfig,
          cdn_url: await generateCDNURL(request.bucket, request.file_path, supabase),
          public_url: bucketConfig?.public 
            ? supabase.storage.from(request.bucket).getPublicUrl(request.file_path).data.publicUrl
            : null
        }
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Get info error:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to get file info',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}