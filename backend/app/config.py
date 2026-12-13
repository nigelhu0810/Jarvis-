from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    database_url: str

    openai_api_key: str = ""
    openai_model: str = "gpt-6-luna"
    local_user_id: int = 2
    openai_transcript_model: str = "gpt-transcribe"
    vault_path: Path = Path("vault")
    openai_embedding_model: str = "text-embedding-3-small"
    personal_memory_enabled: bool = False
    memory_extraction_model: str = "gpt-6-luna"
    openai_live_model: str = "gpt-live-1.1"
    openai_live_voice: str = "marin"

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()