"""
AI Systems - Modular AI system implementations
==============================================

This package contains all individual AI systems in the Auriel ecosystem.
Each system is designed to be independently loadable, testable, and scalable.

Directory Structure:
    system_01_scene_detection/     - Scene Detection Engine
    system_02_object_detection/    - Object Detection Engine
    system_03_audio_processing/    - Audio Processing Engine
    system_04_subtitle_generation/ - Subtitle Generation Engine
    system_05_video_analysis/      - Video Analysis Engine
    system_06_content_creation/    - Content Creation Engine
    ... (up to system_52)

Each system directory contains:
    - __init__.py                  - Package initialization
    - system_config.yaml          - System configuration and metadata
    - main_engine.py              - Main system implementation
    - models.py                   - Data models and schemas
    - utils.py                    - Utility functions
    - tests/                      - System-specific tests
    - README.md                   - System documentation
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# System directory mapping for easy access
SYSTEM_DIRECTORIES = {
    '01': 'system_01_scene_detection',
    '02': 'system_02_object_detection',
    '03': 'system_03_audio_processing',
    '04': 'system_04_subtitle_generation',
    '05': 'system_05_video_analysis',
    '06': 'system_06_content_creation',
    # Will be expanded to all 52 systems
}

def get_system_path(system_id: str) -> Optional[Path]:
    """
    Get the path to a system directory
    
    Args:
        system_id: ID of the system (e.g., '02')
        
    Returns:
        Path to system directory or None if not found
    """
    if system_id in SYSTEM_DIRECTORIES:
        current_dir = Path(__file__).parent
        return current_dir / SYSTEM_DIRECTORIES[system_id]
    return None

def list_available_systems() -> List[str]:
    """
    List all available system IDs
    
    Returns:
        List of system IDs
    """
    return list(SYSTEM_DIRECTORIES.keys())

def validate_system_structure(system_id: str) -> Dict[str, bool]:
    """
    Validate that a system has the required file structure
    
    Args:
        system_id: ID of the system to validate
        
    Returns:
        Dictionary with validation results
    """
    system_path = get_system_path(system_id)
    if not system_path or not system_path.exists():
        return {'valid': False, 'error': 'System directory not found'}
    
    required_files = [
        'system_config.yaml',
        'main_engine.py',
        '__init__.py'
    ]
    
    validation_results = {'valid': True}
    
    for required_file in required_files:
        file_path = system_path / required_file
        file_exists = file_path.exists()
        validation_results[required_file] = file_exists
        if not file_exists:
            validation_results['valid'] = False
    
    return validation_results