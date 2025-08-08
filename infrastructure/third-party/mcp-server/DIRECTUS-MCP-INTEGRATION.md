# Directus MCP Integration Guide

## ✅ Integration Complete

I've successfully integrated Directus into your MCP Server with the following components:

### 🎯 What's Been Added

1. **New Unified Server**: `server-unified-directus.js`
   - Combines PostgreSQL, Supabase, and Directus
   - 13 total tools available
   - Full MCP protocol support

2. **Directus Tools Available**:
   - `directus_list_collections` - List all collections in Directus
   - `directus_get_items` - Get items from a Directus collection
   - `directus_create_item` - Create new items
   - `directus_update_item` - Update existing items
   - `directus_delete_item` - Delete items

3. **Configuration Updates**:
   - Environment variables added to `.env`
   - Docker Compose updated with Directus support
   - Claude Desktop configuration includes 3 server options

### 📋 Current Status

- ✅ Directus SDK installed
- ✅ MCP server created with Directus tools
- ✅ Docker configuration updated
- ✅ Claude Desktop configuration updated
- ⚠️ Authentication needs valid token

### 🔧 Configuration

The following has been added to your `.env` file:
```env
# Directus Configuration
DIRECTUS_URL=http://localhost:8055
DIRECTUS_TOKEN=I3rKCNELBJGM-BKWLLmnh4IRE9XHqGMH
```

### 🚀 Available MCP Servers

1. **auriel-ai-local** - Basic unified server (no Directus)
2. **auriel-ai-directus** - Local server with Directus integration
3. **auriel-ai-docker** - Docker container with full integration

### ⚠️ Authentication Setup Required

The provided Directus token appears to be invalid. To complete the integration:

1. **Generate a new static token in Directus**:
   ```bash
   # Access Directus admin panel
   http://localhost:8055/admin
   
   # Navigate to Settings → Access Tokens
   # Create a new static token with appropriate permissions
   ```

2. **Update the token in `.env`**:
   ```env
   DIRECTUS_TOKEN=your-new-token-here
   ```

3. **Test the connection**:
   ```bash
   # Test direct API access
   curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8055/users/me
   
   # Test MCP integration
   node test-directus-integration.js
   ```

### 📊 Integration Architecture

```
┌─────────────────────────────────────────────────────┐
│                 MCP Clients                          │
│  (Claude Desktop, Claude Code, Cursor)               │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│          Unified MCP Server with Directus           │
│  server-unified-directus.js (13 tools)              │
└──────────────────────┬──────────────────────────────┘
                       │
        ┌──────────────┼──────────────┬───────────────┐
        ▼              ▼              ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ PostgreSQL   │ │   Supabase   │ │   Directus   │ │ AI Services  │
│  (Local DB)  │ │ (Cloud Sync) │ │    (CMS)     │ │ (Processing) │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
```

### 🔄 Next Steps

1. **Obtain a valid Directus token** from your admin panel
2. **Update the `.env` file** with the new token
3. **Restart Claude Desktop** to use the new MCP servers
4. **Test with**: "Use MCP to list Directus collections"

### 📝 Usage Examples

Once authenticated, you can use these commands in Claude:

```
"Use MCP to get system status"
"Use MCP to list all Directus collections"
"Use MCP to get items from the [collection_name] collection"
"Use MCP to create a new item in [collection_name]"
```

### 🐳 Docker Integration

The MCP server container includes Directus support:
- Environment variables automatically configured
- Network connectivity to Directus container
- Volume mounts for all server versions

### 🛠️ Troubleshooting

If Directus connection fails:
1. Verify Directus is running: `docker ps | grep directus`
2. Check token validity: `curl -H "Authorization: Bearer TOKEN" http://localhost:8055/users/me`
3. Review logs: `docker logs auriel-directus`
4. Ensure network connectivity between containers

The integration is ready to use once you provide a valid authentication token!