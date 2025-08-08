#!/usr/bin/env python3
"""
Automatically remove hardcoded credentials from Auriel AI MVP codebase
"""

import os
import re
import json
import shutil
from pathlib import Path
from datetime import datetime

# Credential mappings
CREDENTIAL_MAPPINGS = {
    "admin@auriel-ai.com": "${ADMIN_EMAIL}",
    "Admin@2024!Secure#Pass": "${ADMIN_PASSWORD}",
    "akanothingyet@gmail.com": "${LEGACY_ADMIN_EMAIL}",
    "@Rabbitt23": "${LEGACY_ADMIN_PASSWORD}",
    "auriel2024": "${DB_PASSWORD}",
    "AurielAI2024": "${APP_SECRET}",
    "Supa@2024!Secure#Db": "${SUPABASE_DB_PASSWORD}",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0": "${SUPABASE_ANON_KEY}",
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImV4cCI6MTk4MzgxMjk5Nn0.EGIM96RAZx35lJzdJsyH-qQwv8Hdp7fsn3W0YpN81IU": "${SUPABASE_SERVICE_ROLE_KEY}",
    "4yJjfCPS6Wwm4moiwX-9VpSqpth6CNs5": "${JWT_SECRET}",
    "auriel_admin": "${MINIO_ROOT_USER}",
    "auriel_secure_password": "${MINIO_ROOT_PASSWORD}",
    "minioadmin": "${MINIO_DEFAULT_USER}",
}

def get_replacement_for_file_type(filepath, credential, replacement):
    """Get appropriate replacement based on file type"""
    ext = Path(filepath).suffix.lower()
    filename = Path(filepath).name
    
    # Environment files - use direct substitution
    if '.env' in filename:
        return replacement.replace('${', '').replace('}', '')
    
    # TypeScript/JavaScript - use process.env
    if ext in ['.ts', '.js', '.tsx', '.jsx']:
        var_name = replacement.replace('${', '').replace('}', '')
        return f"process.env.{var_name}!"
    
    # Python - use os.getenv
    if ext == '.py':
        var_name = replacement.replace('${', '').replace('}', '')
        return f"os.getenv('{var_name}')"
    
    # Shell scripts - use ${VAR}
    if ext in ['.sh', '.bash']:
        return replacement
    
    # YAML/JSON - use ${VAR} or placeholder
    if ext in ['.yml', '.yaml', '.json']:
        # For URLs containing credentials
        if 'postgresql://' in credential or 'postgres://' in credential:
            return "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}"
        return replacement
    
    # Markdown - use placeholder
    if ext == '.md':
        return replacement
    
    # Default
    return replacement

def backup_file(filepath):
    """Create a backup of the file"""
    backup_dir = Path('credential-removal-backup')
    backup_dir.mkdir(exist_ok=True)
    
    relative_path = Path(filepath).relative_to(Path.cwd())
    backup_path = backup_dir / relative_path
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    
    shutil.copy2(filepath, backup_path)
    return backup_path

def process_file(filepath, dry_run=False):
    """Process a single file to remove credentials"""
    changes_made = False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Replace each credential
        for credential, env_var in CREDENTIAL_MAPPINGS.items():
            if credential in content:
                replacement = get_replacement_for_file_type(filepath, credential, env_var)
                content = content.replace(credential, replacement)
                changes_made = True
        
        # Additional patterns for connection strings
        # PostgreSQL URLs
        postgres_pattern = r'postgresql://[^:]+:([^@]+)@[^/]+/\w+'
        if re.search(postgres_pattern, content):
            content = re.sub(
                postgres_pattern,
                'postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}',
                content
            )
            changes_made = True
        
        if changes_made and not dry_run:
            # Backup original file
            backup_file(filepath)
            
            # Write updated content
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
        
        return changes_made
        
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

def main():
    print("🔒 Auriel AI Credential Removal Tool")
    print("====================================\n")
    
    # Load scan results
    if not Path('credential_scan_results.json').exists():
        print("❌ No scan results found. Run scan-credentials.py first!")
        return
    
    with open('credential_scan_results.json', 'r') as f:
        findings = json.load(f)
    
    # Get unique files
    files_to_process = list(set(f['file'] for f in findings))
    
    print(f"Found {len(files_to_process)} files to process")
    
    # Auto-proceed for automation
    print("\nProceeding with automatic removal...")
    
    # Create backup directory with timestamp
    backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = Path(f'credential-removal-backup-{backup_timestamp}')
    backup_dir.mkdir(exist_ok=True)
    
    print(f"\nCreating backups in: {backup_dir}")
    
    # Process files
    success_count = 0
    for filepath in files_to_process:
        if process_file(filepath):
            success_count += 1
            print(f"✅ Processed: {filepath}")
        else:
            print(f"❌ Failed: {filepath}")
    
    print(f"\n✅ Successfully processed {success_count}/{len(files_to_process)} files")
    
    # Create environment template
    env_template = """# Auriel AI Environment Variables
# Copy this to .env and fill with your actual values

# Admin Credentials
ADMIN_EMAIL=your-admin-email@example.com
ADMIN_PASSWORD=your-secure-admin-password
LEGACY_ADMIN_EMAIL=legacy-admin@example.com
LEGACY_ADMIN_PASSWORD=legacy-admin-password

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=auriel_ai_db
DB_USER=postgres
DB_PASSWORD=your-database-password
DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}

# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key-here
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
SUPABASE_DB_PASSWORD=your-supabase-db-password

# Security
JWT_SECRET=your-jwt-secret-here
APP_SECRET=your-app-secret-here

# MinIO Configuration
MINIO_ROOT_USER=your-minio-user
MINIO_ROOT_PASSWORD=your-minio-password
MINIO_DEFAULT_USER=minioadmin
"""
    
    with open('.env.template', 'w') as f:
        f.write(env_template)
    
    print("\n📄 Created .env.template")
    print("\n🎯 Next steps:")
    print("1. Create .env from .env.template with actual values")
    print("2. Test all services to ensure they work")
    print("3. Commit the changes (excluding .env files)")
    print("4. ROTATE ALL CREDENTIALS IMMEDIATELY!")

if __name__ == "__main__":
    main()