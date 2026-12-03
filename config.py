"""Credits: @hackerpunk2019 — PhD Curzi Fernando L."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent / ".env"

# Populated by reload_config()
API_ID: int | None = None
API_HASH: str | None = None
PHONE: str | None = None
SESSION_NAME: str = "osint_session"
LANGUAGE: str = "en"


def reload_config(env_path: Path | None = None) -> dict:
    """(Re)load .env into process env + module globals."""
    global API_ID, API_HASH, PHONE, SESSION_NAME, LANGUAGE
    path = env_path or ENV_PATH
    load_dotenv(path, override=True)

    raw_id = (os.getenv("API_ID") or "").strip()
    API_ID = int(raw_id) if raw_id.isdigit() else None
    API_HASH = (os.getenv("API_HASH") or "").strip() or None
    PHONE = (os.getenv("PHONE") or "").strip() or None
    SESSION_NAME = (os.getenv("SESSION_NAME") or "osint_session").strip() or "osint_session"
    raw_lang = (os.getenv("LANGUAGE") or "en").strip().lower()
    LANGUAGE = raw_lang if raw_lang in ("en", "it") else "en"

    try:
        import i18n

        i18n.set_lang(LANGUAGE)
    except Exception:
        pass

    return {
        "API_ID": API_ID,
        "API_HASH": API_HASH,
        "PHONE": PHONE,
        "SESSION_NAME": SESSION_NAME,
        "LANGUAGE": LANGUAGE,
        "env_path": str(path),
        "configured": bool(API_ID and API_HASH and PHONE),
    }


def require_config() -> None:
    """Raise a clear error if credentials are missing."""
    cfg = reload_config()
    if not cfg["configured"]:
        raise RuntimeError(
            "Telegram credentials missing. "
            "Start the menu and choose [11] CONFIG .ENV "
            f"(file: {cfg['env_path']})"
        )


def mask_secret(value: str | None, keep: int = 4) -> str:
    if not value:
        return "(not set)"
    if len(value) <= keep * 2:
        return "*" * len(value)
    return value[:keep] + "…" + value[-keep:]


def read_env_file(env_path: Path | None = None) -> dict[str, str]:
    path = env_path or ENV_PATH
    data: dict[str, str] = {}
    if not path.exists():
        return data
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def write_env_file(values: dict[str, str], env_path: Path | None = None) -> Path:
    """Write .env atomically with stable key order."""
    path = env_path or ENV_PATH
    order = ["API_ID", "API_HASH", "PHONE", "SESSION_NAME", "LANGUAGE"]
    lines = [
        "# PunkGram (punkgram) — Telegram credentials",
        "# Get API_ID / API_HASH at https://my.telegram.org/apps",
        "# Configure from menu: python punkgram.py → [11] CONFIG .ENV",
        "# LANGUAGE=en|it",
        "",
    ]
    for key in order:
        lines.append(f"{key}={values.get(key, '')}")
    # preserve any extra keys
    for k, v in values.items():
        if k not in order:
            lines.append(f"{k}={v}")
    lines.append("")
    tmp = path.with_suffix(".env.tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    tmp.replace(path)
    reload_config(path)
    return path


# Initial load (safe even if incomplete)
reload_config()
