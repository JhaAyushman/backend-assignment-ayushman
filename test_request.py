import requests
import hmac
import hashlib
import json

# Configuration must match your .env / docker-compose env vars
SECRET = "testsecret" 
URL = "http://localhost:8000/webhook"

# 1. Define a valid payload
payload = {
    "message_id": "msg_test_002",
    "from": "+919876543280",
    "to": "+14155550100",
    "ts": "2025-01-15T10:00:00Z",
    "text": "Hello from Ayushman Jha!"
}

def send_webhook(current_payload, signature_header):
    body_bytes = json.dumps(current_payload).encode('utf-8')
    headers = {"Content-Type": "application/json", "X-Signature": signature_header}
    return requests.post(URL, data=body_bytes, headers=headers)

# --- TEST 1: Valid Request ---
print("--- Test 1: Valid Insert ---")
body_bytes = json.dumps(payload).encode('utf-8')
valid_sig = hmac.new(SECRET.encode(), body_bytes, hashlib.sha256).hexdigest()

response = send_webhook(payload, valid_sig)
print(f"Status: {response.status_code} (Expected: 200)")
print(f"Body:   {response.text}")

# --- TEST 2: Idempotency (Duplicate) ---
print("\n--- Test 2: Duplicate Request ---")
response = send_webhook(payload, valid_sig)
print(f"Status: {response.status_code} (Expected: 200)")
print(f"Body:   {response.text}") 
print("Check your Docker terminal logs; you should see 'result': 'duplicate' in the JSON log.")

# --- TEST 3: Invalid Signature ---
print("\n--- Test 3: Hack Attempt (Invalid Sig) ---")
fake_sig = "abcdef123456"
response = send_webhook(payload, fake_sig)
print(f"Status: {response.status_code} (Expected: 401)")
print(f"Body:   {response.text}")