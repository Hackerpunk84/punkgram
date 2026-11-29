"""Credits: @hackerpunk — PhD Curzi Fernando L."""
from __future__ import annotations

import asyncio
import fcntl
import os
import re
import sqlite3
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import (
    SessionPasswordNeededError,
    UsernameNotOccupiedError,
    UsernameInvalidError,
    InviteHashExpiredError,
    InviteHashInvalidError,
    UserAlreadyParticipantError,
)
from telethon.tl.functions.messages import CheckChatInviteRequest, ImportChatInviteRequest
from telethon.tl.types import ChatInviteAlready, ChatInvite, ChatInvitePeek
from rich.console import Console

import config

console = Console()

# Exclusive lock so two PunkGram processes don't fight over the same .session SQLite
_session_lock_fd = None


def _session_lock_path() -> Path:
    return Path(f"{config.SESSION_NAME}.lock")


def acquire_session_lock() -> None:
    """Non-blocking exclusive flock on SESSION_NAME.lock."""
    global _session_lock_fd
    if _session_lock_fd is not None:
        return
    path = _session_lock_path()
    fd = open(path, "w", encoding="utf-8")
    try:
        fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        fd.close()
        raise RuntimeError(
            f"Session locked — another PunkGram/Telethon process is using "
            f"«{config.SESSION_NAME}.session». Close the other menu/CLI and retry."
        )
    fd.write(f"pid={os.getpid()}\n")
    fd.flush()
    _session_lock_fd = fd


def release_session_lock() -> None:
    global _session_lock_fd
    if _session_lock_fd is None:
        return
    try:
        fcntl.flock(_session_lock_fd.fileno(), fcntl.LOCK_UN)
        _session_lock_fd.close()
    except Exception:
        pass
    _session_lock_fd = None


def get_client() -> TelegramClient:
    """Return a configured Telethon client instance."""
    config.require_config()
    acquire_session_lock()
    return TelegramClient(
        config.SESSION_NAME,
        config.API_ID,
        config.API_HASH,
        connection_retries=5,
        retry_delay=2,
        request_retries=3,
    )


async def start_client(client: TelegramClient) -> TelegramClient:
    """Connect with session-lock retries; skip phone re-login if already authorized."""
    last_err: Exception | None = None
    for attempt in range(1, 6):
        try:
            await client.connect()
            if not await client.is_user_authorized():
                await client.send_code_request(config.PHONE)
                code = input("Enter the code you received on Telegram: ")
                try:
                    await client.sign_in(config.PHONE, code)
                except SessionPasswordNeededError:
                    pw = input("2FA enabled. Enter your password: ")
                    await client.sign_in(password=pw)
            console.print("[green]Client connected.[/green]")
            return client
        except sqlite3.OperationalError as e:
            last_err = e
            if "locked" not in str(e).lower():
                release_session_lock()
                raise
            console.print(
                f"[yellow] Session DB busy (attempt {attempt}/5). "
                f"Waiting… close other PunkGram instances if this persists.[/yellow]"
            )
            try:
                await client.disconnect()
            except Exception:
                pass
            await asyncio.sleep(1.2 * attempt)
        except Exception:
            release_session_lock()
            raise

    release_session_lock()
    raise RuntimeError(
        f"Could not open Telegram session «{config.SESSION_NAME}.session» "
        f"(database locked). Close other running PunkGram/Telethon processes."
    ) from last_err


def normalize_target(target: str) -> list[str]:
    """Build candidate identifiers from user input (username, link, title)."""
    raw = (target or "").strip().strip('"').strip("'")
    candidates: list[str] = []

    def add(x: str):
        x = x.strip()
        if x and x not in candidates:
            candidates.append(x)

    add(raw)

    # https://t.me/username  |  t.me/username  |  t.me/+invite
    m = re.match(r"(?:https?://)?(?:www\.)?t\.me/(.+)$", raw, re.I)
    if m:
        path = m.group(1).split("?")[0].strip("/")
        if path.startswith("+") or path.lower().startswith("joinchat/"):
            add(f"https://t.me/{path}")
        else:
            user = path.split("/")[0]
            add(user)
            add(f"@{user.lstrip('@')}")

    # Pure username (Telegram usernames: letters, digits, underscore)
    if re.fullmatch(r"@?[A-Za-z][A-Za-z0-9_]{3,}", raw):
        u = raw.lstrip("@")
        add(u)
        add(f"@{u}")

    # Title with junk like NoName057(16) → also try stripped username-ish form
    # (skip for URLs — already handled above)
    if "://" not in raw and "t.me/" not in raw.lower():
        stripped = re.sub(r"[^A-Za-z0-9_]", "", raw)
        if stripped and len(stripped) >= 4:
            add(stripped)
            add(f"@{stripped}")
            add(stripped.lower())
            add(f"@{stripped.lower()}")

    return candidates


