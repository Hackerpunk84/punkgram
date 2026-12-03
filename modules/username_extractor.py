"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

Extract deduplicated Telegram usernames from SQLite + optional JSON reports
for cross-platform pivoting (Sherlock), following Hackers-Arise methodology.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

import aiosqlite
from rich import box
from rich.table import Table

import i18n
import ui
import utils

# Obvious noise / system handles
_NOISE = {
    "admin",
    "administrator",
    "bot",
    "telegram",
    "support",
    "channel",
    "group",
    "null",
    "none",
    "undefined",
    "user",
    "test",
    "deleted",
}

_USER_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,31}$")


def normalize_username(raw: str | None) -> str | None:
    if not raw:
        return None
    u = str(raw).strip().lstrip("@").split("?", 1)[0].split("/", 1)[0].strip()
    if not u or u.lower() in _NOISE:
        return None
    if u.isdigit():
        return None
    if not _USER_RE.match(u):
        return None
    return u


def _bump(store: dict[str, dict], username: str, source: str, *, extra: dict | None = None):
    key = username.lower()
    row = store.get(key)
    if not row:
        row = {
            "username": username,
            "sources": set(),
            "contexts": [],
            "confidence": "low",
        }
        store[key] = row
    row["sources"].add(source)
    if extra:
        row["contexts"].append(extra)
    # confidence: high if ≥2 distinct source families
    families = {s.split(":", 1)[0] for s in row["sources"]}
    if len(families) >= 2:
        row["confidence"] = "high"
    elif row["sources"]:
        row["confidence"] = "medium"


async def extract_usernames(
    *,
    db_path: str | None = None,
    source_filter: str | None = None,
    min_confidence: str = "low",
    limit: int | None = None,
    include_watchlist: bool = True,
    include_bots: bool = False,
    json_paths: list[str] | None = None,
    extra_usernames: Iterable[str] | None = None,
) -> list[dict]:
    """Pull unique usernames from DB tables (+ optional JSON / CLI extras)."""
    db_path = db_path or utils.DB_PATH
    store: dict[str, dict] = {}
    sf = (source_filter or "").strip().lstrip("@").lower() or None

    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row

        # members
        q = "SELECT id, group_target, username, is_bot, role FROM members WHERE username IS NOT NULL AND username != ''"
        params: list = []
        if sf:
            q += " AND lower(group_target) LIKE ?"
            params.append(f"%{sf}%")
        async with db.execute(q, params) as cur:
            async for row in cur:
                if row["is_bot"] and not include_bots:
                    continue
                u = normalize_username(row["username"])
                if not u:
                    continue
                _bump(
                    store,
                    u,
                    "members",
                    extra={
                        "user_id": row["id"],
                        "group": row["group_target"],
                        "role": row["role"],
                    },
                )

        # profiles
        q = "SELECT id, queried_target, username, entity_type, is_bot FROM profiles WHERE username IS NOT NULL AND username != ''"
        params = []
        if sf:
            q += " AND (lower(queried_target) LIKE ? OR lower(username) LIKE ?)"
            params.extend([f"%{sf}%", f"%{sf}%"])
        async with db.execute(q, params) as cur:
            async for row in cur:
                if row["is_bot"] and not include_bots:
                    continue
                if (row["entity_type"] or "").lower() in ("channel", "chat", "megagroup"):
                    # channel @ can still be useful for pivoting org brand
                    pass
                u = normalize_username(row["username"])
                if not u:
                    continue
                _bump(
                    store,
                    u,
                    "profiles",
                    extra={"user_id": row["id"], "queried": row["queried_target"]},
                )

        # messages.sender_username
        q = "SELECT DISTINCT sender_username, source_target, sender_id FROM messages WHERE sender_username IS NOT NULL AND sender_username != ''"
        params = []
        if sf:
            q += " AND lower(source_target) LIKE ?"
            params.append(f"%{sf}%")
        async with db.execute(q, params) as cur:
            async for row in cur:
                u = normalize_username(row["sender_username"])
                if not u:
                    continue
                _bump(
                    store,
                    u,
                    "messages",
                    extra={"user_id": row["sender_id"], "source": row["source_target"]},
                )

        if include_watchlist:
            try:
                q = "SELECT user_id, username FROM user_watchlist WHERE username IS NOT NULL AND username != ''"
                async with db.execute(q) as cur:
                    async for row in cur:
                        u = normalize_username(row["username"])
                        if not u:
                            continue
                        _bump(
                            store,
                            u,
                            "watchlist",
                            extra={"user_id": row["user_id"]},
                        )
            except Exception:
                pass

    # Optional JSON reports (people-hunt / dossier / chain)
    for jp in json_paths or []:
        path = Path(jp)
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        _ingest_json(store, data, source=f"json:{path.name}", include_bots=include_bots)

    for raw in extra_usernames or []:
        u = normalize_username(raw)
        if u:
            _bump(store, u, "cli")

    conf_rank = {"low": 0, "medium": 1, "high": 2}
    min_r = conf_rank.get((min_confidence or "low").lower(), 0)
    rows = []
    for row in store.values():
        if conf_rank.get(row["confidence"], 0) < min_r:
            continue
        rows.append(
            {
                "username": row["username"],
                "confidence": row["confidence"],
                "sources": sorted(row["sources"]),
                "source_count": len(row["sources"]),
                "contexts": row["contexts"][:8],
            }
        )
    rows.sort(
        key=lambda r: (
            -conf_rank.get(r["confidence"], 0),
            -r["source_count"],
            r["username"].lower(),
        )
    )
    if limit and limit > 0:
        rows = rows[:limit]
    return rows


