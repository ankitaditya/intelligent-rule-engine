"""
Celery application initialization and configuration.

Sets up the distributed task queue with Redis broker and CosmosDB result backend.
"""

import os
from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure
import logging

logger = logging.getLogger(__name__)

# Create Celery app instance
app = Celery(__name__)

# Load configuration from celery_config module
app.config_from_object("src.celery.celery_config:Config")

# Import tasks to ensure they're registered
from . import celery_tasks  # noqa: F401, E402

# Signal handlers for logging
@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **kw):
    """Log when a task starts."""
    logger.info(f"Task {task.name} (ID: {task_id}) started")


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **kw):
    """Log when a task completes successfully."""
    logger.info(f"Task {task.name} (ID: {task_id}) completed successfully")


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None, **kw):
    """Log when a task fails."""
    logger.error(
        f"Task {sender.name} (ID: {task_id}) failed with exception: {exception}",
        exc_info=(type(exception), exception, traceback)
    )


if __name__ == "__main__":
    app.start()
