#!/usr/bin/env python3
"""
WebSocket Test Server for Real-time Communication
===============================================

Simple WebSocket server to test real-time communication channels
for Auriel AI system integration.
"""

import asyncio
import json
import websockets
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Connected clients
connected_clients = set()

async def handle_client(websocket, path):
    """Handle WebSocket client connections"""
    connected_clients.add(websocket)
    client_address = websocket.remote_address
    logger.info(f"Client connected from {client_address}")
    
    try:
        # Send welcome message
        welcome_message = {
            'type': 'connection',
            'status': 'connected',
            'message': 'Welcome to Auriel AI WebSocket server',
            'timestamp': datetime.now().isoformat(),
            'path': path
        }
        await websocket.send(json.dumps(welcome_message))
        
        # Handle incoming messages
        async for message in websocket:
            try:
                data = json.loads(message)
                logger.info(f"Received from {client_address}: {data}")
                
                # Echo back with timestamp and processing info
                response = {
                    'type': 'response',
                    'original_message': data,
                    'server_timestamp': datetime.now().isoformat(),
                    'path': path,
                    'client_count': len(connected_clients)
                }
                
                # Handle different message types
                if data.get('type') == 'ping':
                    response['type'] = 'pong'
                elif data.get('type') == 'upload_progress':
                    response['type'] = 'upload_progress_ack'
                    response['progress'] = data.get('progress', 0)
                elif data.get('type') == 'video_processing':
                    response['type'] = 'video_processing_update' 
                    response['status'] = 'processing'
                    response['stage'] = 'analysis'
                
                await websocket.send(json.dumps(response))
                
                # Broadcast to other clients if needed
                if data.get('broadcast', False):
                    broadcast_message = {
                        'type': 'broadcast',
                        'from_client': str(client_address),
                        'data': data,
                        'timestamp': datetime.now().isoformat()
                    }
                    await broadcast_to_others(websocket, json.dumps(broadcast_message))
                
            except json.JSONDecodeError:
                error_response = {
                    'type': 'error',
                    'message': 'Invalid JSON format',
                    'timestamp': datetime.now().isoformat()
                }
                await websocket.send(json.dumps(error_response))
            except Exception as e:
                logger.error(f"Error handling message: {e}")
                
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"Client {client_address} disconnected")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        connected_clients.discard(websocket)

async def broadcast_to_others(sender_websocket, message):
    """Broadcast message to all other connected clients"""
    if connected_clients:
        await asyncio.gather(
            *[client.send(message) for client in connected_clients if client != sender_websocket],
            return_exceptions=True
        )

async def heartbeat():
    """Send periodic heartbeat to all connected clients"""
    while True:
        if connected_clients:
            heartbeat_message = {
                'type': 'heartbeat',
                'timestamp': datetime.now().isoformat(),
                'connected_clients': len(connected_clients),
                'server_status': 'operational'
            }
            message = json.dumps(heartbeat_message)
            
            # Send heartbeat to all clients
            disconnected = []
            for client in connected_clients:
                try:
                    await client.send(message)
                except websockets.exceptions.ConnectionClosed:
                    disconnected.append(client)
                except Exception as e:
                    logger.error(f"Error sending heartbeat: {e}")
                    disconnected.append(client)
            
            # Remove disconnected clients
            for client in disconnected:
                connected_clients.discard(client)
        
        await asyncio.sleep(30)  # Send heartbeat every 30 seconds

async def main():
    """Start WebSocket server"""
    logger.info("Starting WebSocket Test Server...")
    logger.info("Endpoints available:")
    logger.info("  ws://localhost:3004/upload-progress - Upload progress updates")
    logger.info("  ws://localhost:3004/realtime-updates - Real-time system updates")
    logger.info("  ws://localhost:3004/test - General testing")
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(heartbeat())
    
    # Start WebSocket server
    server = await websockets.serve(
        handle_client,
        "localhost",
        3004,
        ping_interval=20,
        ping_timeout=10
    )
    
    logger.info("WebSocket server running on ws://localhost:3004")
    logger.info("Press Ctrl+C to stop")
    
    try:
        await server.wait_closed()
    except KeyboardInterrupt:
        logger.info("Shutting down WebSocket server...")
        heartbeat_task.cancel()
        server.close()
        await server.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())