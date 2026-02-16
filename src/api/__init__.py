"""
API Module

FastAPI application for the Intelligent Rule Engine.
Provides REST endpoints for evaluation, criteria management, and monitoring.

Author: Ankit Aditya
Date:   2024-11-20
"""

from src.api.app import create_app

__all__ = ["create_app"]
