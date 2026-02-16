# API Documentation - AP Intelligent Rule Engine

**Version:** 1.0.0  
**Last Updated:** 2026-02-11  
**Base URL:** `http://localhost:8001`

---

## Table of Contents

1. [Authentication](#authentication)
2. [Overview](#overview)
3. [Evaluation Endpoints](#evaluation-endpoints)
4. [Criteria Management Endpoints](#criteria-management-endpoints)
5. [Async Task Endpoints](#async-task-endpoints)
6. [Batch Processing Endpoints](#batch-processing-endpoints)
7. [Monitoring & Health Endpoints](#monitoring--health-endpoints)
8. [Error Codes & Handling](#error-codes--handling)
9. [API Documentation & Exploration](#support--documentation)

---

## Authentication

### JWT Token-Based Authentication

The API uses JWT (JSON Web Tokens) for authentication. All POST, PUT, and DELETE requests require a valid JWT token in the `Authorization` header.

#### 1. Get JWT Token (Exchange Entra ID Token)

**Endpoint:** `POST /api/v1/auth/token`  
**Authentication:** Not required (public endpoint)

Exchange an Entra ID token from Azure/Microsoft authentication for a JWT token pair (access + refresh).

##### Request

```json
{
  "entra_id_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `entra_id_token` | string | Yes | Token obtained from Entra ID login |

##### Response (200 OK)

```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 900,
  "refresh_expires_in": 604800
}
```

| Field | Type | Description |
|-------|------|-------------|
| `access_token` | string | JWT token for API requests (valid 15 minutes) |
| `refresh_token` | string | Token for refreshing access token (valid 7 days) |
| `token_type` | string | Always "bearer" |
| `expires_in` | integer | Access token TTL in seconds |
| `refresh_expires_in` | integer | Refresh token TTL in seconds |

##### Error Responses

**401 Unauthorized** - Invalid Entra ID token
```json
{
  "detail": "Invalid Entra ID token"
}
```

**500 Internal Server Error**
```json
{
  "detail": "Token exchange failed"
}
```

---

#### 2. Refresh Access Token

**Endpoint:** `POST /api/v1/auth/refresh`  
**Authentication:** Not required (public endpoint)

Get a new access token using a valid refresh token.

##### Request

```json
{
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `refresh_token` | string | Yes | Valid refresh token from token exchange |

##### Response (200 OK)

```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 900
}
```

| Field | Type | Description |
|-------|------|-------------|
| `access_token` | string | New JWT token for API requests |
| `token_type` | string | Always "bearer" |
| `expires_in` | integer | Access token TTL in seconds |

##### Error Responses

**401 Unauthorized** - Invalid or expired refresh token
```json
{
  "detail": "Invalid or expired refresh token"
}
```

---

### Using JWT Token

Add the JWT token to the `Authorization` header for all protected requests:

```bash
curl -H "Authorization: Bearer {access_token}" \
  POST http://localhost:8001/api/v1/evaluate \
  -d '{"text": "..."}' \
  -H "Content-Type: application/json"
```

### Protected Endpoints

All endpoints that modify data require JWT authentication:

- **POST** `/api/v1/evaluate` - Synchronous evaluation
- **POST** `/api/v1/evaluate/async` - Asynchronous evaluation
- **DELETE** `/api/v1/tasks/{task_id}` - Cancel task
- **POST/PUT/DELETE** Criteria endpoints - Manage rules

### Public Endpoints

These endpoints do not require authentication:

- **GET** `/api/v1/criteria/*` - View criteria
- **GET** `/api/v1/tasks/{task_id}` - Get task status
- **GET** `/api/v1/tasks/{task_id}/result` - Get task result
- **GET** `/health` - Health check
- **WebSocket** `/ws/tasks/{task_id}` - Task updates

---

## Overview

The AP Intelligent Rule Engine API provides REST endpoints for:
- **Synchronous evaluation** - Immediate rule matching
- **Asynchronous evaluation** - Background processing via Celery
- **Batch processing** - Bulk evaluation with progress tracking
- **Criteria management** - CRUD operations on classification rules
- **Task monitoring** - Real-time status tracking and WebSocket support
- **Health & metrics** - System health and performance monitoring

All endpoints return JSON responses. Timestamps are in ISO 8601 format.

---

## Evaluation Endpoints

### 1. Evaluate Text (Synchronous)

**Endpoint:** `POST /api/v1/evaluate`  
**Path:** `src/api/routes/evaluate.py`  
**Response Model:** `EvaluationResult`

#### Request

```json
{
  "text": "The virtual card was overcharged by $150 compared to the quoted amount.",
  "class_name": null,
  "version_id": null,
  "investigation": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `text` | string | Yes | Email/document content to evaluate |
| `class_name` | string | No | Specific class to evaluate against (null = all) |
| `version_id` | string | No | Specific criteria version (null = active) |
| `investigation` | boolean | No | Include detailed execution trace (default: false) |

#### Response (200 OK)

```json
{
  "matched_category": "disputes_chargebacks.vcc_overcharge",
  "final_decision": "match",
  "rule_results": {
    "disputes_chargebacks.vcc_overcharge": {
      "keyword_match": {
        "final_decision": "match",
        "output": true,
        "success": true,
        "confidence_score": 0.95
      },
      "regex_match": {
        "final_decision": "match",
        "output": true,
        "success": true,
        "confidence_score": 0.88
      }
    }
  },
  "investigation": null,
  "used_version": null
}
```

| Field | Type | Description |
|-------|------|-------------|
| `matched_category` | string | Classification result (null if no match) |
| `final_decision` | string | "match" or "no_match" |
| `rule_results` | object | Detailed rule evaluation tree |
| `investigation` | object | Detailed trace (if investigation=true) |
| `used_version` | string | Criteria version used |

#### Error Responses

**400 Bad Request** - Missing or invalid text
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Text field is required and cannot be empty"
}
```

**500 Internal Server Error** - Engine failure
```json
{
  "error": "EVALUATION_ERROR",
  "message": "Failed to evaluate: {detailed error}"
}
```

#### Example Usage

```bash
curl -X POST http://localhost:8001/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Virtual card overcharge issue",
    "investigation": false
  }'
```

---

## Criteria Management Endpoints

### 2. Get All Criteria (NEW)

**Endpoint:** `GET /api/v1/criteria`  
**Path:** `src/api/routes/criteria.py`

#### Request

No request body required.

```bash
curl -X GET http://localhost:8001/api/v1/criteria
```

#### Response (200 OK)

```json
{
  "total_classes": 5,
  "retrieved_classes": 5,
  "failed_classes": 0,
  "criteria": [
    {
      "class_name": "disputes_chargebacks.vcc_overcharge",
      "version_id": "v1",
      "active": true,
      "created_at": "2026-02-09T02:38:56.106Z",
      "created_by": "system",
      "description": "VCC overcharge detection rules",
      "rule": {
        "op": "OR",
        "left": {
          "op": "AND",
          "left": { "keyword": "vcc" },
          "right": { "regex": "overcharge" }
        },
        "right": {
          "genai": {
            "model": "gpt-4.1",
            "query": "Is this a VCC overcharge?"
          }
        }
      }
    }
  ],
  "timestamp": "2026-02-09T02:38:56.106Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `total_classes` | integer | Total classes in store |
| `retrieved_classes` | integer | Successfully fetched classes |
| `failed_classes` | integer | Failed fetches |
| `criteria` | array | Array of criteria objects |
| `timestamp` | string | Response timestamp |

#### Error Response

**500 Internal Server Error**
```json
{
  "error": "NOT_FOUND",
  "message": "Failed to retrieve criteria"
}
```

---

### 3. Get Single Criteria Class

**Endpoint:** `GET /api/v1/criteria/{class_name}`  
**Path:** `src/api/routes/criteria.py`

#### Request

```bash
curl -X GET http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge
```

#### Response (200 OK)

```json
{
  "class_name": "disputes_chargebacks.vcc_overcharge",
  "version_id": "v1",
  "active": true,
  "created_at": "2026-02-09T02:38:56.106Z",
  "rule": {
    "op": "OR",
    "left": { "keyword": "vcc" },
    "right": { "regex": "virtual.?card" }
  },
  "rule_count": 42
}
```

#### Error Response

**404 Not Found**
```json
{
  "error": "NOT_FOUND",
  "message": "Criteria not found for class: invalid_class"
}
```

---

### 4. List Criteria Versions

**Endpoint:** `GET /api/v1/criteria/{class_name}/versions`  
**Path:** `src/api/routes/criteria.py`

#### Request

```bash
curl -X GET http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/versions
```

#### Response (200 OK)

```json
{
  "class_name": "disputes_chargebacks.vcc_overcharge",
  "current_version": 2,
  "active_version": 2,
  "versions": [
    {
      "version_id": "v1",
      "created_at": "2026-01-15T10:30:00Z",
      "created_by": "system",
      "description": "Initial VCC detection rules",
      "active": false,
      "status": "archived"
    },
    {
      "version_id": "v2",
      "created_at": "2026-02-01T14:20:00Z",
      "created_by": "api_user",
      "description": "Enhanced with GenAI rules",
      "active": true,
      "status": "active"
    }
  ]
}
```

---

### 5. Get Specific Criteria Version

**Endpoint:** `GET /api/v1/criteria/{class_name}/versions/{version_id}`  
**Path:** `src/api/routes/criteria.py`

#### Request

```bash
curl -X GET http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/versions/v2
```

#### Response (200 OK)

```json
{
  "class_name": "disputes_chargebacks.vcc_overcharge",
  "version_id": "v2",
  "created_at": "2026-02-01T14:20:00Z",
  "created_by": "api_user",
  "description": "Enhanced with GenAI rules",
  "rule": {
    "op": "OR",
    "left": { "keyword": "vcc" },
    "right": { "genai": { "model": "gpt-4.1" } }
  }
}
```

---

### 6. Create or Update Criteria

**Endpoint:** `POST /api/v1/criteria/{class_name}`  
**Path:** `src/api/routes/criteria.py`

#### Request

```json
{
  "rule": {
    "op": "AND",
    "left": { "keyword": "vcc" },
    "right": { "keyword": "overcharge" }
  },
  "description": "VCC overcharge detection rules",
  "created_by": "api_user",
  "tags": ["disputes", "vcc", "overcharge"]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `rule` | object | Yes | Rule tree structure |
| `description` | string | No | Version description |
| `created_by` | string | No | Creator identifier |
| `tags` | array | No | Classification tags |

#### Response (200 OK)

```json
{
  "class_name": "disputes_chargebacks.vcc_overcharge",
  "version_id": "v3",
  "created_at": "2026-02-09T04:05:29Z",
  "message": "Criteria saved as version 3",
  "active": true
}
```

#### Error Responses

**400 Bad Request**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Criteria must contain 'rule' field"
}
```

**500 Internal Server Error**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Failed to create criteria: {details}"
}
```

---

### 7. Activate Criteria Version

**Endpoint:** `POST /api/v1/criteria/{class_name}/versions/{version_id}/activate`  
**Path:** `src/api/routes/criteria.py`

#### Request

```bash
curl -X POST http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/versions/v2/activate
```

#### Response (200 OK)

```json
{
  "class_name": "disputes_chargebacks.vcc_overcharge",
  "version_id": "v2",
  "activated_at": "2026-02-09T04:05:29Z",
  "message": "Criteria version v2 activated successfully"
}
```

#### Error Response

**404 Not Found**
```json
{
  "error": "NOT_FOUND",
  "message": "Criteria not found for class: vcc_overcharge, version: v5"
}
```

---

### 8. Delete Criteria

**Endpoint:** `DELETE /api/v1/criteria/{class_name}`  
**Path:** `src/api/routes/criteria.py`

#### Request

```bash
curl -X DELETE http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge
```

#### Response (200 OK)

```json
{
  "message": "Criteria for class 'disputes_chargebacks.vcc_overcharge' deleted successfully",
  "details": "Deleted 3 versions from CosmosDB"
}
```

#### Error Response

**404 Not Found**
```json
{
  "error": "NOT_FOUND",
  "message": "Criteria not found for class: invalid_class"
}
```

---

### 9. Rename Criteria Class

**Endpoint:** `POST /api/v1/criteria/{old_class_name}/rename`  
**Path:** `src/api/routes/criteria.py`  
**Authentication:** Required (JWT token)

Rename an existing criteria class while preserving all versions and version history.

#### Request

```bash
curl -X POST http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/rename \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"new_class_name": "disputes.vcc_overcharge"}'
```

#### Request Body

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `new_class_name` | string | Yes | New class name (format: `category.subcategory`) |

#### Response (200 OK)

```json
{
  "success": true,
  "old_class_name": "disputes_chargebacks.vcc_overcharge",
  "new_class_name": "disputes.vcc_overcharge",
  "message": "Criteria successfully renamed from 'disputes_chargebacks.vcc_overcharge' to 'disputes.vcc_overcharge'",
  "renamed_at": "2026-02-13T02:43:00.000Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `success` | boolean | Operation result |
| `old_class_name` | string | Previous class name |
| `new_class_name` | string | New class name |
| `message` | string | Status message |
| `renamed_at` | string | Timestamp of rename operation |

#### Error Responses

**400 Bad Request** (Invalid format)
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Invalid new class name format: invalid_name"
}
```

Valid naming format: lowercase letters, numbers, underscores, with at least one dot separating category and subcategory.

**404 Not Found** (Class doesn't exist)
```json
{
  "error": "NOT_FOUND",
  "message": "Criteria not found: disputes_chargebacks.vcc_overcharge"
}
```

**409 Conflict** (New name already exists)
```json
{
  "error": "CONFLICT",
  "message": "Criteria with name 'disputes.vcc_overcharge' already exists"
}
```

#### Notes

- All versions associated with the criteria are preserved
- The class name format must follow: `category.subcategory` pattern
- Valid characters: lowercase letters, digits, underscores
- This is a clean rename (no historical tracking of old name)

---

## Async Task Endpoints

These endpoints integrate with Celery for high-load processing via Redis broker.

### 9. Submit Async Evaluation Task

**Endpoint:** `POST /api/v1/evaluate/async`  
**Path:** `main_api.py`  
**Queue:** `evaluate` (priority 10)

#### Request

```json
{
  "text": "The virtual card was overcharged by $150 compared to the quoted amount.",
  "criteria_id": "fctg-5-issue-type-version1"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `text` | string | Yes | Email/document content |
| `criteria_id` | string | No | Criteria version (default: active) |

#### Response (200 OK)

```json
{
  "task_id": "abc-123-def-456-ghi-789",
  "status": "submitted",
  "message": "Task submitted to evaluation queue",
  "result_url": "/api/v1/tasks/abc-123-def-456-ghi-789/result",
  "status_url": "/api/v1/tasks/abc-123-def-456-ghi-789",
  "websocket_url": "ws://localhost:8001/ws/tasks/abc-123-def-456-ghi-789"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `task_id` | string | Unique task identifier |
| `status` | string | "submitted" |
| `result_url` | string | Endpoint to fetch results |
| `status_url` | string | Endpoint to check status |
| `websocket_url` | string | WebSocket for real-time updates |

#### Error Response

**400 Bad Request**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "Text field is required"
}
```

#### Example Usage

```bash
# Submit task
TASK_ID=$(curl -X POST http://localhost:8001/api/v1/evaluate/async \
  -H "Content-Type: application/json" \
  -d '{"text": "VCC overcharge"}' | jq -r '.task_id')

# Poll status
curl http://localhost:8001/api/v1/tasks/$TASK_ID

# Get result when complete
curl http://localhost:8001/api/v1/tasks/$TASK_ID/result
```

---

### 10. Get Task Status

**Endpoint:** `GET /api/v1/tasks/{task_id}`  
**Path:** `main_api.py`

#### Request

```bash
curl http://localhost:8001/api/v1/tasks/abc-123-def-456-ghi-789
```

#### Response (200 OK)

```json
{
  "task_id": "abc-123-def-456-ghi-789",
  "state": "SUCCESS",
  "progress": 100,
  "result": {
    "matched_category": "disputes_chargebacks.vcc_overcharge",
    "confidence": 0.95,
    "evaluation_time_ms": 234
  }
}
```

**Possible States:**
- `PENDING` - Task queued, not started
- `STARTED` - Task running on worker
- `SUCCESS` - Task completed successfully
- `FAILURE` - Task failed with error
- `RETRY` - Task retrying after failure
- `REVOKED` - Task cancelled by user

#### Error Response

**500 Internal Server Error**
```json
{
  "error": "INTERNAL_ERROR",
  "message": "Failed to get task status"
}
```

---

### 11. Get Task Result

**Endpoint:** `GET /api/v1/tasks/{task_id}/result`  
**Path:** `main_api.py`

#### Request

```bash
curl http://localhost:8001/api/v1/tasks/abc-123-def-456-ghi-789/result
```

#### Response (200 OK)

```json
{
  "task_id": "abc-123-def-456-ghi-789",
  "request_id": "req-789-xyz-012",
  "text": "The virtual card was overcharged...",
  "matched": true,
  "category": "disputes_chargebacks.vcc_overcharge",
  "confidence": 0.95,
  "evaluation_time_ms": 234,
  "final_decision": "match"
}
```

#### Error Responses

**202 Accepted** - Task still processing
```json
{
  "error": "INTERNAL_ERROR",
  "message": "Task is still pending"
}
```

**500 Internal Server Error** - Task failed
```json
{
  "error": "INTERNAL_ERROR",
  "message": "Task failed: {error details}"
}
```

---

### 12. Cancel Task

**Endpoint:** `DELETE /api/v1/tasks/{task_id}`  
**Path:** `main_api.py`

#### Request

```bash
curl -X DELETE http://localhost:8001/api/v1/tasks/abc-123-def-456-ghi-789
```

#### Response (200 OK)

```json
{
  "task_id": "abc-123-def-456-ghi-789",
  "cancelled": true,
  "message": "Task revoked and terminated"
}
```

---

### 13. WebSocket Real-Time Updates

**Endpoint:** `WS /ws/tasks/{task_id}`  
**Path:** `main_api.py`  
**Protocol:** WebSocket

#### Connection

```javascript
const ws = new WebSocket('ws://localhost:8001/ws/tasks/abc-123-def-456-ghi-789');
```

#### Messages Sent

**Connected Event**
```json
{
  "event": "connected",
  "task_id": "abc-123-def-456-ghi-789",
  "state": "PENDING",
  "timestamp": "2026-02-09T04:05:29.212Z"
}
```

**Status Update Event**
```json
{
  "event": "status_update",
  "task_id": "abc-123-def-456-ghi-789",
  "state": "STARTED",
  "timestamp": "2026-02-09T04:05:30.000Z"
}
```

**Completion Event**
```json
{
  "event": "completed",
  "task_id": "abc-123-def-456-ghi-789",
  "state": "SUCCESS",
  "result": {
    "matched_category": "disputes_chargebacks.vcc_overcharge",
    "confidence": 0.95
  },
  "timestamp": "2026-02-09T04:05:35.000Z"
}
```

**Error Event**
```json
{
  "event": "error",
  "task_id": "abc-123-def-456-ghi-789",
  "state": "FAILURE",
  "error": "Evaluation failed: {details}",
  "timestamp": "2026-02-09T04:05:35.000Z"
}
```

#### Example Usage

```javascript
const taskId = 'abc-123-def-456-ghi-789';
const ws = new WebSocket(`ws://localhost:8001/ws/tasks/${taskId}`);

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log(`[${message.event}] ${message.state}`);
  
  if (message.event === 'completed') {
    console.log('Result:', message.result);
    ws.close();
  }
};
```

---

## Batch Processing Endpoints

### 14. Submit Batch Evaluation Job

**Endpoint:** `POST /api/batch-evaluate`  
**Path:** `src/api/batch_routes.py`

#### Request

```json
{
  "texts": [
    "Invoice from vendor ABC",
    "PO overcharge by 15%",
    "Payment status query"
  ],
  "metadata": {
    "source": "email",
    "user_id": "user123",
    "batch_name": "daily_processing"
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `texts` | array | Yes | List of text items to evaluate |
| `metadata` | object | No | Custom metadata for job |

#### Response (202 Accepted)

```json
{
  "job_id": "job-abc-123-def-456",
  "status": "SUBMITTED",
  "progress": 0,
  "total_items": 3,
  "completed_items": 0,
  "failed_items": 0,
  "created_at": "2026-02-09T04:05:29.212Z",
  "started_at": null,
  "completed_at": null
}
```

#### Error Response

**400 Bad Request**
```json
{
  "error": "VALIDATION_ERROR",
  "message": "texts field is required and must be a non-empty array"
}
```

---

### 15. Get Batch Job Status

**Endpoint:** `GET /api/batch-evaluate/{job_id}`  
**Path:** `src/api/batch_routes.py`

#### Request

```bash
curl http://localhost:8001/api/batch-evaluate/job-abc-123-def-456
```

#### Response (200 OK)

```json
{
  "job_id": "job-abc-123-def-456",
  "status": "PROCESSING",
  "progress": 66,
  "total_items": 3,
  "completed_items": 2,
  "failed_items": 0,
  "created_at": "2026-02-09T04:05:29.212Z",
  "started_at": "2026-02-09T04:05:30.000Z",
  "completed_at": null,
  "error": null
}
```

**Job Status Values:**
- `SUBMITTED` - Job accepted, waiting to start
- `PROCESSING` - Job actively running
- `COMPLETED` - All items processed
- `FAILED` - Job failed with error
- `PAUSED` - Job paused by user

#### Error Response

**404 Not Found**
```json
{
  "error": "NOT_FOUND",
  "message": "Job not found: invalid-job-id"
}
```

---

### 16. Get Batch Job Results (Paginated)

**Endpoint:** `GET /api/batch-evaluate/{job_id}/results`  
**Path:** `src/api/batch_routes.py`

#### Request

```bash
curl 'http://localhost:8001/api/batch-evaluate/job-abc-123-def-456/results?skip=0&take=10&filter=success'
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | integer | 0 | Results to skip |
| `take` | integer | 10 | Results to return |
| `filter` | string | "all" | "all", "success", "failed" |
| `sort_by` | string | "created_at" | Sort field |

#### Response (200 OK)

```json
{
  "job_id": "job-abc-123-def-456",
  "results": [
    {
      "item_id": "item_0",
      "text": "Invoice from vendor ABC",
      "matched_category": "invoice_payment_processing.payment_status_query",
      "confidence": 0.87,
      "rule_results": {
        "invoice_payment_processing.payment_status_query": {
          "keyword": { "final_decision": "match", "output": true }
        }
      },
      "final_decision": "match",
      "processing_time_ms": 125
    },
    {
      "item_id": "item_1",
      "text": "PO overcharge by 15%",
      "matched_category": "disputes_chargebacks.vcc_overcharge",
      "confidence": 0.92,
      "rule_results": { /* ... */ },
      "final_decision": "match",
      "processing_time_ms": 98
    }
  ],
  "total": 3,
  "skip": 0,
  "take": 10,
  "has_more": false
}
```

---

### 17. Batch Evaluate (Simple)

**Endpoint:** `POST /api/evaluate`  
**Path:** `src/api/batch_routes.py`

#### Request

```json
{
  "texts": [
    "VCC overcharge",
    "Payment status"
  ]
}
```

#### Response (200 OK)

```json
{
  "results": [
    {
      "text": "VCC overcharge",
      "matched_category": "disputes_chargebacks.vcc_overcharge",
      "confidence": 0.95,
      "final_decision": "match"
    },
    {
      "text": "Payment status",
      "matched_category": "invoice_payment_processing.payment_status_query",
      "confidence": 0.87,
      "final_decision": "match"
    }
  ],
  "job_id": "job-inline-789",
  "total_items": 2,
  "successful_items": 2,
  "failed_items": 0
}
```

---

## Monitoring & Health Endpoints

### 18. Health Check (Basic)

**Endpoint:** `GET /health` (or `/api/v1/health`)  
**Path:** `src/api/routes/monitoring.py` & `main_api.py`

#### Request

```bash
curl http://localhost:8001/health
```

#### Response (200 OK)

```json
{
  "status": "healthy",
  "timestamp": "2026-02-09T04:05:29.212Z",
  "version": "1.0.0"
}
```

---

### 19. Detailed Health Check

**Endpoint:** `GET /health/detailed`  
**Path:** `src/api/routes/monitoring.py`

#### Request

```bash
curl http://localhost:8001/health/detailed
```

#### Response (200 OK)

```json
{
  "status": "healthy",
  "timestamp": "2026-02-09T04:05:29.212Z",
  "version": "1.0.0",
  "dependencies": {
    "api_server": "healthy",
    "rule_engine": "healthy",
    "cosmosdb": "healthy",
    "cache": "healthy"
  },
  "metrics": {
    "uptime_ms": 3600000,
    "requests_total": 1240,
    "requests_per_second": 0.34
  }
}
```

---

### 20. API Server Health (Main API)

**Endpoint:** `GET /health`  
**Path:** `main_api.py`

#### Request

```bash
curl http://localhost:8001/health
```

#### Response (200 OK)

```json
{
  "status": "healthy",
  "app": "AP Intelligent Rule Engine",
  "version": "1.0.0",
  "uptime_seconds": 3600,
  "celery_workers": true,
  "timestamp": "2026-02-09T04:05:29.212Z"
}
```

---

### 21. Metrics

**Endpoint:** `GET /metrics`  
**Path:** `src/api/batch_routes.py`

#### Request

```bash
curl http://localhost:8001/metrics
```

#### Response (200 OK)

```json
{
  "timestamp": "2026-02-09T04:05:29.212Z",
  "uptime_seconds": 3600,
  "api_version": "1.0.0",
  "system_ready": true,
  "request_count": {
    "total": 1240,
    "per_second": 0.34,
    "by_endpoint": {
      "/api/v1/evaluate": 450,
      "/api/v1/evaluate/async": 280,
      "/api/batch-evaluate": 120,
      "/api/v1/criteria": 45
    }
  },
  "success_rate": {
    "percentage": 98.5,
    "successful": 1221,
    "failed": 19
  },
  "latency_ms": {
    "p50": 125,
    "p95": 450,
    "p99": 890
  },
  "evaluation_count": {
    "total": 1850,
    "sync": 1200,
    "async": 650
  }
}
```

---

### 22. API Info

**Endpoint:** `GET /api/info`  
**Path:** `src/api/routes/monitoring.py`

#### Request

```bash
curl http://localhost:8001/api/info
```

#### Response (200 OK)

```json
{
  "app_name": "AP Intelligent Rule Engine",
  "version": "1.0.0",
  "phase": "6B",
  "base_url": "http://localhost:8001",
  "endpoints": {
    "evaluation": 3,
    "criteria_management": 7,
    "async_tasks": 4,
    "batch_processing": 3,
    "monitoring": 5
  },
  "features": {
    "async_evaluation": true,
    "celery_workers": 2,
    "batch_processing": true,
    "websocket_support": true,
    "genai_integration": true,
    "cosmosdb_storage": true
  },
  "documentation": "http://localhost:8001/docs",
  "uptime_seconds": 3600
}
```

---

### 23. Readiness Check

**Endpoint:** `GET /readiness`  
**Path:** `src/api/batch_routes.py`

#### Request

```bash
curl http://localhost:8001/readiness
```

#### Response (200 OK)

```json
{
  "ready": true,
  "reason": "All systems operational"
}
```

**Response (503 Service Unavailable)** - When not ready
```json
{
  "ready": false,
  "reason": "CosmosDB connection failed"
}
```

---

### 24. Liveness Check

**Endpoint:** `GET /liveness`  
**Path:** `src/api/batch_routes.py`

#### Request

```bash
curl http://localhost:8001/liveness
```

#### Response (200 OK)

```json
{
  "alive": true,
  "uptime_ms": 3600000
}
```

---

## Error Codes & Handling

### HTTP Status Codes

| Code | Meaning | Common Causes |
|------|---------|---------------|
| 200 | OK | Successful request |
| 202 | Accepted | Batch job submitted |
| 400 | Bad Request | Missing/invalid parameters |
| 404 | Not Found | Resource doesn't exist |
| 500 | Internal Server Error | Server-side error |
| 503 | Service Unavailable | System not ready |

### Error Response Format

All error responses follow this structure:

```json
{
  "error": "ERROR_CODE",
  "message": "Human-readable error message",
  "timestamp": "2026-02-09T04:05:29.212Z"
}
```

**Common Error Codes:**
- `VALIDATION_ERROR` - Invalid input parameters
- `NOT_FOUND` - Resource not found
- `EVALUATION_ERROR` - Rule evaluation failed
- `INTERNAL_ERROR` - Unexpected server error
- `UNAVAILABLE` - Service temporarily unavailable

---

## API Summary Table

| # | Method | Endpoint | Purpose | Queue |
|---|--------|----------|---------|-------|
| 1 | POST | `/api/v1/evaluate` | Sync evaluation | - |
| 2 | GET | `/api/v1/criteria` | Get all criteria | - |
| 3 | GET | `/api/v1/criteria/{class}` | Get single criteria | - |
| 4 | GET | `/api/v1/criteria/{class}/versions` | List versions | - |
| 5 | GET | `/api/v1/criteria/{class}/versions/{v}` | Get version | - |
| 6 | POST | `/api/v1/criteria/{class}` | Create criteria | - |
| 7 | DELETE | `/api/v1/criteria/{class}` | Delete criteria | - |
| 8 | POST | `/api/v1/criteria/{class}/rename` | Rename criteria | - |
| 9 | POST | `/api/v1/criteria/{class}/versions/{v}/activate` | Activate version | - |
| 10 | POST | `/api/v1/evaluate/async` | Submit async task | `evaluate` |
| 11 | GET | `/api/v1/tasks/{id}` | Get task status | - |
| 12 | GET | `/api/v1/tasks/{id}/result` | Get task result | - |
| 13 | DELETE | `/api/v1/tasks/{id}` | Cancel task | - |
| 14 | WS | `/ws/tasks/{id}` | Real-time updates | - |
| 15 | POST | `/api/batch-evaluate` | Submit batch job | - |
| 16 | GET | `/api/batch-evaluate/{id}` | Get job status | - |
| 17 | GET | `/api/batch-evaluate/{id}/results` | Get results (paginated) | - |
| 18 | POST | `/api/evaluate` | Sync batch eval | - |
| 19 | GET | `/health` | Health check | - |
| 20 | GET | `/health/detailed` | Detailed health | - |
| 21 | GET | `/api/v1/health` | API health | - |
| 22 | GET | `/metrics` | Metrics | - |
| 23 | GET | `/api/info` | API info | - |
| 23 | GET | `/readiness` | Readiness check | - |
| 24 | GET | `/liveness` | Liveness check | - |

---

## Authentication

Currently, the API does **not require authentication**. All endpoints are public.

**Future:** Consider implementing:
- API Key authentication
- JWT bearer tokens
- OAuth 2.0 integration

---

## Rate Limiting

No explicit rate limiting is currently implemented.

**Future:** Consider implementing:
- Per-IP rate limits
- Per-API-key quotas
- Burst allowances

---

## Versioning

Current API version: **v1**

Endpoints are structured as:
- `/api/v1/evaluate`
- `/api/v1/criteria`
- `/api/v1/tasks`

**Future:** Support multiple versions:
- `/api/v2/evaluate`
- `/api/v3/criteria`

---

## Pagination

Batch results support cursor-based pagination via query parameters:

```bash
GET /api/batch-evaluate/{job_id}/results?skip=0&take=20
```

| Parameter | Type | Range | Default |
|-----------|------|-------|---------|
| `skip` | int | 0-∞ | 0 |
| `take` | int | 1-100 | 10 |

---

## Timestamps

All timestamps use **ISO 8601 format** with UTC timezone:

```
2026-02-09T04:05:29.212Z
```

---

## Useful Curl Examples

```bash
# Get all criteria
curl http://localhost:8001/api/v1/criteria | jq .

# Submit async task
TASK_ID=$(curl -X POST http://localhost:8001/api/v1/evaluate/async \
  -H "Content-Type: application/json" \
  -d '{"text": "VCC overcharge"}' | jq -r '.task_id')

# Poll status
curl http://localhost:8001/api/v1/tasks/$TASK_ID | jq .

# Get result
curl http://localhost:8001/api/v1/tasks/$TASK_ID/result | jq .

# Submit batch job
JOB_ID=$(curl -X POST http://localhost:8001/api/batch-evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "texts": ["Email 1", "Email 2", "Email 3"]
  }' | jq -r '.job_id')

# Get batch results
curl 'http://localhost:8001/api/batch-evaluate/'$JOB_ID'/results?skip=0&take=10' | jq .

# Check health
curl http://localhost:8001/health | jq .

# Get metrics
curl http://localhost:8001/metrics | jq .
```

---

## Support & Documentation

### Interactive API Documentation
The Rule Engine provides multiple ways to explore and test the API:

#### 1. **Swagger UI (Interactive)**
- **URL:** http://localhost:3000/docs (via React frontend)
- **Features:**
  - Interactive endpoint exploration
  - Real-time request/response testing
  - Schema visualization
  - Authentication header support
  - Beautiful dark theme integration
  - Access before authentication (but API calls require JWT)

#### 2. **Swagger UI (Backend)**
- **URL:** http://localhost:8001/docs (FastAPI built-in)
- **Features:**
  - Same as above, served directly by FastAPI
  - No theme customization

#### 3. **ReDoc (Alternative Documentation)**
- **URL:** http://localhost:8001/redoc
- **Features:**
  - Clean, readable API documentation
  - Search functionality
  - Good for API reference

#### 4. **OpenAPI JSON Schema**
- **URL:** http://localhost:8001/api/openapi.json
- **Features:**
  - Raw OpenAPI 3.0 specification
  - All paths prefixed with `/api/v1/`
  - Includes all endpoints, parameters, responses, authentication
  - Used by frontend SwaggerUI to render documentation
  - Can be imported into other API tools (Postman, Insomnia, etc.)

---

### Accessing API Documentation from the Application

1. **Before Login:**
   - Click "API Docs" button on the login page
   - Navigates to `/docs` with SwaggerUI
   - View all endpoints and their specifications
   - Cannot execute API calls (need JWT authentication)

2. **After Login:**
   - Click the API Docs icon in the left activity bar (Documents icon)
   - Navigates to `/docs` route within the authenticated app
   - Still shows the same documentation
   - Can copy JWT token and test endpoints that require authentication

---

### Testing API Endpoints in Swagger UI

1. **View Endpoint Details:**
   - Click on any endpoint (e.g., "POST /api/v1/evaluate")
   - See request parameters, body schema, response examples
   - View error codes and status codes

2. **Try Endpoint:**
   - Expand endpoint details
   - Click "Try it out" button
   - Fill in parameters/request body
   - Click "Execute" to make the API call
   - See response status, headers, and body

3. **Add Authentication:**
   - For endpoints that require authentication:
   - Get JWT token from `/api/v1/auth/token` endpoint first
   - Copy the access token
   - Find the "Authorize" button (padlock icon) in Swagger UI
   - Paste token in Authorization header format: `Bearer <token>`
   - Execute protected endpoints with authentication

---

### OpenAPI Specification Details

The `/api/openapi.json` endpoint serves a complete OpenAPI 3.0 specification with:

```json
{
  "openapi": "3.0.0",
  "info": {
    "title": "AP Intelligent Rule Engine API",
    "version": "1.0.0",
    "description": "API for evaluating AP classification rules..."
  },
  "servers": [
    {"url": "/api/v1", "description": "API v1 (with /api/v1 prefix)"},
    {"url": "/", "description": "Root server"}
  ],
  "paths": {
    "/api/v1/auth/token": {...},
    "/api/v1/evaluate": {...},
    "/api/v1/evaluate/async": {...},
    "/api/v1/tasks/{task_id}": {...},
    "/api/v1/criteria": {...},
    ...
  }
}
```

**Key Points:**
- All paths include `/api/v1/` prefix
- Served at `/api/openapi.json` (not `/openapi.json`)
- Dynamically generated from FastAPI routes
- Includes request/response schemas
- Authentication requirements specified
- Error codes documented

---

- **Source Code:** `src/api/routes/` and `main_api.py`
- **Frontend Documentation:** `rule-builder/src/pages/ApiDocsPage.tsx`
- **Session Documentation:** See plan.md and implementation summaries

---

**Last Updated:** 2026-02-13  
**Status:** Production Ready ✅
**API Version:** 1.0.0  
**Documentation Version:** 2.0 (with interactive docs integration)
