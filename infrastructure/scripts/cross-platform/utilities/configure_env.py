#!/usr/bin/env python3
"""
Automatically configure environment variables for Auriel AI
"""

import os
import sys
import secrets
from pathlib import Path

def generate_secure_key():
    """Generate a secure random key"""
    return secrets.token_urlsafe(32)

def configure_environment():
    """Configure all required environment variables"""
    env_template = Path("auriel-ai-platform/.env.template")
    env_file = Path("auriel-ai-platform/.env")
    
    # Create template if it doesn't exist
    if not env_template.exists():
        print("Creating .env.template...")
        template_content = """# Auriel AI Environment Configuration

# Supabase
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_KEY=

# Directus
DIRECTUS_URL=
DIRECTUS_ADMIN_EMAIL=admin@auriel-ai.com
DIRECTUS_ADMIN_PASSWORD=

# Database
DATABASE_URL=
REDIS_URL=

# Security
JWT_SECRET=
ENCRYPTION_KEY=

# AI Services
OPENAI_API_KEY=
REPLICATE_API_TOKEN=

# Storage
MINIO_ACCESS_KEY=
MINIO_SECRET_KEY=

# Monitoring
SENTRY_DSN=
"""
        with open(env_template, 'w') as f:
            f.write(template_content)
    
    # Read template
    with open(env_template, 'r') as f:
        template = f.read()
    
    # Configure with defaults for local development
    config = template
    replacements = {
        "SUPABASE_URL=": "SUPABASE_URL=http://localhost:54321",
        "SUPABASE_ANON_KEY=": f"SUPABASE_ANON_KEY={generate_secure_key()}",
        "SUPABASE_SERVICE_KEY=": f"SUPABASE_SERVICE_KEY={generate_secure_key()}",
        "DIRECTUS_URL=": "DIRECTUS_URL=http://localhost:8055",
        "DIRECTUS_ADMIN_PASSWORD=": f"DIRECTUS_ADMIN_PASSWORD={generate_secure_key()[:16]}",
        "DATABASE_URL=": "DATABASE_URL=postgresql://postgres:postgres@localhost:5432/auriel_ai",
        "REDIS_URL=": "REDIS_URL=redis://localhost:6379",
        "JWT_SECRET=": f"JWT_SECRET={generate_secure_key()}",
        "ENCRYPTION_KEY=": f"ENCRYPTION_KEY={generate_secure_key()}",
        "MINIO_ACCESS_KEY=": "MINIO_ACCESS_KEY=minioadmin",
        "MINIO_SECRET_KEY=": "MINIO_SECRET_KEY=minioadmin"
    }
    
    for key, value in replacements.items():
        if key in config and config.split(key)[1].split('\n')[0].strip() == '':
            config = config.replace(key, value)
    
    # Write configured file
    with open(env_file, 'w') as f:
        f.write(config)
    
    # Also create root .env if needed
    root_env = Path(".env")
    if not root_env.exists():
        with open(root_env, 'w') as f:
            f.write(config)
    
    print("✅ Environment configured successfully")
    print(f"   Created: {env_file}")
    print(f"   Created: {root_env}")
    
    # Create .env.secure.template
    secure_template = Path(".env.secure.template")
    with open(secure_template, 'w') as f:
        f.write("""# Secure Environment Variables
# Add production secrets here - DO NOT COMMIT

# API Keys
OPENAI_API_KEY=sk-...
REPLICATE_API_TOKEN=r8_...

# Production Database
PRODUCTION_DATABASE_URL=postgresql://...

# Production Redis
PRODUCTION_REDIS_URL=redis://...
""")
    
    return True

if __name__ == "__main__":
    if "--auto" in sys.argv:
        configure_environment()
    else:
        print("This script will configure environment variables.")
        response = input("Continue? (y/n): ")
        if response.lower() == 'y':
            configure_environment()