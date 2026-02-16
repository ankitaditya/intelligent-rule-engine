# Rule Engine (Criteria Matching Engine) – Architecture Overview

## Objective
The **Rule Engine** automates case classification and assignment in **Accounts Payable (AP)** workflows using predefined criteria and integrated data sources.

---

## Components

### 1. File Blob Store
Stores raw input files and source documents required for case creation and validation.

### 2. Databricks Catalogue
Central data repository containing structured case data and metadata for processing and reporting.

### 3. Databricks
Performs case assignment, data extraction, and rule execution. It integrates with both the Catalogue and the Criteria Store to apply logic dynamically.

### 4. Criteria Store
Holds predefined business rules, matching criteria, and decision parameters used by the Rule Engine.

### 5. Rule Engine
Evaluates each case against the Criteria Store to determine classifications and appropriate handling.  
Cases not matching any criteria are flagged as **“None Cases.”**

### 6. Human in Loop
Handles **“None Cases”** where automated rules fail to classify correctly.  
Provides manual validation and continuous feedback to enhance future rules.

---

## Process Flow

1. Data is ingested from the **File Blob Store** into the **Databricks Catalogue**.  
2. **Databricks** extracts relevant fields and initiates case assignment.  
3. Extracted data is evaluated by the **Rule Engine** using logic from the **Criteria Store**.  
4. Classified results are updated back in the **Databricks Catalogue**.  
5. Any unclassified (“None”) cases are routed to the **Human in Loop** for manual review.

---

## Criteria Configuration Example

```json
{
  "disputes_chargebacks.vcc_overcharge": {
    "rule": {
      "op": "AND",
      "left": {
        "op": "OR",
        "left": {"keyword": "vcc"},
        "right": {"regex": "virtual.?card"}
      },
      "right": {
        "op": "OR",
        "left": {"keyword": "overcharge"},
        "right": {"regex": "over.?charge"}
      }
    }
  },
  "accruals_accounting.no_accrual": {
    "rule": {
      "op": "OR",
      "left": {"keyword": "no accrual"},
      "right": {
        "op": "AND",
        "left": {"keyword": "accrual"},
        "right": {"keyword": "not available"}
      }
    }
  }
}
```


## Preliminary Flow Diagram

```mermaid
flowchart TD
    A[Input Text] --> B[Preprocessing]
    B --> C[Rule Engine]
    C --> D{Node Type?}
    D -->|Keyword / Regex| E[Match in Text]
    D -->|Semantic| F[Call LLM Kernel]
    E --> G[Combine Results]
    F --> G
    G --> H[Issue Type Match]
```

## Module Diagram
```mermaid
flowchart TD
    A[RuleEngine] <--> B[Rule]
    A --> C[SemanticKernelAPI]
    
    subgraph A_Details [RuleEngine Details]
        A1[- rules]
        A2[- semantic_kernel]
        A3[+ classify]
        A4[+ evaluate_rule]
    end

    subgraph B_Details [Rule Details]
        B1[- op]
        B2[- left / right / child]
        B3[- keyword / regex / sem]
    end

    subgraph C_Details [SemanticKernelAPI Details]
        C1[+ semantic_match]
    end

    A --> A_Details
    B --> B_Details
    C --> C_Details
```

## Scalability & Semantic Kernel Integration

- The RuleEngine manages rule evaluation and delegates semantic matching to the SemanticKernelAPI.
- Each rule node can specify keyword, regex, or semantic (LLM-based) match types.
- SemanticKernelAPI can scale independently as a microservice or via asynchronous calls.
- The system supports distributed execution and dynamic rule updates.


## Quick Start

### Installation
```bash
pip install -e .
```

### Running the Application

#### Option 1: Using CLI Commands (Recommended)
```bash
# Terminal 1: Start FastAPI server
fctg-api --host 0.0.0.0 --port 8001 --reload

# Terminal 2: Start Celery worker
fctg-worker --concurrency 4 --pool prefork

# Terminal 3: Start Flower monitoring (optional)
fctg-flower --port 5555
```

