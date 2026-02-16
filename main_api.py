"""
Main Entry Point - FastAPI Server with Celery Integration

Single unified entry point for the Intelligent Rule Engine API with async task support.

Features:
- Sync evaluation: POST /api/v1/evaluate
- Async evaluation: POST /api/v1/evaluate/async
- Task status: GET /api/v1/tasks/{task_id}
- Task results: GET /api/v1/tasks/{task_id}/result
- Task cancellation: DELETE /api/v1/tasks/{task_id}
- WebSocket updates: GET /ws/tasks/{task_id}
- API documentation: /docs (Swagger UI)

Usage:
    python main_api.py [--host 0.0.0.0] [--port 8001] [--reload]
    
Or with uvicorn directly:
    uvicorn main_api:app --host 0.0.0.0 --port 8001 --reload

Author: Ankit Aditya
Date:   2026-02-08
"""

import logging
import sys
import argparse
from datetime import datetime
from typing import Optional
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.utils import get_openapi
from contextlib import asynccontextmanager
import asyncio

from src.api.app import create_app as create_base_app
from src.api.config import settings, validate_settings
from src.celery.celery_app import app as celery_app
from src.api.routes import auth
from src.api.routes import rule_sets
from src.api.routes import users
from src.auth.dependencies import get_current_user
# from src.models.output_schema import EvaluationResult

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# Global state for task subscriptions (WebSocket)
class ConnectionManager:
    """Manage WebSocket connections for real-time task updates."""
    
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, task_id: str, websocket: WebSocket):
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = []
        self.active_connections[task_id].append(websocket)

    def disconnect(self, task_id: str, websocket: WebSocket):
        if task_id in self.active_connections:
            self.active_connections[task_id].remove(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]

    async def broadcast(self, task_id: str, message: dict):
        if task_id in self.active_connections:
            disconnected = []
            for ws in self.active_connections[task_id]:
                try:
                    await ws.send_json(message)
                except Exception:
                    disconnected.append(ws)
            
            # Clean up disconnected clients
            for ws in disconnected:
                self.disconnect(task_id, ws)


manager = ConnectionManager()


class AppMetrics:
    """Application metrics tracking."""

    def __init__(self):
        self.total_evaluations = 0
        self.total_async_tasks = 0
        self.total_errors = 0
        self.start_time = datetime.now()

    def get_uptime_seconds(self) -> int:
        return int((datetime.now() - self.start_time).total_seconds())


