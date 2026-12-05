from __future__ import annotations

import asyncio
import logging
import re
from collections import defaultdict

import discord
from discord import app_commands
from openai import APIError, APITimeoutError, RateLimitError

from .ai import AIEngine
from .config import load_settings
from .database import ChatDatabase
from .utils import split_discord_message

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("nova")


class NovaBot(discord.Client):
    def __init__(self) -> None:
        settings = load_settings()
        intents = discord.Intents.default()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents)

        self.settings = settings
        self.tree = app_commands.CommandTree(self)
        self.database = ChatDatabase(settings.database_path)
        self.ai = AIEngine(settings)
        self.channel_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def setup_hook(self) -> None:
        await self.database.open()
        synced = await self.tree.sync()
        log.info("Zsynchronizowano %s komend aplikacji.", len(synced))

    async def close(self) -> None:
        await self.database.close()
        await self.ai.close()
        await super().close()

    async def on_ready(self) -> None:
        if self.user:
            log.info("Zalogowano jako %s (ID: %s)", self.user, self.user.id)
            await self.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.listening,
                    name="waszych rozmów • /ask",
                )
            )

    @staticmethod
    def conversation_id(channel: discord.abc.Messageable, guild_id: int | None) -> str:
        channel_id = getattr(channel, "id", None)
        if guild_id is None:
            return f"dm:{channel_id}"
        return f"guild:{guild_id}:channel:{channel_id}"

    async def generate(self, conversation_id: str, speaker: str, text: str) -> str:
        """Serialize turns per channel so concurrent messages keep a coherent history."""
        async with self.channel_locks[conversation_id]:
            await self.database.add_message(
                conversation_id,
                "user",
                f"{speaker}: {text}",
                self.settings.max_history,
            )
            history = await self.database.get_history(
                conversation_id, self.settings.max_history
            )
            answer = await self.ai.reply(history, self.settings.max_output_tokens)
            await self.database.add_message(
                conversation_id,
                "assistant",
                answer,
                self.settings.max_history,
            )
            return answer

    async def send_answer(self, target: discord.abc.Messageable, answer: str) -> None:
        for part in split_discord_message(answer):
            await target.send(
                part,
                allowed_mentions=discord.AllowedMentions.none(),
            )

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or self.user is None:
            return

        raw = (message.content or "").strip()
        is_dm = message.guild is None
        is_mentioned = self.user in message.mentions
        is_reply_to_bot = False
        if message.reference and isinstance(message.reference.resolved, discord.Message):
            is_reply_to_bot = message.reference.resolved.author.id == self.user.id

        explicit_prefix = raw.lower().startswith("!ai ")
        active_channel = message.channel.id in self.settings.active_channel_ids
        should_reply = is_dm or is_mentioned or is_reply_to_bot or explicit_prefix or active_channel
        if not should_reply:
            return

        text = raw[4:].strip() if explicit_prefix else raw
        text = re.sub(rf"<@!?{self.user.id}>", "", text).strip()
        if not text:
            await message.reply(
                "Jestem! 😄 Co chcesz obgadać?",
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return

        guild_id = message.guild.id if message.guild else None
        conversation_id = self.conversation_id(message.channel, guild_id)
        speaker = getattr(message.author, "display_name", message.author.name)

        try:
            async with message.channel.typing():
                answer = await self.generate(conversation_id, speaker, text)
            await self.send_answer(message.channel, answer)
        except RateLimitError:
            await message.reply(
                "Mam teraz kolejkę po stronie AI. Spróbuj ponownie za chwilę.",
                mention_author=False,
            )
        except APITimeoutError:
            await message.reply(
                "Odpowiedź utknęła po drodze. Wyślij wiadomość jeszcze raz.",
                mention_author=False,
            )
        except APIError:
            log.exception("Błąd API modelu.")
            await message.reply(
                "Coś nie zagrało przy połączeniu z modelem AI. Sprawdź logi bota.",
                mention_author=False,
            )
        except discord.HTTPException:
            log.exception("Discord API odrzuciło wiadomość.")
        except Exception:
            log.exception("Nieoczekiwany błąd podczas obsługi wiadomości.")
            try:
                await message.reply(
                    "Wpadłam na mały bug. Daj mi sekundę i spróbuj ponownie.",
                    mention_author=False,
                )
            except discord.HTTPException:
                pass


def register_commands(bot: NovaBot) -> None:
    @bot.tree.command(name="ask", description="Porozmawiaj z NOVA AI.")
    @app_commands.describe(tekst="Co chcesz powiedzieć lub o co zapytać?")
    async def ask(interaction: discord.Interaction, tekst: str) -> None:
        await interaction.response.defer(thinking=True)
        channel = interaction.channel
        if channel is None:
            await interaction.followup.send("Nie mogę znaleźć tego kanału.", ephemeral=True)
            return
        conversation_id = bot.conversation_id(channel, interaction.guild_id)
        speaker = getattr(interaction.user, "display_name", interaction.user.name)
        try:
            answer = await bot.generate(conversation_id, speaker, tekst)
            parts = split_discord_message(answer)
            await interaction.followup.send(
                parts[0], allowed_mentions=discord.AllowedMentions.none()
            )
            for part in parts[1:]:
                await channel.send(
                    part, allowed_mentions=discord.AllowedMentions.none()
                )
        except RateLimitError:
            await interaction.followup.send("AI ma teraz limit zapytań. Spróbuj za chwilę.")
        except APIError:
            log.exception("Błąd API podczas /ask.")
            await interaction.followup.send("Nie udało mi się połączyć z modelem AI.")

    @bot.tree.command(name="reset", description="Wyczyść pamięć rozmowy w tym kanale.")
    async def reset(interaction: discord.Interaction) -> None:
        channel = interaction.channel
        if channel is None:
            await interaction.response.send_message(
                "Nie mogę znaleźć tego kanału.", ephemeral=True
            )
            return
        conversation_id = bot.conversation_id(channel, interaction.guild_id)
        async with bot.channel_locks[conversation_id]:
            await bot.database.clear(conversation_id)
        await interaction.response.send_message(
            "Gotowe. Wyczyściłam historię rozmowy w tym kanale. Zaczynamy od zera!",
            ephemeral=True,
        )

    @bot.tree.command(name="about", description="Informacje o bocie NOVA AI.")
    async def about(interaction: discord.Interaction) -> None:
        active_mode = (
            "aktywny kanał"
            if bot.settings.active_channel_ids
            else "wzmianki / odpowiedzi / !ai / DM"
        )
        embed = discord.Embed(
            title=f"{bot.settings.bot_name} • AI Discord Bot",
            description=(
                "Jestem rozmowną AI do dyskusji, żartów, brainstormingu "
                "i wspólnego rozkminiania tematów.\n\n"
                f"**Tryb:** {active_mode}\n"
                f"**Model:** `{bot.settings.openai_model}`\n"
                f"**Pamięć:** ostatnie {bot.settings.max_history} wiadomości kontekstu"
            ),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name="ping", description="Sprawdź, czy bot działa.")
    async def ping(interaction: discord.Interaction) -> None:
        latency_ms = round(bot.latency * 1000)
        await interaction.response.send_message(
            f"Pong! 🏓 Opóźnienie Discord: `{latency_ms} ms`",
            ephemeral=True,
        )


def main() -> None:
    bot = NovaBot()
    register_commands(bot)
    bot.run(bot.settings.discord_token, log_handler=None)


if __name__ == "__main__":
    main()
