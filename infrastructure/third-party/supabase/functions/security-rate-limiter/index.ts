import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
};

interface RateLimitRequest {
  action: 'check' | 'configure' | 'reset' | 'get_stats' | 'ban' | 'unban';
  user_id?: string;
  ip_address?: string;
  endpoint?: string;
  operation?: string;
  custom_key?: string;
  limit_config?: RateLimitConfig;
  ban_config?: BanConfig;
}

interface RateLimitConfig {
  max_requests: number;
  window_minutes: number;
  burst_limit?: number;
  sliding_window?: boolean;
  whitelist_ips?: string[];
  blacklist_ips?: string[];
  bypass_roles?: string[];
}

interface BanConfig {
  reason: string;
  duration_minutes?: number; // undefined = permanent
  ban_type: 'ip' | 'user' | 'both';
  auto_unban?: boolean;
}

interface SecurityCheck {
  type: 'sql_injection' | 'xss' | 'csrf' | 'suspicious_activity' | 'brute_force' | 'anomaly_detection';
  severity: 'low' | 'medium' | 'high' | 'critical';
  payload: any;
  context: {
    user_id?: string;
    ip_address?: string;
    user_agent?: string;
    endpoint?: string;
    timestamp: string;
  };
}

interface ThreatResponse {
  blocked: boolean;
  threat_level: 'none' | 'low' | 'medium' | 'high' | 'critical';
  actions_taken: string[];
  warnings: string[];
  recommendations: string[];
}

// In-memory stores (in production, use Redis or similar)
const rateLimitStore = new Map<string, { count: number; reset_time: number; burst_count?: number }>();
const bannedEntities = new Map<string, { reason: string; expires_at?: number; ban_type: string }>();
const securityAlerts = new Map<string, number>(); // Track security events per entity

// Default rate limit configurations
const DEFAULT_LIMITS = {
  video_upload: { max_requests: 10, window_minutes: 60, burst_limit: 3 },
  ai_processing: { max_requests: 100, window_minutes: 60, burst_limit: 20 },
  api_general: { max_requests: 1000, window_minutes: 60, burst_limit: 100 },
  auth_attempts: { max_requests: 5, window_minutes: 15, burst_limit: 2 },
  export_requests: { max_requests: 20, window_minutes: 60, burst_limit: 5 }
};

