#!/usr/bin/env node
import { createClient } from '@supabase/supabase-js';
import * as readline from 'readline';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { readFileSync } from 'fs';

// Get the directory of this script
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Manually load environment variables without using dotenv to avoid stdout pollution
try {
  const envPath = join(__dirname, '.env');
  const envContent = readFileSync(envPath, 'utf8');
  const envLines = envContent.split('\n');
  
  for (const line of envLines) {
    const trimmedLine = line.trim();
    if (trimmedLine && !trimmedLine.startsWith('#')) {
      const [key, ...valueParts] = trimmedLine.split('=');
      const value = valueParts.join('=').trim();
      if (key && value) {
        process.env[key.trim()] = value;
      }
    }
  }
} catch (err) {
  process.stderr.write(`Error loading .env file: ${err.message}\n`);
}

// Validate environment variables
if (!process.env.SUPABASE_URL || !process.env.SUPABASE_SERVICE_ROLE_KEY) {
  process.stderr.write('Error: Missing required environment variables\n');
  process.stderr.write('Please ensure SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are set in .env file\n');
  process.exit(1);
}

// Initialize Supabase
const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY
);

// Create readline interface for stdio communication
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
  terminal: false
});

// Send a JSON-RPC response
function sendResponse(id, result) {
  const response = {
    jsonrpc: '2.0',
    result,
    id
  };
  console.log(JSON.stringify(response));
}

// Send a JSON-RPC error
function sendError(id, code, message) {
  const response = {
    jsonrpc: '2.0',
    error: {
      code,
      message
    },
    id
  };
  console.log(JSON.stringify(response));
}

// Handle incoming requests
rl.on('line', async (line) => {
  let request;
  let id = null;
  
  try {
    request = JSON.parse(line);
    const { method, params } = request;
    id = request.id;

    if (method === 'initialize') {
      sendResponse(id, {
        protocolVersion: '2025-06-18',
        capabilities: {
          tools: {}
        },
        serverInfo: {
          name: 'auriel-ai-mcp',
          version: '1.0.0'
        }
      });
    } else if (method === 'tools/list') {
      sendResponse(id, {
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
                user_id: { type: 'string' },
                limit: { type: 'number' }
              },
              required: []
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
              required: []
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
          }
        ]
      });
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
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data) }] });
          break;
        }

        case 'get_training_videos': {
          const { user_id, limit = 10 } = args;
          
          let query = supabase
            .from('training_videos')
            .select('*')
            .order('engagement_rate', { ascending: false })
            .limit(limit);
            
          if (user_id) {
            query = query.eq('user_id', user_id);
          }
          
          const { data, error } = await query;
          
          if (error) throw error;
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data || []) }] });
          break;
        }

        case 'save_analysis_results': {
          const { data, error } = await supabase
            .from('analysis_results')
            .insert(args)
            .select();
          
          if (error) throw error;
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data) }] });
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
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data) }] });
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
          
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(video) }] });
          break;
        }

        case 'get_learned_patterns': {
          const { user_id, pattern_type, limit = 100 } = args;
          
          let query = supabase
            .from('learned_patterns')
            .select('*')
            .order('created_at', { ascending: false })
            .limit(limit);
          
          if (user_id) {
            query = query.eq('user_id', user_id);
          }
          
          if (pattern_type && pattern_type !== 'all') {
            query = query.eq('pattern_type', pattern_type);
          }
          
          const { data, error } = await query;
          
          if (error) throw error;
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data || []) }] });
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
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data) }] });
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
          sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(data) }] });
          break;
        }

        default:
          throw new Error(`Unknown tool: ${name}`);
      }
    } else {
      throw new Error(`Unknown method: ${method}`);
    }
  } catch (error) {
    sendError(id, -32603, error.message);
  }
});

// Log to stderr only
process.stderr.write('Auriel MCP Server started successfully\n');
process.stderr.write(`Connected to Supabase: ${process.env.SUPABASE_URL}\n`);

// Keep the process alive
process.stdin.resume();