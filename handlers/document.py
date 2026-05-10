from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException
from core.models import Document
from core.schemas import DocumentCreate, DocumentUpdate


def create(db: Session, payload: DocumentCreate) -> Document:
    doc = Document(title=payload.title, content=payload.content, version=1)
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def fetch(db: Session, doc_id: int) -> Document:
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def update(db: Session, doc_id: int, payload: DocumentUpdate) -> Document:
    doc = (
        db.execute(
            select(Document)
            .where(Document.id == doc_id)
            .with_for_update()
        )
        .scalars()
        .first()
    )

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.version != payload.version:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Version conflict. Fetch latest and retry.",
                "server_version": doc.version,
                "client_version": payload.version,
            },
        )

    doc.content = payload.content
    doc.version += 1
    db.commit()
    db.refresh(doc)
    return doc
