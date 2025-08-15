#!/usr/bin/env python3
"""
Quick AI System Check
====================
Quick validation of AI system configurations
"""

import yaml
from pathlib import Path
from typing import Dict, List

def check_config_file(config_path: Path) -> Dict[str, any]:
    """Check a single config file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        system_id = extract_system_id(config_path.parent)
        
        # Check required fields
        required_fields = ['system_id', 'name', 'version', 'system_type', 'priority', 'module_path', 'class_name']
        missing_fields = []
        
        for field in required_fields:
            if field not in config:
                missing_fields.append(field)
        
        return {
            'system_id': system_id,
            'config_system_id': config.get('system_id', 'missing'),
            'name': config.get('name', 'missing'),
            'missing_fields': missing_fields,
            'valid': len(missing_fields) == 0,
            'path': str(config_path)
        }
        
    except Exception as e:
        return {
            'system_id': extract_system_id(config_path.parent),
            'error': str(e),
            'valid': False,
            'path': str(config_path)
        }

def extract_system_id(dir_path: Path) -> str:
    """Extract system ID from directory name"""
    dir_name = dir_path.name
    if dir_name.startswith('system_'):
        parts = dir_name.split('_')
        if len(parts) >= 2:
            return parts[1].zfill(2)
    return "00"

def main():
    """Main check function"""
    print("🔍 Quick AI System Configuration Check")
    print("=" * 50)
    
    # Find all config files
    systems_dir = Path('src/backend/systems')
    config_files = list(systems_dir.rglob('system_config.yaml'))
    
    print(f"📁 Found {len(config_files)} configuration files")
    
    # Check each config
    results = []
    valid_count = 0
    
    for config_path in sorted(config_files):
        result = check_config_file(config_path)
        results.append(result)
        
        if result['valid']:
            valid_count += 1
            print(f"✅ {result['system_id']}: {result['name']}")
        else:
            if 'error' in result:
                print(f"❌ {result['system_id']}: ERROR - {result['error']}")
            else:
                print(f"⚠️  {result['system_id']}: Missing fields - {', '.join(result['missing_fields'])}")
    
    print(f"\n📊 Summary:")
    print(f"Total configs found: {len(config_files)}")
    print(f"Valid configs: {valid_count}")
    print(f"Invalid configs: {len(config_files) - valid_count}")
    print(f"Expected total: 52")
    
    # Check for missing systems
    expected_systems = [f"{i:02d}" for i in range(1, 53)]
    found_systems = [r['system_id'] for r in results if r['valid']]
    missing_systems = set(expected_systems) - set(found_systems)
    
    if missing_systems:
        print(f"\n❌ Missing systems: {sorted(missing_systems)}")
    else:
        print(f"\n🎉 All 52 systems have valid configurations!")
    
    return len(missing_systems) == 0 and valid_count >= 52

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)