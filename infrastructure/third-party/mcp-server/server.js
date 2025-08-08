#!/usr/bin/env node
import { createClient } from '@supabase/supabase-js';
import dotenv from 'dotenv';
import * as readline from 'readline';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import redis, { mcpRedisUtils } from './redis-integration.js';

// Get the directory of this script
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Load .env from the same directory as this script
dotenv.config({ path: join(__dirname, '.env') });

// Service discovery for Docker/local environment
function isDockerEnvironment() {
  return process.env.DOCKER_CONTAINER === 'true' || 
         process.env.KUBERNETES_SERVICE_HOST !== undefined ||
         process.env.NODE_ENV === 'production';
}

function getSupabaseUrl() {
  // Check for explicit SUPABASE_URL first
  if (process.env.SUPABASE_URL) {
    return process.env.SUPABASE_URL;
  }
  
  // Use service discovery
  const isDocker = isDockerEnvironment();
  return isDocker ? 'http://kong:8000' : 'http://localhost:8000';
}

function getServiceRoleKey() {
  return process.env.SUPABASE_SERVICE_ROLE_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImV4cCI6MTk4MzgxMjk5Nn0.EGIM96RAZx35lJzdJsyH-qQwv8Hdp7fsn3W0YpN81IU';
}

// Initialize Supabase with service discovery
const supabaseUrl = getSupabaseUrl();
const serviceRoleKey = getServiceRoleKey();

console.error(`Connecting to Supabase at: ${supabaseUrl}`);

const supabase = createClient(supabaseUrl, serviceRoleKey);

// Create readline interface for stdio communication
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

