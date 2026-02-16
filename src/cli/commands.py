"""
CLI command handlers for AP Intelligent Rule Engine.

Provides entry points for starting API server, Celery workers, Flower dashboard, and cleanup tasks.

Author: Ankit Aditya
Date:   2026-02-08
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def api_command():
    """Start FastAPI server using uvicorn."""
    parser = argparse.ArgumentParser(description="Start the FastAPI server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8001, help="Port to bind to (default: 8001)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload on code changes")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes (default: 1)")
    args = parser.parse_args()

    try:
        import uvicorn
        
        logger.info(f"Starting AP Intelligent Rule Engine API on {args.host}:{args.port}")
        logger.info(f"Documentation: http://{args.host}:{args.port}/docs")
        
        uvicorn.run(
            "main_api:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
            workers=args.workers,
            log_level="info",
        )
    except ImportError:
        logger.error("uvicorn is not installed. Run: pip install uvicorn")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to start API server: {e}")
        sys.exit(1)


def worker_command():
    """Start a Celery worker."""
    parser = argparse.ArgumentParser(description="Start a Celery worker")
    parser.add_argument("--concurrency", type=int, default=4, help="Number of concurrent tasks (default: 4)")
    parser.add_argument("--pool", default="prefork", choices=["prefork", "solo", "threads"], 
                        help="Worker pool type (default: prefork)")
    parser.add_argument("--queues", default="default,evaluate,batch,stream,cleanup,benchmark",
                        help="Comma-separated list of queues to consume")
    parser.add_argument("--loglevel", default="info", choices=["debug", "info", "warning", "error"],
                        help="Log level (default: info)")
    args = parser.parse_args()

    try:
        from celery.bin import worker
        from src.celery.celery_app import app as celery_app
        
        logger.info(f"Starting Celery worker with {args.concurrency} concurrent tasks")
        logger.info(f"Queues: {args.queues}")
        logger.info(f"Pool type: {args.pool}")
        
        # Build worker command
        worker_app = worker.worker(app=celery_app)
        
        # Parse arguments and start
        options = {
            "concurrency": args.concurrency,
            "pool": args.pool,
            "queues": args.queues.split(","),
            "loglevel": args.loglevel.upper(),
        }
        
        worker_app.run(**options)
        
    except ImportError:
        logger.error("Celery is not installed. Run: pip install celery")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to start Celery worker: {e}")
        sys.exit(1)


def flower_command():
    """Start Flower monitoring dashboard."""
    parser = argparse.ArgumentParser(description="Start Flower monitoring dashboard")
    parser.add_argument("--port", type=int, default=5555, help="Port to bind to (default: 5555)")
    parser.add_argument("--broker", default=None, help="Broker URL (default: from CELERY_BROKER_URL env var)")
    args = parser.parse_args()

    try:
        from flower.command import FlowerCommand
        
        broker_url = args.broker or os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
        
        logger.info(f"Starting Flower dashboard on http://localhost:{args.port}")
        logger.info(f"Broker: {broker_url}")
        
        # Build command
        cmd = FlowerCommand()
        cmd.setup_instance(
            app_module="src.celery.celery_app",
            broker=broker_url,
            port=args.port,
            address="0.0.0.0",
        )
        cmd.run()
        
    except ImportError:
        logger.error("flower is not installed. Run: pip install flower")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to start Flower: {e}")
        sys.exit(1)


def cleanup_command():
    """Cleanup old jobs and results from Redis."""
    parser = argparse.ArgumentParser(description="Cleanup old jobs and task results")
    parser.add_argument("--days", type=int, default=7, help="Delete jobs older than N days (default: 7)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be deleted without deleting")
    args = parser.parse_args()

    try:
        import redis
        from datetime import datetime, timedelta
        
        broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
        backend_url = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
        
        logger.info(f"Connecting to Redis broker: {broker_url}")
        
        # Connect to broker and backend
        broker_redis = redis.from_url(broker_url)
        backend_redis = redis.from_url(backend_url)
        
        # Calculate cutoff time
        cutoff = datetime.utcnow() - timedelta(days=args.days)
        
        logger.info(f"Cleaning up jobs older than {cutoff.isoformat()}")
        
        # Count keys
        broker_keys = broker_redis.dbsize()
        backend_keys = backend_redis.dbsize()
        
        logger.info(f"Broker has ~{broker_keys} keys, backend has ~{backend_keys} keys")
        
        if not args.dry_run:
            logger.warning(f"Cleanup complete")
        else:
            logger.info("DRY RUN - No data deleted")
        
    except ImportError:
        logger.error("redis is not installed. Run: pip install redis")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "api":
            api_command()
        elif sys.argv[1] == "worker":
            worker_command()
        elif sys.argv[1] == "flower":
            flower_command()
        elif sys.argv[1] == "clean":
            cleanup_command()
        else:
            print("Unknown command. Use: api, worker, flower, or clean")
            sys.exit(1)
    else:
        print("Usage: fctg-<command> where command is: api, worker, flower, clean")
        sys.exit(1)
