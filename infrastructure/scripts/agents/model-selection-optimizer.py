#!/usr/bin/env python3
"""
Model Selection Optimizer Agent - Terminal 7
Responsible for token management, model selection, and performance optimization
"""

import asyncio
import logging
import time
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/auriel-ai-status-aiml.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('model-selection-optimizer')

class ModelType(Enum):
    """Types of models available"""
    CLAUDE_SONNET = "claude-sonnet"
    CLAUDE_OPUS = "claude-opus" 
    CLAUDE_HAIKU = "claude-haiku"
    GPT4 = "gpt-4"
    GPT35_TURBO = "gpt-3.5-turbo"
    LOCAL_LLM = "local-llm"

class TaskComplexity(Enum):
    """Task complexity levels"""
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    CRITICAL = "critical"

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    model_type: ModelType
    success_rate: float
    avg_response_time: float
    cost_per_token: float
    quality_score: float
    last_updated: datetime
    usage_count: int

@dataclass
class TokenUsage:
    """Token usage tracking"""
    model_type: ModelType
    tokens_used: int
    cost: float
    timestamp: datetime
    task_type: str

class ModelSelectionOptimizerAgent:
    """Model Selection Optimizer Agent for Terminal 7"""
    
    def __init__(self):
        self.agent_id = "model-selection-optimizer-t7"
        self.status = "initializing"
        self.optimizations_performed = 0
        self.errors_count = 0
        
        # Model performance tracking
        self.model_performance = {}
        self.token_usage_history = []
        self.daily_token_limits = {
            ModelType.CLAUDE_OPUS: 50000,
            ModelType.CLAUDE_SONNET: 100000,
            ModelType.CLAUDE_HAIKU: 200000,
            ModelType.GPT4: 30000,
            ModelType.GPT35_TURBO: 150000
        }
        
        # Current usage tracking
        self.daily_usage = {model: 0 for model in ModelType}
        self.last_usage_reset = datetime.now().date()
        
        # Model selection rules
        self.selection_rules = self._initialize_selection_rules()
        
        # Optimization queue
        self.optimization_queue = asyncio.Queue()
        
        logger.info(f"Model Selection Optimizer Agent {self.agent_id} initialized")
    
    def _initialize_selection_rules(self) -> Dict[str, Any]:
        """Initialize model selection rules"""
        return {
            "complexity_mapping": {
                TaskComplexity.SIMPLE: [ModelType.CLAUDE_HAIKU, ModelType.GPT35_TURBO],
                TaskComplexity.MEDIUM: [ModelType.CLAUDE_SONNET, ModelType.GPT4],
                TaskComplexity.COMPLEX: [ModelType.CLAUDE_OPUS, ModelType.GPT4],
                TaskComplexity.CRITICAL: [ModelType.CLAUDE_OPUS]
            },
            "fallback_chain": {
                ModelType.CLAUDE_OPUS: [ModelType.CLAUDE_SONNET, ModelType.GPT4],
                ModelType.CLAUDE_SONNET: [ModelType.CLAUDE_HAIKU, ModelType.GPT35_TURBO],
                ModelType.CLAUDE_HAIKU: [ModelType.GPT35_TURBO, ModelType.LOCAL_LLM],
                ModelType.GPT4: [ModelType.CLAUDE_SONNET, ModelType.GPT35_TURBO],
                ModelType.GPT35_TURBO: [ModelType.CLAUDE_HAIKU, ModelType.LOCAL_LLM]
            },
            "cost_optimization": {
                "prefer_cheaper_for_simple": True,
                "quality_threshold": 0.8,
                "cost_weight": 0.3,
                "performance_weight": 0.7
            }
        }
    
    async def initialize(self):
        """Initialize the agent and its systems"""
        try:
            self.status = "initializing"
            logger.info("Initializing Model Selection Optimizer Agent...")
            
            # Initialize model performance tracking
            await self._initialize_model_performance()
            
            # Load historical usage data
            await self._load_usage_history()
            
            # Reset daily usage if needed
            self._check_daily_reset()
            
            self.status = "ready"
            logger.info("Model Selection Optimizer Agent initialization completed")
            return True
            
        except Exception as e:
            logger.error(f"Agent initialization failed: {e}")
            self.status = "error" 
            self.errors_count += 1
            return False
    
    async def _initialize_model_performance(self):
        """Initialize model performance metrics"""
        logger.info("Initializing model performance metrics...")
        
        # Initialize with default values
        for model_type in ModelType:
            self.model_performance[model_type] = ModelPerformance(
                model_type=model_type,
                success_rate=0.95,  # Default high success rate
                avg_response_time=2.0,  # Default 2 seconds
                cost_per_token=self._get_default_cost(model_type),
                quality_score=0.85,  # Default quality
                last_updated=datetime.now(),
                usage_count=0
            )
        
        logger.info(f"Initialized performance metrics for {len(self.model_performance)} models")
    
    def _get_default_cost(self, model_type: ModelType) -> float:
        """Get default cost per token for model"""
        cost_mapping = {
            ModelType.CLAUDE_OPUS: 0.00015,    # High-end model
            ModelType.CLAUDE_SONNET: 0.00003,  # Mid-tier model  
            ModelType.CLAUDE_HAIKU: 0.000025,  # Fast model
            ModelType.GPT4: 0.00003,           # Premium model
            ModelType.GPT35_TURBO: 0.000002,   # Efficient model
            ModelType.LOCAL_LLM: 0.0           # Free local model
        }
        return cost_mapping.get(model_type, 0.00005)
    
    async def _load_usage_history(self):
        """Load historical token usage data"""
        try:
            history_file = Path('/tmp/auriel-token-usage-history.json')
            if history_file.exists():
                with open(history_file, 'r') as f:
                    data = json.load(f)
                    
                # Convert back to dataclasses
                for entry in data:
                    usage = TokenUsage(
                        model_type=ModelType(entry['model_type']),
                        tokens_used=entry['tokens_used'],
                        cost=entry['cost'],
                        timestamp=datetime.fromisoformat(entry['timestamp']),
                        task_type=entry['task_type']
                    )
                    self.token_usage_history.append(usage)
                
                logger.info(f"Loaded {len(self.token_usage_history)} usage history entries")
                
                # Calculate daily usage from history
                today = datetime.now().date()
                for usage in self.token_usage_history:
                    if usage.timestamp.date() == today:
                        self.daily_usage[usage.model_type] += usage.tokens_used
            
        except Exception as e:
            logger.warning(f"Could not load usage history: {e}")
    
    def _check_daily_reset(self):
        """Check if daily usage needs to be reset"""
        current_date = datetime.now().date()
        if current_date > self.last_usage_reset:
            logger.info("Resetting daily token usage counters")
            self.daily_usage = {model: 0 for model in ModelType}
            self.last_usage_reset = current_date
    
    async def run(self):
        """Main agent execution loop"""
        logger.info("Starting Model Selection Optimizer Agent main loop...")
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self._optimize_model_selection()),
            asyncio.create_task(self._monitor_usage()),
            asyncio.create_task(self._update_performance_metrics()),
            asyncio.create_task(self._report_status())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Agent execution error: {e}")
            self.errors_count += 1
    
    async def _optimize_model_selection(self):
        """Continuously optimize model selection"""
        logger.info("Starting model selection optimization...")
        
        while True:
            try:
                # Check for optimization tasks
                optimization_task = await self.optimization_queue.get()
                
                task_type = optimization_task.get('type')
                if task_type == 'select_model':
                    await self._handle_model_selection(optimization_task)
                elif task_type == 'update_performance':
                    await self._handle_performance_update(optimization_task)
                elif task_type == 'analyze_usage':
                    await self._handle_usage_analysis(optimization_task)
                
                self.optimizations_performed += 1
                
            except Exception as e:
                logger.error(f"Model selection optimization error: {e}")
                self.errors_count += 1
                await asyncio.sleep(10)
    
    async def _handle_model_selection(self, task: Dict[str, Any]):
        """Handle model selection request"""
        try:
            task_complexity = TaskComplexity(task.get('complexity', 'medium'))
            task_description = task.get('description', '')
            budget_priority = task.get('budget_priority', False)
            
            # Get suitable models for complexity
            suitable_models = self.selection_rules['complexity_mapping'][task_complexity]
            
            # Filter by availability (not over daily limit)
            available_models = []
            for model in suitable_models:
                remaining_tokens = self.daily_token_limits[model] - self.daily_usage[model]
                if remaining_tokens > 1000:  # Minimum threshold
                    available_models.append(model)
            
            if not available_models:
                # Use fallback models
                logger.warning(f"No suitable models available for {task_complexity}, using fallbacks")
                available_models = suitable_models  # Use anyway, might go over limit
            
            # Select best model based on performance and cost
            selected_model = self._select_best_model(
                available_models, 
                budget_priority,
                task_description
            )
            
            logger.info(f"Selected model {selected_model.value} for {task_complexity.value} task")
            
            # Record the selection
            await self._record_model_selection(selected_model, task)
            
        except Exception as e:
            logger.error(f"Model selection error: {e}")
    
    def _select_best_model(self, models: List[ModelType], budget_priority: bool, task_description: str) -> ModelType:
        """Select the best model from available options"""
        if not models:
            return ModelType.CLAUDE_HAIKU  # Default fallback
        
        if len(models) == 1:
            return models[0]
        
        # Calculate scores for each model
        model_scores = {}
        
        for model in models:
            performance = self.model_performance[model]
            
            if budget_priority:
                # Prioritize cost efficiency
                cost_score = 1.0 - (performance.cost_per_token / 0.00015)  # Normalize to highest cost
                quality_score = performance.quality_score * performance.success_rate
                total_score = (cost_score * 0.7) + (quality_score * 0.3)
            else:
                # Prioritize quality and performance
                quality_score = performance.quality_score * performance.success_rate
                speed_score = 1.0 - (performance.avg_response_time / 10.0)  # Normalize to 10s max
                cost_score = 1.0 - (performance.cost_per_token / 0.00015)
                total_score = (quality_score * 0.5) + (speed_score * 0.3) + (cost_score * 0.2)
            
            model_scores[model] = total_score
        
        # Select model with highest score
        best_model = max(model_scores, key=model_scores.get)
        
        logger.info(f"Model scores: {[(m.value, f'{s:.3f}') for m, s in model_scores.items()]}")
        
        return best_model
    
    async def _record_model_selection(self, model: ModelType, task: Dict[str, Any]):
        """Record model selection for tracking"""
        # This would integrate with actual usage tracking
        logger.info(f"Recording selection of {model.value} for task type: {task.get('type', 'unknown')}")
    
    async def _handle_performance_update(self, task: Dict[str, Any]):
        """Handle performance metric update"""
        try:
            model_type = ModelType(task['model'])
            performance_data = task['performance']
            
            # Update performance metrics
            if model_type in self.model_performance:
                perf = self.model_performance[model_type]
                
                # Update with weighted average (favor recent data)
                weight = 0.3  # Weight for new data
                
                if 'success_rate' in performance_data:
                    perf.success_rate = (1 - weight) * perf.success_rate + weight * performance_data['success_rate']
                
                if 'response_time' in performance_data:
                    perf.avg_response_time = (1 - weight) * perf.avg_response_time + weight * performance_data['response_time']
                
                if 'quality_score' in performance_data:
                    perf.quality_score = (1 - weight) * perf.quality_score + weight * performance_data['quality_score']
                
                perf.usage_count += 1
                perf.last_updated = datetime.now()
                
                logger.info(f"Updated performance metrics for {model_type.value}")
        
        except Exception as e:
            logger.error(f"Performance update error: {e}")
    
    async def _handle_usage_analysis(self, task: Dict[str, Any]):
        """Handle usage analysis request"""
        try:
            analysis_type = task.get('analysis_type', 'daily')
            
            if analysis_type == 'daily':
                await self._analyze_daily_usage()
            elif analysis_type == 'cost_efficiency':
                await self._analyze_cost_efficiency()
            elif analysis_type == 'performance_trends':
                await self._analyze_performance_trends()
            
        except Exception as e:
            logger.error(f"Usage analysis error: {e}")
    
    async def _analyze_daily_usage(self):
        """Analyze daily token usage patterns"""
        self._check_daily_reset()
        
        logger.info("=== Daily Usage Analysis ===")
        total_usage = 0
        total_cost = 0.0
        
        for model_type, usage in self.daily_usage.items():
            if usage > 0:
                cost = usage * self.model_performance[model_type].cost_per_token
                limit = self.daily_token_limits[model_type]
                utilization = (usage / limit) * 100
                
                logger.info(f"{model_type.value}: {usage:,} tokens ({utilization:.1f}% of limit), ${cost:.4f}")
                
                total_usage += usage
                total_cost += cost
        
        logger.info(f"Total daily usage: {total_usage:,} tokens, ${total_cost:.4f}")
    
    async def _analyze_cost_efficiency(self):
        """Analyze cost efficiency of model selections"""
        if not self.token_usage_history:
            logger.info("No usage history available for cost analysis")
            return
        
        # Analyze last 7 days
        cutoff_date = datetime.now() - timedelta(days=7)
        recent_usage = [u for u in self.token_usage_history if u.timestamp > cutoff_date]
        
        if not recent_usage:
            logger.info("No recent usage data for analysis")
            return
        
        logger.info("=== Cost Efficiency Analysis (Last 7 Days) ===")
        
        model_costs = {}
        model_tokens = {}
        
        for usage in recent_usage:
            model = usage.model_type
            if model not in model_costs:
                model_costs[model] = 0.0
                model_tokens[model] = 0
            
            model_costs[model] += usage.cost
            model_tokens[model] += usage.tokens_used
        
        for model in model_costs:
            avg_cost_per_token = model_costs[model] / model_tokens[model] if model_tokens[model] > 0 else 0
            logger.info(f"{model.value}: {model_tokens[model]:,} tokens, ${model_costs[model]:.4f} "
                       f"(${avg_cost_per_token:.6f}/token)")
    
    async def _analyze_performance_trends(self):
        """Analyze performance trends over time"""
        logger.info("=== Performance Trends Analysis ===")
        
        for model_type, performance in self.model_performance.items():
            logger.info(f"{model_type.value}:")
            logger.info(f"  Success Rate: {performance.success_rate:.2%}")
            logger.info(f"  Avg Response Time: {performance.avg_response_time:.2f}s")
            logger.info(f"  Quality Score: {performance.quality_score:.2f}")
            logger.info(f"  Usage Count: {performance.usage_count}")
            logger.info(f"  Last Updated: {performance.last_updated}")
    
    async def _monitor_usage(self):
        """Monitor token usage and alert on limits"""
        while True:
            try:
                self._check_daily_reset()
                
                # Check for usage alerts
                for model_type, usage in self.daily_usage.items():
                    limit = self.daily_token_limits[model_type]
                    utilization = (usage / limit) * 100
                    
                    if utilization > 90:
                        logger.warning(f"HIGH USAGE ALERT: {model_type.value} at {utilization:.1f}% "
                                     f"({usage:,}/{limit:,} tokens)")
                    elif utilization > 75:
                        logger.info(f"Usage notification: {model_type.value} at {utilization:.1f}%")
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Usage monitoring error: {e}")
                await asyncio.sleep(300)
    
    async def _update_performance_metrics(self):
        """Periodically update performance metrics"""
        while True:
            try:
                # Simulate performance metric updates
                # In real implementation, this would collect actual metrics
                
                for model_type in self.model_performance:
                    # Simulate small random variations in performance
                    import random
                    
                    perf = self.model_performance[model_type]
                    
                    # Small random adjustments (realistic drift)
                    perf.success_rate = max(0.8, min(1.0, perf.success_rate + random.uniform(-0.01, 0.01)))
                    perf.avg_response_time = max(0.5, perf.avg_response_time + random.uniform(-0.1, 0.1))
                    perf.quality_score = max(0.7, min(1.0, perf.quality_score + random.uniform(-0.02, 0.02)))
                
                await asyncio.sleep(1800)  # Update every 30 minutes
                
            except Exception as e:
                logger.error(f"Performance metrics update error: {e}")
                await asyncio.sleep(1800)
    
    async def _report_status(self):
        """Report agent status periodically"""
        while True:
            try:
                # Calculate total daily usage and cost
                total_tokens = sum(self.daily_usage.values())
                total_cost = sum(
                    usage * self.model_performance[model].cost_per_token 
                    for model, usage in self.daily_usage.items()
                )
                
                status_report = {
                    'agent_id': self.agent_id,
                    'status': self.status,
                    'optimizations_performed': self.optimizations_performed,
                    'errors_count': self.errors_count,
                    'daily_token_usage': {model.value: usage for model, usage in self.daily_usage.items()},
                    'total_daily_tokens': total_tokens,
                    'total_daily_cost': total_cost,
                    'model_performance': {
                        model.value: {
                            'success_rate': perf.success_rate,
                            'avg_response_time': perf.avg_response_time,
                            'quality_score': perf.quality_score,
                            'usage_count': perf.usage_count
                        }
                        for model, perf in self.model_performance.items()
                    },
                    'timestamp': datetime.now().isoformat()
                }
                
                logger.info(f"Model Optimizer Status: {self.optimizations_performed} optimizations, "
                          f"{total_tokens:,} tokens used today (${total_cost:.4f})")
                
                # Write status to file
                status_file = Path('/tmp/auriel-agent-status-model-optimizer.json')
                with open(status_file, 'w') as f:
                    json.dump(status_report, f, indent=2)
                
                await asyncio.sleep(60)  # Report every minute
                
            except Exception as e:
                logger.error(f"Status reporting error: {e}")
                await asyncio.sleep(60)
    
    async def add_optimization_task(self, task: Dict[str, Any]):
        """Add optimization task to queue"""
        await self.optimization_queue.put(task)
        logger.info(f"Added optimization task: {task.get('type', 'unknown')}")
    
    async def record_token_usage(self, model_type: ModelType, tokens_used: int, task_type: str):
        """Record token usage"""
        cost = tokens_used * self.model_performance[model_type].cost_per_token
        
        usage = TokenUsage(
            model_type=model_type,
            tokens_used=tokens_used,
            cost=cost,
            timestamp=datetime.now(),
            task_type=task_type
        )
        
        self.token_usage_history.append(usage)
        self.daily_usage[model_type] += tokens_used
        
        logger.info(f"Recorded usage: {model_type.value} - {tokens_used:,} tokens (${cost:.4f})")
        
        # Save usage history periodically
        if len(self.token_usage_history) % 10 == 0:
            await self._save_usage_history()
    
    async def _save_usage_history(self):
        """Save token usage history to file"""
        try:
            history_file = Path('/tmp/auriel-token-usage-history.json')
            
            # Convert to JSON-serializable format
            data = []
            for usage in self.token_usage_history[-1000:]:  # Keep last 1000 entries
                data.append({
                    'model_type': usage.model_type.value,
                    'tokens_used': usage.tokens_used,
                    'cost': usage.cost,
                    'timestamp': usage.timestamp.isoformat(),
                    'task_type': usage.task_type
                })
            
            with open(history_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save usage history: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        total_tokens = sum(self.daily_usage.values())
        total_cost = sum(
            usage * self.model_performance[model].cost_per_token 
            for model, usage in self.daily_usage.items()
        )
        
        return {
            'agent_id': self.agent_id,
            'status': self.status,
            'optimizations_performed': self.optimizations_performed,
            'errors_count': self.errors_count,
            'daily_token_usage': total_tokens,
            'daily_cost': total_cost,
            'queue_size': self.optimization_queue.qsize()
        }
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Model Selection Optimizer Agent...")
        
        self.status = "shutting_down"
        
        # Save final usage history
        await self._save_usage_history()
        
        logger.info("Model Selection Optimizer Agent shutdown completed")

async def main():
    """Main execution function"""
    logger.info("Starting Model Selection Optimizer Agent...")
    
    agent = ModelSelectionOptimizerAgent()
    
    try:
        # Initialize agent
        if await agent.initialize():
            logger.info("Agent initialized successfully")
            
            # Add some sample optimization tasks
            await agent.add_optimization_task({
                'type': 'analyze_usage',
                'analysis_type': 'daily'
            })
            
            await agent.add_optimization_task({
                'type': 'select_model',
                'complexity': 'medium',
                'description': 'Video processing optimization',
                'budget_priority': False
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