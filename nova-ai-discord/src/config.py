from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(slots=True)
class Settings:
    discord_token: str
    openai_api_key: str
    openai_model: str
    bot_name: str
    database_path: Path
    active_channel_ids: set[int]
    max_history: int
    max_output_tokens: int
    prompt_path: Path


def _int_set(value: str) -> set[int]:
    result: set[int] = set()
    for item in value.split(","):
        item = item.strip()
        if item:
            try:
                result.add(int(item))
            except ValueError as exc:
                raise ValueError(f"Nieprawidłowy identyfikator kanału: {item}") from exc
    return result


def load_settings() -> Settings:
    """Load settings from .env and validate required secrets."""
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env")

    discord_token = os.getenv("DISCORD_TOKEN", "").strip()
    openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()

    missing = []
    if not discord_token:
        missing.append("DISCORD_TOKEN")
    if not openai_api_key:
        missing.append("OPENAI_API_KEY")
    if missing:
        raise RuntimeError(
            "Brakuje wymaganych zmiennych w pliku .env: " + ", ".join(missing)
        )

    max_history = int(os.getenv("MAX_HISTORY", "20"))
    max_output_tokens = int(os.getenv("MAX_OUTPUT_TOKENS", "500"))
    if not 2 <= max_history <= 100:
        raise ValueError("MAX_HISTORY musi być liczbą z zakresu 2–100.")
    if not 50 <= max_output_tokens <= 4000:
        raise ValueError("MAX_OUTPUT_TOKENS musi być liczbą z zakresu 50–4000.")

    database_path = Path(os.getenv("DATABASE_PATH", "data/nova.sqlite3"))
    if not database_path.is_absolute():
        database_path = project_root / database_path

    prompt_path = Path(os.getenv("PROMPT_PATH", "prompts/personality.md"))
    if not prompt_path.is_absolute():
        prompt_path = project_root / prompt_path

    return Settings(
        discord_token=discord_token,
        openai_api_key=openai_api_key,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip(),
        bot_name=os.getenv("BOT_NAME", "NOVA").strip() or "NOVA",
        database_path=database_path,
        active_channel_ids=_int_set(os.getenv("ACTIVE_CHANNEL_IDS", "")),
        max_history=max_history,
        max_output_tokens=max_output_tokens,
        prompt_path=prompt_path,
    )
