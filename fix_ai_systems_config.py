#!/usr/bin/env python3
"""
AI Systems Configuration Fixer
============================================

This script fixes all 52 AI system configuration files to ensure they have the
correct structure and all required fields for successful loading.

Tasks:
1. Add missing system_id fields to existing configs
2. Fix nested structures (system.id -> system_id) 
3. Create missing configs for systems 34, 35, 36, 39, 41, 45, 46, 47, 48
4. Ensure all configs have required fields: system_id, name, system_type, priority, module_path, class_name
"""

import os
import sys
import yaml
import json
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def load_yaml_config(file_path: Path) -> Optional[Dict[str, Any]]:
    """Load YAML configuration file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None

def save_yaml_config(file_path: Path, config: Dict[str, Any]) -> bool:
    """Save YAML configuration file"""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True, indent=2)
        return True
    except Exception as e:
        print(f"Error saving {file_path}: {e}")
        return False

def extract_system_id_from_path(system_path: Path) -> str:
    """Extract system ID from directory path"""
    dir_name = system_path.name
    if dir_name.startswith('system_'):
        # Extract number from system_XX_name format
        parts = dir_name.split('_')
        if len(parts) >= 2:
            return parts[1].zfill(2)  # Ensure 2-digit format
    return "00"

def normalize_system_type(system_type: str) -> str:
    """Normalize system type to valid enum values"""
    type_mapping = {
        'video_analysis': 'video_analysis',
        'audio_processing': 'audio_processing', 
        'text_processing': 'text_processing',
        'visual_intelligence': 'visual_intelligence',
        'content_creation': 'content_creation',
        'analytics': 'analytics',
        'optimization': 'optimization',
        'infrastructure': 'infrastructure'
    }
    return type_mapping.get(system_type.lower(), 'infrastructure')

def guess_system_type_from_path(system_path: Path) -> str:
    """Guess system type from directory path"""
    path_str = str(system_path).lower()
    
    if any(word in path_str for word in ['video', 'scene', 'object', 'motion', 'action']):
        return 'video_analysis'
    elif any(word in path_str for word in ['audio', 'speech', 'music', 'sound']):
        return 'audio_processing'
    elif any(word in path_str for word in ['text', 'subtitle', 'caption', 'transcription']):
        return 'text_processing'
    elif any(word in path_str for word in ['visual', 'image', 'face', 'emotion']):
        return 'visual_intelligence'
    elif any(word in path_str for word in ['content', 'creation', 'generation']):
        return 'content_creation'
    elif any(word in path_str for word in ['analytics', 'intelligence', 'scoring', 'prediction']):
        return 'analytics'
    elif any(word in path_str for word in ['optimization', 'compression', 'export']):
        return 'optimization'
    else:
        return 'infrastructure'

def guess_class_name(system_name: str, system_id: str) -> str:
    """Generate class name from system name"""
    # Convert system name to CamelCase and add Engine suffix
    words = system_name.replace('-', ' ').replace('_', ' ').split()
    class_name = ''.join(word.capitalize() for word in words if word)
    if not class_name.endswith('Engine'):
        class_name += 'Engine'
    return class_name

def fix_existing_config(config_path: Path) -> bool:
    """Fix an existing configuration file"""
    config = load_yaml_config(config_path)
    if not config:
        return False
    
    system_id = extract_system_id_from_path(config_path.parent)
    print(f"Fixing config for system {system_id}: {config_path}")
    
    # Extract system_id from nested structure if needed
    if 'system_id' not in config:
        if 'system' in config and isinstance(config['system'], dict):
            if 'id' in config['system']:
                config['system_id'] = config['system']['id']
                print(f"  - Extracted system_id from nested structure: {config['system_id']}")
            else:
                config['system_id'] = system_id
                print(f"  - Added missing system_id: {system_id}")
        else:
            config['system_id'] = system_id
            print(f"  - Added missing system_id: {system_id}")
    
    # Ensure system_id is properly formatted as 2-digit string
    config['system_id'] = str(config['system_id']).zfill(2)
    
    # Extract or add name
    if 'name' not in config:
        if 'system' in config and isinstance(config['system'], dict) and 'name' in config['system']:
            config['name'] = config['system']['name']
            print(f"  - Extracted name from nested structure: {config['name']}")
        else:
            # Generate name from directory
            dir_name = config_path.parent.name
            config['name'] = dir_name.replace('system_', '').replace(f"{system_id}_", '').replace('_', ' ').title()
            print(f"  - Generated name: {config['name']}")
    
    # Add system_type if missing
    if 'system_type' not in config:
        config['system_type'] = guess_system_type_from_path(config_path.parent)
        print(f"  - Added system_type: {config['system_type']}")
    
    # Add priority if missing
    if 'priority' not in config:
        config['priority'] = 3  # Medium priority as default
        print(f"  - Added priority: {config['priority']}")
    
    # Add module_path if missing
    if 'module_path' not in config:
        system_dir = config_path.parent.name
        config['module_path'] = f'backend.systems.{system_dir}.main_engine'
        print(f"  - Added module_path: {config['module_path']}")
    
    # Add class_name if missing
    if 'class_name' not in config:
        config['class_name'] = guess_class_name(config['name'], system_id)
        print(f"  - Added class_name: {config['class_name']}")
    
    # Add version if missing
    if 'version' not in config:
        config['version'] = '1.0.0'
        print(f"  - Added version: {config['version']}")
    
    # Add description if missing
    if 'description' not in config:
        config['description'] = f"AI system for {config['name'].lower()}"
        print(f"  - Added description: {config['description']}")
    
    # Save the fixed config
    return save_yaml_config(config_path, config)

def create_missing_system(system_id: str, systems_dir: Path) -> bool:
    """Create a missing system configuration and basic structure"""
    system_id_padded = system_id.zfill(2)
    
    # Define system configurations for missing systems
    system_configs = {
        '34': {
            'name': 'Scene Classification Engine',
            'system_type': 'video_analysis',
            'description': 'Intelligent scene classification and environment detection'
        },
        '35': {
            'name': 'Thumbnail Generator Engine', 
            'system_type': 'visual_intelligence',
            'description': 'Automatic thumbnail generation and selection'
        },
        '36': {
            'name': 'Brand Detection Engine',
            'system_type': 'visual_intelligence', 
            'description': 'Brand and logo detection in video content'
        },
        '39': {
            'name': 'Video Processing Engine',
            'system_type': 'video_analysis',
            'description': 'Core video processing and manipulation'
        },
        '41': {
            'name': 'Hashtag Intelligence Engine',
            'system_type': 'analytics',
            'description': 'Intelligent hashtag generation and optimization'
        },
        '45': {
            'name': 'Content Moderation Engine',
            'system_type': 'analytics',
            'description': 'Content safety and moderation analysis'
        },
        '46': {
            'name': 'Trend Analysis Engine',
            'system_type': 'analytics',
            'description': 'Social media trend analysis and prediction'
        },
        '47': {
            'name': 'Engagement Prediction Engine',
            'system_type': 'analytics',
            'description': 'Predict video engagement and performance'
        },
        '48': {
            'name': 'Auto Editing Engine',
            'system_type': 'content_creation',
            'description': 'Automated video editing and post-production'
        }
    }
    
    if system_id_padded not in system_configs:
        print(f"No configuration template for system {system_id_padded}")
        return False
    
    template = system_configs[system_id_padded]
    system_dir_name = f"system_{system_id_padded}_{template['name'].lower().replace(' ', '_').replace('engine', '').strip('_')}"
    system_dir = systems_dir / system_dir_name
    
    print(f"Creating missing system {system_id_padded}: {system_dir}")
    
    # Create directory
    system_dir.mkdir(exist_ok=True)
    
    # Create basic config
    config = {
        'system_id': system_id_padded,
        'name': template['name'],
        'version': '1.0.0',
        'description': template['description'],
        'system_type': template['system_type'],
        'priority': 3,  # Medium priority
        'module_path': f'backend.systems.{system_dir_name}.main_engine',
        'class_name': guess_class_name(template['name'], system_id_padded),
        'requires_gpu': False,
        'dependencies': [],
        'tags': ['auto-generated', 'placeholder'],
        'processing': {
            'timeout': 300,
            'max_retries': 3,
            'batch_size': 1
        },
        'performance': {
            'target_fps': 30,
            'max_memory_mb': 512
        },
        'monitoring': {
            'enable_metrics': True,
            'log_level': 'INFO'
        }
    }
    
    # Save config
    config_path = system_dir / 'system_config.yaml'
    if not save_yaml_config(config_path, config):
        return False
    
    # Create basic __init__.py
    init_path = system_dir / '__init__.py'
    with open(init_path, 'w') as f:
        f.write(f'"""{template["name"]} - System {system_id_padded}"""\n')
    
    # Create basic main_engine.py
    engine_path = system_dir / 'main_engine.py'
    class_name = config['class_name']
    with open(engine_path, 'w') as f:
        f.write(f'''"""
{template["name"]} - System {system_id_padded}
{template["description"]}
"""

import logging
from typing import Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)

class {class_name}:
    """
    {template["name"]}
    
    {template["description"]}
    """
    
    def __init__(self):
        self.system_id = "{system_id_padded}"
        self.name = "{template["name"]}"
        self.is_initialized = False
        self.config = {{}}
        
    async def initialize(self) -> bool:
        """Initialize the {template["name"].lower()}"""
        try:
            logger.info(f"Initializing {{self.name}}")
            
            # TODO: Add initialization logic
            self.is_initialized = True
            
            logger.info(f"{{self.name}} initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize {{self.name}}: {{e}}")
            return False
    
    async def process(self, data: Any) -> Dict[str, Any]:
        """Process input data"""
        if not self.is_initialized:
            raise RuntimeError("Engine not initialized")
        
        try:
            # TODO: Implement processing logic
            return {{
                "system_id": self.system_id,
                "status": "success",
                "message": "Processing not yet implemented",
                "data": {{}}
            }}
            
        except Exception as e:
            logger.error(f"Processing error in {{self.name}}: {{e}}")
            return {{
                "system_id": self.system_id,
                "status": "error", 
                "message": str(e),
                "data": {{}}
            }}
    
    async def health_check(self) -> bool:
        """Check system health"""
        try:
            return self.is_initialized
        except Exception:
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """Get system information"""
        return {{
            "system_id": self.system_id,
            "name": self.name,
            "version": "1.0.0",
            "status": "ready" if self.is_initialized else "not_initialized",
            "description": "{template["description"]}"
        }}
''')
    
    print(f"  - Created system directory: {system_dir}")
    print(f"  - Created config file: {config_path}")
    print(f"  - Created engine file: {engine_path}")
    
    return True

def main():
    """Main function to fix all AI system configurations"""
    print("🔧 AI Systems Configuration Fixer")
    print("=" * 50)
    
    # Find systems directory
    systems_dir = project_root / 'src' / 'backend' / 'systems'
    if not systems_dir.exists():
        print(f"❌ Systems directory not found: {systems_dir}")
        return False
    
    print(f"📁 Systems directory: {systems_dir}")
    
    # Track progress
    fixed_count = 0
    created_count = 0
    total_errors = 0
    
    # Process existing system directories
    print("\n📋 Processing existing systems...")
    for system_dir in sorted(systems_dir.iterdir()):
        if system_dir.is_dir() and system_dir.name.startswith('system_'):
            config_path = system_dir / 'system_config.yaml'
            
            if config_path.exists():
                if fix_existing_config(config_path):
                    fixed_count += 1
                    print(f"  ✅ Fixed: {system_dir.name}")
                else:
                    total_errors += 1
                    print(f"  ❌ Error fixing: {system_dir.name}")
            else:
                print(f"  ⚠️  No config file found: {system_dir.name}")
    
    # Create missing systems
    print("\n🆕 Creating missing systems...")
    missing_systems = ['34', '35', '36', '39', '41', '45', '46', '47', '48']
    
    for system_id in missing_systems:
        if create_missing_system(system_id, systems_dir):
            created_count += 1
            print(f"  ✅ Created: system_{system_id.zfill(2)}")
        else:
            total_errors += 1
            print(f"  ❌ Error creating: system_{system_id.zfill(2)}")
    
    # Summary
    print("\n📊 Summary")
    print("=" * 30)
    print(f"✅ Fixed existing configs: {fixed_count}")
    print(f"🆕 Created missing systems: {created_count}")
    print(f"❌ Errors encountered: {total_errors}")
    
    if total_errors == 0:
        print("\n🎉 All AI system configurations have been successfully fixed!")
        print("   All 52 systems should now be discoverable by the registry.")
    else:
        print(f"\n⚠️  Completed with {total_errors} errors. Please check the output above.")
    
    return total_errors == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)