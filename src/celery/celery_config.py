"""
Celery configuration settings.

Configures:
- Redis as message broker
- Task queuing and routing
- Result backend (CosmosDB)
- Worker settings and timeouts
- Error handling and retries
"""

import os
from kombu import Exchange, Queue


class Config:
    """Celery configuration class."""

    # Broker settings (Redis)
    broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    broker_connection_retry_on_startup = True
    broker_connection_retry = True
    broker_connection_max_retries = 10

    # Result backend settings
    result_backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
    result_expires = 3600  # Results expire after 1 hour
    result_persistent = True

    # Task settings
    task_serializer = "json"
    accept_content = ["json", "msgpack"]
    result_serializer = "json"
    timezone = "UTC"
    enable_utc = True

    # Task execution settings
    task_track_started = True
    task_time_limit = 30 * 60  # 30 minutes hard limit
    task_soft_time_limit = 25 * 60  # 25 minutes soft limit (sends SoftTimeLimitExceeded)
    task_acks_late = True  # Acknowledge after task execution
    worker_prefetch_multiplier = 4  # Prefetch 4 tasks per worker

    # Retry settings
    task_autoretry_for = (Exception,)
    task_max_retries = 3
    task_default_retry_delay = 60  # 60 seconds initial delay

    # Queue configuration
    task_default_queue = "default"
    task_default_exchange = "tasks"
    task_default_exchange_type = "direct"
    task_default_routing_key = "default"

    # Define task routes for different task types
    task_routes = {
        "src.celery.celery_tasks.evaluate_single": {"queue": "evaluate"},
        "src.celery.celery_tasks.evaluate_batch": {"queue": "batch"},
        "src.celery.celery_tasks.evaluate_stream": {"queue": "stream"},
        "src.celery.celery_tasks.cleanup_job": {"queue": "cleanup"},
        "src.celery.celery_tasks.benchmark_evaluation": {"queue": "benchmark"},
    }

    # Define task queues with priority
    task_queues = (
        Queue(
            name="default",
            exchange=Exchange("tasks", type="direct"),
            routing_key="default",
            queue_arguments={"x-max-priority": 10},
        ),
        Queue(
            name="evaluate",
            exchange=Exchange("tasks", type="direct"),
            routing_key="evaluate",
            queue_arguments={"x-max-priority": 10},
        ),
        Queue(
            name="batch",
            exchange=Exchange("tasks", type="direct"),
            routing_key="batch",
            queue_arguments={"x-max-priority": 5},
        ),
        Queue(
            name="stream",
            exchange=Exchange("tasks", type="direct"),
            routing_key="stream",
            queue_arguments={"x-max-priority": 3},
        ),
        Queue(
            name="cleanup",
            exchange=Exchange("tasks", type="direct"),
            routing_key="cleanup",
            queue_arguments={"x-max-priority": 1},
        ),
        Queue(
            name="benchmark",
            exchange=Exchange("tasks", type="direct"),
            routing_key="benchmark",
            queue_arguments={"x-max-priority": 2},
        ),
    )

    # Worker settings
    worker_log_format = "[%(asctime)s: %(levelname)s/%(processName)s] %(message)s"
    worker_task_log_format = "[%(asctime)s: %(levelname)s/%(processName)s] [%(task_name)s(%(task_id)s)] %(message)s"

    # Dead letter queue (for failed tasks)
    task_reject_on_worker_lost = True
    worker_disable_rate_limits = False
    worker_max_tasks_per_child = 1000  # Restart worker after 1000 tasks to avoid memory leaks

    # Error handling
    task_annotations = {
        "*": {
            "rate_limit": "100/m",  # 100 tasks per minute
            "time_limit": 30 * 60,  # 30 minutes
        }
    }

    # Beat schedule (for scheduled tasks) - for Phase 6C
    beat_schedule = {
        "cleanup-old-jobs": {
            "task": "src.celery.celery_tasks.cleanup_job",
            "schedule": 3600.0,  # Every hour
            "args": (),
        },
        "benchmark-periodic": {
            "task": "src.celery.celery_tasks.benchmark_evaluation",
            "schedule": 86400.0,  # Every 24 hours
            "args": (),
        },
    }

    # Monitoring
    CELERY_SEND_TASK_ERROR_EMAILS = True
    CELERY_TASK_SEND_ERROR_EMAILS = True
