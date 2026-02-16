"""
JWT Authentication Testing Script

Tests the JWT token exchange and refresh endpoints without relying on Entra ID.
"""

import requests
import json
import time
from datetime import datetime, timedelta
import jwt

# Configuration
API_BASE_URL = "http://localhost:8001"
JWT_SECRET_KEY = "your-super-secret-key-change-in-production-min-32-chars-long-value"
JWT_ALGORITHM = "HS256"

# ANSI colors for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_test(test_name: str):
    """Print test header"""
    print(f"\n{BLUE}{'=' * 60}")
    print(f"TEST: {test_name}")
    print(f"{'=' * 60}{RESET}")


def print_success(message: str):
    """Print success message"""
    print(f"{GREEN}✓ {message}{RESET}")


def print_error(message: str):
    """Print error message"""
    print(f"{RED}✗ {message}{RESET}")


def print_info(message: str):
    """Print info message"""
    print(f"{YELLOW}ℹ {message}{RESET}")


def create_mock_entra_token() -> str:
    """Create a mock Entra ID token for testing"""
    payload = {
        "email": "test.user@company.com",
        "name": "Test User",
        "preferred_username": "testuser",
        "oid": "12345678-1234-1234-1234-123456789012",
        "exp": datetime.utcnow() + timedelta(hours=1),
    }
    
    # Sign with the same key as the backend (for testing only)
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token


def test_token_exchange():
    """Test POST /api/v1/auth/token"""
    print_test("Token Exchange (POST /api/v1/auth/token)")
    
    entra_token = create_mock_entra_token()
    print_info(f"Created mock Entra ID token")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/auth/token",
            json={"entra_id_token": entra_token},
        )
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Token exchange successful")
            print_info(f"Access token: {data['access_token'][:50]}...")
            print_info(f"Refresh token: {data['refresh_token'][:50]}...")
            print_info(f"Expires in: {data['expires_in']} seconds")
            return data
        else:
            print_error(f"Token exchange failed: {response.text}")
            return None
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return None


def test_protected_endpoint(access_token: str):
    """Test POST /api/v1/evaluate with JWT"""
    print_test("Protected Endpoint (POST /api/v1/evaluate with JWT)")
    
    headers = {
        "Authorization": f"Bearer {access_token}",
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/evaluate",
            json={
                "text": "Test email content",
                "class_name": "test",
            },
            headers=headers,
        )
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            print_success("Protected endpoint accepted JWT token")
            print_info(f"Response: {response.json()}")
            return True
        elif response.status_code == 401:
            print_error("Protected endpoint rejected JWT token (401)")
            return False
        else:
            print_info(f"Response: {response.text[:200]}")
            return True
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return False


def test_protected_endpoint_without_jwt():
    """Test POST /api/v1/evaluate without JWT"""
    print_test("Protected Endpoint Without JWT (POST /api/v1/evaluate)")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/evaluate",
            json={
                "text": "Test email content",
                "class_name": "test",
            },
        )
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 403:
            print_success("Protected endpoint correctly rejected request without JWT")
            return True
        else:
            print_error(f"Expected 403, got {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return False


def test_token_refresh(refresh_token: str):
    """Test POST /api/v1/auth/refresh"""
    print_test("Token Refresh (POST /api/v1/auth/refresh)")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Token refresh successful")
            print_info(f"New access token: {data['access_token'][:50]}...")
            print_info(f"Expires in: {data['expires_in']} seconds")
            return data['access_token']
        else:
            print_error(f"Token refresh failed: {response.text}")
            return None
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return None


def test_invalid_token():
    """Test protected endpoint with invalid token"""
    print_test("Invalid Token Test (POST /api/v1/evaluate with invalid JWT)")
    
    headers = {
        "Authorization": "Bearer invalid_token_here",
    }
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/evaluate",
            json={
                "text": "Test email content",
                "class_name": "test",
            },
            headers=headers,
        )
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 401:
            print_success("Protected endpoint correctly rejected invalid JWT")
            return True
        else:
            print_error(f"Expected 401, got {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return False


def test_public_endpoints():
    """Test that GET endpoints don't require JWT"""
    print_test("Public Endpoints (GET /api/v1/criteria without JWT)")
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/criteria")
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code in [200, 404]:  # 200 if exists, 404 if not
            print_success("Public endpoint accessible without JWT")
            return True
        elif response.status_code == 401:
            print_error("Public endpoint incorrectly requires JWT")
            return False
        else:
            print_info(f"Response status: {response.status_code}")
            return True
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return False


def test_health_check():
    """Test health check endpoint"""
    print_test("Health Check (GET /health)")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        
        print_info(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print_success("Health check endpoint is working")
            print_info(f"Status: {data.get('status')}")
            return True
        else:
            print_error(f"Health check failed with status {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Request failed: {e}")
        return False


def main():
    """Run all tests"""
    print(f"\n{BLUE}{'=' * 60}")
    print("JWT Authentication Testing Suite")
    print(f"API Base URL: {API_BASE_URL}")
    print(f"{'=' * 60}{RESET}")
    
    results = {}
    
    # Test 1: Health check
    results['health_check'] = test_health_check()
    
    # Test 2: Token exchange
    token_data = test_token_exchange()
    results['token_exchange'] = token_data is not None
    
    if token_data:
        access_token = token_data['access_token']
        refresh_token = token_data['refresh_token']
        
        # Test 3: Protected endpoint with valid JWT
        results['protected_with_jwt'] = test_protected_endpoint(access_token)
        
        # Test 4: Token refresh
        new_access_token = test_token_refresh(refresh_token)
        results['token_refresh'] = new_access_token is not None
    
    # Test 5: Protected endpoint without JWT
    results['protected_without_jwt'] = test_protected_endpoint_without_jwt()
    
    # Test 6: Invalid token
    results['invalid_token'] = test_invalid_token()
    
    # Test 7: Public endpoints
    results['public_endpoints'] = test_public_endpoints()
    
    # Print summary
    print(f"\n{BLUE}{'=' * 60}")
    print("Test Summary")
    print(f"{'=' * 60}{RESET}")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = f"{GREEN}PASS{RESET}" if result else f"{RED}FAIL{RESET}"
        print(f"{test_name:<30} {status}")
    
    print(f"\n{BLUE}Total: {passed}/{total} tests passed{RESET}\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
