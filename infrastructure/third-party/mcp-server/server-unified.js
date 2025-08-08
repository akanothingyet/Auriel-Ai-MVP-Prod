#!/usr/bin/env node
/**
 * Auriel AI Unified MCP Server
 * Combines PostgreSQL, Supabase, and AI tools for all integrations
 */

import { createClient } from '@supabase/supabase-js';
import pg from 'pg';
import * as readline from 'readline';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { readFileSync } from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Load environment variables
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
  process.stderr.write(`Warning: Could not load .env file: ${err.message}\n`);
}

// Initialize Supabase client
const supabase = process.env.SUPABASE_URL && process.env.SUPABASE_SERVICE_ROLE_KEY
  ? createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY)
  : null;

// Initialize PostgreSQL client
let pgClient = null;
let pgConnected = false;

const pgConfig = {
  host: process.env.POSTGRES_HOST || 'localhost',
  port: parseInt(process.env.POSTGRES_PORT) || 5432,
  database: process.env.POSTGRES_DB || 'auriel_ai_db',
  user: process.env.POSTGRES_USER || 'hudsonmolthan',
  password: process.env.POSTGRES_PASSWORD || ''
};

// Connect to PostgreSQL
async function initPostgres() {
  try {
    pgClient = new pg.Client(pgConfig);
    await pgClient.connect();
    pgConnected = true;
    process.stderr.write('✅ PostgreSQL connected\n');
  } catch (err) {
    process.stderr.write(`⚠️  PostgreSQL connection failed: ${err.message}\n`);
  }
}

// All available tools
const UNIFIED_TOOLS = [
  // System tools
  {
    name: 'get_system_status',
    description: 'Get comprehensive system status including database connections',
    inputSchema: { type: 'object', properties: {} }
  },
  // Supabase tools
  {
    name: 'upload_video_record',
    description: 'Create a new video record in Supabase',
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
    description: 'Get training videos from Supabase',
    inputSchema: {
      type: 'object',
      properties: {
        user_id: { type: 'string' },
        limit: { type: 'number' }
      }
    }
  },
  {
    name: 'save_analysis_results',
    description: 'Save AI analysis results to Supabase',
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
    description: 'Update video processing status in Supabase',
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
  // PostgreSQL tools
  {
    name: 'execute_sql',
    description: 'Execute a SQL query on PostgreSQL (SELECT only for safety)',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'SQL query to execute' },
        params: { type: 'array', items: { type: 'string' }, description: 'Query parameters' }
      },
      required: ['query']
    }
  },
  {
    name: 'list_tables',
    description: 'List all tables in the PostgreSQL database',
    inputSchema: { type: 'object', properties: {} }
  },
  // AI Integration tools
  {
    name: 'process_video_with_ai',
    description: 'Trigger AI processing for a video',
    inputSchema: {
      type: 'object',
      properties: {
        video_id: { type: 'string' },
        processing_types: { 
          type: 'array', 
          items: { type: 'string' },
          description: 'Types: scene_detection, object_tracking, face_emotion, audio_analysis'
        }
      },
      required: ['video_id', 'processing_types']
    }
  }
];

// Initialize connections
await initPostgres();

// Create readline interface
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
  terminal: false
});

// Send JSON-RPC response
function sendResponse(id, result) {
  console.log(JSON.stringify({ jsonrpc: '2.0', result, id }));
}

// Send JSON-RPC error
function sendError(id, code, message) {
  console.log(JSON.stringify({
    jsonrpc: '2.0',
    error: { code, message },
    id
  }));
}

