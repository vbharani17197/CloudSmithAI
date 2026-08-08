from datetime import datetime, timezone

import httpx

from app.config import settings
from app.storage import projects as store
from app.storage.json_store import atomic_write, read_json

RUNNER = settings.runner_url


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def run_safe(pid: str, command: str) -> dict:
    async with httpx.AsyncClient(timeout=600.0) as c:
        r = await c.post(f"{RUNNER}/run", json={"project_id": pid, "command": command})
        r.raise_for_status()
        return r.json()


def _record_history(pid: str, entry: dict) -> None:
    path = store.project_dir(pid) / "history.json"
    data = read_json(path, {"history": []})
    data["history"].append(entry)
    atomic_write(path, data)


async def run_mutating(pid: str, action: str, confirm: bool) -> dict:
    if not confirm:
        return {"status": "rejected", "returncode": 1, "stdout": "",
                "stderr": f"{action} requires explicit confirmation."}

    async with httpx.AsyncClient(timeout=1800.0) as c:
        r = await c.post(f"{RUNNER}/{action}", json={"project_id": pid, "confirm": True})
        r.raise_for_status()
        result = r.json()

    outputs: dict = {}
    success = result.get("returncode") == 0
    async with httpx.AsyncClient(timeout=120.0) as c2:
        if action == "apply" and success:
            o = await c2.get(f"{RUNNER}/outputs/{pid}")
            outputs = o.json().get("outputs", {})
            atomic_write(store.project_dir(pid) / "outputs.json", {"outputs": outputs})
        elif action == "destroy" and success:
            atomic_write(store.project_dir(pid) / "outputs.json", {"outputs": {}})

    _record_history(pid, {
        "action": action, "at": _now(),
        "returncode": result.get("returncode"), "status": result.get("status"),
    })
    store.touch_project(
        pid,
        status=("deployed" if action == "apply" and success
                else "destroyed" if action == "destroy" and success else "error"),
        last_deploy=_now() if action == "apply" and success else None,
    )
    result["outputs"] = outputs
    return result


def get_outputs(pid: str) -> dict:
    return read_json(store.project_dir(pid) / "outputs.json", {"outputs": {}})


def get_history(pid: str) -> dict:
    return read_json(store.project_dir(pid) / "history.json", {"history": []})
