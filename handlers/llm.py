import httpx
from core.circuit_breaker import breaker, State
from core.config import settings

FALLBACK = "The AI assistant is temporarily unavailable. Please try again shortly."


async def ask(prompt: str) -> dict:
    if breaker.is_open():
        return {
            "answer": FALLBACK,
            "source": "fallback",
            "circuit_state": breaker.state.value,
        }

    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT) as client:
            resp = await client.post(
                settings.LLM_API_URL,
                json={
                    "model": "gpt-3.5-turbo",
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            breaker.on_success()
            return {
                "answer": resp.json()["choices"][0]["message"]["content"],
                "source": "llm",
                "circuit_state": breaker.state.value,
            }

    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError):
        breaker.on_failure()
        return {
            "answer": FALLBACK,
            "source": "fallback",
            "circuit_state": breaker.state.value,
        }
