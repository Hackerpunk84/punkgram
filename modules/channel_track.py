"""Credits: @hackerpunk — PhD Curzi Fernando L.

Channel fingerprint tracking (TGStat-style).

Telegram canali cambiano @username / titolo / invite, ma l'ID interno resta stabile.
Questo modulo:
  1) Cattura una FIRMA (fingerprint) multi-segnale
  2) La persiste in SQLite
  3) La ri-risolve nel tempo (id → username history → search → content snippet)

Segnali firma:
  - channel_id + access_hash
  - username / title / about
  - photo_id
  - linked_chat_id
  - post_authors
  - content_hashes (snippet dei primi post)
  - about_hash / title_norm
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from datetime import datetime

import aiosqlite
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from telethon import TelegramClient
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.functions.contacts import SearchRequest
from telethon.tl.functions.messages import SearchGlobalRequest
from telethon.tl.types import Channel, InputMessagesFilterEmpty

from client import resolve_entity
from utils import DB_PATH

console = Console()


def _norm(s: str | None) -> str:
    if not s:
        return ""
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def _hash_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="ignore")).hexdigest()[:16]


async def ensure_track_tables():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS channel_fingerprints (
                channel_id INTEGER PRIMARY KEY,
                access_hash INTEGER,
                username TEXT,
                title TEXT,
                about TEXT,
                about_hash TEXT,
                title_norm TEXT,
                photo_id INTEGER,
                linked_chat_id INTEGER,
                broadcast INTEGER,
                megagroup INTEGER,
                participants_count INTEGER,
                post_authors TEXT,
                content_hashes TEXT,
                labels TEXT,
                first_seen TEXT,
                last_seen TEXT,
                raw_json TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS channel_sightings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id INTEGER,
                seen_at TEXT,
                username TEXT,
                title TEXT,
                source TEXT,
                note TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS channel_username_history (
                channel_id INTEGER,
                username TEXT,
                first_seen TEXT,
                last_seen TEXT,
                PRIMARY KEY (channel_id, username)
            )
            """
        )
        await db.commit()


async def build_fingerprint(
    client: TelegramClient,
    target: str | None = None,
    *,
    entity=None,
    join_invite: bool = False,
    message_sample: int = 30,
    labels: list[str] | None = None,
) -> dict:
    """Build a rich fingerprint for a channel/group."""
    if entity is None:
        if not target:
            raise ValueError("serve target o entity")
        entity = await resolve_entity(client, target, join_invite=join_invite)
    scraped_at = datetime.utcnow().isoformat() + "Z"
    if target is None:
        target = (
            f"@{entity.username}"
            if getattr(entity, "username", None)
            else str(entity.id)
        )

    fp: dict = {
        "queried_target": target,
        "scraped_at": scraped_at,
        "channel_id": getattr(entity, "id", None),
        "access_hash": getattr(entity, "access_hash", None),
        "username": getattr(entity, "username", None),
        "title": getattr(entity, "title", None) or getattr(entity, "first_name", None),
        "about": None,
        "about_hash": None,
        "title_norm": _norm(getattr(entity, "title", None)),
        "photo_id": None,
        "linked_chat_id": None,
        "broadcast": bool(getattr(entity, "broadcast", False)),
        "megagroup": bool(getattr(entity, "megagroup", False)),
        "participants_count": None,
        "post_authors": [],
        "content_hashes": [],
        "content_snippets": [],
        "labels": labels or [],
        "entity_type": type(entity).__name__,
        "first_seen": scraped_at,
        "last_seen": scraped_at,
    }

    if isinstance(entity, Channel):
        full = await client(GetFullChannelRequest(entity))
        fc = full.full_chat
        about = getattr(fc, "about", None) or ""
        fp["about"] = about
        fp["about_hash"] = _hash_text(_norm(about)) if about else None
        fp["linked_chat_id"] = getattr(fc, "linked_chat_id", None)
        fp["participants_count"] = getattr(fc, "participants_count", None)
        photo = getattr(fc, "chat_photo", None) or getattr(entity, "photo", None)
        fp["photo_id"] = getattr(photo, "photo_id", None) or getattr(photo, "id", None)

    authors: dict[str, int] = {}
    hashes: list[str] = []
    snippets: list[str] = []
    count = 0
    async for msg in client.iter_messages(entity, limit=message_sample):
        count += 1
        if getattr(msg, "post_author", None):
            authors[msg.post_author] = authors.get(msg.post_author, 0) + 1
        text = (msg.message or "").strip()
        if len(text) >= 40:
            h = _hash_text(_norm(text)[:500])
            hashes.append(h)
            if len(snippets) < 5:
                snippets.append(text[:120])
        await asyncio.sleep(0.03)

    fp["messages_sampled"] = count
    fp["post_authors"] = sorted(authors.keys())
    fp["content_hashes"] = hashes[:20]
    fp["content_snippets"] = snippets
    return fp


