from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class DocumentCreate(BaseModel):
    title: str
    content: str = ""


class DocumentUpdate(BaseModel):
    content: str
    version: int


class DocumentOut(BaseModel):
    id: int
    title: str
    content: str
    version: int
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class WebhookIn(BaseModel):
    event_type: str
    clerk_id: str
    idempotency_key: str


class LLMIn(BaseModel):
    prompt: str


class LLMOut(BaseModel):
    answer: str
    source: str
    circuit_state: str
