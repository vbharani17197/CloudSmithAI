from pathlib import Path

from app.providers.factory import get_provider
from app.storage import projects as store
from app.storage.json_store import atomic_write, read_json

SYSTEM_PROMPT = (
    "You are CloudSmith AI, an infrastructure assistant. "
    "Help the user describe cloud infrastructure they want. "
    "Be concise and confirm what you understood."
)


def _chat_path(pid: str) -> Path:
    return store.project_dir(pid) / "chat.json"


def load_history(pid: str) -> list[dict]:
    data = read_json(_chat_path(pid), {"messages": []})
    return data["messages"]


def save_history(pid: str, messages: list[dict]) -> None:
    atomic_write(_chat_path(pid), {"messages": messages})


async def handle_chat(pid: str, user_message: str) -> dict:
    history = load_history(pid)
    history.append({"role": "user", "content": user_message})

    provider = get_provider()
    convo = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    reply = await provider.generate(convo)

    history.append({"role": "assistant", "content": reply})
    save_history(pid, history)
    store.touch_project(pid, status="chatting")
    return {"reply": reply, "history": history}
