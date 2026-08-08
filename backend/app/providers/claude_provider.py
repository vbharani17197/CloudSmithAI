import os

import httpx


class ClaudeProvider:
    name = "claude"

    async def generate(self, messages: list[dict]) -> str:
        key = os.environ["ANTHROPIC_API_KEY"]
        model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")
        system = "".join(m["content"] for m in messages if m["role"] == "system")
        convo = [m for m in messages if m["role"] != "system"]
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": model,
                    "max_tokens": 4096,
                    "system": system or None,
                    "messages": convo,
                },
            )
            resp.raise_for_status()
            return resp.json()["content"][0]["text"]
