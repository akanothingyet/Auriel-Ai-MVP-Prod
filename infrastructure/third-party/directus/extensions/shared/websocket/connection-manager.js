/**
 * Shared WebSocket Connection Manager for Directus Extensions
 * Provides centralized WebSocket connection management across multiple extensions
 * 
 * Features:
 * - Shared connection pooling
 * - Connection lifecycle management  
 * - Error handling and recovery
 * - Performance monitoring
 * - Extension-specific namespacing
 */

class DirectusWebSocketConnectionManager {
  constructor() {
    // Connection pool
    this.connections = new Map();
    this.defaultConnection = null;
    
    // Global configuration
    this.config = {
      baseUrl: this.getBaseWebSocketUrl(),
      defaultTimeout: 10000,
      maxReconnectAttempts: 5,
      reconnectInterval: 3000,
      heartbeatInterval: 30000
    };
    
    // Global state tracking
    this.globalState = {
      totalConnections: 0,
      activeConnections: 0,
      totalMessages: 0,
      errors: 0,
      startTime: new Date()
    };
    
    // Event bus for cross-extension communication
    this.eventBus = new EventTarget();
    
    // Cleanup handling
    this.cleanupHandlers = new Set();
    this.setupCleanup();
  }
  
  /**
   * Get base WebSocket URL from current location
   */
  getBaseWebSocketUrl() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/websocket`;
  }
  
  /**
   * Create or get existing WebSocket connection
   */
  async getConnection(endpoint, options = {}) {
    const connectionKey = `${endpoint}:${JSON.stringify(options)}`;
    
    if (this.connections.has(connectionKey)) {
      const connection = this.connections.get(connectionKey);
      if (connection.isConnected()) {
        return connection;
      } else {
        // Remove stale connection
        this.connections.delete(connectionKey);
      }
    }
    
    // Create new connection
    const connection = new DirectusWebSocketConnection(
      `${this.config.baseUrl}/${endpoint}`,
      {
        ...this.config,
        ...options,
        connectionKey
      }
    );
    
    // Setup connection event forwarding
    this.setupConnectionEventForwarding(connection, connectionKey);
    
    // Store connection
    this.connections.set(connectionKey, connection);
    
    // Connect
    await connection.connect();
    
    this.globalState.totalConnections++;
    this.globalState.activeConnections++;
    
    return connection;
  }
  
  /**
   * Get default connection for simple use cases
   */
  async getDefaultConnection() {
    if (!this.defaultConnection || !this.defaultConnection.isConnected()) {
      this.defaultConnection = await this.getConnection('default');
    }
    return this.defaultConnection;
  }
  
  /**
   * Setup connection event forwarding to global event bus
   */
  setupConnectionEventForwarding(connection, connectionKey) {
    const forwardEvent = (eventType) => {
      connection.addEventListener(eventType, (event) => {
        this.eventBus.dispatchEvent(new CustomEvent(`connection:${eventType}`, {
          detail: {
            connectionKey,
            connection,
            ...event.detail
          }
        }));
      });
    };
    
    forwardEvent('connected');
    forwardEvent('disconnected');
    forwardEvent('error');
    forwardEvent('message');
    forwardEvent('reconnecting');
  }
  
  /**
   * Close specific connection
   */
  closeConnection(endpoint, options = {}) {
    const connectionKey = `${endpoint}:${JSON.stringify(options)}`;
    
    if (this.connections.has(connectionKey)) {
      const connection = this.connections.get(connectionKey);
      connection.disconnect();
      this.connections.delete(connectionKey);
      this.globalState.activeConnections--;
    }
  }
  
  /**
   * Close all connections
   */
  closeAllConnections() {
    for (const [key, connection] of this.connections) {
      connection.disconnect();
    }
    this.connections.clear();
    this.globalState.activeConnections = 0;
    this.defaultConnection = null;
  }
  
  /**
   * Get global connection statistics
   */
  getGlobalStats() {
    return {
      ...this.globalState,
      uptime: Date.now() - this.globalState.startTime.getTime(),
      connectionKeys: Array.from(this.connections.keys()),
      activeConnectionDetails: Array.from(this.connections.values()).map(conn => ({
        endpoint: conn.endpoint,
        state: conn.getState(),
        stats: conn.getStats()
      }))
    };
  }
  
  /**
   * Add global event listener
   */
  addEventListener(eventType, handler) {
    this.eventBus.addEventListener(eventType, handler);
  }
  
  /**
   * Remove global event listener
   */
  removeEventListener(eventType, handler) {
    this.eventBus.removeEventListener(eventType, handler);
  }
  
  /**
   * Setup cleanup handlers for page unload
   */
  setupCleanup() {
    const cleanup = () => {
      this.closeAllConnections();
      for (const handler of this.cleanupHandlers) {
        try {
          handler();
        } catch (error) {
          console.error('Error in cleanup handler:', error);
        }
      }
    };
    
    window.addEventListener('beforeunload', cleanup);
    window.addEventListener('unload', cleanup);
    
    // Handle visibility change (tab switching)
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        // Optionally pause connections when tab is hidden
        this.eventBus.dispatchEvent(new CustomEvent('visibility:hidden'));
      } else {
        // Resume connections when tab becomes visible
        this.eventBus.dispatchEvent(new CustomEvent('visibility:visible'));
      }
    });
  }
  
  /**
   * Register cleanup handler
   */
  addCleanupHandler(handler) {
    this.cleanupHandlers.add(handler);
  }
  
  /**
   * Remove cleanup handler
   */
  removeCleanupHandler(handler) {
    this.cleanupHandlers.delete(handler);
  }
}

/**
 * Individual WebSocket connection wrapper
 */
class DirectusWebSocketConnection extends EventTarget {
  constructor(url, options = {}) {
    super();
    
    this.url = url;
    this.options = {
      timeout: 10000,
      maxReconnectAttempts: 5,
      reconnectInterval: 3000,
      heartbeatInterval: 30000,
      ...options
    };
    
    // Connection state
    this.websocket = null;
    this.state = 'disconnected';
    this.connectionId = null;
    this.reconnectAttempts = 0;
    
    // Timers
    this.reconnectTimer = null;
    this.heartbeatTimer = null;
    this.timeoutTimer = null;
    
    // Message handling
    this.messageQueue = [];
    this.subscriptions = new Map();
    
    // Statistics
    this.stats = {
      connectionAttempts: 0,
      messagesReceived: 0,
      messagesSent: 0,
      bytesReceived: 0,
      bytesSent: 0,
      reconnections: 0,
      errors: 0,
      connectedAt: null,
      lastMessageAt: null
    };
  }
  
  /**
   * Connect to WebSocket
   */
  async connect() {
    if (this.state === 'connected' || this.state === 'connecting') {
      return Promise.resolve();
    }
    
    return new Promise((resolve, reject) => {
      this.state = 'connecting';
      this.stats.connectionAttempts++;
      
      try {
        console.log(`[WebSocket] Connecting to ${this.url}...`);
        
        this.websocket = new WebSocket(this.url);
        
        // Setup event handlers
        this.websocket.onopen = (event) => {
          this.handleOpen(event);
          resolve();
        };
        
        this.websocket.onmessage = (event) => this.handleMessage(event);
        this.websocket.onclose = (event) => this.handleClose(event);
        this.websocket.onerror = (event) => this.handleError(event);
        
        // Set connection timeout
        this.timeoutTimer = setTimeout(() => {
          if (this.state === 'connecting') {
            this.websocket.close();
            reject(new Error('Connection timeout'));
          }
        }, this.options.timeout);
        
      } catch (error) {
        this.state = 'disconnected';
        this.stats.errors++;
        reject(error);
      }
    });
  }
  
  /**
   * Disconnect from WebSocket
   */
  disconnect() {
    console.log(`[WebSocket] Disconnecting from ${this.url}`);
    
    this.clearTimers();
    this.state = 'disconnected';
    
    if (this.websocket) {
      this.websocket.onclose = null; // Prevent reconnection
      this.websocket.close(1000, 'Client disconnect');
      this.websocket = null;
    }
    
    this.dispatchEvent(new CustomEvent('disconnected', {
      detail: { reason: 'client_disconnect' }
    }));
  }
  
  /**
   * Handle WebSocket open
   */
  handleOpen(event) {
    console.log(`[WebSocket] Connected to ${this.url}`);
    
    this.clearTimers();
    this.state = 'connected';
    this.reconnectAttempts = 0;
    this.stats.connectedAt = new Date();
    
    // Start heartbeat
    this.startHeartbeat();
    
    // Process queued messages
    this.processMessageQueue();
    
    // Reestablish subscriptions
    this.reestablishSubscriptions();
    
    this.dispatchEvent(new CustomEvent('connected', {
      detail: { url: this.url }
    }));
  }
  
  /**
   * Handle WebSocket message
   */
  handleMessage(event) {
    try {
      this.stats.messagesReceived++;
      this.stats.bytesReceived += event.data.length;
      this.stats.lastMessageAt = new Date();
      
      const message = JSON.parse(event.data);
      
      // Handle system messages
      if (message.type === 'connection_status' && message.payload.connection_id) {
        this.connectionId = message.payload.connection_id;
      }
      
      this.dispatchEvent(new CustomEvent('message', {
        detail: { message, raw: event.data }
      }));
      
    } catch (error) {
      console.error(`[WebSocket] Failed to parse message:`, error);
      this.stats.errors++;
    }
  }
  
  /**
   * Handle WebSocket close
   */
  handleClose(event) {
    console.log(`[WebSocket] Connection closed (${event.code}: ${event.reason})`);
    
    this.clearTimers();
    this.state = 'disconnected';
    this.connectionId = null;
    
    this.dispatchEvent(new CustomEvent('disconnected', {
      detail: { 
        code: event.code, 
        reason: event.reason,
        wasClean: event.wasClean
      }
    }));
    
    // Attempt reconnection if not explicitly closed
    if (event.code !== 1000 && this.reconnectAttempts < this.options.maxReconnectAttempts) {
      this.scheduleReconnection();
    }
  }
  
  /**
   * Handle WebSocket error
   */
  handleError(event) {
    console.error(`[WebSocket] Error on ${this.url}:`, event);
    this.stats.errors++;
    
    this.dispatchEvent(new CustomEvent('error', {
      detail: { error: event, url: this.url }
    }));
  }
  
  /**
   * Schedule reconnection
   */
  scheduleReconnection() {
    this.reconnectAttempts++;
    const delay = this.options.reconnectInterval * Math.pow(2, this.reconnectAttempts - 1);
    
    console.log(`[WebSocket] Scheduling reconnection attempt ${this.reconnectAttempts} in ${delay}ms`);
    
    this.state = 'reconnecting';
    this.dispatchEvent(new CustomEvent('reconnecting', {
      detail: { attempt: this.reconnectAttempts, delay }
    }));
    
    this.reconnectTimer = setTimeout(() => {
      this.stats.reconnections++;
      this.connect().catch(error => {
        console.error(`[WebSocket] Reconnection failed:`, error);
        if (this.reconnectAttempts < this.options.maxReconnectAttempts) {
          this.scheduleReconnection();
        }
      });
    }, delay);
  }
  
  /**
   * Start heartbeat monitoring
   */
  startHeartbeat() {
    this.heartbeatTimer = setInterval(() => {
      if (this.state === 'connected') {
        this.send({ action: 'ping', timestamp: new Date().toISOString() });
      }
    }, this.options.heartbeatInterval);
  }
  
  /**
   * Clear all timers
   */
  clearTimers() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
    
    if (this.timeoutTimer) {
      clearTimeout(this.timeoutTimer);
      this.timeoutTimer = null;
    }
  }
  
  /**
   * Send message
   */
  send(message) {
    if (this.state === 'connected' && this.websocket) {
      try {
        const data = JSON.stringify(message);
        this.websocket.send(data);
        this.stats.messagesSent++;
        this.stats.bytesSent += data.length;
        return true;
      } catch (error) {
        console.error(`[WebSocket] Failed to send message:`, error);
        this.stats.errors++;
        return false;
      }
    } else {
      // Queue message for later
      this.messageQueue.push(message);
      return false;
    }
  }
  
  /**
   * Process queued messages
   */
  processMessageQueue() {
    while (this.messageQueue.length > 0) {
      const message = this.messageQueue.shift();
      this.send(message);
    }
  }
  
  /**
   * Subscribe to event type
   */
  subscribe(eventType, handler) {
    if (!this.subscriptions.has(eventType)) {
      this.subscriptions.set(eventType, new Set());
      
      // Send subscription to server
      this.send({
        action: 'subscribe',
        type: eventType
      });
    }
    
    this.subscriptions.get(eventType).add(handler);
    
    // Also listen to local events
    this.addEventListener('message', (event) => {
      if (event.detail.message.type === eventType) {
        handler(event.detail.message.payload);
      }
    });
  }
  
  /**
   * Unsubscribe from event type
   */
  unsubscribe(eventType, handler) {
    if (this.subscriptions.has(eventType)) {
      this.subscriptions.get(eventType).delete(handler);
      
      if (this.subscriptions.get(eventType).size === 0) {
        this.subscriptions.delete(eventType);
        
        // Send unsubscribe to server
        this.send({
          action: 'unsubscribe',
          type: eventType
        });
      }
    }
    
    this.removeEventListener('message', handler);
  }
  
  /**
   * Reestablish subscriptions after reconnection
   */
  reestablishSubscriptions() {
    for (const eventType of this.subscriptions.keys()) {
      this.send({
        action: 'subscribe',
        type: eventType
      });
    }
  }
  
  /**
   * Check if connected
   */
  isConnected() {
    return this.state === 'connected';
  }
  
  /**
   * Get connection state
   */
  getState() {
    return {
      state: this.state,
      connectionId: this.connectionId,
      reconnectAttempts: this.reconnectAttempts,
      queuedMessages: this.messageQueue.length,
      subscriptions: Array.from(this.subscriptions.keys())
    };
  }
  
  /**
   * Get connection statistics
   */
  getStats() {
    return {
      ...this.stats,
      uptime: this.stats.connectedAt ? Date.now() - this.stats.connectedAt.getTime() : 0
    };
  }
}

// Global singleton instance
let connectionManagerInstance = null;

/**
 * Get global connection manager instance
 */
export function getConnectionManager() {
  if (!connectionManagerInstance) {
    connectionManagerInstance = new DirectusWebSocketConnectionManager();
  }
  return connectionManagerInstance;
}

/**
 * Destroy global connection manager
 */
export function destroyConnectionManager() {
  if (connectionManagerInstance) {
    connectionManagerInstance.closeAllConnections();
    connectionManagerInstance = null;
  }
}

/**
 * Convenient function to get a connection
 */
export async function getWebSocketConnection(endpoint, options = {}) {
  const manager = getConnectionManager();
  return await manager.getConnection(endpoint, options);
}

export default DirectusWebSocketConnectionManager;