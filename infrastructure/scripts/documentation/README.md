# Documentation Generation Pipeline

This directory contains scripts for automatically generating documentation for Auriel AI Pro.

## Features

- **API Documentation**: Automatically generated from Python docstrings
- **User Guides**: Converted from Markdown files
- **Agent Documentation**: Specific docs for each autonomous agent
- **HTML Output**: Beautiful HTML documentation using Sphinx

## Prerequisites

Install the required packages:
```bash
pip install sphinx sphinx-rtd-theme myst-parser
```

For watch mode:
```bash
pip install watchdog
```

## Usage

### Generate All Documentation
```bash
python scripts/documentation/generate_docs.py
```

### Generate Only API Documentation
```bash
python scripts/documentation/generate_docs.py --api-only
```

### Watch Mode (Auto-rebuild on changes)
```bash
python scripts/documentation/generate_docs.py --watch
```

### Skip HTML Build
```bash
python scripts/documentation/generate_docs.py --no-build
```

## Output

Documentation is generated in the following locations:
- **HTML Documentation**: `docs/html/index.html`
- **API Reference**: `docs/sphinx_source/api/`
- **User Guides**: `docs/sphinx_source/user_guide/`
- **Agent Docs**: `docs/sphinx_source/agents/`

## Writing Documentation

### Python Docstrings
Use Google-style or NumPy-style docstrings:
```python
def example_function(param1: str, param2: int) -> bool:
    """Brief description of function.
    
    More detailed description if needed.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When invalid input
    """
```

### Markdown Files
Place Markdown files in `docs/guides/` and they will be automatically included in the user guide.

## Customization

Edit `conf.py` in the Sphinx source directory to customize:
- Theme settings
- Extensions
- Project information
- Build options