def _extract_invite_hash(target: str) -> str | None:
    """Extract invite hash from t.me/+HASH or t.me/joinchat/HASH."""
    raw = (target or "").strip().strip('"').strip("'")
    m = re.match(
        r"(?:https?://)?(?:www\.)?t\.me/\+([A-Za-z0-9_-]+)$",
        raw,
        re.I,
    )
    if m:
        return m.group(1)
    m = re.match(
        r"(?:https?://)?(?:www\.)?t\.me/joinchat/([A-Za-z0-9_-]+)$",
        raw,
        re.I,
    )
    if m:
        return m.group(1)
    if raw.startswith("+") and re.fullmatch(r"\+[A-Za-z0-9_-]+", raw):
        return raw[1:]
    return None


async def resolve_invite(client: TelegramClient, invite_hash: str, *, join: bool = False):
    """Resolve a private invite link. If already a member, return the chat."""
    try:
        invite = await client(CheckChatInviteRequest(invite_hash))
    except (InviteHashExpiredError, InviteHashInvalidError) as e:
        console.print(f"[red] Invite link non valido/scaduto: {e}[/red]")
        raise

    if isinstance(invite, ChatInviteAlready):
        console.print(
            f"[dim] Invite già accettato → {getattr(invite.chat, 'title', invite.chat)}[/dim]"
        )
        return invite.chat

    title = getattr(invite, "title", "?")
    participants = getattr(invite, "participants_count", "?")
    console.print(
        f"[yellow] Canale/gruppo privato trovato via invite: "
        f"'{title}' (≈{participants} membri). "
        f"Il tuo account NON è ancora dentro.[/yellow]"
    )

    if not join:
        console.print(
            "[yellow] Entra prima dal client Telegram con quel link, "
            "oppure rilancia con un target già joinato "
            "(titolo/id). Per join automatico usa --join-invite "
            "se esposto dal comando.[/yellow]"
        )
        raise ValueError(f"Not a member of invite chat: {title}")

    try:
        updates = await client(ImportChatInviteRequest(invite_hash))
    except UserAlreadyParticipantError:
        # race: already joined
        invite2 = await client(CheckChatInviteRequest(invite_hash))
        if isinstance(invite2, ChatInviteAlready):
            return invite2.chat
        raise

    # Prefer chats/channels from updates
    for attr in ("chats", "channels"):
        items = getattr(updates, attr, None) or []
        if items:
            console.print(f"[green] Join OK → {getattr(items[0], 'title', items[0])}[/green]")
            return items[0]
    raise ValueError("Joined invite but could not extract chat entity")


async def resolve_entity(client: TelegramClient, target: str, *, join_invite: bool = False):
    """
    Resolve a Telegram entity from @username, t.me link, private invite (+hash),
    numeric id, or dialog title (if the account already joined / can see it).
    """
    invite_hash = _extract_invite_hash(target)
    if invite_hash:
        return await resolve_invite(client, invite_hash, join=join_invite)

    candidates = normalize_target(target)
    last_err = None

    for cand in candidates:
        try:
            entity = await client.get_entity(cand)
            if cand != target:
                console.print(
                    f"[dim] Resolved '{target}' → {cand} "
                    f"({type(entity).__name__})[/dim]"
                )
            return entity
        except (UsernameNotOccupiedError, UsernameInvalidError, ValueError, TypeError) as e:
            last_err = e
            continue
        except Exception as e:
            last_err = e
            continue

    # Fallback: match by dialog title among chats already visible to the account
    needle = target.strip().strip('"').strip("'").lower()
    async for dialog in client.iter_dialogs():
        title = (dialog.name or "").strip()
        if not title:
            continue
        if title.lower() == needle or needle in title.lower():
            console.print(
                f"[dim] Resolved '{target}' via dialog title → {title}[/dim]"
            )
            return dialog.entity

    console.print(
        f"[red] Impossibile risolvere '{target}'.[/red]\n"
        f"[yellow] Lo @username pubblico può essere stato rimosso/migrato "
        f"(es. @noname05716 non esiste più).[/yellow]\n"
        f"[yellow] Opzioni:[/yellow]\n"
        f"  1) Apri Telegram, entra nel canale, poi: -t 'NoName057(16)'\n"
        f"  2) Usa link invito privato: -t 'https://t.me/+HASH'\n"
        f"  3) Usa id numerico se lo conosci: -t -100xxxxxxxxxx\n"
        f"[dim] Tentativi: {', '.join(candidates)} | last_error={last_err}[/dim]"
    )
    raise ValueError(f"Cannot resolve target: {target}")

