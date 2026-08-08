from app.config import settings
from app.providers.bedrock_provider import BedrockProvider
from app.providers.claude_provider import ClaudeProvider
from app.providers.gemini_provider import GeminiProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.openrouter_provider import OpenRouterProvider

_REGISTRY = {
    "bedrock": BedrockProvider,
    "ollama": OllamaProvider,
    "openrouter": OpenRouterProvider,
    "claude": ClaudeProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}


def get_provider():
    name = settings.ai_provider.lower()
    if name not in _REGISTRY:
        raise ValueError(
            f"Unknown AI provider: {name}. "
            f"Valid options: {', '.join(sorted(_REGISTRY))}"
        )
    return _REGISTRY[name]()
