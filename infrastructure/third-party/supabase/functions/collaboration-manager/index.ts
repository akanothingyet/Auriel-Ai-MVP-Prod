import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface CollaborationRequest {
  action: 'create_session' | 'join_session' | 'leave_session' | 'add_comment' | 'update_selection' | 'sync_state' | 'get_sessions'
  video_id: string
  user_id: string
  team_id?: string
  session_id?: string
  session_config?: SessionConfig
  comment_data?: CommentData
  selection_data?: SelectionData
  sync_data?: SyncData
}

interface SessionConfig {
  session_name: string
  session_type: 'review' | 'editing' | 'approval' | 'feedback'
  permissions: {
    can_comment: boolean
    can_select_clips: boolean
    can_edit_clips: boolean
    can_approve: boolean
  }
  auto_save: boolean
  real_time_sync: boolean
  max_participants: number
  expires_at?: string
}

interface CommentData {
  comment_id?: string
  parent_id?: string // For replies
  content: string
  timestamp: number // Video timestamp in seconds
  clip_id?: string
  comment_type: 'general' | 'suggestion' | 'approval' | 'question' | 'issue'
  mentions?: string[] // User IDs mentioned
  attachments?: {
    type: 'image' | 'audio' | 'link'
    url: string
    metadata?: any
  }[]
}

interface SelectionData {
  selection_id?: string
  start_time: number
  end_time: number
  clip_title?: string
  selection_type: 'favorite' | 'suggestion' | 'rejection' | 'alternative'
  confidence_score?: number
  ai_rationale?: string
  user_notes?: string
  tags?: string[]
}

interface SyncData {
  current_time: number
  playback_state: 'playing' | 'paused' | 'seeking'
  selected_clips: string[]
  active_comments: string[]
  cursor_position?: {
    x: number
    y: number
    timestamp: number
  }
}

interface CollaborationSession {
  session_id: string
  video_id: string
  created_by: string
  team_id?: string
  session_name: string
  session_type: string
  status: 'active' | 'paused' | 'completed' | 'cancelled'
  participants: Participant[]
  permissions: any
  sync_state: SyncData
  total_comments: number
  total_selections: number
  created_at: string
  expires_at?: string
}

interface Participant {
  user_id: string
  display_name: string
  avatar_url?: string
  role: 'host' | 'reviewer' | 'viewer' | 'approver'
  status: 'online' | 'away' | 'offline'
  permissions: any
  joined_at: string
  last_seen: string
  cursor_position?: { x: number, y: number }
}

interface Comment {
  comment_id: string
  session_id: string
  video_id: string
  user_id: string
  parent_id?: string
  content: string
  timestamp: number
  clip_id?: string
  comment_type: string
  mentions: string[]
  attachments: any[]
  reactions: { [emoji: string]: string[] } // emoji -> user_ids[]
  resolved: boolean
  resolved_by?: string
  resolved_at?: string
  created_at: string
  updated_at: string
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
    const request: CollaborationRequest = await req.json()

    // Validate required fields
    if (!request.video_id || !request.user_id) {
      throw new Error('video_id and user_id are required')
    }

