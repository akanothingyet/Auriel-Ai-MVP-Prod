#!/usr/bin/env python3
"""
Fix Directus health check configuration
"""

import yaml
import json
from pathlib import Path

def fix_directus_health():
    """Fix Directus health check in docker-compose.yml"""
    compose_file = Path("docker-compose.yml")
    
    if not compose_file.exists():
        compose_file = Path("auriel-ai-platform/docker-compose.yml")
    
    if not compose_file.exists():
        print("ERROR: docker-compose.yml not found")
        return False
    
    try:
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        # Fix Directus health check
        if 'services' in config and 'directus' in config['services']:
            config['services']['directus']['healthcheck'] = {
                'test': ['CMD', 'wget', '--no-verbose', '--tries=1', '--spider', 'http://localhost:8055/server/health'],
                'interval': '30s',
                'timeout': '10s',
                'retries': 3,
                'start_period': '40s'
            }
            
            # Also ensure proper environment variables
            if 'environment' not in config['services']['directus']:
                config['services']['directus']['environment'] = {}
            
            config['services']['directus']['environment'].update({
                'ADMIN_EMAIL': '${DIRECTUS_ADMIN_EMAIL:-admin@auriel-ai.com}',
                'ADMIN_PASSWORD': '${DIRECTUS_ADMIN_PASSWORD:-admin123}',
                'DB_CLIENT': 'pg',
                'DB_HOST': 'postgres',
                'DB_PORT': '5432',
                'DB_DATABASE': 'auriel_ai',
                'DB_USER': 'postgres',
                'DB_PASSWORD': 'postgres'
            })
        
        # Write back the fixed configuration
        with open(compose_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)
        
        print("✅ Directus health check fixed")
        print(f"   Updated: {compose_file}")
        
        # Also create a Directus init script
        directus_init = Path("scripts/init-directus.sh")
        directus_init.parent.mkdir(exist_ok=True)
        
        with open(directus_init, 'w') as f:
            f.write("""#!/bin/bash
# Initialize Directus with proper collections

echo "Waiting for Directus to be ready..."
until curl -f http://localhost:8055/server/health > /dev/null 2>&1; do
    sleep 2
done

echo "✅ Directus is ready!"

# Create collections if needed
# This will be handled by the MCP server
""")
        
        directus_init.chmod(0o755)
        return True
        
    except Exception as e:
        print(f"ERROR fixing Directus health: {e}")
        return False

if __name__ == "__main__":
    fix_directus_health()