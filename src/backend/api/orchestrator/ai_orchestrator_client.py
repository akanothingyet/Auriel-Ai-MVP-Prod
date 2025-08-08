"""
AI Orchestrator Client - Integration with ai-orchestrator service (port 8002)
Provides seamless integration between the dashboard and orchestration engine
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import websockets
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class SystemStatus:
    """Real-time system status from orchestrator"""
    system_id: str
    name: str
    status: str
    performance: float
    utilization: float
    queue_size: int
    avg_response_time: float
    gpu_usage: float
    memory_usage: float
    last_activity: str
    error_count: int
    processed_today: int
    success_rate: float

@dataclass
class TrainingJobStatus:
    """Training job status from orchestrator"""
    job_id: str
    system_id: str
    name: str
    status: str
    progress: float
    current_epoch: int
    total_epochs: int
    accuracy: Optional[float]
    loss: Optional[float]
    eta: Optional[str]
    dataset_size: int

@dataclass
class BatchJobStatus:
    """Batch job status from orchestrator"""
    job_id: str
    name: str
    status: str
    progress: float
    total_items: int
    processed_items: int
    failed_items: int
    estimated_time: str
    systems: List[str]
    priority: str

class AIOrchestratorClient:
    """Client for communicating with AI Orchestrator service"""
    
    def __init__(self, host: str = "localhost", port: int = 8002, ssl: bool = False):
        self.host = host
        self.port = port
        self.ssl = ssl
        self.base_url = f"{'https' if ssl else 'http'}://{host}:{port}"
        self.ws_url = f"{'wss' if ssl else 'ws'}://{host}:{port}/ws"
        
        self.session = None
        self.ws_connection = None
        self.is_connected = False
        self.callbacks = {
            'system_status': [],
            'training_update': [],
            'batch_update': [],
            'alert': []
        }
        
        logger.info(f"AI Orchestrator Client initialized for {self.base_url}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.disconnect()
    
    async def connect(self):
        """Establish connection to orchestrator service"""
        try:
            self.session = aiohttp.ClientSession()
            
            # Test HTTP connection
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    health_data = await response.json()
                    logger.info(f"Connected to AI Orchestrator: {health_data}")
                    self.is_connected = True
                else:
                    raise Exception(f"Health check failed: {response.status}")
            
            # Establish WebSocket connection for real-time updates
            await self._connect_websocket()
            
        except Exception as e:
            logger.error(f"Failed to connect to AI Orchestrator: {e}")
            self.is_connected = False
            raise
    
    async def disconnect(self):
        """Disconnect from orchestrator service"""
        try:
            if self.ws_connection:
                await self.ws_connection.close()
                self.ws_connection = None
            
            if self.session:
                await self.session.close()
                self.session = None
            
            self.is_connected = False
            logger.info("Disconnected from AI Orchestrator")
            
        except Exception as e:
            logger.error(f"Error disconnecting: {e}")
    
    async def _connect_websocket(self):
        """Connect WebSocket for real-time updates"""
        try:
            self.ws_connection = await websockets.connect(self.ws_url)
            
            # Start listening for messages
            asyncio.create_task(self._listen_websocket())
            
            logger.info("WebSocket connection established")
            
        except Exception as e:
            logger.warning(f"WebSocket connection failed: {e}")
    
    async def _listen_websocket(self):
        """Listen for WebSocket messages"""
        try:
            async for message in self.ws_connection:
                data = json.loads(message)
                await self._handle_websocket_message(data)
                
        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
    
    async def _handle_websocket_message(self, data: Dict[str, Any]):
        """Handle incoming WebSocket messages"""
        message_type = data.get('type')
        
        if message_type == 'system_status':
            await self._notify_callbacks('system_status', data['payload'])
        elif message_type == 'training_update':
            await self._notify_callbacks('training_update', data['payload'])
        elif message_type == 'batch_update':
            await self._notify_callbacks('batch_update', data['payload'])
        elif message_type == 'alert':
            await self._notify_callbacks('alert', data['payload'])
        else:
            logger.debug(f"Unknown message type: {message_type}")
    
    async def _notify_callbacks(self, event_type: str, payload: Dict[str, Any]):
        """Notify registered callbacks of events"""
        for callback in self.callbacks.get(event_type, []):
            try:
                await callback(payload)
            except Exception as e:
                logger.error(f"Callback error for {event_type}: {e}")
    
    def register_callback(self, event_type: str, callback):
        """Register callback for specific event types"""
        if event_type in self.callbacks:
            self.callbacks[event_type].append(callback)
            logger.debug(f"Registered callback for {event_type}")
        else:
            logger.warning(f"Unknown event type: {event_type}")
    
    async def get_system_status(self) -> List[SystemStatus]:
        """Get current status of all AI systems"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/systems/status") as response:
                if response.status == 200:
                    data = await response.json()
                    return [
                        SystemStatus(**system) for system in data['systems']
                    ]
                else:
                    raise Exception(f"Failed to get system status: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            raise
    
    async def get_system_details(self, system_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific system"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/systems/{system_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Failed to get system details: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting system details: {e}")
            raise
    
    async def control_system(self, system_id: str, action: str, **kwargs) -> Dict[str, Any]:
        """Control a specific AI system (start, stop, restart, configure)"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        payload = {
            'action': action,
            'system_id': system_id,
            **kwargs
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/systems/{system_id}/control",
                json=payload
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Control action failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error controlling system {system_id}: {e}")
            raise
    
    async def get_training_jobs(self) -> List[TrainingJobStatus]:
        """Get current training jobs status"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/training/jobs") as response:
                if response.status == 200:
                    data = await response.json()
                    return [
                        TrainingJobStatus(**job) for job in data['jobs']
                    ]
                else:
                    raise Exception(f"Failed to get training jobs: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting training jobs: {e}")
            raise
    
    async def start_training_job(self, system_id: str, config: Dict[str, Any]) -> str:
        """Start a new training job"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        payload = {
            'system_id': system_id,
            'config': config
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/training/start",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['job_id']
                else:
                    raise Exception(f"Failed to start training: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error starting training job: {e}")
            raise
    
    async def control_training_job(self, job_id: str, action: str) -> Dict[str, Any]:
        """Control training job (pause, resume, stop, cancel)"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        payload = {'action': action}
        
        try:
            async with self.session.post(
                f"{self.base_url}/training/jobs/{job_id}/control",
                json=payload
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Training control failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error controlling training job {job_id}: {e}")
            raise
    
    async def get_batch_jobs(self) -> List[BatchJobStatus]:
        """Get current batch jobs status"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/batch/jobs") as response:
                if response.status == 200:
                    data = await response.json()
                    return [
                        BatchJobStatus(**job) for job in data['jobs']
                    ]
                else:
                    raise Exception(f"Failed to get batch jobs: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting batch jobs: {e}")
            raise
    
    async def create_batch_job(self, name: str, systems: List[str], 
                             items: List[Dict[str, Any]], priority: str = "medium") -> str:
        """Create a new batch processing job"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        payload = {
            'name': name,
            'systems': systems,
            'items': items,
            'priority': priority
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/batch/create",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['job_id']
                else:
                    raise Exception(f"Failed to create batch job: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error creating batch job: {e}")
            raise
    
    async def control_batch_job(self, job_id: str, action: str) -> Dict[str, Any]:
        """Control batch job (pause, resume, cancel)"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        payload = {'action': action}
        
        try:
            async with self.session.post(
                f"{self.base_url}/batch/jobs/{job_id}/control",
                json=payload
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Batch control failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error controlling batch job {job_id}: {e}")
            raise
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get system-wide performance metrics"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/metrics/performance") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Failed to get metrics: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting performance metrics: {e}")
            raise
    
    async def get_alerts(self, filter_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get system alerts"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        params = {}
        if filter_type:
            params['type'] = filter_type
        
        try:
            async with self.session.get(
                f"{self.base_url}/alerts", 
                params=params
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['alerts']
                else:
                    raise Exception(f"Failed to get alerts: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error getting alerts: {e}")
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check"""
        if not self.is_connected:
            raise Exception("Not connected to orchestrator")
        
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Health check failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error during health check: {e}")
            raise


async def create_orchestrator_client(host: str = "localhost", port: int = 8002) -> AIOrchestratorClient:
    """Factory function to create and connect orchestrator client"""
    client = AIOrchestratorClient(host, port)
    await client.connect()
    return client


# Example usage and testing
if __name__ == "__main__":
    async def test_client():
        """Test the orchestrator client"""
        try:
            async with AIOrchestratorClient() as client:
                # Test health check
                health = await client.health_check()
                print(f"Health: {health}")
                
                # Test system status
                systems = await client.get_system_status()
                print(f"Found {len(systems)} systems")
                
                # Test training jobs
                training_jobs = await client.get_training_jobs()
                print(f"Found {len(training_jobs)} training jobs")
                
                # Test batch jobs
                batch_jobs = await client.get_batch_jobs()
                print(f"Found {len(batch_jobs)} batch jobs")
                
                # Test metrics
                metrics = await client.get_performance_metrics()
                print(f"Performance metrics: {metrics}")
                
        except Exception as e:
            print(f"Test failed: {e}")
    
    # Run test
    asyncio.run(test_client())