#!/usr/bin/env python3
"""
Automated documentation generation pipeline for Auriel AI.
Generates API documentation, module docs, and user guides.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional
import argparse

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from backend.python.core.logging import get_logger

logger = get_logger(__name__)


class DocumentationGenerator:
    """Generates documentation for the Auriel AI project."""
    
    def __init__(self, project_root: Optional[Path] = None):
        """Initialize the documentation generator.
        
        Args:
            project_root: Root directory of the project
        """
        self.project_root = project_root or Path(__file__).parent.parent.parent
        self.docs_dir = self.project_root / 'docs'
        self.source_dir = self.project_root / 'src' / 'python'
        self.sphinx_source = self.docs_dir / 'sphinx_source'
        self.sphinx_build = self.docs_dir / 'sphinx_build'
        
    def setup_sphinx(self):
        """Set up Sphinx documentation structure."""
        logger.info("Setting up Sphinx documentation")
        
        # Create Sphinx source directory
        self.sphinx_source.mkdir(parents=True, exist_ok=True)
        
        # Create conf.py if it doesn't exist
        conf_path = self.sphinx_source / 'conf.py'
        if not conf_path.exists():
            self._create_sphinx_conf()
            
        # Create index.rst if it doesn't exist
        index_path = self.sphinx_source / 'index.rst'
        if not index_path.exists():
            self._create_sphinx_index()
            
    def _create_sphinx_conf(self):
        """Create Sphinx configuration file."""
        conf_content = '''# Configuration file for the Sphinx documentation builder.

import os
import sys
sys.path.insert(0, os.path.abspath('../../src/python'))

# Project information
project = 'Auriel AI Pro'
copyright = '2025, Auriel AI Team'
author = 'Auriel AI Team'
release = '1.0.0'

# General configuration
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.todo',
    'sphinx.ext.coverage',
    'sphinx.ext.intersphinx',
    'myst_parser',  # For markdown support
]

# Add any paths that contain templates here
templates_path = ['_templates']

# List of patterns to ignore
exclude_patterns = []

# The theme to use for HTML and HTML Help pages
html_theme = 'sphinx_rtd_theme'

# Static files
html_static_path = ['_static']

# Autodoc settings
autodoc_member_order = 'bysource'
autodoc_typehints = 'description'

# Napoleon settings
napoleon_google_docstrings = True
napoleon_numpy_docstrings = True

# MyST settings
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "tasklist",
]

# Intersphinx mapping
intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
}
'''
        conf_path = self.sphinx_source / 'conf.py'
        conf_path.write_text(conf_content)
        logger.info("Created Sphinx configuration")
        
    def _create_sphinx_index(self):
        """Create Sphinx index file."""
        index_content = '''Auriel AI Pro Documentation
===========================

Welcome to Auriel AI Pro's documentation!

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   getting_started
   api/index
   user_guide/index
   developer_guide/index
   agents/index

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
'''
        index_path = self.sphinx_source / 'index.rst'
        index_path.write_text(index_content)
        logger.info("Created Sphinx index")
        
    def generate_api_docs(self):
        """Generate API documentation using sphinx-apidoc."""
        logger.info("Generating API documentation")
        
        api_dir = self.sphinx_source / 'api'
        api_dir.mkdir(exist_ok=True)
        
        # Run sphinx-apidoc
        cmd = [
            'sphinx-apidoc',
            '-f',  # Force overwrite
            '-o', str(api_dir),  # Output directory
            '-d', '3',  # Maximum depth
            '-e',  # Separate pages for each module
            '-M',  # Module-first
            str(self.source_dir),
            # Exclude patterns
            '*/tests/*',
            '*/__pycache__/*',
        ]
        
        try:
            subprocess.run(cmd, check=True)
            logger.info("API documentation generated successfully")
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to generate API docs: {e}")
            
    def generate_user_guide(self):
        """Generate user guide from markdown files."""
        logger.info("Generating user guide")
        
        user_guide_dir = self.sphinx_source / 'user_guide'
        user_guide_dir.mkdir(exist_ok=True)
        
        # Create user guide index
        index_content = '''User Guide
==========

.. toctree::
   :maxdepth: 2

   installation
   quickstart
   video_processing
   social_media
   analytics
   troubleshooting
'''
        (user_guide_dir / 'index.rst').write_text(index_content)
        
        # Copy markdown files from docs/guides
        guides_src = self.docs_dir / 'guides'
        if guides_src.exists():
            for md_file in guides_src.glob('*.md'):
                shutil.copy2(md_file, user_guide_dir)
                
    def generate_agent_docs(self):
        """Generate documentation for autonomous agents."""
        logger.info("Generating agent documentation")
        
        agents_dir = self.sphinx_source / 'agents'
        agents_dir.mkdir(exist_ok=True)
        
        # Create agents index
        index_content = '''Autonomous Agents
=================

Documentation for the 9 autonomous agents that power Auriel AI.

.. toctree::
   :maxdepth: 2

   security
   architecture
   research
   video_processing
   ai_ml
   testing
   monitoring
   documentation
   ui_ux
'''
        (agents_dir / 'index.rst').write_text(index_content)
        
        # Generate individual agent docs
        agents = [
            'security', 'architecture', 'research', 'video_processing',
            'ai_ml', 'testing', 'monitoring', 'documentation', 'ui_ux'
        ]
        
        for agent in agents:
            agent_content = f'''{agent.replace('_', ' ').title()} Agent
{'=' * (len(agent) + 6)}

.. automodule:: src.agents.{agent}
   :members:
   :undoc-members:
   :show-inheritance:
'''
            (agents_dir / f'{agent}.rst').write_text(agent_content)
            
    def build_html_docs(self):
        """Build HTML documentation using Sphinx."""
        logger.info("Building HTML documentation")
        
        # Ensure build directory exists
        self.sphinx_build.mkdir(parents=True, exist_ok=True)
        
        # Run sphinx-build
        cmd = [
            'sphinx-build',
            '-b', 'html',  # HTML builder
            '-d', str(self.sphinx_build / 'doctrees'),  # Doctree directory
            str(self.sphinx_source),  # Source directory
            str(self.docs_dir / 'html'),  # Output directory
        ]
        
        try:
            subprocess.run(cmd, check=True)
            logger.info("HTML documentation built successfully")
            logger.info(f"Documentation available at: {self.docs_dir / 'html' / 'index.html'}")
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to build HTML docs: {e}")
            
    def generate_all(self):
        """Generate all documentation."""
        logger.info("Starting documentation generation pipeline")
        
        # Set up Sphinx
        self.setup_sphinx()
        
        # Generate different documentation types
        self.generate_api_docs()
        self.generate_user_guide()
        self.generate_agent_docs()
        
        # Build HTML
        self.build_html_docs()
        
        logger.info("Documentation generation complete")
        
    def watch_and_rebuild(self):
        """Watch for changes and rebuild documentation."""
        logger.info("Starting documentation watch mode")
        
        try:
            import watchdog
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
        except ImportError:
            logger.error("watchdog not installed. Install with: pip install watchdog")
            return
            
        class RebuildHandler(FileSystemEventHandler):
            def __init__(self, generator):
                self.generator = generator
                
            def on_modified(self, event):
                if event.src_path.endswith('.py') or event.src_path.endswith('.md'):
                    logger.info(f"File changed: {event.src_path}")
                    self.generator.generate_all()
                    
        event_handler = RebuildHandler(self)
        observer = Observer()
        observer.schedule(event_handler, str(self.source_dir), recursive=True)
        observer.schedule(event_handler, str(self.docs_dir), recursive=True)
        
        observer.start()
        logger.info("Watching for changes. Press Ctrl+C to stop.")
        
        try:
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        observer.join()


def main():
    """Main entry point for documentation generation."""
    parser = argparse.ArgumentParser(description='Generate Auriel AI documentation')
    parser.add_argument('--watch', action='store_true', help='Watch for changes and rebuild')
    parser.add_argument('--api-only', action='store_true', help='Generate only API docs')
    parser.add_argument('--no-build', action='store_true', help='Skip HTML build')
    
    args = parser.parse_args()
    
    # Create generator
    generator = DocumentationGenerator()
    
    if args.watch:
        generator.watch_and_rebuild()
    elif args.api_only:
        generator.setup_sphinx()
        generator.generate_api_docs()
        if not args.no_build:
            generator.build_html_docs()
    else:
        generator.generate_all()


if __name__ == '__main__':
    main()