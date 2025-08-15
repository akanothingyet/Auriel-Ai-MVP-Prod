#!/usr/bin/env python3
"""
Batch Config Fixer - Fix all AI system configurations systematically
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, Any, List

# Configuration data for systems that need required fields added
SYSTEM_TEMPLATES = {
    # Systems that need to be created from scratch
    '34': {'name': 'Scene Classification Engine', 'type': 'video_analysis', 'desc': 'Intelligent scene classification and environment detection'},
    '35': {'name': 'Thumbnail Generator Engine', 'type': 'visual_intelligence', 'desc': 'Automatic thumbnail generation and selection'},
    '36': {'name': 'Brand Detection Engine', 'type': 'visual_intelligence', 'desc': 'Brand and logo detection in video content'},
    '45': {'name': 'Content Moderation Engine', 'type': 'analytics', 'desc': 'Content safety and moderation analysis'},
    '46': {'name': 'Trend Analysis Engine', 'type': 'analytics', 'desc': 'Social media trend analysis and prediction'},
    '47': {'name': 'Engagement Prediction Engine', 'type': 'analytics', 'desc': 'Predict video engagement and performance'},
    '48': {'name': 'Auto Editing Engine', 'type': 'content_creation', 'desc': 'Automated video editing and post-production'}
}

def load_yaml_safe(file_path: Path) -> Dict[str, Any]:
    """Load YAML file safely"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return {}

def save_yaml_safe(file_path: Path, data: Dict[str, Any]) -> bool:
    """Save YAML file safely"""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True, indent=2, sort_keys=False)
        return True
    except Exception as e:
        print(f"Error saving {file_path}: {e}")
        return False

def extract_system_id(dir_path: Path) -> str:
    """Extract system ID from directory name"""
    dir_name = dir_path.name
    if dir_name.startswith('system_'):
        parts = dir_name.split('_')
        if len(parts) >= 2:
            return parts[1].zfill(2)
    return "00"

def guess_system_type(name: str, path: str) -> str:
    """Guess system type from name and path"""
    combined = (name + " " + path).lower()
    
    if any(word in combined for word in ['video', 'scene', 'object', 'motion', 'action', 'detection']):
        return 'video_analysis'
    elif any(word in combined for word in ['audio', 'speech', 'music', 'sound']):
        return 'audio_processing'
    elif any(word in combined for word in ['text', 'subtitle', 'caption', 'transcription', 'extraction']):
        return 'text_processing'
    elif any(word in combined for word in ['visual', 'image', 'face', 'emotion', 'color']):
        return 'visual_intelligence'
    elif any(word in combined for word in ['content', 'creation', 'generation']):
        return 'content_creation'
    elif any(word in combined for word in ['analytics', 'intelligence', 'scoring', 'prediction', 'pattern', 'quality']):
        return 'analytics'
    elif any(word in combined for word in ['optimization', 'compression', 'export', 'performance']):
        return 'optimization'
    else:
        return 'infrastructure'

def generate_class_name(system_name: str) -> str:
    """Generate class name from system name"""
    # Remove common suffixes and split
    name = system_name.replace(' Engine', '').replace(' System', '')
    words = name.replace('-', ' ').replace('_', ' ').split()
    class_name = ''.join(word.capitalize() for word in words if word)
    return class_name + 'Engine'

def fix_config_structure(config: Dict[str, Any], system_id: str, dir_path: Path) -> Dict[str, Any]:
    """Fix the config structure to have all required top-level fields"""
    
    # Extract system_id from various nested locations
    if 'system_id' not in config:
        extracted_id = None
        
        # Check nested system.id
        if 'system' in config and isinstance(config['system'], dict):
            extracted_id = config['system'].get('id')
            
        # Check system_info.id
        elif 'system_info' in config and isinstance(config['system_info'], dict):
            extracted_id = config['system_info'].get('id')
            
        config['system_id'] = extracted_id or system_id
    
    # Ensure system_id is properly formatted
    config['system_id'] = str(config['system_id']).zfill(2)
    
    # Extract or generate name
    if 'name' not in config:
        name = None
        if 'system' in config and isinstance(config['system'], dict):
            name = config['system'].get('name')
        elif 'system_info' in config and isinstance(config['system_info'], dict):
            name = config['system_info'].get('name')
        
        if not name:
            # Generate from directory name
            name = dir_path.name.replace('system_', '').replace(f"{system_id}_", '').replace('_', ' ').title()
        
        config['name'] = name
    
    # Add version if missing
    if 'version' not in config:
        version = None
        if 'system' in config and isinstance(config['system'], dict):
            version = config['system'].get('version')
        elif 'system_info' in config and isinstance(config['system_info'], dict):
            version = config['system_info'].get('version')
        config['version'] = version or '1.0.0'
    
    # Add description if missing
    if 'description' not in config:
        desc = None
        if 'system' in config and isinstance(config['system'], dict):
            desc = config['system'].get('description')
        elif 'system_info' in config and isinstance(config['system_info'], dict):
            desc = config['system_info'].get('description')
        config['description'] = desc or f"AI system for {config['name'].lower()}"
    
    # Add system_type if missing
    if 'system_type' not in config:
        sys_type = None
        if 'system' in config and isinstance(config['system'], dict):
            sys_type = config['system'].get('type')
        elif 'system_info' in config and isinstance(config['system_info'], dict):
            sys_type = config['system_info'].get('type')
        
        config['system_type'] = sys_type or guess_system_type(config['name'], str(dir_path))
    
    # Add priority if missing
    if 'priority' not in config:
        config['priority'] = 3  # Medium priority default
    
    # Add module_path if missing
    if 'module_path' not in config:
        config['module_path'] = f"backend.systems.{dir_path.name}.main_engine"
    
    # Add class_name if missing
    if 'class_name' not in config:
        config['class_name'] = generate_class_name(config['name'])
    
    return config

