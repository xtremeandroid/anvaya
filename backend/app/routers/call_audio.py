"""Turns a /turn request into patient text. Audio STT is wired in Task 6."""


async def resolve_text(db, call, audio, text, stt_provider, event):
    if event != "speech":
        return None, None, 1.0
    return text or "", stt_provider or "browser", 1.0
