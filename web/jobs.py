"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

Background job runner for the local web UI — one Telethon job at a time.
"""
from __future__ import annotations

import asyncio
import json
import threading
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
JOBS_DIR = ROOT / "output" / "web_jobs"
JOBS_DIR.mkdir(parents=True, exist_ok=True)

_lock = threading.Lock()
_jobs: dict[str, dict] = {}
_worker_busy = False


def list_jobs(limit: int = 40) -> list[dict]:
    rows = sorted(_jobs.values(), key=lambda j: j.get("created_at") or "", reverse=True)
    return rows[:limit]


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


def _save_job(job: dict) -> None:
    path = JOBS_DIR / f"{job['id']}.json"
    path.write_text(json.dumps(job, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def enqueue(kind: str, params: dict, runner: Callable[[dict, Callable[[str], None]], Any]) -> dict:
    """Queue a job. ``runner(params, log_fn)`` may be sync or return a coroutine."""
    global _worker_busy
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id,
        "kind": kind,
        "params": params,
        "status": "queued",
        "created_at": datetime.utcnow().isoformat() + "Z",
        "started_at": None,
        "finished_at": None,
        "log": [],
        "result": None,
        "error": None,
    }
    with _lock:
        _jobs[job_id] = job
        _save_job(job)

    def _log(msg: str) -> None:
        line = f"{datetime.utcnow().strftime('%H:%M:%S')} {msg}"
        with _lock:
            job["log"].append(line)
            if len(job["log"]) > 400:
                job["log"] = job["log"][-400:]
            _save_job(job)

    def _thread() -> None:
        global _worker_busy
        with _lock:
            if _worker_busy:
                job["status"] = "error"
                job["error"] = "Another job is already running — wait and retry."
                job["finished_at"] = datetime.utcnow().isoformat() + "Z"
                _save_job(job)
                return
            _worker_busy = True
            job["status"] = "running"
            job["started_at"] = datetime.utcnow().isoformat() + "Z"
            _save_job(job)
        try:
            _log(f"start kind={kind}")
            out = runner(params, _log)
            if asyncio.iscoroutine(out):
                out = asyncio.run(out)
            with _lock:
                job["result"] = out
                job["status"] = "ok"
                _log("done")
        except Exception as e:
            with _lock:
                job["status"] = "error"
                job["error"] = f"{type(e).__name__}: {e}"
                job["log"].append(traceback.format_exc()[-1200:])
                _log(f"FAIL {job['error']}")
        finally:
            with _lock:
                job["finished_at"] = datetime.utcnow().isoformat() + "Z"
                _worker_busy = False
                _save_job(job)

    threading.Thread(target=_thread, name=f"pg-job-{job_id}", daemon=True).start()
    return job


async def run_telethon(work):
    """Run async Telethon work with connect + session reclaim."""
    from client import get_client, start_client, reclaim_session_storage
    import utils

    client = get_client()
    try:
        await start_client(client)
        await utils.init_db()
        return await work(client)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
        try:
            reclaim_session_storage(compact=True, verbose=False)
        except Exception:
            pass
