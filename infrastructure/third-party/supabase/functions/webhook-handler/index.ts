import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Webhook event types for comprehensive notifications
const WEBHOOK_EVENTS = {
  video_processing: {
    started: 'video.processing.started',
    progress: 'video.processing.progress',
    completed: 'video.processing.completed',
    failed: 'video.processing.failed',
    system_update: 'video.processing.system_update'
  },
  upload: {
    started: 'upload.started',
    progress: 'upload.progress',
    completed: 'upload.completed',
    failed: 'upload.failed'
  },
  export: {
    started: 'export.started',
    progress: 'export.progress',
    completed: 'export.completed',
    failed: 'export.failed',
    published: 'export.published'
  },
  ai_system: {
    health_check: 'ai_system.health_check',
    status_update: 'ai_system.status_update',
    milestone: 'ai_system.milestone'
  },
  collaboration: {
    user_joined: 'collaboration.user_joined',
    user_left: 'collaboration.user_left',
    comment_added: 'collaboration.comment_added',
    approval_requested: 'collaboration.approval_requested'
  }
}

interface WebhookPayload {
  event_type: string
  event_id: string
  timestamp: string
  data: any
  user_id?: string
  team_id?: string
  video_id?: string
  metadata?: Record<string, any>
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
      case 'register_webhook':
        return await registerWebhook(supabase, requestData)
      
      case 'trigger_notification':
        return await triggerNotification(supabase, requestData)
      
      case 'handle_completion':
        return await handleCompletion(supabase, requestData)
        
      case 'process_real_time_update':
        return await processRealTimeUpdate(supabase, requestData)
      