def _ingest_json(store: dict, data, *, source: str, include_bots: bool):
    if isinstance(data, list):
        for item in data:
            _ingest_json(store, item, source=source, include_bots=include_bots)
        return
    if not isinstance(data, dict):
        return
    # people / members / humans / profiles lists
    for key in ("people", "members", "humans", "humans_high", "staff", "profiles"):
        for p in data.get(key) or []:
            if not isinstance(p, dict):
                continue
            if p.get("is_bot") and not include_bots:
                continue
            u = normalize_username(p.get("username") or p.get("handle"))
            if u:
                _bump(store, u, source, extra={"id": p.get("id")})
    for entry in data.get("entries") or []:
        _ingest_json(store, entry, source=source, include_bots=include_bots)
    for d in data.get("dossiers") or []:
        _ingest_json(store, d, source=source, include_bots=include_bots)
    # watched list
    for w in data.get("watched") or []:
        if isinstance(w, dict):
            u = normalize_username(w.get("username"))
            if u:
                _bump(store, u, source, extra={"user_id": w.get("user_id")})


def export_usernames_txt(rows: list[dict], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(r["username"] for r in rows) + ("\n" if rows else ""), encoding="utf-8")
    return path


def display_extracted(rows: list[dict]) -> None:
    ui.report_begin(i18n.t("rpt_usernames"), subtitle=f"n={len(rows)}", kind="pivot")
    if not rows:
        ui.warn(i18n.t("pivot_no_usernames"))
        ui.report_end()
        return
    t = Table(title=i18n.t("tbl_usernames", n=len(rows)), box=box.ROUNDED)
    t.add_column("#", style="dim", justify="right")
    t.add_column(i18n.t("th_username"), style="green")
    t.add_column(i18n.t("th_confidence"))
    t.add_column(i18n.t("th_sources"), style="dim")
    for i, r in enumerate(rows[:80], 1):
        conf = r.get("confidence") or "?"
        conf_s = {
            "high": f"[green]{conf.upper()}[/green]",
            "medium": f"[yellow]{conf.upper()}[/yellow]",
            "low": f"[dim]{conf.upper()}[/dim]",
        }.get(conf, conf)
        t.add_row(str(i), f"@{r['username']}", conf_s, ",".join(r.get("sources") or [])[:40])
    ui.console.print(t)
    if len(rows) > 80:
        ui.tip(f"… +{len(rows) - 80}")
    ui.report_end()
