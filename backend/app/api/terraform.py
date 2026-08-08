from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.schemas import GenerateRequest
from app.services import generator
from app.services import terraform_exec
from app.storage import projects as store

router = APIRouter(prefix="/terraform", tags=["terraform"])


class RunBody(BaseModel):
    project_id: str
    command: str


class GateBody(BaseModel):
    project_id: str
    confirm: bool = False


@router.post("/generate")
async def generate(body: GenerateRequest) -> dict:
    if not store.get_project(body.project_id):
        raise HTTPException(404, "Project not found")
    return await generator.generate_terraform(body.project_id, body.message)


@router.get("/files/{pid}")
async def files(pid: str) -> dict:
    if not store.get_project(pid):
        raise HTTPException(404, "Project not found")
    return generator.list_terraform_files(pid)


@router.post("/run")
async def run(body: RunBody) -> dict:
    if not store.get_project(body.project_id):
        raise HTTPException(404, "Project not found")
    return await terraform_exec.run_safe(body.project_id, body.command)


@router.post("/apply")
async def apply(body: GateBody) -> dict:
    if not store.get_project(body.project_id):
        raise HTTPException(404, "Project not found")
    return await terraform_exec.run_mutating(body.project_id, "apply", body.confirm)


@router.post("/destroy")
async def destroy(body: GateBody) -> dict:
    if not store.get_project(body.project_id):
        raise HTTPException(404, "Project not found")
    return await terraform_exec.run_mutating(body.project_id, "destroy", body.confirm)
