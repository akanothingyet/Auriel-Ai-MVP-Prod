"""
Core ML Infrastructure
=====================

Base classes and interfaces for the Auriel AI learning system.
"""

from .base_model import BaseModel
from .interfaces import ModelInterface, TrainingInterface, InferenceInterface
from .pipelines import TrainingPipeline, InferencePipeline
from .gpu_manager import GPUManager

__all__ = [
    'BaseModel',
    'ModelInterface',
    'TrainingInterface',
    'InferenceInterface',
    'TrainingPipeline',
    'InferencePipeline',
    'GPUManager'
]