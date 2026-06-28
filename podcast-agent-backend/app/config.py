"""
Centralized application configuration.

Why this file exists: scattering os.getenv() calls across the codebase
makes it hard to know what config the app actually needs, and hard to
validate that it's all present at startup. Pydantic's BaseSettings reads
from .env automatically and will raise a clear error at startup if a
required value is missing, instead of failing confusingly mid-request.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Cloud API keys
    firecrawl_api_key: str
    eleven_labs_api_key: str

    # Local Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:latest"

    # ElevenLabs voice config
    elevenlabs_voice_id: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_model_id: str = "eleven_multilingual_v2"

    # Database
    database_url: str = "sqlite:///./jobs.db"

    # CORS - comma-separated origins, parsed into a list
    frontend_origins: str = "http://localhost:3000"

    @property
    def frontend_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",")]

    class Config:
        env_file = ".env"


# Single shared instance, imported wherever config is needed
settings = Settings()
