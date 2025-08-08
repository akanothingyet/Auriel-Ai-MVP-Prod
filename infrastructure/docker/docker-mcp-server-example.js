#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import Docker from 'dockerode';

const docker = new Docker();

const server = new Server(
  {
    name: 'docker-mcp-server',
    version: '1.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Define tools
const tools = [
  {
    name: 'list_containers',
    description: 'List all Docker containers',
    inputSchema: {
      type: 'object',
      properties: {
        all: {
          type: 'boolean',
          description: 'Show all containers (default shows just running)',
        },
      },
    },
  },
  {
    name: 'list_images',
    description: 'List all Docker images',
    inputSchema: {
      type: 'object',
      properties: {},
    },
  },
  {
    name: 'inspect_container',
    description: 'Get detailed information about a container',
    inputSchema: {
      type: 'object',
      properties: {
        container_id: {
          type: 'string',
          description: 'Container ID or name',
        },
      },
      required: ['container_id'],
    },
  },
  {
    name: 'container_logs',
    description: 'Get logs from a container',
    inputSchema: {
      type: 'object',
      properties: {
        container_id: {
          type: 'string',
          description: 'Container ID or name',
        },
        tail: {
          type: 'number',
          description: 'Number of lines to show from the end of the logs',
          default: 100,
        },
      },
      required: ['container_id'],
    },
  },
];

// Handle requests
server.tools = tools;

server.callTool = async (name, args) => {
  try {
    switch (name) {
      case 'list_containers': {
        const containers = await docker.listContainers({ all: args.all || false });
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(containers, null, 2),
            },
          ],
        };
      }

      case 'list_images': {
        const images = await docker.listImages();
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(images, null, 2),
            },
          ],
        };
      }

      case 'inspect_container': {
        const container = docker.getContainer(args.container_id);
        const info = await container.inspect();
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(info, null, 2),
            },
          ],
        };
      }

      case 'container_logs': {
        const container = docker.getContainer(args.container_id);
        const stream = await container.logs({
          stdout: true,
          stderr: true,
          tail: args.tail || 100,
        });
        
        const logs = stream.toString('utf8');
        return {
          content: [
            {
              type: 'text',
              text: logs,
            },
          ],
        };
      }

      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error) {
    return {
      content: [
        {
          type: 'text',
          text: `Error: ${error.message}`,
        },
      ],
    };
  }
};

const transport = new StdioServerTransport();
await server.connect(transport);
console.error('Docker MCP server running...');
