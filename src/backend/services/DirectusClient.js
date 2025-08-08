/**
 * Directus Client Service for Auriel AI
 * Provides connection and management capabilities for Directus CMS
 */

import { Directus } from '@directus/sdk';

export class AurielDirectusClient {
  constructor(config) {
    this.config = config;
    this.client = null;
    this.authenticated = false;
  }

  async connect() {
    try {
      this.client = new Directus(this.config.url);
      
      // Authenticate with admin credentials
      const authResult = await this.client.auth.login({
        email: this.config.email,
        password: this.config.password
      });

      if (authResult?.access_token) {
        this.authenticated = true;
        console.log('✅ Directus authentication successful');
        return this.client;
      } else {
        throw new Error('Authentication failed - no access token received');
      }
    } catch (error) {
      console.error('❌ Directus connection failed:', error.message);
      throw error;
    }
  }

  async healthCheck() {
    try {
      const serverInfo = await this.client.server.ping();
      return {
        status: 'healthy',
        authenticated: this.authenticated,
        serverInfo
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        error: error.message,
        authenticated: this.authenticated
      };
    }
  }

  // Collections management
  get collections() {
    return {
      readAll: () => this.client.collections.readAll(),
      readOne: (collection) => this.client.collections.readOne(collection),
      createOne: (collection) => this.client.collections.createOne(collection),
      updateOne: (collection, data) => this.client.collections.updateOne(collection, data),
      deleteOne: (collection) => this.client.collections.deleteOne(collection)
    };
  }

  // Relations management
  get relations() {
    return {
      readAll: () => this.client.relations.readAll(),
      createOne: (relation) => this.client.relations.createOne(relation),
      updateOne: (collection, field, data) => this.client.relations.updateOne(collection, field, data),
      deleteOne: (collection, field) => this.client.relations.deleteOne(collection, field)
    };
  }

  // Fields management
  get fields() {
    return {
      readAll: (collection) => this.client.fields.readAll(collection),
      createOne: (collection, field) => this.client.fields.createOne(collection, field),
      updateOne: (collection, field, data) => this.client.fields.updateOne(collection, field, data),
      deleteOne: (collection, field) => this.client.fields.deleteOne(collection, field)
    };
  }

  // Permissions management
  get permissions() {
    return {
      readAll: () => this.client.permissions.readAll(),
      createOne: (permission) => this.client.permissions.createOne(permission),
      updateOne: (id, data) => this.client.permissions.updateOne(id, data),
      deleteOne: (id) => this.client.permissions.deleteOne(id)
    };
  }

  // Roles management
  get roles() {
    return {
      readAll: () => this.client.roles.readAll(),
      createOne: (role) => this.client.roles.createOne(role),
      updateOne: (id, data) => this.client.roles.updateOne(id, data),
      deleteOne: (id) => this.client.roles.deleteOne(id)
    };
  }

  // Webhooks management
  get webhooks() {
    return {
      readAll: () => this.client.webhooks.readAll(),
      createOne: (webhook) => this.client.webhooks.createOne(webhook),
      updateOne: (id, data) => this.client.webhooks.updateOne(id, data),
      deleteOne: (id) => this.client.webhooks.deleteOne(id)
    };
  }

  // Flows management
  get flows() {
    return {
      readAll: () => this.client.flows.readAll(),
      createOne: (flow) => this.client.flows.createOne(flow),
      updateOne: (id, data) => this.client.flows.updateOne(id, data),
      deleteOne: (id) => this.client.flows.deleteOne(id)
    };
  }

  // Operations management
  get operations() {
    return {
      readAll: () => this.client.operations.readAll(),
      createOne: (operation) => this.client.operations.createOne(operation),
      updateOne: (id, data) => this.client.operations.updateOne(id, data),
      deleteOne: (id) => this.client.operations.deleteOne(id)
    };
  }

  // Items management for collections
  items(collection) {
    return {
      readAll: (params) => this.client.items(collection).readByQuery(params),
      readOne: (id, params) => this.client.items(collection).readOne(id, params),
      createOne: (data) => this.client.items(collection).createOne(data),
      createMany: (data) => this.client.items(collection).createMany(data),
      updateOne: (id, data) => this.client.items(collection).updateOne(id, data),
      updateMany: (ids, data) => this.client.items(collection).updateMany(ids, data),
      deleteOne: (id) => this.client.items(collection).deleteOne(id),
      deleteMany: (ids) => this.client.items(collection).deleteMany(ids)
    };
  }

  // Server utilities
  get server() {
    return {
      ping: () => this.client.server.ping(),
      info: () => this.client.server.info(),
      health: () => this.client.server.health()
    };
  }

  // Files management
  get files() {
    return {
      readAll: (params) => this.client.files.readAll(params),
      readOne: (id) => this.client.files.readOne(id),
      createOne: (data) => this.client.files.createOne(data),
      updateOne: (id, data) => this.client.files.updateOne(id, data),
      deleteOne: (id) => this.client.files.deleteOne(id)
    };
  }

  // Settings management
  get settings() {
    return {
      read: () => this.client.settings.read(),
      update: (data) => this.client.settings.update(data)
    };
  }

  // Utility methods
  async testConnection() {
    try {
      await this.server.ping();
      return true;
    } catch (error) {
      console.error('Connection test failed:', error.message);
      return false;
    }
  }

  async getSystemInfo() {
    try {
      const info = await this.server.info();
      return {
        version: info.directus?.version,
        database: info.database?.version,
        node: info.node?.version,
        uptime: info.node?.uptime
      };
    } catch (error) {
      console.error('Failed to get system info:', error.message);
      return null;
    }
  }

  // Cleanup method
  async disconnect() {
    if (this.client && this.authenticated) {
      try {
        await this.client.auth.logout();
        this.authenticated = false;
        console.log('✅ Directus client disconnected');
      } catch (error) {
        console.error('Error during disconnect:', error.message);
      }
    }
  }
}

/**
 * Factory function to create and connect Directus client
 */
export async function createDirectusClient(config) {
  const client = new AurielDirectusClient(config);
  await client.connect();
  return client;
}

export default AurielDirectusClient;