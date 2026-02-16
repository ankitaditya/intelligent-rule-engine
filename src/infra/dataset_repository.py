"""
Dataset Repository

Manages dataset persistence in CosmosDB.
Handles CRUD operations for datasets and records.

Schema:
{
    "id": "ds-{uuid}",
    "name": "AP Emails Q1 2024",
    "source": "csv|manual|synthetic",
    "status": "active|inactive|archived",
    "record_count": 150,
    "has_ground_truth": true,
    "created_at": "2026-02-13T10:00:00Z",
    "updated_at": "2026-02-13T10:00:00Z",
    "description": "Optional description",
    "records": [
        {
            "id": "rec-001",
            "text": "Email body...",
            "category": "payment_status_query",
            "metadata": {...}
        }
    ],
    "metrics_cache": {
        "cached_timestamp": "2026-02-13T10:00:00Z",
        "expires_at": "2026-02-13T11:00:00Z",
        "data": {...}
    }
}

Author: Ankit Aditya
Date:   2026-02-13
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from uuid import uuid4
import json

from src.infra.cosmos_client import CosmosDBClient

logger = logging.getLogger(__name__)

DATASET_CONTAINER = "datasets"
METRICS_CACHE_TTL = 3600  # 1 hour in seconds


class DatasetRepository:
    """Manages dataset persistence and retrieval"""

    def __init__(self, cosmos_client: CosmosDBClient):
        """Initialize repository with CosmosDB client"""
        self.client = cosmos_client
        self.container = DATASET_CONTAINER
        
    def create_dataset(
        self,
        name: str,
        source: str,
        records: List[Dict[str, Any]],
        description: Optional[str] = None,
        has_ground_truth: bool = False
    ) -> Dict[str, Any]:
        """Create a new dataset"""
        dataset_id = f"ds-{str(uuid4())[:8]}"
        now = datetime.now(timezone.utc).isoformat()

        dataset = {
            "id": dataset_id,
            "name": name,
            "description": description or "",
            "source": source,
            "status": "active",
            "record_count": len(records),
            "has_ground_truth": has_ground_truth,
            "created_at": now,
            "updated_at": now,
            "records": records,
            "metrics_cache": None,
            "partition_key": "datasets"
        }

        try:
            result = self.client.insert_item(self.container, dataset)
            logger.info(f"Created dataset: {dataset_id}")
            return result
        except Exception as e:
            logger.error(f"Failed to create dataset: {str(e)}")
            raise

    def get_dataset(self, dataset_id: str, include_records: bool = True) -> Optional[Dict[str, Any]]:
        """Get dataset by ID"""
        try:
            query = "SELECT * FROM c WHERE c.id = @dataset_id"
            parameters = [{"name": "@dataset_id", "value": dataset_id}]
            results = list(self.client.query_items(self.container, query, parameters=parameters))
            
            if not results:
                logger.warning(f"Dataset not found: {dataset_id}")
                return None
            
            dataset = results[0]
            
            # Optionally remove records for list view
            if not include_records and "records" in dataset:
                dataset.pop("records", None)
            
            return dataset
        except Exception as e:
            logger.error(f"Failed to get dataset {dataset_id}: {str(e)}")
            raise

    def list_datasets(
        self,
        status: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """List all datasets with optional filtering"""
        try:
            filters = ["c.partition_key = 'datasets'"]
            parameters = []
            
            if status:
                filters.append("c.status = @status")
                parameters.append({"name": "@status", "value": status})
            if source:
                filters.append("c.source = @source")
                parameters.append({"name": "@source", "value": source})
            
            where_clause = " AND ".join(filters)
            query = f"SELECT c.id, c.name, c.description, c.source, c.status, c.record_count, c.has_ground_truth, c.created_at, c.updated_at FROM c WHERE {where_clause} ORDER BY c.created_at DESC"
            
            results = list(self.client.query_items(self.container, query, parameters=parameters if parameters else None, max_item_count=limit))
            logger.info(f"Listed {len(results)} datasets")
            return results
        except Exception as e:
            logger.error(f"Failed to list datasets: {str(e)}")
            raise

    def update_dataset(
        self,
        dataset_id: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Update dataset metadata and/or records"""
        try:
            dataset = self.get_dataset(dataset_id, include_records=True)
            if not dataset:
                raise ValueError(f"Dataset not found: {dataset_id}")
            
            # Update allowed fields
            for key in ["name", "description", "status", "records", "record_count"]:
                if key in kwargs and kwargs[key] is not None:
                    dataset[key] = kwargs[key]
            
            # If records were updated, sync the record count
            if "records" in kwargs and kwargs["records"] is not None:
                dataset["record_count"] = len(kwargs["records"])
            
            dataset["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            result = self.client.update_item(self.container, dataset, partition_key=dataset_id)
            logger.info(f"Updated dataset: {dataset_id}")
            return result
        except Exception as e:
            logger.error(f"Failed to update dataset {dataset_id}: {str(e)}")
            raise

    def delete_dataset(self, dataset_id: str) -> bool:
        """Delete dataset"""
        try:
            dataset = self.get_dataset(dataset_id, include_records=False)
            if not dataset:
                raise ValueError(f"Dataset not found: {dataset_id}")
            
            # partition_key should be the actual partition key value (/id is the path, so value is the id itself)
            self.client.delete_item(self.container, dataset_id, partition_key=dataset_id)
            logger.info(f"Deleted dataset: {dataset_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete dataset {dataset_id}: {str(e)}")
            raise

    def add_records(
        self,
        dataset_id: str,
        new_records: List[Dict[str, Any]]
    ) -> int:
        """Add records to existing dataset"""
        try:
            dataset = self.get_dataset(dataset_id, include_records=True)
            if not dataset:
                raise ValueError(f"Dataset not found: {dataset_id}")
            
            # Ensure records field exists
            if "records" not in dataset or dataset["records"] is None:
                dataset["records"] = []
            
            # Ensure new records have IDs
            for record in new_records:
                if "id" not in record:
                    record["id"] = f"rec-{str(uuid4())[:8]}"
            
            dataset["records"].extend(new_records)
            dataset["record_count"] = len(dataset["records"])
            dataset["updated_at"] = datetime.now(timezone.utc).isoformat()
            
            self.client.update_item(self.container, dataset, partition_key=dataset_id)
            logger.info(f"Added {len(new_records)} records to dataset: {dataset_id}")
            return len(new_records)
        except Exception as e:
            logger.error(f"Failed to add records to dataset {dataset_id}: {str(e)}")
            raise

    def cache_metrics(
        self,
        dataset_id: str,
        metrics: Dict[str, Any],
        ttl_seconds: int = METRICS_CACHE_TTL
    ) -> bool:
        """Cache evaluation metrics for dataset"""
        try:
            # MUST include records to avoid overwriting the full document without them
            dataset = self.get_dataset(dataset_id, include_records=True)
            if not dataset:
                raise ValueError(f"Dataset not found: {dataset_id}")
            
            now = datetime.now(timezone.utc)
            expires_at = now + timedelta(seconds=ttl_seconds)
            
            dataset["metrics_cache"] = {
                "cached_timestamp": now.isoformat(),
                "expires_at": expires_at.isoformat(),
                "data": metrics
            }
            
            self.client.update_item(self.container, dataset, partition_key=dataset_id)
            logger.info(f"Cached metrics for dataset: {dataset_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to cache metrics for dataset {dataset_id}: {str(e)}")
            raise

    def get_cached_metrics(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Get cached metrics if not expired"""
        try:
            dataset = self.get_dataset(dataset_id, include_records=False)
            if not dataset:
                return None
            
            cache = dataset.get("metrics_cache")
            if not cache:
                return None
            
            expires_at = datetime.fromisoformat(cache.get("expires_at", ""))
            if datetime.now(timezone.utc) > expires_at:
                logger.info(f"Metrics cache expired for dataset: {dataset_id}")
                return None
            
            return cache.get("data")
        except Exception as e:
            logger.error(f"Failed to get cached metrics for dataset {dataset_id}: {str(e)}")
            return None

    def clear_metrics_cache(self, dataset_id: str) -> bool:
        """Clear cached metrics for dataset"""
        try:
            # MUST include records to avoid overwriting the full document without them
            dataset = self.get_dataset(dataset_id, include_records=True)
            if not dataset:
                raise ValueError(f"Dataset not found: {dataset_id}")
            
            dataset["metrics_cache"] = None
            self.client.update_item(self.container, dataset, partition_key=dataset_id)
            logger.info(f"Cleared metrics cache for dataset: {dataset_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to clear metrics cache for dataset {dataset_id}: {str(e)}")
            raise
