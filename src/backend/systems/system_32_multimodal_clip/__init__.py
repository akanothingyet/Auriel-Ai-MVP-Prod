"""
System 32: Multimodal CLIP - Vision-Language Understanding
========================================================

This system provides multimodal content understanding using CLIP (Contrastive Language-Image Pre-training).
It enables semantic video search, content description generation, and cross-modal similarity matching.

Key Features:
- Vision-language understanding using OpenAI CLIP
- Semantic video search capabilities  
- Content description generation
- Cross-modal similarity matching
- Frame extraction and analysis
- GPU acceleration when available

Author: Auriel AI Systems
Version: 1.0.0
"""

from .main_engine import MultimodalClipEngine

__version__ = "1.0.0"
__all__ = ["MultimodalClipEngine"]