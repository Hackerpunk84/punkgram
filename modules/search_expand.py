"""Credits: @hackerpunk — PhD Curzi Fernando L.

Extra search surfaces to widen PunkGram discovery beyond contacts.Search
and messages.SearchGlobal:

  1) channels.SearchPosts     — public post search (Telegram Premium)
  2) GetFullChannel about     — enrich title/@ with bio for relevance
  3) Hashtag SearchGlobal     — #token queries
  4) Web OSINT site:t.me      — DuckDuckGo HTML → @usernames → resolve

Authorized lab / threat-intel use only.
"""

from __future__ import annotations

import asyncio
import re
from typing import Iterable
from urllib.parse import quote_plus

from rich.console import Console
from telethon import TelegramClient
from telethon.errors import FloodWaitError, PremiumAccountRequiredError
from telethon.tl.functions.channels import (
    CheckSearchPostsFloodRequest,
    GetFullChannelRequest,
    SearchPostsRequest,
)
from telethon.tl.functions.messages import SearchGlobalRequest
from telethon.tl.types import Channel, InputMessagesFilterEmpty

console = Console()

TME_USER_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/(?:s/)?([A-Za-z][\w_]{3,})",
    re.I,
)


async def enrich_about(client: TelegramClient, chat: Channel) -> str:
    """Return channel about/bio text (best effort)."""
    try:
        full = await client(GetFullChannelRequest(chat))
        about = getattr(getattr(full, "full_chat", None), "about", None) or ""
        return str(about)
    except FloodWaitError as e:
        await asyncio.sleep(min(e.seconds, 15))
        return ""
    except Exception:
        return ""


async def enrich_hits_about(
    client: TelegramClient,
    hits: list[dict],
    *,
    max_enrich: int = 25,
) -> list[dict]:
    """Attach `about` field to hit dicts (mutates and returns list)."""
    n = 0
    for h in hits:
        if n >= max_enrich:
            break
        if h.get("about") is not None:
            continue
        username = h.get("username")
        if not username:
            h["about"] = ""
            continue
        try:
            ent = await client.get_entity(username)
            if isinstance(ent, Channel):
                h["about"] = await enrich_about(client, ent)
                n += 1
                await asyncio.sleep(0.2)
            else:
                h["about"] = ""
        except Exception:
            h["about"] = ""
    return hits


async def search_posts(
    client: TelegramClient,
    query: str,
    *,
    pack: str,
    limit: int = 15,
    hashtag: str | None = None,
    chat_row_fn,
) -> list[dict]:
    """channels.SearchPosts — requires Premium; returns [] if unavailable."""
    try:
        me = await client.get_input_entity("me")
        try:
            flood = await client(CheckSearchPostsFloodRequest(query=query[:100]))
            remains = getattr(flood, "remains", None)
            if remains is not None and remains <= 0:
                console.print("[yellow] SearchPosts daily quota exhausted[/yellow]")
                return []
        except Exception:
            pass

        res = await client(
            SearchPostsRequest(
                offset_rate=0,
                offset_peer=me,
                offset_id=0,
                limit=limit,
                hashtag=hashtag,
                query=query[:100] if query else None,
                allow_paid_stars=None,
            )
        )
    except PremiumAccountRequiredError:
        console.print(
            "[dim] SearchPosts skipped — Telegram Premium required[/dim]"
        )
        return []
    except FloodWaitError as e:
        console.print(f"[yellow] FloodWait {e.seconds}s on SearchPosts('{query}')[/yellow]")
        await asyncio.sleep(min(e.seconds, 30))
        return []
    except Exception as e:
        console.print(f"[red] SearchPosts error: {type(e).__name__}: {e}[/red]")
        return []

    hits = []
    for c in res.chats or []:
        if isinstance(c, Channel):
            hits.append(chat_row_fn(c, pack=pack, query=query, source="channels.SearchPosts"))
    return hits


async def search_hashtag_global(
    client: TelegramClient,
    tag: str,
    *,
    pack: str,
    limit: int = 15,
    chat_row_fn,
) -> list[dict]:
    """SearchGlobal with #hashtag form."""
    tag = tag.lstrip("#").strip()
    if not tag:
        return []
    q = f"#{tag}"
    try:
        me = await client.get_input_entity("me")
        res = await client(
            SearchGlobalRequest(
                q=q[:100],
                filter=InputMessagesFilterEmpty(),
                min_date=None,
                max_date=None,
                offset_rate=0,
                offset_peer=me,
                offset_id=0,
                limit=limit,
            )
        )
    except FloodWaitError as e:
        console.print(f"[yellow] FloodWait {e.seconds}s on hashtag '{q}'[/yellow]")
        await asyncio.sleep(min(e.seconds, 20))
        return []
    except Exception as e:
        console.print(f"[red] hashtag search error: {type(e).__name__}: {e}[/red]")
        return []

    hits = []
    for c in res.chats or []:
        if isinstance(c, Channel):
            hits.append(
                chat_row_fn(c, pack=pack, query=q, source="messages.SearchGlobal#hashtag")
            )
    return hits


def _ddg_html_usernames(html: str) -> list[str]:
    found = []
    seen = set()
    skip = {
        "share", "joinchat", "addstickers", "socks", "proxy", "iv", "setlanguage",
        "premium", "privacy", "faq", "apps", "login",
    }
    for m in TME_USER_RE.finditer(html or ""):
        u = m.group(1)
        if u.lower() in skip or u.lower() in seen:
            continue
        seen.add(u.lower())
        found.append(u)
    return found


async def search_web_tme(
    query: str,
    *,
    limit: int = 12,
) -> list[str]:
    """DuckDuckGo HTML `site:t.me QUERY` → candidate @usernames."""
    q = f"site:t.me {query}"
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(q)}"
    try:
        import urllib.request

        def _fetch() -> str:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) PunkGram/0.3",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                return resp.read().decode("utf-8", errors="ignore")

        html = await asyncio.to_thread(_fetch)
    except Exception as e:
        console.print(f"[dim] web search failed for '{query}': {type(e).__name__}[/dim]")
        return []

    users = _ddg_html_usernames(html)
    return users[:limit]


async def resolve_web_usernames(
    client: TelegramClient,
    usernames: Iterable[str],
    *,
    pack: str,
    query: str,
    chat_row_fn,
) -> list[dict]:
    """Resolve web-found @users to Channel rows."""
    hits = []
    for u in usernames:
        try:
            ent = await client.get_entity(u)
            if isinstance(ent, Channel):
                row = chat_row_fn(
                    ent, pack=pack, query=query, source="web.site:t.me"
                )
                hits.append(row)
            await asyncio.sleep(0.25)
        except FloodWaitError as e:
            await asyncio.sleep(min(e.seconds, 20))
        except Exception:
            continue
    return hits
