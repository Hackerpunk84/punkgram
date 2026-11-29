#!/usr/bin/env python3
"""Cyclic deep-search tests: baseline vs --deep across packs.

Usage:
  python docs/test_deep_search_iterative.py
  python docs/test_deep_search_iterative.py --packs ddos,hacktivism,fraud --max-queries 3
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

OUT = ROOT / "output" / "tests_deep_search"
OUT.mkdir(parents=True, exist_ok=True)


async def run_cycle(packs: list[str], max_queries: int) -> dict:
    from client import (
        get_client,
        start_client,
        release_session_lock,
        sync_run_session_to_canonical,
        destroy_run_session,
        cleanup_orphan_run_sessions,
    )
    from modules.cybercrime import discover_cybercrime, is_relevant_hit
    import utils

    cleanup_orphan_run_sessions()
    await utils.init_db()
    client = get_client()
    await start_client(client)

    summary = {
        "started_at": datetime.utcnow().isoformat() + "Z",
        "packs": packs,
        "max_queries": max_queries,
        "results": {},
    }

    try:
        for pack in packs:
            print(f"\n════ PACK {pack} ════")
            row = {}
            for mode, deep in (("baseline", False), ("deep", True)):
                print(f"  · {mode}")
                t0 = time.time()
                report = await discover_cybercrime(
                    client,
                    pack=pack,
                    max_queries=max_queries,
                    fingerprint=False,
                    use_posts=False,
                    use_web=True,
                    use_about=True,
                    deep=deep,
                )
                secs = round(time.time() - t0, 2)
                channels = report.get("channels") or []
                bad = []
                for ch in channels:
                    qs = ch.get("matched_queries") or [None]
                    for pk in ch.get("matched_packs") or [pack]:
                        if not any(is_relevant_hit(ch, pk, query=q) for q in qs):
                            bad.append(ch.get("id"))
                sources = {}
                for ch in channels:
                    for s in ch.get("sources") or []:
                        sources[s] = sources.get(s, 0) + 1
                row[mode] = {
                    "seconds": secs,
                    "kept": len(channels),
                    "noise": report.get("filtered_noise", 0),
                    "raw": report.get("raw_hits_total", 0),
                    "queries": len(report.get("queries_run") or []),
                    "qa_ok": len(bad) == 0,
                    "sources": sources,
                    "sample": [
                        {
                            "title": c.get("title"),
                            "username": c.get("username"),
                            "sources": c.get("sources"),
                        }
                        for c in channels[:5]
                    ],
                }
                print(
                    f"    kept={row[mode]['kept']} raw={row[mode]['raw']} "
                    f"queries={row[mode]['queries']} {secs}s qa={row[mode]['qa_ok']}"
                )
                await asyncio.sleep(0.6)

            b, d = row["baseline"], row["deep"]
            row["delta_kept"] = d["kept"] - b["kept"]
            row["delta_raw"] = d["raw"] - b["raw"]
            row["improved"] = row["delta_kept"] > 0 or (
                d["kept"] >= b["kept"] and d["raw"] > b["raw"]
            )
            summary["results"][pack] = row
            print(
                f"  → delta_kept={row['delta_kept']} delta_raw={row['delta_raw']} "
                f"improved={row['improved']}"
            )
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass
        try:
            sync_run_session_to_canonical()
        except Exception:
            pass
        release_session_lock()
        destroy_run_session(sync=True)

    summary["finished_at"] = datetime.utcnow().isoformat() + "Z"
    summary["packs_improved"] = sum(
        1 for r in summary["results"].values() if r.get("improved")
    )
    summary["all_qa_ok"] = all(
        (r.get("baseline") or {}).get("qa_ok") and (r.get("deep") or {}).get("qa_ok")
        for r in summary["results"].values()
    )
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--packs",
        default="ddos,hacktivism,fraud,ransomware",
        help="Comma-separated packs",
    )
    ap.add_argument("--max-queries", type=int, default=3)
    args = ap.parse_args()
    packs = [p.strip() for p in args.packs.split(",") if p.strip()]

    print(f"PunkGram deep-search cyclic test · packs={packs} · max_q={args.max_queries}")
    summary = asyncio.run(run_cycle(packs, args.max_queries))
    path = OUT / "summary.json"
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    print("\n════ SUMMARY ════")
    for pack, r in summary["results"].items():
        print(
            f"  {pack:12} baseline={r['baseline']['kept']:3}  deep={r['deep']['kept']:3}  "
            f"Δkept={r['delta_kept']:+3}  Δraw={r['delta_raw']:+4}  improved={r['improved']}"
        )
    print(
        f"\nimproved {summary['packs_improved']}/{len(packs)}  "
        f"qa_ok={summary['all_qa_ok']}  → {path}"
    )
    return 0 if summary.get("all_qa_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
