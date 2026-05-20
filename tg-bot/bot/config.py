import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


@dataclass(frozen=True)
class Settings:
    bot_token: str
    api_base_url: str
    api_timeout_sec: int

    @classmethod
    def from_env(cls) -> "Settings":
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError("BOT_TOKEN не задан. Скопируйте .env.example в .env и укажите токен.")
        base_url = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
        return cls(
            bot_token=token,
            api_base_url=base_url,
            api_timeout_sec=int(os.getenv("API_TIMEOUT", "60")),
        )


settings = Settings.from_env()
