from __future__ import annotations


def split_discord_message(text: str, limit: int = 1900) -> list[str]:
    """Split long text into Discord-safe chunks without dropping characters."""
    text = text.strip()
    if not text:
        return ["...\u200b"]
    if limit < 50:
        raise ValueError("Limit jest zbyt mały.")

    chunks: list[str] = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        chunks.append(text)
    return chunks
