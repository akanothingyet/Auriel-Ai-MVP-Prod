import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
};

interface AnalyticsEvent {
  event_type: 'page_view' | 'video_upload' | 'video_process' | 'ai_system_usage' | 'export_created' | 'user_action' | 'performance_metric' | 'error_occurred';
  user_id?: string;
  team_id?: string;
  video_id?: string;
  session_id?: string;
  timestamp?: string;
  properties: Record<string, any>;
  metrics?: {
    duration_ms?: number;
    file_size_bytes?: number;
    processing_time_ms?: number;
    memory_usage_mb?: number;
    cpu_usage_percent?: number;
    error_count?: number;
  };
  context?: {
    user_agent?: string;
    ip_address?: string;
    referrer?: string;
    page_url?: string;
    platform?: string;
    device_type?: string;
  };
}

interface MetricsQuery {
  metric_type: 'video_processing' | 'ai_system_performance' | 'user_engagement' | 'system_health' | 'export_analytics';
  start_date?: string;
  end_date?: string;
  user_id?: string;
  team_id?: string;
  video_id?: string;
  group_by?: 'hour' | 'day' | 'week' | 'month';
  filters?: Record<string, any>;
  limit?: number;
}

interface AISystemMetrics {
  system_id: string;
  system_name: string;
  video_id: string;
  processing_time_ms: number;
  confidence_score?: number;
  success: boolean;
  error_message?: string;
  memory_usage_mb?: number;
  gpu_utilization?: number;
  queue_time_ms?: number;
  retry_count?: number;
}

interface PerformanceMetrics {
  endpoint: string;
  method: string;
  response_time_ms: number;
  status_code: number;
  user_id?: string;
  team_id?: string;
  error_message?: string;
  request_size_bytes?: number;
  response_size_bytes?: number;
}