#### Option 2: Docker Compose
```bash
docker-compose up
```

#### Option 3: Direct Python
```bash
python main_api.py --host 0.0.0.0 --port 8001
```

### API Documentation
Once running, visit: **http://localhost:8001/docs** (Swagger UI)

---

## API Usage Examples

### 1. Synchronous Evaluation (Immediate Response)
```bash
curl -X POST http://localhost:8001/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "The virtual card was overcharged by $150 compared to the quoted amount."
  }'
```

**Response:**
```json
{
  "matched_category": "virtual_card_overcharge",
  "rule_results": {...},
  "final_decision": "match"
}
```

### 2. Asynchronous Evaluation (High Load)
```bash
curl -X POST http://localhost:8001/api/v1/evaluate/async \
  -H "Content-Type: application/json" \
  -d '{
    "text": "The virtual card was overcharged by $150 compared to the quoted amount.",
    "criteria_id": "fctg-5-issue-type-version1"
  }'
```

**Response:**
```json
{
  "task_id": "abc-123-def-456",
  "status": "submitted",
  "message": "Task submitted to evaluation queue",
  "result_url": "/api/v1/tasks/abc-123-def-456/result",
  "status_url": "/api/v1/tasks/abc-123-def-456",
  "websocket_url": "ws://localhost:8001/ws/tasks/abc-123-def-456"
}
```

### 3. Check Task Status
```bash
curl http://localhost:8001/api/v1/tasks/abc-123-def-456
```

**Response:**
```json
{
  "task_id": "abc-123-def-456",
  "state": "SUCCESS",
  "progress": 100,
  "result": {
    "matched_category": "virtual_card_overcharge",
    "confidence": 0.95,
    "evaluation_time_ms": 234
  }
}
```

### 4. Get Task Result
```bash
curl http://localhost:8001/api/v1/tasks/abc-123-def-456/result
```

### 5. Cancel Task
```bash
curl -X DELETE http://localhost:8001/api/v1/tasks/abc-123-def-456
```

### 6. Real-Time Updates via WebSocket
```javascript
// JavaScript example
const taskId = 'abc-123-def-456';
const ws = new WebSocket(`ws://localhost:8001/ws/tasks/${taskId}`);

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Task update:', message);
  
  if (message.event === 'completed') {
    console.log('Result:', message.result);
    ws.close();
  }
};

ws.onerror = (error) => {
  console.error('WebSocket error:', error);
};
```

### 7. Health Check
```bash
curl http://localhost:8001/health
```

**Response:**
```json
{
  "status": "healthy",
  "app": "AP Intelligent Rule Engine",
  "version": "1.0.0",
  "uptime_seconds": 3600,
  "celery_workers": true,
  "timestamp": "2026-02-08T15:57:10.407Z"
}
```

---

## CLI Commands

### API Server
```bash
fctg-api --host 0.0.0.0 --port 8001 --reload --workers 4
```

**Options:**
- `--host`: Bind address (default: 0.0.0.0)
- `--port`: Port number (default: 8001)
- `--reload`: Auto-reload on code changes (dev only)
- `--workers`: Number of worker processes (default: 1)

### Celery Worker
```bash
fctg-worker --concurrency 4 --pool prefork --loglevel info
```

**Options:**
- `--concurrency`: Number of concurrent tasks (default: 4)
- `--pool`: Pool type: prefork, solo, threads (default: prefork)
- `--queues`: Comma-separated list of queues to consume
- `--loglevel`: Log level: debug, info, warning, error

### Flower Monitoring
```bash
fctg-flower --port 5555 --broker redis://localhost:6379/0
```

**Access at:** http://localhost:5555

### Cleanup Old Jobs
```bash
fctg-clean --days 7 --dry-run
```

**Options:**
- `--days`: Delete jobs older than N days (default: 7)
- `--dry-run`: Show what would be deleted without deleting

---

## Architecture

### Components

```
┌──────────────────────────────────────────────────────────┐
│                    FastAPI Server                        │
│  (main_api.py - Single Entry Point)                     │
├──────────────────────────────────────────────────────────┤
│  Endpoints:                                             │
│  • POST /api/v1/evaluate (sync)                        │
│  • POST /api/v1/evaluate/async (async)                 │
│  • GET /api/v1/tasks/{id} (status)                     │
│  • GET /api/v1/tasks/{id}/result (result)              │
│  • DELETE /api/v1/tasks/{id} (cancel)                  │
│  • WS /ws/tasks/{id} (real-time)                       │
│  • GET /health (health check)                          │
└──────────────────────────────────────────────────────────┘
                            │
                            │ Enqueues
                            ▼
