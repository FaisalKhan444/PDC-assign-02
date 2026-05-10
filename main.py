from fastapi import FastAPI, Depends
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from sqlalchemy.orm import Session

from core.config import settings
from core.database import Base, engine, get_db
from core.schemas import DocumentCreate, DocumentUpdate, DocumentOut, WebhookIn, LLMIn, LLMOut
from core.circuit_breaker import breaker
from handlers import document, webhook, llm

Base.metadata.create_all(bind=engine)

app = FastAPI(title="StudySync", version="1.0.0")


class StudentIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Student-ID"] = settings.STUDENT_ID
        return response


app.add_middleware(StudentIDMiddleware)


@app.get("/health")
def health():
    return {"status": "ok", "student": settings.STUDENT_ID}


@app.post("/documents", response_model=DocumentOut, status_code=201)
def create_document(payload: DocumentCreate, db: Session = Depends(get_db)):
    return document.create(db, payload)


@app.get("/documents/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    return document.fetch(db, doc_id)


@app.put("/documents/{doc_id}", response_model=DocumentOut)
def update_document(doc_id: int, payload: DocumentUpdate, db: Session = Depends(get_db)):
    return document.update(db, doc_id, payload)


@app.post("/webhooks/clerk")
def clerk_webhook(payload: WebhookIn, db: Session = Depends(get_db)):
    return webhook.process(db, payload)


@app.post("/llm/ask", response_model=LLMOut)
async def ask_llm(payload: LLMIn):
    return await llm.ask(payload.prompt)


@app.get("/llm/status")
def llm_status():
    return breaker.status()
