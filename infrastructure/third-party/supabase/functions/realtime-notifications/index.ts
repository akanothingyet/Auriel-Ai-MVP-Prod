import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
};

interface WebSocketMessage {
  type: 'subscribe' | 'notification' | 'status_update' | 'progress' | 'error';
  data: any;
  timestamp: string;
  user_id?: string;
  team_id?: string;
  video_id?: string;
}

interface NotificationRequest {
  type: 'video_processing' | 'upload_progress' | 'ai_system_update' | 'collaboration' | 'export';
  target: {
    user_id?: string;
    team_id?: string;
    video_id?: string;
    room_id?: string;
  };
  payload: any;
  priority?: 'low' | 'medium' | 'high' | 'critical';
  auto_persist?: boolean;
  expire_after?: number; // seconds
}

interface ProcessingUpdate {
  video_id: string;
  stage: string;
  progress: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  ai_system?: string;
  estimated_completion?: number;
  error?: string;
}

interface AISystemUpdate {
  system_name: string;
  system_id: string;
  status: 'starting' | 'processing' | 'completed' | 'failed' | 'timeout';
  progress: number;
  confidence_score?: number;
  processing_time_ms?: number;
  results?: any;
  error_message?: string;
  video_id: string;
}

interface CollaborationEvent {
  type: 'user_joined' | 'user_left' | 'comment_added' | 'approval_requested' | 'edit_made';
  user_id: string;
  username: string;
  room_id: string;
  video_id?: string;
  data?: any;
}

interface ExportEvent {
  video_id: string;
  export_id: string;
  status: 'started' | 'processing' | 'completed' | 'failed' | 'published';
  platform: string;
  progress?: number;
  download_url?: string;
  error?: string;
}

