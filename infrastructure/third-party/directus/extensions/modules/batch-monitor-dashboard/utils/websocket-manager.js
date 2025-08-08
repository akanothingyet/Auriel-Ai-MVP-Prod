/**
 * WebSocket Manager for Batch Progress Monitoring
 * Client-side WebSocket connection management for real-time progress updates
 * 
 * Features:
 * - Automatic connection management with reconnection
 * - Subscription handling for different event types
 * - Connection recovery after network interruptions
 * - Bandwidth optimization for frequent updates
 * - Event buffering during disconnection
 */

class WebSocketManager {
  constructor(config = {}) {
    this.config = {
      url: config.url || this.getWebSocketUrl(),
      reconnectInterval: config.reconnectInterval || 3000,
      maxReconnectAttempts: config.maxReconnectAttempts || 5,
      heartbeatInterval: config.heartbeatInterval || 30000,
      messageTimeout: config.messageTimeout || 10000,
      ...config
    };
    
    // Connection state
    this.websocket = null;
    this.connectionState = 'disconnected';
    this.connectionId = null;
    this.reconnectAttempts = 0;
    this.lastHeartbeat = null;
    
    // Subscription management
    this.subscriptions = new Map();
    this.eventHandlers = new Map();
    this.messageQueue = [];
    
    // Timers
    this.reconnectTimer = null;
    this.heartbeatTimer = null;
    
    // Statistics
    this.stats = {
      totalConnections: 0,
      messagesReceived: 0,
      messagesSent: 0,
      reconnections: 0,
      lastConnected: null,
      lastDisconnected: null
    };
    
    // Bind methods
    this.connect = this.connect.bind(this);
    this.disconnect = this.disconnect.bind(this);
    this.onOpen = this.onOpen.bind(this);
    this.onMessage = this.onMessage.bind(this);
    this.onClose = this.onClose.bind(this);
    this.onError = this.onError.bind(this);
  }
  
