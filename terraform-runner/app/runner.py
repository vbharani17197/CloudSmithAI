import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("cloudsmith.runner")

WORKSPACE_ROOT = Path("workspaces")
LOG_ROOT = Path("logs")

SAFE_COMMANDS = {
    "fmt": ["terraform", "fmt", "-recursive"],
    "init": ["terraform", "init", "-input=false", "-no-color"],
    "validate": ["terraform", "validate", "-no-color"],
    "plan": ["terraform", "plan", "-input=false", "-no-color"],
}

MUTATING_COMMANDS = {
    "apply": ["terraform", "apply", "-input=false", "-no-color", "-auto-approve"],
    "destroy": ["terraform", "destroy", "-input=false", "-no-color", "-auto-approve"],
}


def _ws(pid: str) -> Path:
    return WORKSPACE_ROOT / pid


def _append_log(pid: str, text: str) -> None:
    LOG_ROOT.mkdir(parents=True, exist_ok=True)
    with (LOG_ROOT / f"{pid}.log").open("a", encoding="utf-8") as f:
        f.write(text)


async def run_command(pid: str, argv: list[str]) -> dict:
    ws = _ws(pid)
    if not ws.exists():
        return {"command": argv, "returncode": 1, "stdout": "",
                "stderr": f"workspace {pid} not found", "status": "error"}

    ts = datetime.now(timezone.utc).isoformat()
    header = f"\n=== {ts} :: {' '.join(argv)} ===\n"
    _append_log(pid, header)

    proc = await asyncio.create_subprocess_exec(
        *argv, cwd=str(ws),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    out_b, err_b = await proc.communicate()
    stdout, stderr = out_b.decode(errors="replace"), err_b.decode(errors="replace")
    _append_log(pid, stdout + stderr)

    return {
        "command": " ".join(argv),
        "returncode": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "status": "ok" if proc.returncode == 0 else "failed",
    }


async def terraform_outputs(pid: str) -> dict:
    res = await run_command(pid, ["terraform", "output", "-json", "-no-color"])
    if res["returncode"] != 0:
        return {}
    import json
    try:
        raw = json.loads(res["stdout"] or "{}")
        return {k: v.get("value") for k, v in raw.items()}
    except json.JSONDecodeError:
        return {}