┌──────────────────────────────────────────────────────────┐
│            Redis Message Broker (Celery)                 │
│  • evaluate queue (priority: 10)                        │
│  • batch queue (priority: 5)                            │
│  • stream queue (priority: 3)                           │
│  • cleanup queue (priority: 1)                          │
│  • benchmark queue (priority: 2)                        │
└──────────────────────────────────────────────────────────┘
                            │
                ┌───────────┼───────────┐
                │           │           │
                ▼           ▼           ▼
        ┌────────────┐ ┌────────────┐ ┌─────────────┐
        │  Worker 1  │ │  Worker 2  │ │ ... More    │
        │ (Celery)   │ │ (Celery)   │ │ Workers     │
        └────────────┘ └────────────┘ └─────────────┘
                │           │           │
                └───────────┼───────────┘
                            │
                            ▼
        ┌────────────────────────────────┐
        │   Rule Engine Evaluation       │
        │  (src/rule_engine/engine.py)  │
        │                                │
        │  • Keyword matching            │
        │  • Regex patterns              │
        │  • GenAI/LLM semantic match    │
        │  • Decision tree traversal     │
        └────────────────────────────────┘
                            │
                            ▼
        ┌────────────────────────────────┐
        │      Result Backend            │
        │   (Redis or CosmosDB)          │
        └────────────────────────────────┘
```

### Data Flow: Async Task

```
1. Client submits → POST /api/v1/evaluate/async
   {
     "text": "email content",
     "criteria_id": "fctg-5-issue-type-version1"
   }

2. FastAPI enqueues task → Celery task queue
   Task: evaluate_single(text, criteria_id)

3. Celery worker picks up task
   • Initializes Rule Engine
   • Evaluates text against criteria
   • Stores result in backend (Redis)
   • Logs execution with request tracking

4. Client polls or uses WebSocket for updates
   GET /api/v1/tasks/{task_id}
   WS /ws/tasks/{task_id}

5. Result ready → Client retrieves
   GET /api/v1/tasks/{task_id}/result
```

---

## Environment Configuration

### Setup Environment Variables
```bash
cp .env.example .env
```

### Key Configuration

```env
# API
APP_NAME="AP Intelligent Rule Engine"
DEBUG=false
HOST=0.0.0.0
PORT=8001

# Celery & Redis
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
CELERY_WORKER_CONCURRENCY=4

# Azure OpenAI (for GenAI rules)
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_API_BASE=https://your-resource.openai.azure.com/

# CosmosDB
COSMOS_ENDPOINT=https://your-cosmos-db.documents.azure.com:443/
COSMOS_KEY=your-key
```

---

## Performance Tuning

### Celery Worker Optimization
```bash
# High throughput (many small tasks)
fctg-worker --pool prefork --concurrency 8 --max-tasks-per-child 1000

# Memory efficiency (long-running tasks)
fctg-worker --pool solo --concurrency 1

# I/O bound tasks (network, database)
fctg-worker --pool threads --concurrency 10
```

### FastAPI Server Optimization
```bash
# Production (multiple workers)
fctg-api --workers 4 --host 0.0.0.0 --port 8001

# Development (single worker with reload)
fctg-api --reload --workers 1

