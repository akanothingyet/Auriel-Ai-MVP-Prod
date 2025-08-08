FROM node:20-alpine

# Install PostgreSQL client and other dependencies
RUN apk add --no-cache postgresql-client wget curl

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy all server files
COPY server-final.js ./
COPY server-unified.js ./
COPY server-unified-directus.js ./
COPY mcp-http-bridge.js ./
COPY docker-entrypoint.sh ./

# Create data directory
RUN mkdir -p /app/data

# Set environment to production
ENV NODE_ENV=production

# Make entrypoint executable
RUN chmod +x docker-entrypoint.sh

# Expose MCP HTTP bridge port
EXPOSE 8765

# Health check for MCP HTTP bridge
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://localhost:8765/health || exit 1

# Start the MCP HTTP bridge
CMD ["node", "mcp-http-bridge.js"]