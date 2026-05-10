from sqlalchemy.orm import Session
from fastapi import HTTPException
from core.models import User, WebhookEvent
from core.schemas import WebhookIn


def process(db: Session, payload: WebhookIn) -> dict:
    already_done = (
        db.query(WebhookEvent)
        .filter(WebhookEvent.idempotency_key == payload.idempotency_key)
        .first()
    )

    if already_done:
        return {
            "status": "already_processed",
            "idempotency_key": payload.idempotency_key,
        }

    user = db.query(User).filter(User.clerk_id == payload.clerk_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.event_type == "subscription.cancelled":
        user.is_premium = False
    elif payload.event_type == "subscription.activated":
        user.is_premium = True

    db.add(WebhookEvent(idempotency_key=payload.idempotency_key))
    db.commit()

    return {
        "status": "processed",
        "event_type": payload.event_type,
        "clerk_id": payload.clerk_id,
        "is_premium": user.is_premium,
    }
