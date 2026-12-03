"""Credits: @hackerpunk2019 — PhD Curzi Fernando L."""
import os
import json
import logging
from datetime import datetime
import aiosqlite
from rich.console import Console

console = Console()
DB_PATH = "output/telegram_osint.db"


# --- Logging setup -----------------------------------------------------------
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename=f"logs/osint_{datetime.utcnow().strftime('%Y%m%d')}.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def log(message: str, level: str = "info"):
    getattr(logging, level)(message)
    color = {"info": "white", "warning": "yellow", "error": "red"}.get(level, "white")
    console.print(f"[{color}]{message}[/{color}]")


# --- Database init -----------------------------------------------------------
async def init_db():
    os.makedirs("output", exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY,
                queried_target TEXT,
                entity_type TEXT,
                username TEXT,
                display_name TEXT,
                bio TEXT,
                is_bot INTEGER,
                is_scam INTEGER,
                is_verified INTEGER,
                raw_json TEXT,
                scraped_at TEXT
            )""")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER,
                group_target TEXT,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                is_bot INTEGER,
                role TEXT,
                scraped_at TEXT,
                PRIMARY KEY (id, group_target)
            )""")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER,
                source_target TEXT,
                date TEXT,
                sender_id INTEGER,
                sender_username TEXT,
                text TEXT,
                views INTEGER,
                forwards INTEGER,
                is_forwarded INTEGER,
                forward_from_id INTEGER,
                has_media INTEGER,
                scraped_at TEXT,
                PRIMARY KEY (message_id, source_target)
            )""")
        await db.commit()
    # Channel fingerprint tables (TGStat-style tracking)
    try:
        from modules.channel_track import ensure_track_tables

        await ensure_track_tables()
    except Exception as e:
        log(f"channel_track tables defer: {e}", "warning")
    try:
        from modules.watchlist import ensure_watchlist_tables

        await ensure_watchlist_tables()
    except Exception as e:
        log(f"watchlist tables defer: {e}", "warning")
    log(f"Database ready at {DB_PATH}")


# --- Save helpers ------------------------------------------------------------
def save_json(data: dict | list, path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    log(f"Saved JSON to {path}")


async def save_profile_db(data: dict):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO profiles (
                id, queried_target, entity_type, username, display_name,
                bio, is_bot, is_scam, is_verified, raw_json, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("id"),
            data.get("queried_target"),
            data.get("entity_type"),
            data.get("username"),
            f"{data.get('first_name', '')} {data.get('last_name', '')}".strip() or data.get("title"),
            data.get("bio") or data.get("description"),
            int(bool(data.get("is_bot"))),
            int(bool(data.get("is_scam"))),
            int(bool(data.get("is_verified"))),
            json.dumps(data, default=str),
            data.get("timestamp"),
        ))
        await db.commit()
    log(f"Saved profile {data.get('id')} to database")


async def save_members_db(members: list[dict]):
    async with aiosqlite.connect(DB_PATH) as db:
        for m in members:
            await db.execute("""
                INSERT OR REPLACE INTO members (
                    id, group_target, username, first_name, last_name,
                    is_bot, role, scraped_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                m.get("id"),
                m.get("group_target"),
                m.get("username"),
                m.get("first_name"),
                m.get("last_name"),
                int(bool(m.get("is_bot"))),
                m.get("role"),
                m.get("scraped_at"),
            ))
        await db.commit()
    log(f"Saved {len(members)} members to database")


async def save_messages_db(messages: list[dict]):
    async with aiosqlite.connect(DB_PATH) as db:
        for msg in messages:
            fwd = msg.get("forward_info") or {}
            await db.execute("""
                INSERT OR REPLACE INTO messages (
                    message_id, source_target, date, sender_id, sender_username,
                    text, views, forwards, is_forwarded, forward_from_id,
                    has_media, scraped_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                msg.get("message_id"),
                msg.get("source_target"),
                msg.get("date"),
                msg.get("sender_id"),
                msg.get("sender_username"),
                msg.get("text"),
                msg.get("views") or 0,
                msg.get("forwards") or 0,
                int(bool(msg.get("is_forwarded"))),
                fwd.get("from_id"),
                int(bool(msg.get("has_media"))),
                msg.get("scraped_at"),
            ))
        await db.commit()
    log(f"Saved {len(messages)} messages to database")
