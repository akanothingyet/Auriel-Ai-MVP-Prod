/**
 * WebSocket Bridge Endpoint for Directus
 * Provides real-time communication between Auriel AI backend and Directus frontend
 */

export default {
  id: 'auriel-websocket',
  handler: (router, { services, database, env }) => {
    const { ItemsService } = services;
    
    // Store active WebSocket connections
    const connections = new Map();
    
    // Health check endpoint
    router.get('/health', (req, res) => {
      res.json({ 
        status: 'ok', 
        connections: connections.size,
        timestamp: new Date().toISOString()
      });
    });
    
    // SSE (Server-Sent Events) endpoint for real-time updates
    // This is a simpler alternative to WebSockets that works well with Directus
    router.get('/stream', async (req, res) => {
      // Set headers for SSE
      res.writeHead(200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'Access-Control-Allow-Origin': '*'
      });
      
      const connectionId = `conn_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      const userContext = req.accountability;
      
      // Send initial connection message
      res.write(`data: ${JSON.stringify({ 
        type: 'connection',
        connectionId,
        message: 'Connected to Auriel AI real-time stream'
      })}\n\n`);
      
      // Store connection
      connections.set(connectionId, {
        response: res,
        user: userContext?.user,
        timestamp: new Date()
      });
      
      // Set up database listeners for real-time updates
      const listeners = setupDatabaseListeners(connectionId, res, database);
      
      // Handle client disconnect
      req.on('close', () => {
        connections.delete(connectionId);
        cleanupListeners(listeners, database);
      });
      
      // Keep connection alive
      const keepAlive = setInterval(() => {
        res.write(':ping\n\n');
      }, 30000);
      
      req.on('close', () => {
        clearInterval(keepAlive);
      });
    });
    
    // Endpoint to trigger updates (for testing)
    router.post('/notify', async (req, res) => {
      const { type, data } = req.body;
      
      // Broadcast to all connected clients
      broadcastUpdate(connections, {
        type: type || 'update',
        data: data || {},
        timestamp: new Date().toISOString()
      });
      
      res.json({ 
        success: true, 
        notified: connections.size 
      });
    });
    
    // Get current processing stats
    router.get('/stats', async (req, res) => {
      try {
        const jobsService = new ItemsService('processing_jobs', {
          schema: req.schema,
          accountability: req.accountability
        });
        
        // Get processing stats
        const [activeJobs, queuedJobs, completedToday] = await Promise.all([
          jobsService.readByQuery({
            filter: { status: { _eq: 'processing' } },
            aggregate: { count: ['id'] }
          }),
          jobsService.readByQuery({
            filter: { status: { _eq: 'queued' } },
            aggregate: { count: ['id'] }
          }),
          jobsService.readByQuery({
            filter: {
              status: { _eq: 'completed' },
              completed_at: { _gte: '$NOW(-1 day)' }
            },
            aggregate: { count: ['id'] }
          })
        ]);
        
        res.json({
          active: activeJobs.data?.[0]?.count?.id || 0,
          queued: queuedJobs.data?.[0]?.count?.id || 0,
          completedToday: completedToday.data?.[0]?.count?.id || 0,
          timestamp: new Date().toISOString()
        });
      } catch (error) {
        res.status(500).json({ error: error.message });
      }
    });
    
    // Function to set up database listeners
    function setupDatabaseListeners(connectionId, res, db) {
      const listeners = [];
      
      // Listen for processing job updates
      const jobUpdateQuery = `
        LISTEN processing_jobs_updates;
      `;
      
      // Note: This is a simplified example. In production, you'd need
      // to properly implement PostgreSQL LISTEN/NOTIFY or use a message queue
      
      return listeners;
    }
    
    // Clean up listeners
    function cleanupListeners(listeners, db) {
      // Clean up any database listeners
      listeners.forEach(listener => {
        // Remove listener
      });
    }
    
    // Broadcast update to all connections
    function broadcastUpdate(connections, update) {
      connections.forEach((connection, id) => {
        try {
          connection.response.write(`data: ${JSON.stringify(update)}\n\n`);
        } catch (error) {
          // Remove dead connections
          connections.delete(id);
        }
      });
    }
    
    // Simulate real-time updates for demo purposes
    if (env.NODE_ENV === 'development') {
      setInterval(() => {
        if (connections.size > 0) {
          const updates = [
            {
              type: 'job_update',
              data: {
                jobId: `job_${Math.random().toString(36).substr(2, 9)}`,
                status: 'processing',
                progress: Math.floor(Math.random() * 100)
              }
            },
            {
              type: 'system_metric',
              data: {
                cpu: Math.floor(Math.random() * 30 + 40),
                memory: Math.floor(Math.random() * 20 + 60),
                gpu: Math.floor(Math.random() * 40 + 30)
              }
            },
            {
              type: 'activity',
              data: {
                message: 'New video uploaded for processing',
                level: 'info'
              }
            }
          ];
          
          const update = updates[Math.floor(Math.random() * updates.length)];
          update.timestamp = new Date().toISOString();
          
          broadcastUpdate(connections, update);
        }
      }, 5000);
    }
  }
};