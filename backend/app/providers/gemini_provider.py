import os

import httpx


class GeminiProvider:
    name = "gemini"

    async def generate(self, messages: list[dict]) -> str:
        key = os.environ["GEMINI_API_KEY"]
        model = os.environ.get("GEMINI_MODEL", "gemini-1.5-pro")
        contents = [
            {
                "role": "user" if m["role"] != "assistant" else "model",
                "parts": [{"text": m["content"]}],
            }
            for m in messages
            if m["role"] != "system"
        ]
        sys_txt = "".join(m["content"] for m in messages if m["role"] == "system")
        body: dict = {"contents": contents}
        if sys_txt:
            body["systemInstruction"] = {"parts": [{"text": sys_txt}]}
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={key}"
        )
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
