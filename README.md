# Muhammad Faisal — BSAI23028

## StudySync — PDC Assignment 2: Building Resilient Distributed Systems

A FastAPI backend implementing three distributed systems patterns:
- **Optimistic Locking** — prevents lost updates on concurrent document edits
- **Idempotent Webhooks** — ensures Clerk subscription events are never dropped or duplicated
- **Circuit Breaker** — protects the app from LLM API failures with instant fallback

---

## Project Structure

```
PDC-Sp24-BSAI23028-Faisal/
├── main.py                  # FastAPI app + middleware + all routes
├── core/
│   ├── config.py            # Settings from .env
│   ├── database.py          # SQLAlchemy engine + session
│   ├── models.py            # ORM models (Document, User, WebhookEvent)
│   ├── schemas.py           # Pydantic request/response schemas
│   └── circuit_breaker.py   # Circuit breaker state machine
├── handlers/
│   ├── document.py          # Optimistic locking logic
│   ├── webhook.py           # Idempotency key deduplication
│   └── llm.py               # LLM call + fallback
├── tests/
│   └── test_all.py          # 10 tests covering all three fixes
├── .env
├── pytest.ini
└── requirements.txt
```

---

## Setup & Run

### 1. Clone the repo
```bash
git clone https://github.com/YOUR-USERNAME/PDC-Sp24-BSAI23028-Faisal.git
cd PDC-Sp24-BSAI23028-Faisal
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the server
```bash
uvicorn main:app --reload
```

API live at `http://localhost:8000`
Docs at `http://localhost:8000/docs`

### 5. Run tests
```bash
pytest tests/ -v
```

All 10 tests should pass.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/documents` | Create document |
| GET | `/documents/{id}` | Get document |
| PUT | `/documents/{id}` | Update with version check |
| POST | `/webhooks/clerk` | Handle Clerk webhook |
| POST | `/llm/ask` | Ask LLM (circuit breaker protected) |
| GET | `/llm/status` | Circuit breaker status |

Every response includes `X-Student-ID: BSAI23028`.

---

## How Each Problem Is Solved

**Optimistic Locking** — Documents have a `version` field. Every `PUT` must send the version it last read. If the server version doesn't match, it returns `409 Conflict`. No update is silently lost.

**Idempotent Webhooks** — Every webhook carries an `idempotency_key`. Before processing, the handler checks if the key exists in `webhook_events`. If it does, it returns `already_processed`. Safe against retries and network blips.

**Circuit Breaker** — After 3 consecutive LLM failures, the circuit opens and all requests get an instant fallback response. After 30 seconds it tries again. On success it resets.
