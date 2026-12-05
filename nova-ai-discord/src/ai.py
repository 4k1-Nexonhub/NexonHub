from __future__ import annotations

from pathlib import Path

from openai import AsyncOpenAI

from .config import Settings


class AIEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.instructions = self._load_prompt(settings.prompt_path, settings.bot_name)

    @staticmethod
    def _load_prompt(path: Path, bot_name: str) -> str:
        if not path.exists():
            raise FileNotFoundError(f"Nie znaleziono promptu osobowości: {path}")
        prompt = path.read_text(encoding="utf-8").strip()
        return prompt.replace("{{BOT_NAME}}", bot_name)

    async def reply(self, history: list[dict[str, str]], max_output_tokens: int) -> str:
        response = await self.client.responses.create(
            model=self.settings.openai_model,
            instructions=self.instructions,
            input=history,
            max_output_tokens=max_output_tokens,
        )
        answer = (response.output_text or "").strip()
        return answer or "Zacięłam się na sekundę. Napisz jeszcze raz, proszę 😅"

    async def close(self) -> None:
        await self.client.close()
