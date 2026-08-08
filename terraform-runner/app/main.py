import logging
import shutil

from fastapi import FastAPI
from pydantic import BaseModel

from app.runner import (
    MUTATING_COMMANDS, SAFE_COMMANDS, run_command, terraform_outputs,
)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = FastAPI(title="CloudSmith Terraform Runner", version="0.2.0")


class RunRequest(BaseModel):
    project_id: str
    command: str


class GateRequest(BaseModel):
    project_id: str
    confirm: bool


@app.get("/health")
async def health() -> dict:
    return {"service": "terraform-runner", "status": "ok",
            "terraform_available": shutil.which("terraform") is not None}


@app.post("/run")
async def run(body: RunRequest) -> dict:
    if body.command not in SAFE_COMMANDS:
        return {"status": "error", "returncode": 1, "stdout": "",
                "stderr": f"'{body.command}' is not a safe command. "
                          f"Use one of {list(SAFE_COMMANDS)}."}
    return await run_command(body.project_id, SAFE_COMMANDS[body.command])


@app.post("/apply")
async def apply(body: GateRequest) -> dict:
    if not body.confirm:
        return {"status": "rejected", "returncode": 1, "stdout": "",
                "stderr": "apply requires explicit confirmation (confirm=true)."}
    return await run_command(body.project_id, MUTATING_COMMANDS["apply"])


@app.post("/destroy")
async def destroy(body: GateRequest) -> dict:
    if not body.confirm:
        return {"status": "rejected", "returncode": 1, "stdout": "",
                "stderr": "destroy requires explicit confirmation (confirm=true)."}
    return await run_command(body.project_id, MUTATING_COMMANDS["destroy"])


@app.get("/outputs/{pid}")
async def outputs(pid: str) -> dict:
    return {"outputs": await terraform_outputs(pid)}
