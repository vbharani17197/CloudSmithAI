from typing import Protocol


class Message(dict):
    """{'role': 'user'|'assistant'|'system', 'content': str}"""


class Provider(Protocol):
    name: str

    async def generate(self, messages: list[dict]) -> str: ...
