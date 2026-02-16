#!/usr/bin/env python
"""
Celery worker startup script.

Runs Celery workers with proper signal handling and configuration.

Usage:
    # Single worker
    python -m src.celery.celery_worker

    # Multiple workers with concurrency
    celery -A src.celery worker --loglevel=info -c 4

    # With Flower monitoring
    celery -A src.celery flower --port=5555
"""

import os
import sys
import logging
from logging.handlers import RotatingFileHandler
import signal

# Configure logging
log_level = os.getenv("CELERY_LOG_LEVEL", "INFO")
log_file = os.getenv("CELERY_LOG_FILE", "celery_worker.log")

# Create logger
logger = logging.getLogger("celery")
logger.setLevel(getattr(logging, log_level))

# File handler with rotation
file_handler = RotatingFileHandler(
    log_file,
    maxBytes=10 * 1024 * 1024,  # 10MB
    backupCount=5,
)
file_handler.setLevel(getattr(logging, log_level))

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(getattr(logging, log_level))

# Formatter
formatter = logging.Formatter(
    "[%(asctime)s: %(levelname)s/%(processName)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# Add handlers
logger.addHandler(file_handler)
logger.addHandler(console_handler)


def start_worker():
    """Start Celery worker."""
    from src.celery.celery_app import app

    logger.info("Starting Celery worker...")
    logger.info(f"Broker: {os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/0')}")
    logger.info(f"Log Level: {log_level}")

    # Worker configuration
    worker_config = {
        "loglevel": log_level,
        "concurrency": int(os.getenv("CELERY_WORKER_CONCURRENCY", 4)),
        "prefetch_multiplier": 4,
        "max_tasks_per_child": 1000,
        "disable_rate_limits": False,
        "pool": os.getenv("CELERY_POOL", "prefork"),  # prefork, solo, threads
        "time_limit": 30 * 60,  # 30 minutes
        "soft_time_limit": 25 * 60,  # 25 minutes
    }

    logger.info(f"Worker config: {worker_config}")

    try:
        app.worker_main(
            [
                "worker",
                "--loglevel=" + log_level,
                f"--concurrency={worker_config['concurrency']}",
                "--prefetch-multiplier=4",
                "--max-tasks-per-child=1000",
                "--time-limit=1800",
                "--soft-time-limit=1500",
            ]
        )
    except KeyboardInterrupt:
        logger.info("Celery worker stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Celery worker error: {e}", exc_info=True)
        sys.exit(1)


def signal_handler(signum, frame):
    """Handle signals gracefully."""
    logger.info(f"Received signal {signum}, shutting down...")
    sys.exit(0)


if __name__ == "__main__":
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Start worker
    start_worker()