# High concurrency with uvicorn directly
uvicorn main_api:app --workers 8 --loop uvloop
```

---

## Task Execution Timeouts

```python
# Single Evaluation
Time limit: 5 minutes (hard)
Soft limit: 4:10 minutes

# Batch Evaluation
Time limit: 30 minutes (hard)
Soft limit: 28:20 minutes

# Rate Limiting
100 tasks per minute per worker
```

Adjust in: `src/celery/celery_config.py`

---

## Monitoring

### Flower UI
```bash
fctg-flower --port 5555
```

Visit: **http://localhost:5555**

**Features:**
- Real-time task execution graph
- Worker status and metrics
- Task history and details
- Task result inspection

### Prometheus Metrics
The application exports Prometheus metrics at: `/metrics`

### Logs
```bash
# Follow logs from all components
docker-compose logs -f fastapi celery-worker-1 celery-worker-2

# Filter by service
docker-compose logs -f celery-worker-1
```

---

## Objective
The **Rule Engine** automates case classification and assignment in **Accounts Payable (AP)** workflows using predefined criteria and integrated data sources.

---

## Components

### 1. File Blob Store
Stores raw input files and source documents required for case creation and validation.

### 2. Databricks Catalogue
Central data repository containing structured case data and metadata for processing and reporting.

### 3. Databricks
Performs case assignment, data extraction, and rule execution. It integrates with both the Catalogue and the Criteria Store to apply logic dynamically.

### 4. Criteria Store
Holds predefined business rules, matching criteria, and decision parameters used by the Rule Engine.

### 5. Rule Engine
Evaluates each case against the Criteria Store to determine classifications and appropriate handling.  
Cases not matching any criteria are flagged as **“None Cases.”**

### 6. Human in Loop
Handles **“None Cases”** where automated rules fail to classify correctly.  
Provides manual validation and continuous feedback to enhance future rules.

---

## Process Flow

1. Data is ingested from the **File Blob Store** into the **Databricks Catalogue**.  
2. **Databricks** extracts relevant fields and initiates case assignment.  
3. Extracted data is evaluated by the **Rule Engine** using logic from the **Criteria Store**.  
4. Classified results are updated back in the **Databricks Catalogue**.  
5. Any unclassified (“None”) cases are routed to the **Human in Loop** for manual review.

---

## Criteria Configuration Example

```json
{
  "class1": {
    "rule": {
      "op": "AND",
      "left": {
        "op": "OR",
        "left": {"keyword": "vcc"},
        "right": {"regex": "virtual.?card"}
      },
      "right": {
        "op": "OR",
        "left": {"keyword": "overcharge"},
        "right": {"regex": "over.?charge"}
      }
    }
  },
  "class2": {
    "rule": {
      "op": "OR",
      "left": {"keyword": "no accrual"},
      "right": {
        "op": "AND",
        "left": {"keyword": "accrual"},
        "right": {"keyword": "not available"}
      }
    }
  }
}
```


## Preliminary Flow Diagram

```mermaid
flowchart TD
    A[Input Text] --> B[Preprocessing]
    B --> C[Rule Engine]
    C --> D{Node Type?}
    D -->|Keyword / Regex| E[Match in Text]
    D -->|Semantic| F[Call LLM Kernel]
    E --> G[Combine Results]
    F --> G
    G --> H[Issue Type Match]
```

## Module Diagram
```mermaid
flowchart TD
    A[RuleEngine] <--> B[Rule]
    A --> C[SemanticKernelAPI]
    
    subgraph A_Details [RuleEngine Details]
        A1[- rules]
        A2[- semantic_kernel]
        A3[+ classify]
        A4[+ evaluate_rule]
    end

    subgraph B_Details [Rule Details]
        B1[- op]
        B2[- left / right / child]
        B3[- keyword / regex / sem]
    end

    subgraph C_Details [SemanticKernelAPI Details]
        C1[+ semantic_match]
    end

    A --> A_Details
    B --> B_Details
    C --> C_Details
