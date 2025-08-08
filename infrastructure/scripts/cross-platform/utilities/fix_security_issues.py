#!/usr/bin/env python3
"""
Fix security issues by replacing hardcoded credentials with environment variables
"""

import os
import re
from pathlib import Path
from typing import List, Tuple

# Files that need immediate fixing based on the security audit
CRITICAL_FILES = [
    {
        'file': 'desktop-app/test_api.py',
        'status': 'FIXED',
        'note': 'API key moved to environment variable'
    },
    {
        'file': 'scripts/utilities/maintenance/deploy_edge_function.py',
        'status': 'FIXED', 
        'note': 'Personal token moved to environment variable'
    },
    {
        'file': 'scripts/update_dashboard.py',
        'pattern': r'password="postgres"',
        'replacement': 'password=os.getenv("POSTGRES_PASSWORD", "postgres")',
        'status': 'PENDING'
    },
    {
        'file': 'scripts/processing/clip-generation/generate_actual_clips.py',
        'pattern': r'DIRECTUS_PASSWORD = "os\.getenv\(\'LEGACY_ADMIN_PASSWORD\'\)"',
        'replacement': 'DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")',
        'status': 'PENDING'
    },
    {
        'file': 'scripts/processing/clip-generation/generate_clips_simple.py',
        'pattern': r'DIRECTUS_PASSWORD = "os\.getenv\(\'LEGACY_ADMIN_PASSWORD\'\)"',
        'replacement': 'DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")',
        'status': 'PENDING'
    },
    {
        'file': 'scripts/processing/clip-generation/generate_clips_consistent.py',
        'pattern': r'DIRECTUS_PASSWORD = "os\.getenv\(\'LEGACY_ADMIN_PASSWORD\'\)"',
        'replacement': 'DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")',
        'status': 'PENDING'
    },
    {
        'file': 'scripts/processing/video-pipeline/process_video_simple.py',
        'pattern': r'DIRECTUS_PASSWORD = "os\.getenv\(\'LEGACY_ADMIN_PASSWORD\'\)"',
        'replacement': 'DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")',
        'status': 'PENDING'
    },
    {
        'file': 'scripts/processing/video-pipeline/process_uploaded_video.py',
        'pattern': r'DIRECTUS_PASSWORD = "os\.getenv\(\'LEGACY_ADMIN_PASSWORD\'\)"',
        'replacement': 'DIRECTUS_PASSWORD = os.getenv("LEGACY_ADMIN_PASSWORD")',
        'status': 'PENDING'
    },
    {
        'file': 'tests/integration/test_full_pipeline.py',
        'pattern': r'password="os\.getenv\(\'APP_SECRET\'\)"',
        'replacement': 'password=os.getenv("APP_SECRET")',
        'status': 'PENDING'
    }
]

def fix_security_issues():
    """Fix all identified security issues"""
    project_root = Path(__file__).parent.parent
    fixed_count = 0
    
    print("Fixing security issues...")
    
    for issue in CRITICAL_FILES:
        if issue.get('status') == 'FIXED':
            print(f"✅ Already fixed: {issue['file']}")
            continue
            
        file_path = project_root / issue['file']
        if not file_path.exists():
            print(f"⚠️  File not found: {issue['file']}")
            continue
        
        try:
            content = file_path.read_text()
            
            if 'pattern' in issue and 'replacement' in issue:
                # Use regex replacement
                new_content = re.sub(issue['pattern'], issue['replacement'], content)
                
                if new_content != content:
                    file_path.write_text(new_content)
                    print(f"✅ Fixed: {issue['file']}")
                    fixed_count += 1
                else:
                    print(f"⚠️  No match found in: {issue['file']}")
            
        except Exception as e:
            print(f"❌ Error fixing {issue['file']}: {e}")
    
    print(f"\nFixed {fixed_count} files")
    
    # Generate environment variable documentation
    env_vars = """
# Add these to your .env file:

# API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Supabase
SUPABASE_PROJECT_ID=your_project_id_here
SUPABASE_PERSONAL_TOKEN=your_personal_token_here

# Database
POSTGRES_PASSWORD=your_postgres_password_here
APP_SECRET=your_app_secret_here
LEGACY_ADMIN_PASSWORD=your_legacy_admin_password_here
"""
    
    print("\nRequired environment variables:")
    print(env_vars)
    
    # Update .env.template if needed
    env_template_path = project_root / '.env.template'
    if env_template_path.exists():
        current_template = env_template_path.read_text()
        
        # Check if we need to add any missing variables
        missing_vars = []
        if 'ANTHROPIC_API_KEY' not in current_template:
            missing_vars.append('ANTHROPIC_API_KEY=your_anthropic_api_key')
        if 'SUPABASE_PROJECT_ID' not in current_template:
            missing_vars.append('SUPABASE_PROJECT_ID=your_project_id')
        if 'SUPABASE_PERSONAL_TOKEN' not in current_template:
            missing_vars.append('SUPABASE_PERSONAL_TOKEN=your_personal_token')
        
        if missing_vars:
            # Add missing variables to template
            new_template = current_template.rstrip() + '\n\n# Additional API Keys\n' + '\n'.join(missing_vars) + '\n'
            env_template_path.write_text(new_template)
            print(f"\n✅ Updated .env.template with {len(missing_vars)} new variables")

if __name__ == "__main__":
    fix_security_issues()