import json
import re
from pathlib import Path

from app.providers.factory import get_provider
from app.storage import projects as store
from app.storage.json_store import atomic_write

EXPECTED_FILES = {
    "versions.tf", "providers.tf", "variables.tf", "outputs.tf",
    "locals.tf", "main.tf", "terraform.tfvars.example", "README.md",
}

PROMPT_PATH = Path("prompts/terraform_system.txt")


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n", "", text)
        text = re.sub(r"\n```$", "", text)
    return text.strip()


def _extract_json(text: str) -> dict:
    cleaned = _strip_fences(text)

    # Build candidate strings: the whole thing, and the outermost {...} span.
    candidates = [cleaned]
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end != -1:
        candidates.append(cleaned[start : end + 1])

    # First attempt: lenient parse (strict=False tolerates raw control
    # characters such as unescaped newlines inside string values, which
    # smaller local models frequently emit when returning code-as-JSON).
    for cand in candidates:
        try:
            return json.loads(cand, strict=False)
        except json.JSONDecodeError:
            continue

    # Fallback: escape stray control characters, then retry.
    last = candidates[-1]
    repaired = (
        last.replace("\\r\\n", "\\\\n")
            .replace("\\n", "\\\\n")
            .replace("\\r", "\\\\n")
            .replace("\\t", "\\\\t")
    )
    try:
        return json.loads(repaired, strict=False)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Model did not return valid JSON ({exc}). The local model likely "
            "produced malformed output; try regenerating or switch AI_PROVIDER "
            "to a cloud model for more reliable structured generation."
        ) from exc


async def generate_terraform(pid: str, request: str) -> dict:
    system = PROMPT_PATH.read_text(encoding="utf-8")
    provider = get_provider()
    raw = await provider.generate(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": request},
        ]
    )
    files = _extract_json(raw)

    ws = store.workspace_dir(pid)
    ws.mkdir(parents=True, exist_ok=True)
    written = []
    for fname, content in files.items():
        safe = Path(fname).name  # prevent path traversal
        (ws / safe).write_text(str(content), encoding="utf-8")
        written.append(safe)

    missing = sorted(EXPECTED_FILES - set(written))
    store.touch_project(pid, status="generated")
    atomic_write(
        store.project_dir(pid) / "terraform_files.json",
        {"files": written, "missing": missing},
    )
    return {"files": written, "missing": missing}


def list_terraform_files(pid: str) -> dict:
    ws = store.workspace_dir(pid)
    if not ws.exists():
        return {"files": {}}
    out = {}
    for p in sorted(ws.iterdir()):
        if p.is_file() and p.suffix in {".tf", ".example", ".md"}:
            out[p.name] = p.read_text(encoding="utf-8")
    return {"files": out}
