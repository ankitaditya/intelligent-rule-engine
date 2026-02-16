#!/usr/bin/env python3
"""
Startup Script - Initialize All Components

Initializes CosmosDB, loads criteria, and starts the API server.

Usage:
    python startup.py                    # Start with existing data
    python startup.py --migrate          # Migrate JSON criteria to CosmosDB
    python startup.py --migrate --fresh  # Fresh migration (clear existing)

Author: Ankit Aditya
Date: 2026-02-06
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def check_env_file():
    """Check if .env file exists, create from example if needed"""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if env_file.exists():
        logger.info("✓ .env file found")
        return True
    
    if not env_example.exists():
        logger.error("✗ Neither .env nor .env.example found")
        return False
    
    logger.warning(".env file not found, creating from .env.example")
    logger.warning("⚠ You must edit .env and set COSMOS_ENDPOINT and COSMOS_KEY")
    
    # Copy example to .env
    with open(env_example, "r") as f:
        content = f.read()
    
    with open(env_file, "w") as f:
        f.write(content)
    
    logger.info("✓ Created .env file from .env.example")
    logger.warning("⚠ IMPORTANT: Edit .env and configure your CosmosDB credentials!")
    
    return True


def check_cosmos_credentials():
    """Verify CosmosDB credentials are configured"""
    from src.api.config import settings
    
    if not settings.cosmos_endpoint or settings.cosmos_endpoint.startswith("https://your"):
        logger.error("✗ COSMOS_ENDPOINT not configured in .env")
        return False
    
    if not settings.cosmos_key or settings.cosmos_key.startswith("your"):
        logger.error("✗ COSMOS_KEY not configured in .env")
        return False
    
    logger.info("✓ CosmosDB credentials configured")
    return True


def initialize_cosmos():
    """Initialize CosmosDB connection and containers"""
    try:
        logger.info("Initializing CosmosDB...")
        
        from src.api.dependencies import initialize_cosmos as init_cosmos
        init_cosmos()
        
        logger.info("✓ CosmosDB initialized")
        return True
        
    except Exception as e:
        logger.error(f"✗ Failed to initialize CosmosDB: {e}")
        return False


def migrate_criteria():
    """Migrate criteria from JSON files to CosmosDB"""
    try:
        logger.info("Migrating criteria from JSON to CosmosDB...")
        
        from src.infra.criteria_migration import migrate_from_json
        success = migrate_from_json()
        
        if success:
            logger.info("✓ Criteria migration completed")
            return True
        else:
            logger.warning("⚠ No criteria were migrated")
            return True  # Not a fatal error
            
    except Exception as e:
        logger.error(f"✗ Criteria migration failed: {e}")
        return False


def start_server():
    """Start the FastAPI server"""
    try:
        logger.info("Starting FastAPI server...")
        logger.info("Server will be available at http://localhost:8000")
        logger.info("API docs available at http://localhost:8000/docs")
        
        import uvicorn
        from src.api.app import create_app
        
        app = create_app()
        
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info",
        )
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"✗ Server startup failed: {e}")
        return False
    
    return True


def main():
    """Main startup orchestration"""
    parser = argparse.ArgumentParser(
        description="Intelligent Rule Engine - Startup Script"
    )
    parser.add_argument(
        "--migrate",
        action="store_true",
        help="Migrate criteria from JSON files to CosmosDB"
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Start fresh (clear existing criteria before migration)"
    )
    
    args = parser.parse_args()
    
    logger.info("=" * 60)
    logger.info("Intelligent Rule Engine - Startup")
    logger.info("=" * 60)
    
    # Step 1: Check .env file
    logger.info("\n[1/4] Checking configuration...")
    if not check_env_file():
        logger.error("Configuration check failed")
        sys.exit(1)
    
    # Step 2: Verify credentials
    logger.info("\n[2/4] Verifying CosmosDB credentials...")
    if not check_cosmos_credentials():
        logger.error("Credential verification failed")
        logger.error("Please configure COSMOS_ENDPOINT and COSMOS_KEY in .env")
        sys.exit(1)
    
    # Step 3: Initialize CosmosDB
    logger.info("\n[3/4] Initializing CosmosDB...")
    if not initialize_cosmos():
        logger.error("CosmosDB initialization failed")
        sys.exit(1)
    
    # Step 4: Optional migration
    if args.migrate:
        logger.info("\n[4/4] Migrating criteria...")
        if args.fresh:
            logger.warning("⚠ Fresh migration requested (would clear existing)")
            # TODO: Implement fresh migration if needed
        
        if not migrate_criteria():
            logger.error("Criteria migration failed")
            sys.exit(1)
    else:
        logger.info("\n[4/4] Skipping criteria migration")
        logger.info("(Use --migrate flag to load criteria from JSON files)")
    
    # Step 5: Start server
    logger.info("\n" + "=" * 60)
    logger.info("Starting server...")
    logger.info("=" * 60 + "\n")
    
    if not start_server():
        sys.exit(1)


if __name__ == "__main__":
    main()
