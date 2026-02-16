"""
CosmosDB Database Operations

High-level database operations layer for easier interaction with CosmosDB.
Provides repository-like patterns for common operations.

Author: Ankit Aditya
Date:   2026-02-06
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from src.infra.cosmos_client import CosmosDBClient
from src.infra.cosmos_models import (
    EvaluationResult,
    BatchJob,
    CriteriaRule,
    AuditLog,
    User,
    CacheEntry,
)

logger = logging.getLogger(__name__)


class EvaluationResultRepository:
    """Repository for evaluation results"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "evaluation_results"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store an evaluation result"""
        result = EvaluationResult.create(**kwargs)
        return self.client.insert_item(self.container_name, result)
    
    def get_by_id(self, result_id: str, input_text: str) -> Optional[Dict[str, Any]]:
        """Retrieve a result by ID"""
        return self.client.read_item(self.container_name, result_id, input_text[:50])
    
    def query_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Query results by category"""
        query = f"SELECT * FROM c WHERE c.category = @category ORDER BY c.created_at DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@category", "value": category}],
        )
    
    def query_by_confidence(self, min_confidence: float) -> List[Dict[str, Any]]:
        """Query results by minimum confidence"""
        query = f"SELECT * FROM c WHERE c.confidence >= @min_conf ORDER BY c.confidence DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@min_conf", "value": min_confidence}],
        )
    
    def get_recent(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent evaluation results"""
        query = f"SELECT TOP @limit * FROM c ORDER BY c.created_at DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@limit", "value": limit}],
        )


