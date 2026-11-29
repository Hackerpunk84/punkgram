#!/usr/bin/env python3
"""Iterative live tests for cybercrime packs + relevance filters.

Usage:
  python docs/test_cybercrime_iterative.py
  python docs/test_cybercrime_iterative.py --packs drugs,weapons,ransomware
  python docs/test_cybercrime_iterative.py --max-queries 3 --no-fingerprint
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.cybercrime import (  # noqa: E402
    KEYWORD_PACKS,
    PACK_RELEVANCE,
    discover_cybercrime,
    is_relevant_hit,
    pack_names,
)
from client import get_client, start_client, release_session_lock  # noqa: E402

OUT = ROOT / "output" / "tests_cybercrime"
OUT.mkdir(parents=True, exist_ok=True)


def unit_tests() -> int:
    """Offline relevance checks — no Telegram session."""
    print("\n=== UNIT: relevance filters ===")
    cases = [
        ("ransomware", "LockBit Updates", "lockbit", True),
        ("ransomware", "Ransomware Protection Tips", "backup_tips", False),
        ("stealers", "Lumma Stealer Logs", "lumma", True),
        ("stealers", "TryHackMe Stealer Module", "thm", False),
        ("access", "RDP Shop EU", "rdpshop", True),
        ("carding", "CVV Fullz Shop", "cvvshop", True),
        ("carding", "World News", "news", False),
        ("ddos", "IP Stresser 24/7", "stresser", True),
        ("ddos", "Cloudflare DDoS Protection", "cf", False),
        ("leaks", "Database Leak Dump", "leaks", True),
        ("malware", "AsyncRAT C2 Panel", "asyncrat", True),
        ("malware", "Malware Analysis Course DFIR", "dfir", False),
        ("hacktivism", "NoName057(16)", "noname05716", True),
        ("crypto", "BTC Mixer Tumbler", "mix", True),
        ("drugs", "Cocaine Vendor", "coke", True),
        ("drugs", "CyberSec News", "cybersec", False),
        ("weapons", "Firearm Ammo Shop", "guns", True),
        ("weapons", "CS2 Gun Skins", "csgo", False),
        ("documents", "Fake Passport ID", "fakepsp", True),
        ("terrorism", "Jihadist Media Cell", "jihad_media", True),
        ("terrorism", "Counterterrorism News", "ct_news", False),
        ("fraud", "OTP Bot Shop", "otpbot", True),
        ("fraud", "Anti-Scam Alerts", "antiscam", False),
        ("counterfeit", "Replica Luxury Shop", "replux", True),
    ]
    fail = 0
    for pack, title, user, exp in cases:
        ch = {"title": title, "username": user}
        got = is_relevant_hit(ch, pack)
        status = "OK" if got == exp else "FAIL"
        if got != exp:
            fail += 1
        print(f"  {status:4} {pack:12} {title[:40]:40} → {got}")
    missing = set(KEYWORD_PACKS) - set(PACK_RELEVANCE)
    if missing:
        print(f"  FAIL packs without PACK_RELEVANCE: {missing}")
        fail += 1
    print(f"Unit result: {len(cases) - fail}/{len(cases)}  fails={fail}")
    return fail


def wait_lock(timeout: float = 90.0) -> bool:
    """Wait until session lock is free (other menu closed)."""
    lock = ROOT / f"{__import__('config').SESSION_NAME}.lock"
    start = time.time()
    while time.time() - start < timeout:
        try:
            # try acquire+release via get_client path would leave fd; probe flock
            import fcntl
            import os

            fd = open(lock, "a+", encoding="utf-8")
            try:
                fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(fd.fileno(), fcntl.LOCK_UN)
                fd.close()
                return True
            except BlockingIOError:
                fd.close()
                print(f"  … session locked, wait ({int(time.time() - start)}s)")
                time.sleep(3)
        except Exception as e:
            print(f"  lock probe: {e}")
            time.sleep(3)
    return False


async def live_pack(
    client,
    pack: str,
    *,
    max_queries: int,
    fingerprint: bool,
) -> dict:
    report = await discover_cybercrime(
        client,
        pack=pack,
        use_global=True,
        limit_per_query=12,
        max_queries=max_queries,
        fingerprint=fingerprint,
        fingerprint_sample=8,
    )
    # post-check: every kept channel must still pass relevance for its packs
    bad = []
    for ch in report.get("channels") or []:
        qs = ch.get("matched_queries") or [None]
        for p in ch.get("matched_packs") or [pack]:
            if p == "custom":
                continue
            if not any(is_relevant_hit(ch, p, query=q) for q in qs):
                bad.append(ch)
                break
    report["_qa_bad_relevance"] = bad
    report["_qa_ok"] = len(bad) == 0
    path = OUT / f"pack_{pack}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return report


async def live_all(packs: list[str], max_queries: int, fingerprint: bool) -> int:
    print("\n=== LIVE: Telegram iterative packs ===")
    if not wait_lock(90):
        print("FAIL: session still locked — close interactive punkgram.py and retry")
        return 1

    client = get_client()
    fails = 0
    summary = []
    try:
        await start_client(client)
        for i, pack in enumerate(packs, 1):
            print(f"\n── [{i}/{len(packs)}] pack={pack}  max_queries={max_queries} ──")
            try:
                report = await live_pack(
                    client, pack, max_queries=max_queries, fingerprint=fingerprint
                )
            except Exception as e:
                print(f"  FAIL exception: {type(e).__name__}: {e}")
                fails += 1
                summary.append({"pack": pack, "ok": False, "error": str(e)})
                continue

            n = len(report.get("channels") or [])
            noise = report.get("filtered_noise", 0)
            qa = report.get("_qa_ok")
            print(
                f"  channels_kept={n}  noise_filtered={noise}  "
                f"qa_relevance={'OK' if qa else 'FAIL'}"
            )
            for ch in (report.get("channels") or [])[:5]:
                print(
                    f"    • {(ch.get('title') or '-')[:40]}  "
                    f"@{ch.get('username') or '-'}  "
                    f"q={ch.get('matched_queries')}"
                )
            if n == 0:
                print("  WARN: 0 channels (Telegram vuoto o filtri stretti — non conteggiato fail)")
            if not qa:
                fails += 1
            summary.append(
                {
                    "pack": pack,
                    "ok": bool(qa),
                    "channels": n,
                    "noise_filtered": noise,
                }
            )
            await asyncio.sleep(1.0)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
        release_session_lock()

    summary_path = OUT / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSummary → {summary_path}")
    print(f"Live fails (relevance QA): {fails}")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--packs", default="all", help="comma list or all")
    ap.add_argument("--max-queries", type=int, default=3)
    ap.add_argument("--no-fingerprint", action="store_true")
    ap.add_argument("--unit-only", action="store_true")
    args = ap.parse_args()

    import os

    os.chdir(ROOT)

    ufail = unit_tests()
    if args.unit_only:
        return 1 if ufail else 0

    if args.packs.strip() == "all":
        packs = pack_names()
    else:
        packs = [p.strip() for p in args.packs.split(",") if p.strip()]
        unknown = [p for p in packs if p not in KEYWORD_PACKS]
        if unknown:
            print("Unknown packs:", unknown)
            return 1

    lfail = asyncio.run(
        live_all(
            packs,
            max_queries=args.max_queries,
            fingerprint=not args.no_fingerprint,
        )
    )
    total = ufail + lfail
    print(f"\n=== DONE total_fail={total} (unit={ufail} live_qa={lfail}) ===")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
