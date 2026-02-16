"""
CosmosDB Database Seeder

Initializes CosmosDB with containers and seeds example data.

Usage:
    python -m src.infra.cosmos_seeder
    or
    from src.infra.cosmos_seeder import seed_database
    seed_database()

Author: Ankit Aditya
Date:   2026-02-06
"""

import logging
import os
from typing import Dict, List, Any
from src.infra.cosmos_client import CosmosDBClient
from src.infra.cosmos_models import generate_all_sample_data, DocumentType
from src.api.config import settings

logger = logging.getLogger(__name__)


class CosmosDBSeeder:
    """Seeds CosmosDB with containers and example data"""
    
    # Container definitions with partition keys
    CONTAINERS = {
        "evaluation_results": {
            "partition_key": "/input_text",
            "throughput": 400,
            "ttl_enabled": True,
        },
        "batch_jobs": {
            "partition_key": "/status",
            "throughput": 400,
            "ttl_enabled": True,
        },
        "criteria_rules": {
            "partition_key": "/category",
            "throughput": 400,
            "ttl_enabled": False,
        },
        "audit_logs": {
            "partition_key": "/action_type",
            "throughput": 400,
            "ttl_enabled": True,
        },
        "users": {
            "partition_key": "/role",
            "throughput": 400,
            "ttl_enabled": False,
        },
        "cache_entries": {
            "partition_key": "/cache_key",
            "throughput": 400,
            "ttl_enabled": True,
        },
    }
    
    def __init__(self):
        """
        Initialize seeder
        
        Args:
            connection_string: CosmosDB connection string
                             If None, reads from COSMOS_CONNECTION_STRING env var
        """
        
        self.client = CosmosDBClient(
            endpoint=settings.cosmos_endpoint,
            key=settings.cosmos_key,
            database_name=settings.cosmos_database,
        )
        logger.info("CosmosDB Seeder initialized")
    
    def create_containers(self) -> Dict[str, bool]:
        """
        Create all required containers
        
        Returns:
            Dict mapping container names to success status
        """
        results = {}
        
        for container_name, config in self.CONTAINERS.items():
            try:
                self.client.create_container_if_not_exists(
                    container_name=container_name,
                    partition_key_path=config["partition_key"],
                    throughput=config["throughput"],
                )
                results[container_name] = True
                logger.info(f"✅ Container '{container_name}' ready")
            except Exception as e:
                results[container_name] = False
                logger.error(f"❌ Failed to create container '{container_name}': {e}")
        
        return results
    
    def seed_data(self) -> Dict[str, Dict[str, Any]]:
        """
        Seed all containers with example data
        
        Returns:
            Dict with seeding results for each container
        """
        all_data = generate_all_sample_data()
        results = {}
        
        # Map data types to containers
        data_mapping = {
            "evaluation_results": ("evaluation_results", all_data["evaluation_results"]),
            "batch_jobs": ("batch_jobs", all_data["batch_jobs"]),
            "criteria_rules": ("criteria_rules", all_data["criteria_rules"]),
            "audit_logs": ("audit_logs", all_data["audit_logs"]),
            "users": ("users", all_data["users"]),
        }
        
        for data_type, (container_name, items) in data_mapping.items():
            results[data_type] = {
                "container": container_name,
                "total": len(items),
                "inserted": 0,
                "failed": 0,
                "errors": [],
            }
            
            for item in items:
                try:
                    self.client.insert_item(container_name, item)
                    results[data_type]["inserted"] += 1
                    logger.debug(f"  ✓ Inserted {data_type}: {item['id']}")
                except Exception as e:
                    results[data_type]["failed"] += 1
                    results[data_type]["errors"].append(str(e))
                    logger.warning(f"  ✗ Failed to insert {data_type}: {e}")
            
            logger.info(
                f"✅ Seeded '{container_name}': "
                f"{results[data_type]['inserted']}/{results[data_type]['total']} items"
            )
        
        return results
    
    def verify_data(self) -> Dict[str, Dict[str, Any]]:
        """
        Verify seeded data by querying each container
        
        Returns:
            Dict with verification results
        """
        results = {}
        
        for container_name in self.CONTAINERS.keys():
            try:
                # Count all items
                query = f"SELECT COUNT(1) as count FROM c WHERE c.type"
                count_result = self.client.query_items(container_name, query)
                count = count_result[0]["count"] if count_result else 0
                
                # List all items
                query = f"SELECT c.id, c.type FROM c ORDER BY c.created_at DESC"
                items = self.client.query_items(container_name, query)
                
                results[container_name] = {
                    "total_count": count,
                    "sample_items": items[:5],  # Show first 5
                    "status": "✅ OK" if count > 0 else "⚠️  EMPTY",
                }
                logger.info(f"  Container '{container_name}': {count} items")
                
            except Exception as e:
                results[container_name] = {
                    "total_count": 0,
                    "sample_items": [],
                    "status": f"❌ ERROR: {e}",
                }
                logger.error(f"  Failed to verify container '{container_name}': {e}")
        
        return results
    
    def full_setup(self) -> Dict[str, Any]:
        """
        Run full setup: create containers and seed data
        
        Returns:
            Complete setup report
        """
        logger.info("=" * 80)
        logger.info("STARTING COSMOSDB FULL SETUP")
        logger.info("=" * 80)
        
        report = {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "steps": {},
        }
        
        # Step 1: Create containers
        logger.info("\n📦 STEP 1: Creating containers...")
        report["steps"]["create_containers"] = self.create_containers()
        
        # Step 2: Seed data
        logger.info("\n🌱 STEP 2: Seeding example data...")
        report["steps"]["seed_data"] = self.seed_data()
        
        # Step 3: Verify data
        logger.info("\n✅ STEP 3: Verifying seeded data...")
        report["steps"]["verify_data"] = self.verify_data()
        
        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("SETUP COMPLETE")
        logger.info("=" * 80)
        
        total_containers = len(self.CONTAINERS)
        created_containers = sum(1 for v in report["steps"]["create_containers"].values() if v)
        logger.info(f"✅ Containers: {created_containers}/{total_containers} created")
        
        total_seeded = sum(v["inserted"] for v in report["steps"]["seed_data"].values())
        logger.info(f"✅ Data: {total_seeded} items seeded")
        
        logger.info("\n📚 Available Containers:")
        for container_name, status in report["steps"]["verify_data"].items():
            logger.info(f"  • {container_name}: {status['total_count']} items - {status['status']}")
        
        return report


def seed_database() -> Dict[str, Any]:
    """
    Convenience function to seed database
    
    Args:
        connection_string: CosmosDB connection string
        
    Returns:
        Setup report
    """
    seeder = CosmosDBSeeder()
    return seeder.full_setup()


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


if __name__ == "__main__":
    """Run seeder if executed directly"""
    import sys
    
    try:
        report = seed_database()
        print("\n" + "=" * 80)
        print("SEEDING COMPLETED SUCCESSFULLY!")
        print("=" * 80)
        sys.exit(0)
    except Exception as e:
        logger.error(f"Seeding failed: {e}", exc_info=True)
        print("\n" + "=" * 80)
        print(f"SEEDING FAILED: {e}")
        print("=" * 80)
        sys.exit(1)