async def save_fingerprint(fp: dict, *, source: str = "track") -> None:
    """Persist fingerprint + sighting + username history."""
    await ensure_track_tables()
    now = fp.get("scraped_at") or datetime.utcnow().isoformat() + "Z"
    cid = fp.get("channel_id")
    if not cid:
        raise ValueError("fingerprint senza channel_id")

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT first_seen FROM channel_fingerprints WHERE channel_id=?",
            (cid,),
        )
        row = await cur.fetchone()
        first_seen = row[0] if row else now

        await db.execute(
            """
            INSERT OR REPLACE INTO channel_fingerprints (
                channel_id, access_hash, username, title, about, about_hash,
                title_norm, photo_id, linked_chat_id, broadcast, megagroup,
                participants_count, post_authors, content_hashes, labels,
                first_seen, last_seen, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                fp.get("access_hash"),
                fp.get("username"),
                fp.get("title"),
                fp.get("about"),
                fp.get("about_hash"),
                fp.get("title_norm"),
                fp.get("photo_id"),
                fp.get("linked_chat_id"),
                int(bool(fp.get("broadcast"))),
                int(bool(fp.get("megagroup"))),
                fp.get("participants_count"),
                json.dumps(fp.get("post_authors") or [], ensure_ascii=False),
                json.dumps(fp.get("content_hashes") or [], ensure_ascii=False),
                json.dumps(fp.get("labels") or [], ensure_ascii=False),
                first_seen,
                now,
                json.dumps(fp, ensure_ascii=False, default=str),
            ),
        )
        await db.execute(
            """
            INSERT INTO channel_sightings (channel_id, seen_at, username, title, source, note)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                now,
                fp.get("username"),
                fp.get("title"),
                source,
                fp.get("queried_target"),
            ),
        )
        uname = (fp.get("username") or "").strip()
        if uname:
            await db.execute(
                """
                INSERT INTO channel_username_history (channel_id, username, first_seen, last_seen)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(channel_id, username) DO UPDATE SET last_seen=excluded.last_seen
                """,
                (cid, uname.lstrip("@"), now, now),
            )
        await db.commit()


async def list_fingerprints(*, label: str | None = None) -> list[dict]:
    await ensure_track_tables()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            "SELECT * FROM channel_fingerprints ORDER BY last_seen DESC"
        )
    out = []
    for r in rows:
        d = dict(r)
        d["post_authors"] = json.loads(d.get("post_authors") or "[]")
        d["content_hashes"] = json.loads(d.get("content_hashes") or "[]")
        d["labels"] = json.loads(d.get("labels") or "[]")
        if label and label.lower() not in [x.lower() for x in d["labels"]]:
            continue
        out.append(d)
    return out


async def get_fingerprint(channel_id: int) -> dict | None:
    await ensure_track_tables()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM channel_fingerprints WHERE channel_id=?", (channel_id,)
        )
        row = await cur.fetchone()
    if not row:
        return None
    d = dict(row)
    d["post_authors"] = json.loads(d.get("post_authors") or "[]")
    d["content_hashes"] = json.loads(d.get("content_hashes") or "[]")
    d["labels"] = json.loads(d.get("labels") or "[]")
    if d.get("raw_json"):
        try:
            d["raw"] = json.loads(d["raw_json"])
        except Exception:
            pass
    return d


