#!/usr/bin/env python3
"""
Documentation Link Validation Test
Validates all internal documentation links are valid and point to existing files.
"""

import os
import re
import sys
from pathlib import Path
from typing import List, Tuple, Dict, Set
from collections import defaultdict

class LinkValidator:
    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir)
        self.errors = []
        self.warnings = []
        self.checked_links = set()
        
        # Patterns for different link types
        self.markdown_link_pattern = re.compile(r'\[([^\]]+)\]\(([^\)]+)\)')
        self.reference_link_pattern = re.compile(r'\[([^\]]+)\]:\s*(.+)')
        self.image_link_pattern = re.compile(r'!\[([^\]]*)\]\(([^\)]+)\)')
        
    def find_all_markdown_files(self) -> List[Path]:
        """Find all markdown files in the repository."""
        markdown_files = []
        for pattern in ['**/*.md', '**/*.MD']:
            markdown_files.extend(self.root_dir.glob(pattern))
        return markdown_files
    
    def extract_links_from_file(self, file_path: Path) -> List[Tuple[str, str, int]]:
        """Extract all links from a markdown file."""
        links = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
                
            for line_num, line in enumerate(lines, 1):
                # Find markdown links
                for match in self.markdown_link_pattern.finditer(line):
                    link_text, link_url = match.groups()
                    if not link_url.startswith(('http://', 'https://', '#', 'mailto:')):
                        links.append((link_url, link_text, line_num))
                
                # Find reference links
                for match in self.reference_link_pattern.finditer(line):
                    link_text, link_url = match.groups()
                    if not link_url.startswith(('http://', 'https://', '#', 'mailto:')):
                        links.append((link_url, link_text, line_num))
                
                # Find image links
                for match in self.image_link_pattern.finditer(line):
                    alt_text, image_url = match.groups()
                    if not image_url.startswith(('http://', 'https://')):
                        links.append((image_url, alt_text, line_num))
                        
        except Exception as e:
            self.errors.append(f"Error reading {file_path}: {e}")
            
        return links
    
    def resolve_link(self, link: str, source_file: Path) -> Path:
        """Resolve a relative link to an absolute path."""
        # Remove any anchor fragments
        link = link.split('#')[0]
        
        if not link:
            return None
            
        # Handle absolute paths from root
        if link.startswith('/'):
            return self.root_dir / link.lstrip('/')
        
        # Handle relative paths
        return (source_file.parent / link).resolve()
    
    def validate_link(self, link: str, source_file: Path, line_num: int) -> bool:
        """Validate that a link points to an existing file."""
        resolved_path = self.resolve_link(link, source_file)
        
        if resolved_path is None:
            return True  # Anchor-only links are valid
        
        # Create a unique key for this link check
        link_key = f"{source_file}:{link}"
        if link_key in self.checked_links:
            return True
        self.checked_links.add(link_key)
        
        if not resolved_path.exists():
            relative_source = source_file.relative_to(self.root_dir)
            self.errors.append({
                'type': 'broken_link',
                'file': str(relative_source),
                'line': line_num,
                'link': link,
                'resolved_path': str(resolved_path.relative_to(self.root_dir) if self.root_dir in resolved_path.parents else resolved_path)
            })
            return False
        
        return True
    
    def check_cross_references(self, all_files: List[Path]) -> Dict[str, List[str]]:
        """Check for cross-references between documentation files."""
        references = defaultdict(list)
        
        for file_path in all_files:
            links = self.extract_links_from_file(file_path)
            for link_url, _, _ in links:
                resolved = self.resolve_link(link_url, file_path)
                if resolved and resolved.exists() and resolved.suffix == '.md':
                    relative_source = file_path.relative_to(self.root_dir)
                    relative_target = resolved.relative_to(self.root_dir)
                    references[str(relative_target)].append(str(relative_source))
        
        return dict(references)
    
    def validate_all_links(self) -> Tuple[List[Dict], List[str], Dict[str, List[str]]]:
        """Validate all links in all markdown files."""
        markdown_files = self.find_all_markdown_files()
        
        print(f"Found {len(markdown_files)} markdown files to check")
        
        for file_path in markdown_files:
            relative_path = file_path.relative_to(self.root_dir)
            links = self.extract_links_from_file(file_path)
            
            if links:
                print(f"Checking {len(links)} links in {relative_path}")
                
            for link_url, link_text, line_num in links:
                self.validate_link(link_url, file_path, line_num)
        
        # Check cross-references
        references = self.check_cross_references(markdown_files)
        
        # Find orphaned files (no incoming links)
        all_files = {str(f.relative_to(self.root_dir)) for f in markdown_files}
        referenced_files = set(references.keys())
        orphaned = all_files - referenced_files - {'README.md', 'CLAUDE.md'}  # Exclude root files
        
        for orphan in orphaned:
            if orphan.startswith('docs/'):  # Only warn about docs files
                self.warnings.append(f"Orphaned file (no incoming links): {orphan}")
        
        return self.errors, self.warnings, references


def main():
    # Get the root directory (parent of tests directory)
    root_dir = Path(__file__).parent.parent.parent
    
    print(f"Validating documentation links in: {root_dir}")
    print("=" * 60)
    
    validator = LinkValidator(root_dir)
    errors, warnings, references = validator.validate_all_links()
    
    # Print results
    print("\n📊 Link Validation Results")
    print("=" * 60)
    
    if errors:
        print(f"\n❌ Found {len(errors)} broken links:\n")
        for error in errors:
            print(f"  File: {error['file']}:{error['line']}")
            print(f"  Link: {error['link']}")
            print(f"  Resolved to: {error['resolved_path']}")
            print()
    else:
        print("\n✅ All links are valid!")
    
    if warnings:
        print(f"\n⚠️  Warnings ({len(warnings)}):\n")
        for warning in warnings:
            print(f"  - {warning}")
    
    # Print cross-reference summary
    print("\n📈 Most Referenced Files:")
    print("-" * 40)
    sorted_refs = sorted(references.items(), key=lambda x: len(x[1]), reverse=True)[:10]
    for file, refs in sorted_refs:
        print(f"  {file}: {len(refs)} references")
    
    # Return exit code
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())