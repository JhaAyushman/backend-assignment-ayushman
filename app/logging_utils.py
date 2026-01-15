import logging
import json
import time
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import uuid

class JSONLogFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
        }
        # Merge extra fields if present
        if hasattr(record, "json_extras"):
            log_record.update(record.json_extras)
        return json.dumps(log_record)

def setup_logger(level_str: str):
    logger = logging.getLogger("api")
    handler = logging.StreamHandler()
    formatter = JSONLogFormatter()
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(level_str.upper())
    return logger

logger = setup_logger("INFO")

class LogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        # Pass request_id to endpoint context if needed
        request.state.request_id = request_id
        
        response = await call_next(request)
        
        process_time = (time.time() - start_time) * 1000
        
        log_payload = {
            "ts": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "level": "INFO",
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "latency_ms": round(process_time, 2)
        }

        # Check for extras set by the route (like message_id or dup result)
        if hasattr(request.state, "log_extras"):
            log_payload.update(request.state.log_extras)

        # We print directly to stdout to avoid double formatting issues with standard logging in simple setup
        print(json.dumps(log_payload)) 
        
        return response