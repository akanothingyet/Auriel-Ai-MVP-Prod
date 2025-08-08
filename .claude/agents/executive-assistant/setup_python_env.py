#!/usr/bin/env python3
"""
Setup Python Environment for Executive Assistant
Fixes all import errors and path issues
"""

import os
import sys
import json
import subprocess
from pathlib import Path
import site

class PythonEnvironmentFixer:
    """Fix Python import and path issues for Executive Assistant"""
    
    def __init__(self):
        self.project_root = Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.ea_path = self.project_root / ".claude" / "agents" / "executive-assistant"
        self.issues_found = []
        self.fixes_applied = []
        
    def diagnose_issues(self):
        """Diagnose all Python environment issues"""
        print("🔍 Diagnosing Python environment issues...\n")
        
        # Check Python version
        print(f"Python version: {sys.version}")
        print(f"Python executable: {sys.executable}")
        
        # Check current working directory
        print(f"Current directory: {os.getcwd()}")
        
        # Check Python path
        print("\nPython path:")
        for i, path in enumerate(sys.path):
            print(f"  {i}: {path}")
        
        # Check if our directories are in Python path
        if str(self.ea_path) not in sys.path:
            self.issues_found.append("Executive Assistant directory not in Python path")
        
        if str(self.project_root) not in sys.path:
            self.issues_found.append("Project root not in Python path")
        
        # Check if __init__.py exists
        init_file = self.ea_path / "__init__.py"
        if not init_file.exists():
            self.issues_found.append("Missing __init__.py in executive-assistant directory")
        
        # Check imports
        print("\nChecking imports...")
        try:
            import executive_assistant
            print("✅ executive_assistant imports successfully")
        except ImportError as e:
            print(f"❌ executive_assistant import failed: {e}")
            self.issues_found.append(f"Import error: {e}")
        
        # Check for psutil
        try:
            import psutil
            print("✅ psutil is available")
        except ImportError:
            print("❌ psutil is not installed")
            self.issues_found.append("psutil not installed")
        
        return self.issues_found
    
    def create_pth_file(self):
        """Create a .pth file to permanently add paths to Python"""
        print("\n📝 Creating .pth file for permanent path configuration...")
        
        # Get site-packages directory
        site_packages = site.getsitepackages()[0]
        pth_file = Path(site_packages) / "auriel_ai_executive_assistant.pth"
        
        # Create .pth content
        pth_content = f"""# Auriel AI Executive Assistant paths
{self.project_root}
{self.ea_path}
{self.project_root / '.claude' / 'agents'}
"""
        
        try:
            # Try to write .pth file
            with open(pth_file, 'w') as f:
                f.write(pth_content)
            print(f"✅ Created {pth_file}")
            self.fixes_applied.append("Created .pth file for permanent path configuration")
        except PermissionError:
            print(f"❌ Permission denied writing to {pth_file}")
            print("   Run with sudo or create manually")
            self.fixes_applied.append("Could not create .pth file (permission denied)")
    
    def create_pyproject_toml(self):
        """Create pyproject.toml for proper package configuration"""
        print("\n📦 Creating pyproject.toml...")
        
        pyproject_content = """[build-system]
requires = ["setuptools>=45", "wheel", "setuptools-scm"]
build-backend = "setuptools.build_meta"

[project]
name = "auriel-ai-executive-assistant"
version = "1.0.0"
description = "Executive Assistant for Auriel AI - Multi-agent orchestration system"
requires-python = ">=3.7"
dependencies = [
    "psutil>=5.9.0",
    "asyncio-throttle>=1.0.2",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "black>=22.0.0",
    "flake8>=4.0.0",
]

[tool.setuptools]
packages = ["executive_assistant"]
package-dir = {"executive_assistant": "."}

[tool.setuptools.package-data]
executive_assistant = ["*.md", "*.json", "*.txt", "*.sh"]
"""
        
        pyproject_path = self.ea_path / "pyproject.toml"
        with open(pyproject_path, 'w') as f:
            f.write(pyproject_content)
        
        print(f"✅ Created {pyproject_path}")
        self.fixes_applied.append("Created pyproject.toml for package configuration")
    
    def create_vscode_settings(self):
        """Create VSCode settings to fix import errors"""
        print("\n🔧 Creating VSCode settings...")
        
        vscode_dir = self.project_root / ".vscode"
        vscode_dir.mkdir(exist_ok=True)
        
        # Create Python settings
        settings = {
            "python.analysis.extraPaths": [
                "${workspaceFolder}",
                "${workspaceFolder}/.claude/agents/executive-assistant",
                "${workspaceFolder}/.claude/agents"
            ],
            "python.autoComplete.extraPaths": [
                "${workspaceFolder}",
                "${workspaceFolder}/.claude/agents/executive-assistant",
                "${workspaceFolder}/.claude/agents"
            ],
            "python.linting.enabled": True,
            "python.linting.pylintEnabled": False,
            "python.linting.flake8Enabled": True,
            "python.linting.flake8Args": [
                "--max-line-length=120",
                "--ignore=E203,E266,W503"
            ],
            "python.formatting.provider": "black",
            "python.formatting.blackArgs": [
                "--line-length=120"
            ]
        }
        
        settings_path = vscode_dir / "settings.json"
        
        # Load existing settings if they exist
        if settings_path.exists():
            with open(settings_path, 'r') as f:
                existing_settings = json.load(f)
            existing_settings.update(settings)
            settings = existing_settings
        
        # Write settings
        with open(settings_path, 'w') as f:
            json.dump(settings, f, indent=4)
        
        print(f"✅ Created {settings_path}")
        self.fixes_applied.append("Created VSCode settings for proper import resolution")
    
    def create_setup_py(self):
        """Create setup.py for compatibility"""
        print("\n📄 Creating setup.py...")
        
        setup_content = '''#!/usr/bin/env python3
"""Setup script for Auriel AI Executive Assistant"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

setup(
    name="auriel-ai-executive-assistant",
    version="1.0.0",
    author="Auriel AI",
    description="Executive Assistant for Auriel AI - Multi-agent orchestration system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    python_requires=">=3.7",
    install_requires=[
        "psutil>=5.9.0",
        "asyncio-throttle>=1.0.2",
    ],
    entry_points={
        "console_scripts": [
            "auriel-ea=launch:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
'''
        
        setup_path = self.ea_path / "setup.py"
        with open(setup_path, 'w') as f:
            f.write(setup_content)
        
        print(f"✅ Created {setup_path}")
        self.fixes_applied.append("Created setup.py for package installation")
    
    def create_editable_install_script(self):
        """Create script to install package in editable mode"""
        print("\n🔨 Creating editable install script...")
        
        install_script = f'''#!/bin/bash
# Install Executive Assistant in editable mode

echo "Installing Executive Assistant in editable mode..."

cd "{self.ea_path}"

# Create virtual environment if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install in editable mode
pip install -e .

# Install additional dependencies from main requirements.txt
if [ -f "{self.project_root}/requirements.txt" ]; then
    echo "Installing main project requirements..."
    pip install -r "{self.project_root}/requirements.txt"
fi

echo "✅ Installation complete!"
echo ""
echo "To use the virtual environment:"
echo "  cd {self.ea_path}"
echo "  source venv/bin/activate"
echo "  python launch.py --mode interactive"
'''
        
        install_path = self.ea_path / "install_editable.sh"
        with open(install_path, 'w') as f:
            f.write(install_script)
        
        os.chmod(install_path, 0o755)
        
        print(f"✅ Created {install_path}")
        self.fixes_applied.append("Created editable install script")
    
    def fix_all_issues(self):
        """Apply all fixes"""
        print("\n🔧 Applying fixes...\n")
        
        # Add paths to current Python session
        sys.path.insert(0, str(self.project_root))
        sys.path.insert(0, str(self.ea_path))
        sys.path.insert(0, str(self.project_root / '.claude' / 'agents'))
        
        # Create all configuration files
        self.create_pyproject_toml()
        self.create_setup_py()
        self.create_vscode_settings()
        self.create_pth_file()
        self.create_editable_install_script()
        
        # Create PYTHONPATH export script
        pythonpath_script = f'''#!/bin/bash
# Set PYTHONPATH for Executive Assistant

export PYTHONPATH="{self.project_root}:{self.ea_path}:{self.project_root / '.claude' / 'agents'}:$PYTHONPATH"

echo "✅ PYTHONPATH set for Executive Assistant"
echo "   You can now run: python launch.py"
'''
        
        pythonpath_path = self.ea_path / "set_pythonpath.sh"
        with open(pythonpath_path, 'w') as f:
            f.write(pythonpath_script)
        
        os.chmod(pythonpath_path, 0o755)
        
        print(f"✅ Created {pythonpath_path}")
        self.fixes_applied.append("Created PYTHONPATH setup script")
    
    def print_summary(self):
        """Print summary of issues and fixes"""
        print("\n" + "="*60)
        print("PYTHON ENVIRONMENT FIX SUMMARY")
        print("="*60)
        
        if self.issues_found:
            print("\n❌ Issues Found:")
            for issue in self.issues_found:
                print(f"  - {issue}")
        
        if self.fixes_applied:
            print("\n✅ Fixes Applied:")
            for fix in self.fixes_applied:
                print(f"  - {fix}")
        
        print("\n📋 Next Steps:")
        print("1. For immediate use:")
        print(f"   cd {self.ea_path}")
        print("   source set_pythonpath.sh")
        print("   python launch.py --mode interactive")
        print("\n2. For permanent fix (recommended):")
        print(f"   cd {self.ea_path}")
        print("   ./install_editable.sh")
        print("\n3. For VSCode/IDE:")
        print("   - Restart your IDE")
        print("   - The .vscode/settings.json should fix import errors")
        print("\n4. If you still see import errors in IDE:")
        print("   - Select the correct Python interpreter")
        print("   - Run 'Python: Restart Language Server' in VSCode")
        
        print("\n" + "="*60)


def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║        Python Environment Fixer for Executive Assistant    ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    fixer = PythonEnvironmentFixer()
    
    # Diagnose issues
    issues = fixer.diagnose_issues()
    
    if issues:
        print(f"\n⚠️  Found {len(issues)} issues")
        
        # Apply fixes
        fixer.fix_all_issues()
    else:
        print("\n✅ No issues found!")
    
    # Print summary
    fixer.print_summary()


if __name__ == "__main__":
    main()