def create_missing_system(system_id: str, systems_dir: Path) -> bool:
    """Create a completely missing system"""
    if system_id not in SYSTEM_TEMPLATES:
        print(f"No template for system {system_id}")
        return False
    
    template = SYSTEM_TEMPLATES[system_id]
    system_dir_name = f"system_{system_id}_{template['name'].lower().replace(' ', '_').replace('_engine', '')}"
    system_dir = systems_dir / system_dir_name
    
    print(f"Creating system {system_id}: {system_dir}")
    system_dir.mkdir(exist_ok=True)
    
    # Create config
    config = {
        'system_id': system_id,
        'name': template['name'],
        'version': '1.0.0',
        'description': template['desc'],
        'system_type': template['type'],
        'priority': 3,
        'module_path': f'backend.systems.{system_dir_name}.main_engine',
        'class_name': generate_class_name(template['name']),
        'requires_gpu': False,
        'tags': ['auto-generated'],
        'processing': {
            'timeout': 300,
            'batch_size': 1,
        },
        'monitoring': {
            'enable_metrics': True,
            'log_level': 'INFO'
        }
    }
    
    # Save config
    config_path = system_dir / 'system_config.yaml'
    if not save_yaml_safe(config_path, config):
        return False
    
    # Create __init__.py
    with open(system_dir / '__init__.py', 'w') as f:
        f.write(f'"""{template["name"]} - System {system_id}"""\n')
    
    # Create main_engine.py
    class_name = config['class_name']
    with open(system_dir / 'main_engine.py', 'w') as f:
        f.write(f'''"""
{template["name"]} - System {system_id}
{template["desc"]}
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class {class_name}:
    """
    {template["name"]}
    {template["desc"]}
    """
    
    def __init__(self):
        self.system_id = "{system_id}"
        self.name = "{template["name"]}"
        self.is_initialized = False
        
    async def initialize(self) -> bool:
        """Initialize the engine"""
        try:
            logger.info(f"Initializing {{self.name}}")
            self.is_initialized = True
            return True
        except Exception as e:
            logger.error(f"Failed to initialize {{self.name}}: {{e}}")
            return False
    
    async def process(self, data: Any) -> Dict[str, Any]:
        """Process input data"""
        if not self.is_initialized:
            raise RuntimeError("Engine not initialized")
        
        return {{
            "system_id": self.system_id,
            "status": "success",
            "message": "Processing placeholder - implementation needed",
            "data": {{}}
        }}
    
    async def health_check(self) -> bool:
        """Check system health"""
        return self.is_initialized
''')
    
    print(f"  ✅ Created {system_dir_name}")
    return True

def main():
    """Main execution function"""
    print("🔧 AI Systems Configuration Batch Fixer")
    print("=" * 50)
    
    project_root = Path(__file__).parent
    systems_dir = project_root / 'src' / 'backend' / 'systems'
    
    if not systems_dir.exists():
        print(f"❌ Systems directory not found: {systems_dir}")
        return False
    
    fixed_count = 0
    created_count = 0
    errors = 0
    
    # Process existing systems
    print("\n📋 Fixing existing system configs...")
    config_files = list(systems_dir.rglob("system_config.yaml"))
    
    for config_path in config_files:
        system_dir = config_path.parent
        system_id = extract_system_id(system_dir)
        
        try:
            print(f"Processing system {system_id}: {system_dir.name}")
            
            # Load current config
            config = load_yaml_safe(config_path)
            if not config:
                continue
                
            # Fix structure
            fixed_config = fix_config_structure(config, system_id, system_dir)
            
            # Save fixed config
            if save_yaml_safe(config_path, fixed_config):
                fixed_count += 1
                print(f"  ✅ Fixed system {system_id}")
            else:
                errors += 1
                print(f"  ❌ Failed to save system {system_id}")
                
        except Exception as e:
            errors += 1
            print(f"  ❌ Error processing system {system_id}: {e}")
    
    # Create missing systems
    print("\n🆕 Creating missing systems...")
    for system_id in SYSTEM_TEMPLATES.keys():
        if create_missing_system(system_id, systems_dir):
            created_count += 1
        else:
            errors += 1
    
    # Summary
    print(f"\n📊 Summary:")
    print(f"✅ Fixed configs: {fixed_count}")
    print(f"🆕 Created systems: {created_count}")
    print(f"❌ Errors: {errors}")
    
    if errors == 0:
        print("\n🎉 All systems successfully processed!")
    
    return errors == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)