"""
CosmosDB Data Models

Defines all data models for storing in Azure Cosmos DB including:
- Evaluation Results
- Job Batches
- Rules/Criteria
- Users/Audit Trail

Author: Ankit Aditya
Date:   2026-02-06
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
import uuid


class DocumentType(str, Enum):
    """Document type identifiers for CosmosDB"""
    EVALUATION_RESULT = "evaluation_result"
    BATCH_JOB = "batch_job"
    CRITERIA_RULE = "criteria_rule"
    AUDIT_LOG = "audit_log"
    USER = "user"
    CACHE_ENTRY = "cache_entry"


class EvaluationResult:
    """
    Evaluation Result Model
    
    Represents a single evaluation result stored in CosmosDB
    Partition Key: input_text (first 50 chars)
    """
    
    @staticmethod
    def create(
        input_text: str,
        category: str,
        confidence: float,
        rule_results: Dict[str, Any],
        evaluation_duration_ms: float,
        model: str = "multi-strategy",
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Create an evaluation result document
        
        Args:
            input_text: Original input text
            category: Matched category
            confidence: Confidence score (0-1)
            rule_results: Details of each rule evaluation
            evaluation_duration_ms: Time taken in milliseconds
            model: Evaluation model used
            metadata: Additional metadata
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.EVALUATION_RESULT.value,
            "input_text": input_text[:50],  # Partition key
            "full_text": input_text,
            "category": category,
            "confidence": confidence,
            "rule_results": rule_results,
            "evaluation_duration_ms": evaluation_duration_ms,
            "model": model,
            "metadata": metadata or {},
            "created_at": datetime.utcnow().isoformat(),
            "ttl": 30 * 24 * 60 * 60,  # 30 days
        }


class BatchJob:
    """
    Batch Job Model
    
    Represents a batch processing job
    Partition Key: status
    """
    
    @staticmethod
    def create(
        texts: List[str],
        batch_size: int = 100,
        submitted_by: str = "system",
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Create a batch job document
        
        Args:
            texts: List of texts to evaluate
            batch_size: Items per batch
            submitted_by: User who submitted the job
            metadata: Additional metadata
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.BATCH_JOB.value,
            "status": "queued",  # Partition key
            "submitted_by": submitted_by,
            "total_items": len(texts),
            "batch_size": batch_size,
            "processed_items": 0,
            "failed_items": 0,
            "texts": texts,
            "results": [],
            "metadata": metadata or {},
            "submitted_at": datetime.utcnow().isoformat(),
            "started_at": None,
            "completed_at": None,
            "ttl": 7 * 24 * 60 * 60,  # 7 days
        }


class CriteriaRule:
    """
    Criteria Rule Model
    
    Represents evaluation rules/criteria
    Partition Key: category
    """
    
    @staticmethod
    def create(
        category: str,
        rule_type: str,
        rule_definition: Dict,
        description: str = "",
        enabled: bool = True,
        version: int = 1,
        created_by: str = "system"
    ) -> Dict[str, Any]:
        """
        Create a criteria rule document
        
        Args:
            category: Rule category
            rule_type: Type of rule (keyword, regex, genai, semantic)
            rule_definition: The actual rule definition
            description: Human-readable description
            enabled: Whether rule is active
            version: Rule version
            created_by: Creator identifier
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.CRITERIA_RULE.value,
            "category": category,  # Partition key
            "rule_type": rule_type,
            "rule_definition": rule_definition,
            "description": description,
            "enabled": enabled,
            "version": version,
            "created_by": created_by,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "usage_count": 0,
            "success_rate": 0.0,
        }


