"""
CosmosDB Integration Demo

Demonstrates CosmosDB integration with the Rule Engine.
Shows how to use models, seeding, and repositories.

Run: python -m src.infra.cosmos_demo
or:  python src/infra/cosmos_demo.py

Author: Ankit Aditya
Date:   2026-02-06
"""

import logging
import os
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def demo_models():
    """Demonstrate model creation"""
    logger.info("=" * 80)
    logger.info("DEMO 1: Creating Data Models")
    logger.info("=" * 80)
    
    from src.infra.cosmos_models import (
        EvaluationResult,
        BatchJob,
        CriteriaRule,
        AuditLog,
        User,
        CacheEntry,
    )
    
    # 1. Create evaluation result
    print("\n1️⃣  EvaluationResult:")
    eval_result = EvaluationResult.create(
        input_text="Invoice shows overcharge for supplies",
        category="discrepancy.pricing",
        confidence=0.96,
        rule_results={
            "keyword": {"matched": True, "keywords": ["overcharge"]},
            "genai": {"matched": True, "score": 0.96},
        },
        evaluation_duration_ms=345.2,
    )
    print(f"   ✓ Created: {eval_result['id']}")
    print(f"   ✓ Category: {eval_result['category']}")
    print(f"   ✓ Confidence: {eval_result['confidence']}")
    
    # 2. Create batch job
    print("\n2️⃣  BatchJob:")
    batch_job = BatchJob.create(
        texts=[
            "Invoice overcharge detected",
            "PO quantity mismatch",
            "Payment terms conflict",
        ],
        submitted_by="demo_user@example.com",
        metadata={"source": "demo", "priority": "high"},
    )
    print(f"   ✓ Created: {batch_job['id']}")
    print(f"   ✓ Status: {batch_job['status']}")
    print(f"   ✓ Items: {batch_job['total_items']}")
    
    # 3. Create criteria rule
    print("\n3️⃣  CriteriaRule:")
    rule = CriteriaRule.create(
        category="discrepancy.pricing",
        rule_type="keyword",
        rule_definition={"keywords": ["overcharge", "excess", "additional charge"]},
        description="Detects pricing discrepancies",
        version=1,
    )
    print(f"   ✓ Created: {rule['id']}")
    print(f"   ✓ Category: {rule['category']}")
    print(f"   ✓ Type: {rule['rule_type']}")
    
    # 4. Create audit log
    print("\n4️⃣  AuditLog:")
    audit = AuditLog.create(
        action_type="CREATE",
        resource_type="batch_job",
        resource_id=batch_job['id'],
        user_id="demo_user@example.com",
        changes={"status": "queued", "total_items": 3},
        ip_address="192.168.1.100",
    )
    print(f"   ✓ Created: {audit['id']}")
    print(f"   ✓ Action: {audit['action_type']}")
    print(f"   ✓ Resource: {audit['resource_type']}")
    
    # 5. Create user
    print("\n5️⃣  User:")
    user = User.create(
        username="demo_specialist",
        email="demo@example.com",
        role="editor",
        metadata={"department": "AP", "title": "Demo User"},
    )
    print(f"   ✓ Created: {user['id']}")
    print(f"   ✓ Username: {user['username']}")
    print(f"   ✓ Role: {user['role']}")
    
    # 6. Create cache entry
    print("\n6️⃣  CacheEntry:")
    cache = CacheEntry.create(
        cache_key="demo_query_results",
        data={"count": 42, "results": ["item1", "item2"]},
        ttl_seconds=3600,
        tags=["demo", "results"],
    )
    print(f"   ✓ Created: {cache['id']}")
    print(f"   ✓ Cache Key: {cache['cache_key']}")
    print(f"   ✓ TTL: {cache['ttl']} seconds")
    
    return {
        "eval_result": eval_result,
        "batch_job": batch_job,
        "rule": rule,
        "audit": audit,
        "user": user,
        "cache": cache,
    }


def demo_sample_data():
    """Demonstrate sample data generation"""
    logger.info("\n" + "=" * 80)
    logger.info("DEMO 2: Generating Sample Data")
    logger.info("=" * 80)
    
    from src.infra.cosmos_models import generate_all_sample_data
    
    print("\n🌱 Generating all sample data...")
    all_data = generate_all_sample_data()
    
    for data_type, items in all_data.items():
        print(f"\n{data_type}:")
        print(f"  ✓ Count: {len(items)}")
        if items:
            sample = items[0]
            print(f"  ✓ Sample ID: {sample['id']}")
            if "category" in sample:
                print(f"  ✓ Sample Category: {sample['category']}")
            if "status" in sample:
                print(f"  ✓ Sample Status: {sample['status']}")
            if "username" in sample:
                print(f"  ✓ Sample Username: {sample['username']}")


