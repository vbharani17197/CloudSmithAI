import re
from datetime import datetime, timezone
from pathlib import Path

from app.storage.json_store import atomic_write, read_json, _LOCK

DATA_ROOT = Path("data/projects")
WORKSPACE_ROOT = Path("workspaces")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _next_id() -> str:
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    existing = [
        int(m.group(1))
        for p in DATA_ROOT.iterdir()
        if p.is_dir() and (m := re.match(r"project-(\d+)$", p.name))
    ]
    nxt = (max(existing) + 1) if existing else 1
    return f"project-{nxt:03d}"


def project_dir(pid: str) -> Path:
    return DATA_ROOT / pid


def workspace_dir(pid: str) -> Path:
    return WORKSPACE_ROOT / pid


def create_project(name: str, description: str = "") -> dict:
    with _LOCK:
        pid = _next_id()
        meta = {
            "id": pid,
            "name": name,
            "description": description,
            "created_at": _now(),
            "updated_at": _now(),
            "status": "created",
            "last_deploy": None,
        }
        atomic_write(project_dir(pid) / "metadata.json", meta)
        atomic_write(project_dir(pid) / "chat.json", {"messages": []})
        atomic_write(project_dir(pid) / "outputs.json", {"outputs": {}})
        workspace_dir(pid).mkdir(parents=True, exist_ok=True)
        return meta


def list_projects() -> list[dict]:
    if not DATA_ROOT.exists():
        return []
    out = []
    for p in sorted(DATA_ROOT.iterdir()):
        meta = read_json(p / "metadata.json")
        if meta:
            out.append(meta)
    return out


def get_project(pid: str) -> dict | None:
    return read_json(project_dir(pid) / "metadata.json")


def touch_project(pid: str, **fields) -> dict | None:
    with _LOCK:
        meta = get_project(pid)
        if not meta:
            return None
        meta.update(fields)
        meta["updated_at"] = _now()
        atomic_write(project_dir(pid) / "metadata.json", meta)
        return meta
