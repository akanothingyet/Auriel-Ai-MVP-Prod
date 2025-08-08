#!/usr/bin/env node

// MCP Server Redis Integration for Auriel AI
// Provides Redis caching and session management for MCP operations
// Updated: 2025-07-28

import Redis from 'ioredis';
import dotenv from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

// Get the directory of this script
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Load .env from the parent directory
dotenv.config({ path: join(__dirname, '../auriel-ai-platform/.env') });

// Redis connection configuration with proper service discovery
function getRedisConfig() {
    const isDocker = process.env.DOCKER_CONTAINER === 'true' || 
                    process.env.KUBERNETES_SERVICE_HOST !== undefined ||
                    process.env.NODE_ENV === 'production';
    
    return {
        host: isDocker ? 'redis-session-master' : 'localhost',
        port: parseInt(process.env.REDIS_PORT) || 6382,
        password: process.env.REDIS_PASSWORD || ')=fRl&_i3_FEzB$-Yz-z@^Nc',
        retryDelayOnFailover: 100,
        enableReadyCheck: false,
        maxRetriesPerRequest: 3,
        lazyConnect: true,
        keepAlive: 30000,
        connectTimeout: 10000,
        commandTimeout: 5000,
        family: 4,
        db: 1 // Use database 1 for MCP to avoid conflicts with Directus
    };
}

// Create Redis client with error handling
const redis = new Redis(getRedisConfig());

// Connection event handlers
redis.on('connect', () => {
    console.error('✅ MCP Redis connected successfully');
});

redis.on('error', (err) => {
    console.error('❌ MCP Redis connection error:', err.message);
});

redis.on('ready', () => {
    console.error('🟢 MCP Redis ready for operations');
});

redis.on('reconnecting', () => {
    console.error('🔄 MCP Redis reconnecting...');
});

redis.on('close', () => {
    console.error('🔴 MCP Redis connection closed');
});

// Graceful shutdown
process.on('SIGINT', async () => {
    console.error('🛑 MCP Redis shutting down...');
    await redis.quit();
    process.exit(0);
});

// Export Redis client
export default redis;