// Tool handlers
const toolHandlers = {
  async get_system_status() {
    return {
      server: 'unified-mcp',
      version: '3.0.0',
      connections: {
        supabase: supabase ? 'connected' : 'not configured',
        postgresql: pgConnected ? 'connected' : 'disconnected'
      },
      tools_available: UNIFIED_TOOLS.length,
      integrations: ['claude-desktop', 'claude-code', 'cursor', 'docker'],
      uptime_seconds: Math.floor(process.uptime())
    };
  },

  async upload_video_record(args) {
    if (!supabase) throw new Error('Supabase not configured');
    const { data, error } = await supabase
      .from('videos')
      .insert(args)
      .select()
      .single();
    if (error) throw error;
    return data;
  },

  async get_training_videos(args) {
    if (!supabase) throw new Error('Supabase not configured');
    const { user_id, limit = 10 } = args;
    let query = supabase
      .from('training_videos')
      .select('*')
      .order('engagement_rate', { ascending: false })
      .limit(limit);
    if (user_id) query = query.eq('user_id', user_id);
    const { data, error } = await query;
    if (error) throw error;
    return data || [];
  },

  async save_analysis_results(args) {
    if (!supabase) throw new Error('Supabase not configured');
    const { data, error } = await supabase
      .from('analysis_results')
      .insert(args)
      .select();
    if (error) throw error;
    return data;
  },

  async update_video_status(args) {
    if (!supabase) throw new Error('Supabase not configured');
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
    return data;
  },

  async execute_sql(args) {
    if (!pgConnected) throw new Error('PostgreSQL not connected');
    const { query, params = [] } = args;
    // Safety check - only allow SELECT queries
    if (!query.trim().toUpperCase().startsWith('SELECT')) {
      throw new Error('Only SELECT queries are allowed');
    }
    const result = await pgClient.query(query, params);
    return {
      rows: result.rows,
      rowCount: result.rowCount
    };
  },

  async list_tables() {
    if (!pgConnected) throw new Error('PostgreSQL not connected');
    const result = await pgClient.query(`
      SELECT table_name 
      FROM information_schema.tables 
      WHERE table_schema = 'public' 
      ORDER BY table_name
    `);
    return result.rows.map(row => row.table_name);
  },

  async process_video_with_ai(args) {
    const { video_id, processing_types } = args;
    // This would trigger actual AI processing in production
    return {
      video_id,
      processing_types,
      status: 'queued',
      message: 'Video queued for AI processing',
      estimated_time_seconds: processing_types.length * 30
    };
  }
};

// Handle incoming requests
rl.on('line', async (line) => {
  let request, id = null;
  
  try {
    request = JSON.parse(line);
    id = request.id;
    const { method, params } = request;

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
            name: 'auriel-ai-unified-mcp',
            version: '3.0.0',
            description: 'Unified MCP server for Auriel AI with full integration support'
          }
        });
        break;

      case 'tools/list':
        sendResponse(id, { tools: UNIFIED_TOOLS });
        break;

      case 'resources/list':
        sendResponse(id, { resources: [] });
        break;

      case 'prompts/list':
        sendResponse(id, { prompts: [] });
        break;

      case 'tools/call':
        const { name, arguments: args } = params;
        const handler = toolHandlers[name];
        
        if (!handler) {
          throw new Error(`Unknown tool: ${name}`);
        }

        const result = await handler(args || {});
        sendResponse(id, { 
          content: [{ 
            type: 'text', 
            text: JSON.stringify(result, null, 2) 
          }] 
        });
        break;

      case 'notifications/initialized':
        // This is a notification, no response needed
        process.stderr.write('✅ Client initialized\n');
        break;

      default:
        throw new Error(`Unknown method: ${method}`);
    }
  } catch (error) {
    if (id !== null) {
      sendError(id, -32603, error.message);
    }
  }
});

// Log startup info
process.stderr.write('🚀 Auriel AI Unified MCP Server started\n');
process.stderr.write(`📊 Supabase: ${supabase ? '✅' : '❌'}\n`);
process.stderr.write(`🗄️  PostgreSQL: ${pgConnected ? '✅' : '❌'}\n`);
process.stderr.write(`🔧 Tools available: ${UNIFIED_TOOLS.length}\n`);
process.stderr.write('✨ Ready for connections from all integrations\n');

// Handle shutdown
process.on('SIGINT', async () => {
  process.stderr.write('\nShutting down...\n');
  if (pgClient) await pgClient.end();
  process.exit(0);
});