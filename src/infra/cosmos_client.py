"""
CosmosDB Client Wrapper

Provides a simple interface for CosmosDB operations with connection pooling
and error handling. Follows Azure SDK best practices for initialization and
resource management.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    from azure.cosmos import CosmosClient, PartitionKey, exceptions
except ImportError:
    raise ImportError(
        "azure-cosmos is required. Install with: pip install azure-cosmos"
    )


logger = logging.getLogger(__name__)


def _serialize_for_cosmos(obj: Any) -> Any:
    """
    Recursively serialize objects for Cosmos DB.
    Converts datetime objects to ISO format strings.
    
    Args:
        obj: Object to serialize
        
    Returns:
        Serialized object
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: _serialize_for_cosmos(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_serialize_for_cosmos(item) for item in obj]
    else:
        return obj


class CosmosDBClient:
    """
    Wrapper for Azure Cosmos DB operations.
    
    Handles connection, authentication, database/container creation,
    and basic CRUD operations. Uses best-practices initialization with
    automatic database and container creation if they don't exist.
    
    Example:
        client = CosmosDBClient(endpoint="https://...", key="...", database_name="my-db")
        container = client.create_container_if_not_exists("my-container", "/id")
        items = client.query_items("my-container", "SELECT * FROM c WHERE c.category = 'test'")
    """

    def __init__(
        self,
        endpoint: str,
        key: str,
        database_name: str = "intelligent_rule_engine",
        container_name: Optional[str] = None,
        partition_key_path: str = "/id",
        throughput: int = 400,
    ):
        """
        Initialize CosmosDB client and optionally create database/container.

        Args:
            endpoint: Azure Cosmos DB endpoint URL (e.g., https://localhost:8081/)
            key: Cosmos DB primary or secondary key
            database_name: Name of the database to create/use (default: intelligent_rule_engine)
            container_name: Optional container name to create immediately
            partition_key_path: Partition key path if creating container (default: /id)
            throughput: RU/s for container if creating (default: 400)
            
        Raises:
            ValueError: If endpoint or key is not provided
            RuntimeError: If client initialization fails
        """
        if not endpoint or not key:
            raise ValueError("Cosmos endpoint and key must be provided")

        self.endpoint = endpoint
        self.database_name = database_name
        self.client: Optional[CosmosClient] = None
        self.database = None
        self.container = None

        try:
            logger.info(f"Initializing Cosmos client for database={database_name}")
            self.client = CosmosClient(endpoint, key)
            
            # Create database if not exists
            self.database = self.client.create_database_if_not_exists(
                id=database_name
            )
            logger.info(f"Database '{database_name}' ready")
            
            # Create container if specified
            if container_name:
                self.container = self.create_container_if_not_exists(
                    container_name=container_name,
                    partition_key_path=partition_key_path,
                    throughput=throughput,
                )
                
        except Exception as e:
            logger.exception("Failed to initialize Cosmos DB: %s", e)
            raise RuntimeError(f"CosmosDB initialization failed: {e}") from e

    def create_container_if_not_exists(
        self,
        container_name: str,
        partition_key_path: str = "/id",
        throughput: int = 400,
    ) -> Any:
        """
        Create a container if it doesn't exist.
        
        Automatically detects serverless accounts and omits throughput parameter.
        For provisioned throughput accounts, uses the provided throughput value.

        Args:
            container_name: Name of the container
            partition_key_path: Partition key path (e.g., "/class_name")
            throughput: RU/s for the container (default 400, ignored for serverless)

        Returns:
            Container object

        Raises:
            RuntimeError: If container creation fails
        """
        try:
            logger.info(
                "Creating container if not exists: %s (partition_key=%s, throughput=%d)",
                container_name,
                partition_key_path,
                throughput,
            )
            
            # Try with throughput first (for provisioned accounts)
            try:
                container = self.database.create_container_if_not_exists(
                    id=container_name,
                    partition_key=PartitionKey(path=partition_key_path),
                    offer_throughput=throughput,
                )
                logger.info(
                    "Container '%s' ready (partition_key=%s, throughput=%d)",
                    container_name,
                    partition_key_path,
                    throughput,
                )
                return container
            except Exception as provision_error:
                # If error mentions serverless, retry without throughput
                if "serverless" in str(provision_error).lower():
                    logger.info(
                        "Serverless account detected, creating container without throughput: %s",
                        container_name,
                    )
                    container = self.database.create_container_if_not_exists(
                        id=container_name,
                        partition_key=PartitionKey(path=partition_key_path),
                    )
                    logger.info(
                        "Container '%s' ready (serverless, partition_key=%s)",
                        container_name,
                        partition_key_path,
                    )
                    return container
                else:
                    raise provision_error
                    
        except Exception as e:
            logger.exception("Failed to create/access container '%s': %s", container_name, e)
            raise RuntimeError(f"Container creation failed for {container_name}: {e}") from e

    def create_vector_container(
        self,
        container_name: str,
        partition_key_path: str = "/class_name",
        vector_path: str = "/vector",
        dimensions: int = 3072,
        throughput: int = 400,
    ) -> Any:
        """
        Create a container with vector indexing policy for native vector search.

        Uses cosine distance with flat index type.

        Args:
            container_name: Name of the container
            partition_key_path: Partition key path
            vector_path: Path to the vector field in documents
            dimensions: Vector dimensions (3072 for text-embedding-3-large)
            throughput: RU/s (ignored for serverless)

        Returns:
            Container object
        """
        vector_embedding_policy = {
            "vectorEmbeddings": [
                {
                    "path": vector_path,
                    "dataType": "float32",
                    "distanceFunction": "cosine",
                    "dimensions": dimensions,
                }
            ]
        }

        indexing_policy = {
            "includedPaths": [{"path": "/*"}],
            "excludedPaths": [{"path": f'{vector_path}/*'}],
            "vectorIndexes": [
                {"path": vector_path, "type": "flat"}
            ],
        }

        try:
            logger.info(
                "Creating vector container: %s (dims=%d, distance=cosine)",
                container_name, dimensions,
            )
            try:
                container = self.database.create_container_if_not_exists(
                    id=container_name,
                    partition_key=PartitionKey(path=partition_key_path),
                    offer_throughput=throughput,
                    indexing_policy=indexing_policy,
                    vector_embedding_policy=vector_embedding_policy,
                )
            except Exception as provision_error:
                if "serverless" in str(provision_error).lower():
                    container = self.database.create_container_if_not_exists(
                        id=container_name,
                        partition_key=PartitionKey(path=partition_key_path),
                        indexing_policy=indexing_policy,
                        vector_embedding_policy=vector_embedding_policy,
                    )
                else:
                    raise provision_error

            logger.info("Vector container '%s' ready", container_name)
            return container

        except Exception as e:
            logger.exception("Failed to create vector container '%s': %s", container_name, e)
            raise RuntimeError(f"Vector container creation failed for {container_name}: {e}") from e

    def create_vector_container(
        self,
        container_name: str,
        partition_key_path: str = "/class_name",
        vector_path: str = "/vector",
        dimensions: int = 3072,
        throughput: int = 400,
    ) -> Any:
        """
        Create a container with vector indexing policy for native vector search.

        Uses cosine distance with flat index type.

        Args:
            container_name: Name of the container
            partition_key_path: Partition key path
            vector_path: Path to the vector field in documents
            dimensions: Vector dimensions (3072 for text-embedding-3-large)
            throughput: RU/s (ignored for serverless)

        Returns:
            Container object
        """
        vector_embedding_policy = {
            "vectorEmbeddings": [
                {
                    "path": vector_path,
                    "dataType": "float32",
                    "distanceFunction": "cosine",
                    "dimensions": dimensions,
                }
            ]
        }

        indexing_policy = {
            "includedPaths": [{"path": "/*"}],
            "excludedPaths": [{"path": f'{vector_path}/*'}],
            "vectorIndexes": [
                {"path": vector_path, "type": "flat"}
            ],
        }

        try:
            logger.info(
                "Creating vector container: %s (dims=%d, distance=cosine)",
                container_name, dimensions,
            )
            
            # Try with throughput first
            try:
                container = self.database.create_container_if_not_exists(
                    id=container_name,
                    partition_key=PartitionKey(path=partition_key_path),
                    offer_throughput=throughput,
                    indexing_policy=indexing_policy,
                    vector_embedding_policy=vector_embedding_policy,
                )
            except Exception as provision_error:
                if "serverless" in str(provision_error).lower():
                    container = self.database.create_container_if_not_exists(
                        id=container_name,
                        partition_key=PartitionKey(path=partition_key_path),
                        indexing_policy=indexing_policy,
                        vector_embedding_policy=vector_embedding_policy,
                    )
                else:
                    raise provision_error

            logger.info("Vector container '%s' ready", container_name)
            return container

        except Exception as e:
            logger.exception("Failed to create vector container '%s': %s", container_name, e)
            raise RuntimeError(f"Vector container creation failed for {container_name}: {e}") from e

    def get_container(self, container_name: str) -> Any:
        """
        Get a container by name. Creates it if it doesn't exist.

        Args:
            container_name: Name of the container

        Returns:
            Container object

        Raises:
            RuntimeError: If container operation fails
        """
        try:
            return self.database.get_container_client(container_name)
        except exceptions.CosmosResourceNotFoundError:
            logger.warning("Container '%s' not found, attempting to create it", container_name)
            try:
                return self.create_container_if_not_exists(container_name)
            except Exception as e:
                logger.exception("Failed to create container '%s': %s", container_name, e)
                raise RuntimeError(f"Container '{container_name}' not found and creation failed: {e}") from e
        except Exception as e:
            logger.exception("Failed to get container '%s': %s", container_name, e)
            raise RuntimeError(f"Failed to get container: {e}") from e

    def insert_item(self, container_name: str, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Insert an item into a container.

        Args:
            container_name: Name of the container
            item: Item to insert (must include 'id' and partition key)

        Returns:
            Inserted item

        Raises:
            ValueError: If item is missing required fields
            RuntimeError: If insertion fails
        """
        if "id" not in item:
            raise ValueError("Item must have 'id' field")

        try:
            container = self.get_container(container_name)
            serialized_item = _serialize_for_cosmos(item)
            result = container.create_item(body=serialized_item)
            logger.debug("Inserted item '%s' into container '%s'", item.get("id"), container_name)
            return result
        except exceptions.CosmosResourceExistsError:
            logger.warning("Item '%s' already exists in '%s'", item.get("id"), container_name)
            raise RuntimeError(f"Item '{item.get('id')}' already exists") from None
        except Exception as e:
            logger.exception("Failed to insert item into '%s': %s", container_name, e)
            raise RuntimeError(f"Insertion failed: {e}") from e

    def read_item(
        self, container_name: str, item_id: str, partition_key: str
    ) -> Optional[Dict[str, Any]]:
        """
        Read a single item from a container.

        Args:
            container_name: Name of the container
            item_id: ID of the item to read
            partition_key: Partition key value

        Returns:
            Item if found, None otherwise

        Raises:
            RuntimeError: If read operation fails
        """
        try:
            container = self.get_container(container_name)
            item = container.read_item(item=item_id, partition_key=partition_key)
            logger.debug("Read item '%s' from container '%s'", item_id, container_name)
            return item
        except exceptions.CosmosResourceNotFoundError:
            logger.debug("Item '%s' not found in container '%s'", item_id, container_name)
            return None
        except Exception as e:
            logger.exception("Failed to read item '%s' from '%s': %s", item_id, container_name, e)
            raise RuntimeError(f"Read operation failed: {e}") from e

    def update_item(
        self, container_name: str, item: Dict[str, Any], partition_key: str
    ) -> Dict[str, Any]:
        """
        Update an item in a container (replace entire item).

        Args:
            container_name: Name of the container
            item: Updated item (must include 'id')
            partition_key: Partition key value

        Returns:
            Updated item

        Raises:
            RuntimeError: If update fails
        """
        try:
            container = self.get_container(container_name)
            serialized_item = _serialize_for_cosmos(item)
            result = container.upsert_item(
                body=serialized_item
            )
            logger.debug("Updated item '%s' in container '%s'", item.get("id"), container_name)
            return result
        except Exception as e:
            logger.exception("Failed to update item in '%s': %s", container_name, e)
            raise RuntimeError(f"Update operation failed: {e}") from e

    def delete_item(
        self, container_name: str, item_id: str, partition_key: str
    ) -> bool:
        """
        Delete an item from a container.

        Args:
            container_name: Name of the container
            item_id: ID of the item to delete
            partition_key: Partition key value

        Returns:
            True if deleted, False if not found

        Raises:
            RuntimeError: If deletion fails
        """
        try:
            container = self.get_container(container_name)
            container.delete_item(item=item_id, partition_key=partition_key)
            logger.debug("Deleted item '%s' from container '%s'", item_id, container_name)
            return True
        except exceptions.CosmosResourceNotFoundError:
            logger.debug("Item '%s' not found in container '%s'", item_id, container_name)
            return False
        except Exception as e:
            logger.exception("Failed to delete item '%s' from '%s': %s", item_id, container_name, e)
            raise RuntimeError(f"Delete operation failed: {e}") from e

    def query_items(
        self,
        container_name: str,
        query: str,
        max_item_count: Optional[int] = None,
        parameters: Optional[List[Dict[str, Any]]] = None,
        partition_key_path: str = "/id",
        throughput: int = 400,
    ) -> List[Dict[str, Any]]:
        """
        Query items from a container using SQL.

        Args:
            container_name: Name of the container
            query: SQL query string (e.g., "SELECT * FROM c WHERE c.category = @category")
            parameters: Optional query parameters (e.g., [{"name": "@category", "value": "test"}])
            partition_key_path: Partition key path if container needs to be created (default: /id)
            throughput: RU/s if container needs to be created (default: 400)

        Returns:
            List of matching items

        Raises:
            RuntimeError: If query fails
        """
        try:
            container = self.get_container(container_name)
            items = list(container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True, max_item_count=max_item_count))
            logger.debug("Query returned %d items from container '%s'", len(items), container_name)
            return items
        except (exceptions.CosmosResourceNotFoundError, RuntimeError) as e:
            # If container not found, create it and retry
            if "not found" in str(e).lower():
                logger.warning(
                    "Container '%s' not found, attempting to create it",
                    container_name,
                )
                try:
                    self.create_container_if_not_exists(
                        container_name=container_name,
                        partition_key_path=partition_key_path,
                        throughput=throughput,
                    )
                    logger.info("Container '%s' created successfully, retrying query", container_name)
                    container = self.get_container(container_name)
                    items = list(container.query_items(query=query, parameters=parameters, enable_cross_partition_query=True, max_item_count=max_item_count))
                    logger.debug("Query returned %d items from container '%s'", len(items), container_name)
                    return items
                except Exception as create_error:
                    logger.exception("Failed to create container '%s': %s", container_name, create_error)
                    raise RuntimeError(f"Query operation failed and container creation also failed: {create_error}") from create_error
            else:
                logger.exception("Failed to query items from '%s': %s", container_name, e)
                raise RuntimeError(f"Query operation failed: {e}") from e
        except Exception as e:
            logger.exception("Failed to query items from '%s': %s", container_name, e)
            raise RuntimeError(f"Query operation failed: {e}") from e

    def health_check(self) -> bool:
        """
        Verify CosmosDB connection is healthy.

        Returns:
            True if connection is working, False otherwise
        """
        try:
            if not self.client or not self.database:
                return False
            
            # Try to read database properties as a simple health check
            self.database.read()
            logger.debug("Health check passed for database '%s'", self.database_name)
            return True
        except Exception as e:
            logger.warning("Health check failed for database '%s': %s", self.database_name, e)
            return False

    def close(self):
        """
        Close the CosmosDB client connection and clean up resources.
        
        Should be called when shutting down or when client is no longer needed.
        """
        if self.client:
            try:
                self.client.close()
                logger.info("CosmosDB client connection closed")
            except Exception as e:
                logger.exception("Error closing CosmosDB client: %s", e)
            finally:
                self.client = None
                self.database = None
                self.container = None
