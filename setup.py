#!/usr/bin/env python
"""
Setup configuration for AP Intelligent Rule Engine.

Provides package installation and CLI commands for running the API, workers, and monitoring.

Usage:
    pip install -e .
    
    CLI Commands:
    - fctg-api: Start FastAPI server
    - fctg-worker: Start Celery worker
    - fctg-flower: Start Flower monitoring dashboard
    - fctg-clean: Cleanup old jobs and results

Author: Ankit Aditya
Date:   2026-02-08
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
with open(requirements_file) as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = ""
if readme_file.exists():
    with open(readme_file, encoding="utf-8") as f:
        long_description = f.read()

setup(
    name="fctg-intelligent-rule-engine",
    version="1.0.0",
    description="Production Rule Engine for Classifying AP Emails with FastAPI & Celery",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Ankit Aditya",
    author_email="ankit.aditya@flightcentre.com",
    url="https://github.com/flightcentre/fctg-supply-ap-intelligent-rule-engine",
    license="Proprietary",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-asyncio>=0.20",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "fctg-api=src.cli.commands:api_command",
            "fctg-worker=src.cli.commands:worker_command",
            "fctg-flower=src.cli.commands:flower_command",
            "fctg-clean=src.cli.commands:cleanup_command",
        ],
    },
    include_package_data=True,
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: System Administrators",
        "License :: Other/Proprietary License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