// Active WebSocket connections registry
const connections = new Map<string, WebSocket>();
const subscriptions = new Map<string, Set<string>>(); // room_id -> set of connection_ids

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders });
  }

  try {
    const supabase = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    );

    // Handle WebSocket upgrade for real-time connections
    if (req.headers.get("upgrade") === "websocket") {
      const { socket, response } = Deno.upgradeWebSocket(req);
      const connectionId = crypto.randomUUID();
      
      socket.onopen = () => {
        connections.set(connectionId, socket);
        console.log(`WebSocket connection opened: ${connectionId}`);
        
        // Send welcome message
        const welcomeMessage: WebSocketMessage = {
          type: 'status_update',
          data: {
            connection_id: connectionId,
            status: 'connected',
            server_time: new Date().toISOString(),
            available_channels: [
              'video_processing',
              'upload_progress', 
              'ai_system_updates',
              'collaboration',
              'export_status'
            ]
          },
          timestamp: new Date().toISOString()
        };
        
        socket.send(JSON.stringify(welcomeMessage));
      };

      socket.onmessage = async (event) => {
        try {
          const message = JSON.parse(event.data);
          
          if (message.type === 'subscribe') {
            const { room_id, user_id, team_id } = message.data;
            
            // Validate subscription permissions
            if (user_id || team_id) {
              // Add to subscription registry
              if (!subscriptions.has(room_id)) {
                subscriptions.set(room_id, new Set());
              }
              subscriptions.get(room_id)!.add(connectionId);
              
              // Send confirmation
              const confirmMessage: WebSocketMessage = {
                type: 'status_update',
                data: {
                  subscribed_to: room_id,
                  subscription_count: subscriptions.get(room_id)!.size
                },
                timestamp: new Date().toISOString(),
                user_id,
                team_id
              };
              
              socket.send(JSON.stringify(confirmMessage));
            }
          }
          
          // Handle client-side events (e.g., user activity, heartbeat)
          if (message.type === 'heartbeat') {
            const pongMessage: WebSocketMessage = {
              type: 'status_update',
              data: { pong: true, connection_active: true },
              timestamp: new Date().toISOString()
            };
            socket.send(JSON.stringify(pongMessage));
          }
          
        } catch (error) {
          console.error('WebSocket message handling error:', error);
          const errorMessage: WebSocketMessage = {
            type: 'error',
            data: { error: 'Invalid message format' },
            timestamp: new Date().toISOString()
          };
          socket.send(JSON.stringify(errorMessage));
        }
      };

      socket.onclose = () => {
        connections.delete(connectionId);
        
        // Remove from all subscriptions
        for (const [roomId, connectionSet] of subscriptions.entries()) {
          connectionSet.delete(connectionId);
          if (connectionSet.size === 0) {
            subscriptions.delete(roomId);
          }
        }
        
        console.log(`WebSocket connection closed: ${connectionId}`);
      };

      socket.onerror = (error) => {
        console.error(`WebSocket error for ${connectionId}:`, error);
      };

      return response;
    }

    // Handle HTTP POST requests for sending notifications
    if (req.method === 'POST') {
      const authHeader = req.headers.get('Authorization');
      if (!authHeader) {
        return new Response(
          JSON.stringify({ error: 'Authorization required' }),
          { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      const notificationRequest: NotificationRequest = await req.json();
      
      if (!notificationRequest.type || !notificationRequest.target) {
        return new Response(
          JSON.stringify({ error: 'Missing required fields: type, target' }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      // Process notification based on type
      let success = false;
      let notified_connections = 0;

      switch (notificationRequest.type) {
        case 'video_processing':
          success = await handleVideoProcessingNotification(notificationRequest, supabase);
          break;
          
        case 'upload_progress':
          success = await handleUploadProgressNotification(notificationRequest);
          break;
          
        case 'ai_system_update':
          success = await handleAISystemUpdateNotification(notificationRequest);
          break;
          
        case 'collaboration':
          success = await handleCollaborationNotification(notificationRequest);
          break;
          
        case 'export':
          success = await handleExportNotification(notificationRequest);
          break;
          
        default:
          return new Response(
            JSON.stringify({ error: 'Unknown notification type' }),
            { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
          );
      }

      // Count connections that received the notification
      const roomId = generateRoomId(notificationRequest.target);
      if (subscriptions.has(roomId)) {
        notified_connections = subscriptions.get(roomId)!.size;
      }

      // Persist notification if requested
      if (notificationRequest.auto_persist !== false) {
        await supabase
          .from('notifications')
          .insert({
            type: notificationRequest.type,
            target_user_id: notificationRequest.target.user_id,
            target_team_id: notificationRequest.target.team_id,
            payload: notificationRequest.payload,
            priority: notificationRequest.priority || 'medium',
            delivered_via_websocket: success,
            created_at: new Date().toISOString(),
            expires_at: notificationRequest.expire_after 
              ? new Date(Date.now() + notificationRequest.expire_after * 1000).toISOString()
              : null
          });
      }

      return new Response(
        JSON.stringify({
          success,
          notified_connections,
          notification_id: crypto.randomUUID(),
          timestamp: new Date().toISOString()
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Handle GET request for connection status
    if (req.method === 'GET') {
      const url = new URL(req.url);
      const action = url.searchParams.get('action');
      
      if (action === 'status') {
        return new Response(
          JSON.stringify({
            active_connections: connections.size,
            active_subscriptions: subscriptions.size,
            subscription_details: Object.fromEntries(
              Array.from(subscriptions.entries()).map(([room, conns]) => [room, conns.size])
            ),
            server_time: new Date().toISOString()
          }),
          { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }
      
      return new Response(
        JSON.stringify({ 
          message: 'Auriel AI Real-time Notifications Service',
          endpoints: {
            websocket: 'GET /realtime-notifications (with Upgrade: websocket)',
            notify: 'POST /realtime-notifications',
            status: 'GET /realtime-notifications?action=status'
          }
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Real-time notifications function error:', error);
    return new Response(
      JSON.stringify({
        error: 'Internal server error',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});

// Helper functions for different notification types
async function handleVideoProcessingNotification(
  request: NotificationRequest, 
  supabase: any
): Promise<boolean> {
  const update = request.payload as ProcessingUpdate;
  const roomId = generateRoomId(request.target);
  
  const message: WebSocketMessage = {
    type: 'notification',
    data: {
      notification_type: 'video_processing',
      video_id: update.video_id,
      stage: update.stage,
      progress: update.progress,
      status: update.status,
      ai_system: update.ai_system,
      estimated_completion: update.estimated_completion,
      error: update.error,
      priority: request.priority || 'medium'
    },
    timestamp: new Date().toISOString(),
    video_id: update.video_id,
    user_id: request.target.user_id,
    team_id: request.target.team_id
  };

  return broadcastToRoom(roomId, message);
}

async function handleUploadProgressNotification(request: NotificationRequest): Promise<boolean> {
  const roomId = generateRoomId(request.target);
  
  const message: WebSocketMessage = {
    type: 'notification',
    data: {
      notification_type: 'upload_progress',
      ...request.payload,
      priority: request.priority || 'medium'
    },
    timestamp: new Date().toISOString(),
    user_id: request.target.user_id,
    team_id: request.target.team_id
  };

  return broadcastToRoom(roomId, message);
}

async function handleAISystemUpdateNotification(request: NotificationRequest): Promise<boolean> {
  const update = request.payload as AISystemUpdate;
  const roomId = generateRoomId(request.target);
  
  const message: WebSocketMessage = {
    type: 'notification',
    data: {
      notification_type: 'ai_system_update',
      system_name: update.system_name,
      system_id: update.system_id,
      status: update.status,
      progress: update.progress,
      confidence_score: update.confidence_score,
      processing_time_ms: update.processing_time_ms,
      results: update.results,
      error_message: update.error_message,
      priority: request.priority || 'medium'
    },
    timestamp: new Date().toISOString(),
    video_id: update.video_id,
    user_id: request.target.user_id,
    team_id: request.target.team_id
  };

  return broadcastToRoom(roomId, message);
}

async function handleCollaborationNotification(request: NotificationRequest): Promise<boolean> {
  const event = request.payload as CollaborationEvent;
  const roomId = request.target.room_id || generateRoomId(request.target);
  
  const message: WebSocketMessage = {
    type: 'notification',
    data: {
      notification_type: 'collaboration',
      collaboration_event: event.type,
      user_id: event.user_id,
      username: event.username,
      room_id: event.room_id,
      video_id: event.video_id,
      data: event.data,
      priority: request.priority || 'low'
    },
    timestamp: new Date().toISOString(),
    user_id: event.user_id,
    team_id: request.target.team_id
  };

  return broadcastToRoom(roomId, message);
}

async function handleExportNotification(request: NotificationRequest): Promise<boolean> {
  const exportEvent = request.payload as ExportEvent;
  const roomId = generateRoomId(request.target);
  
  const message: WebSocketMessage = {
    type: 'notification',
    data: {
      notification_type: 'export',
      video_id: exportEvent.video_id,
      export_id: exportEvent.export_id,
      status: exportEvent.status,
      platform: exportEvent.platform,
      progress: exportEvent.progress,
      download_url: exportEvent.download_url,
      error: exportEvent.error,
      priority: request.priority || 'medium'
    },
    timestamp: new Date().toISOString(),
    video_id: exportEvent.video_id,
    user_id: request.target.user_id,
    team_id: request.target.team_id
  };

  return broadcastToRoom(roomId, message);
}

function generateRoomId(target: NotificationRequest['target']): string {
  if (target.room_id) return target.room_id;
  if (target.video_id) return `video_${target.video_id}`;
  if (target.team_id) return `team_${target.team_id}`;
  if (target.user_id) return `user_${target.user_id}`;
  return 'global';
}

function broadcastToRoom(roomId: string, message: WebSocketMessage): boolean {
  if (!subscriptions.has(roomId)) {
    console.log(`No subscribers for room: ${roomId}`);
    return false;
  }

  const connectionIds = subscriptions.get(roomId)!;
  let successCount = 0;

  for (const connectionId of connectionIds) {
    const socket = connections.get(connectionId);
    if (socket && socket.readyState === WebSocket.OPEN) {
      try {
        socket.send(JSON.stringify(message));
        successCount++;
      } catch (error) {
        console.error(`Failed to send message to connection ${connectionId}:`, error);
        // Clean up dead connection
        connections.delete(connectionId);
        connectionIds.delete(connectionId);
      }
    } else {
      // Clean up dead connection
      connections.delete(connectionId);
      connectionIds.delete(connectionId);
    }
  }

  // Clean up empty subscription
  if (connectionIds.size === 0) {
    subscriptions.delete(roomId);
  }

  console.log(`Broadcasted to ${successCount} connections in room: ${roomId}`);
  return successCount > 0;
}

// Cleanup function for orphaned connections (called periodically)
function cleanupConnections() {
  const deadConnections = [];
  
  for (const [connectionId, socket] of connections.entries()) {
    if (socket.readyState !== WebSocket.OPEN) {
      deadConnections.push(connectionId);
    }
  }
  
  for (const connectionId of deadConnections) {
    connections.delete(connectionId);
    
    // Remove from subscriptions
    for (const [roomId, connectionSet] of subscriptions.entries()) {
      connectionSet.delete(connectionId);
      if (connectionSet.size === 0) {
        subscriptions.delete(roomId);
      }
    }
  }
  
  if (deadConnections.length > 0) {
    console.log(`Cleaned up ${deadConnections.length} dead connections`);
  }
}

// Run cleanup every 5 minutes
setInterval(cleanupConnections, 5 * 60 * 1000);