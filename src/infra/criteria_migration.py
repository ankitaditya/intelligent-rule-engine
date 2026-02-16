"""
Criteria Migration Tool

Migrates existing JSON criteria files into CosmosDB.
Useful for initial setup and data migration.

Usage:
    python -m src.infra.criteria_migration

Author: Ankit Aditya
Date: 2026-02-06
"""

import os
import json
import logging
from pathlib import Path

from src.infra.cosmos_client import CosmosDBClient
from src.infra.criteria_store import CriteriaStore
from src.api.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def migrate_from_json():
    """
    Migrate criteria from JSON files to CosmosDB.
    
    Looks for criteria JSON files in src/config/criteria/ directory.
    """
    try:
        logger.info("Starting criteria migration from JSON to CosmosDB...")
        
        # Initialize CosmosDB client
        if not settings.cosmos_endpoint or not settings.cosmos_key:
            raise RuntimeError(
                "CosmosDB credentials not configured. "
                "Set COSMOS_ENDPOINT and COSMOS_KEY in .env"
            )
        
        cosmos = CosmosDBClient(
            endpoint=settings.cosmos_endpoint,
            key=settings.cosmos_key,
            database_name=settings.cosmos_database,
        )
        
        # Initialize criteria store
        store = CriteriaStore(cosmos, cache_enabled=False)
        
        # Find criteria JSON files
        criteria_dir = Path("src/config/criteria")
        if not criteria_dir.exists():
            logger.warning(f"Criteria directory not found: {criteria_dir}")
            return
        
        json_files = list(criteria_dir.glob("*.json"))
        logger.info(f"Found {len(json_files)} criteria files")
        
        if not json_files:
            logger.warning("No JSON criteria files found to migrate")
            return
        
        # Migrate each file
        migrated = 0
        failed = 0
        
        for json_file in json_files:
            try:
                logger.info(f"Processing: {json_file.name}")
                
                with open(json_file, "r", encoding="utf-8") as f:
                    criteria_data = json.load(f)
                
                # Process each criteria class in the file
                for class_name, class_criteria in criteria_data.items():
                    if not isinstance(class_criteria, dict):
                        logger.warning(f"Skipping invalid criteria: {class_name}")
                        continue
                    
                    try:
                        # Extract rule
                        rule = class_criteria.get("rule", {})
                        description = class_criteria.get(
                            "description", 
                            f"Migrated from {json_file.name}"
                        )
                        
                        # Save to CosmosDB
                        success, message = store.save_criteria(
                            class_name=class_name,
                            rule=rule,
                            created_by="migration",
                            description=description,
                            tags=["migrated"],
                        )
                        
                        if success:
                            logger.info(f"✓ Migrated: {class_name}")
                            migrated += 1
                        else:
                            logger.error(f"✗ Failed to migrate {class_name}: {message}")
                            failed += 1
                            
                    except Exception as e:
                        logger.error(f"Error migrating {class_name}: {e}")
                        failed += 1
                
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in {json_file.name}: {e}")
                failed += 1
            except Exception as e:
                logger.error(f"Error processing {json_file.name}: {e}")
                failed += 1
        
        # Summary
        logger.info("=" * 60)
        logger.info("Migration Summary")
        logger.info("=" * 60)
        logger.info(f"Successfully migrated: {migrated}")
        logger.info(f"Failed: {failed}")
        logger.info(f"Total: {migrated + failed}")
        logger.info("=" * 60)
        
        if failed == 0:
            logger.info("✓ Migration completed successfully!")
        else:
            logger.warning(f"⚠ Migration completed with {failed} errors")
        
        return migrated > 0
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise


if __name__ == "__main__":
    migrate_from_json()
