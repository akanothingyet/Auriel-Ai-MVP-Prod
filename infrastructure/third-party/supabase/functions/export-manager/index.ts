import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};

interface ExportRequest {
  videoId?: string;
  clipId?: string;
  platform: 'tiktok' | 'youtube' | 'instagram' | 'twitter' | 'facebook';
  exportSettings: {
    resolution?: string;
    quality?: string;
    format?: string;
    aspectRatio?: string;
    addWatermark?: boolean;
    customThumbnail?: string;
    title?: string;
    description?: string;
    tags?: string[];
    publishImmediately?: boolean;
    scheduledTime?: string;
  };
}

interface PlatformConfig {
  name: string;
  maxDuration: number;
  recommendedResolution: string;
  supportedFormats: string[];
  maxFileSize: number;
  aspectRatios: string[];
  apiEndpoint?: string;
}

const PLATFORM_CONFIGS: Record<string, PlatformConfig> = {
  tiktok: {
    name: 'TikTok',
    maxDuration: 180, // 3 minutes
    recommendedResolution: '1080x1920',
    supportedFormats: ['mp4', 'mov'],
    maxFileSize: 287762432, // 274 MB
    aspectRatios: ['9:16', '1:1']
  },
  youtube: {
    name: 'YouTube',
    maxDuration: 43200, // 12 hours for verified accounts
    recommendedResolution: '1920x1080',
    supportedFormats: ['mp4', 'mov', 'avi', 'wmv', 'flv', 'webm'],
    maxFileSize: 137438953472, // 128 GB
    aspectRatios: ['16:9', '9:16', '1:1', '4:3']
  },
  instagram: {
    name: 'Instagram',
    maxDuration: 60, // 1 minute for reels, 15 minutes for IGTV
    recommendedResolution: '1080x1920',
    supportedFormats: ['mp4', 'mov'],
    maxFileSize: 4294967296, // 4 GB
    aspectRatios: ['9:16', '1:1', '4:5']
  },
  twitter: {
    name: 'Twitter',
    maxDuration: 140, // 2 minutes 20 seconds
    recommendedResolution: '1280x720',
    supportedFormats: ['mp4', 'mov'],
    maxFileSize: 536870912, // 512 MB
    aspectRatios: ['16:9', '1:1', '9:16']
  },
  facebook: {
    name: 'Facebook',
    maxDuration: 14400, // 4 hours
    recommendedResolution: '1920x1080',
    supportedFormats: ['mp4', 'mov', '3gp'],
    maxFileSize: 10737418240, // 10 GB
    aspectRatios: ['16:9', '9:16', '1:1', '4:5']
  }
};

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders });
  }

  try {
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
      const exportRequest: ExportRequest = await req.json();
      
      if (!exportRequest.platform || (!exportRequest.videoId && !exportRequest.clipId)) {
        return new Response(
          JSON.stringify({ error: 'Platform and either videoId or clipId required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      const platformConfig = PLATFORM_CONFIGS[exportRequest.platform];
      if (!platformConfig) {
        return new Response(
          JSON.stringify({ error: 'Unsupported platform' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Get video or clip information
      let sourceData: any;
      let teamId: string;

      if (exportRequest.clipId) {
        const { data: clip, error: clipError } = await supabase
          .from('video_clips')
          .select(`
            *,
            videos (*)
          `)
          .eq('id', exportRequest.clipId)
          .single();

        if (clipError || !clip) {
          return new Response(
            JSON.stringify({ error: 'Clip not found' }),
            { 
              status: 404, 
              headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
            }
          );
        }

        sourceData = clip;
        teamId = clip.team_id;
      } else {
        const { data: video, error: videoError } = await supabase
          .from('videos')
          .select('*')
          .eq('id', exportRequest.videoId)
          .single();

        if (videoError || !video) {
          return new Response(
            JSON.stringify({ error: 'Video not found' }),
            { 
              status: 404, 
              headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
            }
          );
        }

        sourceData = video;
        teamId = video.team_id;
      }

      // Verify user is team member
      const { data: membership } = await supabase
        .from('team_members')
        .select('role')
        .eq('team_id', teamId)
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

      // Create export job
      const exportJobId = crypto.randomUUID();
      
      const { error: insertError } = await supabase
        .from('export_jobs')
        .insert({
          id: exportJobId,
          video_id: exportRequest.videoId,
          clip_id: exportRequest.clipId,
          platform: exportRequest.platform,
          export_settings: {
            ...exportRequest.exportSettings,
            platform_config: platformConfig
          },
          status: 'pending',
          created_by: user.id
        });

      if (insertError) {
        return new Response(
          JSON.stringify({ error: 'Failed to create export job' }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Prepare export parameters
      const exportParams = {
        export_job_id: exportJobId,
        source_type: exportRequest.clipId ? 'clip' : 'video',
        source_id: exportRequest.clipId || exportRequest.videoId,
        platform: exportRequest.platform,
        settings: {
          resolution: exportRequest.exportSettings.resolution || platformConfig.recommendedResolution,
          quality: exportRequest.exportSettings.quality || 'high',
          format: exportRequest.exportSettings.format || 'mp4',
          aspect_ratio: exportRequest.exportSettings.aspectRatio || platformConfig.aspectRatios[0],
          add_watermark: exportRequest.exportSettings.addWatermark || false,
          max_duration: platformConfig.maxDuration,
          max_file_size: platformConfig.maxFileSize
        },
        metadata: {
          title: exportRequest.exportSettings.title,
          description: exportRequest.exportSettings.description,
          tags: exportRequest.exportSettings.tags || [],
          custom_thumbnail: exportRequest.exportSettings.customThumbnail
        },
        publish_settings: {
          publish_immediately: exportRequest.exportSettings.publishImmediately || false,
          scheduled_time: exportRequest.exportSettings.scheduledTime
        }
      };

      // Trigger export processing
      try {
        const exportResponse = await fetch(`${Deno.env.get('AI_PROCESSOR_URL')}/export/process`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${Deno.env.get('AI_PROCESSOR_API_KEY')}`
          },
          body: JSON.stringify(exportParams)
        });

        if (!exportResponse.ok) {
          throw new Error(`Export processor responded with ${exportResponse.status}`);
        }

        // Update export job status
        await supabase
          .from('export_jobs')
          .update({ 
            status: 'processing',
            updated_at: new Date().toISOString()
          })
          .eq('id', exportJobId);

        return new Response(
          JSON.stringify({
            exportJobId,
            status: 'processing',
            platform: exportRequest.platform,
            estimated_completion: '2-10 minutes'
          }),
          { 
            status: 200, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );

      } catch (error) {
        console.error('Export processing failed:', error);
        
        // Update export job with error
        await supabase
          .from('export_jobs')
          .update({ 
            status: 'failed',
            error_message: error.message,
            updated_at: new Date().toISOString()
          })
          .eq('id', exportJobId);

        return new Response(
          JSON.stringify({ 
            error: 'Failed to start export processing',
            exportJobId,
            details: error.message
          }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }
    }

    // Get export status
    if (req.method === 'GET') {
      const url = new URL(req.url);
      const exportJobId = url.searchParams.get('exportJobId');
      
      if (!exportJobId) {
        return new Response(
          JSON.stringify({ error: 'Export job ID required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      const { data: exportJob, error: jobError } = await supabase
        .from('export_jobs')
        .select(`
          *,
          videos (title, team_id),
          video_clips (title, team_id)
        `)
        .eq('id', exportJobId)
        .single();

      if (jobError || !exportJob) {
        return new Response(
          JSON.stringify({ error: 'Export job not found' }),
          { 
            status: 404, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Verify user has access to this export job
      const teamId = exportJob.videos?.team_id || exportJob.video_clips?.team_id;
      const { data: membership } = await supabase
        .from('team_members')
        .select('role')
        .eq('team_id', teamId)
        .eq('user_id', user.id)
        .single();

      if (!membership && exportJob.created_by !== user.id) {
        return new Response(
          JSON.stringify({ error: 'Not authorized to view this export job' }),
          { 
            status: 403, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      return new Response(
        JSON.stringify({
          exportJobId,
          status: exportJob.status,
          platform: exportJob.platform,
          export_settings: exportJob.export_settings,
          output_path: exportJob.output_path,
          published_url: exportJob.published_url,
          published_at: exportJob.published_at,
          error_message: exportJob.error_message,
          created_at: exportJob.created_at,
          updated_at: exportJob.updated_at
        }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    // Webhook endpoint for platform publishing confirmation
    if (req.method === 'PUT') {
      const { 
        exportJobId, 
        status, 
        publishedUrl, 
        platformResponse, 
        error 
      } = await req.json();
      
      if (!exportJobId) {
        return new Response(
          JSON.stringify({ error: 'Export job ID required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      const updateData: any = {
        status,
        updated_at: new Date().toISOString()
      };

      if (publishedUrl) {
        updateData.published_url = publishedUrl;
        updateData.published_at = new Date().toISOString();
      }

      if (platformResponse) {
        updateData.platform_response = platformResponse;
      }

      if (error) {
        updateData.error_message = error;
      }

      const { error: updateError } = await supabase
        .from('export_jobs')
        .update(updateData)
        .eq('id', exportJobId);

      if (updateError) {
        return new Response(
          JSON.stringify({ error: 'Failed to update export job' }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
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