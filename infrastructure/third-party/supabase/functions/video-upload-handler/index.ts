import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};

interface VideoUploadRequest {
  action?: 'initialize' | 'finalize';
  fileName?: string;
  filename?: string; // Support both naming conventions
  fileSize?: number;
  totalSize?: number; // Support both naming conventions
  mimeType?: string;
  contentType?: string; // Support both naming conventions
  metadata?: {
    title?: string;
    description?: string;
    tags?: string[];
  };
  teamId?: string;
  userId?: string;
  uploadId?: string;
  videoId?: string;
}

interface UploadResponse {
  videoId: string;
  uploadUrl: string;
  processingStatus: string;
}

serve(async (req) => {
  // Handle CORS preflight requests
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders });
  }

  try {
    // Initialize Supabase client
    const supabase = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    );

    // Verify authentication
    const authHeader = req.headers.get('Authorization')!;
    const { data: { user }, error: authError } = await supabase.auth.getUser(
      authHeader.replace('Bearer ', '')
    );

    if (authError || !user) {
      return new Response(
        JSON.stringify({ error: 'Unauthorized' }),
        { 
          status: 401, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    if (req.method === 'POST') {
      const uploadRequest: VideoUploadRequest = await req.json();
      
      // Validate request
      if (!uploadRequest.fileName || !uploadRequest.fileSize || !uploadRequest.teamId) {
        return new Response(
          JSON.stringify({ error: 'Missing required fields' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Verify user is member of the team
      const { data: membership } = await supabase
        .from('team_members')
        .select('role')
        .eq('team_id', uploadRequest.teamId)
        .eq('user_id', user.id)
        .single();

      if (!membership) {
        return new Response(
          JSON.stringify({ error: 'Not authorized for this team' }),
          { 
            status: 403, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Generate video ID and file path
      const videoId = crypto.randomUUID();
      const filePath = `videos/${uploadRequest.teamId}/${videoId}/${uploadRequest.fileName}`;

      try {
        // Create video record
        const { error: insertError } = await supabase
          .from('videos')
          .insert({
            id: videoId,
            title: uploadRequest.metadata.title,
            description: uploadRequest.metadata.description || '',
            file_path: filePath,
            file_size: uploadRequest.fileSize,
            format: uploadRequest.mimeType,
            processing_status: 'pending',
            metadata: {
              ...uploadRequest.metadata,
              original_filename: uploadRequest.fileName
            },
            team_id: teamId,
            uploaded_by: user.id
          });

        if (insertError) {
          console.error('Database insert error:', insertError);
          throw insertError;
        }

        // Generate signed upload URL
        const { data: uploadData, error: uploadError } = await supabase.storage
          .from('videos')
          .createSignedUploadUrl(filePath, {
            upsert: false
          });

        if (uploadError) {
          console.error('Upload URL generation error:', uploadError);
          throw uploadError;
        }

        // Queue for AI processing
        await supabase
          .from('processing_queue')
          .insert({
            video_id: videoId,
            task_type: 'full_analysis',
            priority: 5,
            parameters: {
              ai_systems: [
                'face_detection', 'emotion_analysis', 'sentiment_analysis',
                'object_detection', 'scene_classification', 'audio_analysis',
                'speech_recognition', 'music_detection', 'viral_prediction',
                'engagement_scoring', 'quality_assessment', 'thumbnail_extraction'
              ],
              quality_settings: 'high',
              generate_clips: true,
              clip_duration_range: [15, 60]
            },
            status: 'pending'
          });

        // Notify via webhook if configured
        const { data: webhooks } = await supabase
          .from('webhook_configs')
          .select('*')
          .eq('team_id', uploadRequest.teamId)
          .eq('is_active', true);

        if (webhooks && webhooks.length > 0) {
          // Send webhook notifications asynchronously
          webhooks.forEach(async (webhook) => {
            try {
              await fetch(webhook.webhook_url, {
                method: 'POST',
                headers: {
                  'Content-Type': 'application/json',
                  'X-Webhook-Secret': webhook.secret_key || ''
                },
                body: JSON.stringify({
                  event: 'video.uploaded',
                  data: {
                    video_id: videoId,
                    title: uploadRequest.metadata.title,
                    team_id: teamId,
                    uploaded_by: user.id,
                    file_size: uploadRequest.fileSize,
                    timestamp: new Date().toISOString()
                  }
                })
              });
            } catch (webhookError) {
              console.error('Webhook notification failed:', webhookError);
            }
          });
        }

        const response: UploadResponse = {
          videoId,
          uploadUrl: uploadData.signedUrl,
          processingStatus: 'pending'
        };

        return new Response(
          JSON.stringify(response),
          { 
            status: 200, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );

      } catch (error) {
        console.error('Video upload setup failed:', error);
        
        // Clean up video record if it was created
        await supabase
          .from('videos')
          .delete()
          .eq('id', videoId);

        return new Response(
          JSON.stringify({ 
            error: 'Failed to setup video upload',
            details: error.message 
          }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }
    }

    // Handle upload completion notification
    if (req.method === 'PUT') {
      const { videoId, status } = await req.json();
      
      if (!videoId) {
        return new Response(
          JSON.stringify({ error: 'Video ID required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Update video status
      const { error: updateError } = await supabase
        .from('videos')
        .update({ 
          processing_status: status === 'uploaded' ? 'processing' : 'failed',
          updated_at: new Date().toISOString()
        })
        .eq('id', videoId);

      if (updateError) {
        return new Response(
          JSON.stringify({ error: 'Failed to update video status' }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // If upload successful, trigger AI processing
      if (status === 'uploaded') {
        // Update processing queue to start processing
        await supabase
          .from('processing_queue')
          .update({ 
            status: 'pending',
            updated_at: new Date().toISOString()
          })
          .eq('video_id', videoId)
          .eq('status', 'pending');

        console.log(`Video ${videoId} upload completed, AI processing queued`);
      }

      return new Response(
        JSON.stringify({ success: true }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { 
        status: 405, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    );

  } catch (error) {
    console.error('Function error:', error);
    return new Response(
      JSON.stringify({ 
        error: 'Internal server error',
        details: error.message 
      }),
      { 
        status: 500, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    );
  }
});