interface UserEngagementMetrics {
  user_id: string;
  team_id?: string;
  action: string;
  video_id?: string;
  duration_ms?: number;
  page_views?: number;
  clicks?: number;
  scroll_depth?: number;
  feature_usage?: Record<string, number>;
}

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
      case 'track':
        return await handleTrackEvent(req, supabase);
      case 'metrics':
        return await handleGetMetrics(req, supabase);
      case 'ai-metrics':
        return await handleAIMetrics(req, supabase);
      case 'performance':
        return await handlePerformanceMetrics(req, supabase);
      case 'engagement':
        return await handleEngagementMetrics(req, supabase);
      case 'dashboard':
        return await handleDashboardData(req, supabase);
      case 'export':
        return await handleExportMetrics(req, supabase);
      default:
        return await handleTrackEvent(req, supabase);
    }

  } catch (error) {
    console.error('Analytics collector error:', error);
    return new Response(
      JSON.stringify({
        error: 'Internal server error',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
});

async function handleTrackEvent(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const event: AnalyticsEvent = await req.json();

  // Validate required fields
  if (!event.event_type) {
    return new Response(
      JSON.stringify({ error: 'event_type is required' }),
      { status: 400, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  // Enrich event with server-side data
  const enrichedEvent = {
    ...event,
    timestamp: event.timestamp || new Date().toISOString(),
    event_id: crypto.randomUUID(),
    context: {
      ...event.context,
      ip_address: req.headers.get('x-forwarded-for') || req.headers.get('x-real-ip') || 'unknown',
      user_agent: req.headers.get('user-agent') || 'unknown',
      server_timestamp: new Date().toISOString()
    }
  };

  try {
    // Store main event
    const { error: eventError } = await supabase
      .from('analytics_events')
      .insert({
        event_id: enrichedEvent.event_id,
        event_type: enrichedEvent.event_type,
        user_id: enrichedEvent.user_id,
        team_id: enrichedEvent.team_id,
        video_id: enrichedEvent.video_id,
        session_id: enrichedEvent.session_id,
        properties: enrichedEvent.properties,
        metrics: enrichedEvent.metrics,
        context: enrichedEvent.context,
        timestamp: enrichedEvent.timestamp
      });

    if (eventError) {
      console.error('Error storing analytics event:', eventError);
      throw eventError;
    }

    // Process specific event types
    await processSpecificEventType(enrichedEvent, supabase);

    // Update real-time metrics if needed
    if (shouldUpdateRealTimeMetrics(enrichedEvent.event_type)) {
      await updateRealTimeMetrics(enrichedEvent, supabase);
    }

    return new Response(
      JSON.stringify({
        success: true,
        event_id: enrichedEvent.event_id,
        timestamp: enrichedEvent.timestamp
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error processing analytics event:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to process event',
        event_id: enrichedEvent.event_id
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleGetMetrics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const query: MetricsQuery = await req.json();

  try {
    let metrics;
    
    switch (query.metric_type) {
      case 'video_processing':
        metrics = await getVideoProcessingMetrics(query, supabase);
        break;
      case 'ai_system_performance':
        metrics = await getAISystemMetrics(query, supabase);
        break;
      case 'user_engagement':
        metrics = await getUserEngagementMetrics(query, supabase);
        break;
      case 'system_health':
        metrics = await getSystemHealthMetrics(query, supabase);
        break;
      case 'export_analytics':
        metrics = await getExportAnalytics(query, supabase);
        break;
      default:
        throw new Error('Unknown metric type');
    }

    return new Response(
      JSON.stringify({
        metric_type: query.metric_type,
        data: metrics,
        generated_at: new Date().toISOString(),
        query_parameters: query
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error getting metrics:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to get metrics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleAIMetrics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const aiMetrics: AISystemMetrics = await req.json();

  try {
    // Store AI system metrics
    const { error } = await supabase
      .from('ai_system_metrics')
      .insert({
        system_id: aiMetrics.system_id,
        system_name: aiMetrics.system_name,
        video_id: aiMetrics.video_id,
        processing_time_ms: aiMetrics.processing_time_ms,
        confidence_score: aiMetrics.confidence_score,
        success: aiMetrics.success,
        error_message: aiMetrics.error_message,
        memory_usage_mb: aiMetrics.memory_usage_mb,
        gpu_utilization: aiMetrics.gpu_utilization,
        queue_time_ms: aiMetrics.queue_time_ms,
        retry_count: aiMetrics.retry_count || 0,
        timestamp: new Date().toISOString()
      });

    if (error) throw error;

    // Update system health dashboard
    await updateAISystemHealth(aiMetrics, supabase);

    return new Response(
      JSON.stringify({
        success: true,
        system_id: aiMetrics.system_id,
        recorded_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error storing AI metrics:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to store AI metrics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handlePerformanceMetrics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const perfMetrics: PerformanceMetrics = await req.json();

  try {
    const { error } = await supabase
      .from('performance_metrics')
      .insert({
        endpoint: perfMetrics.endpoint,
        method: perfMetrics.method,
        response_time_ms: perfMetrics.response_time_ms,
        status_code: perfMetrics.status_code,
        user_id: perfMetrics.user_id,
        team_id: perfMetrics.team_id,
        error_message: perfMetrics.error_message,
        request_size_bytes: perfMetrics.request_size_bytes,
        response_size_bytes: perfMetrics.response_size_bytes,
        timestamp: new Date().toISOString()
      });

    if (error) throw error;

    // Trigger alerts for slow responses or errors
    if (perfMetrics.response_time_ms > 5000 || perfMetrics.status_code >= 400) {
      await triggerPerformanceAlert(perfMetrics, supabase);
    }

    return new Response(
      JSON.stringify({
        success: true,
        recorded_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error storing performance metrics:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to store performance metrics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleEngagementMetrics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const engagementMetrics: UserEngagementMetrics = await req.json();

  try {
    const { error } = await supabase
      .from('user_engagement_metrics')
      .insert({
        user_id: engagementMetrics.user_id,
        team_id: engagementMetrics.team_id,
        action: engagementMetrics.action,
        video_id: engagementMetrics.video_id,
        duration_ms: engagementMetrics.duration_ms,
        page_views: engagementMetrics.page_views,
        clicks: engagementMetrics.clicks,
        scroll_depth: engagementMetrics.scroll_depth,
        feature_usage: engagementMetrics.feature_usage,
        timestamp: new Date().toISOString()
      });

    if (error) throw error;

    return new Response(
      JSON.stringify({
        success: true,
        recorded_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error storing engagement metrics:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to store engagement metrics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleDashboardData(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'GET') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const url = new URL(req.url);
  const team_id = url.searchParams.get('team_id');
  const timeframe = url.searchParams.get('timeframe') || '24h';

  try {
    const dashboardData = await generateDashboardData(team_id, timeframe, supabase);

    return new Response(
      JSON.stringify({
        team_id,
        timeframe,
        data: dashboardData,
        generated_at: new Date().toISOString()
      }),
      { status: 200, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );

  } catch (error) {
    console.error('Error generating dashboard data:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to generate dashboard data',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

async function handleExportMetrics(req: Request, supabase: any): Promise<Response> {
  if (req.method !== 'POST') {
    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { status: 405, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }

  const query: MetricsQuery = await req.json();

  try {
    const metrics = await getMetricsForExport(query, supabase);
    
    // Generate CSV or JSON export
    const format = query.filters?.format || 'json';
    let exportData;
    let contentType;

    if (format === 'csv') {
      exportData = convertToCSV(metrics);
      contentType = 'text/csv';
    } else {
      exportData = JSON.stringify(metrics, null, 2);
      contentType = 'application/json';
    }

    return new Response(exportData, {
      status: 200,
      headers: {
        ...corsHeaders,
        'Content-Type': contentType,
        'Content-Disposition': `attachment; filename="auriel-ai-metrics-${new Date().toISOString().split('T')[0]}.${format}"`
      }
    });

  } catch (error) {
    console.error('Error exporting metrics:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to export metrics',
        details: error.message
      }),
      { status: 500, headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    );
  }
}

// Helper functions

async function processSpecificEventType(event: AnalyticsEvent, supabase: any) {
  switch (event.event_type) {
    case 'video_upload':
      await processVideoUploadEvent(event, supabase);
      break;
    case 'video_process':
      await processVideoProcessEvent(event, supabase);
      break;
    case 'ai_system_usage':
      await processAISystemUsageEvent(event, supabase);
      break;
    case 'export_created':
      await processExportCreatedEvent(event, supabase);
      break;
    case 'error_occurred':
      await processErrorEvent(event, supabase);
      break;
  }
}

function shouldUpdateRealTimeMetrics(eventType: string): boolean {
  return ['video_process', 'ai_system_usage', 'error_occurred', 'performance_metric'].includes(eventType);
}

async function updateRealTimeMetrics(event: AnalyticsEvent, supabase: any) {
  // Update real-time dashboard metrics
  const { error } = await supabase
    .from('realtime_metrics')
    .upsert({
      metric_key: `${event.event_type}_count`,
      metric_value: supabase.rpc('increment_metric', { 
        key: `${event.event_type}_count`,
        increment: 1 
      }),
      team_id: event.team_id,
      updated_at: new Date().toISOString()
    }, {
      onConflict: 'metric_key,team_id'
    });

  if (error) {
    console.error('Error updating real-time metrics:', error);
  }
}

async function getVideoProcessingMetrics(query: MetricsQuery, supabase: any) {
  let sqlQuery = supabase
    .from('analytics_events')
    .select('*')
    .eq('event_type', 'video_process');

  if (query.start_date) sqlQuery = sqlQuery.gte('timestamp', query.start_date);
  if (query.end_date) sqlQuery = sqlQuery.lte('timestamp', query.end_date);
  if (query.team_id) sqlQuery = sqlQuery.eq('team_id', query.team_id);
  if (query.video_id) sqlQuery = sqlQuery.eq('video_id', query.video_id);
  if (query.limit) sqlQuery = sqlQuery.limit(query.limit);

  const { data, error } = await sqlQuery.order('timestamp', { ascending: false });
  
  if (error) throw error;
  return data;
}

async function getAISystemMetrics(query: MetricsQuery, supabase: any) {
  let sqlQuery = supabase
    .from('ai_system_metrics')
    .select('*');

  if (query.start_date) sqlQuery = sqlQuery.gte('timestamp', query.start_date);
  if (query.end_date) sqlQuery = sqlQuery.lte('timestamp', query.end_date);
  if (query.video_id) sqlQuery = sqlQuery.eq('video_id', query.video_id);
  if (query.limit) sqlQuery = sqlQuery.limit(query.limit);

  const { data, error } = await sqlQuery.order('timestamp', { ascending: false });
  
  if (error) throw error;
  return data;
}

async function getUserEngagementMetrics(query: MetricsQuery, supabase: any) {
  let sqlQuery = supabase
    .from('user_engagement_metrics')
    .select('*');

  if (query.start_date) sqlQuery = sqlQuery.gte('timestamp', query.start_date);
  if (query.end_date) sqlQuery = sqlQuery.lte('timestamp', query.end_date);
  if (query.user_id) sqlQuery = sqlQuery.eq('user_id', query.user_id);
  if (query.team_id) sqlQuery = sqlQuery.eq('team_id', query.team_id);
  if (query.limit) sqlQuery = sqlQuery.limit(query.limit);

  const { data, error } = await sqlQuery.order('timestamp', { ascending: false });
  
  if (error) throw error;
  return data;
}

async function getSystemHealthMetrics(query: MetricsQuery, supabase: any) {
  let sqlQuery = supabase
    .from('performance_metrics')
    .select('*');

  if (query.start_date) sqlQuery = sqlQuery.gte('timestamp', query.start_date);
  if (query.end_date) sqlQuery = sqlQuery.lte('timestamp', query.end_date);
  if (query.limit) sqlQuery = sqlQuery.limit(query.limit);

  const { data, error } = await sqlQuery.order('timestamp', { ascending: false });
  
  if (error) throw error;
  return data;
}

async function getExportAnalytics(query: MetricsQuery, supabase: any) {
  let sqlQuery = supabase
    .from('analytics_events')
    .select('*')
    .eq('event_type', 'export_created');

  if (query.start_date) sqlQuery = sqlQuery.gte('timestamp', query.start_date);
  if (query.end_date) sqlQuery = sqlQuery.lte('timestamp', query.end_date);
  if (query.team_id) sqlQuery = sqlQuery.eq('team_id', query.team_id);
  if (query.limit) sqlQuery = sqlQuery.limit(query.limit);

  const { data, error } = await sqlQuery.order('timestamp', { ascending: false });
  
  if (error) throw error;
  return data;
}

async function generateDashboardData(team_id: string | null, timeframe: string, supabase: any) {
  const timeframeSql = getTimeframeSql(timeframe);
  
  // Get various metrics for dashboard
  const promises = [
    getDashboardVideoMetrics(team_id, timeframeSql, supabase),
    getDashboardAIMetrics(team_id, timeframeSql, supabase),
    getDashboardUserMetrics(team_id, timeframeSql, supabase),
    getDashboardPerformanceMetrics(team_id, timeframeSql, supabase)
  ];

  const [videoMetrics, aiMetrics, userMetrics, performanceMetrics] = await Promise.all(promises);

  return {
    video_metrics: videoMetrics,
    ai_system_metrics: aiMetrics,
    user_engagement: userMetrics,
    system_performance: performanceMetrics,
    summary: {
      total_videos_processed: videoMetrics.total_processed || 0,
      total_ai_operations: aiMetrics.total_operations || 0,
      average_processing_time: aiMetrics.avg_processing_time || 0,
      system_uptime_percent: performanceMetrics.uptime_percent || 100
    }
  };
}

function getTimeframeSql(timeframe: string): string {
  const now = new Date();
  switch (timeframe) {
    case '1h':
      return new Date(now.getTime() - 60 * 60 * 1000).toISOString();
    case '24h':
      return new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
    case '7d':
      return new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000).toISOString();
    case '30d':
      return new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000).toISOString();
    default:
      return new Date(now.getTime() - 24 * 60 * 60 * 1000).toISOString();
  }
}

async function getDashboardVideoMetrics(team_id: string | null, timeframeSql: string, supabase: any) {
  let query = supabase
    .from('analytics_events')
    .select('*')
    .eq('event_type', 'video_process')
    .gte('timestamp', timeframeSql);

  if (team_id) query = query.eq('team_id', team_id);

  const { data, error } = await query;
  if (error) throw error;

  return {
    total_processed: data.length,
    successful: data.filter(d => d.properties?.success === true).length,
    failed: data.filter(d => d.properties?.success === false).length,
    avg_processing_time: data.reduce((sum, d) => sum + (d.metrics?.processing_time_ms || 0), 0) / data.length || 0
  };
}

async function getDashboardAIMetrics(team_id: string | null, timeframeSql: string, supabase: any) {
  let query = supabase
    .from('ai_system_metrics')
    .select('*')
    .gte('timestamp', timeframeSql);

  const { data, error } = await query;
  if (error) throw error;

  return {
    total_operations: data.length,
    successful: data.filter(d => d.success === true).length,
    avg_processing_time: data.reduce((sum, d) => sum + (d.processing_time_ms || 0), 0) / data.length || 0,
    avg_confidence: data.reduce((sum, d) => sum + (d.confidence_score || 0), 0) / data.length || 0
  };
}

async function getDashboardUserMetrics(team_id: string | null, timeframeSql: string, supabase: any) {
  let query = supabase
    .from('user_engagement_metrics')
    .select('*')
    .gte('timestamp', timeframeSql);

  if (team_id) query = query.eq('team_id', team_id);

  const { data, error } = await query;
  if (error) throw error;

  const uniqueUsers = new Set(data.map(d => d.user_id)).size;

  return {
    unique_users: uniqueUsers,
    total_actions: data.length,
    avg_session_duration: data.reduce((sum, d) => sum + (d.duration_ms || 0), 0) / data.length || 0,
    total_page_views: data.reduce((sum, d) => sum + (d.page_views || 0), 0)
  };
}

async function getDashboardPerformanceMetrics(team_id: string | null, timeframeSql: string, supabase: any) {
  let query = supabase
    .from('performance_metrics')
    .select('*')
    .gte('timestamp', timeframeSql);

  const { data, error } = await query;
  if (error) throw error;

  const successCount = data.filter(d => d.status_code < 400).length;
  const uptimePercent = data.length > 0 ? (successCount / data.length) * 100 : 100;

  return {
    total_requests: data.length,
    successful_requests: successCount,
    avg_response_time: data.reduce((sum, d) => sum + (d.response_time_ms || 0), 0) / data.length || 0,
    uptime_percent: uptimePercent
  };
}

async function updateAISystemHealth(metrics: AISystemMetrics, supabase: any) {
  const { error } = await supabase
    .from('ai_system_health')
    .upsert({
      system_id: metrics.system_id,
      system_name: metrics.system_name,
      last_success: metrics.success,
      last_processing_time: metrics.processing_time_ms,
      last_confidence_score: metrics.confidence_score,
      last_updated: new Date().toISOString(),
      status: metrics.success ? 'healthy' : 'error'
    }, {
      onConflict: 'system_id'
    });

  if (error) {
    console.error('Error updating AI system health:', error);
  }
}

async function triggerPerformanceAlert(metrics: PerformanceMetrics, supabase: any) {
  const alertData = {
    alert_type: metrics.status_code >= 400 ? 'error' : 'slow_response',
    endpoint: metrics.endpoint,
    response_time_ms: metrics.response_time_ms,
    status_code: metrics.status_code,
    error_message: metrics.error_message,
    timestamp: new Date().toISOString()
  };

  const { error } = await supabase
    .from('performance_alerts')
    .insert(alertData);

  if (error) {
    console.error('Error creating performance alert:', error);
  }
}

async function processVideoUploadEvent(event: AnalyticsEvent, supabase: any) {
  // Track video upload statistics
  const { error } = await supabase
    .from('video_upload_stats')
    .insert({
      video_id: event.video_id,
      user_id: event.user_id,
      team_id: event.team_id,
      file_size_bytes: event.metrics?.file_size_bytes,
      upload_duration_ms: event.metrics?.duration_ms,
      timestamp: event.timestamp
    });

  if (error) {
    console.error('Error tracking video upload stats:', error);
  }
}

async function processVideoProcessEvent(event: AnalyticsEvent, supabase: any) {
  // Update video processing statistics
  const { error } = await supabase
    .from('video_processing_stats')
    .insert({
      video_id: event.video_id,
      user_id: event.user_id,
      team_id: event.team_id,
      processing_time_ms: event.metrics?.processing_time_ms,
      success: event.properties?.success,
      ai_systems_used: event.properties?.ai_systems_used,
      timestamp: event.timestamp
    });

  if (error) {
    console.error('Error tracking video processing stats:', error);
  }
}

async function processAISystemUsageEvent(event: AnalyticsEvent, supabase: any) {
  // Track AI system usage patterns
  const { error } = await supabase
    .from('ai_usage_stats')
    .insert({
      system_name: event.properties?.system_name,
      video_id: event.video_id,
      user_id: event.user_id,
      team_id: event.team_id,
      processing_time_ms: event.metrics?.processing_time_ms,
      success: event.properties?.success,
      confidence_score: event.properties?.confidence_score,
      timestamp: event.timestamp
    });

  if (error) {
    console.error('Error tracking AI usage stats:', error);
  }
}

async function processExportCreatedEvent(event: AnalyticsEvent, supabase: any) {
  // Track export statistics
  const { error } = await supabase
    .from('export_stats')
    .insert({
      export_id: event.properties?.export_id,
      video_id: event.video_id,
      user_id: event.user_id,
      team_id: event.team_id,
      platform: event.properties?.platform,
      format: event.properties?.format,
      file_size_bytes: event.metrics?.file_size_bytes,
      timestamp: event.timestamp
    });

  if (error) {
    console.error('Error tracking export stats:', error);
  }
}

async function processErrorEvent(event: AnalyticsEvent, supabase: any) {
  // Track error occurrences
  const { error } = await supabase
    .from('error_logs')
    .insert({
      error_type: event.properties?.error_type,
      error_message: event.properties?.error_message,
      endpoint: event.properties?.endpoint,
      user_id: event.user_id,
      team_id: event.team_id,
      video_id: event.video_id,
      stack_trace: event.properties?.stack_trace,
      timestamp: event.timestamp
    });

  if (error) {
    console.error('Error logging error event:', error);
  }
}

async function getMetricsForExport(query: MetricsQuery, supabase: any) {
  // Implementation depends on specific metric type
  switch (query.metric_type) {
    case 'video_processing':
      return await getVideoProcessingMetrics(query, supabase);
    case 'ai_system_performance':
      return await getAISystemMetrics(query, supabase);
    case 'user_engagement':
      return await getUserEngagementMetrics(query, supabase);
    default:
      throw new Error('Unsupported export metric type');
  }
}

function convertToCSV(data: any[]): string {
  if (!data.length) return '';
  
  const headers = Object.keys(data[0]);
  const csvContent = [
    headers.join(','),
    ...data.map(row => 
      headers.map(header => {
        const value = row[header];
        return typeof value === 'string' && value.includes(',') 
          ? `"${value}"` 
          : value;
      }).join(',')
    )
  ].join('\n');
  
  return csvContent;
}