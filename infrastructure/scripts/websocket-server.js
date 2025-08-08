/**
 * WebSocket Server for Real-time Updates
 * =====================================
 * 
 * Provides real-time communication for:
 * - Upload progress tracking
 * - AI processing status updates
 * - Collaboration events
 */

import { WebSocketServer } from 'ws';
import http from 'http';

// Create HTTP server
const server = http.createServer();

// Create WebSocket server
const wss = new WebSocketServer({ 
  server,
  path: '/upload-progress'
});

// Store active connections by user/session
const connections = new Map();

// Handle new WebSocket connections
wss.on('connection', (ws, req) => {
  console.log('New WebSocket connection established');
  
  // Generate connection ID
  const connectionId = Math.random().toString(36).substr(2, 9);
  connections.set(connectionId, ws);
  
  // Send welcome message
  ws.send(JSON.stringify({
    type: 'connection',
    connectionId,
    message: 'Connected to Auriel AI real-time updates'
  }));
  
  // Handle messages from client
  ws.on('message', (message) => {
    try {
      const data = JSON.parse(message);
      console.log('Received:', data);
      
      // Handle different message types
      switch (data.type) {
        case 'subscribe':
          // Subscribe to specific events
          ws.subscriptions = ws.subscriptions || new Set();
          ws.subscriptions.add(data.channel);
          break;
          
        case 'unsubscribe':
          // Unsubscribe from events
          ws.subscriptions?.delete(data.channel);
          break;
          
        default:
          console.log('Unknown message type:', data.type);
      }
    } catch (error) {
      console.error('Failed to parse message:', error);
    }
  });
  
  // Handle connection close
  ws.on('close', () => {
    console.log('WebSocket connection closed');
    connections.delete(connectionId);
  });
  
  // Handle errors
  ws.on('error', (error) => {
    console.error('WebSocket error:', error);
    connections.delete(connectionId);
  });
  
  // Keep connection alive with ping/pong
  ws.isAlive = true;
  ws.on('pong', () => {
    ws.isAlive = true;
  });
});

// Heartbeat to keep connections alive
const heartbeat = setInterval(() => {
  wss.clients.forEach((ws) => {
    if (ws.isAlive === false) {
      return ws.terminate();
    }
    
    ws.isAlive = false;
    ws.ping();
  });
}, 30000);

// Cleanup on server close
wss.on('close', () => {
  clearInterval(heartbeat);
});

// Broadcast function for sending updates
function broadcast(type, data, filter) {
  const message = JSON.stringify({ type, ...data });
  
  wss.clients.forEach((client) => {
    if (client.readyState === 1) { // OPEN state
      // Apply filter if provided
      if (!filter || filter(client)) {
        client.send(message);
      }
    }
  });
}

// Example API endpoints for triggering updates
server.on('request', (req, res) => {
  // Enable CORS
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }
  
  // Parse URL
  const url = new URL(req.url, `http://${req.headers.host}`);
  
  // Handle different endpoints
  if (url.pathname === '/api/progress' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', () => {
      try {
        const data = JSON.parse(body);
        
        // Broadcast upload progress
        broadcast('upload_progress', {
          uploadId: data.uploadId,
          progress: data.progress,
          status: data.status,
          speed: data.speed,
          eta: data.eta
        });
        
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ success: true }));
      } catch (error) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Invalid request' }));
      }
    });
  }
  
  else if (url.pathname === '/api/ai-update' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', () => {
      try {
        const data = JSON.parse(body);
        
        // Broadcast AI analysis update
        broadcast('ai_analysis', {
          uploadId: data.uploadId,
          analysis: data.analysis,
          progress: data.progress,
          stage: data.stage
        });
        
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ success: true }));
      } catch (error) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Invalid request' }));
      }
    });
  }
  
  else if (url.pathname === '/api/processing-update' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', () => {
      try {
        const data = JSON.parse(body);
        
        // Broadcast processing update
        broadcast('processing_update', {
          jobId: data.jobId,
          videoId: data.videoId,
          status: data.status,
          progress: data.progress,
          stage: data.stage,
          results: data.results
        });
        
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ success: true }));
      } catch (error) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Invalid request' }));
      }
    });
  }
  
  else {
    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Not found' }));
  }
});

// Start server
const PORT = process.env.WS_PORT || 3004;
server.listen(PORT, () => {
  console.log(`WebSocket server running on port ${PORT}`);
  console.log(`WebSocket endpoint: ws://localhost:${PORT}/upload-progress`);
  console.log(`HTTP endpoints:`);
  console.log(`  POST http://localhost:${PORT}/api/progress`);
  console.log(`  POST http://localhost:${PORT}/api/ai-update`);
  console.log(`  POST http://localhost:${PORT}/api/processing-update`);
});

// Export for use in other modules
export {
  broadcast,
  wss
};