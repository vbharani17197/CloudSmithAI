from fastapi import APIRouter, HTTPException

from app.models.schemas import ProjectCreate
from app.storage import projects as store

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("")
async def create(body: ProjectCreate) -> dict:
    return store.create_project(body.name, body.description)


@router.get("")
async def list_all() -> list[dict]:
    return store.list_projects()


@router.get("/{pid}")
async def get_one(pid: str) -> dict:
    meta = store.get_project(pid)
    if not meta:
        raise HTTPException(404, "Project not found")
    return meta
