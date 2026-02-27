from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    # OpenAI
    openai_api_key: str = ""

    # Modulate
    modulate_api_key: str = ""
    modulate_api_url: str = "https://api.modulate.ai/v1"

    # Fastino
    fastino_api_key: str = ""
    fastino_api_url: str = "https://api.fastino.ai/v1"

    # Tavily
    tavily_api_key: str = ""

    # Neo4j
    neo4j_uri: str = ""
    neo4j_username: str = "neo4j"
    neo4j_password: str = ""

    # Yutori
    yutori_api_key: str = ""
    yutori_api_url: str = "https://api.yutori.com/v1"

    # App
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"
    database_url: str = "sqlite+aiosqlite:///./homefinder.db"
    secret_key: str = "dev-secret-key"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
