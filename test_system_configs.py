#!/usr/bin/env python3
"""
Quick test script to validate all system configurations are properly formatted
"""

import os
import yaml
import glob
from pathlib import Path

# Valid SystemTypes from ai_system_registry.py
VALID_SYSTEM_TYPES = {
    'video_analysis',
    'audio_processing', 
    'text_processing',
    'visual_intelligence',
    'content_creation',
    'analytics',
    'optimization',
    'infrastructure'
}

def test_system_config(config_file_path):
    """Test if a system configuration is valid"""
    print(f"Testing: {config_file_path}")
    
    try:
        with open(config_file_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        issues = []
        
        # Check required fields
        required_fields = ['system_id', 'name', 'version', 'module_path', 'class_name']
        for field in required_fields:
            if field not in config:
                issues.append(f"Missing required field: {field}")
        
        # Check system_type
        if 'system_type' in config:
            if config['system_type'] not in VALID_SYSTEM_TYPES:
                issues.append(f"Invalid system_type: {config['system_type']} (valid: {VALID_SYSTEM_TYPES})")
        else:
            issues.append("Missing system_type field")
        
        # Check system_id format
        if 'system_id' in config:
            system_id = str(config['system_id']).zfill(2)
            expected_id = os.path.basename(os.path.dirname(config_file_path)).split('_')[1]
            if system_id != expected_id:
                issues.append(f"system_id mismatch: config has {system_id}, directory suggests {expected_id}")
        
        if issues:
            print(f"  ❌ Issues found:")
            for issue in issues:
                print(f"     - {issue}")
            return False
        else:
            print(f"  ✅ Configuration valid")
            return True
            
    except Exception as e:
        print(f"  ❌ Error parsing config: {e}")
        return False

def main():
    """Test all system configurations"""
    print("🧪 System Configuration Validator")
    print("=" * 50)
    
    systems_path = Path("src/backend/systems")
    
    if not systems_path.exists():
        print(f"❌ Systems directory not found: {systems_path}")
        return
    
    # Find all system_config.yaml files
    config_files = glob.glob(str(systems_path / "*/system_config.yaml"))
    
    if not config_files:
        print("❌ No system_config.yaml files found")
        return
    
    print(f"Found {len(config_files)} system configuration files")
    print()
    
    # Test each configuration file
    valid_configs = 0
    for config_file in sorted(config_files):
        if test_system_config(config_file):
            valid_configs += 1
        print()
    
    print("📊 Test Results:")
    print(f"  Valid configurations: {valid_configs}/{len(config_files)}")
    print(f"  Invalid configurations: {len(config_files) - valid_configs}")
    
    if valid_configs == len(config_files):
        print("  🎉 All configurations are valid!")
        print("  Ready to test AI system loading!")
    else:
        print("  ⚠️  Some configurations need fixes")

if __name__ == "__main__":
    main()