    switch (request.action) {
      case 'create_session':
        return await createSessionHandler(supabase, request)
      
      case 'join_session':
        return await joinSessionHandler(supabase, request)
      
      case 'leave_session':
        return await leaveSessionHandler(supabase, request)
      
      case 'add_comment':
        return await addCommentHandler(supabase, request)
      
      case 'update_selection':
        return await updateSelectionHandler(supabase, request)
      
      case 'sync_state':
        return await syncStateHandler(supabase, request)
      
      case 'get_sessions':
        return await getSessionsHandler(supabase, request)
      
      default:
        throw new Error(`Unknown action: ${request.action}`)
    }

  } catch (error) {
    console.error('Collaboration manager error:', error)
    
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

async function createSessionHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_config) {
    throw new Error('session_config is required')
  }

  // Verify user has access to the video
  const videoAccess = await checkVideoAccess(supabase, request.video_id, request.user_id, request.team_id)
  if (!videoAccess.can_review) {
    throw new Error('You do not have permission to create review sessions for this video')
  }

  const sessionId = crypto.randomUUID()
  const expiresAt = request.session_config.expires_at 
    ? new Date(request.session_config.expires_at)
    : new Date(Date.now() + 7 * 24 * 60 * 60 * 1000) // 7 days default

  // Create collaboration session
  const { error: sessionError } = await supabase
    .from('collaboration_sessions')
    .insert({
      id: sessionId,
      video_id: request.video_id,
      created_by: request.user_id,
      team_id: request.team_id,
      session_name: request.session_config.session_name,
      session_type: request.session_config.session_type,
      status: 'active',
      permissions: request.session_config.permissions,
      config: {
        auto_save: request.session_config.auto_save ?? true,
        real_time_sync: request.session_config.real_time_sync ?? true,
        max_participants: request.session_config.max_participants ?? 10
      },
      sync_state: {
        current_time: 0,
        playback_state: 'paused',
        selected_clips: [],
        active_comments: []
      },
      expires_at: expiresAt.toISOString(),
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    })

  if (sessionError) throw sessionError

  // Add creator as first participant
  const { error: participantError } = await supabase
    .from('session_participants')
    .insert({
      session_id: sessionId,
      user_id: request.user_id,
      role: 'host',
      status: 'online',
      permissions: {
        can_comment: true,
        can_select_clips: true,
        can_edit_clips: true,
        can_approve: true,
        can_control_playback: true,
        can_invite_users: true
      },
      joined_at: new Date().toISOString(),
      last_seen: new Date().toISOString()
    })

  if (participantError) throw participantError

  // Setup real-time channel
  const channelName = `collaboration-${sessionId}`
  await setupRealtimeChannel(supabase, sessionId, channelName)

  // Create initial session state
  const session: CollaborationSession = {
    session_id: sessionId,
    video_id: request.video_id,
    created_by: request.user_id,
    team_id: request.team_id,
    session_name: request.session_config.session_name,
    session_type: request.session_config.session_type,
    status: 'active',
    participants: [],
    permissions: request.session_config.permissions,
    sync_state: {
      current_time: 0,
      playback_state: 'paused',
      selected_clips: [],
      active_comments: []
    },
    total_comments: 0,
    total_selections: 0,
    created_at: new Date().toISOString(),
    expires_at: expiresAt.toISOString()
  }

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        session,
        realtime_channel: channelName,
        join_url: `${Deno.env.get('PUBLIC_URL')}/collaborate/${sessionId}`
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function joinSessionHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_id) {
    throw new Error('session_id is required')
  }

  // Get session information
  const { data: session, error: sessionError } = await supabase
    .from('collaboration_sessions')
    .select('*')
    .eq('id', request.session_id)
    .single()

  if (sessionError || !session) {
    throw new Error('Collaboration session not found')
  }

  if (session.status !== 'active') {
    throw new Error('Collaboration session is not active')
  }

  // Check if session has expired
  if (session.expires_at && new Date(session.expires_at) < new Date()) {
    throw new Error('Collaboration session has expired')
  }

  // Verify user has access to the video
  const videoAccess = await checkVideoAccess(supabase, session.video_id, request.user_id, request.team_id)
  if (!videoAccess.can_view) {
    throw new Error('You do not have permission to join this collaboration session')
  }

  // Check if user is already a participant
  const { data: existingParticipant } = await supabase
    .from('session_participants')
    .select('*')
    .eq('session_id', request.session_id)
    .eq('user_id', request.user_id)
    .single()

  let participantRole = 'reviewer'
  let participantPermissions = session.permissions

  // Determine role based on user relationship to video/team
  if (session.created_by === request.user_id) {
    participantRole = 'host'
    participantPermissions = {
      can_comment: true,
      can_select_clips: true,
      can_edit_clips: true,
      can_approve: true,
      can_control_playback: true,
      can_invite_users: true
    }
  } else if (videoAccess.is_owner) {
    participantRole = 'approver'
  }

  if (existingParticipant) {
    // Update existing participant status
    const { error: updateError } = await supabase
      .from('session_participants')
      .update({
        status: 'online',
        last_seen: new Date().toISOString()
      })
      .eq('session_id', request.session_id)
      .eq('user_id', request.user_id)

    if (updateError) throw updateError
  } else {
    // Add new participant
    const { error: participantError } = await supabase
      .from('session_participants')
      .insert({
        session_id: request.session_id,
        user_id: request.user_id,
        role: participantRole,
        status: 'online',
        permissions: participantPermissions,
        joined_at: new Date().toISOString(),
        last_seen: new Date().toISOString()
      })

    if (participantError) throw participantError
  }

  // Get current session state and participants
  const [participantsResult, commentsResult, selectionsResult] = await Promise.all([
    supabase
      .from('session_participants')
      .select(`
        *,
        users (
          id,
          display_name,
          avatar_url
        )
      `)
      .eq('session_id', request.session_id)
      .eq('status', 'online'),
    
    supabase
      .from('collaboration_comments')
      .select('*')
      .eq('session_id', request.session_id)
      .order('created_at'),
    
    supabase
      .from('collaboration_selections')
      .select('*')
      .eq('session_id', request.session_id)
      .order('start_time')
  ])

  // Broadcast user joined event
  await broadcastSessionEvent(supabase, request.session_id, {
    type: 'user_joined',
    user_id: request.user_id,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        session_id: request.session_id,
        role: participantRole,
        permissions: participantPermissions,
        participants: participantsResult.data || [],
        comments: commentsResult.data || [],
        selections: selectionsResult.data || [],
        sync_state: session.sync_state,
        realtime_channel: `collaboration-${request.session_id}`
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function leaveSessionHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_id) {
    throw new Error('session_id is required')
  }

  // Update participant status
  const { error: leaveError } = await supabase
    .from('session_participants')
    .update({
      status: 'offline',
      last_seen: new Date().toISOString()
    })
    .eq('session_id', request.session_id)
    .eq('user_id', request.user_id)

  if (leaveError) throw leaveError

  // Broadcast user left event
  await broadcastSessionEvent(supabase, request.session_id, {
    type: 'user_left',
    user_id: request.user_id,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        message: 'Successfully left collaboration session'
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function addCommentHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_id || !request.comment_data) {
    throw new Error('session_id and comment_data are required')
  }

  // Check if user can comment
  const canComment = await checkSessionPermission(supabase, request.session_id, request.user_id, 'can_comment')
  if (!canComment) {
    throw new Error('You do not have permission to comment in this session')
  }

  const commentId = crypto.randomUUID()
  const comment: Comment = {
    comment_id: commentId,
    session_id: request.session_id,
    video_id: request.video_id,
    user_id: request.user_id,
    parent_id: request.comment_data.parent_id,
    content: request.comment_data.content,
    timestamp: request.comment_data.timestamp,
    clip_id: request.comment_data.clip_id,
    comment_type: request.comment_data.comment_type,
    mentions: request.comment_data.mentions || [],
    attachments: request.comment_data.attachments || [],
    reactions: {},
    resolved: false,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }

  const { error: commentError } = await supabase
    .from('collaboration_comments')
    .insert(comment)

  if (commentError) throw commentError

  // Send notifications to mentioned users
  if (request.comment_data.mentions && request.comment_data.mentions.length > 0) {
    await sendMentionNotifications(supabase, {
      session_id: request.session_id,
      video_id: request.video_id,
      comment_id: commentId,
      mentioned_users: request.comment_data.mentions,
      commenter_id: request.user_id
    })
  }

  // Broadcast comment added event
  await broadcastSessionEvent(supabase, request.session_id, {
    type: 'comment_added',
    comment,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        comment
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function updateSelectionHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_id || !request.selection_data) {
    throw new Error('session_id and selection_data are required')
  }

  // Check if user can select clips
  const canSelect = await checkSessionPermission(supabase, request.session_id, request.user_id, 'can_select_clips')
  if (!canSelect) {
    throw new Error('You do not have permission to select clips in this session')
  }

  const selectionId = request.selection_data.selection_id || crypto.randomUUID()

  const selection = {
    id: selectionId,
    session_id: request.session_id,
    video_id: request.video_id,
    user_id: request.user_id,
    start_time: request.selection_data.start_time,
    end_time: request.selection_data.end_time,
    clip_title: request.selection_data.clip_title,
    selection_type: request.selection_data.selection_type,
    confidence_score: request.selection_data.confidence_score,
    ai_rationale: request.selection_data.ai_rationale,
    user_notes: request.selection_data.user_notes,
    tags: request.selection_data.tags || [],
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }

  const { error: selectionError } = await supabase
    .from('collaboration_selections')
    .upsert(selection)

  if (selectionError) throw selectionError

  // Broadcast selection updated event
  await broadcastSessionEvent(supabase, request.session_id, {
    type: 'selection_updated',
    selection,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        selection
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function syncStateHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  if (!request.session_id || !request.sync_data) {
    throw new Error('session_id and sync_data are required')
  }

  // Update session sync state
  const { error: syncError } = await supabase
    .from('collaboration_sessions')
    .update({
      sync_state: request.sync_data,
      updated_at: new Date().toISOString()
    })
    .eq('id', request.session_id)

  if (syncError) throw syncError

  // Update user cursor position if provided
  if (request.sync_data.cursor_position) {
    const { error: cursorError } = await supabase
      .from('session_participants')
      .update({
        cursor_position: request.sync_data.cursor_position,
        last_seen: new Date().toISOString()
      })
      .eq('session_id', request.session_id)
      .eq('user_id', request.user_id)

    if (cursorError) console.error('Error updating cursor position:', cursorError)
  }

  // Broadcast sync state update
  await broadcastSessionEvent(supabase, request.session_id, {
    type: 'sync_state_updated',
    sync_data: request.sync_data,
    user_id: request.user_id,
    timestamp: new Date().toISOString()
  })

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        message: 'Sync state updated successfully'
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function getSessionsHandler(supabase: any, request: CollaborationRequest): Promise<Response> {
  // Get user's collaboration sessions
  const { data: sessions, error: sessionsError } = await supabase
    .from('collaboration_sessions')
    .select(`
      *,
      session_participants!inner (
        user_id,
        role,
        status
      )
    `)
    .eq('session_participants.user_id', request.user_id)
    .or(`video_id.eq.${request.video_id},team_id.eq.${request.team_id}`)
    .order('created_at', { ascending: false })

  if (sessionsError) throw sessionsError

  return new Response(
    JSON.stringify({
      success: true,
      data: {
        sessions: sessions || [],
        total_sessions: sessions?.length || 0
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// Helper functions
async function checkVideoAccess(supabase: any, video_id: string, user_id: string, team_id?: string) {
  // Simplified access check - in production, use full access control logic
  return {
    can_view: true,
    can_review: true,
    is_owner: true
  }
}

async function checkSessionPermission(supabase: any, session_id: string, user_id: string, permission: string): Promise<boolean> {
  const { data: participant, error } = await supabase
    .from('session_participants')
    .select('permissions')
    .eq('session_id', session_id)
    .eq('user_id', user_id)
    .single()

  if (error || !participant) return false
  return participant.permissions?.[permission] ?? false
}

async function setupRealtimeChannel(supabase: any, session_id: string, channel_name: string) {
  // Setup real-time channel configuration
  const { error } = await supabase
    .from('realtime_channels')
    .insert({
      channel_name,
      session_id,
      channel_type: 'collaboration',
      config: {
        presence_enabled: true,
        broadcast_enabled: true,
        postgres_changes_enabled: true
      },
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error setting up realtime channel:', error)
}

async function broadcastSessionEvent(supabase: any, session_id: string, event_data: any) {
  const { error } = await supabase
    .from('collaboration_events')
    .insert({
      session_id,
      event_type: event_data.type,
      event_data,
      created_at: new Date().toISOString()
    })

  if (error) console.error('Error broadcasting session event:', error)
}

async function sendMentionNotifications(supabase: any, notificationData: any) {
  const notifications = notificationData.mentioned_users.map((userId: string) => ({
    user_id: userId,
    type: 'collaboration_mention',
    title: 'You were mentioned in a video review',
    message: `You were mentioned in a collaboration session comment`,
    data: {
      session_id: notificationData.session_id,
      video_id: notificationData.video_id,
      comment_id: notificationData.comment_id,
      commenter_id: notificationData.commenter_id
    },
    created_at: new Date().toISOString()
  }))

  const { error } = await supabase
    .from('notifications')
    .insert(notifications)

  if (error) console.error('Error sending mention notifications:', error)
}