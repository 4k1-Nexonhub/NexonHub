from __future__ import annotations

from pathlib import Path

import aiosqlite


class ChatDatabase:
    """Small persistent conversation store backed by SQLite."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.connection: aiosqlite.Connection | None = None

    async def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = await aiosqlite.connect(self.path)
        self.connection.row_factory = aiosqlite.Row
        await self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_conversation_id_id "
            "ON messages(conversation_id, id)"
        )
        await self.connection.commit()

    async def close(self) -> None:
        if self.connection is not None:
            await self.connection.close()
            self.connection = None

    def _db(self) -> aiosqlite.Connection:
        if self.connection is None:
            raise RuntimeError("Baza danych nie została otwarta.")
        return self.connection

    async def add_message(
        self, conversation_id: str, role: str, content: str, keep: int
    ) -> None:
        if role not in {"user", "assistant"}:
            raise ValueError("Nieobsługiwana rola wiadomości.")
        db = self._db()
        await db.execute(
            "INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
            (conversation_id, role, content),
        )
        await db.execute(
            """
            DELETE FROM messages
            WHERE conversation_id = ?
              AND id NOT IN (
                  SELECT id FROM messages
                  WHERE conversation_id = ?
                  ORDER BY id DESC
                  LIMIT ?
              )
            """,
            (conversation_id, conversation_id, keep),
        )
        await db.commit()

    async def get_history(self, conversation_id: str, limit: int) -> list[dict[str, str]]:
        cursor = await self._db().execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (conversation_id, limit),
        )
        rows = await cursor.fetchall()
        await cursor.close()
        return [{"role": str(row["role"]), "content": str(row["content"])} for row in rows]

    async def clear(self, conversation_id: str) -> None:
        await self._db().execute(
            "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
        )
        await self._db().commit()
