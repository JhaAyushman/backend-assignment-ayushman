from sqlalchemy import Column, String, Text
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, Field, field_validator
import re

Base = declarative_base()

# SQLAlchemy DB Model
class MessageDB(Base):
    __tablename__ = "messages"
    message_id = Column(String, primary_key=True)
    from_msisdn = Column(String, nullable=False)
    to_msisdn = Column(String, nullable=False)
    ts = Column(String, nullable=False) # ISO-8601 UTC
    text = Column(Text, nullable=True)
    created_at = Column(String, nullable=False) # Server ingestion time

# Pydantic Models for Validation
class WebhookPayload(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: str = Field(..., alias="from")
    to: str
    ts: str
    text: str | None = Field(None, max_length=4096)

    @field_validator('from_', 'to')
    def validate_e164(cls, v):
        # E.164-like: starts with +, then digits
        # FIXED: Added the missing quote " after the letter r
        if not re.match(r"^\+\d+$", v):
            raise ValueError('Must be E.164 format (e.g. +12345)')
        return v