def demo_repository_pattern():
    """Demonstrate repository pattern (offline - no DB connection)"""
    logger.info("\n" + "=" * 80)
    logger.info("DEMO 3: Repository Pattern Concepts")
    logger.info("=" * 80)
    
    print("\n📚 Repository Pattern Usage Examples:\n")
    
    print("1. EvaluationResultRepository:")
    print("   db.evaluation_results.create(...)")
    print("   db.evaluation_results.query_by_category('discrepancy.pricing')")
    print("   db.evaluation_results.query_by_confidence(0.9)")
    print("   db.evaluation_results.get_recent(limit=10)")
    
    print("\n2. BatchJobRepository:")
    print("   db.batch_jobs.create(...)")
    print("   db.batch_jobs.query_by_status('queued')")
    print("   db.batch_jobs.update_status(id, 'queued', 'processing')")
    print("   db.batch_jobs.get_all_active()")
    
    print("\n3. CriteriaRuleRepository:")
    print("   db.criteria_rules.create(...)")
    print("   db.criteria_rules.query_by_category('discrepancy.pricing')")
    print("   db.criteria_rules.query_by_type('keyword')")
    print("   db.criteria_rules.increment_usage(id, category)")
    
    print("\n4. AuditLogRepository:")
    print("   db.audit_logs.create(...)")
    print("   db.audit_logs.query_by_action('CREATE')")
    print("   db.audit_logs.query_by_user('admin@example.com')")
    print("   db.audit_logs.get_recent(limit=50)")
    
    print("\n5. UserRepository:")
    print("   db.users.create(...)")
    print("   db.users.query_by_username('admin')")
    print("   db.users.query_by_role('editor')")
    print("   db.users.get_all_active()")
    
    print("\n6. CacheRepository:")
    print("   db.cache.create(...)")
    print("   db.cache.get('cache_key')")
    print("   db.cache.invalidate_by_tag('monthly')")


def demo_seeding():
    """Show seeding instructions"""
    logger.info("\n" + "=" * 80)
    logger.info("DEMO 4: Database Seeding Instructions")
    logger.info("=" * 80)
    
    print("\n🌱 To seed the database with example data:\n")
    
    print("OPTION 1: Command Line")
    print("  $ python -m src.infra.cosmos_seeder\n")
    
    print("OPTION 2: Python Code")
    print("  from src.infra.cosmos_seeder import seed_database")
    print("  report = seed_database()")
    print("  print(report)\n")
    
    print("OPTION 3: In Your Application")
    print("  from src.infra.cosmos_seeder import CosmosDBSeeder")
    print("  seeder = CosmosDBSeeder()")
    print("  seeder.full_setup()\n")
    
    print("REQUIREMENTS:")
    print("  1. Set environment variable:")
    print("     export COSMOS_CONNECTION_STRING='...'\n")
    print("  2. Azure Cosmos DB account must exist\n")
    print("  3. This will:")
    print("     ✓ Create 6 containers")
    print("     ✓ Insert 20+ example documents")
    print("     ✓ Verify all data is seeded\n")


def main():
    """Run all demos"""
    print("\n" + "╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "COSMOSDB INTEGRATION DEMO - AP Intelligent Rule Engine".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝\n")
    
    try:
        # Demo 1: Create models
        demo_data = demo_models()
        
        # Demo 2: Sample data generation
        demo_sample_data()
        
        # Demo 3: Repository pattern
        demo_repository_pattern()
        
        # Demo 4: Seeding
        demo_seeding()
        
        # Summary
        print("\n" + "=" * 80)
        print("✅ DEMO COMPLETE")
        print("=" * 80)
        print("\n📚 Next Steps:")
        print("  1. Review COSMOSDB_INTEGRATION_GUIDE.md")
        print("  2. Set COSMOS_CONNECTION_STRING environment variable")
        print("  3. Run: python -m src.infra.cosmos_seeder")
        print("  4. Use: from src.infra.database import get_database")
        print("           db = get_database()")
        print("           results = db.evaluation_results.get_recent()")
        print("\n")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)
        print("\n❌ Demo failed - see logs above")
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
