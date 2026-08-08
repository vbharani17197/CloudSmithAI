import logging

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api import projects as projects_api
from app.api import chat as chat_api
from app.api import terraform as terraform_api
from app.api import outputs_logs as outputs_logs_api

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("cloudsmith.backend")

app = FastAPI(title="CloudSmith AI Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"service": "backend", "status": "ok"}


@app.get("/hello")
async def hello() -> dict:
    """Hello World chain check: backend pings the terraform-runner."""
    runner_status = "unreachable"
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{settings.runner_url}/health")
            resp.raise_for_status()
            runner_status = resp.json().get("status", "unknown")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Runner health check failed: %s", exc)

    return {
        "message": "Hello from CloudSmith AI backend",
        "provider": settings.ai_provider,
        "runner": runner_status,
    }


app.include_router(projects_api.router)
app.include_router(chat_api.router)
app.include_router(terraform_api.router)
app.include_router(outputs_logs_api.router)
