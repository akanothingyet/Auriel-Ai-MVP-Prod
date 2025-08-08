#!/usr/bin/env python3
"""
AI/ML Engineer Agent - Terminal 7
Responsible for model development, training pipelines, and AI integration
"""

import asyncio
import logging
import time
import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine, ProcessingRequest, ProcessingPriority, AISystemType
from backend.core.platform.detector import PlatformDetector
from backend.core.gpu.manager import GPUManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-aiml.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('ai-ml-engineer')

@dataclass
class AgentStatus:
    """Agent status tracking"""
    agent_id: str
    status: str
    last_activity: datetime
    tasks_completed: int
    errors_count: int
    performance_score: float

class AIMLEngineerAgent:
    """AI/ML Engineer Agent for Terminal 7"""
    
    def __init__(self):
        self.agent_id = "ai-ml-engineer-t7"
        self.status = AgentStatus(
            agent_id=self.agent_id,
            status="initializing",
            last_activity=datetime.now(),
            tasks_completed=0,
            errors_count=0,
            performance_score=1.0
        )
        
        # Initialize core components
        self.platform_detector = PlatformDetector()
        self.gpu_manager = GPUManager()
        self.orchestration_engine = None
        
        # Agent capabilities
        self.capabilities = [
            "model_development",
            "training_pipeline_management", 
            "ai_system_integration",
            "performance_optimization",
            "model_deployment",
            "inference_optimization"
        ]
        
        # Task queue
        self.task_queue = asyncio.Queue()
        self.active_tasks = {}
        
        logger.info(f"AI/ML Engineer Agent {self.agent_id} initialized")
    
    async def initialize(self):
        """Initialize the agent and its systems"""
        try:
            self.status.status = "initializing"
            logger.info("Initializing AI/ML Engineer Agent...")
            
            # Initialize AI Orchestration Engine
            logger.info("Starting AI Orchestration Engine...")
            self.orchestration_engine = AIOrchestrationEngine()
            
            # Wait for engine to be ready
            await asyncio.sleep(2)
            
            # Verify system status
            system_status = self.orchestration_engine.get_system_status()
            available_systems = sum(1 for s in system_status.values() if s['available'])
            total_systems = len(system_status)
            
            logger.info(f"AI Systems Status: {available_systems}/{total_systems} available")
            
            if available_systems < total_systems * 0.5:
                logger.warning("Less than 50% of AI systems are available")
                self.status.performance_score = 0.7
            
            self.status.status = "ready"
            self.status.last_activity = datetime.now()
            
            logger.info("AI/ML Engineer Agent initialization completed")
            return True
            
        except Exception as e:
            logger.error(f"Agent initialization failed: {e}")
            self.status.status = "error"
            self.status.errors_count += 1
            return False
    
    async def run(self):
        """Main agent execution loop"""
        logger.info("Starting AI/ML Engineer Agent main loop...")
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self._monitor_ai_systems()),
            asyncio.create_task(self._process_tasks()),
            asyncio.create_task(self._optimize_models()),
            asyncio.create_task(self._report_status())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Agent execution error: {e}")
            self.status.errors_count += 1
        
    async def _monitor_ai_systems(self):
        """Monitor AI systems health and performance"""
        logger.info("Starting AI systems monitoring...")
        
        while True:
            try:
                if self.orchestration_engine:
                    # Get system status
                    system_status = self.orchestration_engine.get_system_status()
                    performance_metrics = self.orchestration_engine.get_performance_metrics()
                    
                    # Log system health
                    available_systems = performance_metrics.get('available_systems', 0)
                    total_systems = performance_metrics.get('total_systems', 0)
                    avg_performance = performance_metrics.get('average_performance_score', 0)
                    
                    logger.info(f"AI Systems Health: {available_systems}/{total_systems} available, "
                              f"avg performance: {avg_performance:.2f}")
                    
                    # Check for unhealthy systems
                    for system_name, status in system_status.items():
                        if not status['available']:
                            logger.warning(f"System {system_name} is unavailable")
                        elif status['error_count'] > 5:
                            logger.warning(f"System {system_name} has high error count: {status['error_count']}")
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"AI systems monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _process_tasks(self):
        """Process incoming tasks"""
        logger.info("Starting task processing...")
        
        while True:
            try:
                # Wait for tasks
                task = await self.task_queue.get()
                
                logger.info(f"Processing task: {task.get('type', 'unknown')}")
                
                # Process based on task type
                task_type = task.get('type')
                if task_type == 'video_processing':
                    await self._handle_video_processing_task(task)
                elif task_type == 'model_training':
                    await self._handle_model_training_task(task)
                elif task_type == 'optimization':
                    await self._handle_optimization_task(task)
                else:
                    logger.warning(f"Unknown task type: {task_type}")
                
                self.status.tasks_completed += 1
                self.status.last_activity = datetime.now()
                
            except Exception as e:
                logger.error(f"Task processing error: {e}")
                self.status.errors_count += 1
                await asyncio.sleep(5)
    
    async def _handle_video_processing_task(self, task: Dict[str, Any]):
        """Handle video processing task"""
        try:
            video_path = task.get('video_path')
            platform_target = task.get('platform_target', 'youtube')
            processing_config = task.get('config', {})
            
            if not video_path:
                logger.error("Video processing task missing video_path")
                return
            
            # Create processing request
            request = ProcessingRequest(
                request_id=f"aiml-{int(time.time())}",
                video_path=video_path,
                platform_target=platform_target,
                priority=ProcessingPriority.HIGH,
                systems_required=[
                    AISystemType.INTAKE,
                    AISystemType.CLIP_SELECTION,
                    AISystemType.FACE_EMOTION,
                    AISystemType.QUALITY_PREDICTION,
                    AISystemType.VIRAL_INTELLIGENCE
                ],
                user_preferences=task.get('user_preferences', {}),
                processing_config=processing_config,
                timestamp=datetime.now()
            )
            
            # Process video
            logger.info(f"Processing video: {video_path}")
            result = await self.orchestration_engine.process_video(request)
            
            if result.success:
                logger.info(f"Video processing completed in {result.processing_time:.2f}s")
                logger.info(f"Viral score: {result.overall_viral_score:.2f}")
            else:
                logger.error(f"Video processing failed: {result.error_messages}")
                
        except Exception as e:
            logger.error(f"Video processing task error: {e}")
    
    async def _handle_model_training_task(self, task: Dict[str, Any]):
        """Handle model training task"""
        try:
            model_type = task.get('model_type')
            training_data = task.get('training_data')
            
            logger.info(f"Starting model training: {model_type}")
            
            # Simulate model training (replace with actual training logic)
            await asyncio.sleep(5)
            
            logger.info(f"Model training completed: {model_type}")
            
        except Exception as e:
            logger.error(f"Model training task error: {e}")
    
    async def _handle_optimization_task(self, task: Dict[str, Any]):
        """Handle optimization task"""
        try:
            optimization_type = task.get('optimization_type')
            target_systems = task.get('systems', [])
            
            logger.info(f"Starting optimization: {optimization_type}")
            
            # Perform optimization based on type
            if optimization_type == 'performance':
                await self._optimize_system_performance(target_systems)
            elif optimization_type == 'memory':
                await self._optimize_memory_usage(target_systems)
            elif optimization_type == 'accuracy':
                await self._optimize_model_accuracy(target_systems)
            
            logger.info(f"Optimization completed: {optimization_type}")
            
        except Exception as e:
            logger.error(f"Optimization task error: {e}")
    
    async def _optimize_models(self):
        """Continuous model optimization"""
        logger.info("Starting continuous model optimization...")
        
        while True:
            try:
                if self.orchestration_engine:
                    # Get performance metrics
                    metrics = self.orchestration_engine.get_performance_metrics()
                    
                    # Check if optimization is needed
                    avg_performance = metrics.get('average_performance_score', 1.0)
                    if avg_performance < 0.8:
                        logger.info("Performance below threshold, starting optimization...")
                        
                        # Optimize underperforming systems
                        system_status = self.orchestration_engine.get_system_status()
                        for system_name, status in system_status.items():
                            if status['performance_score'] < 0.7:
                                logger.info(f"Optimizing {system_name}...")
                                # Add optimization logic here
                
                await asyncio.sleep(300)  # Optimize every 5 minutes
                
            except Exception as e:
                logger.error(f"Model optimization error: {e}")
                await asyncio.sleep(600)
    
    async def _optimize_system_performance(self, systems: List[str]):
        """Optimize system performance"""
        for system in systems:
            logger.info(f"Optimizing performance for {system}")
            # Add performance optimization logic
            await asyncio.sleep(1)
    
    async def _optimize_memory_usage(self, systems: List[str]):
        """Optimize memory usage"""
        for system in systems:
            logger.info(f"Optimizing memory usage for {system}")
            # Add memory optimization logic
            await asyncio.sleep(1)
    
    async def _optimize_model_accuracy(self, systems: List[str]):
        """Optimize model accuracy"""
        for system in systems:
            logger.info(f"Optimizing accuracy for {system}")
            # Add accuracy optimization logic
            await asyncio.sleep(1)
    
    async def _report_status(self):
        """Report agent status periodically"""
        while True:
            try:
                status_report = {
                    'agent_id': self.agent_id,
                    'status': self.status.status,
                    'uptime': (datetime.now() - self.status.last_activity).total_seconds(),
                    'tasks_completed': self.status.tasks_completed,
                    'errors_count': self.status.errors_count,
                    'performance_score': self.status.performance_score,
                    'capabilities': self.capabilities,
                    'timestamp': datetime.now().isoformat()
                }
                
                # Log status
                logger.info(f"Agent Status: {json.dumps(status_report, indent=2)}")
                
                # Write status to file for other terminals
                status_file = Path('/tmp/auriel-agent-status-aiml.json')
                with open(status_file, 'w') as f:
                    json.dump(status_report, f, indent=2)
                
                await asyncio.sleep(60)  # Report every minute
                
            except Exception as e:
                logger.error(f"Status reporting error: {e}")
                await asyncio.sleep(60)
    
    async def add_task(self, task: Dict[str, Any]):
        """Add task to processing queue"""
        await self.task_queue.put(task)
        logger.info(f"Task added to queue: {task.get('type', 'unknown')}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            'agent_id': self.agent_id,
            'status': self.status.status,
            'last_activity': self.status.last_activity.isoformat(),
            'tasks_completed': self.status.tasks_completed,
            'errors_count': self.status.errors_count,
            'performance_score': self.status.performance_score,
            'capabilities': self.capabilities,
            'queue_size': self.task_queue.qsize(),
            'active_tasks': len(self.active_tasks)
        }
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down AI/ML Engineer Agent...")
        
        self.status.status = "shutting_down"
        
        # Clean up orchestration engine
        if self.orchestration_engine:
            self.orchestration_engine.cleanup()
        
        logger.info("AI/ML Engineer Agent shutdown completed")

async def main():
    """Main execution function"""
    logger.info("Starting AI/ML Engineer Agent...")
    
    agent = AIMLEngineerAgent()
    
    try:
        # Initialize agent
        if await agent.initialize():
            logger.info("Agent initialized successfully")
            
            # Add some sample tasks for testing
            await agent.add_task({
                'type': 'optimization',
                'optimization_type': 'performance',
                'systems': ['ai_orchestration', 'video_processing']
            })
            
            # Run agent
            await agent.run()
        else:
            logger.error("Agent initialization failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Shutdown requested...")
    except Exception as e:
        logger.error(f"Agent execution failed: {e}")
        sys.exit(1)
    finally:
        await agent.shutdown()

if __name__ == "__main__":
    asyncio.run(main())