      default:
        // Handle legacy webhook format
        return await handleLegacyWebhook(supabase, { action, ...requestData })
    }

  } catch (error) {
    console.error('Webhook handler error:', error)
    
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

async function registerWebhook(supabase: any, request: any): Promise<Response> {
  const {
    user_id,
    team_id,
    webhook_url,
    events,
    secret
  } = request

  const webhook_id = crypto.randomUUID()

  const { error } = await supabase
    .from('webhook_subscriptions')
    .insert({
      id: webhook_id,
      user_id,
      team_id,
      webhook_url,
      events,
      secret: secret || crypto.randomUUID(),
      active: true,
      created_at: new Date().toISOString()
    })

  if (error) throw error

  return new Response(
    JSON.stringify({
      webhook_id,
      webhook_url,
      events,
      message: 'Webhook registered successfully'
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function triggerNotification(supabase: any, request: any): Promise<Response> {
  const { event_type, payload, target_users, target_teams } = request

  // Create notification payload
  const webhookPayload: WebhookPayload = {
    event_type,
    event_id: crypto.randomUUID(),
    timestamp: new Date().toISOString(),
    data: payload,
    user_id: payload.user_id,
    team_id: payload.team_id,
    video_id: payload.video_id,
    metadata: payload.metadata
  }

  // Get relevant webhook subscriptions
  let query = supabase
    .from('webhook_subscriptions')
    .select('*')
    .eq('active', true)
    .contains('events', [event_type])

  if (target_users && target_users.length > 0) {
    query = query.in('user_id', target_users)
  }
  
  if (target_teams && target_teams.length > 0) {
    query = query.in('team_id', target_teams)
  }

  const { data: webhooks, error } = await query

  if (error) throw error

  // Send notifications
  const deliveryPromises = webhooks.map((webhook: any) => 
    deliverWebhook(webhook, webhookPayload)
  )

  const results = await Promise.allSettled(deliveryPromises)

  // Also trigger real-time updates
  await triggerRealTimeUpdate(supabase, webhookPayload)

  return new Response(
    JSON.stringify({
      event_id: webhookPayload.event_id,
      event_type,
      webhooks_sent: webhooks.length,
      successful_deliveries: results.filter(r => r.status === 'fulfilled').length,
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleCompletion(supabase: any, request: any): Promise<Response> {
  const { completion_type, resource_id, status, data } = request

  let event_type = 'generic.completed'
  let payload = { resource_id, status, data }

  // Map completion types to specific events
  switch (completion_type) {
    case 'video_processing':
      event_type = status === 'completed' ? 
        WEBHOOK_EVENTS.video_processing.completed : 
        WEBHOOK_EVENTS.video_processing.failed
      break
    case 'video_upload':
      event_type = status === 'completed' ? 
        WEBHOOK_EVENTS.upload.completed : 
        WEBHOOK_EVENTS.upload.failed
      break
    case 'video_export':
      event_type = status === 'completed' ? 
        WEBHOOK_EVENTS.export.completed : 
        WEBHOOK_EVENTS.export.failed
      break
  }

  // Trigger notifications
  const notificationResponse = await triggerNotification(supabase, {
    event_type,
    payload: {
      ...payload,
      completion_type,
      completed_at: new Date().toISOString()
    }
  })

  return notificationResponse
}

async function processRealTimeUpdate(supabase: any, request: any): Promise<Response> {
  const { channel, event, payload } = request

  // Insert real-time event for broadcasting
  const { error } = await supabase
    .from('realtime_events')
    .insert({
      video_id: payload.video_id,
      event_type: event,
      payload,
      user_id: payload.user_id,
      team_id: payload.team_id,
      created_at: new Date().toISOString()
    })

  if (error) {
    console.error('Error inserting real-time event:', error)
  }

  // Forward AI system updates to real-time notifications service
  if (event.startsWith('ai_system.') || event.startsWith('video.processing.')) {
    try {
      const notificationResponse = await fetch(`${Deno.env.get('SUPABASE_URL')}/functions/v1/realtime-notifications`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')}`
        },
        body: JSON.stringify({
          type: event.startsWith('ai_system.') ? 'ai_system_update' : 'video_processing',
          target: {
            user_id: payload.user_id,
            team_id: payload.team_id,
            video_id: payload.video_id
          },
          payload: {
            ...payload,
            event_type: event,
            timestamp: new Date().toISOString()
          },
          priority: payload.priority || 'medium',
          auto_persist: true
        })
      });

      if (!notificationResponse.ok) {
        console.error('Failed to forward to real-time notifications:', await notificationResponse.text());
      }
    } catch (notificationError) {
      console.error('Error forwarding to real-time notifications:', notificationError);
    }
  }

  return new Response(
    JSON.stringify({
      success: true,
      channel,
      event,
      forwarded_to_realtime: event.startsWith('ai_system.') || event.startsWith('video.processing.'),
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleLegacyWebhook(supabase: any, request: any): Promise<Response> {
  // Handle the original webhook format for backward compatibility
  const { platform, event_type, payload } = request
  
  let response_data = {
    webhook_id: crypto.randomUUID(),
    platform,
    event_type,
    processed_at: new Date().toISOString(),
    status: 'processed'
  }

  switch(event_type) {
    case 'video_upload':
      response_data = { ...response_data, action: 'video_queued_for_processing' }
      // Trigger modern notification
      await triggerNotification(supabase, {
        event_type: WEBHOOK_EVENTS.upload.started,
        payload: { platform, ...payload }
      })
      break
    case 'engagement_update':
      response_data = { ...response_data, action: 'metrics_updated' }
      break
    default:
      response_data = { ...response_data, action: 'event_logged' }
  }

  return new Response(
    JSON.stringify(response_data),
    { 
      headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      status: 200 
    }
  )
}

async function deliverWebhook(webhook: any, payload: WebhookPayload) {
  try {
    // Create signature for webhook security
    const signature = await createWebhookSignature(JSON.stringify(payload), webhook.secret)
    
    const response = await fetch(webhook.webhook_url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Webhook-Signature': signature,
        'X-Webhook-Event': payload.event_type,
        'X-Webhook-ID': payload.event_id,
        'X-Webhook-Timestamp': payload.timestamp,
        'User-Agent': 'Auriel-AI-Webhooks/1.0'
      },
      body: JSON.stringify(payload)
    })
    
    return {
      success: response.ok,
      status_code: response.status,
      webhook_id: webhook.id
    }
    
  } catch (error) {
    console.error(`Webhook delivery failed for ${webhook.id}:`, error)
    return {
      success: false,
      error: error.message,
      webhook_id: webhook.id
    }
  }
}

async function createWebhookSignature(payload: string, secret: string): Promise<string> {
  const encoder = new TextEncoder()
  const keyData = encoder.encode(secret)
  const messageData = encoder.encode(payload)
  
  const cryptoKey = await crypto.subtle.importKey(
    'raw',
    keyData,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  )
  
  const signature = await crypto.subtle.sign('HMAC', cryptoKey, messageData)
  const hashArray = Array.from(new Uint8Array(signature))
  return 'sha256=' + hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
}

async function triggerRealTimeUpdate(supabase: any, payload: WebhookPayload) {
  // Trigger Supabase Realtime for immediate UI updates
  const { error } = await supabase
    .from('realtime_events')
    .insert({
      video_id: payload.video_id,
      event_type: payload.event_type,
      payload: payload.data,
      user_id: payload.user_id,
      team_id: payload.team_id,
      created_at: payload.timestamp
    })

  if (error) {
    console.error('Error triggering real-time update:', error)
  }
}