class AuditLog:
    """
    Audit Log Model
    
    Tracks all significant actions
    Partition Key: action_type
    """
    
    @staticmethod
    def create(
        action_type: str,
        resource_type: str,
        resource_id: str,
        user_id: str,
        changes: Dict,
        timestamp: Optional[datetime] = None,
        ip_address: str = "0.0.0.0"
    ) -> Dict[str, Any]:
        """
        Create an audit log entry
        
        Args:
            action_type: CREATE, READ, UPDATE, DELETE
            resource_type: Type of resource (job, rule, etc)
            resource_id: ID of the resource
            user_id: User performing action
            changes: Dictionary of changes
            timestamp: When the action occurred
            ip_address: Source IP address
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.AUDIT_LOG.value,
            "action_type": action_type,  # Partition key
            "resource_type": resource_type,
            "resource_id": resource_id,
            "user_id": user_id,
            "changes": changes,
            "timestamp": (timestamp or datetime.utcnow()).isoformat(),
            "ip_address": ip_address,
            "status": "success",
            "ttl": 90 * 24 * 60 * 60,  # 90 days
        }


class User:
    """
    User Model
    
    Represents system users
    Partition Key: role
    """
    
    @staticmethod
    def create(
        username: str,
        email: str,
        role: str = "viewer",
        is_active: bool = True,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Create a user document
        
        Args:
            username: Unique username
            email: User email
            role: User role (admin, editor, viewer)
            is_active: Whether user is active
            metadata: Additional metadata
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.USER.value,
            "username": username,
            "email": email,
            "role": role,  # Partition key
            "is_active": is_active,
            "metadata": metadata or {},
            "created_at": datetime.utcnow().isoformat(),
            "last_login": None,
            "login_count": 0,
        }


class CacheEntry:
    """
    Cache Entry Model
    
    Cached query/evaluation results
    Partition Key: cache_key
    """
    
    @staticmethod
    def create(
        cache_key: str,
        data: Any,
        ttl_seconds: int = 3600,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Create a cache entry
        
        Args:
            cache_key: Cache key identifier
            data: Data to cache
            ttl_seconds: Time to live in seconds
            tags: Tags for cache invalidation
            
        Returns:
            Document ready for CosmosDB insertion
        """
        return {
            "id": str(uuid.uuid4()),
            "type": DocumentType.CACHE_ENTRY.value,
            "cache_key": cache_key,  # Partition key
            "data": data,
            "tags": tags or [],
            "created_at": datetime.utcnow().isoformat(),
            "ttl": ttl_seconds,
        }


# Example data generators for seeding


def generate_sample_evaluation_results() -> List[Dict[str, Any]]:
    """Generate sample evaluation results for testing"""
    return [
        EvaluationResult.create(
            input_text="Invoice contains overcharge for office supplies",
            category="discrepancy.pricing",
            confidence=0.95,
            rule_results={
                "keyword_match": {"matched": True, "keywords": ["overcharge"]},
                "regex_match": {"matched": True, "pattern": "overcharge|over-charge"},
            },
            evaluation_duration_ms=125.5,
        ),
        EvaluationResult.create(
            input_text="PO quantity does not match received goods",
            category="discrepancy.quantity",
            confidence=0.88,
            rule_results={
                "keyword_match": {"matched": True, "keywords": ["quantity", "mismatch"]},
                "regex_match": {"matched": True, "pattern": "qty|quantity|mismatch"},
            },
            evaluation_duration_ms=95.3,
        ),
        EvaluationResult.create(
            input_text="Payment terms conflict with contract terms",
            category="conflict.payment_terms",
            confidence=0.92,
            rule_results={
                "keyword_match": {"matched": True, "keywords": ["payment", "terms", "conflict"]},
                "genai": {"matched": True, "confidence": 0.92},
            },
            evaluation_duration_ms=850.2,
        ),
        EvaluationResult.create(
            input_text="Vendor invoice submitted for approval",
            category="vendor.invoice",
            confidence=0.85,
            rule_results={
                "keyword_match": {"matched": True, "keywords": ["vendor", "invoice"]},
            },
            evaluation_duration_ms=45.1,
        ),
        EvaluationResult.create(
            input_text="Three-way match discrepancy detected in reconciliation",
            category="reconciliation.mismatch",
            confidence=0.91,
            rule_results={
                "keyword_match": {"matched": True, "keywords": ["three-way", "match", "discrepancy"]},
                "regex_match": {"matched": True, "pattern": "3-way|three-way|3way"},
            },
            evaluation_duration_ms=156.8,
        ),
    ]


def generate_sample_batch_jobs() -> List[Dict[str, Any]]:
    """Generate sample batch jobs for testing"""
    return [
        BatchJob.create(
            texts=[
                "Invoice overcharge detected",
                "PO quantity mismatch",
                "Payment terms conflict",
            ],
            submitted_by="user@example.com",
            metadata={"department": "AP", "urgency": "high"},
        ),
        BatchJob.create(
            texts=[
                "Standard vendor invoice processing",
                "Routine reconciliation check",
                "Normal three-way match",
                "Regular payment approval",
            ],
            submitted_by="automation@system",
            metadata={"department": "system", "urgency": "normal"},
        ),
    ]


