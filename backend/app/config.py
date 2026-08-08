from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Cloud-native default: AWS Bedrock (IAM-based, no API key, runs on AWS).
    ai_provider: str = "bedrock"

    # Bedrock
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20240620-v1:0"

    # Ollama (optional local fallback)
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "llama3.1"

    runner_url: str = "http://terraform-runner:8001"


settings = Settings()
