#!/usr/bin/env python3
"""
AI System Creation Tool
======================

Rapidly create new AI systems that are guaranteed to integrate properly
with the Auriel AI orchestrator.

Usage:
    python create_ai_system.py MyNewSystem content_analysis --tier tier-1
    
This will:
1. Create a new AI system file from template
2. Customize it with your specifications
3. Run integration tests
4. Verify it works with the orchestrator
"""

import os
import sys
import argparse
import asyncio
import re
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'src'))


class AISystemCreator:
    """Tool for creating new AI systems"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.template_path = self.project_root / "src" / "backend" / "agents" / "ai_ml" / "templates" / "ai_system_template.py"
        self.base_path = self.project_root / "src" / "backend" / "agents" / "ai_ml"
        
        self.categories = [
            "content_analysis",
            "video_processing", 
            "audio_processing",
            "workflow_automation",
            "quality_assurance",
            "performance_analytics"
        ]
        
        self.tiers = {
            "production": "SystemTier.PRODUCTION",
            "tier-1": "SystemTier.TIER_1",
            "tier-2": "SystemTier.TIER_2", 
            "tier-3": "SystemTier.TIER_3"
        }
    
    def create_system(self, system_name: str, category: str, tier: str, 
                     description: str = None, capabilities: List[str] = None) -> bool:
        """Create a new AI system"""
        
        print(f"🤖 Creating AI System: {system_name}")
        print(f"📁 Category: {category}")
        print(f"🏆 Tier: {tier}")
        print("=" * 50)
        
        try:
            # Validate inputs
            if not self._validate_inputs(system_name, category, tier):
                return False
            
            # Create system file
            system_file = self._create_system_file(system_name, category, tier, description, capabilities)
            if not system_file:
                return False
            
            print(f"✅ System file created: {system_file}")
            
            # Create __init__.py if needed
            self._ensure_init_file(category)
            
            # Run integration test
            print("\n🧪 Running integration test...")
            test_result = self._run_integration_test(system_name)
            
            if test_result:
                print(f"🎉 SUCCESS! {system_name} is ready for development!")
                self._print_next_steps(system_name, system_file)
                return True
            else:
                print(f"❌ Integration test failed for {system_name}")
                return False
                
        except Exception as e:
            print(f"❌ Error creating system: {e}")
            return False
    
    def _validate_inputs(self, system_name: str, category: str, tier: str) -> bool:
        """Validate input parameters"""
        
        # Validate system name
        if not system_name or not system_name.replace('_', '').isalnum():
            print(f"❌ Invalid system name: {system_name}")
            print("   System name must be alphanumeric (underscores allowed)")
            return False
        
        # Validate category
        if category not in self.categories:
            print(f"❌ Invalid category: {category}")
            print(f"   Available categories: {', '.join(self.categories)}")
            return False
        
        # Validate tier
        if tier not in self.tiers:
            print(f"❌ Invalid tier: {tier}")
            print(f"   Available tiers: {', '.join(self.tiers.keys())}")
            return False
        
        # Check if file already exists
        system_file = self.base_path / category / f"{system_name.lower()}.py"
        if system_file.exists():
            print(f"❌ System file already exists: {system_file}")
            return False
        
        return True
    
    def _create_system_file(self, system_name: str, category: str, tier: str,
                           description: str = None, capabilities: List[str] = None) -> Path:
        """Create the system file from template"""
        
        # Read template
        if not self.template_path.exists():
            print(f"❌ Template file not found: {self.template_path}")
            return None
        
        with open(self.template_path, 'r') as f:
            template_content = f.read()
        
        # Generate customization parameters
        class_name = self._generate_class_name(system_name)
        system_id = system_name.lower()
        display_name = self._generate_display_name(system_name)
        system_description = description or f"AI system for {display_name.lower()}"
        system_tier = self.tiers[tier]
        
        if not capabilities:
            capabilities = [f"{system_id}_processing", "analysis"]
        
        # Customize template
        customized_content = template_content.replace(
            'class TemplateAISystem(BaseAISystem):',
            f'class {class_name}(BaseAISystem):'
        ).replace(
            'self.system_id = "template_system"',
            f'self.system_id = "{system_id}"'
        ).replace(
            'name="Template AI System"',
            f'name="{display_name}"'
        ).replace(
            'description="Template AI system for rapid development"',
            f'description="{system_description}"'
        ).replace(
            'tier=SystemTier.TIER_1',
            f'tier={system_tier}'
        ).replace(
            '"template_processing",  # TODO: CHANGE THIS: List your capabilities\n                "mock_analysis",',
            ',\n                '.join(f'"{cap}"' for cap in capabilities)
        ).replace(
            "# TODO: UPDATE THIS",
            f"# Created: {datetime.now().isoformat()}"
        ).replace(
            "# TODO: CHANGE THIS",
            f"# Auto-generated for {system_name}"
        ).replace(
            '__all__ = [\'TemplateAISystem\']',
            f'__all__ = [\'{class_name}\']'
        )
        
        # Create category directory if needed
        category_dir = self.base_path / category
        category_dir.mkdir(parents=True, exist_ok=True)
        
        # Write customized file
        system_file = category_dir / f"{system_id}.py"
        with open(system_file, 'w') as f:
            f.write(customized_content)
        
        return system_file
    
    def _generate_class_name(self, system_name: str) -> str:
        """Generate proper class name"""
        # Convert to PascalCase and add Engine suffix
        words = system_name.replace('_', ' ').title().replace(' ', '')
        if not words.endswith(('Engine', 'System', 'Processor', 'Intelligence')):
            words += 'Engine'
        return words
    
    def _generate_display_name(self, system_name: str) -> str:
        """Generate display name"""
        return system_name.replace('_', ' ').title() + " System"
    
    def _ensure_init_file(self, category: str):
        """Ensure __init__.py exists in category directory"""
        category_dir = self.base_path / category
        init_file = category_dir / "__init__.py"
        
        if not init_file.exists():
            with open(init_file, 'w') as f:
                f.write(f'"""Auriel AI {category.replace("_", " ").title()} Module"""\n')
    
    def _run_integration_test(self, system_name: str) -> bool:
        """Run integration test for the new system"""
        try:
            # Import orchestrator and test
            from src.ai_core.orchestrator import get_orchestrator
            
            orchestrator = get_orchestrator()
            status = orchestrator.get_system_status()
            
            system_id = system_name.lower()
            
            # Check if system was discovered
            if system_id not in status:
                print(f"❌ System {system_id} not discovered by orchestrator")
                return False
            
            # Check if system is available
            system_info = status[system_id]
            if not system_info.get('available', False):
                print(f"❌ System {system_id} not available: {system_info}")
                return False
            
            # Test health check
            instance = system_info.get('instance')
            if instance:
                health = instance.health_check()
                if not health.get('healthy', False):
                    print(f"❌ System {system_id} health check failed: {health}")
                    return False
            
            print(f"✅ Integration test passed for {system_id}")
            return True
            
        except Exception as e:
            print(f"❌ Integration test error: {e}")
            return False
    
    def _print_next_steps(self, system_name: str, system_file: Path):
        """Print next steps for the user"""
        print(f"""