```

## Scalability & Semantic Kernel Integration

- The RuleEngine manages rule evaluation and delegates semantic matching to the SemanticKernelAPI.
- Each rule node can specify keyword, regex, or semantic (LLM-based) match types.
- SemanticKernelAPI can scale independently as a microservice or via asynchronous calls.
- The system supports distributed execution and dynamic rule updates.

---

## Criteria Management Endpoints

### 8. Get All Criteria (NEW)
```bash
curl http://localhost:8001/api/v1/criteria
```

**Response:**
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
      "created_at": "2026-02-08T15:47:29.071Z",
      "rule": { /* complete rule tree */ }
    },
    {
      "class_name": "invoice_payment_processing.payment_status_query",
      "version_id": "v1",
      "active": true,
      "created_at": "2026-02-08T15:47:29.071Z",
      "rule": { /* complete rule tree */ }
    }
    // ... more criteria classes
  ],
  "timestamp": "2026-02-08T15:47:29.071Z"
}
```

**Use Cases:**
- Bulk export all criteria rules
- Load rules for UI dashboards
- Audit and validation
- System migration
- Rule analysis

### 9. Get Single Criteria Class
```bash
curl http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge
```

### 10. List Criteria Versions
```bash
curl http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/versions
```

### 11. Create/Update Criteria
```bash
curl -X POST http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge \
  -H "Content-Type: application/json" \
  -d '{
    "rule": { /* rule tree */ },
    "description": "Updated VCC overcharge rules",
    "created_by": "api_user"
  }'
```

### 12. Activate Criteria Version
```bash
curl -X POST http://localhost:8001/api/v1/criteria/disputes_chargebacks.vcc_overcharge/versions/v2/activate
```

---

## API Authentication (JWT)

### Overview

The API uses JWT (JSON Web Token) authentication for all write operations (POST, PUT, DELETE). Users must first authenticate with Entra ID (Azure), then exchange the Entra ID token for a JWT token pair.

### Authentication Flow

1. **User logs in** with Entra ID on the frontend
2. **Frontend exchanges** Entra ID token for JWT via `POST /api/v1/auth/token`
3. **JWT tokens stored** in browser localStorage
4. **All API requests** include JWT in `Authorization: Bearer {token}` header
5. **Tokens auto-refresh** when access token expires

### Getting JWT Tokens

#### 1. Exchange Entra ID Token for JWT

```bash
curl -X POST http://localhost:8001/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{
    "entra_id_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }'
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "expires_in": 900
}
```

#### 2. Refresh Access Token

```bash
curl -X POST http://localhost:8001/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }'
```

### Using JWT in API Requests

All protected endpoints (POST, PUT, DELETE) require the access token:

```bash
curl -X POST http://localhost:8001/api/v1/evaluate \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Virtual card overcharge"
  }'
```

### Protected Endpoints

Require `Authorization: Bearer {access_token}`:
- `POST /api/v1/evaluate` - Evaluate text
- `POST /api/v1/evaluate/async` - Async evaluation
- `DELETE /api/v1/tasks/{task_id}` - Cancel task
- `POST/PUT/DELETE /api/v1/criteria/*` - Manage criteria

### Public Endpoints

No authentication required:
- `GET /api/v1/criteria/*` - View criteria
- `GET /api/v1/tasks/*` - Get task info
- `GET /health` - Health check
- `WebSocket /ws/tasks/{task_id}` - Real-time updates

### Configuration

Set these environment variables in `.env`:

```env
JWT_SECRET_KEY=your-secret-key-min-32-chars
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
```

### Frontend Integration

The React frontend automatically:
1. Exchanges Entra ID token after login
2. Stores JWT tokens in localStorage
3. Includes JWT in all API requests
4. Refreshes tokens automatically on 401

See `rule-builder/src/api/authClient.ts` and `rule-builder/src/hooks/useAuth.ts` for implementation details.

