import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';
import { decode } from "https://deno.land/x/djwt@v2.8/mod.ts";

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
};

interface AuthRequest {
  action: 'login' | 'register' | 'verify_token' | 'refresh' | 'logout' | 'reset_password' | 'change_password';
  email?: string;
  password?: string;
  token?: string;
  refresh_token?: string;
  new_password?: string;
  user_metadata?: Record<string, any>;
  redirect_to?: string;
}

interface TeamAuthRequest {
  action: 'join_team' | 'leave_team' | 'invite_user' | 'update_role' | 'remove_user';
  team_id: string;
  user_id?: string;
  role?: 'owner' | 'admin' | 'editor' | 'viewer';
  email?: string;
  invite_token?: string;
}

interface PermissionCheck {
  user_id: string;
  resource_type: 'video' | 'team' | 'project' | 'export' | 'ai_system';
  resource_id: string;
  action: 'read' | 'write' | 'delete' | 'admin' | 'process';
  team_id?: string;
}

interface RateLimitCheck {
  user_id: string;
  action: string;
  window_minutes?: number;
  max_attempts?: number;
}

// Rate limiting store (in production, use Redis)
const rateLimitStore = new Map<string, { count: number; reset_time: number }>();

// Session store for active sessions
const activeSessions = new Map<string, { user_id: string; team_id?: string; expires_at: number }>();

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

    // Handle different authentication endpoints
    switch (endpoint) {
      case 'auth':
        return await handleAuth(req, supabase);
      case 'team':
        return await handleTeamAuth(req, supabase);
      case 'permissions':
        return await handlePermissionCheck(req, supabase);
      case 'session':
        return await handleSessionManagement(req, supabase);
      case 'rate-limit':
        return await handleRateLimit(req);
      default:
        return await handleAuth(req, supabase);
    }

  } catch (error) {
    console.error('Auth manager error:', error);
    return new Response(
      JSON.stringify({
        error: 'Internal server error',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});

async function handleAuth(req: Request, supabase: any): Promise<Response> {
  if (req.method === 'POST') {
    const authRequest: AuthRequest = await req.json();

    switch (authRequest.action) {
      case 'register':
        return await handleRegister(authRequest, supabase);
      case 'login':
        return await handleLogin(authRequest, supabase);
      case 'verify_token':
        return await handleTokenVerification(authRequest, supabase);
      case 'refresh':
        return await handleTokenRefresh(authRequest, supabase);
      case 'logout':
        return await handleLogout(authRequest, supabase);
      case 'reset_password':
        return await handlePasswordReset(authRequest, supabase);
      case 'change_password':
        return await handlePasswordChange(authRequest, supabase);
      default:
        return new Response(
          JSON.stringify({ error: 'Unknown auth action' }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
    }
  }

  return new Response(
    JSON.stringify({ error: 'Method not allowed' }),
    { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleRegister(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.email || !request.password) {
    return new Response(
      JSON.stringify({ error: 'Email and password required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Check rate limiting
  const rateLimitKey = `register_${request.email}`;
  if (!checkRateLimit(rateLimitKey, 5, 60)) { // 5 attempts per hour
    return new Response(
      JSON.stringify({ error: 'Too many registration attempts. Please try again later.' }),
      { status: 429, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data, error } = await supabase.auth.signUp({
      email: request.email,
      password: request.password,
      options: {
        data: request.user_metadata || {},
        emailRedirectTo: request.redirect_to || `${Deno.env.get('SITE_URL') || 'http://localhost:3000'}/auth/verify`
      }
    });

    if (error) {
      console.error('Registration error:', error);
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Create user profile
    if (data.user) {
      await supabase
        .from('profiles')
        .insert({
          id: data.user.id,
          email: data.user.email,
          full_name: request.user_metadata?.full_name || '',
          avatar_url: request.user_metadata?.avatar_url || '',
          preferences: {
            notifications: true,
            theme: 'light',
            timezone: 'UTC'
          },
          created_at: new Date().toISOString()
        });

      // Create default team for user
      const { data: teamData } = await supabase
        .from('teams')
        .insert({
          name: `${data.user.email}'s Team`,
          owner_id: data.user.id,
          settings: {
            video_retention_days: 90,
            ai_processing_enabled: true,
            export_formats: ['mp4', 'webm'],
            collaboration_enabled: true
          }
        })
        .select('id')
        .single();

      if (teamData) {
        // Add user as team owner
        await supabase
          .from('team_members')
          .insert({
            team_id: teamData.id,
            user_id: data.user.id,
            role: 'owner',
            joined_at: new Date().toISOString()
          });
      }
    }

    return new Response(
      JSON.stringify({
        success: true,
        user: data.user,
        session: data.session,
        confirmation_sent: !data.session // If no session, confirmation email was sent
      }),
      { status: 201, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Registration error:', error);
    return new Response(
      JSON.stringify({ error: 'Registration failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleLogin(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.email || !request.password) {
    return new Response(
      JSON.stringify({ error: 'Email and password required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Check rate limiting
  const rateLimitKey = `login_${request.email}`;
  if (!checkRateLimit(rateLimitKey, 10, 15)) { // 10 attempts per 15 minutes
    return new Response(
      JSON.stringify({ error: 'Too many login attempts. Please try again later.' }),
      { status: 429, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data, error } = await supabase.auth.signInWithPassword({
      email: request.email,
      password: request.password
    });

    if (error) {
      console.error('Login error:', error);
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Update last login timestamp
    await supabase
      .from('profiles')
      .update({ 
        last_login_at: new Date().toISOString(),
        login_count: supabase.rpc('increment_login_count', { user_id: data.user.id })
      })
      .eq('id', data.user.id);

    // Get user's team memberships
    const { data: teamMemberships } = await supabase
      .from('team_members')
      .select(`
        team_id,
        role,
        teams:team_id (
          id,
          name,
          settings
        )
      `)
      .eq('user_id', data.user.id);

    // Store active session
    if (data.session) {
      const sessionId = crypto.randomUUID();
      activeSessions.set(sessionId, {
        user_id: data.user.id,
        team_id: teamMemberships?.[0]?.team_id,
        expires_at: new Date(data.session.expires_at || Date.now() + 3600000).getTime()
      });
    }

    return new Response(
      JSON.stringify({
        success: true,
        user: data.user,
        session: data.session,
        teams: teamMemberships || [],
        session_expires_at: data.session?.expires_at
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Login error:', error);
    return new Response(
      JSON.stringify({ error: 'Login failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleTokenVerification(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.token) {
    return new Response(
      JSON.stringify({ error: 'Token required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data: { user }, error } = await supabase.auth.getUser(request.token);

    if (error || !user) {
      return new Response(
        JSON.stringify({ 
          valid: false, 
          error: error?.message || 'Invalid token' 
        }),
        { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    // Get additional user data
    const { data: profile } = await supabase
      .from('profiles')
      .select('*')
      .eq('id', user.id)
      .single();

    const { data: teamMemberships } = await supabase
      .from('team_members')
      .select(`
        team_id,
        role,
        teams:team_id (
          id,
          name,
          settings
        )
      `)
      .eq('user_id', user.id);

    return new Response(
      JSON.stringify({
        valid: true,
        user: {
          ...user,
          profile,
          teams: teamMemberships || []
        },
        verified_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Token verification error:', error);
    return new Response(
      JSON.stringify({ 
        valid: false, 
        error: 'Token verification failed' 
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleTeamAuth(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const authHeader = req.headers.get('Authorization');
  if (!authHeader) {
    return new Response(
      JSON.stringify({ error: 'Authorization required' }),
      { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const { data: { user }, error: authError } = await supabase.auth.getUser(
    authHeader.replace('Bearer ', '')
  );

  if (authError || !user) {
    return new Response(
      JSON.stringify({ error: 'Invalid authorization' }),
      { status: 401, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const teamRequest: TeamAuthRequest = await req.json();

  switch (teamRequest.action) {
    case 'join_team':
      return await handleJoinTeam(teamRequest, user.id, supabase);
    case 'invite_user':
      return await handleInviteUser(teamRequest, user.id, supabase);
    case 'update_role':
      return await handleUpdateRole(teamRequest, user.id, supabase);
    case 'remove_user':
      return await handleRemoveUser(teamRequest, user.id, supabase);
    default:
      return new Response(
        JSON.stringify({ error: 'Unknown team action' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
  }
}

async function handlePermissionCheck(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const permissionCheck: PermissionCheck = await req.json();

  try {
    const hasPermission = await checkUserPermission(permissionCheck, supabase);

    return new Response(
      JSON.stringify({
        user_id: permissionCheck.user_id,
        resource_type: permissionCheck.resource_type,
        resource_id: permissionCheck.resource_id,
        action: permissionCheck.action,
        has_permission: hasPermission,
        checked_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Permission check error:', error);
    return new Response(
      JSON.stringify({
        has_permission: false,
        error: 'Permission check failed'
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleRateLimit(req: Request): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const rateLimitCheck: RateLimitCheck = await req.json();
  const rateLimitKey = `${rateLimitCheck.action}_${rateLimitCheck.user_id}`;
  
  const windowMinutes = rateLimitCheck.window_minutes || 60;
  const maxAttempts = rateLimitCheck.max_attempts || 100;
  
  const allowed = checkRateLimit(rateLimitKey, maxAttempts, windowMinutes);
  const currentCount = rateLimitStore.get(rateLimitKey)?.count || 0;

  return new Response(
    JSON.stringify({
      allowed,
      current_count: currentCount,
      max_attempts: maxAttempts,
      window_minutes: windowMinutes,
      reset_time: rateLimitStore.get(rateLimitKey)?.reset_time || 0
    }),
    { status: allowed ? 200 : 429, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

// Helper functions
function checkRateLimit(key: string, maxAttempts: number, windowMinutes: number): boolean {
  const now = Date.now();
  const windowMs = windowMinutes * 60 * 1000;
  
  const existing = rateLimitStore.get(key);
  
  if (!existing || now > existing.reset_time) {
    rateLimitStore.set(key, {
      count: 1,
      reset_time: now + windowMs
    });
    return true;
  }
  
  if (existing.count >= maxAttempts) {
    return false;
  }
  
  existing.count++;
  rateLimitStore.set(key, existing);
  return true;
}

async function checkUserPermission(check: PermissionCheck, supabase: any): Promise<boolean> {
  // Check team membership and role
  const { data: membership } = await supabase
    .from('team_members')
    .select(`
      role,
      teams:team_id (
        owner_id
      )
    `)
    .eq('user_id', check.user_id)
    .eq('team_id', check.team_id)
    .single();

  if (!membership) {
    return false; // User not in team
  }

  // Role-based permission checking
  const userRole = membership.role;
  const isOwner = membership.teams?.owner_id === check.user_id;

  switch (check.action) {
    case 'read':
      return ['owner', 'admin', 'editor', 'viewer'].includes(userRole);
    case 'write':
      return ['owner', 'admin', 'editor'].includes(userRole);
    case 'delete':
      return ['owner', 'admin'].includes(userRole);
    case 'admin':
      return isOwner || userRole === 'admin';
    case 'process':
      return ['owner', 'admin', 'editor'].includes(userRole);
    default:
      return false;
  }
}

async function handleJoinTeam(request: TeamAuthRequest, userId: string, supabase: any): Promise<Response> {
  // Implementation for joining team with invite token
  if (!request.invite_token) {
    return new Response(
      JSON.stringify({ error: 'Invite token required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Verify invite token and add user to team
  const { data: invite } = await supabase
    .from('team_invites')
    .select('*')
    .eq('token', request.invite_token)
    .eq('team_id', request.team_id)
    .gt('expires_at', new Date().toISOString())
    .single();

  if (!invite) {
    return new Response(
      JSON.stringify({ error: 'Invalid or expired invite token' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Add user to team
  const { error } = await supabase
    .from('team_members')
    .insert({
      team_id: request.team_id,
      user_id: userId,
      role: invite.role || 'viewer',
      joined_at: new Date().toISOString()
    });

  if (error) {
    return new Response(
      JSON.stringify({ error: 'Failed to join team' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Mark invite as used
  await supabase
    .from('team_invites')
    .update({ used_at: new Date().toISOString() })
    .eq('id', invite.id);

  return new Response(
    JSON.stringify({ success: true, team_id: request.team_id, role: invite.role }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleInviteUser(request: TeamAuthRequest, inviterId: string, supabase: any): Promise<Response> {
  // Check if inviter has permission to invite users
  const hasPermission = await checkUserPermission({
    user_id: inviterId,
    resource_type: 'team',
    resource_id: request.team_id,
    action: 'admin',
    team_id: request.team_id
  }, supabase);

  if (!hasPermission) {
    return new Response(
      JSON.stringify({ error: 'Insufficient permissions to invite users' }),
      { status: 403, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Create invite token
  const inviteToken = crypto.randomUUID();
  const expiresAt = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000); // 7 days

  const { error } = await supabase
    .from('team_invites')
    .insert({
      team_id: request.team_id,
      invited_email: request.email,
      role: request.role || 'viewer',
      token: inviteToken,
      invited_by: inviterId,
      expires_at: expiresAt.toISOString()
    });

  if (error) {
    return new Response(
      JSON.stringify({ error: 'Failed to create invite' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // TODO: Send invite email
  
  return new Response(
    JSON.stringify({
      success: true,
      invite_token: inviteToken,
      expires_at: expiresAt.toISOString(),
      invite_url: `${Deno.env.get('SITE_URL')}/invite/${inviteToken}`
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleUpdateRole(request: TeamAuthRequest, requesterId: string, supabase: any): Promise<Response> {
  // Implementation for updating user role
  const hasPermission = await checkUserPermission({
    user_id: requesterId,
    resource_type: 'team',
    resource_id: request.team_id,
    action: 'admin',
    team_id: request.team_id
  }, supabase);

  if (!hasPermission) {
    return new Response(
      JSON.stringify({ error: 'Insufficient permissions' }),
      { status: 403, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const { error } = await supabase
    .from('team_members')
    .update({ role: request.role })
    .eq('team_id', request.team_id)
    .eq('user_id', request.user_id);

  if (error) {
    return new Response(
      JSON.stringify({ error: 'Failed to update role' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({ success: true }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleRemoveUser(request: TeamAuthRequest, requesterId: string, supabase: any): Promise<Response> {
  // Implementation for removing user from team
  const hasPermission = await checkUserPermission({
    user_id: requesterId,
    resource_type: 'team',
    resource_id: request.team_id,
    action: 'admin',
    team_id: request.team_id
  }, supabase);

  if (!hasPermission) {
    return new Response(
      JSON.stringify({ error: 'Insufficient permissions' }),
      { status: 403, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const { error } = await supabase
    .from('team_members')
    .delete()
    .eq('team_id', request.team_id)
    .eq('user_id', request.user_id);

  if (error) {
    return new Response(
      JSON.stringify({ error: 'Failed to remove user' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({ success: true }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleSessionManagement(req: Request, supabase: any): Promise<Response> {
  const url = new URL(req.url);
  const action = url.searchParams.get('action');

  switch (action) {
    case 'list':
      return new Response(
        JSON.stringify({
          active_sessions: activeSessions.size,
          sessions: Array.from(activeSessions.entries()).map(([id, session]) => ({
            session_id: id,
            user_id: session.user_id,
            expires_at: session.expires_at
          }))
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    
    default:
      return new Response(
        JSON.stringify({ error: 'Unknown session action' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
  }
}

async function handleTokenRefresh(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.refresh_token) {
    return new Response(
      JSON.stringify({ error: 'Refresh token required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { data, error } = await supabase.auth.refreshSession({
      refresh_token: request.refresh_token
    });

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({
        success: true,
        session: data.session,
        user: data.user
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: 'Token refresh failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleLogout(request: AuthRequest, supabase: any): Promise<Response> {
  try {
    const { error } = await supabase.auth.signOut();

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({ success: true }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: 'Logout failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handlePasswordReset(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.email) {
    return new Response(
      JSON.stringify({ error: 'Email required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { error } = await supabase.auth.resetPasswordForEmail(request.email, {
      redirectTo: request.redirect_to || `${Deno.env.get('SITE_URL')}/auth/reset-password`
    });

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({ 
        success: true, 
        message: 'Password reset email sent' 
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: 'Password reset failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handlePasswordChange(request: AuthRequest, supabase: any): Promise<Response> {
  if (!request.new_password) {
    return new Response(
      JSON.stringify({ error: 'New password required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  try {
    const { error } = await supabase.auth.updateUser({
      password: request.new_password
    });

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({ 
        success: true, 
        message: 'Password updated successfully' 
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    return new Response(
      JSON.stringify({ error: 'Password change failed' }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}