from fastapi import APIRouter, HTTPException

from app.models.schemas import ChatRequest
from app.services import chat as chat_service
from app.storage import projects as store

router = APIRouter(tags=["chat"])


@router.post("/chat")
async def chat(body: ChatRequest) -> dict:
    if not store.get_project(body.project_id):
        raise HTTPException(404, "Project not found")
    return await chat_service.handle_chat(body.project_id, body.message)
