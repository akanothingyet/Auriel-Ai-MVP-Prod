#!/usr/bin/env python3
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