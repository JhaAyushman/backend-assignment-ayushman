# Backend Assignment - Ayushman Jha

A containerized FastAPI service for ingesting "WhatsApp-like" messages with HMAC security, idempotency, and observability.

## How to Run

### Prerequisites
* Docker & Docker Compose
* Make (optional, for convenience)

### Quick Start
1. **Start the stack:**
   ```bash
   make up
   # OR
   docker compose up -d --build

The API will be available at http://localhost:8000.

Check Health:
Bash

curl http://localhost:8000/health/live
Stop the stack:

Bash

make down
Testing:------------------
The /webhook endpoint enforces HMAC security. You cannot test it directly via the browser (Swagger UI) without generating a valid signature first.

Run the Automated Test Script: I have included a Python script test_request.py to automate the signature generation and verify scenarios.

Bash

# 1. Install requests (if not already installed)
pip install requests

# 2. Run the test
python test_request.py
This script verifies:

->Valid Ingestion (200 OK, created)

->Idempotency/Duplicates (200 OK, duplicate)

->Invalid Signatures (401 Unauthorized)

Manual Testing (Swagger UI): Visit http://localhost:8000/docs to test read-only endpoints like GET /messages or GET /stats.

-------------------------
Structured JSON logging is enabled for all requests.

Logs include request_id, latency_ms, and status.

Webhook logs specifically include message_id, dup (boolean), and result (e.g., created, duplicate, invalid_signature).

Metrics
Prometheus-style metrics are exposed at /metrics.

http_requests_total: Counter for total HTTP requests (labels: path, status).

webhook_requests_total: Counter for webhook outcomes (labels: result).

*****Setup Used
IDE: VS Code

AI Assistants: Used Gemini to assist with project scaffolding, debugging Docker configuration details, and verifying the HMAC implementation logic.