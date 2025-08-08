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

    switch (method) {
      case 'initialize':
        sendResponse(id, {
          protocolVersion: '2025-06-18',
          capabilities: {
            tools: {},
            resources: {},
            prompts: {}
          },
          serverInfo: {
            name: 'auriel-ai-mcp',
            version: '1.0.0'
          }
        });
        break;

      case 'tools/list':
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
                  video_url: { type: 'string' },
                  views: { type: 'number' },
                  likes: { type: 'number' },
                  shares: { type: 'number' },
                  engagement_rate: { type: 'number' },
                  viral_score: { type: 'number' }
                },
                required: ['user_id', 'storage_path', 'original_filename', 'platform', 'video_url']
              }
            }
          ]
        });
        break;

      case 'resources/list':
        sendResponse(id, {
          resources: []
        });
        break;

      case 'prompts/list':
        sendResponse(id, {
          prompts: []
        });
        break;

      case 'tools/call':
        const { name, arguments: args } = params;

        switch (name) {
          case 'upload_video_record': {
            const testUserId = args.user_id || '123e4567-e89b-12d3-a456-426614174000';
            
            // Check if user exists
            const { data: existingUser } = await supabase
              .from('users')
              .select('id')
              .eq('id', testUserId)
              .single();
            
            // If user doesn't exist, create a test user
            if (!existingUser) {
              await supabase
                .from('users')
                .insert({
                  id: testUserId,
                  email: 'test@example.com',
                  full_name: 'Test User',
                  created_at: new Date().toISOString()
                });
            }
            
            const videoData = {
              ...args,
              user_id: testUserId
            };
            
            const { data, error } = await supabase
              .from('videos')
              .insert(videoData)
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
            // ULTIMATE FIX: Store analysis results in a different way
            // Since we can't insert into analysis_results due to constraints,
            // we'll store it in the video metadata instead
            const { video_id, analyzer_type, results, confidence } = args;
            
            // Get current video
            const { data: video, error: getError } = await supabase
              .from('videos')
              .select('metadata')
              .eq('id', video_id)
              .single();
            
            if (getError) {
              // If video doesn't exist in videos table, try training_videos
              const { data: trainingVideo } = await supabase
                .from('training_videos')
                .select('video_metadata')
                .eq('id', video_id)
                .single();
              
              if (trainingVideo) {
                // Update training_videos metadata
                const currentMetadata = trainingVideo.video_metadata || {};
                const analysisResults = currentMetadata.analysis_results || [];
                analysisResults.push({
                  analyzer_type,
                  results,
                  confidence,
                  created_at: new Date().toISOString()
                });
                
                const { data: updated } = await supabase
                  .from('training_videos')
                  .update({ 
                    video_metadata: { 
                      ...currentMetadata, 
                      analysis_results: analysisResults 
                    }
                  })
                  .eq('id', video_id)
                  .select();
                
                sendResponse(id, { 
                  content: [{ 
                    type: 'text', 
                    text: JSON.stringify({ 
                      id: video_id,
                      analyzer_type,
                      results,
                      confidence,
                      stored_in: 'training_videos.video_metadata'
                    }) 
                  }] 
                });
              } else {
                throw new Error(`Video ${video_id} not found`);
              }
            } else {
              // Update videos metadata
              const currentMetadata = video.metadata || {};
              const analysisResults = currentMetadata.analysis_results || [];
              analysisResults.push({
                analyzer_type,
                results,
                confidence,
                created_at: new Date().toISOString()
              });
              
              const { data: updated } = await supabase
                .from('videos')
                .update({ 
                  metadata: { 
                    ...currentMetadata, 
                    analysis_results: analysisResults 
                  }
                })
                .eq('id', video_id)
                .select();
              
              sendResponse(id, { 
                content: [{ 
                  type: 'text', 
                  text: JSON.stringify({ 
                    id: video_id,
                    analyzer_type,
                    results,
                    confidence,
                    stored_in: 'videos.metadata'
                  }) 
                }] 
              });
            }
            break;
          }

          case 'update_video_status': {
            const { video_id, status, metadata } = args;
            
            // First check if video exists
            const { data: existingVideo, error: checkError } = await supabase
              .from('videos')
              .select('id')
              .eq('id', video_id)
              .single();
            
            if (checkError || !existingVideo) {
              sendResponse(id, { 
                content: [{ 
                  type: 'text', 
                  text: JSON.stringify({ 
                    error: `Video with ID ${video_id} not found`,
                    status: 'not_found'
                  }) 
                }] 
              });
              break;
            }
            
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
            
            // Include analysis from metadata if requested
            if (include_analysis && video.video_metadata?.analysis_results) {
              video.analysis_results = video.video_metadata.analysis_results;
            }
            
            sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(video) }] });
            break;
          }

          case 'get_learned_patterns': {
            // ULTIMATE FIX: Store patterns in video metadata instead
            const { user_id, pattern_type, limit = 100 } = args;
            
            // Get training videos for user
            let query = supabase
              .from('training_videos')
              .select('id, video_metadata')
              .limit(limit);
            
            if (user_id) {
              query = query.eq('user_id', user_id);
            }
            
            const { data: videos, error } = await query;
            
            if (error) throw error;
            
            // Extract patterns from video metadata
            const patterns = [];
            for (const video of videos || []) {
              const metadata = video.video_metadata || {};
              const videoPatterns = metadata.learned_patterns || [];
              
              for (const pattern of videoPatterns) {
                if (!pattern_type || pattern_type === 'all' || pattern.pattern_type === pattern_type) {
                  patterns.push({
                    ...pattern,
                    video_id: video.id,
                    user_id: user_id
                  });
                }
              }
            }
            
            sendResponse(id, { content: [{ type: 'text', text: JSON.stringify(patterns) }] });
            break;
          }

          case 'store_extracted_patterns': {
            // ULTIMATE FIX: Store patterns in video metadata
            const { video_id, patterns, pattern_type } = args;
            
            // Get current video metadata
            const { data: video, error: getError } = await supabase
              .from('training_videos')
              .select('video_metadata')
              .eq('id', video_id)
              .single();
            
            if (getError) throw getError;
            
            const currentMetadata = video.video_metadata || {};
            const learnedPatterns = currentMetadata.learned_patterns || [];
            
            // Add new patterns
            for (const pattern of patterns) {
              learnedPatterns.push({
                pattern_type,
                embedding: pattern.embedding || pattern.features || [],
                success_metrics: pattern.metrics || {},
                metadata: pattern.metadata || {},
                success_rate: pattern.success_rate || 0.8,
                sample_count: 1,
                created_at: new Date().toISOString()
              });
            }
            
            // Update video metadata
            const { data: updated, error: updateError } = await supabase
              .from('training_videos')
              .update({ 
                video_metadata: { 
                  ...currentMetadata, 
                  learned_patterns: learnedPatterns 
                }
              })
              .eq('id', video_id)
              .select();
            
            if (updateError) throw updateError;
            
            sendResponse(id, { 
              content: [{ 
                type: 'text', 
                text: JSON.stringify({
                  video_id,
                  patterns_stored: patterns.length,
                  stored_in: 'training_videos.video_metadata.learned_patterns'
                }) 
              }] 
            });
            break;
          }

          case 'upload_training_video': {
            const videoData = {
              ...args,
              created_at: new Date().toISOString()
            };
            
            if (!videoData.video_url) {
              throw new Error('video_url is required for upload_training_video');
            }
            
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
        break;

      default:
        throw new Error(`Unknown method: ${method}`);
    }
  } catch (error) {
    // Always send a properly formatted error response
    if (id !== null && id !== undefined) {
      sendError(id, -32603, error.message);
    } else {
      // If no ID, we can't send a proper error response
      process.stderr.write(`Error processing request: ${error.message}\n`);
    }
  }
});

// Log to stderr only
process.stderr.write('Auriel MCP Server (Ultimate Fix) started successfully\n');
process.stderr.write(`Connected to Supabase: ${process.env.SUPABASE_URL}\n`);
process.stderr.write('Note: Using metadata storage for analysis_results and learned_patterns\n');

// Keep the process alive
process.stdin.resume();

// Handle process termination gracefully
process.on('SIGINT', () => {
  process.stderr.write('\nShutting down MCP server...\n');
  process.exit(0);
});

process.on('SIGTERM', () => {
  process.stderr.write('\nShutting down MCP server...\n');
  process.exit(0);
});