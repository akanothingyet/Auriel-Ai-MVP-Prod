#!/usr/bin/env python3
"""
Auriel AI Dependency Installation Script
========================================

This script safely installs all dependencies while preventing
the ffmpeg package conflict that causes video processing failures.

Features:
- Uses constraints file to prevent conflicting packages
- Validates installation after completion
- Provides clear error messages and fixes
- Safe for repeated runs
"""

import sys
import subprocess
import os
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors gracefully."""
    print(f"\n🔄 {description}...")
    print(f"Command: {' '.join(command)}")
    
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed")
        print(f"Error code: {e.returncode}")
        print(f"Error output: {e.stderr}")
        return False
    except Exception as e:
        print(f"❌ {description} failed with exception: {e}")
        return False

def check_existing_ffmpeg_packages():
    """Check for conflicting ffmpeg packages."""
    print("\n🔍 Checking for conflicting FFmpeg packages...")
    
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "list"], 
                              capture_output=True, text=True, check=True)
        
        installed_packages = result.stdout.lower()
        
        has_ffmpeg = "ffmpeg " in installed_packages  # Note the space to avoid ffmpeg-python
        has_ffmpeg_python = "ffmpeg-python" in installed_packages
        
        if has_ffmpeg and has_ffmpeg_python:
            print("❌ CRITICAL: Both 'ffmpeg' and 'ffmpeg-python' packages detected!")
            print("   This will cause import conflicts and video processing failures.")
            return "conflict"
        elif has_ffmpeg:
            print("❌ WARNING: 'ffmpeg' package detected (should use 'ffmpeg-python')")
            return "wrong_package"
        elif has_ffmpeg_python:
            print("✅ 'ffmpeg-python' package found (correct)")
            return "correct"
        else:
            print("ℹ️ No FFmpeg packages detected")
            return "none"
            
    except Exception as e:
        print(f"❌ Failed to check installed packages: {e}")
        return "error"

def fix_ffmpeg_packages():
    """Remove conflicting ffmpeg package and ensure ffmpeg-python is installed."""
    package_status = check_existing_ffmpeg_packages()
    
    if package_status == "conflict" or package_status == "wrong_package":
        print("\n🔧 Fixing FFmpeg package conflicts...")
        
        # Remove the conflicting 'ffmpeg' package
        if not run_command([sys.executable, "-m", "pip", "uninstall", "ffmpeg", "-y"],
                          "Removing conflicting 'ffmpeg' package"):
            print("⚠️ Failed to remove 'ffmpeg' package - continuing anyway")
        
        # Install the correct ffmpeg-python package
        if not run_command([sys.executable, "-m", "pip", "install", "ffmpeg-python>=0.2.0"],
                          "Installing correct 'ffmpeg-python' package"):
            return False
    
    elif package_status == "none":
        # Install ffmpeg-python if no ffmpeg packages exist
        if not run_command([sys.executable, "-m", "pip", "install", "ffmpeg-python>=0.2.0"],
                          "Installing 'ffmpeg-python' package"):
            return False
    
    # Verify the fix
    final_status = check_existing_ffmpeg_packages()
    if final_status == "correct":
        print("✅ FFmpeg package configuration is correct")
        return True
    else:
        print(f"❌ FFmpeg package fix failed - status: {final_status}")
        return False

def install_dependencies():
    """Install all dependencies with constraints."""
    print("\n" + "="*80)
    print("AURIEL AI DEPENDENCY INSTALLATION")
    print("="*80)
    print("Installing dependencies with conflict prevention...")
    
    # Get project root directory
    project_root = Path(__file__).parent.parent
    requirements_file = project_root / "requirements.txt"
    constraints_file = project_root / "constraints.txt"
    
    if not requirements_file.exists():
        print(f"❌ Requirements file not found: {requirements_file}")
        return False
    
    print(f"📁 Project root: {project_root}")
    print(f"📄 Requirements: {requirements_file}")
    print(f"🔒 Constraints: {constraints_file}")
    
    # Fix FFmpeg packages first
    if not fix_ffmpeg_packages():
        print("❌ Failed to fix FFmpeg packages")
        return False
    
    # Install dependencies with constraints
    install_cmd = [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)]
    
    if constraints_file.exists():
        install_cmd.extend(["-c", str(constraints_file)])
        print("🔒 Using constraints file to prevent package conflicts")
    else:
        print("⚠️ Constraints file not found - installing without constraints")
    
    if not run_command(install_cmd, "Installing dependencies"):
        return False
    
    # Verify FFmpeg packages after installation
    final_status = check_existing_ffmpeg_packages()
    if final_status != "correct":
        print("❌ FFmpeg package validation failed after installation")
        return False
    
    print("✅ All dependencies installed successfully!")
    return True

def validate_installation():
    """Validate the installation by running dependency checks."""
    print("\n" + "="*80)
    print("VALIDATING INSTALLATION")
    print("="*80)
    
    try:
        # Import and run dependency validator
        validation_script = Path(__file__).parent.parent / "src" / "backend" / "core" / "dependency_validator.py"
        
        if validation_script.exists():
            print("🔍 Running dependency validation...")
            result = subprocess.run([sys.executable, str(validation_script)], 
                                  capture_output=True, text=True)
            
            print(result.stdout)
            if result.stderr:
                print("Warnings/Errors:")
                print(result.stderr)
            
            if result.returncode == 0:
                print("✅ Dependency validation passed!")
                return True
            else:
                print("❌ Dependency validation failed!")
                return False
        else:
            print("⚠️ Dependency validator not found - skipping validation")
            return True
            
    except Exception as e:
        print(f"❌ Validation failed with exception: {e}")
        return False

def main():
    """Main installation process."""
    print("Auriel AI Dependency Installer")
    print("=" * 40)
    print("This script will install all dependencies safely")
    print("and prevent the ffmpeg package conflict issue.")
    print("")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✅ Python version: {sys.version}")
    
    # Install dependencies
    if not install_dependencies():
        print("\n❌ Installation failed!")
        sys.exit(1)
    
    # Validate installation
    if not validate_installation():
        print("\n⚠️ Installation completed but validation failed")
        print("   You may need to fix some issues manually")
        sys.exit(1)
    
    print("\n" + "="*80)
    print("🎉 INSTALLATION COMPLETED SUCCESSFULLY!")
    print("="*80)
    print("✅ All dependencies installed correctly")
    print("✅ FFmpeg package conflicts resolved")
    print("✅ Video processing is ready to use")
    print("")
    print("You can now start the Auriel AI server!")
    print("="*80)

if __name__ == "__main__":
    main()