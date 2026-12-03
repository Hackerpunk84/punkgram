"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

User-input gate: validate before any Telethon search / investigation starts.
Invalid input → reject with a clear message (no client connect, no API calls).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from client import ascii_fold_title, normalize_target


class InputRejected(ValueError):
    """Raised when user input must not start a search/investigation."""

    def __init__(self, message: str, *, field: str = "input"):
        super().__init__(message)
        self.field = field
        self.message = message


@dataclass(frozen=True)
class GateResult:
    ok: bool
    value: str | int | None = None
    error: str | None = None


# --- patterns ----------------------------------------------------------------

_RE_USERNAME = re.compile(r"^@?[A-Za-z][A-Za-z0-9_]{3,31}$")
_RE_TME = re.compile(
    r"^(?:https?://)?(?:www\.)?t\.me/(?:\+[A-Za-z0-9_-]+|joinchat/[A-Za-z0-9_-]+|[A-Za-z][A-Za-z0-9_]{3,31})(?:/\d+)?/?$",
    re.I,
)
_RE_NUMERIC_ID = re.compile(r"^-?\d{5,20}$")
_RE_DANGEROUS = re.compile(r"[;`$<>\\\n\r\x00]|https?://(?!(?:www\.)?t\.me/)", re.I)

_LANG = frozenset({"en", "it"})


def _clean(raw: str | None) -> str:
    return (raw or "").strip().strip('"').strip("'")


def validate_target(raw: str | None, *, allow_empty: bool = False) -> GateResult:
    """Accept @user / t.me / invite / numeric id / dialog title; reject junk."""
    text = _clean(raw)
    if not text:
        if allow_empty:
            return GateResult(True, "")
        return GateResult(False, error="Target vuoto — inserisci @user, t.me/…, id o titolo.")

    if len(text) > 180:
        return GateResult(False, error="Target troppo lungo (max 180 caratteri).")

    if _RE_DANGEROUS.search(text):
        return GateResult(
            False,
            error="Target non valido — URL esterni o caratteri non ammessi. Usa solo t.me / @ / id / titolo.",
        )

    # Username
    if _RE_USERNAME.fullmatch(text):
        u = text if text.startswith("@") else f"@{text}"
        return GateResult(True, u)

    # t.me link / invite
    if "t.me/" in text.lower() or text.startswith("+"):
        # normalize bare +HASH → t.me/+HASH check
        probe = text if "t.me/" in text.lower() else f"https://t.me/{text}"
        if _RE_TME.fullmatch(probe.split("?")[0].rstrip("/")) or re.match(
            r"^(?:https?://)?(?:www\.)?t\.me/\+[A-Za-z0-9_-]+/?$", probe, re.I
        ):
            return GateResult(True, text if "t.me/" in text.lower() else f"https://t.me/{text.lstrip('/')}")
        # invite hashes can be longer / mixed — allow t.me/+… loosely
        if re.match(r"^(?:https?://)?(?:www\.)?t\.me/\+[A-Za-z0-9_-]{8,}/?$", probe, re.I):
            return GateResult(True, text if "://" in text or text.lower().startswith("t.me/") else probe)
        if re.match(r"^(?:https?://)?(?:www\.)?t\.me/joinchat/[A-Za-z0-9_-]+/?$", probe, re.I):
            return GateResult(True, text)
        return GateResult(
            False,
            error="Link Telegram non riconosciuto. Esempi: https://t.me/user  ·  https://t.me/+INVITE",
        )

    # Numeric peer / user id
    if _RE_NUMERIC_ID.fullmatch(text):
        return GateResult(True, text)

    # Dialog / channel title (unicode ok; need substance)
    letters = re.findall(r"\w", text, flags=re.UNICODE)
    if len(letters) < 3:
        return GateResult(
            False,
            error="Titolo troppo corto o senza lettere/cifre. Minimo 3 caratteri utili.",
        )
    folded = ascii_fold_title(text)
    if folded and len(re.findall(r"[A-Za-z0-9]", folded)) >= 3:
        return GateResult(True, text)
    # Title with emoji/flags still ok if raw has enough alnum unicode
    if len(letters) >= 3 and not re.search(r"https?://", text, re.I):
        return GateResult(True, text)

    return GateResult(
        False,
        error="Formato target non riconosciuto. Usa @username, t.me/…, id numerico o titolo dialog.",
    )


def require_target(raw: str | None) -> str:
    """Validate or raise InputRejected (blocks search)."""
    r = validate_target(raw)
    if not r.ok or r.value is None or r.value == "":
        raise InputRejected(r.error or "Target non valido", field="target")
    return str(r.value)


def validate_pack(raw: str | None, *, allowed: list[str] | None = None) -> GateResult:
    from modules.cybercrime import pack_names

    text = _clean(raw).lower()
    names = allowed or (pack_names() + ["all", "custom"])
    if not text:
        return GateResult(False, error="Pack vuoto.")
    if text not in names:
        sample = ", ".join(names[:8])
        return GateResult(
            False,
            error=f"Pack «{text}» sconosciuto. Disponibili: {sample}…",
        )
    return GateResult(True, text)


def require_pack(raw: str | None) -> str:
    r = validate_pack(raw)
    if not r.ok:
        raise InputRejected(r.error or "Pack non valido", field="pack")
    return str(r.value)


def validate_int(
    raw,
    *,
    field: str = "number",
    minimum: int = 1,
    maximum: int = 10_000,
    default: int | None = None,
) -> GateResult:
    if raw is None or (isinstance(raw, str) and not str(raw).strip()):
        if default is not None:
            return GateResult(True, default)
        return GateResult(False, error=f"{field}: valore obbligatorio.")
    try:
        n = int(str(raw).strip())
    except (TypeError, ValueError):
        return GateResult(False, error=f"{field}: inserisci un intero (es. {default or minimum}).")
    if n < minimum or n > maximum:
        return GateResult(
            False,
            error=f"{field}: fuori range ({minimum}–{maximum}), ricevuto {n}.",
        )
    return GateResult(True, n)


def require_int(raw, *, field: str = "number", minimum: int = 1, maximum: int = 10_000) -> int:
    r = validate_int(raw, field=field, minimum=minimum, maximum=maximum)
    if not r.ok:
        raise InputRejected(r.error or f"{field} non valido", field=field)
    return int(r.value)


def validate_confidence(raw: str | None, *, default: str = "high") -> GateResult:
    text = _clean(raw).lower() or default
    mapping = {"alta": "high", "media": "medium", "bassa": "low"}
    text = mapping.get(text, text)
    if text not in ("high", "medium", "low"):
        return GateResult(False, error="Confidence: usa high|medium|low (o alta|media|bassa).")
    return GateResult(True, text)


def validate_lang(raw: str | None) -> GateResult:
    text = _clean(raw).lower()
    if text not in _LANG:
        return GateResult(False, error="Lingua: en | it")
    return GateResult(True, text)


def preview_target_candidates(raw: str) -> list[str]:
    """Show how normalize_target would expand a validated target (debug/UX)."""
    return normalize_target(require_target(raw))


def gate_cli_target(raw: str | None) -> str:
    """CLI entry: validate -t / prompt result; raise InputRejected on failure."""
    return require_target(raw)
