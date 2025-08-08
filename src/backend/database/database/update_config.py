"""
Update Supabase Configuration Script
This script updates all configuration files to point to the new Supabase instance
"""

import os
import sys
import json
import re

def update_env_file(filepath, new_url, new_anon_key, new_service_key=None):
    """Update .env file with new Supabase credentials"""
    
    if not os.path.exists(filepath):
        print(f"Warning: {filepath} not found")
        return
    
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Update Supabase URL
    content = re.sub(
        r'SUPABASE_URL=.*',
        f'SUPABASE_URL={new_url}',
        content
    )
    
    # Update Anon Key
    content = re.sub(
        r'SUPABASE_ANON_KEY=.*',
        f'SUPABASE_ANON_KEY={new_anon_key}',
        content
    )
    
    # Update Service Key if provided
    if new_service_key:
        content = re.sub(
            r'SUPABASE_SERVICE_ROLE_KEY=.*',
            f'SUPABASE_SERVICE_ROLE_KEY={new_service_key}',
            content
        )
    
    with open(filepath, 'w') as f:
        f.write(content)
    
    print(f"✓ Updated {filepath}")

def main():
    print("Supabase Configuration Update Script")
    print("=" * 50)
    
    # Get new Supabase credentials
    print("\nEnter your new Supabase credentials:")
    new_url = input("Supabase URL (https://xxxxx.supabase.co): ").strip()
    new_anon_key = input("Supabase Anon Key: ").strip()
    new_service_key = input("Supabase Service Role Key (optional, press Enter to skip): ").strip()
    
    if not new_url or not new_anon_key:
        print("Error: URL and Anon Key are required!")
        return
    
    # Find project root
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    
    print(f"\nProject root: {project_root}")
    
    # Update all .env files
    env_files = [
        os.path.join(project_root, '.env'),
        os.path.join(project_root, '.env.local'),
        os.path.join(project_root, 'mcp-server', '.env'),
        os.path.join(project_root, 'src', '.env'),
    ]
    
    for env_file in env_files:
        update_env_file(env_file, new_url, new_anon_key, new_service_key)
    
    print("\n✅ Configuration update complete!")
    print("\nNext steps:")
    print("1. Run the SQL scripts in your new Supabase dashboard")
    print("2. Test the connection with: python test_simple_connection.py")
    print("3. Restart any running services")

if __name__ == "__main__":
    main()