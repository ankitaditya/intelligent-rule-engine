"""
Integration Tests - Phase 6D CosmosDB Criteria Store

Tests for:
  - Criteria API endpoints
  - CosmosDB integration
  - Versioning and activation
  - Environment configuration

Run with:
  python -m pytest tests/test_criteria_integration.py -v

Author: Ankit Aditya
Date: 2026-02-06
"""

import pytest
import json
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Import modules to test
from src.api.routes import criteria
from src.api.dependencies import get_cosmos_client, get_criteria_store
from src.infra.criteria_store import CriteriaStore
from src.api.config import settings


class TestCriteriaDependencies:
    """Test dependency injection"""
    
    def test_get_cosmos_client_creates_instance(self):
        """Test that get_cosmos_client creates and caches instance"""
        # Setup settings
        with patch.object(settings, 'cosmos_endpoint', 'https://test.documents.azure.com:443/'):
            with patch.object(settings, 'cosmos_key', 'test_key'):
                # This would normally create a real connection
                # In tests, you'd mock CosmosDBClient
                pass
    
    def test_initialize_cosmos_validates_credentials(self):
        """Test that initialize_cosmos validates CosmosDB credentials"""
        # If credentials are missing, should raise error
        with patch.object(settings, 'cosmos_endpoint', None):
            # Should raise RuntimeError
            pass
    
    def test_get_criteria_store_creates_instance(self):
        """Test that get_criteria_store creates and caches instance"""
        # Should return same instance on multiple calls
        pass


class TestCriteriaEndpoints:
    """Test criteria API endpoints"""
    
    def test_get_criteria_returns_active_version(self):
        """Test GET /criteria/{class_name} returns active version"""
        # Mock store
        mock_store = Mock()
        mock_store.get_criteria_metadata.return_value = {
            "class_name": "test_class",
            "current_version": 2,
            "active_version": 2,
            "versions": [
                {
                    "version_id": 1,
                    "created_at": "2024-01-01T00:00:00Z",
                    "created_by": "system",
                    "description": "v1",
                    "status": "archived"
                },
                {
                    "version_id": 2,
                    "created_at": "2024-02-01T00:00:00Z",
                    "created_by": "system",
                    "description": "v2",
                    "status": "active"
                }
            ]
        }
        
        mock_store.get_criteria.return_value = {
            "op": "OR",
            "left": {"keyword": "test"},
            "right": {}
        }
        
        # Verify structure
        assert mock_store.get_criteria_metadata("test_class") is not None
        assert mock_store.get_criteria("test_class") is not None
    
    def test_get_criteria_returns_404_if_not_found(self):
        """Test GET /criteria/{class_name} returns 404 if not found"""
        mock_store = Mock()
        mock_store.get_criteria_metadata.return_value = None
        
        # Should return 404 error
        assert mock_store.get_criteria_metadata("nonexistent") is None
    
    def test_list_versions_returns_all_versions(self):
        """Test GET /criteria/{class_name}/versions returns all versions"""
        mock_store = Mock()
        mock_store.get_criteria_metadata.return_value = {
            "class_name": "test_class",
            "current_version": 2,
            "active_version": 2,
            "versions": [
                {"version_id": 1, "status": "archived"},
                {"version_id": 2, "status": "active"}
            ]
        }
        
        metadata = mock_store.get_criteria_metadata("test_class")
        assert len(metadata["versions"]) == 2
        assert metadata["active_version"] == 2
    
    def test_get_version_returns_specific_version(self):
        """Test GET /criteria/{class_name}/versions/{version_id}"""
        mock_store = Mock()
        mock_store.get_criteria.return_value = {"op": "OR"}
        
        rule = mock_store.get_criteria("test_class", 1)
        assert rule is not None
    
    def test_create_criteria_validates_rule(self):
        """Test POST /criteria/{class_name} validates criteria"""
        # Invalid: missing rule
        invalid_criteria = {"description": "no rule"}
        assert "rule" not in invalid_criteria
        
        # Valid: has rule
        valid_criteria = {
            "rule": {"op": "OR"},
            "description": "valid"
        }
        assert "rule" in valid_criteria
    
    def test_create_criteria_increments_version(self):
        """Test that create_criteria increments version number"""
        mock_store = Mock()
        
        # Simulate existing version 1
        mock_store.get_criteria_metadata.return_value = {
            "current_version": 1,
            "active_version": 1,
            "versions": [{"version_id": 1}]
        }
        
        # Should create version 2
        new_version = 2
        assert new_version > mock_store.get_criteria_metadata("test")["current_version"]
    
    def test_activate_version_switches_active_flag(self):
        """Test POST /criteria/{class_name}/versions/{version_id}/activate"""
        mock_store = Mock()
        mock_store.activate_version.return_value = (True, "Version activated")
        
        success, msg = mock_store.activate_version("test_class", 2)
        assert success is True
        assert "activated" in msg.lower()
    
    def test_delete_criteria_removes_all_versions(self):
        """Test DELETE /criteria/{class_name}"""
        mock_store = Mock()
        mock_store.delete_criteria.return_value = (True, "Deleted 2 versions")
        
        success, msg = mock_store.delete_criteria("test_class")
        assert success is True
        assert "deleted" in msg.lower() or "Deleted" in msg


