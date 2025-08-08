#!/usr/bin/env python3
"""
Terminal Communication System - Terminal 7
Handles communication with other terminals (1, 2, 5) for coordination
"""

import asyncio
import json
import logging
import time
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import tempfile

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-aiml.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('terminal-communication-t7')

class TerminalCommunicationSystem:
    """Communication system for Terminal 7 coordination"""
    
    def __init__(self):
        self.terminal_id = "terminal-7"
        self.communication_dir = Path('/tmp/auriel-terminal-communication')
        self.communication_dir.mkdir(exist_ok=True)
        
        # Communication channels
        self.channels = {
            'terminal-1': {  # Infrastructure
                'inbox': self.communication_dir / 'terminal-1-to-7.json',
                'outbox': self.communication_dir / 'terminal-7-to-1.json',
                'status': 'disconnected'
            },
            'terminal-2': {  # AI Systems  
                'inbox': self.communication_dir / 'terminal-2-to-7.json',
                'outbox': self.communication_dir / 'terminal-7-to-2.json',
                'status': 'disconnected'
            },
            'terminal-5': {  # Database
                'inbox': self.communication_dir / 'terminal-5-to-7.json',
                'outbox': self.communication_dir / 'terminal-7-to-5.json',
                'status': 'disconnected'
            }
        }
        
        # Message queues
        self.incoming_messages = asyncio.Queue()
        self.outgoing_messages = asyncio.Queue()
        
        # Message handlers
        self.message_handlers = {
            'resource_request': self._handle_resource_request,
            'processing_request': self._handle_processing_request,
            'status_query': self._handle_status_query,
            'alert': self._handle_alert,
            'coordination': self._handle_coordination,
            'health_check': self._handle_health_check
        }
        
        logger.info(f"Terminal Communication System initialized for {self.terminal_id}")
    
    async def start_communication(self):
        """Start the communication system"""
        logger.info("Starting Terminal Communication System...")
        
        # Start communication tasks
        tasks = [
            asyncio.create_task(self._monitor_incoming_messages()),
            asyncio.create_task(self._send_outgoing_messages()),
            asyncio.create_task(self._heartbeat_monitor()),
            asyncio.create_task(self._periodic_status_broadcast())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Communication system error: {e}")
    
    async def _monitor_incoming_messages(self):
        """Monitor incoming messages from other terminals"""
        while True:
            try:
                for terminal_id, channel in self.channels.items():
                    inbox_file = channel['inbox']
                    
                    if inbox_file.exists():
                        try:
                            with open(inbox_file, 'r') as f:
                                messages = json.load(f)
                            
                            # Process each message
                            for message in messages:
                                if not message.get('processed', False):
                                    await self.incoming_messages.put((terminal_id, message))
                                    message['processed'] = True
                            
                            # Update inbox file
                            with open(inbox_file, 'w') as f:
                                json.dump(messages, f, indent=2)
                            
                            # Update connection status
                            channel['status'] = 'connected'
                            
                        except Exception as e:
                            logger.error(f"Error reading messages from {terminal_id}: {e}")
                            channel['status'] = 'error'
                
                # Process incoming messages
                await self._process_incoming_messages()
                
                await asyncio.sleep(2)  # Check every 2 seconds
                
            except Exception as e:
                logger.error(f"Incoming message monitoring error: {e}")
                await asyncio.sleep(5)
    
    async def _process_incoming_messages(self):
        """Process incoming messages"""
        while not self.incoming_messages.empty():
            try:
                terminal_id, message = await asyncio.wait_for(
                    self.incoming_messages.get(), timeout=0.1)
                
                message_type = message.get('type')
                message_id = message.get('id', 'unknown')
                
                logger.info(f"Processing message from {terminal_id}: {message_type} ({message_id})")
                
                # Handle message based on type
                handler = self.message_handlers.get(message_type)
                if handler:
                    response = await handler(terminal_id, message)
                    if response:
                        await self.send_message(terminal_id, response)
                else:
                    logger.warning(f"No handler for message type: {message_type}")
                    
            except asyncio.TimeoutError:
                break
            except Exception as e:
                logger.error(f"Message processing error: {e}")
    
    async def _send_outgoing_messages(self):
        """Send outgoing messages to other terminals"""
        while True:
            try:
                # Get message from queue
                terminal_id, message = await self.outgoing_messages.get()
                
                channel = self.channels.get(terminal_id)
                if not channel:
                    logger.error(f"Unknown terminal: {terminal_id}")
                    continue
                
                outbox_file = channel['outbox']
                
                # Load existing messages or create new list
                messages = []
                if outbox_file.exists():
                    try:
                        with open(outbox_file, 'r') as f:
                            messages = json.load(f)
                    except:
                        messages = []
                
                # Add new message
                message['timestamp'] = datetime.now().isoformat()
                message['from'] = self.terminal_id
                message['processed'] = False
                messages.append(message)
                
                # Keep only last 100 messages
                messages = messages[-100:]
                
                # Write back to file
                with open(outbox_file, 'w') as f:
                    json.dump(messages, f, indent=2)
                
                logger.info(f"Sent message to {terminal_id}: {message.get('type', 'unknown')}")
                
            except Exception as e:
                logger.error(f"Outgoing message error: {e}")
                await asyncio.sleep(1)
    
    async def _handle_resource_request(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle resource request from another terminal"""
        resource_type = message.get('resource_type')
        amount = message.get('amount', 1)
        
        logger.info(f"Resource request from {from_terminal}: {resource_type} x{amount}")
        
        # Check available resources
        available_resources = await self._get_available_resources()
        
        if resource_type in available_resources and available_resources[resource_type] >= amount:
            # Grant resource
            await self._allocate_resource(resource_type, amount, from_terminal)
            
            return {
                'id': f"resource-response-{int(time.time())}",
                'type': 'resource_response',
                'status': 'granted',
                'resource_type': resource_type,
                'amount': amount,
                'message': f'Resource granted: {resource_type} x{amount}'
            }
        else:
            return {
                'id': f"resource-response-{int(time.time())}",
                'type': 'resource_response',
                'status': 'denied',
                'resource_type': resource_type,
                'amount': amount,
                'available': available_resources.get(resource_type, 0),
                'message': f'Insufficient resources: requested {amount}, available {available_resources.get(resource_type, 0)}'
            }
    
    async def _handle_processing_request(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle video processing request"""
        video_path = message.get('video_path')
        processing_type = message.get('processing_type')
        priority = message.get('priority', 'medium')
        
        logger.info(f"Processing request from {from_terminal}: {processing_type} for {video_path}")
        
        # Queue processing task (integrate with video processor agent)
        task_id = f"req-{from_terminal}-{int(time.time())}"
        
        # This would integrate with the actual video processor agent
        success = await self._queue_processing_task({
            'task_id': task_id,
            'video_path': video_path,
            'processing_type': processing_type,
            'priority': priority,
            'requester': from_terminal
        })
        
        if success:
            return {
                'id': f"processing-response-{int(time.time())}",
                'type': 'processing_response',
                'status': 'queued',
                'task_id': task_id,
                'message': f'Processing task queued: {task_id}'
            }
        else:
            return {
                'id': f"processing-response-{int(time.time())}",
                'type': 'processing_response',
                'status': 'failed',
                'message': 'Failed to queue processing task'
            }
    
    async def _handle_status_query(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle status query from another terminal"""
        query_type = message.get('query_type', 'general')
        
        logger.info(f"Status query from {from_terminal}: {query_type}")
        
        # Get status based on query type
        if query_type == 'general':
            status_data = await self._get_general_status()
        elif query_type == 'ai_systems':
            status_data = await self._get_ai_systems_status()
        elif query_type == 'resources':
            status_data = await self._get_resources_status()
        elif query_type == 'performance':
            status_data = await self._get_performance_status()
        else:
            status_data = {'error': f'Unknown query type: {query_type}'}
        
        return {
            'id': f"status-response-{int(time.time())}",
            'type': 'status_response',
            'query_type': query_type,
            'data': status_data
        }
    
    async def _handle_alert(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle alert from another terminal"""
        alert_type = message.get('alert_type')
        severity = message.get('severity', 'info')
        alert_message = message.get('message', '')
        
        logger.warning(f"ALERT from {from_terminal} [{severity.upper()}]: {alert_message}")
        
        # Process alert based on type
        if alert_type == 'resource_shortage':
            await self._handle_resource_shortage_alert(from_terminal, message)
        elif alert_type == 'system_failure':
            await self._handle_system_failure_alert(from_terminal, message)
        elif alert_type == 'performance_degradation':
            await self._handle_performance_alert(from_terminal, message)
        
        return {
            'id': f"alert-ack-{int(time.time())}",
            'type': 'alert_acknowledgment',
            'status': 'received',
            'message': 'Alert received and processed'
        }
    
    async def _handle_coordination(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle coordination message"""
        coordination_type = message.get('coordination_type')
        
        logger.info(f"Coordination message from {from_terminal}: {coordination_type}")
        
        if coordination_type == 'sync_request':
            # Synchronize with requesting terminal
            await self._synchronize_with_terminal(from_terminal)
            return {
                'id': f"coord-response-{int(time.time())}",
                'type': 'coordination_response',
                'status': 'synchronized'
            }
        elif coordination_type == 'shutdown_prepare':
            # Prepare for coordinated shutdown
            await self._prepare_for_shutdown()
            return {
                'id': f"coord-response-{int(time.time())}",
                'type': 'coordination_response',
                'status': 'ready_for_shutdown'
            }
        
        return None
    
    async def _handle_health_check(self, from_terminal: str, message: Dict) -> Optional[Dict]:
        """Handle health check from another terminal"""
        health_status = await self._get_health_status()
        
        return {
            'id': f"health-response-{int(time.time())}",
            'type': 'health_response',
            'status': health_status['overall_status'],
            'details': health_status
        }
    
    async def _heartbeat_monitor(self):
        """Monitor heartbeats from other terminals"""
        while True:
            try:
                current_time = datetime.now()
                
                for terminal_id, channel in self.channels.items():
                    # Check if we've received any messages recently
                    inbox_file = channel['inbox']
                    
                    if inbox_file.exists():
                        stat = inbox_file.stat()
                        last_modified = datetime.fromtimestamp(stat.st_mtime)
                        
                        # If no activity for more than 2 minutes, mark as disconnected
                        if (current_time - last_modified).total_seconds() > 120:
                            if channel['status'] != 'disconnected':
                                logger.warning(f"Terminal {terminal_id} appears disconnected")
                                channel['status'] = 'disconnected'
                        else:
                            if channel['status'] == 'disconnected':
                                logger.info(f"Terminal {terminal_id} reconnected")
                                channel['status'] = 'connected'
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Heartbeat monitoring error: {e}")
                await asyncio.sleep(30)
    
    async def _periodic_status_broadcast(self):
        """Periodically broadcast status to other terminals"""
        while True:
            try:
                # Broadcast status every 5 minutes
                status_message = {
                    'id': f"status-broadcast-{int(time.time())}",
                    'type': 'status_broadcast',
                    'terminal_id': self.terminal_id,
                    'status': await self._get_general_status(),
                    'timestamp': datetime.now().isoformat()
                }
                
                # Send to all connected terminals
                for terminal_id, channel in self.channels.items():
                    if channel['status'] == 'connected':
                        await self.send_message(terminal_id, status_message)
                
                await asyncio.sleep(300)  # Broadcast every 5 minutes
                
            except Exception as e:
                logger.error(f"Status broadcast error: {e}")
                await asyncio.sleep(300)
    
    async def send_message(self, terminal_id: str, message: Dict):
        """Send message to specific terminal"""
        await self.outgoing_messages.put((terminal_id, message))
    
    async def broadcast_message(self, message: Dict):
        """Broadcast message to all connected terminals"""
        for terminal_id in self.channels.keys():
            await self.send_message(terminal_id, message)
    
    # Helper methods for status and resource management
    
    async def _get_available_resources(self) -> Dict[str, int]:
        """Get available resources that can be shared"""
        return {
            'cpu_threads': 2,  # Can share 2 CPU threads
            'memory_gb': 4,    # Can share up to 4GB RAM
            'gpu_memory_mb': 1024,  # Can share GPU memory
            'storage_gb': 50   # Can share storage space
        }
    
    async def _allocate_resource(self, resource_type: str, amount: int, to_terminal: str):
        """Allocate resource to requesting terminal"""
        logger.info(f"Allocating {resource_type} x{amount} to {to_terminal}")
        # Implementation would track resource allocation
    
    async def _queue_processing_task(self, task: Dict) -> bool:
        """Queue processing task with video processor agent"""
        try:
            # This would integrate with the actual video processor agent
            logger.info(f"Queuing processing task: {task['task_id']}")
            return True
        except Exception as e:
            logger.error(f"Failed to queue processing task: {e}")
            return False
    
    async def _get_general_status(self) -> Dict:
        """Get general system status"""
        return {
            'terminal_id': self.terminal_id,
            'status': 'operational',
            'uptime': time.time(),  # Would calculate actual uptime
            'load': 'normal',
            'last_update': datetime.now().isoformat()
        }
    
    async def _get_ai_systems_status(self) -> Dict:
        """Get AI systems status"""
        # Would read from actual agent status files
        return {
            'orchestration_engine': 'running',
            'video_processor': 'running',
            'model_optimizer': 'running',
            'total_systems': 16,
            'active_systems': 14
        }
    
    async def _get_resources_status(self) -> Dict:
        """Get resources status"""
        return {
            'cpu_usage': 45.2,
            'memory_usage': 67.8,
            'gpu_usage': 23.1,
            'disk_usage': 34.5
        }
    
    async def _get_performance_status(self) -> Dict:
        """Get performance status"""
        return {
            'avg_processing_time': 2.3,
            'success_rate': 0.97,
            'queue_length': 3,
            'throughput': 15.2
        }
    
    async def _get_health_status(self) -> Dict:
        """Get comprehensive health status"""
        return {
            'overall_status': 'healthy',
            'components': {
                'ai_orchestration': 'healthy',
                'video_processing': 'healthy',
                'model_optimization': 'healthy',
                'communication': 'healthy'
            },
            'last_check': datetime.now().isoformat()
        }
    
    async def _handle_resource_shortage_alert(self, from_terminal: str, message: Dict):
        """Handle resource shortage alert"""
        resource_type = message.get('resource_type')
        logger.warning(f"Resource shortage alert from {from_terminal}: {resource_type}")
        
        # Try to free up resources or offer assistance
        available = await self._get_available_resources()
        if resource_type in available and available[resource_type] > 0:
            # Offer resources
            offer_message = {
                'id': f"resource-offer-{int(time.time())}",
                'type': 'resource_offer',
                'resource_type': resource_type,
                'amount': available[resource_type],
                'message': f'Offering {available[resource_type]} {resource_type} to help with shortage'
            }
            await self.send_message(from_terminal, offer_message)
    
    async def _handle_system_failure_alert(self, from_terminal: str, message: Dict):
        """Handle system failure alert"""
        failed_system = message.get('system')
        logger.error(f"System failure alert from {from_terminal}: {failed_system}")
        
        # Check if we can provide backup services
        # Implementation would depend on specific system failures
    
    async def _handle_performance_alert(self, from_terminal: str, message: Dict):
        """Handle performance degradation alert"""
        performance_issue = message.get('issue')
        logger.warning(f"Performance alert from {from_terminal}: {performance_issue}")
        
        # Adjust our own performance to help overall system
        # Implementation would optimize local resources
    
    async def _synchronize_with_terminal(self, terminal_id: str):
        """Synchronize state with requesting terminal"""
        logger.info(f"Synchronizing with {terminal_id}")
        # Implementation would sync relevant state data
    
    async def _prepare_for_shutdown(self):
        """Prepare for coordinated shutdown"""
        logger.info("Preparing for coordinated shutdown")
        # Implementation would save state and prepare for clean shutdown
    
    def get_communication_status(self) -> Dict:
        """Get communication system status"""
        return {
            'terminal_id': self.terminal_id,
            'channels': {
                terminal_id: {
                    'status': channel['status'],
                    'inbox_exists': channel['inbox'].exists(),
                    'outbox_exists': channel['outbox'].exists()
                }
                for terminal_id, channel in self.channels.items()
            },
            'incoming_queue_size': self.incoming_messages.qsize(),
            'outgoing_queue_size': self.outgoing_messages.qsize()
        }

async def main():
    """Main execution function"""
    logger.info("Starting Terminal Communication System...")
    
    comm_system = TerminalCommunicationSystem()
    
    try:
        await comm_system.start_communication()
    except KeyboardInterrupt:
        logger.info("Communication system stopped by user")
    except Exception as e:
        logger.error(f"Communication system failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())