app_metrics = AppMetrics()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management."""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    validate_settings()
    
    # Initialize CosmosDB
    try:
        from src.api.dependencies import initialize_cosmos, shutdown_cosmos
        initialize_cosmos()
        logger.info("CosmosDB initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize CosmosDB: {e}")
    
    # Verify Celery connection
    try:
        celery_app.control.inspect().ping()
        logger.info("Celery workers available")
    except Exception as e:
        logger.warning(f"Celery workers not available: {e}")
    
    logger.info("Application started successfully")
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    logger.info(f"Total evaluations: {app_metrics.total_evaluations}")
    logger.info(f"Total async tasks: {app_metrics.total_async_tasks}")
    logger.info(f"Total errors: {app_metrics.total_errors}")
    
    try:
        from src.api.dependencies import shutdown_cosmos
        shutdown_cosmos()
        logger.info("CosmosDB connection closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


def create_app() -> FastAPI:
    """Create FastAPI application with Celery integration."""
    
    # Create base app from src/api/app.py
    app = create_base_app()
    
    # Custom OpenAPI schema to serve with /api/v1 prefix
    def custom_openapi():
        """
        Generate OpenAPI schema with /api/v1 prefix for all paths.
        This ensures docs are available at /api/openapi.json with correct path prefixes.
        """
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title="AP Intelligent Rule Engine API",
            version="1.0.0",
            description="API for evaluating AP classification rules using multi-strategy evaluation",
            routes=app.routes,
        )
        
        # Transform all paths to add /api/v1 prefix if not already present
        new_paths = {}
        for path, path_item in openapi_schema.get("paths", {}).items():
            if not path.startswith("/api"):
                new_paths[f"/api/v1{path}"] = path_item
            else:
                new_paths[path] = path_item
        
        openapi_schema["paths"] = new_paths
        
        # Add servers section
        openapi_schema["servers"] = [
            {"url": "/api/v1", "description": "API v1 (with /api/v1 prefix)"},
            {"url": "/", "description": "Root server"},
        ]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    
    app.openapi = custom_openapi
    
    # Add auth routes (public endpoints)
    app.include_router(auth.router, prefix="/api/v1", tags=["Authentication"])
    
    # Add rule set routes
    app.include_router(rule_sets.router, prefix="/api/v1", tags=["Rule Sets"])
    
    # Add user management routes (admin-only)
    app.include_router(users.router, prefix="/api/v1", tags=["User Management"])
    
    # Add Celery integration endpoints
    
    @app.post("/api/v1/evaluate/async", tags=["Evaluation"])
    async def evaluate_async(request: Request, current_user = Depends(get_current_user)):
        """
        Submit an evaluation task asynchronously via Celery.
        
        **Authentication:** Requires valid JWT token in Authorization header
        
        Returns immediately with task_id for polling/WebSocket updates.
        
        Request body: {"text": "email content", "criteria_id": "optional"}
        Response: {"task_id": "uuid", "status": "submitted", "result_url": "/api/v1/tasks/uuid/result"}
        """
        try:
            body = await request.json()
            text = body.get("text", "").strip()
            criteria_id = body.get("criteria_id", "fctg-5-issue-type-version1")
            
            if not text:
                raise HTTPException(status_code=400, detail="Text field is required")
            
            # Submit task to Celery
            task = celery_app.send_task(
                "src.celery.celery_tasks.evaluate_single",
                args=(text,),
                kwargs={"criteria_id": criteria_id},
                queue="evaluate"
            )
            
            app_metrics.total_async_tasks += 1
            
            logger.info(f"Async evaluation submitted by {current_user.email}: task_id={task.id}")
            
            return {
                "task_id": task.id,
                "status": "submitted",
                "message": "Task submitted to evaluation queue",
                "result_url": f"/api/v1/tasks/{task.id}/result",
                "status_url": f"/api/v1/tasks/{task.id}",
                "websocket_url": f"ws://localhost:{settings.port}/ws/tasks/{task.id}",
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error submitting async task: {e}")
            app_metrics.total_errors += 1
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/v1/tasks/{task_id}", tags=["Tasks"])
    async def get_task_status(task_id: str):
        """
        Get the status of a submitted task.
        
        Returns:
        - task_id: UUID of the task
        - state: PENDING, STARTED, SUCCESS, FAILURE, RETRY
        - progress: Percentage complete (if available)
        - result: Evaluation result (if complete)
        - error: Error message (if failed)
        """
        try:
            result = celery_app.AsyncResult(task_id)
            
            response = {
                "task_id": task_id,
                "state": result.state,
                "progress": 0 if result.state == "PENDING" else 100,
            }
            
            if result.state == "SUCCESS":
                response["result"] = result.result
            elif result.state == "FAILURE":
                response["error"] = str(result.info)
            elif result.state == "RETRY":
                response["error"] = str(result.info)
            
            return response
            
        except Exception as e:
            logger.error(f"Error getting task status: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/api/v1/tasks/{task_id}/result", tags=["Tasks"])
    async def get_task_result(task_id: str):
        """
        Get the result of a completed task.
        
        Returns evaluation result or error if task failed/not complete.
        """
        try:
            result = celery_app.AsyncResult(task_id)
            
            if result.state == "PENDING":
                raise HTTPException(status_code=202, detail="Task is still pending")
            elif result.state == "FAILURE":
                raise HTTPException(status_code=500, detail=f"Task failed: {result.info}")
            elif result.state == "RETRY":
                raise HTTPException(status_code=202, detail=f"Task retry in progress: {result.info}")
            
            return result.result
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting task result: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.delete("/api/v1/tasks/{task_id}", tags=["Tasks"])
    async def cancel_task(task_id: str, current_user = Depends(get_current_user)):
        """
        Cancel a submitted task.
        
        **Authentication:** Requires valid JWT token in Authorization header
        
        Returns:
        - task_id: UUID of the task
        - cancelled: Whether cancellation was successful
        - message: Status message
        """
        try:
            celery_app.control.revoke(task_id, terminate=True)
            logger.info(f"Task cancelled by {current_user.email}: {task_id}")
            
            return {
                "task_id": task_id,
                "cancelled": True,
                "message": "Task revoked and terminated",
            }
            
        except Exception as e:
            logger.error(f"Error cancelling task: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.websocket("/ws/tasks/{task_id}")
    async def websocket_task_updates(websocket: WebSocket, task_id: str):
        """
        WebSocket endpoint for real-time task status updates.
        
        Maintains connection and sends updates as task state changes.
        Closes when task completes.
        """
        await manager.connect(task_id, websocket)
        logger.info(f"WebSocket connected: task_id={task_id}")
        
        try:
            # Send initial status
            result = celery_app.AsyncResult(task_id)
            await websocket.send_json({
                "event": "connected",
                "task_id": task_id,
                "state": result.state,
                "timestamp": datetime.now().isoformat(),
            })
            
            # Poll for updates every 1 second
            last_state = result.state
            while True:
                await asyncio.sleep(1)
                
                result = celery_app.AsyncResult(task_id)
                
                if result.state != last_state:
                    logger.debug(f"Task state changed: {last_state} -> {result.state}")
                    
                    await websocket.send_json({
                        "event": "status_update",
                        "task_id": task_id,
                        "state": result.state,
                        "timestamp": datetime.now().isoformat(),
                    })
                    
                    last_state = result.state
                    
                    if result.state == "SUCCESS":
                        await websocket.send_json({
                            "event": "completed",
                            "task_id": task_id,
                            "state": "SUCCESS",
                            "result": result.result,
                            "timestamp": datetime.now().isoformat(),
                        })
                        break
                    elif result.state in ("FAILURE", "REVOKED"):
                        await websocket.send_json({
                            "event": "error",
                            "task_id": task_id,
                            "state": result.state,
                            "error": str(result.info),
                            "timestamp": datetime.now().isoformat(),
                        })
                        break
                
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected: task_id={task_id}")
            manager.disconnect(task_id, websocket)
        except Exception as e:
            logger.error(f"WebSocket error for task {task_id}: {e}")
            manager.disconnect(task_id, websocket)
            await websocket.close(code=1011, reason=str(e))

    # Middleware for metrics
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Log all HTTP requests and track metrics."""
        start_time = datetime.now()
        response = await call_next(request)
        duration_ms = (datetime.now() - start_time).total_seconds() * 1000

        if "evaluate" in request.url.path and request.method == "POST":
            if "/async" not in request.url.path:
                app_metrics.total_evaluations += 1
        
        if not (200 <= response.status_code < 300):
            app_metrics.total_errors += 1

        logger.debug(
            f"{request.method} {request.url.path} - Status: {response.status_code} - {duration_ms:.2f}ms"
        )
        return response

    # Health check endpoint
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint for load balancers."""
        try:
            result = celery_app.control.inspect().ping()
            workers_available = bool(result)
        except Exception:
            workers_available = False
        
        return {
            "status": "healthy",
            "app": settings.app_name,
            "version": settings.app_version,
            "uptime_seconds": app_metrics.get_uptime_seconds(),
            "celery_workers": workers_available,
            "timestamp": datetime.now().isoformat(),
        }
    
    # OpenAPI schema endpoint (for frontend to fetch docs)
    @app.get("/api/openapi.json", tags=["Documentation"], include_in_schema=False)
    async def get_openapi_schema():
        """
        Serve OpenAPI schema at /api/openapi.json for frontend doc display.
        This allows the React frontend to fetch and render Swagger UI with correct paths.
        """
        return app.openapi()
    
    # SPA Fallback Routes: Serve index.html for frontend paths (non-API routes)
    # These routes allow React Router to handle client-side routing on reload
    rule_builder_dist = Path(__file__).parent / "rule-builder" / "dist"
    
    @app.get("/", tags=["Frontend"], include_in_schema=False)
    async def serve_root():
        """Serve index.html for root path."""
        index_file = rule_builder_dist / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built. Run: npm run build in rule-builder/")
    
    @app.get("/{full_path:path}", tags=["Frontend"], include_in_schema=False)
    async def serve_spa(full_path: str):
        """
        Serve static files or index.html for all non-API routes.
        This enables React Router to handle client-side routing.
        
        Priority:
        1. If API/special route → 404 (handled by other routes)
        2. If file exists in dist → serve it (assets, images, etc.)
        3. Otherwise → serve index.html (SPA fallback for frontend routes)
        """
        # Don't intercept API, WebSocket, or special routes
        if any(full_path.startswith(prefix) for prefix in ["api/", "ws/", "openapi"]):
            raise HTTPException(status_code=404, detail=f"Not Found: {full_path}")
        
        # Try to serve actual file if it exists (handles /assets/*, images, etc.)
        file_path = rule_builder_dist / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        
        # Otherwise, serve index.html (SPA fallback for frontend routes like /datasets)
        index_file = rule_builder_dist / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built. Run: npm run build in rule-builder/")
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start the FastAPI server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8001, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--workers", type=int, default=1, help="Number of worker processes")
    
    args = parser.parse_args()
    
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Server: {args.host}:{args.port}")
    logger.info(f"Documentation: http://{args.host}:{args.port}/docs")
    
    uvicorn.run(
        "main_api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        workers=args.workers,
        log_level="info",
    )