class BatchJobRepository:
    """Repository for batch jobs"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "batch_jobs"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store a batch job"""
        job = BatchJob.create(**kwargs)
        return self.client.insert_item(self.container_name, job)
    
    def get_by_id(self, job_id: str, status: str) -> Optional[Dict[str, Any]]:
        """Retrieve a job by ID"""
        return self.client.read_item(self.container_name, job_id, status)
    
    def query_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Query jobs by status (queued, processing, completed, failed)"""
        query = f"SELECT * FROM c WHERE c.status = @status ORDER BY c.submitted_at DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@status", "value": status}],
        )
    
    def query_by_user(self, submitted_by: str) -> List[Dict[str, Any]]:
        """Query jobs submitted by a user"""
        query = f"SELECT * FROM c WHERE c.submitted_by = @user ORDER BY c.submitted_at DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@user", "value": submitted_by}],
        )
    
    def update_status(self, job_id: str, old_status: str, new_status: str) -> Dict[str, Any]:
        """Update job status"""
        job = self.get_by_id(job_id, old_status)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        job["status"] = new_status
        if new_status == "processing" and job.get("started_at") is None:
            job["started_at"] = datetime.utcnow().isoformat()
        elif new_status in ["completed", "failed"] and job.get("completed_at") is None:
            job["completed_at"] = datetime.utcnow().isoformat()
        
        return self.client.update_item(self.container_name, job, old_status)
    
    def get_all_active(self) -> List[Dict[str, Any]]:
        """Get all active jobs (not completed/failed)"""
        query = f"SELECT * FROM c WHERE c.status IN ('queued', 'processing') ORDER BY c.submitted_at"
        return self.client.query_items(self.container_name, query)


class CriteriaRuleRepository:
    """Repository for criteria rules"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "criteria_rules"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store a criteria rule"""
        rule = CriteriaRule.create(**kwargs)
        return self.client.insert_item(self.container_name, rule)
    
    def get_by_id(self, rule_id: str, category: str) -> Optional[Dict[str, Any]]:
        """Retrieve a rule by ID"""
        return self.client.read_item(self.container_name, rule_id, category)
    
    def query_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Query rules by category"""
        query = f"SELECT * FROM c WHERE c.category = @category AND c.enabled = true"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@category", "value": category}],
        )
    
    def query_by_type(self, rule_type: str) -> List[Dict[str, Any]]:
        """Query rules by type"""
        query = f"SELECT * FROM c WHERE c.rule_type = @type AND c.enabled = true"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@type", "value": rule_type}],
        )
    
    def get_all_enabled(self) -> List[Dict[str, Any]]:
        """Get all enabled rules"""
        query = f"SELECT * FROM c WHERE c.enabled = true"
        return self.client.query_items(self.container_name, query)
    
    def increment_usage(self, rule_id: str, category: str) -> Dict[str, Any]:
        """Increment usage count for a rule"""
        rule = self.get_by_id(rule_id, category)
        if not rule:
            raise ValueError(f"Rule {rule_id} not found")
        
        rule["usage_count"] = rule.get("usage_count", 0) + 1
        return self.client.update_item(self.container_name, rule, category)


class AuditLogRepository:
    """Repository for audit logs"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "audit_logs"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store an audit log"""
        log = AuditLog.create(**kwargs)
        return self.client.insert_item(self.container_name, log)
    
    def query_by_action(self, action_type: str) -> List[Dict[str, Any]]:
        """Query logs by action type"""
        query = f"SELECT * FROM c WHERE c.action_type = @action ORDER BY c.timestamp DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@action", "value": action_type}],
        )
    
    def query_by_user(self, user_id: str) -> List[Dict[str, Any]]:
        """Query logs by user"""
        query = f"SELECT * FROM c WHERE c.user_id = @user ORDER BY c.timestamp DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@user", "value": user_id}],
        )
    
    def query_by_resource(self, resource_type: str, resource_id: str) -> List[Dict[str, Any]]:
        """Query logs by resource"""
        query = f"SELECT * FROM c WHERE c.resource_type = @rtype AND c.resource_id = @rid ORDER BY c.timestamp DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [
                {"name": "@rtype", "value": resource_type},
                {"name": "@rid", "value": resource_id},
            ],
        )
    
    def get_recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent audit logs"""
        query = f"SELECT TOP @limit * FROM c ORDER BY c.timestamp DESC"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@limit", "value": limit}],
        )


class UserRepository:
    """Repository for users"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "users"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store a user"""
        user = User.create(**kwargs)
        return self.client.insert_item(self.container_name, user)
    
    def get_by_id(self, user_id: str, role: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by ID"""
        return self.client.read_item(self.container_name, user_id, role)
    
    def query_by_username(self, username: str) -> List[Dict[str, Any]]:
        """Query users by username"""
        query = f"SELECT * FROM c WHERE c.username = @user"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@user", "value": username}],
        )
    
    def query_by_role(self, role: str) -> List[Dict[str, Any]]:
        """Query users by role"""
        query = f"SELECT * FROM c WHERE c.role = @role AND c.is_active = true"
        return self.client.query_items(
            self.container_name,
            query,
            [{"name": "@role", "value": role}],
        )
    
    def get_all_active(self) -> List[Dict[str, Any]]:
        """Get all active users"""
        query = f"SELECT * FROM c WHERE c.is_active = true"
        return self.client.query_items(self.container_name, query)


class CacheRepository:
    """Repository for cache entries"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.container_name = "cache_entries"
    
    def create(self, **kwargs) -> Dict[str, Any]:
        """Create and store a cache entry"""
        entry = CacheEntry.create(**kwargs)
        return self.client.insert_item(self.container_name, entry)
    
    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve a cache entry"""
        query = f"SELECT * FROM c WHERE c.cache_key = @key"
        results = self.client.query_items(
            self.container_name,
            query,
            [{"name": "@key", "value": cache_key}],
        )
        return results[0] if results else None
    
    def invalidate_by_tag(self, tag: str) -> int:
        """Invalidate all cache entries with a tag"""
        query = f"SELECT c.id FROM c WHERE ARRAY_CONTAINS(c.tags, @tag)"
        entries = self.client.query_items(
            self.container_name,
            query,
            [{"name": "@tag", "value": tag}],
        )
        
        count = 0
        for entry in entries:
            try:
                self.client.delete_item(self.container_name, entry["id"], tag)
                count += 1
            except Exception as e:
                logger.error(f"Failed to delete cache entry {entry['id']}: {e}")
        
        return count


class Database:
    """Main database interface with all repositories"""
    
    def __init__(self, client: CosmosDBClient):
        self.client = client
        self.evaluation_results = EvaluationResultRepository(client)
        self.batch_jobs = BatchJobRepository(client)
        self.criteria_rules = CriteriaRuleRepository(client)
        self.audit_logs = AuditLogRepository(client)
        self.users = UserRepository(client)
        self.cache = CacheRepository(client)
        logger.info("Database interface initialized")
    
    def close(self):
        """Close database connection"""
        self.client.close()


def get_database(connection_string: str = None) -> Database:
    """
    Get database interface
    
    Args:
        connection_string: CosmosDB connection string
        
    Returns:
        Database interface with all repositories
    """
    import os
    
    if connection_string is None:
        connection_string = os.getenv("COSMOS_CONNECTION_STRING")
    
    client = CosmosDBClient(connection_string)
    return Database(client)
