"""
Basic API Tests

Quick tests to verify all endpoints are working correctly.
Run with: python test_api_basic.py

Author: Ankit Aditya
Date:   2024-11-20
"""

import asyncio
from fastapi.testclient import TestClient
from src.api.app import app

client = TestClient(app)

def test_root():
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()
    print("✅ GET / - OK")

def test_health():
    """Test health endpoint"""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    print("✅ GET /health - OK")

def test_health_detailed():
    """Test detailed health endpoint"""
    response = client.get("/api/v1/health/detailed")
    assert response.status_code == 200
    data = response.json()
    assert "engine" in data
    assert "cosmosdb" in data
    print("✅ GET /health/detailed - OK")

def test_metrics():
    """Test metrics endpoint"""
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_evaluations" in data
    assert "uptime_seconds" in data
    print("✅ GET /metrics - OK")

def test_api_info():
    """Test API info endpoint"""
    response = client.get("/api/v1/api/info")
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == "1.0.0"
    assert "capabilities" in data
    print("✅ GET /api/info - OK")

def test_evaluate():
    """Test evaluation endpoint"""
    request_data = {
        "text": "This is a test email",
        "investigation": False
    }
    response = client.post("/api/v1/evaluate", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert "matched_category" in data
    assert "final_decision" in data
    print("✅ POST /evaluate - OK")

def test_evaluate_with_investigation():
    """Test evaluation with investigation mode"""
    request_data = {
        "text": "test email",
        "investigation": True
    }
    response = client.post("/api/v1/evaluate", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert "investigation" in data
    print("✅ POST /evaluate (with investigation) - OK")

def test_batch_evaluate():
    """Test batch evaluation endpoint"""
    requests_data = [
        {"text": "test 1"},
        {"text": "test 2"},
        {"text": "test 3"}
    ]
    response = client.post("/api/v1/batch-evaluate", json=requests_data)
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "queued"
    print(f"✅ POST /batch-evaluate - OK (job_id: {data['job_id'][:8]}...)")
    return data["job_id"]

def test_batch_status(job_id):
    """Test batch status endpoint"""
    response = client.get(f"/api/v1/batch-evaluate/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id
    print(f"✅ GET /batch-evaluate/{{job_id}} - OK (status: {data['status']})")

def test_criteria_get():
    """Test get criteria endpoint"""
    response = client.get("/api/v1/criteria/test_class")
    # May return 404 if not in store, but endpoint should be responsive
    assert response.status_code in [200, 404]
    print("✅ GET /criteria/{{class_name}} - OK")

def test_criteria_versions():
    """Test list criteria versions endpoint"""
    response = client.get("/api/v1/criteria/test_class/versions")
    assert response.status_code in [200, 404]
    print("✅ GET /criteria/{{class_name}}/versions - OK")

if __name__ == "__main__":
    print("=" * 70)
    print("PHASE 3 API - BASIC ENDPOINT TESTS")
    print("=" * 70)
    print()

    # Test basic endpoints
    print("Testing Monitoring & Health Endpoints:")
    test_root()
    test_health()
    test_health_detailed()
    test_metrics()
    test_api_info()
    print()

    print("Testing Evaluation Endpoints:")
    test_evaluate()
    test_evaluate_with_investigation()
    job_id = test_batch_evaluate()
    test_batch_status(job_id)
    print()

    print("Testing Criteria Management Endpoints:")
    test_criteria_get()
    test_criteria_versions()
    print()

    print("=" * 70)
    print("✅ ALL TESTS PASSED - Phase 3 API is Operational!")
    print("=" * 70)
    print()
    print("API Documentation available at: http://localhost:8000/docs")
    print("Start server with: python main_api.py")