🎯 NEXT STEPS FOR {system_name}:

1. 📝 CUSTOMIZE YOUR SYSTEM:
   Edit: {system_file}
   
   Key areas to customize:
   - get_dependencies(): Add required libraries
   - _process_with_ai(): Implement your AI logic
   - _process_fallback(): Implement fallback logic
   
2. 🧪 TEST YOUR SYSTEM:
   python -c "
   import asyncio
   from {system_file.parent.name}.{system_file.stem} import {self._generate_class_name(system_name)}
   
   async def test():
       system = {self._generate_class_name(system_name)}()
       await system.initialize()
       result = await system.process({{'video_path': 'test.mp4'}})
       print('Test result:', result)
   
   asyncio.run(test())
   "

3. 🔄 RUN FULL INTEGRATION TEST:
   python test_ai_integration_framework.py

4. 🚀 VERIFY IN ORCHESTRATOR:
   python -c "
   from src.ai_core.orchestrator import get_orchestrator
   orch = get_orchestrator()
   status = orch.get_system_status()
   print('Your system:', status.get('{system_name.lower()}', 'Not found'))
   "

5. 📖 DOCUMENTATION:
   - Add docstrings to your methods
   - Document system capabilities
   - Update README if needed

Happy coding! 🚀
""")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Create new AI system for Auriel AI")
    
    parser.add_argument("system_name", help="Name of the AI system (e.g., 'my_new_system')")
    parser.add_argument("category", choices=[
        "content_analysis", "video_processing", "audio_processing",
        "workflow_automation", "quality_assurance", "performance_analytics"
    ], help="Category for the AI system")
    
    parser.add_argument("--tier", choices=["production", "tier-1", "tier-2", "tier-3"],
                       default="tier-2", help="System tier (default: tier-2)")
    parser.add_argument("--description", help="System description")
    parser.add_argument("--capabilities", nargs="+", help="System capabilities")
    
    args = parser.parse_args()
    
    # Create system
    creator = AISystemCreator()
    success = creator.create_system(
        system_name=args.system_name,
        category=args.category,
        tier=args.tier,
        description=args.description,
        capabilities=args.capabilities
    )
    
    if success:
        print(f"\n🎉 Successfully created AI system: {args.system_name}")
        return 0
    else:
        print(f"\n💥 Failed to create AI system: {args.system_name}")
        return 1


if __name__ == "__main__":
    sys.exit(main())