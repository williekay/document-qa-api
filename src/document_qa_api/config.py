"""Env-based config; no secrets required. See .env.example."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .errors import ConfigError


def _int(env, name, default):
    raw = env.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class Config:
    db_path: Path = Path("data/documents.sqlite3")
    host: str = "127.0.0.1"
    port: int = 8090
    log_level: str = "WARNING"
    max_doc_chars: int = 200_000
    chunk_words: int = 60
    chunk_overlap: int = 10

    @classmethod
    def from_env(cls, env=None) -> "Config":
        env = os.environ if env is None else env
        cfg = cls(
            db_path=Path(env.get("DOCQA_DB", "data/documents.sqlite3")),
            host=env.get("DOCQA_HOST", "127.0.0.1"),
            port=_int(env, "DOCQA_PORT", 8090),
            log_level=env.get("DOCQA_LOG_LEVEL", "WARNING").upper(),
            max_doc_chars=_int(env, "DOCQA_MAX_DOC_CHARS", 200_000),
            chunk_words=_int(env, "DOCQA_CHUNK_WORDS", 60),
            chunk_overlap=_int(env, "DOCQA_CHUNK_OVERLAP", 10),
        )
        if not (0 < cfg.port < 65536):
            raise ConfigError(f"DOCQA_PORT out of range: {cfg.port}")
        if cfg.chunk_words <= cfg.chunk_overlap:
            raise ConfigError("DOCQA_CHUNK_WORDS must exceed DOCQA_CHUNK_OVERLAP")
        if cfg.max_doc_chars < 1:
            raise ConfigError("DOCQA_MAX_DOC_CHARS must be positive")
        return cfg
