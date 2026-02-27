from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Deepgram
    deepgram_api_key: str = ""

    # Azure TTS
    azure_tts_key: str = ""
    azure_tts_region: str = "germanywestcentral"
    azure_tts_voice: str = "de-DE-KatjaNeural"

    # Database
    database_url: str = "postgresql+asyncpg://user:pass@localhost:5432/restaurant_agent"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Server
    host: str = "localhost"
    port: int = 8000

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
