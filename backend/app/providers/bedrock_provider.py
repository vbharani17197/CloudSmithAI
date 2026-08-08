import asyncio
import os

import boto3


class BedrockProvider:
    """AWS Bedrock provider using the Converse API.

    Authenticates via the standard AWS credential chain (instance IAM role in
    production, or environment credentials locally) — no API key. The Converse
    API normalizes requests across model families, so switching models is just
    a different BEDROCK_MODEL_ID.
    """

    name = "bedrock"

    def __init__(self) -> None:
        self._region = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
        self._model = os.environ.get(
            "BEDROCK_MODEL_ID",
            "anthropic.claude-3-5-sonnet-20240620-v1:0",
        )
        self._client = boto3.client("bedrock-runtime", region_name=self._region)

    async def generate(self, messages: list[dict]) -> str:
        system_blocks = [
            {"text": m["content"]} for m in messages if m["role"] == "system"
        ]
        convo = [
            {"role": m["role"], "content": [{"text": m["content"]}]}
            for m in messages
            if m["role"] in ("user", "assistant")
        ]

        def _call():
            kwargs = {
                "modelId": self._model,
                "messages": convo,
                "inferenceConfig": {"maxTokens": 4096},
            }
            if system_blocks:
                kwargs["system"] = system_blocks
            return self._client.converse(**kwargs)

        # boto3 is synchronous; offload so we don't block the event loop.
        resp = await asyncio.to_thread(_call)
        return resp["output"]["message"]["content"][0]["text"]