// Redis utility functions for MCP
export const mcpRedisUtils = {
    // Cache MCP tool results with automatic expiration
    async cacheToolResult(toolName, args, result, ttl = 300) {
        const key = `mcp:tool:${toolName}:${this.hashArgs(args)}`;
        try {
            const cached = {
                result,
                timestamp: Date.now(),
                args,
                toolName
            };
            await redis.setex(key, ttl, JSON.stringify(cached));
            console.error(`📦 Cached result for ${toolName} (TTL: ${ttl}s)`);
            return true;
        } catch (error) {
            console.error('❌ Redis cache error:', error.message);
            return false;
        }
    },

    // Get cached MCP tool result with validation
    async getCachedToolResult(toolName, args) {
        const key = `mcp:tool:${toolName}:${this.hashArgs(args)}`;
        try {
            const cached = await redis.get(key);
            if (!cached) return null;
            
            const parsed = JSON.parse(cached);
            const age = Date.now() - parsed.timestamp;
            
            console.error(`📖 Retrieved cached result for ${toolName} (age: ${Math.round(age/1000)}s)`);
            return parsed.result;
        } catch (error) {
            console.error('❌ Redis get error:', error.message);
            return null;
        }
    },

    // Store MCP session data with user context
    async setMcpSession(sessionId, data, ttl = 3600) {
        const key = `mcp:session:${sessionId}`;
        try {
            const sessionData = {
                ...data,
                lastAccess: Date.now(),
                sessionId
            };
            await redis.setex(key, ttl, JSON.stringify(sessionData));
            console.error(`💾 Stored MCP session ${sessionId} (TTL: ${ttl}s)`);
            return true;
        } catch (error) {
            console.error('❌ Redis session error:', error.message);
            return false;
        }
    },

    // Get MCP session data with access tracking
    async getMcpSession(sessionId) {
        const key = `mcp:session:${sessionId}`;
        try {
            const session = await redis.get(key);
            if (!session) return null;
            
            const parsed = JSON.parse(session);
            
            // Update last access time
            parsed.lastAccess = Date.now();
            await redis.setex(key, 3600, JSON.stringify(parsed)); // Refresh TTL
            
            console.error(`🔍 Retrieved MCP session ${sessionId}`);
            return parsed;
        } catch (error) {
            console.error('❌ Redis session get error:', error.message);
            return null;
        }
    },

    // Store MCP metrics and analytics
    async trackMcpOperation(toolName, duration, success = true) {
        const date = new Date().toISOString().split('T')[0]; // YYYY-MM-DD
        const metricsKey = `mcp:metrics:${date}:${toolName}`;
        
        try {
            const pipe = redis.pipeline();
            pipe.hincrby(metricsKey, 'count', 1);
            pipe.hincrby(metricsKey, 'total_duration', duration);
            pipe.hincrby(metricsKey, success ? 'success_count' : 'error_count', 1);
            pipe.expire(metricsKey, 86400 * 7); // Keep for 7 days
            
            await pipe.exec();
            return true;
        } catch (error) {
            console.error('❌ Redis metrics error:', error.message);
            return false;
        }
    },

    // Get MCP operation metrics
    async getMcpMetrics(toolName, days = 1) {
        try {
            const metrics = [];
            for (let i = 0; i < days; i++) {
                const date = new Date(Date.now() - i * 86400000).toISOString().split('T')[0];
                const key = `mcp:metrics:${date}:${toolName}`;
                const data = await redis.hgetall(key);
                
                if (Object.keys(data).length > 0) {
                    metrics.push({
                        date,
                        count: parseInt(data.count || 0),
                        totalDuration: parseInt(data.total_duration || 0),
                        successCount: parseInt(data.success_count || 0),
                        errorCount: parseInt(data.error_count || 0),
                        avgDuration: data.count ? Math.round(parseInt(data.total_duration) / parseInt(data.count)) : 0
                    });
                }
            }
            
            return metrics;
        } catch (error) {
            console.error('❌ Redis metrics get error:', error.message);
            return [];
        }
    },

    // Store frequently accessed data (like user preferences)
    async setMcpUserData(userId, key, value, ttl = 86400) {
        const fullKey = `mcp:user:${userId}:${key}`;
        try {
            await redis.setex(fullKey, ttl, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error('❌ Redis user data error:', error.message);
            return false;
        }
    },

    // Get user-specific data
    async getMcpUserData(userId, key) {
        const fullKey = `mcp:user:${userId}:${key}`;
        try {
            const data = await redis.get(fullKey);
            return data ? JSON.parse(data) : null;
        } catch (error) {
            console.error('❌ Redis user data get error:', error.message);
            return null;
        }
    },

    // Health check with detailed status
    async healthCheck() {
        try {
            const start = Date.now();
            const result = await redis.ping();
            const latency = Date.now() - start;
            
            if (result === 'PONG') {
                const info = await redis.info('memory');
                const memoryMatch = info.match(/used_memory_human:([^\r\n]+)/);
                const memory = memoryMatch ? memoryMatch[1] : 'unknown';
                
                return {
                    status: 'healthy',
                    latency: `${latency}ms`,
                    memory,
                    timestamp: new Date().toISOString()
                };
            }
            return { status: 'unhealthy', error: 'Invalid ping response' };
        } catch (error) {
            return { status: 'unhealthy', error: error.message };
        }
    },

    // Clear MCP cache for a specific tool or all tools
    async clearMcpCache(toolName = null) {
        try {
            const pattern = toolName ? `mcp:tool:${toolName}:*` : 'mcp:tool:*';
            const keys = await redis.keys(pattern);
            
            if (keys.length > 0) {
                await redis.del(...keys);
                console.error(`🧹 Cleared ${keys.length} cached entries for ${toolName || 'all tools'}`);
            }
            
            return keys.length;
        } catch (error) {
            console.error('❌ Redis cache clear error:', error.message);
            return 0;
        }
    },

    // Hash function for consistent key generation
    hashArgs(args) {
        const crypto = await import('crypto');
        return crypto.createHash('md5').update(JSON.stringify(args)).digest('hex');
    },

    // Get cache statistics
    async getCacheStats() {
        try {
            const keys = await redis.keys('mcp:tool:*');
            const sessions = await redis.keys('mcp:session:*');
            const userKeys = await redis.keys('mcp:user:*');
            
            return {
                cachedTools: keys.length,
                activeSessions: sessions.length,
                userDataKeys: userKeys.length,
                timestamp: new Date().toISOString()
            };
        } catch (error) {
            console.error('❌ Redis stats error:', error.message);
            return { error: error.message };
        }
    }
};

// Initialize and test connection
(async () => {
    try {
        await redis.ping();
        console.error('🎉 MCP Redis integration initialized successfully');
        
        // Store initialization timestamp
        await redis.set('mcp:initialized', new Date().toISOString(), 'EX', 86400);
    } catch (error) {
        console.error('❌ MCP Redis initialization failed:', error.message);
    }
})();