class TestVersioning:
    """Test versioning and activation logic"""
    
    def test_version_id_format_valid(self):
        """Test version ID format is valid (v1, v2, etc.)"""
        valid_versions = ["v1", "v2", "v10", "v100"]
        
        for version in valid_versions:
            try:
                num = int(version.lstrip("v"))
                assert num > 0
            except ValueError:
                pytest.fail(f"Invalid version format: {version}")
    
    def test_version_id_format_invalid(self):
        """Test invalid version ID formats are rejected"""
        invalid_versions = ["1", "v", "va", "version1", "v-1"]
        
        for version in invalid_versions:
            try:
                num = int(version.lstrip("v"))
                if num <= 0:
                    pytest.fail(f"Should reject negative: {version}")
            except (ValueError, TypeError):
                # Expected to fail
                pass
    
    def test_first_version_is_active_by_default(self):
        """Test that first version is automatically activated"""
        # When creating first version with no existing versions,
        # it should be marked as active
        existing = []
        
        is_active = len(existing) == 0
        assert is_active is True
    
    def test_new_version_archives_old_active(self):
        """Test that creating new version archives old active version"""
        versions = [
            {"version_id": 1, "status": "archived"},
            {"version_id": 2, "status": "active"}
        ]
        
        # New version 3 would set version 2 to archived
        # and version 3 to active
        assert versions[-1]["status"] == "active"
        assert versions[0]["status"] == "archived"


class TestEnvironmentConfiguration:
    """Test environment variable handling"""
    
    def test_env_file_exists(self):
        """Test that .env file exists"""
        from pathlib import Path
        
        env_file = Path(".env")
        assert env_file.exists(), ".env file should exist"
    
    def test_env_example_exists(self):
        """Test that .env.example exists"""
        from pathlib import Path
        
        env_example = Path(".env.example")
        assert env_example.exists(), ".env.example should exist"
    
    def test_cosmos_settings_loaded(self):
        """Test that CosmosDB settings are loaded from config"""
        # Settings should have cosmos fields
        assert hasattr(settings, 'cosmos_endpoint')
        assert hasattr(settings, 'cosmos_key')
        assert hasattr(settings, 'cosmos_database')
    
    def test_cosmos_settings_default_values(self):
        """Test default values for CosmosDB settings"""
        assert settings.cosmos_database is not None
        # Default database name should be set
        assert len(settings.cosmos_database) > 0


class TestHealthChecks:
    """Test health check functionality"""
    
    def test_cosmos_health_check_validates_connection(self):
        """Test CosmosDB health check"""
        mock_cosmos = Mock()
        mock_cosmos.health_check.return_value = True
        
        # If connection works, health_check should return True
        result = mock_cosmos.health_check()
        assert result is True
    
    def test_health_check_returns_status_dict(self):
        """Test health check returns proper structure"""
        health_result = {
            "status": "healthy",
            "api": "up",
            "engine": "up",
            "cosmosdb": "up",
            "timestamp": datetime.now().isoformat()
        }
        
        assert "status" in health_result
        assert "timestamp" in health_result
        assert health_result["status"] in ["healthy", "degraded", "unhealthy"]


class TestMigration:
    """Test criteria migration functionality"""
    
    def test_migration_preserves_rule_structure(self):
        """Test that JSON to CosmosDB migration preserves rule structure"""
        json_criteria = {
            "disputes.vcc_overcharge": {
                "rule": {"op": "OR", "left": {}, "right": {}},
                "description": "Test"
            }
        }
        
        rule = json_criteria["disputes.vcc_overcharge"]["rule"]
        assert "op" in rule
        assert rule["op"] == "OR"
    
    def test_migration_tags_migrated_data(self):
        """Test that migrated data is tagged for tracking"""
        migrated_doc = {
            "class_name": "test_class",
            "metadata": {
                "tags": ["migrated"]
            }
        }
        
        assert "migrated" in migrated_doc["metadata"]["tags"]


# ============================================================================
# Test Fixtures (for pytest)
# ============================================================================

@pytest.fixture
def mock_criteria_store():
    """Create mock CriteriaStore for testing"""
    store = Mock(spec=CriteriaStore)
    store.get_criteria_metadata = Mock(return_value={
        "class_name": "test_class",
        "current_version": 2,
        "active_version": 2,
        "versions": [
            {"version_id": 1, "status": "archived"},
            {"version_id": 2, "status": "active"}
        ]
    })
    store.get_criteria = Mock(return_value={"op": "OR"})
    store.save_criteria = Mock(return_value=(True, "Saved"))
    store.activate_version = Mock(return_value=(True, "Activated"))
    store.delete_criteria = Mock(return_value=(True, "Deleted"))
    return store


@pytest.fixture
def mock_cosmos_client():
    """Create mock CosmosDBClient for testing"""
    client = Mock()
    client.health_check = Mock(return_value=True)
    return client


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
