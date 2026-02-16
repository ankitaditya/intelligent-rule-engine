"""
Migration Script: JSON Criteria to CosmosDB

One-time migration to populate CosmosDB criteria store from existing JSON files.
This script safely converts the current file-based criteria to the new versioned
CosmosDB store.

Usage:
    python -m src.infra.migrate_criteria --connection-string "<cosmos_connection_string>"

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
import json
import argparse
import sys
from pathlib import Path
from typing import Dict, Any

from src.rule_engine.config import ConfigLoader
from src.infra.cosmos_client import CosmosDBClient
from src.infra.criteria_store import CriteriaStore
from src.infra.audit_log import AuditLog


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def migrate_criteria_to_cosmos(connection_string: str) -> bool:
    """
    Migrate existing JSON criteria to CosmosDB.

    Args:
        connection_string: Azure Cosmos DB connection string

    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info("Starting criteria migration to CosmosDB...")

        # Load existing JSON criteria
        logger.info("Loading existing criteria from JSON...")
        config_loader = ConfigLoader()
        json_criteria = config_loader.load_criteria()

        if not json_criteria:
            logger.error("No criteria found in JSON file")
            return False

        logger.info(f"Found {len(json_criteria)} criteria entries to migrate")

        # Initialize CosmosDB client
        logger.info("Connecting to CosmosDB...")
        cosmos_client = CosmosDBClient(
            connection_string=connection_string,
            database_name="intelligent_rule_engine",
        )

        # Initialize stores
        criteria_store = CriteriaStore(cosmos_client)
        audit_log = AuditLog(cosmos_client)

        # Migrate each criteria
        migrated = 0
        failed = 0

        for class_name, criteria_data in json_criteria.items():
            try:
                # Extract rule from criteria
                if isinstance(criteria_data, dict) and "rule" in criteria_data:
                    rule = criteria_data["rule"]
                else:
                    logger.warning(f"Invalid criteria format for {class_name}, skipping")
                    failed += 1
                    continue

                # Save to CosmosDB as version 1
                success, message = criteria_store.save_criteria(
                    class_name=class_name,
                    rule=rule,
                    created_by="migration_system",
                    description="Migrated from JSON file",
                    tags=["migrated", "v1"],
                )

                if success:
                    # Log the migration
                    audit_log.log_action(
                        action="criteria_migrated",
                        actor="migration_system",
                        class_name=class_name,
                        version_id=1,
                        details={
                            "source": "json_file",
                            "timestamp": "2024-11-20T00:00:00Z",
                        },
                        status="success",
                    )

                    logger.info(f"✓ Migrated {class_name}")
                    migrated += 1
                else:
                    logger.error(f"✗ Failed to migrate {class_name}: {message}")
                    failed += 1

            except Exception as e:
                logger.error(f"✗ Error migrating {class_name}: {e}")
                failed += 1

        # Summary
        logger.info("=" * 60)
        logger.info(f"Migration completed:")
        logger.info(f"  - Successfully migrated: {migrated}")
        logger.info(f"  - Failed: {failed}")
        logger.info(f"  - Total: {migrated + failed}")
        logger.info("=" * 60)

        cosmos_client.close()

        return failed == 0

    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False


def verify_migration(connection_string: str) -> bool:
    """
    Verify migration by checking CosmosDB contains all criteria.

    Args:
        connection_string: Azure Cosmos DB connection string

    Returns:
        True if all criteria migrated successfully
    """
    try:
        logger.info("Verifying migration...")

        # Load original JSON
        config_loader = ConfigLoader()
        json_criteria = config_loader.load_criteria()
        json_count = len(json_criteria)

        # Check CosmosDB
        cosmos_client = CosmosDBClient(
            connection_string=connection_string,
            database_name="intelligent_rule_engine",
        )
        criteria_store = CriteriaStore(cosmos_client)

        cosmos_classes = criteria_store.list_all_classes()
        cosmos_count = len(cosmos_classes)

        logger.info(f"JSON criteria: {json_count}")
        logger.info(f"CosmosDB criteria: {cosmos_count}")

        if json_count == cosmos_count:
            logger.info("✓ Migration verified - all criteria present in CosmosDB")
            return True
        else:
            logger.warning(
                f"✗ Mismatch - expected {json_count}, found {cosmos_count}"
            )
            return False

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Migrate criteria from JSON to CosmosDB"
    )
    parser.add_argument(
        "--connection-string",
        required=True,
        help="Azure Cosmos DB connection string",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify existing migration without running migration",
    )

    args = parser.parse_args()

    if args.verify_only:
        success = verify_migration(args.connection_string)
    else:
        success = migrate_criteria_to_cosmos(args.connection_string)
        if success:
            verify_migration(args.connection_string)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
