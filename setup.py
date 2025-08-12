#!/usr/bin/env python3
"""
Setup file for Abraham Orchestration System.
This provides compatibility with older deployment systems that may not fully support pyproject.toml.
"""

from setuptools import setup, find_packages

setup(
    name="abraham-orchestration-system",
    version="0.1.0",
    description="Compliance-grade modular agent orchestration system with comprehensive audit trails and multi-agent coordination",
    author="Abraham System",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "aiohttp>=3.12.15",
        "flask>=3.1.1", 
        "flask-cors>=6.0.1",
        "jsonschema>=4.25.0",
        "psutil>=7.0.0",
        "requests>=2.32.4",
    ],
    python_requires=">=3.11",
    entry_points={
        'console_scripts': [
            'abraham=main:main',
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)