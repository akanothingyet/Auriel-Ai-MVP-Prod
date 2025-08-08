#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import Docker from 'dockerode';

// Initialize Docker client
const docker = new Docker();

// Create MCP server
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

// Define available tools
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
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
      {
        name: 'run_container',
        description: 'Run a new Docker container',
        inputSchema: {
          type: 'object',
          properties: {
            image: {
              type: 'string',
              description: 'Docker image to run',
            },
            name: {
              type: 'string',
              description: 'Container name (optional)',
            },
            ports: {
              type: 'object',
              description: 'Port mappings (e.g., {"80/tcp": "8080"})',
            },
            detach: {
              type: 'boolean',
              description: 'Run container in background',
              default: true,
            },
            env: {
              type: 'array',
              items: {
                type: 'string',
              },
              description: 'Environment variables (e.g., ["VAR=value"])',
            },
          },
          required: ['image'],
        },
      },
      {
        name: 'stop_container',
        description: 'Stop a running container',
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
        name: 'remove_container',
        description: 'Remove a container',
        inputSchema: {
          type: 'object',
          properties: {
            container_id: {
              type: 'string',
              description: 'Container ID or name',
            },
            force: {
              type: 'boolean',
              description: 'Force removal of running container',
              default: false,
            },
          },
          required: ['container_id'],
        },
      },
      {
        name: 'pull_image',
        description: 'Pull a Docker image',
        inputSchema: {
          type: 'object',
          properties: {
            image: {
              type: 'string',
              description: 'Image name to pull (e.g., "ubuntu:latest")',
            },
          },
          required: ['image'],
        },
      },
    ],
  };
});

// Handle tool execution
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    switch (name) {
      case 'list_containers': {
        const containers = await docker.listContainers({ all: args.all || false });
        const formatted = containers.map(c => ({
          id: c.Id.substring(0, 12),
          names: c.Names,
          image: c.Image,
          status: c.Status,
          state: c.State,
          ports: c.Ports,
        }));
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(formatted, null, 2),
            },
          ],
        };
      }

      case 'list_images': {
        const images = await docker.listImages();
        const formatted = images.map(img => ({
          id: img.Id?.substring(7, 19),
          repoTags: img.RepoTags || ['<none>'],
          size: `${(img.Size / 1024 / 1024).toFixed(2)} MB`,
          created: new Date(img.Created * 1000).toLocaleString(),
        }));
        return {
          content: [
            {
              type: 'text',
              text: JSON.stringify(formatted, null, 2),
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
        
        // Docker logs come with special headers that need to be stripped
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

      case 'run_container': {
        const createOptions = {
          Image: args.image,
          name: args.name,
          Env: args.env,
          HostConfig: {},
        };

        if (args.ports) {
          createOptions.ExposedPorts = {};
          createOptions.HostConfig.PortBindings = {};
          
          for (const [containerPort, hostPort] of Object.entries(args.ports)) {
            createOptions.ExposedPorts[containerPort] = {};
            createOptions.HostConfig.PortBindings[containerPort] = [
              { HostPort: hostPort.toString() },
            ];
          }
        }

        const container = await docker.createContainer(createOptions);
        await container.start();
        
        return {
          content: [
            {
              type: 'text',
              text: `Container started successfully\nID: ${container.id.substring(0, 12)}\nName: ${args.name || container.id}`,
            },
          ],
        };
      }

      case 'stop_container': {
        const container = docker.getContainer(args.container_id);
        await container.stop();
        return {
          content: [
            {
              type: 'text',
              text: `Container ${args.container_id} stopped successfully`,
            },
          ],
        };
      }

      case 'remove_container': {
        const container = docker.getContainer(args.container_id);
        await container.remove({ force: args.force || false });
        return {
          content: [
            {
              type: 'text',
              text: `Container ${args.container_id} removed successfully`,
            },
          ],
        };
      }

      case 'pull_image': {
        // Note: This is a simplified version. In production, you'd want to handle progress
        await docker.pull(args.image);
        return {
          content: [
            {
              type: 'text',
              text: `Successfully pulled image: ${args.image}`,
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
});

// Start the server
const transport = new StdioServerTransport();
await server.connect(transport);
console.error('Docker MCP server running...');