// Security patterns for threat detection
const SECURITY_PATTERNS = {
  sql_injection: [
    /('|(\\0)|(\\x00)|(\\n)|(\\r)|(\\x1a)|(\\x22)|(\\x27)|(\\x5c)|(\\x3d))/i,
    /(union|select|insert|update|delete|drop|create|alter|exec|execute)/i,
    /(script|javascript|vbscript|onload|onerror|onclick)/i
  ],
  xss: [
    /<script[^>]*>.*?<\/script>/gi,
    /javascript:/gi,
    /on\w+\s*=/gi,
    /<iframe[^>]*>.*?<\/iframe>/gi
  ],
  suspicious_activity: [
    /\.\.\//g, // Path traversal
    /etc\/passwd/i,
    /proc\/self/i,
    /cmd\.exe/i,
    /powershell/i
  ]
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
    const endpoint = url.pathname.split('/').pop();

    switch (endpoint) {
      case 'rate-limit':
        return await handleRateLimit(req, supabase);
      case 'security-check':
        return await handleSecurityCheck(req, supabase);
      case 'threat-analysis':
        return await handleThreatAnalysis(req, supabase);
      case 'ban-management':
        return await handleBanManagement(req, supabase);
      case 'whitelist':
        return await handleWhitelist(req, supabase);
      case 'analytics':
        return await handleSecurityAnalytics(req, supabase);
      default:
        return await handleRateLimit(req, supabase);
    }

  } catch (error) {
    console.error('Security rate limiter error:', error);
    return new Response(
      JSON.stringify({
        error: 'Internal server error',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});

async function handleRateLimit(req: Request, supabase: any): Promise<Response> {
  if (req.method === 'GET') {
    // Check rate limit status
    const url = new URL(req.url);
    const user_id = url.searchParams.get('user_id');
    const ip_address = url.searchParams.get('ip_address') || getClientIP(req);
    const operation = url.searchParams.get('operation') || 'api_general';

    const result = await checkRateLimit(user_id, ip_address, operation, DEFAULT_LIMITS[operation as keyof typeof DEFAULT_LIMITS]);

    return new Response(
      JSON.stringify({
        allowed: result.allowed,
        remaining: result.remaining,
        reset_time: result.reset_time,
        burst_remaining: result.burst_remaining,
        operation,
        checked_at: new Date().toISOString()
      }),
      { status: result.allowed ? 200 : 429, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  if (req.method === 'POST') {
    const rateLimitRequest: RateLimitRequest = await req.json();

    switch (rateLimitRequest.action) {
      case 'check':
        return await performRateLimitCheck(rateLimitRequest, supabase);
      case 'configure':
        return await configureRateLimit(rateLimitRequest, supabase);
      case 'reset':
        return await resetRateLimit(rateLimitRequest, supabase);
      case 'get_stats':
        return await getRateLimitStats(rateLimitRequest, supabase);
      default:
        return new Response(
          JSON.stringify({ error: 'Unknown rate limit action' }),
          { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
    }
  }

  return new Response(
    JSON.stringify({ error: 'Method not allowed' }),
    { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleSecurityCheck(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const securityCheck: SecurityCheck = await req.json();

  try {
    const threatResponse = await analyzeThreat(securityCheck, supabase);

    // Log security event
    await logSecurityEvent(securityCheck, threatResponse, supabase);

    // Take automatic actions if threat level is high
    if (threatResponse.threat_level === 'high' || threatResponse.threat_level === 'critical') {
      await takeAutomaticSecurityActions(securityCheck, threatResponse, supabase);
    }

    return new Response(
      JSON.stringify({
        threat_detected: threatResponse.blocked,
        threat_level: threatResponse.threat_level,
        actions_taken: threatResponse.actions_taken,
        warnings: threatResponse.warnings,
        recommendations: threatResponse.recommendations,
        analyzed_at: new Date().toISOString()
      }),
      { 
        status: threatResponse.blocked ? 403 : 200, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    );

  } catch (error) {
    console.error('Security check error:', error);
    return new Response(
      JSON.stringify({
        error: 'Security check failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleThreatAnalysis(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const { payload, context } = await req.json();

  try {
    const analysis = await performComprehensiveThreatAnalysis(payload, context, supabase);

    return new Response(
      JSON.stringify({
        analysis_id: crypto.randomUUID(),
        threat_score: analysis.threat_score,
        categories: analysis.categories,
        indicators: analysis.indicators,
        confidence: analysis.confidence,
        recommended_actions: analysis.recommended_actions,
        analyzed_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Threat analysis error:', error);
    return new Response(
      JSON.stringify({
        error: 'Threat analysis failed',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleBanManagement(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const banRequest: RateLimitRequest = await req.json();

  switch (banRequest.action) {
    case 'ban':
      return await banEntity(banRequest, supabase);
    case 'unban':
      return await unbanEntity(banRequest, supabase);
    default:
      return new Response(
        JSON.stringify({ error: 'Unknown ban action' }),
        { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
  }
}

async function handleWhitelist(req: Request, supabase: any): Promise<Response> {
  if (req.method === 'GET') {
    // Get whitelist
    const { data, error } = await supabase
      .from('security_whitelist')
      .select('*')
      .eq('active', true);

    if (error) {
      return new Response(
        JSON.stringify({ error: error.message }),
        { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    return new Response(
      JSON.stringify({
        whitelist: data,
        retrieved_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  if (req.method === 'POST') {
    const { action, entity_type, entity_value, reason } = await req.json();

    if (action === 'add') {
      const { error } = await supabase
        .from('security_whitelist')
        .insert({
          entity_type,
          entity_value,
          reason,
          active: true,
          created_at: new Date().toISOString()
        });

      if (error) {
        return new Response(
          JSON.stringify({ error: error.message }),
          { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      return new Response(
        JSON.stringify({
          success: true,
          message: 'Entity added to whitelist'
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }

    if (action === 'remove') {
      const { error } = await supabase
        .from('security_whitelist')
        .update({ active: false })
        .eq('entity_type', entity_type)
        .eq('entity_value', entity_value);

      if (error) {
        return new Response(
          JSON.stringify({ error: error.message }),
          { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
        );
      }

      return new Response(
        JSON.stringify({
          success: true,
          message: 'Entity removed from whitelist'
        }),
        { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      );
    }
  }

  return new Response(
    JSON.stringify({ error: 'Method not allowed' }),
    { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function handleSecurityAnalytics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'GET') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const url = new URL(req.url);
  const timeframe = url.searchParams.get('timeframe') || '24h';
  const metric_type = url.searchParams.get('type') || 'all';

  try {
    const analytics = await generateSecurityAnalytics(timeframe, metric_type, supabase);

    return new Response(
      JSON.stringify({
        timeframe,
        metric_type,
        analytics,
        generated_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Security analytics error:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to generate security analytics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

// Helper functions

async function checkRateLimit(
  user_id: string | null, 
  ip_address: string, 
  operation: string, 
  config: RateLimitConfig
): Promise<{ allowed: boolean; remaining: number; reset_time: number; burst_remaining?: number }> {
  const key = user_id ? `user_${user_id}_${operation}` : `ip_${ip_address}_${operation}`;
  const now = Date.now();
  const windowMs = config.window_minutes * 60 * 1000;

  // Check if entity is banned
  if (bannedEntities.has(user_id || ip_address)) {
    const banInfo = bannedEntities.get(user_id || ip_address)!;
    if (!banInfo.expires_at || now < banInfo.expires_at) {
      return { allowed: false, remaining: 0, reset_time: banInfo.expires_at || now + 86400000 };
    } else {
      bannedEntities.delete(user_id || ip_address);
    }
  }

  let entry = rateLimitStore.get(key);
  
  if (!entry || now > entry.reset_time) {
    // New window
    entry = {
      count: 1,
      reset_time: now + windowMs,
      burst_count: config.burst_limit ? 1 : undefined
    };
    rateLimitStore.set(key, entry);
    
    return {
      allowed: true,
      remaining: config.max_requests - 1,
      reset_time: entry.reset_time,
      burst_remaining: config.burst_limit ? config.burst_limit - 1 : undefined
    };
  }

  // Check burst limit first
  if (config.burst_limit && entry.burst_count !== undefined) {
    if (entry.burst_count >= config.burst_limit) {
      // Check if we need to apply longer cooldown
      const burstCooldown = 5 * 60 * 1000; // 5 minutes
      if (now - (entry.reset_time - windowMs) < burstCooldown) {
        return {
          allowed: false,
          remaining: 0,
          reset_time: entry.reset_time,
          burst_remaining: 0
        };
      }
    }
  }

  // Check regular limit
  if (entry.count >= config.max_requests) {
    return {
      allowed: false,
      remaining: 0,
      reset_time: entry.reset_time,
      burst_remaining: config.burst_limit ? Math.max(0, config.burst_limit - (entry.burst_count || 0)) : undefined
    };
  }

  // Increment counters
  entry.count++;
  if (config.burst_limit && entry.burst_count !== undefined) {
    entry.burst_count++;
  }
  rateLimitStore.set(key, entry);

  return {
    allowed: true,
    remaining: config.max_requests - entry.count,
    reset_time: entry.reset_time,
    burst_remaining: config.burst_limit ? Math.max(0, config.burst_limit - (entry.burst_count || 0)) : undefined
  };
}

async function performRateLimitCheck(request: RateLimitRequest, supabase: any): Promise<Response> {
  const config = request.limit_config || DEFAULT_LIMITS[request.operation as keyof typeof DEFAULT_LIMITS] || DEFAULT_LIMITS.api_general;
  const ip_address = request.ip_address || 'unknown';

  const result = await checkRateLimit(request.user_id || null, ip_address, request.operation || 'api_general', config);

  // Log rate limit check
  await supabase
    .from('rate_limit_logs')
    .insert({
      user_id: request.user_id,
      ip_address,
      operation: request.operation,
      allowed: result.allowed,
      remaining: result.remaining,
      timestamp: new Date().toISOString()
    });

  return new Response(
    JSON.stringify({
      allowed: result.allowed,
      remaining: result.remaining,
      reset_time: result.reset_time,
      burst_remaining: result.burst_remaining,
      checked_at: new Date().toISOString()
    }),
    { 
      status: result.allowed ? 200 : 429, 
      headers: { 
        ...corsHeaders, 
        'Content-Type': 'application/json',
        'X-RateLimit-Limit': config.max_requests.toString(),
        'X-RateLimit-Remaining': result.remaining.toString(),
        'X-RateLimit-Reset': result.reset_time.toString()
      } 
    }
  );
}

async function analyzeThreat(check: SecurityCheck, supabase: any): Promise<ThreatResponse> {
  const response: ThreatResponse = {
    blocked: false,
    threat_level: 'none',
    actions_taken: [],
    warnings: [],
    recommendations: []
  };

  let threatScore = 0;
  const indicators: string[] = [];

  // Check for SQL injection
  if (check.type === 'sql_injection' || check.type === 'suspicious_activity') {
    for (const pattern of SECURITY_PATTERNS.sql_injection) {
      if (pattern.test(JSON.stringify(check.payload))) {
        threatScore += 50;
        indicators.push('SQL injection pattern detected');
        break;
      }
    }
  }

  // Check for XSS
  if (check.type === 'xss' || check.type === 'suspicious_activity') {
    for (const pattern of SECURITY_PATTERNS.xss) {
      if (pattern.test(JSON.stringify(check.payload))) {
        threatScore += 40;
        indicators.push('XSS pattern detected');
        break;
      }
    }
  }

  // Check for suspicious activity
  if (check.type === 'suspicious_activity') {
    for (const pattern of SECURITY_PATTERNS.suspicious_activity) {
      if (pattern.test(JSON.stringify(check.payload))) {
        threatScore += 30;
        indicators.push('Suspicious activity pattern detected');
        break;
      }
    }
  }

  // Check for brute force patterns
  if (check.type === 'brute_force') {
    const entity = check.context.user_id || check.context.ip_address;
    const alertCount = securityAlerts.get(entity!) || 0;
    
    if (alertCount > 10) {
      threatScore += 60;
      indicators.push('Brute force attack pattern detected');
    }
    
    securityAlerts.set(entity!, alertCount + 1);
  }

  // Determine threat level and actions
  if (threatScore >= 80) {
    response.threat_level = 'critical';
    response.blocked = true;
    response.actions_taken.push('Request blocked');
    response.actions_taken.push('IP address temporarily banned');
    response.recommendations.push('Investigate source immediately');
  } else if (threatScore >= 60) {
    response.threat_level = 'high';
    response.blocked = true;
    response.actions_taken.push('Request blocked');
    response.warnings.push('High threat level detected');
    response.recommendations.push('Monitor source closely');
  } else if (threatScore >= 30) {
    response.threat_level = 'medium';
    response.warnings.push('Medium threat level detected');
    response.recommendations.push('Log and monitor');
  } else if (threatScore > 0) {
    response.threat_level = 'low';
    response.warnings.push('Low threat level detected');
  }

  return response;
}

async function performComprehensiveThreatAnalysis(payload: any, context: any, supabase: any) {
  let threatScore = 0;
  const categories: string[] = [];
  const indicators: string[] = [];

  // Analyze payload structure
  if (typeof payload === 'object' && payload !== null) {
    const payloadStr = JSON.stringify(payload);
    
    // Check for oversized payload
    if (payloadStr.length > 1000000) { // 1MB
      threatScore += 20;
      categories.push('oversized_payload');
      indicators.push('Payload exceeds size limits');
    }

    // Check for suspicious keys
    const suspiciousKeys = ['eval', 'exec', 'system', 'shell', 'cmd', 'proc', 'file', 'require', 'import'];
    for (const key of suspiciousKeys) {
      if (payloadStr.toLowerCase().includes(key)) {
        threatScore += 15;
        categories.push('suspicious_keys');
        indicators.push(`Suspicious key detected: ${key}`);
      }
    }
  }

  // Analyze request frequency
  const entity = context.user_id || context.ip_address;
  const recentRequests = securityAlerts.get(entity) || 0;
  
  if (recentRequests > 100) {
    threatScore += 40;
    categories.push('high_frequency');
    indicators.push('Abnormally high request frequency');
  }

  // Geolocation analysis (if available)
  if (context.ip_address) {
    // This would integrate with a geolocation service
    // For now, we'll check against known bad IP ranges
    const badIpRanges = ['10.0.0.0/8', '192.168.0.0/16']; // Example
    // Implementation would check if IP is in suspicious ranges
  }

  const confidence = Math.min(100, threatScore + 20); // Base confidence of 20%

  const recommended_actions = [];
  if (threatScore >= 60) {
    recommended_actions.push('Block request');
    recommended_actions.push('Temporary ban entity');
  } else if (threatScore >= 30) {
    recommended_actions.push('Enhanced monitoring');
    recommended_actions.push('Rate limit entity');
  } else if (threatScore > 0) {
    recommended_actions.push('Log for analysis');
  }

  return {
    threat_score: threatScore,
    categories,
    indicators,
    confidence,
    recommended_actions
  };
}

async function takeAutomaticSecurityActions(check: SecurityCheck, response: ThreatResponse, supabase: any) {
  const entity = check.context.user_id || check.context.ip_address!;
  
  if (response.threat_level === 'critical') {
    // Ban for 24 hours
    const banUntil = Date.now() + 24 * 60 * 60 * 1000;
    bannedEntities.set(entity, {
      reason: `Critical threat detected: ${check.type}`,
      expires_at: banUntil,
      ban_type: check.context.user_id ? 'user' : 'ip'
    });

    // Log ban in database
    await supabase
      .from('security_bans')
      .insert({
        entity_type: check.context.user_id ? 'user' : 'ip',
        entity_value: entity,
        reason: `Critical threat detected: ${check.type}`,
        expires_at: new Date(banUntil).toISOString(),
        created_at: new Date().toISOString()
      });
  }

  if (response.threat_level === 'high') {
    // Temporary ban for 1 hour
    const banUntil = Date.now() + 60 * 60 * 1000;
    bannedEntities.set(entity, {
      reason: `High threat detected: ${check.type}`,
      expires_at: banUntil,
      ban_type: check.context.user_id ? 'user' : 'ip'
    });
  }

  // Send alert to administrators
  if (response.threat_level === 'critical' || response.threat_level === 'high') {
    await sendSecurityAlert(check, response, supabase);
  }
}

async function logSecurityEvent(check: SecurityCheck, response: ThreatResponse, supabase: any) {
  try {
    await supabase
      .from('security_events')
      .insert({
        event_type: check.type,
        severity: check.severity,
        threat_level: response.threat_level,
        blocked: response.blocked,
        user_id: check.context.user_id,
        ip_address: check.context.ip_address,
        user_agent: check.context.user_agent,
        endpoint: check.context.endpoint,
        payload: check.payload,
        actions_taken: response.actions_taken,
        warnings: response.warnings,
        timestamp: check.context.timestamp
      });
  } catch (error) {
    console.error('Error logging security event:', error);
  }
}

async function sendSecurityAlert(check: SecurityCheck, response: ThreatResponse, supabase: any) {
  const alertData = {
    alert_type: 'security_threat',
    severity: response.threat_level,
    title: `${response.threat_level.toUpperCase()} Security Threat Detected`,
    description: `Threat type: ${check.type}, Actions taken: ${response.actions_taken.join(', ')}`,
    entity: check.context.user_id || check.context.ip_address,
    timestamp: new Date().toISOString()
  };

  try {
    await supabase
      .from('security_alerts')
      .insert(alertData);

    // Send webhook notification if configured
    const webhookUrl = Deno.env.get('SECURITY_WEBHOOK_URL');
    if (webhookUrl) {
      await fetch(webhookUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(alertData)
      });
    }
  } catch (error) {
    console.error('Error sending security alert:', error);
  }
}

function getClientIP(req: Request): string {
  return req.headers.get('x-forwarded-for') || 
         req.headers.get('x-real-ip') || 
         req.headers.get('cf-connecting-ip') || 
         'unknown';
}

async function configureRateLimit(request: RateLimitRequest, supabase: any): Promise<Response> {
  if (!request.limit_config || !request.operation) {
    return new Response(
      JSON.stringify({ error: 'limit_config and operation required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Store configuration in database
  const { error } = await supabase
    .from('rate_limit_configs')
    .upsert({
      operation: request.operation,
      max_requests: request.limit_config.max_requests,
      window_minutes: request.limit_config.window_minutes,
      burst_limit: request.limit_config.burst_limit,
      sliding_window: request.limit_config.sliding_window,
      updated_at: new Date().toISOString()
    }, {
      onConflict: 'operation'
    });

  if (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({
      success: true,
      operation: request.operation,
      config: request.limit_config,
      updated_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function resetRateLimit(request: RateLimitRequest, supabase: any): Promise<Response> {
  const entity = request.user_id || request.ip_address;
  if (!entity || !request.operation) {
    return new Response(
      JSON.stringify({ error: 'user_id or ip_address and operation required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const key = request.user_id ? `user_${request.user_id}_${request.operation}` : `ip_${request.ip_address}_${request.operation}`;
  rateLimitStore.delete(key);

  // Log reset action
  await supabase
    .from('rate_limit_resets')
    .insert({
      entity_type: request.user_id ? 'user' : 'ip',
      entity_value: entity,
      operation: request.operation,
      reset_at: new Date().toISOString()
    });

  return new Response(
    JSON.stringify({
      success: true,
      entity,
      operation: request.operation,
      reset_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function getRateLimitStats(request: RateLimitRequest, supabase: any): Promise<Response> {
  const stats = {
    active_limits: rateLimitStore.size,
    banned_entities: bannedEntities.size,
    security_alerts: securityAlerts.size,
    configurations: Object.keys(DEFAULT_LIMITS).length
  };

  // Get database stats
  const promises = [
    supabase.from('rate_limit_logs').select('*', { count: 'exact', head: true }),
    supabase.from('security_events').select('*', { count: 'exact', head: true }),
    supabase.from('security_bans').select('*', { count: 'exact', head: true })
  ];

  try {
    const [rateLimitLogs, securityEvents, securityBans] = await Promise.all(promises);

    return new Response(
      JSON.stringify({
        memory_stats: stats,
        database_stats: {
          total_rate_limit_logs: rateLimitLogs.count || 0,
          total_security_events: securityEvents.count || 0,
          total_security_bans: securityBans.count || 0
        },
        generated_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  } catch (error) {
    return new Response(
      JSON.stringify({
        memory_stats: stats,
        database_error: error.message,
        generated_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function banEntity(request: RateLimitRequest, supabase: any): Promise<Response> {
  if (!request.ban_config || (!request.user_id && !request.ip_address)) {
    return new Response(
      JSON.stringify({ error: 'ban_config and user_id or ip_address required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const entity = request.user_id || request.ip_address!;
  const banUntil = request.ban_config.duration_minutes 
    ? Date.now() + request.ban_config.duration_minutes * 60 * 1000
    : undefined;

  bannedEntities.set(entity, {
    reason: request.ban_config.reason,
    expires_at: banUntil,
    ban_type: request.ban_config.ban_type
  });

  // Store in database
  const { error } = await supabase
    .from('security_bans')
    .insert({
      entity_type: request.user_id ? 'user' : 'ip',
      entity_value: entity,
      reason: request.ban_config.reason,
      expires_at: banUntil ? new Date(banUntil).toISOString() : null,
      created_at: new Date().toISOString()
    });

  if (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({
      success: true,
      entity,
      reason: request.ban_config.reason,
      expires_at: banUntil ? new Date(banUntil).toISOString() : 'permanent',
      banned_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function unbanEntity(request: RateLimitRequest, supabase: any): Promise<Response> {
  const entity = request.user_id || request.ip_address;
  if (!entity) {
    return new Response(
      JSON.stringify({ error: 'user_id or ip_address required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  bannedEntities.delete(entity);

  // Update database
  const { error } = await supabase
    .from('security_bans')
    .update({ 
      expires_at: new Date().toISOString(),
      unbanned_at: new Date().toISOString()
    })
    .eq('entity_value', entity)
    .is('unbanned_at', null);

  if (error) {
    return new Response(
      JSON.stringify({ error: error.message }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  return new Response(
    JSON.stringify({
      success: true,
      entity,
      unbanned_at: new Date().toISOString()
    }),
    { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  );
}

async function generateSecurityAnalytics(timeframe: string, metricType: string, supabase: any) {
  const startTime = new Date();
  
  switch (timeframe) {
    case '1h':
      startTime.setHours(startTime.getHours() - 1);
      break;
    case '24h':
      startTime.setHours(startTime.getHours() - 24);
      break;
    case '7d':
      startTime.setDate(startTime.getDate() - 7);
      break;
    case '30d':
      startTime.setDate(startTime.getDate() - 30);
      break;
    default:
      startTime.setHours(startTime.getHours() - 24);
  }

  const analytics: any = {
    timeframe,
    period_start: startTime.toISOString(),
    period_end: new Date().toISOString()
  };

  try {
    if (metricType === 'all' || metricType === 'rate_limits') {
      const { data: rateLimitData } = await supabase
        .from('rate_limit_logs')
        .select('*')
        .gte('timestamp', startTime.toISOString());

      analytics.rate_limits = {
        total_checks: rateLimitData?.length || 0,
        blocked_requests: rateLimitData?.filter((r: any) => !r.allowed).length || 0,
        allowed_requests: rateLimitData?.filter((r: any) => r.allowed).length || 0,
        block_rate: rateLimitData?.length 
          ? (rateLimitData.filter((r: any) => !r.allowed).length / rateLimitData.length) * 100 
          : 0
      };
    }

    if (metricType === 'all' || metricType === 'security_events') {
      const { data: securityData } = await supabase
        .from('security_events')
        .select('*')
        .gte('timestamp', startTime.toISOString());

      analytics.security_events = {
        total_events: securityData?.length || 0,
        blocked_events: securityData?.filter((e: any) => e.blocked).length || 0,
        by_severity: securityData?.reduce((acc: any, event: any) => {
          acc[event.severity] = (acc[event.severity] || 0) + 1;
          return acc;
        }, {}) || {},
        by_type: securityData?.reduce((acc: any, event: any) => {
          acc[event.event_type] = (acc[event.event_type] || 0) + 1;
          return acc;
        }, {}) || {}
      };
    }

    if (metricType === 'all' || metricType === 'bans') {
      const { data: banData } = await supabase
        .from('security_bans')
        .select('*')
        .gte('created_at', startTime.toISOString());

      analytics.bans = {
        total_bans: banData?.length || 0,
        ip_bans: banData?.filter((b: any) => b.entity_type === 'ip').length || 0,
        user_bans: banData?.filter((b: any) => b.entity_type === 'user').length || 0,
        permanent_bans: banData?.filter((b: any) => !b.expires_at).length || 0,
        temporary_bans: banData?.filter((b: any) => b.expires_at).length || 0
      };
    }

    return analytics;

  } catch (error) {
    console.error('Error generating security analytics:', error);
    return {
      ...analytics,
      error: 'Failed to retrieve some metrics',
      details: error.message
    };
  }
}