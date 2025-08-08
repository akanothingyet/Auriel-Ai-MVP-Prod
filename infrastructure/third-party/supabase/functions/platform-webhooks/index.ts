import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type, x-webhook-secret',
};

interface WebhookConfig {
  id: string;
  team_id: string;
  platform: string;
  webhook_url: string;
  secret_key: string;
  configuration: Record<string, any>;
  is_active: boolean;
}

interface PlatformWebhook {
  platform: string;
  event: string;
  data: Record<string, any>;
  timestamp: string;
  signature?: string;
}

// Platform-specific webhook processors
const PLATFORM_PROCESSORS = {
  tiktok: {
    verifySignature: (payload: string, signature: string, secret: string): boolean => {
      // TikTok webhook signature verification
      const crypto = globalThis.crypto;
      const encoder = new TextEncoder();
      const key = encoder.encode(secret);
      const data = encoder.encode(payload);
      
      return crypto.subtle.importKey(
        'raw',
        key,
        { name: 'HMAC', hash: 'SHA-256' },
        false,
        ['verify']
      ).then(cryptoKey => 
        crypto.subtle.verify(
          'HMAC',
          cryptoKey,
          new Uint8Array(signature.split('').map(c => c.charCodeAt(0))),
          data
        )
      );
    },
    processEvent: (event: any) => {
      switch (event.type) {
        case 'video.published':
          return {
            event_type: 'video_published',
            video_id: event.data.video_id,
            platform_video_id: event.data.id,
            published_url: event.data.share_url,
            status: 'published'
          };
        case 'video.failed':
          return {
            event_type: 'video_failed',
            video_id: event.data.video_id,
            error: event.data.error_message,
            status: 'failed'
          };
        default:
          return null;
      }
    }
  },

  youtube: {
    verifySignature: (payload: string, signature: string, secret: string): boolean => {
      // YouTube webhook signature verification
      const crypto = globalThis.crypto;
      const encoder = new TextEncoder();
      const key = encoder.encode(secret);
      const data = encoder.encode(payload);
      
      return crypto.subtle.importKey(
        'raw',
        key,
        { name: 'HMAC', hash: 'SHA-256' },
        false,
        ['verify']
      ).then(cryptoKey => 
        crypto.subtle.verify(
          'HMAC',
          cryptoKey,
          new Uint8Array(signature.split('').map(c => c.charCodeAt(0))),
          data
        )
      );
    },
    processEvent: (event: any) => {
      switch (event.kind) {
        case 'youtube#video':
          if (event.snippet.publishedAt) {
            return {
              event_type: 'video_published',
              platform_video_id: event.id,
              published_url: `https://www.youtube.com/watch?v=${event.id}`,
              status: 'published',
              metadata: {
                title: event.snippet.title,
                description: event.snippet.description,
                tags: event.snippet.tags,
                category: event.snippet.categoryId
              }
            };
          }
          break;
        case 'youtube#videoProcessingFailed':
          return {
            event_type: 'video_failed',
            platform_video_id: event.id,
            error: event.processingFailureReason,
            status: 'failed'
          };
      }
      return null;
    }
  },

  instagram: {
    verifySignature: (payload: string, signature: string, secret: string): boolean => {
      // Instagram webhook signature verification (Facebook format)
      const crypto = globalThis.crypto;
      const encoder = new TextEncoder();
      const key = encoder.encode(secret);
      const data = encoder.encode(payload);
      
      return crypto.subtle.importKey(
        'raw',
        key,
        { name: 'HMAC', hash: 'SHA-1' },
        false,
        ['verify']
      ).then(cryptoKey => 
        crypto.subtle.verify(
          'HMAC',
          cryptoKey,
          new Uint8Array(signature.replace('sha1=', '').split('').map(c => c.charCodeAt(0))),
          data
        )
      );
    },
    processEvent: (event: any) => {
      if (event.object === 'instagram') {
        for (const entry of event.entry) {
          for (const change of entry.changes) {
            if (change.field === 'media' && change.value.media_type === 'VIDEO') {
              return {
                event_type: 'video_published',
                platform_video_id: change.value.id,
                published_url: change.value.permalink,
                status: 'published',
                metadata: {
                  caption: change.value.caption,
                  media_type: change.value.media_type,
                  timestamp: change.value.timestamp
                }
              };
            }
          }
        }
      }
      return null;
    }
  },

  twitter: {
    verifySignature: (payload: string, signature: string, secret: string): boolean => {
      // Twitter webhook signature verification
      const crypto = globalThis.crypto;
      const encoder = new TextEncoder();
      const key = encoder.encode(secret);
      const data = encoder.encode(payload);
      
      return crypto.subtle.importKey(
        'raw',
        key,
        { name: 'HMAC', hash: 'SHA-256' },
        false,
        ['verify']
      ).then(cryptoKey => 
        crypto.subtle.verify(
          'HMAC',
          cryptoKey,
          new Uint8Array(signature.replace('sha256=', '').split('').map(c => c.charCodeAt(0))),
          data
        )
      );
    },
    processEvent: (event: any) => {
      if (event.tweet_create_events) {
        for (const tweet of event.tweet_create_events) {
          if (tweet.extended_entities?.media) {
            for (const media of tweet.extended_entities.media) {
              if (media.type === 'video') {
                return {
                  event_type: 'video_published',
                  platform_video_id: tweet.id_str,
                  published_url: `https://twitter.com/i/status/${tweet.id_str}`,
                  status: 'published',
                  metadata: {
                    text: tweet.text,
                    created_at: tweet.created_at,
                    media_url: media.media_url_https
                  }
                };
              }
            }
          }
        }
      }
      return null;
    }
  },

  facebook: {
    verifySignature: (payload: string, signature: string, secret: string): boolean => {
      // Facebook webhook signature verification
      const crypto = globalThis.crypto;
      const encoder = new TextEncoder();
      const key = encoder.encode(secret);
      const data = encoder.encode(payload);
      
      return crypto.subtle.importKey(
        'raw',
        key,
        { name: 'HMAC', hash: 'SHA-1' },
        false,
        ['verify']
      ).then(cryptoKey => 
        crypto.subtle.verify(
          'HMAC',
          cryptoKey,
          new Uint8Array(signature.replace('sha1=', '').split('').map(c => c.charCodeAt(0))),
          data
        )
      );
    },
    processEvent: (event: any) => {
      if (event.object === 'page') {
        for (const entry of event.entry) {
          for (const change of entry.changes) {
            if (change.field === 'feed' && change.value.item === 'video') {
              return {
                event_type: 'video_published',
                platform_video_id: change.value.post_id,
                published_url: change.value.permalink_url,
                status: 'published',
                metadata: {
                  message: change.value.message,
                  created_time: change.value.created_time
                }
              };
            }
          }
        }
      }
      return null;
    }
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

    const url = new URL(req.url);
    const platform = url.pathname.split('/').pop();

    if (!platform || !PLATFORM_PROCESSORS[platform as keyof typeof PLATFORM_PROCESSORS]) {
      return new Response(
        JSON.stringify({ error: 'Unsupported platform' }),
        { 
          status: 400, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    const processor = PLATFORM_PROCESSORS[platform as keyof typeof PLATFORM_PROCESSORS];

    if (req.method === 'GET') {
      // Handle webhook verification challenges
      const challenge = url.searchParams.get('hub.challenge');
      const verifyToken = url.searchParams.get('hub.verify_token');
      
      if (challenge && verifyToken) {
        // Verify the token matches our configured token
        const expectedToken = Deno.env.get(`${platform.toUpperCase()}_WEBHOOK_VERIFY_TOKEN`);
        
        if (verifyToken === expectedToken) {
          return new Response(challenge, {
            status: 200,
            headers: { 'Content-Type': 'text/plain' }
          });
        } else {
          return new Response('Forbidden', { status: 403 });
        }
      }

      return new Response(
        JSON.stringify({ platform, status: 'webhook_endpoint_active' }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    if (req.method === 'POST') {
      const payload = await req.text();
      const signature = req.headers.get('x-hub-signature-256') || 
                       req.headers.get('x-hub-signature') ||
                       req.headers.get('x-signature');
      
      // Get webhook configuration for this platform
      const { data: webhookConfigs } = await supabase
        .from('webhook_configs')
        .select('*')
        .eq('platform', platform)
        .eq('is_active', true);

      if (!webhookConfigs || webhookConfigs.length === 0) {
        return new Response(
          JSON.stringify({ error: 'No active webhook configuration found' }),
          { 
            status: 404, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      let validWebhook: WebhookConfig | null = null;

      // Verify signature against all configured webhooks
      for (const config of webhookConfigs) {
        if (signature) {
          try {
            const isValid = await processor.verifySignature(payload, signature, config.secret_key);
            if (isValid) {
              validWebhook = config;
              break;
            }
          } catch (error) {
            console.error(`Signature verification failed for webhook ${config.id}:`, error);
          }
        }
      }

      if (!validWebhook && signature) {
        return new Response(
          JSON.stringify({ error: 'Invalid webhook signature' }),
          { 
            status: 401, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Use first active webhook if no signature verification
      validWebhook = validWebhook || webhookConfigs[0];

      try {
        const event = JSON.parse(payload);
        const processedEvent = processor.processEvent(event);

        if (!processedEvent) {
          return new Response(
            JSON.stringify({ message: 'Event not processed' }),
            { 
              status: 200, 
              headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
            }
          );
        }

        // Find matching export job
        let exportJob = null;
        
        if (processedEvent.video_id) {
          const { data: job } = await supabase
            .from('export_jobs')
            .select('*')
            .eq('video_id', processedEvent.video_id)
            .eq('platform', platform)
            .eq('status', 'processing')
            .order('created_at', { ascending: false })
            .limit(1)
            .single();
          
          exportJob = job;
        } else if (processedEvent.platform_video_id) {
          // Try to find by platform response data
          const { data: jobs } = await supabase
            .from('export_jobs')
            .select('*')
            .eq('platform', platform)
            .eq('status', 'processing');

          exportJob = jobs?.find(job => 
            job.platform_response?.video_id === processedEvent.platform_video_id
          );
        }

        if (exportJob) {
          // Update export job with webhook data
          const updateData: any = {
            status: processedEvent.status,
            updated_at: new Date().toISOString()
          };

          if (processedEvent.published_url) {
            updateData.published_url = processedEvent.published_url;
            updateData.published_at = new Date().toISOString();
          }

          if (processedEvent.error) {
            updateData.error_message = processedEvent.error;
          }

          updateData.platform_response = {
            ...exportJob.platform_response,
            webhook_event: processedEvent,
            platform_video_id: processedEvent.platform_video_id,
            received_at: new Date().toISOString()
          };

          await supabase
            .from('export_jobs')
            .update(updateData)
            .eq('id', exportJob.id);

          console.log(`Updated export job ${exportJob.id} with ${platform} webhook data`);
        }

        // Send real-time notification
        const notificationPayload = {
          event_type: 'platform_webhook_received',
          platform,
          team_id: validWebhook.team_id,
          export_job_id: exportJob?.id,
          data: processedEvent,
          timestamp: new Date().toISOString()
        };

        // Use Supabase realtime to notify clients
        await supabase
          .from('system_metrics')
          .insert({
            metric_type: 'webhook_event',
            metric_name: `${platform}_webhook_received`,
            metric_value: 1,
            metadata: notificationPayload,
            service_name: 'platform-webhooks'
          });

        return new Response(
          JSON.stringify({ 
            message: 'Webhook processed successfully',
            platform,
            event_type: processedEvent.event_type,
            export_job_id: exportJob?.id
          }),
          { 
            status: 200, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );

      } catch (error) {
        console.error(`Error processing ${platform} webhook:`, error);
        
        return new Response(
          JSON.stringify({ 
            error: 'Failed to process webhook',
            details: error.message
          }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }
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