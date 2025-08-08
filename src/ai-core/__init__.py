"""
Auriel AI Core - AI Systems Interface
=====================================

Base interfaces and orchestration for all 52 AI systems.
Currently supports 4 production systems with roadmap to 48 additional systems.

Structure:
- production/: 4 active AI systems (Whisper, Subtitles, Clips, Video)
- development/: 48 future systems organized by tier
- orchestrator.py: Central system coordinator
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class SystemInfo:
    """Information about an AI system"""
    name: str
    version: str
    description: str
    tier: str
    dependencies: list
    status: str


@dataclass
class HealthStatus:
    """Health status of an AI system"""
    healthy: bool
    message: str
    last_check: str


@dataclass
class SystemMetrics:
    """Performance metrics for an AI system"""
    processing_time_avg: float
    memory_usage: float
    cpu_usage: float
    success_rate: float
    total_processed: int


class BaseAISystem(ABC):
    """Base interface all AI systems must implement"""
    
    @abstractmethod
    async def process(self, input_data: Dict) -> Dict:
        """Process input and return results"""
        pass
        
    @abstractmethod
    def get_info(self) -> SystemInfo:
        """Return system information"""
        pass
        
    @abstractmethod
    def health_check(self) -> HealthStatus:
        """Check system health"""
        pass
        
    @abstractmethod
    def get_metrics(self) -> SystemMetrics:
        """Return performance metrics"""
        pass