#!/usr/bin/env python3
"""
Initialize Executive Assistant System
Checks dependencies, creates directories, and prepares the system for use
"""

import os
import sys
import subprocess
from pathlib import Path
import json
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("InitExecutiveAssistant")

class ExecutiveAssistantInitializer:
    """Initialize and validate the Executive Assistant system"""
    
    def __init__(self):
        self.base_path = Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.ea_path = self.base_path / ".claude" / "agents" / "executive-assistant"
        self.required_dependencies = [
            "psutil>=5.9.0",
            "asyncio-throttle>=1.0.2"
        ]
        self.required_dirs = [
            "logs",
            "workers", 
            "sprints",
            "metrics",
            "state"
        ]
        
    def check_python_version(self):
        """Check Python version compatibility"""
        logger.info("Checking Python version...")
        required_version = (3, 7)
        current_version = sys.version_info[:2]
        
        if current_version < required_version:
            logger.error(f"Python {required_version[0]}.{required_version[1]}+ required, found {current_version[0]}.{current_version[1]}")
            return False
        
        logger.info(f"✅ Python {current_version[0]}.{current_version[1]} is compatible")
        return True
    
    def check_dependencies(self):
        """Check and install missing dependencies"""
        logger.info("Checking dependencies...")
        missing_deps = []
        
        # Check each dependency
        for dep in self.required_dependencies:
            package_name = dep.split(">=")[0]
            try:
                __import__(package_name.replace("-", "_"))
                logger.info(f"✅ {package_name} is installed")
            except ImportError:
                logger.warning(f"❌ {package_name} is missing")
                missing_deps.append(dep)
        
        if missing_deps:
            logger.info(f"Installing missing dependencies: {', '.join(missing_deps)}")
            try:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", "--user"
                ] + missing_deps)
                logger.info("✅ Dependencies installed successfully")
                return True
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to install dependencies: {e}")
                logger.info("\nPlease install manually:")
                for dep in missing_deps:
                    logger.info(f"  pip install {dep}")
                return False
        
        return True
    
    def create_directories(self):
        """Create required directories"""
        logger.info("Creating required directories...")
        
        for dir_name in self.required_dirs:
            dir_path = self.ea_path / dir_name
            dir_path.mkdir(exist_ok=True, parents=True)
            logger.info(f"✅ Created {dir_name}/")
        
        return True
    
    def validate_agent_files(self):
        """Validate that all required agent files exist"""
        logger.info("Validating agent files...")
        
        required_files = [
            "executive_assistant.py",
            "terminal_worker.py",
            "task_orchestrator.py",
            "workflow_patterns.py",
            "launch.py",
            "executive-assistant.md"
        ]
        
        missing_files = []
        for file_name in required_files:
            file_path = self.ea_path / file_name
            if file_path.exists():
                logger.info(f"✅ {file_name} exists")
            else:
                logger.warning(f"❌ {file_name} is missing")
                missing_files.append(file_name)
        
        if missing_files:
            logger.error(f"Missing required files: {', '.join(missing_files)}")
            return False
        
        return True
    
    def create_initial_config(self):
        """Create initial configuration file"""
        logger.info("Creating initial configuration...")
        
        config = {
            "max_workers": 5,
            "max_terminals": 10,
            "terminal_idle_timeout": 300,
            "max_tasks_per_terminal": 3,
            "enable_metrics": True,
            "log_level": "INFO",
            "retry_config": {
                "max_retries": 3,
                "backoff_factor": 2.0
            },
            "performance": {
                "task_timeout": 600,
                "queue_check_interval": 0.1,
                "state_save_interval": 30
            }
        }
        
        config_path = self.ea_path / "config.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"✅ Created config.json")
        return True
    
    def test_imports(self):
        """Test that all modules can be imported"""
        logger.info("Testing module imports...")
        
        # Add executive-assistant to path
        sys.path.insert(0, str(self.ea_path))
        
        modules = [
            "executive_assistant",
            "terminal_worker",
            "task_orchestrator",
            "workflow_patterns"
        ]
        
        for module in modules:
            try:
                __import__(module)
                logger.info(f"✅ {module} imports successfully")
            except ImportError as e:
                logger.error(f"❌ Failed to import {module}: {e}")
                return False
        
        return True
    
    def create_launcher_script(self):
        """Create a convenient launcher script"""
        logger.info("Creating launcher script...")
        
        launcher_content = f"""#!/bin/bash
# Executive Assistant Launcher Script

cd "{self.ea_path}"

# Check if we should launch with terminals
if [ "$1" = "--with-terminals" ]; then
    echo "🚀 Launching Executive Assistant with terminal workers..."
    {sys.executable} launch.py --terminals --mode interactive
else
    echo "🚀 Launching Executive Assistant..."
    {sys.executable} launch.py --mode interactive
fi
"""
        
        launcher_path = self.ea_path / "start.sh"
        with open(launcher_path, 'w') as f:
            f.write(launcher_content)
        
        # Make executable
        os.chmod(launcher_path, 0o755)
        
        logger.info(f"✅ Created start.sh launcher script")
        return True
    
    def run_system_check(self):
        """Run a complete system check"""
        logger.info("Running Executive Assistant system check...")
        
        checks = [
            ("Python Version", self.check_python_version),
            ("Dependencies", self.check_dependencies),
            ("Directories", self.create_directories),
            ("Agent Files", self.validate_agent_files),
            ("Configuration", self.create_initial_config),
            ("Module Imports", self.test_imports),
            ("Launcher Script", self.create_launcher_script)
        ]
        
        all_passed = True
        results = []
        
        for check_name, check_func in checks:
            logger.info(f"\n--- {check_name} ---")
            try:
                passed = check_func()
                results.append((check_name, passed))
                if not passed:
                    all_passed = False
            except Exception as e:
                logger.error(f"Check failed with error: {e}")
                results.append((check_name, False))
                all_passed = False
        
        # Summary
        logger.info("\n" + "="*50)
        logger.info("SYSTEM CHECK SUMMARY")
        logger.info("="*50)
        
        for check_name, passed in results:
            status = "✅ PASSED" if passed else "❌ FAILED"
            logger.info(f"{check_name:.<30} {status}")
        
        logger.info("="*50)
        
        if all_passed:
            logger.info("\n🎉 Executive Assistant is ready to use!")
            logger.info("\nTo start the system:")
            logger.info(f"  cd {self.ea_path}")
            logger.info("  ./start.sh                    # Interactive mode")
            logger.info("  ./start.sh --with-terminals   # With terminal workers")
            logger.info("\nOr use Python directly:")
            logger.info(f"  python3 launch.py --mode interactive")
        else:
            logger.error("\n❌ Some checks failed. Please fix the issues above.")
            return False
        
        return True

def main():
    """Main entry point"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║           Executive Assistant System Initializer           ║
║                                                           ║
║  This script will check and prepare the Executive         ║
║  Assistant system for use with Auriel AI.                ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    initializer = ExecutiveAssistantInitializer()
    
    # Run system check
    success = initializer.run_system_check()
    
    if success:
        print("\n✅ Initialization complete!")
        print("\nNext steps:")
        print("1. Review the configuration in config.json")
        print("2. Start the Executive Assistant with ./start.sh")
        print("3. Use 'help' command in interactive mode for guidance")
    else:
        print("\n❌ Initialization failed. Please check the logs above.")
        sys.exit(1)

if __name__ == "__main__":
    main()