async def resolve_tracked(
    client: TelegramClient,
    channel_id: int,
) -> dict:
    """
    Re-find a previously fingerprinted channel.
    Order: entity by id → username history → contacts.Search(title) →
    SearchGlobal(content snippet) → about/title fuzzy among hits.
    """
    fp = await get_fingerprint(channel_id)
    if not fp:
        return {"channel_id": channel_id, "status": "unknown", "error": "not in DB"}

    result = {
        "channel_id": channel_id,
        "status": "not_found",
        "method": None,
        "entity": None,
        "attempts": [],
        "fingerprint": {
            "title": fp.get("title"),
            "username": fp.get("username"),
            "labels": fp.get("labels"),
            "last_seen": fp.get("last_seen"),
        },
    }

    # 1) Direct ID resolve (works if dialog known / access_hash cached by Telethon)
    try:
        ent = await client.get_entity(channel_id)
        result["status"] = "found"
        result["method"] = "entity_id"
        result["entity"] = _entity_brief(ent)
        result["attempts"].append({"method": "entity_id", "ok": True})
        await _refresh_from_entity(client, ent, fp.get("labels") or [], source="reresolve_id")
        return result
    except Exception as e:
        result["attempts"].append(
            {"method": "entity_id", "ok": False, "error": f"{type(e).__name__}: {e}"}
        )

    # 2) Username history
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            SELECT username FROM channel_username_history
            WHERE channel_id=? ORDER BY last_seen DESC
            """,
            (channel_id,),
        )
        unames = [r[0] for r in await cur.fetchall()]
    if fp.get("username") and fp["username"] not in unames:
        unames.insert(0, fp["username"])

    for uname in unames:
        try:
            ent = await client.get_entity(uname)
            if getattr(ent, "id", None) == channel_id or True:
                # Accept even if id differs only when title/about match strongly
                brief = _entity_brief(ent)
                if getattr(ent, "id", None) == channel_id:
                    result["status"] = "found"
                    result["method"] = f"username:{uname}"
                    result["entity"] = brief
                    result["attempts"].append({"method": f"username:{uname}", "ok": True})
                    await _refresh_from_entity(
                        client, ent, fp.get("labels") or [], source="reresolve_username"
                    )
                    return result
                # id mismatch → still record as candidate
                result["attempts"].append(
                    {
                        "method": f"username:{uname}",
                        "ok": False,
                        "error": f"id mismatch got={getattr(ent,'id',None)}",
                        "candidate": brief,
                    }
                )
        except Exception as e:
            result["attempts"].append(
                {
                    "method": f"username:{uname}",
                    "ok": False,
                    "error": f"{type(e).__name__}: {e}",
                }
            )
        await asyncio.sleep(0.2)

    # 3) contacts.Search on title tokens
    title = fp.get("title") or ""
    tokens = re.findall(r"[A-Za-z0-9_]{4,}", title)
    tokens = tokens[:4] or ([title[:40]] if title else [])
    candidates: list[dict] = []
    for tok in tokens:
        try:
            res = await client(SearchRequest(q=tok[:100], limit=20))
            for c in res.chats or []:
                if not isinstance(c, Channel):
                    continue
                score = _score_candidate(c, fp)
                candidates.append({**_entity_brief(c), "score": score, "via": f"search:{tok}"})
                if getattr(c, "id", None) == channel_id or score >= 8:
                    result["status"] = "found"
                    result["method"] = f"contacts_search:{tok}"
                    result["entity"] = _entity_brief(c)
                    result["attempts"].append(
                        {"method": f"contacts_search:{tok}", "ok": True, "score": score}
                    )
                    await _refresh_from_entity(
                        client, c, fp.get("labels") or [], source="reresolve_search"
                    )
                    return result
        except Exception as e:
            result["attempts"].append(
                {
                    "method": f"contacts_search:{tok}",
                    "ok": False,
                    "error": f"{type(e).__name__}: {e}",
                }
            )
        await asyncio.sleep(0.35)

    # 4) SearchGlobal on unique content snippets from raw fingerprint
    raw = fp.get("raw") or {}
    snippets = raw.get("content_snippets") or []
    for snip in snippets[:3]:
        q = re.sub(r"\s+", " ", snip).strip()[:80]
        if len(q) < 20:
            continue
        try:
            # Telethon high-level: client.iter_messages with search across chats is limited;
            # use SearchGlobalRequest
            res = await client(
                SearchGlobalRequest(
                    q=q,
                    filter=InputMessagesFilterEmpty(),
                    min_date=None,
                    max_date=None,
                    offset_rate=0,
                    offset_peer=await client.get_input_entity("me"),
                    offset_id=0,
                    limit=20,
                )
            )
            for c in res.chats or []:
                if not isinstance(c, Channel):
                    continue
                score = _score_candidate(c, fp)
                candidates.append({**_entity_brief(c), "score": score, "via": "search_global"})
                if getattr(c, "id", None) == channel_id or score >= 8:
                    result["status"] = "found"
                    result["method"] = "search_global_snippet"
                    result["entity"] = _entity_brief(c)
                    result["attempts"].append(
                        {"method": "search_global_snippet", "ok": True, "score": score}
                    )
                    await _refresh_from_entity(
                        client, c, fp.get("labels") or [], source="reresolve_global"
                    )
                    return result
        except Exception as e:
            result["attempts"].append(
                {
                    "method": "search_global_snippet",
                    "ok": False,
                    "error": f"{type(e).__name__}: {e}",
                }
            )
        await asyncio.sleep(0.5)

    # Best candidate by score
    candidates.sort(key=lambda x: -x.get("score", 0))
    result["candidates"] = candidates[:10]
    if candidates and candidates[0].get("score", 0) >= 5:
        result["status"] = "probable"
        result["method"] = "best_score"
        result["entity"] = candidates[0]
    return result


def _entity_brief(ent) -> dict:
    return {
        "id": getattr(ent, "id", None),
        "title": getattr(ent, "title", None),
        "username": getattr(ent, "username", None),
        "broadcast": getattr(ent, "broadcast", None),
        "megagroup": getattr(ent, "megagroup", None),
        "type": type(ent).__name__,
    }


def _score_candidate(channel: Channel, fp: dict) -> int:
    score = 0
    if getattr(channel, "id", None) == fp.get("channel_id"):
        return 100
    if fp.get("username") and getattr(channel, "username", None):
        if channel.username.lower() == fp["username"].lower():
            score += 10
    title = _norm(getattr(channel, "title", None))
    tnorm = fp.get("title_norm") or _norm(fp.get("title"))
    if title and tnorm:
        if title == tnorm:
            score += 8
        elif tnorm in title or title in tnorm:
            score += 4
        # token overlap
        a, b = set(title.split()), set(tnorm.split())
        if a and b and len(a & b) >= 2:
            score += 3
    if bool(getattr(channel, "broadcast", False)) == bool(fp.get("broadcast")):
        score += 1
    return score


async def _refresh_from_entity(client, ent, labels, *, source: str):
    try:
        fp = await build_fingerprint(
            client,
            entity=ent,
            message_sample=15,
            labels=labels,
        )
        fp["channel_id"] = ent.id
        fp["access_hash"] = getattr(ent, "access_hash", None)
        await save_fingerprint(fp, source=source)
    except Exception as e:
        console.print(
            f"[yellow] refresh fingerprint skipped: {type(e).__name__}: {e}[/yellow]"
        )


def display_fingerprint(fp: dict):
    console.print(
        Panel(
            f"[bold cyan]Fingerprint[/bold cyan]  id={fp.get('channel_id')}\n"
            f"title={fp.get('title')}  ·  @{fp.get('username') or '-'}  ·  "
            f"broadcast={fp.get('broadcast')}\n"
            f"about_hash={fp.get('about_hash')}  ·  photo_id={fp.get('photo_id')}  ·  "
            f"linked={fp.get('linked_chat_id')}\n"
            f"labels={fp.get('labels') or []}  ·  "
            f"authors={fp.get('post_authors') or []}\n"
            f"content_hashes={len(fp.get('content_hashes') or [])}  ·  "
            f"first_seen={fp.get('first_seen')}  ·  last_seen={fp.get('last_seen')}",
            border_style="magenta",
        )
    )
    if fp.get("about"):
        console.print(Panel(fp["about"][:500], title="About", border_style="blue"))


def display_track_list(rows: list[dict]):
    t = Table(title=f"Channel fingerprints ({len(rows)})", box=box.ROUNDED)
    t.add_column("ID", style="cyan")
    t.add_column("Username", style="green")
    t.add_column("Title")
    t.add_column("Labels", style="magenta")
    t.add_column("Last seen", style="dim")
    for r in rows[:80]:
        t.add_row(
            str(r.get("channel_id")),
            f"@{r['username']}" if r.get("username") else "-",
            (r.get("title") or "-")[:40],
            ",".join(r.get("labels") or [])[:24] or "-",
            str(r.get("last_seen") or "-")[:19],
        )
    console.print(t)


def display_resolve(result: dict):
    st = result.get("status")
    color = {"found": "green", "probable": "yellow", "not_found": "red"}.get(st, "white")
    console.print(
        Panel(
            f"[{color}]status={st}[/{color}]  method={result.get('method')}\n"
            f"channel_id={result.get('channel_id')}\n"
            f"entity={result.get('entity')}",
            title="Re-resolve",
            border_style=color,
        )
    )
    for a in result.get("attempts") or []:
        mark = "✔" if a.get("ok") else "✖"
        console.print(f"  {mark} {a.get('method')}  {a.get('error') or ''}")
    cands = result.get("candidates") or []
    if cands:
        ct = Table(title="Candidates", box=box.ROUNDED)
        ct.add_column("Score", justify="right")
        ct.add_column("ID", style="cyan")
        ct.add_column("Username", style="green")
        ct.add_column("Title")
        ct.add_column("Via", style="dim")
        for c in cands[:15]:
            ct.add_row(
                str(c.get("score")),
                str(c.get("id")),
                f"@{c['username']}" if c.get("username") else "-",
                (c.get("title") or "-")[:36],
                str(c.get("via") or "-"),
            )
        console.print(ct)
