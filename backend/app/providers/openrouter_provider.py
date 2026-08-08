import os

import httpx


class OpenRouterProvider:
    name = "openrouter"

    async def generate(self, messages: list[dict]) -> str:
        key = os.environ["OPENROUTER_API_KEY"]
        model = os.environ.get("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": model, "messages": messages},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