// Handle incoming requests
rl.on('line', async (line) => {
  let request;
  let id = null;
  const startTime = Date.now();
  
  try {
    request = JSON.parse(line);
    const { method, params } = request;
    id = request.id;

    let result;

    if (method === 'tools/list') {
      result = {
        tools: [
          {
            name: 'upload_video_record',
            description: 'Create a new video record in the database',
            inputSchema: {
              type: 'object',
              properties: {
                user_id: { type: 'string' },
                original_filename: { type: 'string' },
                storage_path: { type: 'string' },
                file_size_mb: { type: 'number' },
                duration_seconds: { type: 'number' },
                platforms: { type: 'array', items: { type: 'string' } }
              }
            }
          },
          {
            name: 'get_training_videos',
            description: 'Get training videos for a user',
            inputSchema: {
              type: 'object',
              properties: {
                user_id: { type: 'string' }
              },
              required: ['user_id']
            }
          },
          {
            name: 'save_analysis_results',
            description: 'Save AI analysis results',
            inputSchema: {
              type: 'object',
              properties: {
                video_id: { type: 'string' },
                analyzer_type: { type: 'string' },
                results: { type: 'object' },
                confidence: { type: 'number' }
              },
              required: ['video_id', 'analyzer_type', 'results']
            }
          },
          {
            name: 'update_video_status',
            description: 'Update video processing status',
            inputSchema: {
              type: 'object',
              properties: {
                video_id: { type: 'string' },
                status: { type: 'string' },
                metadata: { type: 'object' }
              },
              required: ['video_id', 'status']
            }
          },
          {
            name: 'get_training_video_details',
            description: 'Get detailed training video with performance metrics',
            inputSchema: {
              type: 'object',
              properties: {
                video_id: { type: 'string' },
                include_analysis: { type: 'boolean' }
              },
              required: ['video_id']
            }
          },
          {
            name: 'get_learned_patterns',
            description: 'Get learned patterns for a user',
            inputSchema: {
              type: 'object',
              properties: {
                user_id: { type: 'string' },
                pattern_type: { type: 'string' },
                limit: { type: 'number' }
              },
              required: ['user_id']
            }
          },
          {
            name: 'store_extracted_patterns',
            description: 'Store patterns extracted from training videos',
            inputSchema: {
              type: 'object',
              properties: {
                video_id: { type: 'string' },
                patterns: { type: 'array' },
                pattern_type: { type: 'string' }
              },
              required: ['video_id', 'patterns', 'pattern_type']
            }
          },
          {
            name: 'upload_training_video',
            description: 'Upload a training video record',
            inputSchema: {
              type: 'object',
              properties: {
                user_id: { type: 'string' },
                storage_path: { type: 'string' },
                original_filename: { type: 'string' },
                platform: { type: 'string' },
                views: { type: 'number' },
                likes: { type: 'number' },
                shares: { type: 'number' },
                engagement_rate: { type: 'number' },
                viral_score: { type: 'number' }
              },
              required: ['user_id', 'storage_path', 'original_filename', 'platform']
            }
          },
          {
            name: 'redis_health_check',
            description: 'Check Redis connectivity and performance',
            inputSchema: {
              type: 'object',
              properties: {
                detailed: { type: 'boolean' }
              }
            }
          },
          {
            name: 'clear_mcp_cache',
            description: 'Clear MCP tool cache',
            inputSchema: {
              type: 'object',
              properties: {
                tool_name: { type: 'string' }
              }
            }
          }
        ]
      };
    } else if (method === 'tools/call') {
      const { name, arguments: args } = params;

      switch (name) {
        case 'upload_video_record': {
          const { data, error } = await supabase
            .from('videos')
            .insert(args)
            .select()
            .single();
          
          if (error) throw error;
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'get_training_videos': {
          const { user_id } = args;
          
          // Try to get from cache first
          const cached = await mcpRedisUtils.getCachedToolResult('get_training_videos', args);
          if (cached) {
            result = { content: [{ type: 'text', text: JSON.stringify(cached) }] };
            break;
          }
          
          const { data, error } = await supabase
            .from('training_videos')
            .select('*')
            .eq('user_id', user_id)
            .order('engagement_rate', { ascending: false });
          
          if (error) throw error;
          
          // Cache the result for 5 minutes
          await mcpRedisUtils.cacheToolResult('get_training_videos', args, data, 300);
          
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'save_analysis_results': {
          const { data, error } = await supabase
            .from('analysis_results')
            .insert(args)
            .select();
          
          if (error) throw error;
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'update_video_status': {
          const { video_id, status, metadata } = args;
          const updateData = { status };
          
          if (status === 'processing') {
            updateData.processing_started_at = new Date().toISOString();
          } else if (status === 'completed') {
            updateData.processing_completed_at = new Date().toISOString();
          }
          
          const { data, error } = await supabase
            .from('videos')
            .update(updateData)
            .eq('id', video_id)
            .select()
            .single();
          
          if (error) throw error;
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'get_training_video_details': {
          const { video_id, include_analysis } = args;
          
          // Get video with performance metrics
          const { data: video, error: videoError } = await supabase
            .from('training_videos')
            .select('*')
            .eq('id', video_id)
            .single();
          
          if (videoError) throw videoError;
          
          // Optionally include analysis results
          if (include_analysis) {
            const { data: analysis, error: analysisError } = await supabase
              .from('analysis_results')
              .select('*')
              .eq('video_id', video_id);
            
            if (!analysisError) {
              video.analysis_results = analysis;
            }
          }
          
          result = { content: [{ type: 'text', text: JSON.stringify(video) }] };
          break;
        }

        case 'get_learned_patterns': {
          const { user_id, pattern_type, limit = 100 } = args;
          
          let query = supabase
            .from('learned_patterns')
            .select('*')
            .eq('user_id', user_id)
            .order('success_rate', { ascending: false })
            .limit(limit);
          
          if (pattern_type && pattern_type !== 'all') {
            query = query.eq('pattern_type', pattern_type);
          }
          
          const { data, error } = await query;
          
          if (error) throw error;
          result = { content: [{ type: 'text', text: JSON.stringify(data || []) }] };
          break;
        }

        case 'store_extracted_patterns': {
          const { video_id, patterns, pattern_type } = args;
          
          // Store each pattern
          const patternRecords = patterns.map(pattern => ({
            user_id: pattern.user_id || args.user_id,
            video_id: video_id,
            pattern_type: pattern_type,
            pattern_embedding: pattern.embedding || pattern.features || [],
            success_metrics: pattern.metrics || {},
            metadata: pattern.metadata || {},
            success_rate: pattern.success_rate || 0.8,
            sample_count: 1
          }));
          
          const { data, error } = await supabase
            .from('learned_patterns')
            .insert(patternRecords)
            .select();
          
          if (error) throw error;
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'upload_training_video': {
          const videoData = {
            ...args,
            created_at: new Date().toISOString()
          };
          
          const { data, error } = await supabase
            .from('training_videos')
            .insert(videoData)
            .select()
            .single();
          
          if (error) throw error;
          
          // Clear related cache entries
          await mcpRedisUtils.clearMcpCache('get_training_videos');
          
          result = { content: [{ type: 'text', text: JSON.stringify(data) }] };
          break;
        }

        case 'redis_health_check': {
          const { detailed = false } = args;
          
          const health = await mcpRedisUtils.healthCheck();
          
          if (detailed) {
            const stats = await mcpRedisUtils.getCacheStats();
            result = { 
              content: [{ 
                type: 'text', 
                text: JSON.stringify({ ...health, ...stats }) 
              }] 
            };
          } else {
            result = { content: [{ type: 'text', text: JSON.stringify(health) }] };
          }
          break;
        }

        case 'clear_mcp_cache': {
          const { tool_name } = args;
          
          const clearedCount = await mcpRedisUtils.clearMcpCache(tool_name);
          
          result = { 
            content: [{ 
              type: 'text', 
              text: JSON.stringify({ 
                message: `Cleared ${clearedCount} cache entries`,
                tool_name: tool_name || 'all',
                timestamp: new Date().toISOString()
              }) 
            }] 
          };
          break;
        }

        default:
          throw new Error(`Unknown tool: ${name}`);
      }
    } else {
      throw new Error(`Unknown method: ${method}`);
    }

    // Track operation performance
    if (method === 'tools/call') {
      const duration = Date.now() - startTime;
      await mcpRedisUtils.trackMcpOperation(params.name, duration, true);
    }
    
    // Send response
    const response = {
      jsonrpc: '2.0',
      result,
      id
    };
    
    console.log(JSON.stringify(response));
  } catch (error) {
    // Track error performance
    if (request && request.method === 'tools/call' && request.params) {
      const duration = Date.now() - startTime;
      await mcpRedisUtils.trackMcpOperation(request.params.name, duration, false);
    }
    
    const errorResponse = {
      jsonrpc: '2.0',
      error: {
        code: -32603,
        message: error.message
      },
      id: id
    };
    console.log(JSON.stringify(errorResponse));
  }
});

// Log to stderr so it doesn't interfere with stdio communication
console.error('Auriel MCP Server running on stdio');
console.error('Supabase URL:', process.env.SUPABASE_URL ? '✓ Connected' : '✗ Not connected');