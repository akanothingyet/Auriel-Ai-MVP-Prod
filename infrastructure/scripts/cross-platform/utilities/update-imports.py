#!/usr/bin/env python3
"""
Update import paths after project reorganization
"""

import os
import re
from pathlib import Path
from typing import List, Tuple

# Import mappings
IMPORT_MAPPINGS = [
    # Python imports
    (r'from src\.agents\.ai_ml', 'from packages.ai_systems'),
    (r'import src\.agents\.ai_ml', 'import packages.ai_systems'),
    (r'from src\.core', 'from packages.core'),
    (r'import src\.core', 'import packages.core'),
    (r'from src\.python', 'from packages.python_core'),
    (r'import src\.python', 'import packages.python_core'),
    
    # TypeScript/JavaScript imports
    (r'from ["\']\.\.\/components\/', 'from \'@packages/ui-components/'),
    (r'from ["\']\.\.\/\.\.\/components\/', 'from \'@packages/ui-components/'),
    (r'from ["\']@\/components\/', 'from \'@packages/ui-components/'),
    (r'import .* from ["\']\.\.\/components\/', 'import $1 from \'@packages/ui-components/'),
    (r'import .* from ["\']\.\.\/\.\.\/components\/', 'import $1 from \'@packages/ui-components/'),
    
    # Update relative paths in dashboard
    (r'from ["\']\.\.\/\.\.\/\.\.\/mcp-server\/', 'from \'@services/mcp-server/'),
    (r'from ["\']\.\.\/\.\.\/mcp-server\/', 'from \'@services/mcp-server/'),
]

# File extensions to process
EXTENSIONS = ['.py', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs']

def update_file_imports(file_path: Path, mappings: List[Tuple[str, str]]) -> bool:
    """Update imports in a single file"""
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content
        
        for pattern, replacement in mappings:
            content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
        
        if content != original_content:
            file_path.write_text(content, encoding='utf-8')
            return True
        return False
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def update_package_json_paths():
    """Update paths in package.json files"""
    package_files = [
        'apps/dashboard/package.json',
        'packages/ui-components/package.json',
        'services/mcp-server/package.json',
    ]
    
    for pkg_file in package_files:
        pkg_path = Path(pkg_file)
        if pkg_path.exists():
            try:
                import json
                with open(pkg_path, 'r') as f:
                    data = json.load(f)
                
                # Update workspace references if any
                if 'workspaces' in data:
                    data['workspaces'] = [
                        'apps/*',
                        'packages/*',
                        'services/*'
                    ]
                
                # Add path aliases for TypeScript
                if pkg_file == 'apps/dashboard/package.json':
                    if 'dependencies' not in data:
                        data['dependencies'] = {}
                    
                    # Add internal package references
                    data['dependencies']['@packages/ui-components'] = 'file:../../packages/ui-components'
                    data['dependencies']['@packages/types'] = 'file:../../packages/types'
                
                with open(pkg_path, 'w') as f:
                    json.dump(data, f, indent=2)
                    f.write('\n')
                
                print(f"Updated {pkg_file}")
            except Exception as e:
                print(f"Error updating {pkg_file}: {e}")

def create_tsconfig_paths():
    """Create/update tsconfig.json with path mappings"""
    tsconfig_content = {
        "compilerOptions": {
            "baseUrl": ".",
            "paths": {
                "@packages/*": ["../../packages/*"],
                "@services/*": ["../../services/*"],
                "@apps/*": ["../../apps/*"]
            }
        }
    }
    
    dashboard_tsconfig = Path('apps/dashboard/tsconfig.json')
    if dashboard_tsconfig.exists():
        try:
            import json
            with open(dashboard_tsconfig, 'r') as f:
                data = json.load(f)
            
            if 'compilerOptions' not in data:
                data['compilerOptions'] = {}
            
            data['compilerOptions']['baseUrl'] = '.'
            data['compilerOptions']['paths'] = tsconfig_content['compilerOptions']['paths']
            
            with open(dashboard_tsconfig, 'w') as f:
                json.dump(data, f, indent=2)
                f.write('\n')
            
            print("Updated TypeScript config with path mappings")
        except Exception as e:
            print(f"Error updating tsconfig.json: {e}")

def main():
    """Main function to update all imports"""
    print("=== Updating Import Paths ===")
    print("This script will update all import paths to match the new structure.")
    print("")
    
    # Count files updated
    updated_count = 0
    total_count = 0
    
    # Process all relevant files
    for root, dirs, files in os.walk('.'):
        # Skip certain directories
        skip_dirs = {'node_modules', '.git', '__pycache__', 'dist', 'build', '.next'}
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        
        for file in files:
            if any(file.endswith(ext) for ext in EXTENSIONS):
                file_path = Path(root) / file
                total_count += 1
                
                if update_file_imports(file_path, IMPORT_MAPPINGS):
                    updated_count += 1
                    print(f"Updated: {file_path}")
    
    # Update package.json files
    update_package_json_paths()
    
    # Update TypeScript configs
    create_tsconfig_paths()
    
    print("")
    print(f"=== Import Update Complete ===")
    print(f"Files scanned: {total_count}")
    print(f"Files updated: {updated_count}")
    print("")
    print("Next steps:")
    print("1. Review the changes")
    print("2. Run your tests to ensure everything works")
    print("3. Update any Docker compose files with new paths")
    print("4. Update CI/CD configurations")

if __name__ == "__main__":
    main()