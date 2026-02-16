"""
Infrastructure layer for data persistence and external services.

Modules:
- cosmos_client: CosmosDB wrapper for database operations
- criteria_store: Criteria versioning and management
- benchmark_store: Evaluation metrics and benchmarking data
- audit_log: Audit trail for criteria changes
"""

__all__ = [
    "cosmos_client",
    "criteria_store",
    "benchmark_store",
]