def generate_sample_criteria_rules() -> List[Dict[str, Any]]:
    """Generate sample criteria rules for testing"""
    return [
        CriteriaRule.create(
            category="discrepancy.pricing",
            rule_type="keyword",
            rule_definition={"keywords": ["overcharge", "over-charge", "excess", "additional charge"]},
            description="Detects pricing discrepancies in invoices",
            version=1,
        ),
        CriteriaRule.create(
            category="discrepancy.quantity",
            rule_type="regex",
            rule_definition={"pattern": r"\b(qty|quantity|units?)\b.*\b(mismatch|differ|discrepan)",
                           "flags": "IGNORECASE"},
            description="Detects quantity mismatches",
            version=1,
        ),
        CriteriaRule.create(
            category="conflict.payment_terms",
            rule_type="genai",
            rule_definition={
                "model": "gpt-4.1",
                "system_prompt": "Detect payment term conflicts in business documents",
                "temperature": 0.3,
            },
            description="GenAI-based payment term conflict detection",
            version=1,
        ),
        CriteriaRule.create(
            category="vendor.invoice",
            rule_type="keyword",
            rule_definition={"keywords": ["invoice", "vendor", "AP", "accounts payable"]},
            description="Identifies vendor invoices",
            version=1,
        ),
        CriteriaRule.create(
            category="reconciliation.mismatch",
            rule_type="regex",
            rule_definition={"pattern": r"(3-way|three-way|3way)\s+(match|reconciliation|mismatch)",
                           "flags": "IGNORECASE"},
            description="Detects three-way match discrepancies",
            version=1,
        ),
    ]


def generate_sample_audit_logs() -> List[Dict[str, Any]]:
    """Generate sample audit logs for testing"""
    return [
        AuditLog.create(
            action_type="CREATE",
            resource_type="batch_job",
            resource_id="job-001",
            user_id="user@example.com",
            changes={"status": "queued", "total_items": 100},
            ip_address="192.168.1.1",
        ),
        AuditLog.create(
            action_type="UPDATE",
            resource_type="batch_job",
            resource_id="job-001",
            user_id="system",
            changes={"status": "processing", "processed_items": 50},
            ip_address="127.0.0.1",
        ),
        AuditLog.create(
            action_type="READ",
            resource_type="criteria_rule",
            resource_id="rule-001",
            user_id="user@example.com",
            changes={},
            ip_address="192.168.1.1",
        ),
        AuditLog.create(
            action_type="UPDATE",
            resource_type="criteria_rule",
            resource_id="rule-001",
            user_id="admin@example.com",
            changes={"version": 2, "enabled": True},
            ip_address="192.168.1.100",
        ),
        AuditLog.create(
            action_type="DELETE",
            resource_type="cache_entry",
            resource_id="cache-old-query",
            user_id="system",
            changes={"reason": "TTL expired"},
            ip_address="127.0.0.1",
        ),
    ]


def generate_sample_users() -> List[Dict[str, Any]]:
    """Generate sample users for testing"""
    return [
        User.create(
            username="admin",
            email="admin@example.com",
            role="admin",
            metadata={"department": "IT", "title": "System Admin"},
        ),
        User.create(
            username="ap_user",
            email="ap@example.com",
            role="editor",
            metadata={"department": "AP", "title": "AP Specialist"},
        ),
        User.create(
            username="viewer",
            email="viewer@example.com",
            role="viewer",
            metadata={"department": "Finance", "title": "Finance Manager"},
        ),
        User.create(
            username="system",
            email="system@internal",
            role="admin",
            is_active=True,
            metadata={"type": "service_account", "automated": True},
        ),
    ]


def generate_all_sample_data() -> Dict[str, List[Dict[str, Any]]]:
    """Generate all sample data for CosmosDB seeding"""
    return {
        "evaluation_results": generate_sample_evaluation_results(),
        "batch_jobs": generate_sample_batch_jobs(),
        "criteria_rules": generate_sample_criteria_rules(),
        "audit_logs": generate_sample_audit_logs(),
        "users": generate_sample_users(),
    }
