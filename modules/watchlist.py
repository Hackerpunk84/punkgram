"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

User/operator watchlist — persist Telegram user ids (also without @username)
and related channels for re-appearance / cross-target tracking.
"""
from __future__ import annotations

import json
from datetime import datetime

import aiosqlite
from rich.console import Console
from rich.table import Table
from rich import box

from utils import DB_PATH

console = Console()


async def ensure_watchlist_tables() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_watchlist (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                role_hint TEXT,
                confidence TEXT,
                labels TEXT,
                sources TEXT,
                related_channels TEXT,
                notes TEXT,
                first_seen TEXT,
                last_seen TEXT,
                raw_json TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_watchlist_sightings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                seen_at TEXT,
                channel_id INTEGER,
                channel_ref TEXT,
                source TEXT,
                note TEXT
            )
            """
        )
        await db.commit()


async def upsert_watch_user(
    person: dict,
    *,
    channel_ref: str | None = None,
    channel_id: int | None = None,
    source: str = "manual",
    labels: list[str] | None = None,
    note: str | None = None,
) -> dict:
    """Insert/update a watched user. Returns merged row."""
    await ensure_watchlist_tables()
    uid = person.get("id")
    if not uid:
        raise ValueError("person.id required")
    now = datetime.utcnow().isoformat() + "Z"
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM user_watchlist WHERE user_id=?", (uid,)
        )
        prev = await cur.fetchone()
        prev_d = dict(prev) if prev else {}

        old_labels = json.loads(prev_d.get("labels") or "[]") if prev_d else []
        old_sources = json.loads(prev_d.get("sources") or "[]") if prev_d else []
        old_related = json.loads(prev_d.get("related_channels") or "[]") if prev_d else []

        new_labels = sorted(set(old_labels + (labels or [])))
        src = person.get("source") or source
        sources_list = person.get("sources") or ([src] if src else [])
        new_sources = sorted(set(old_sources + list(sources_list) + [source]))
        if channel_ref and channel_ref not in old_related:
            old_related.append(channel_ref)
        if channel_id:
            ref = channel_ref or str(channel_id)
            if ref not in old_related:
                old_related.append(ref)

        conf = person.get("confidence") or person.get("membership") or prev_d.get("confidence")
        role = person.get("role") or prev_d.get("role_hint")
        notes = note or prev_d.get("notes")

        await db.execute(
            """
            INSERT OR REPLACE INTO user_watchlist (
                user_id, username, first_name, last_name, role_hint, confidence,
                labels, sources, related_channels, notes, first_seen, last_seen, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                person.get("username") or prev_d.get("username"),
                person.get("first_name") or prev_d.get("first_name"),
                person.get("last_name") or prev_d.get("last_name"),
                role,
                conf,
                json.dumps(new_labels),
                json.dumps(new_sources),
                json.dumps(old_related),
                notes,
                prev_d.get("first_seen") or now,
                now,
                json.dumps(person, ensure_ascii=False, default=str),
            ),
        )
        await db.execute(
            """
            INSERT INTO user_watchlist_sightings
                (user_id, seen_at, channel_id, channel_ref, source, note)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (uid, now, channel_id, channel_ref, source, note),
        )
        await db.commit()

    return {
        "user_id": uid,
        "username": person.get("username"),
        "labels": new_labels,
        "sources": new_sources,
        "related_channels": old_related,
        "first_seen": prev_d.get("first_seen") or now,
        "last_seen": now,
        "reappeared": bool(prev_d),
    }


async def watch_people(
    people: list[dict],
    *,
    channel_ref: str | None = None,
    channel_id: int | None = None,
    source: str = "chain",
    labels: list[str] | None = None,
    min_confidence: str = "medium",
) -> list[dict]:
    """Watch staff/high-confidence humans from a people list."""
    rank = {"high": 0, "medium": 1, "low": 2, "confirmed": 0}
    min_r = rank.get(min_confidence, 1)
    out = []
    for p in people:
        if p.get("is_bot"):
            continue
        conf = p.get("confidence") or (
            "high"
            if p.get("role") in ("creator", "admin") or p.get("membership") == "confirmed"
            else "low"
        )
        p = {**p, "confidence": conf}
        if rank.get(conf, 9) > min_r and p.get("role") not in ("creator", "admin"):
            continue
        row = await upsert_watch_user(
            p,
            channel_ref=channel_ref,
            channel_id=channel_id,
            source=source,
            labels=labels,
        )
        out.append(row)
    return out


async def list_watchlist(
    *,
    label: str | None = None,
    min_confidence: str | None = None,
) -> list[dict]:
    await ensure_watchlist_tables()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            "SELECT * FROM user_watchlist ORDER BY last_seen DESC"
        )
    rank = {"high": 0, "medium": 1, "low": 2, "confirmed": 0}
    min_r = rank.get(min_confidence or "low", 2)
    out = []
    for r in rows:
        d = dict(r)
        d["labels"] = json.loads(d.get("labels") or "[]")
        d["sources"] = json.loads(d.get("sources") or "[]")
        d["related_channels"] = json.loads(d.get("related_channels") or "[]")
        if label and label not in d["labels"]:
            continue
        conf = d.get("confidence") or "low"
        if rank.get(conf, 9) > min_r:
            continue
        out.append(d)
    return out


async def watchlist_from_person(
    person: dict,
    *,
    context_target: str | None = None,
    source: str = "manual",
    why: str | None = None,
    labels: list[str] | None = None,
) -> dict:
    """Alias used by osint_chain — upsert + optional context channel."""
    return await upsert_watch_user(
        person,
        channel_ref=context_target,
        source=source,
        labels=labels or ["operator"],
        note=why,
    )


async def find_reappearances() -> list[dict]:
    """Users seen in >1 related channel or >1 sighting source."""
    rows = await list_watchlist()
    multi = []
    for r in rows:
        if len(r.get("related_channels") or []) > 1 or len(r.get("sources") or []) > 2:
            multi.append(r)
    return multi


def display_watchlist(rows: list[dict]) -> None:
    import i18n
    import ui

    ui.report_begin(i18n.t("tbl_watchlist"), subtitle=f"{len(rows)} users", kind="watchlist")
    t = Table(box=box.ROUNDED)
    t.add_column(i18n.t("th_id"), style="cyan")
    t.add_column(i18n.t("th_username"), style="green")
    t.add_column(i18n.t("th_name"))
    t.add_column(i18n.t("th_role"), style="magenta")
    t.add_column(i18n.t("th_conf"))
    t.add_column(i18n.t("th_labels"), style="dim")
    t.add_column(i18n.t("th_channels"), style="dim")
    t.add_column(i18n.t("th_last"), style="dim")
    for r in rows[:80]:
        name = f"{r.get('first_name') or ''} {r.get('last_name') or ''}".strip() or "-"
        t.add_row(
            str(r.get("user_id")),
            f"@{r['username']}" if r.get("username") else "-",
            name[:24],
            str(r.get("role_hint") or "-"),
            str(r.get("confidence") or "-"),
            ",".join(r.get("labels") or [])[:20] or "-",
            ",".join(r.get("related_channels") or [])[:28] or "-",
            str(r.get("last_seen") or "-")[:19],
        )
    console.print(t)
    ui.report_end()
