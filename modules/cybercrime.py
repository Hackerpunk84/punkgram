"""Credits: @hackerpunk — PhD Curzi Fernando L.

Cybercrime channel discovery — authorized threat-intel / lab OSINT.

Uses Telegram search APIs (contacts.Search + SearchGlobal) with curated
keyword packs to surface public channels/groups matching cybercrime themes,
then optionally fingerprints them for long-term tracking (channel_track).
"""

from __future__ import annotations

import asyncio
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.tl.functions.contacts import SearchRequest
from telethon.tl.functions.messages import SearchGlobalRequest
from telethon.tl.types import Channel, InputMessagesFilterEmpty

console = Console()

# Curated threat-intel keyword packs (public search terms only)
KEYWORD_PACKS: dict[str, list[str]] = {
    "ransomware": [
        "ransomware",
        "lockbit",
        "blackcat",
        "alphv",
        "cl0p",
        "play ransomware",
        "data leak blog",
    ],
    "stealers": [
        "stealer logs",
        "redline stealer",
        "raccoon stealer",
        "vidar stealer",
        "lumma stealer",
        "risepro",
    ],
    "access": [
        "initial access broker",
        "IAB access",
        "rdp shops",
        "cpanel access",
        "shell access sell",
    ],
    "carding": [
        "carding",
        "cvv shop",
        "fullz",
        "dumps shop",
    ],
    "ddos": [
        "stresser",
        "booter",
        "ddos service",
        "ip stresser",
    ],
    "leaks": [
        "database leak",
        "breach forum",
        "combolist",
        "ultra leaks",
    ],
    "hacktivism": [
        "NoName057",
        "killnet",
        "ddosia",
        "pro-russian hacktivist",
    ],
    "malware": [
        "rat telegram",
        "c2 panel",
        "malware market",
        "exploit kit",
    ],
}


def list_packs() -> dict[str, list[str]]:
    return {k: list(v) for k, v in KEYWORD_PACKS.items()}


def resolve_queries(
    pack: str | None = None,
    extra: list[str] | None = None,
) -> list[tuple[str, str]]:
    """Return list of (pack_name, query)."""
    out: list[tuple[str, str]] = []
    if pack and pack != "all":
        if pack not in KEYWORD_PACKS:
            raise ValueError(f"Pack sconosciuto: {pack}. Usa: {', '.join(KEYWORD_PACKS)}")
        for q in KEYWORD_PACKS[pack]:
            out.append((pack, q))
    elif pack == "all" or pack is None:
        for name, qs in KEYWORD_PACKS.items():
            for q in qs:
                out.append((name, q))
    for q in extra or []:
        q = q.strip()
        if q:
            out.append(("custom", q))
    # dedupe by query lower
    seen = set()
    uniq = []
    for p, q in out:
        key = q.lower()
        if key in seen:
            continue
        seen.add(key)
        uniq.append((p, q))
    return uniq


def _chat_row(chat, *, pack: str, query: str, source: str) -> dict:
    return {
        "id": getattr(chat, "id", None),
        "title": getattr(chat, "title", None),
        "username": getattr(chat, "username", None),
        "broadcast": bool(getattr(chat, "broadcast", False)),
        "megagroup": bool(getattr(chat, "megagroup", False)),
        "participants_count": getattr(chat, "participants_count", None),
        "pack": pack,
        "query": query,
        "source": source,
        "scam": bool(getattr(chat, "scam", False)),
        "fake": bool(getattr(chat, "fake", False)),
        "verified": bool(getattr(chat, "verified", False)),
    }


async def search_contacts(
    client: TelegramClient,
    query: str,
    *,
    pack: str,
    limit: int = 20,
) -> list[dict]:
    try:
        res = await client(SearchRequest(q=query[:100], limit=limit))
    except FloodWaitError as e:
        console.print(f"[yellow] FloodWait {e.seconds}s on contacts.Search('{query}')[/yellow]")
        await asyncio.sleep(e.seconds)
        return []
    except Exception as e:
        console.print(f"[red] contacts.Search error: {type(e).__name__}: {e}[/red]")
        return []

    hits = []
    for c in res.chats or []:
        if isinstance(c, Channel):
            hits.append(_chat_row(c, pack=pack, query=query, source="contacts.Search"))
    return hits


