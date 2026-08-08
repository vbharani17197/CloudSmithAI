from fastapi import APIRouter, HTTPException

from app.services import terraform_exec
from app.storage import projects as store

router = APIRouter(tags=["outputs-logs"])


@router.get("/outputs/{pid}")
async def outputs(pid: str) -> dict:
    if not store.get_project(pid):
        raise HTTPException(404, "Project not found")
    return terraform_exec.get_outputs(pid)


@router.get("/logs/{pid}")
async def logs(pid: str) -> dict:
    if not store.get_project(pid):
        raise HTTPException(404, "Project not found")
    return terraform_exec.get_history(pid)
