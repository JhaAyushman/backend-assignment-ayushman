from fastapi import FastAPI, Header, HTTPException, Request, Depends, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, or_
from sqlalchemy.exc import IntegrityError
import hmac
import hashlib
import datetime
from typing import Optional

from .config import settings
from .storage import init_db, get_db
from .models import MessageDB, WebhookPayload
from .logging_utils import LogMiddleware
import prometheus_client

app = FastAPI()

# 1. Prometheus Metrics Setup [cite: 132-141]
HTTP_REQUESTS = prometheus_client.Counter(
    'http_requests_total', 'Total HTTP requests', ['path', 'status']
)
WEBHOOK_REQUESTS = prometheus_client.Counter(
    'webhook_requests_total', 'Webhook outcomes', ['result']
)

# Initialize DB on startup
@app.on_event("startup")
def on_startup():
    init_db()

app.add_middleware(LogMiddleware)

# --- UTILS ---
def verify_signature(secret: str, body: bytes, signature: str) -> bool:
    if not signature:
        return False
    try:
        # Compute HMAC-SHA256 [cite: 35]
        expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)
    except Exception:
        return False

# --- ENDPOINTS ---

@app.post("/webhook")
async def webhook_ingest(
    request: Request,
    x_signature: str = Header(None, alias="X-Signature"),
    db: Session = Depends(get_db)
):
    # 1. Read Raw Body for HMAC
    body_bytes = await request.body()
    
    # 2. Validate Signature [cite: 40]
    if not verify_signature(settings.WEBHOOK_SECRET, body_bytes, x_signature):
        WEBHOOK_REQUESTS.labels(result="invalid_signature").inc()
        # Log outcome
        request.state.log_extras = {"result": "invalid_signature"}
        return JSONResponse(status_code=401, content={"detail": "invalid signature"})

    # 3. Parse JSON
    try:
        json_data = await request.json()
        payload = WebhookPayload(**json_data)
    except Exception as e:
        WEBHOOK_REQUESTS.labels(result="validation_error").inc()
        request.state.log_extras = {"result": "validation_error"}
        return JSONResponse(status_code=422, content={"detail": "Invalid payload"})

    request.state.log_extras = {"message_id": payload.message_id, "dup": False}

    # 4. Persistence & Idempotency [cite: 50-58]
    new_msg = MessageDB(
        message_id=payload.message_id,
        from_msisdn=payload.from_,
        to_msisdn=payload.to,
        ts=payload.ts,
        text=payload.text,
        created_at=datetime.datetime.utcnow().isoformat() + "Z"
    )

    try:
        db.add(new_msg)
        db.commit()
        WEBHOOK_REQUESTS.labels(result="created").inc()
        request.state.log_extras["result"] = "created"
    except IntegrityError:
        db.rollback()
        # Idempotent success
        WEBHOOK_REQUESTS.labels(result="duplicate").inc()
        request.state.log_extras["dup"] = True
        request.state.log_extras["result"] = "duplicate"
    
    return {"status": "ok"} # [cite: 64]

@app.get("/messages")
def list_messages(
    limit: int = 50, # [cite: 69]
    offset: int = 0,
    from_: Optional[str] = None, # [cite: 74]
    since: Optional[str] = None, # [cite: 77]
    q: Optional[str] = None, # [cite: 80]
    db: Session = Depends(get_db)
):
    query = db.query(MessageDB)

    # Filters
    if from_:
        query = query.filter(MessageDB.from_msisdn == from_)
    if since:
        query = query.filter(MessageDB.ts >= since)
    if q:
        query = query.filter(MessageDB.text.ilike(f"%{q}%"))

    # Total count (before pagination) [cite: 103]
    total = query.count()

    # Ordering 
    query = query.order_by(MessageDB.ts.asc(), MessageDB.message_id.asc())

    # Pagination
    results = query.offset(offset).limit(limit).all()

    # Serialize response manually to match exact spec
    data_list = []
    for m in results:
        data_list.append({
            "message_id": m.message_id,
            "from": m.from_msisdn,
            "to": m.to_msisdn,
            "ts": m.ts,
            "text": m.text
        })

    return {
        "data": data_list,
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    # 1. Total Messages
    total = db.query(MessageDB).count()

    # 2. Senders Count (Unique)
    senders_count = db.query(MessageDB.from_msisdn).distinct().count()

    # 3. Top Senders [cite: 111-115]
    top_senders = (
        db.query(MessageDB.from_msisdn, func.count(MessageDB.message_id).label('count'))
        .group_by(MessageDB.from_msisdn)
        .order_by(desc('count'))
        .limit(10)
        .all()
    )
    
    # 4. Time Range [cite: 116]
    min_ts = db.query(func.min(MessageDB.ts)).scalar()
    max_ts = db.query(func.max(MessageDB.ts)).scalar()

    return {
        "total_messages": total,
        "senders_count": senders_count,
        "messages_per_sender": [{"from": r[0], "count": r[1]} for r in top_senders],
        "first_message_ts": min_ts,
        "last_message_ts": max_ts
    }

@app.get("/health/live")
def liveness():
    return {"status": "ok"}

@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    # Check 1: WEBHOOK_SECRET is set [cite: 127]
    if not settings.WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Secret missing")
    
    # Check 2: DB Reachable [cite: 126]
    try:
        db.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503, detail="DB unavailable")
    
    return {"status": "ready"}

@app.get("/metrics")
def metrics():
    # Expose Prometheus metrics [cite: 131]
    return PlainTextResponse(prometheus_client.generate_latest())