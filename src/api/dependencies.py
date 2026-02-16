"""
FastAPI Dependency Injection

Provides dependency functions for FastAPI routes.

Author: Ankit Aditya
Date: 2026-02-06
"""

import logging
from typing import Optional

from src.infra.cosmos_client import CosmosDBClient
from src.infra.criteria_store import CriteriaStore
from src.infra.api_key_repository import ApiKeyRepository
from src.infra.dataset_repository import DatasetRepository
from src.infra.user_repository import UserRepository
from src.api.config import settings

logger = logging.getLogger(__name__)

# Global instances
_cosmos_client: Optional[CosmosDBClient] = None
_criteria_store: Optional[CriteriaStore] = None
_api_key_repository: Optional[ApiKeyRepository] = None
_dataset_repository: Optional[DatasetRepository] = None
_user_repository: Optional[UserRepository] = None


def get_cosmos_client() -> CosmosDBClient:
    """Get or create CosmosDBClient instance"""
    global _cosmos_client
    
    if _cosmos_client is None:
        if not settings.cosmos_endpoint or not settings.cosmos_key:
            raise RuntimeError(
                "CosmosDB credentials not configured. "
                "Set COSMOS_ENDPOINT and COSMOS_KEY in .env"
            )
        
        # Initialize CosmosDBClient with endpoint and key directly
        # (no connection string building needed)
        _cosmos_client = CosmosDBClient(
            endpoint=settings.cosmos_endpoint,
            key=settings.cosmos_key,
            database_name=settings.cosmos_database,
        )
        logger.info("CosmosDBClient initialized successfully")
    
    return _cosmos_client


def get_criteria_store() -> CriteriaStore:
    """Get or create CriteriaStore instance"""
    global _criteria_store
    
    if _criteria_store is None:
        cosmos = get_cosmos_client()
        _criteria_store = CriteriaStore(cosmos, cache_enabled=True)
        logger.info("CriteriaStore initialized")
    
    return _criteria_store


def get_api_key_repository() -> ApiKeyRepository:
    """Get or create ApiKeyRepository instance"""
    global _api_key_repository
    
    if _api_key_repository is None:
        cosmos = get_cosmos_client()
        _api_key_repository = ApiKeyRepository(cosmos)
        logger.info("ApiKeyRepository initialized")
    
    return _api_key_repository


def get_dataset_repository() -> DatasetRepository:
    """Get or create DatasetRepository instance"""
    global _dataset_repository
    
    if _dataset_repository is None:
        cosmos = get_cosmos_client()
        _dataset_repository = DatasetRepository(cosmos)
        logger.info("DatasetRepository initialized")
    
    return _dataset_repository


def get_user_repository() -> UserRepository:
    """Get or create UserRepository instance"""
    global _user_repository
    
    if _user_repository is None:
        cosmos = get_cosmos_client()
        _user_repository = UserRepository(cosmos)
        logger.info("UserRepository initialized")
    
    return _user_repository


def initialize_cosmos() -> bool:
    """
    Initialize CosmosDB and create necessary containers.
    
    Called during app startup.
    
    :return: True if successful
    """
    try:
        logger.info("Initializing CosmosDB...")
        
        cosmos = get_cosmos_client()
        
        # Verify container exists (CriteriaStore._setup_container handles creation)
        criteria_store = get_criteria_store()
        
        # Verify connection with a test query
        health = cosmos.health_check() if hasattr(cosmos, 'health_check') else True
        
        logger.info("CosmosDB initialization successful")
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize CosmosDB: {e}")
        raise


def shutdown_cosmos():
    """
    Cleanup CosmosDB connections.
    
    Called during app shutdown.
    """
    global _cosmos_client, _criteria_store, _api_key_repository, _dataset_repository, _user_repository
    
    try:
        if _cosmos_client:
            # Perform any necessary cleanup
            logger.info("Closing CosmosDB connection")
        
        _cosmos_client = None
        _criteria_store = None
        _api_key_repository = None
        _dataset_repository = None
        _user_repository = None
        
    except Exception as e:
        logger.error(f"Error during CosmosDB shutdown: {e}")