  /**
   * Get WebSocket URL based on current page location
   */
  getWebSocketUrl() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/websocket/batch-progress`;
  }
  
  /**
   * Initialize WebSocket connection
   */
  async connect() {
    if (this.connectionState === 'connecting' || this.connectionState === 'connected') {
      return Promise.resolve();
    }
    
    return new Promise((resolve, reject) => {
      try {
        this.connectionState = 'connecting';
        this.notifyStateChange('connecting');
        
        console.log(`[WebSocket] Connecting to ${this.config.url}...`);
        
        this.websocket = new WebSocket(this.config.url);
        this.websocket.onopen = (event) => {
          this.onOpen(event);
          resolve();
        };
        this.websocket.onmessage = this.onMessage;
        this.websocket.onclose = this.onClose;
        this.websocket.onerror = (error) => {
          this.onError(error);
          reject(error);
        };
        
        // Set connection timeout
        setTimeout(() => {
          if (this.connectionState === 'connecting') {
            this.websocket.close();
            reject(new Error('Connection timeout'));
          }
        }, this.config.messageTimeout);
        
      } catch (error) {
        console.error('[WebSocket] Connection failed:', error);
        this.connectionState = 'disconnected';
        this.notifyStateChange('disconnected', { error });
        reject(error);
      }
    });
  }
  
  /**
   * Disconnect WebSocket
   */
  disconnect() {
    console.log('[WebSocket] Disconnecting...');
    
    this.clearTimers();
    
    if (this.websocket) {
      this.websocket.onclose = null; // Prevent reconnection
      this.websocket.close(1000, 'Client disconnect');
      this.websocket = null;
    }
    
    this.connectionState = 'disconnected';
    this.connectionId = null;
    this.reconnectAttempts = 0;
    this.notifyStateChange('disconnected');
  }
  
  /**
   * Handle WebSocket open event
   */
  onOpen(event) {
    console.log('[WebSocket] Connected successfully');
    
    this.connectionState = 'connected';
    this.reconnectAttempts = 0;
    this.stats.totalConnections++;
    this.stats.lastConnected = new Date();
    
    // Start heartbeat
    this.startHeartbeat();
    
    // Process queued messages
    this.processMessageQueue();
    
    // Resubscribe to all active subscriptions
    this.resubscribeAll();
    
    this.notifyStateChange('connected');
  }
  
  /**
   * Handle WebSocket message event
   */
  onMessage(event) {
    try {
      const message = JSON.parse(event.data);
      this.stats.messagesReceived++;
      
      console.log('[WebSocket] Message received:', message.type);
      
      // Handle system messages
      if (message.type === 'connection_status') {
        this.handleConnectionStatus(message.payload);
        return;
      }
      
      if (message.type === 'pong') {
        this.lastHeartbeat = new Date();
        return;
      }
      
      // Dispatch to event handlers
      this.dispatchEvent(message.type, message.payload);
      
    } catch (error) {
      console.error('[WebSocket] Failed to parse message:', error);
    }
  }
  
  /**
   * Handle WebSocket close event
   */
  onClose(event) {
    console.log(`[WebSocket] Connection closed (code: ${event.code}, reason: ${event.reason})`);
    
    this.connectionState = 'disconnected';
    this.connectionId = null;
    this.stats.lastDisconnected = new Date();
    
    this.clearTimers();
    this.notifyStateChange('disconnected', { 
      code: event.code, 
      reason: event.reason 
    });
    
    // Attempt reconnection if not explicitly closed
    if (event.code !== 1000) {
      this.scheduleReconnection();
    }
  }
  
  /**
   * Handle WebSocket error event
   */
  onError(error) {
    console.error('[WebSocket] Error:', error);
    this.notifyStateChange('error', { error });
  }
  
  /**
   * Handle connection status message
   */
  handleConnectionStatus(payload) {
    if (payload.status === 'connected') {
      this.connectionId = payload.connection_id;
      console.log(`[WebSocket] Connection ID: ${this.connectionId}`);
    }
  }
  
  /**
   * Schedule reconnection attempt
   */
  scheduleReconnection() {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.log('[WebSocket] Max reconnection attempts reached');
      this.notifyStateChange('failed');
      return;
    }
    
    this.reconnectAttempts++;
    const delay = this.config.reconnectInterval * Math.pow(2, this.reconnectAttempts - 1);
    
    console.log(`[WebSocket] Scheduling reconnection attempt ${this.reconnectAttempts} in ${delay}ms`);
    
    this.connectionState = 'reconnecting';
    this.notifyStateChange('reconnecting', { 
      attempt: this.reconnectAttempts,
      delay: delay
    });
    
    this.reconnectTimer = setTimeout(() => {
      this.stats.reconnections++;
      this.connect().catch(error => {
        console.error('[WebSocket] Reconnection failed:', error);
        this.scheduleReconnection();
      });
    }, delay);
  }
  
  /**
   * Start heartbeat monitoring
   */
  startHeartbeat() {
    this.heartbeatTimer = setInterval(() => {
      if (this.connectionState === 'connected') {
        this.send({
          action: 'ping',
          timestamp: new Date().toISOString()
        });
        
        // Check for missed heartbeats
        if (this.lastHeartbeat) {
          const timeSinceLastHeartbeat = Date.now() - this.lastHeartbeat.getTime();
          if (timeSinceLastHeartbeat > this.config.heartbeatInterval * 2) {
            console.warn('[WebSocket] Heartbeat timeout, reconnecting...');
            this.websocket.close();
          }
        }
      }
    }, this.config.heartbeatInterval);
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
  }
  
  /**
   * Send message to server
   */
  send(message) {
    if (this.connectionState === 'connected' && this.websocket) {
      try {
        this.websocket.send(JSON.stringify(message));
        this.stats.messagesSent++;
        return true;
      } catch (error) {
        console.error('[WebSocket] Failed to send message:', error);
        return false;
      }
    } else {
      // Queue message for later sending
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
    if (!this.eventHandlers.has(eventType)) {
      this.eventHandlers.set(eventType, new Set());
    }
    
    this.eventHandlers.get(eventType).add(handler);
    
    // Send subscription message
    this.send({
      action: 'subscribe',
      type: eventType
    });
    
    console.log(`[WebSocket] Subscribed to ${eventType}`);
  }
  
  /**
   * Unsubscribe from event type
   */
  unsubscribe(eventType, handler) {
    if (this.eventHandlers.has(eventType)) {
      this.eventHandlers.get(eventType).delete(handler);
      
      if (this.eventHandlers.get(eventType).size === 0) {
        this.eventHandlers.delete(eventType);
        
        // Send unsubscribe message
        this.send({
          action: 'unsubscribe',
          type: eventType
        });
        
        console.log(`[WebSocket] Unsubscribed from ${eventType}`);
      }
    }
  }
  
  /**
   * Resubscribe to all active subscriptions
   */
  resubscribeAll() {
    for (const eventType of this.eventHandlers.keys()) {
      this.send({
        action: 'subscribe',
        type: eventType
      });
    }
  }
  
  /**
   * Dispatch event to handlers
   */
  dispatchEvent(eventType, payload) {
    if (this.eventHandlers.has(eventType)) {
      for (const handler of this.eventHandlers.get(eventType)) {
        try {
          handler(payload);
        } catch (error) {
          console.error(`[WebSocket] Error in event handler for ${eventType}:`, error);
        }
      }
    }
  }
  
  /**
   * Notify connection state change
   */
  notifyStateChange(state, data = {}) {
    this.dispatchEvent('connection_state_changed', {
      state: state,
      connectionId: this.connectionId,
      timestamp: new Date().toISOString(),
      ...data
    });
  }
  
  /**
   * Get connection statistics
   */
  getStats() {
    return {
      ...this.stats,
      connectionState: this.connectionState,
      connectionId: this.connectionId,
      reconnectAttempts: this.reconnectAttempts,
      queuedMessages: this.messageQueue.length,
      activeSubscriptions: this.eventHandlers.size
    };
  }
  
  /**
   * Check if connected
   */
  isConnected() {
    return this.connectionState === 'connected';
  }
  
  /**
   * Check if connecting
   */
  isConnecting() {
    return this.connectionState === 'connecting' || this.connectionState === 'reconnecting';
  }
}

/**
 * Singleton WebSocket Manager instance
 */
let webSocketManagerInstance = null;

export function getWebSocketManager(config = {}) {
  if (!webSocketManagerInstance) {
    webSocketManagerInstance = new WebSocketManager(config);
  }
  return webSocketManagerInstance;
}

export function destroyWebSocketManager() {
  if (webSocketManagerInstance) {
    webSocketManagerInstance.disconnect();
    webSocketManagerInstance = null;
  }
}

/**
 * Vue 3 composable for WebSocket functionality
 */
export function useWebSocket(config = {}) {
  const manager = getWebSocketManager(config);
  
  const connectionState = ref('disconnected');
  const connectionStats = ref(manager.getStats());
  
  // Update reactive state when connection changes
  manager.subscribe('connection_state_changed', (data) => {
    connectionState.value = data.state;
    connectionStats.value = manager.getStats();
  });
  
  return {
    manager,
    connectionState: readonly(connectionState),
    connectionStats: readonly(connectionStats),
    
    connect: () => manager.connect(),
    disconnect: () => manager.disconnect(),
    subscribe: (eventType, handler) => manager.subscribe(eventType, handler),
    unsubscribe: (eventType, handler) => manager.unsubscribe(eventType, handler),
    send: (message) => manager.send(message),
    isConnected: () => manager.isConnected(),
    isConnecting: () => manager.isConnecting()
  };
}

/**
 * Specialized hook for batch progress monitoring
 */
export function useBatchProgressMonitoring() {
  const { manager, connectionState, subscribe, unsubscribe } = useWebSocket();
  
  const batchUpdates = ref(new Map());
  const videoUpdates = ref(new Map());
  const systemStatus = ref(null);
  
  // Handle batch progress updates
  const handleBatchProgress = (payload) => {
    const { batchId } = payload;
    batchUpdates.value.set(batchId, {
      ...payload,
      lastUpdated: new Date()
    });
  };
  
  // Handle video progress updates
  const handleVideoProgress = (payload) => {
    const { videoId } = payload;
    videoUpdates.value.set(videoId, {
      ...payload,
      lastUpdated: new Date()
    });
  };
  
  // Handle system status updates
  const handleSystemStatus = (payload) => {
    systemStatus.value = {
      ...payload,
      lastUpdated: new Date()
    };
  };
  
  // Auto-connect and subscribe
  onMounted(async () => {
    try {
      await manager.connect();
      subscribe('batch_progress', handleBatchProgress);
      subscribe('video_progress', handleVideoProgress);
      subscribe('system_status', handleSystemStatus);
    } catch (error) {
      console.error('Failed to initialize batch progress monitoring:', error);
    }
  });
  
  // Cleanup on unmount
  onUnmounted(() => {
    unsubscribe('batch_progress', handleBatchProgress);
    unsubscribe('video_progress', handleVideoProgress);
    unsubscribe('system_status', handleSystemStatus);
  });
  
  return {
    connectionState: readonly(connectionState),
    batchUpdates: readonly(batchUpdates),
    videoUpdates: readonly(videoUpdates),
    systemStatus: readonly(systemStatus),
    
    getBatchUpdate: (batchId) => batchUpdates.value.get(batchId),
    getVideoUpdate: (videoId) => videoUpdates.value.get(videoId),
    clearBatchUpdate: (batchId) => batchUpdates.value.delete(batchId),
    clearVideoUpdate: (videoId) => videoUpdates.value.delete(videoId)
  };
}

export default WebSocketManager;