async def search_global(
    client: TelegramClient,
    query: str,
    *,
    pack: str,
    limit: int = 20,
) -> list[dict]:
    try:
        me = await client.get_input_entity("me")
        res = await client(
            SearchGlobalRequest(
                q=query[:100],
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
        console.print(f"[yellow] FloodWait {e.seconds}s on SearchGlobal('{query}')[/yellow]")
        await asyncio.sleep(e.seconds)
        return []
    except Exception as e:
        console.print(f"[red] SearchGlobal error: {type(e).__name__}: {e}[/red]")
        return []

    hits = []
    for c in res.chats or []:
        if isinstance(c, Channel):
            hits.append(_chat_row(c, pack=pack, query=query, source="messages.SearchGlobal"))
    return hits


async def discover_cybercrime(
    client: TelegramClient,
    *,
    pack: str = "all",
    extra_queries: list[str] | None = None,
    use_global: bool = True,
    limit_per_query: int = 15,
    max_queries: int | None = None,
    fingerprint: bool = True,
    fingerprint_sample: int = 12,
) -> dict:
    """
    Run keyword packs → aggregate unique channels → optional fingerprint save.
    """
    from modules.channel_track import build_fingerprint, save_fingerprint

    queries = resolve_queries(pack if pack != "custom" else None, extra_queries)
    if pack == "custom" and extra_queries:
        queries = [("custom", q) for q in extra_queries]
    if max_queries:
        queries = queries[:max_queries]

    scraped_at = datetime.utcnow().isoformat() + "Z"
    report = {
        "scraped_at": scraped_at,
        "pack": pack,
        "queries_run": [],
        "channels": [],
        "fingerprinted": [],
        "notes": [
            "Authorized threat-intel / lab OSINT only.",
            "Public search surface — non enumera membri di broadcast chiusi.",
        ],
    }

    by_id: dict[int, dict] = {}
    for i, (pname, q) in enumerate(queries, 1):
        console.print(f"[cyan][{i}/{len(queries)}] Search[/cyan] pack={pname}  q='{q}'")
        hits = await search_contacts(client, q, pack=pname, limit=limit_per_query)
        if use_global:
            hits.extend(
                await search_global(client, q, pack=pname, limit=limit_per_query)
            )
        report["queries_run"].append(
            {"pack": pname, "query": q, "hits": len(hits)}
        )
        for h in hits:
            cid = h.get("id")
            if not cid:
                continue
            if cid not in by_id:
                h["matched_queries"] = [q]
                h["matched_packs"] = [pname]
                by_id[cid] = h
            else:
                if q not in by_id[cid]["matched_queries"]:
                    by_id[cid]["matched_queries"].append(q)
                if pname not in by_id[cid]["matched_packs"]:
                    by_id[cid]["matched_packs"].append(pname)
        await asyncio.sleep(0.45)

    channels = sorted(
        by_id.values(),
        key=lambda x: (-len(x.get("matched_queries") or []), (x.get("title") or "")),
    )
    report["channels"] = channels
    report["notes"].append(f"Unique channels found: {len(channels)}")

    if fingerprint and channels:
        console.print(
            f"[cyan] Fingerprinting {min(len(channels), 40)} channels for long-term track...[/cyan]"
        )
        for ch in channels[:40]:
            target = f"@{ch['username']}" if ch.get("username") else str(ch["id"])
            labels = ["cybercrime"] + (ch.get("matched_packs") or [])
            try:
                # Prefer username resolve; id alone may fail if never seen
                if not ch.get("username"):
                    report["fingerprinted"].append(
                        {
                            "id": ch["id"],
                            "skipped": "no public username — join/dialog needed",
                        }
                    )
                    continue
                fp = await build_fingerprint(
                    client,
                    target,
                    message_sample=fingerprint_sample,
                    labels=labels,
                )
                await save_fingerprint(fp, source="cybercrime")
                report["fingerprinted"].append(
                    {
                        "id": fp.get("channel_id"),
                        "username": fp.get("username"),
                        "title": fp.get("title"),
                        "ok": True,
                    }
                )
            except Exception as e:
                report["fingerprinted"].append(
                    {
                        "id": ch.get("id"),
                        "username": ch.get("username"),
                        "ok": False,
                        "error": f"{type(e).__name__}: {e}",
                    }
                )
            await asyncio.sleep(0.35)

    return report


def display_cybercrime(report: dict):
    console.print(
        Panel(
            f"[bold cyan]Cybercrime discovery[/bold cyan]\n"
            f"pack={report.get('pack')}  ·  queries={len(report.get('queries_run') or [])}  ·  "
            f"channels=[bold]{len(report.get('channels') or [])}[/bold]  ·  "
            f"fingerprinted={sum(1 for x in (report.get('fingerprinted') or []) if x.get('ok'))}",
            border_style="magenta",
        )
    )
    for n in report.get("notes") or []:
        console.print(f"[yellow]• {n}[/yellow]")

    t = Table(title="Channels / groups found", box=box.ROUNDED)
    t.add_column("#", style="dim", width=4, justify="right")
    t.add_column("ID", style="cyan")
    t.add_column("Username", style="green")
    t.add_column("Title")
    t.add_column("Type", style="magenta")
    t.add_column("Packs", style="dim")
    t.add_column("Hits", justify="right")

    for i, ch in enumerate((report.get("channels") or [])[:60], 1):
        kind = (
            "broadcast"
            if ch.get("broadcast")
            else ("megagroup" if ch.get("megagroup") else "channel")
        )
        t.add_row(
            str(i),
            str(ch.get("id")),
            f"@{ch['username']}" if ch.get("username") else "-",
            (ch.get("title") or "-")[:36],
            kind,
            ",".join(ch.get("matched_packs") or [])[:20],
            str(len(ch.get("matched_queries") or [])),
        )
    console.print(t)

    fps = [x for x in (report.get("fingerprinted") or []) if x.get("ok")]
    if fps:
        console.print(
            f"[green]✔ Fingerprint salvati: {len(fps)} "
            f"(ri-trova con menu TRACK / python punkgram.py track resolve -i ID)[/green]"
        )
