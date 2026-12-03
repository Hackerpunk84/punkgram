"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

Sherlock integration for cross-platform username pivoting
(Hackers-Arise: Telegram OSINT → Sherlock).
"""
from __future__ import annotations

import asyncio
import csv
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich import box

import i18n
import ui

_FOUND_RE = re.compile(r"^\[\+\]\s+(.+?):\s+(https?://\S+)\s*$")


def find_sherlock() -> str | None:
    """Locate sherlock binary (active venv first, then PATH / pipx / system)."""
    root = Path(__file__).resolve().parents[1]
    candidates: list[Path] = [
        Path(sys.executable).resolve().parent / "sherlock",
        root / "venv" / "bin" / "sherlock",
    ]
    for name in ("sherlock", "sherlock-project"):
        path = shutil.which(name)
        if path:
            candidates.append(Path(path))
    home = Path.home()
    candidates.extend(
        [
            home / ".local" / "bin" / "sherlock",
            Path("/usr/bin/sherlock"),
            Path("/usr/local/bin/sherlock"),
        ]
    )
    seen: set[str] = set()
    for c in candidates:
        key = str(c)
        if key in seen:
            continue
        seen.add(key)
        if c.exists() and os.access(c, os.X_OK):
            return str(c)
    return None


def parse_sherlock_output(text: str) -> list[dict]:
    found = []
    for line in (text or "").splitlines():
        m = _FOUND_RE.match(line.strip())
        if not m:
            continue
        found.append({"site": m.group(1).strip(), "url": m.group(2).strip()})
    return found


async def run_sherlock(
    username: str,
    *,
    timeout: int = 60,
    nsfw: bool = False,
    extra_args: list[str] | None = None,
    binary: str | None = None,
) -> dict:
    """Run Sherlock for one username; return structured result."""
    binary = binary or find_sherlock()
    scraped_at = datetime.utcnow().isoformat() + "Z"
    if not binary:
        return {
            "username": username,
            "ok": False,
            "error": "sherlock_not_found",
            "found": [],
            "found_count": 0,
            "scraped_at": scraped_at,
        }

    cmd = [
        binary,
        username,
        "--print-found",
        "--no-color",
        "--timeout",
        str(timeout),
    ]
    if nsfw:
        cmd.append("--nsfw")
    if extra_args:
        cmd.extend(extra_args)

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        # Cap wall time: sites × timeout can be huge; soft limit
        try:
            out_b, _ = await asyncio.wait_for(proc.communicate(), timeout=max(120, timeout * 3))
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return {
                "username": username,
                "ok": False,
                "error": "timeout",
                "found": [],
                "found_count": 0,
                "scraped_at": scraped_at,
                "cmd": cmd,
            }
        text = (out_b or b"").decode("utf-8", errors="replace")
        found = parse_sherlock_output(text)
        return {
            "username": username,
            "ok": True,
            "error": None,
            "found": found,
            "found_count": len(found),
            "sites": [f["site"] for f in found],
            "urls": [f["url"] for f in found],
            "scraped_at": scraped_at,
            "raw_tail": "\n".join(text.splitlines()[-30:]),
            "cmd": cmd,
            "returncode": proc.returncode,
        }
    except FileNotFoundError:
        return {
            "username": username,
            "ok": False,
            "error": "sherlock_not_found",
            "found": [],
            "found_count": 0,
            "scraped_at": scraped_at,
        }
    except Exception as e:
        return {
            "username": username,
            "ok": False,
            "error": f"{type(e).__name__}: {e}",
            "found": [],
            "found_count": 0,
            "scraped_at": scraped_at,
        }


async def run_sherlock_batch(
    usernames: list[str],
    *,
    concurrency: int = 1,
    delay: float = 1.0,
    timeout: int = 60,
    nsfw: bool = False,
) -> list[dict]:
    """Batch Sherlock with semaphore + delay (rate-limit friendly)."""
    binary = find_sherlock()
    if not binary:
        ui.err(i18n.t("pivot_sherlock_missing"))
        return [
            {
                "username": u,
                "ok": False,
                "error": "sherlock_not_found",
                "found": [],
                "found_count": 0,
            }
            for u in usernames
        ]

    sem = asyncio.Semaphore(max(1, concurrency))
    results: list[dict] = []
    lock = asyncio.Lock()

    async def one(u: str, task_id):
        async with sem:
            res = await run_sherlock(u, timeout=timeout, nsfw=nsfw, binary=binary)
            async with lock:
                results.append(res)
                progress.update(task_id, advance=1, description=f"@{u} → {res.get('found_count', 0)}")
            if delay > 0:
                await asyncio.sleep(delay)
            return res

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=ui.console,
    ) as progress:
        task_id = progress.add_task("Sherlock", total=len(usernames))
        await asyncio.gather(*(one(u, task_id) for u in usernames))

    # preserve input order
    by_u = {r["username"].lower(): r for r in results}
    return [by_u.get(u.lower()) or {"username": u, "ok": False, "error": "missing", "found": [], "found_count": 0} for u in usernames]


def summarise_pivot(results: list[dict]) -> list[dict]:
    """Flatten Sherlock results for CSV / analyst view (most platforms first)."""
    rows = []
    for r in results:
        sites = r.get("sites") or [f.get("site") for f in (r.get("found") or [])]
        urls = r.get("urls") or [f.get("url") for f in (r.get("found") or [])]
        rows.append(
            {
                "username": r.get("username"),
                "ok": r.get("ok"),
                "error": r.get("error"),
                "platforms_count": len(sites),
                "platforms": ", ".join(sorted(str(s) for s in sites if s)),
                "urls": " | ".join(str(u) for u in urls if u),
            }
        )
    rows.sort(key=lambda x: (-(x.get("platforms_count") or 0), str(x.get("username") or "")))
    return rows


def export_pivot_csv(summary: list[dict], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["username", "ok", "error", "platforms_count", "platforms", "urls"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in summary:
            w.writerow({k: row.get(k) for k in fields})
    return path


def display_pivot(results: list[dict]) -> None:
    ui.report_begin(i18n.t("rpt_pivot"), subtitle=f"usernames={len(results)}", kind="pivot")
    ui.console.print(
        f"[dim]{i18n.t('howto_pivot')}[/dim]\n[cyan]→ {i18n.t('howto_pivot_next')}[/cyan]\n"
    )
    t = Table(title=i18n.t("tbl_pivot"), box=box.ROUNDED)
    t.add_column(i18n.t("th_username"), style="green")
    t.add_column(i18n.t("th_hits"), justify="right")
    t.add_column(i18n.t("th_platforms"), style="cyan")
    t.add_column(i18n.t("th_status"))
    for r in results:
        sites = r.get("sites") or [f.get("site") for f in (r.get("found") or [])]
        status = "[green]ok[/green]" if r.get("ok") else f"[red]{r.get('error') or 'fail'}[/red]"
        t.add_row(
            f"@{r.get('username')}",
            str(r.get("found_count") or len(sites) or 0),
            ", ".join(str(s) for s in sites[:6]) + ("…" if len(sites) > 6 else ""),
            status,
        )
    ui.console.print(t)
    # show top URLs for best hit
    top = sorted(results, key=lambda x: -(x.get("found_count") or 0))[:3]
    for r in top:
        if not r.get("found"):
            continue
        ui.console.print(f"[bold]@{r['username']}[/bold] — {r['found_count']} piattaforme")
        for f in r["found"][:8]:
            ui.console.print(f"  [green]•[/green] {f.get('site')}: {f.get('url')}")
    ui.report_end()
