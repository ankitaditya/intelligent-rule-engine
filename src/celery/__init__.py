"""
Celery task queue and distributed processing module.

This module provides:
- Distributed task execution
- Job management and persistence
- Result streaming and pagination
- Automatic retry and error handling
"""

from .celery_app import app

__all__ = ["app"]
