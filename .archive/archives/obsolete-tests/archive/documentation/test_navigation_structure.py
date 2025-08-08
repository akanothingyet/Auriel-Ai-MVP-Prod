#!/usr/bin/env python3
"""
Documentation Navigation Structure Test
Validates that the documentation navigation structure works correctly.
"""

import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional

class NavigationValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.docs_dir = self.root_dir / 'docs'
        self.errors = []
        self.warnings = []
        
        # Expected documentation structure
        self.expected_structure = {
            'docs': {
                'README.md': 'Main documentation index',
                '01-getting-started': {
                    'README.md': 'Getting started index',
                    'quick-setup.md': 'Quick setup guide',
                    'macos-setup.md': 'macOS setup guide',
                    'docker-setup.md': 'Docker setup guide',
                    'complete-setup.md': 'Complete setup guide',
                    'team-onboarding.md': 'Team onboarding guide',
                    'troubleshooting.md': 'Troubleshooting guide',
                    'start-here.md': 'Start here guide',
                    'unified-setup-guide.md': 'Unified setup guide',
                    'setup-guide.md': 'Setup guide',
                    'ai-installation.md': 'AI installation guide'
                },
                '02-architecture': {
                    'README.md': 'Architecture index',
                    'system-overview.md': 'System overview',
                    'database-schema.md': 'Database schema',
                    'ai-systems.md': 'AI systems overview',
                    'mcp-architecture.md': 'MCP architecture',
                    'directus-architecture.md': 'Directus architecture'
                },
                '03-development': {
                    'README.md': 'Development index',
                    'api-reference.md': 'API reference',
                    'mcp-tools.md': 'MCP tools guide',
                    'testing.md': 'Testing guide',
                    'mcp-setup.md': 'MCP setup guide',
                    'batch-processing.md': 'Batch processing guide',
                    'visual-editor.md': 'Visual editor guide',
                    'nextjs-guide.md': 'Next.js guide',
                    'integration-guide.md': 'Integration guide',
                    'directus-data-model.md': 'Directus data model',
                    'design-system.md': 'Design system guide',
                    'directus-flows.md': 'Directus flows guide'
                },
                '04-deployment': {
                    'README.md': 'Deployment index',
                    'production-deployment.md': 'Production deployment',
                    'containerization.md': 'Container deployment',
                    'monitoring.md': 'Monitoring setup',
                    'rollback.md': 'Rollback procedures'
                },
                '05-operations': {
                    'README.md': 'Operations index',
                    'video-upload-sop.md': 'Video upload SOP',
                    'clip-export.md': 'Clip export guide',
                    'debugging.md': 'Debugging protocols'
                },
                '06-security': {
                    'README.md': 'Security index',
                    'checklist.md': 'Security checklist',
                    'video-processing-security.md': 'Video processing security',
                    'validation-report.md': 'Validation report'
                },
                '07-reference': {
                    'README.md': 'Reference index',
                    'commands.md': 'Command reference',
                    'environment-variables.md': 'Environment variables',
                    'configuration.md': 'Configuration options'
                }
            }
        }
    
    def check_directory_structure(self) -> bool:
        """Check if the expected directory structure exists."""
        if not self.docs_dir.exists():
            self.errors.append({
                'type': 'missing_directory',
                'path': 'docs/',
                'message': 'Documentation directory does not exist'
            })
            return False
        
        all_good = True
        
        def check_structure(expected: dict, base_path: Path, level: int = 0):
            nonlocal all_good
            
            for name, value in expected.items():
                if name == 'docs' and level == 0:
                    continue
                    
                current_path = base_path / name
                
                if isinstance(value, dict):
                    # It's a directory
                    if not current_path.exists():
                        self.errors.append({
                            'type': 'missing_directory',
                            'path': str(current_path.relative_to(self.root_dir)),
                            'message': f'Expected directory missing'
                        })
                        all_good = False
                    else:
                        # Recursively check subdirectory
                        check_structure(value, current_path, level + 1)
                else:
                    # It's a file
                    if not current_path.exists():
                        self.warnings.append({
                            'type': 'missing_file',
                            'path': str(current_path.relative_to(self.root_dir)),
                            'message': f'Expected file missing: {value}'
                        })
        
        check_structure(self.expected_structure['docs'], self.docs_dir)
        return all_good
    
    def check_readme_navigation(self, readme_path: Path) -> List[Dict]:
        """Check that README files contain proper navigation links."""
        issues = []
        
        if not readme_path.exists():
            return issues
        
        try:
            with open(readme_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for navigation elements
            has_toc = '## Table of Contents' in content or '## Contents' in content or '## Navigation' in content
            has_links = '[' in content and '](' in content
            
            # Extract all links
            link_pattern = re.compile(r'\[([^\]]+)\]\(([^\)]+)\)')
            links = link_pattern.findall(content)
            
            # Check for parent navigation
            parent_dir = readme_path.parent
            if parent_dir != self.docs_dir:
                has_parent_link = any('../' in link[1] or link[1].startswith('/') for link in links)
                if not has_parent_link:
                    issues.append({
                        'type': 'missing_parent_navigation',
                        'file': str(readme_path.relative_to(self.root_dir)),
                        'message': 'No link to parent directory'
                    })
            
            # Check for child navigation (if it's a section index)
            if parent_dir.name.startswith(('01-', '02-', '03-', '04-', '05-', '06-', '07-')):
                expected_children = []
                for item in parent_dir.iterdir():
                    if item.is_file() and item.suffix == '.md' and item.name != 'README.md':
                        expected_children.append(item.name)
                
                # Check if children are linked
                linked_children = [link[1] for link in links if not link[1].startswith(('../', 'http', '#'))]
                missing_children = set(expected_children) - set(linked_children)
                
                if missing_children:
                    issues.append({
                        'type': 'incomplete_navigation',
                        'file': str(readme_path.relative_to(self.root_dir)),
                        'message': f'Missing links to: {", ".join(missing_children)}'
                    })
            
            # Check for table of contents in main index
            if readme_path == self.docs_dir / 'README.md':
                if not has_toc:
                    issues.append({
                        'type': 'missing_toc',
                        'file': str(readme_path.relative_to(self.root_dir)),
                        'message': 'Main documentation index should have a table of contents'
                    })
        
        except Exception as e:
            issues.append({
                'type': 'read_error',
                'file': str(readme_path.relative_to(self.root_dir)),
                'message': str(e)
            })
        
        return issues
    
    def check_cross_references(self) -> Dict[str, List[str]]:
        """Check cross-references between documentation sections."""
        cross_refs = {}
        
        # Map section names to their paths
        section_map = {
            'getting-started': 'docs/01-getting-started/',
            'architecture': 'docs/02-architecture/',
            'development': 'docs/03-development/',
            'deployment': 'docs/04-deployment/',
            'operations': 'docs/05-operations/',
            'security': 'docs/06-security/',
            'reference': 'docs/07-reference/'
        }
        
        # Check each markdown file for cross-references
        for md_file in self.docs_dir.rglob('*.md'):
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Find references to other sections
                for section, path in section_map.items():
                    if section in content.lower() and path not in str(md_file):
                        if str(md_file.relative_to(self.root_dir)) not in cross_refs:
                            cross_refs[str(md_file.relative_to(self.root_dir))] = []
                        cross_refs[str(md_file.relative_to(self.root_dir))].append(section)
            
            except Exception:
                pass
        
        return cross_refs
    
    def check_navigation_consistency(self) -> List[Dict]:
        """Check that navigation is consistent across all documentation."""
        issues = []
        
        # Check all README files
        for readme in self.docs_dir.rglob('README.md'):
            readme_issues = self.check_readme_navigation(readme)
            issues.extend(readme_issues)
        
        # Check that section ordering is consistent
        expected_order = ['01-getting-started', '02-architecture', '03-development', 
                         '04-deployment', '05-operations', '06-security', '07-reference']
        
        # Check main index for correct ordering
        main_readme = self.docs_dir / 'README.md'
        if main_readme.exists():
            try:
                with open(main_readme, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Find positions of section references
                positions = {}
                for section in expected_order:
                    pos = content.find(section)
                    if pos != -1:
                        positions[section] = pos
                
                # Check if they appear in order
                sorted_sections = sorted(positions.items(), key=lambda x: x[1])
                actual_order = [s[0] for s in sorted_sections]
                
                if actual_order != [s for s in expected_order if s in positions]:
                    issues.append({
                        'type': 'incorrect_ordering',
                        'file': 'docs/README.md',
                        'message': f'Sections not in expected order. Found: {actual_order}'
                    })
            
            except Exception as e:
                issues.append({
                    'type': 'read_error',
                    'file': 'docs/README.md',
                    'message': str(e)
                })
        
        return issues
    
    def validate_navigation_structure(self) -> Tuple[bool, Dict]:
        """Validate the complete navigation structure."""
        # Check directory structure
        structure_ok = self.check_directory_structure()
        
        # Check navigation consistency
        nav_issues = self.check_navigation_consistency()
        
        # Check cross-references
        cross_refs = self.check_cross_references()
        
        # Compile all errors and warnings
        all_errors = self.errors + [i for i in nav_issues if i['type'] in ['missing_directory', 'read_error']]
        all_warnings = self.warnings + [i for i in nav_issues if i['type'] not in ['missing_directory', 'read_error']]
        
        passed = len(all_errors) == 0
        
        results = {
            'structure_ok': structure_ok,
            'errors': all_errors,
            'warnings': all_warnings,
            'cross_references': cross_refs,
            'navigation_issues': nav_issues
        }
        
        return passed, results


def main():
    # Get the root directory
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Validating documentation navigation structure in: {root_dir}")
    print("=" * 60)
    
    validator = NavigationValidator(root_dir)
    passed, results = validator.validate_navigation_structure()
    
    # Print results
    print(f"\n📊 Navigation Structure Validation Results")
    print("=" * 60)
    print(f"Directory structure: {'✅ OK' if results['structure_ok'] else '❌ Issues found'}")
    print(f"Navigation validation: {'✅ PASSED' if passed else '❌ FAILED'}")
    
    # Print errors
    if results['errors']:
        print(f"\n❌ Errors ({len(results['errors'])}):")
        for error in results['errors']:
            print(f"  - [{error['type']}] {error.get('path', error.get('file', 'Unknown'))}")
            print(f"    {error['message']}")
    
    # Print warnings
    if results['warnings']:
        print(f"\n⚠️  Warnings ({len(results['warnings'])}):")
        for warning in results['warnings'][:10]:  # Show first 10
            print(f"  - [{warning['type']}] {warning.get('path', warning.get('file', 'Unknown'))}")
            print(f"    {warning['message']}")
        
        if len(results['warnings']) > 10:
            print(f"  ... and {len(results['warnings']) - 10} more warnings")
    
    # Print cross-reference summary
    if results['cross_references']:
        print(f"\n🔗 Cross-References Found:")
        print("-" * 40)
        for file, refs in list(results['cross_references'].items())[:5]:
            print(f"  {file} → {', '.join(refs)}")
        
        if len(results['cross_references']) > 5:
            print(f"  ... and {len(results['cross_references']) - 5} more files with cross-references")
    
    # Print recommendations
    if not passed:
        print("\n💡 Recommendations:")
        print("-" * 40)
        print("  1. Ensure all expected directories exist under docs/")
        print("  2. Create README.md files for each section with navigation links")
        print("  3. Include links to parent and child documents in each README")
        print("  4. Maintain consistent section ordering in navigation")
        print("  5. Add table of contents to main documentation index")
    
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())